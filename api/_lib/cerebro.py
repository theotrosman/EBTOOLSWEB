"""El cerebro de la campaña: decide cuándo salir a buscar empresas y con qué búsqueda, y aprende de lo que pasa.

Usa muestreo de Thompson: prueba de todo al principio y, a medida que hay resultados, repite más lo que funciona
sin dejar nunca de probar cosas nuevas. Con pocos datos elige casi al azar; no saca conclusiones apuradas.
"""
import random
import zlib
from collections import Counter

from . import leads, ritmo, store, telefono

WEB_POR_DIA = 40       # búsquedas web automáticas por día, para que el cupo gratis dure
WA_LISTA = 15          # WhatsApp que trata de tener listos para que los mandes
DIMENSIONES = ("saludo", "arranque", "largo", "cierre", "asunto")
# Dónde hay más empresas del rubro: esas provincias se repiten antes que las demás
PESO = {"Buenos Aires": 6, "Ciudad Autónoma de Buenos Aires": 4, "Santa Fe": 4, "Córdoba": 4, "Entre Ríos": 2, "Mendoza": 2, "Tucumán": 1.5, "La Pampa": 1.5}


def se_ofrece(r):
    """Afuera: descartadas, simulador, contactos del celular (a esos les escribís vos) y las que no tienen un nombre de verdad."""
    return leads.nombre_ok(r.get("name")) and r.get("agenda") != "no" and r.get("source") not in ("Celular", "Simulador") and not leads.de_afuera(r)


def es_objetivo(r):
    """¿Se le puede escribir sola, por mail?"""
    return bool(r.get("email")) and se_ofrece(r)


def contactable(r):
    """¿Hay por dónde escribirle? Un celular vale lo mismo que un mail."""
    return bool(r.get("email") or telefono.whatsapp(r.get("phone"), r.get("whatsapp"))) and se_ofrece(r)


def nuevas(s):
    """Empresas a las que todavía no se les escribió y ya pasaron todos los filtros, de mejor a peor.
    Las que están esperando que les mandes el WhatsApp quedan afuera, salvo que no haya otra: antes que repetir, un mail a una de esas."""
    rows = store.select("pr_leads", [("tipo", "eq", "cliente"), ("score", "gte", int(s["envio"]["score_minimo"])), ("status", "eq", "analizado"),
                                     ("do_not_contact", "eq", False), ("email", "neq", "")], order="score", desc=True, limit=500, cols="id,name,email,agenda,source,website,phone")
    rows, por_wa = list(filter(es_objetivo, rows)), set(store.get_kv("wa_lista") or [])
    return [r for r in rows if r["id"] not in por_wa] or rows


def listas(s):
    return len(nuevas(s))


def meta(s, cupo=None):
    """Reserva que conviene tener: tres días de mails."""
    return max(10, 3 * (cupo or ritmo.hoy(s)["cupo"]))


def hay_wa():
    """¿Está llena la lista de WhatsApp?"""
    return len(store.get_kv("wa_lista") or []) >= WA_LISTA


def sobran(s):
    """¿Tiene empresas listas para muchos días, por mail y por WhatsApp? Entonces sigue buscando, pero solo donde no se gasta cupo."""
    return bool(s["envio"].get("activo")) and hay_wa() and listas(s) >= 2 * meta(s)


def reciente(key, **ago):
    v = store.get_kv(key)
    return bool(v) and store.parse_iso(v) > store.parse_iso(store.ago_iso(**ago))


def toca_buscar(s):
    """Con la campaña prendida nunca deja de buscar: cuantas menos empresas nuevas le quedan, más seguido sale. Apagada, tranquilo cada 2 horas.
    Lo que se gasta por día y por mes lo cuidan los cupos de cada fuente (tasks._fuente_ok)."""
    if not s["envio"].get("activo"):
        return (False, "Ya buscó hace poco") if reciente("ultima_recoleccion", minutes=100) else (True, "")
    n, m = listas(s), meta(s)
    if reciente("ultima_recoleccion", minutes=15 if n < m else 60 if n < 2 * m or not hay_wa() else 100):
        return False, "Ya buscó hace poco"
    return True, ""


# ---------------------------------------------------------------- qué buscar
def rendimiento(s):
    """Por búsqueda: cuántas veces se hizo y cuántos clientes con mail o celular trajo."""
    usos = store.get_kv("usos_busqueda") or {}
    rows = store.todas("pr_leads", [("source", "in", ["Web", "Google Maps"]), ("tipo", "eq", "cliente"), ("score", "gte", int(s["envio"]["score_minimo"]))], "id",
                       "id,name,rubro_fuente,email,agenda,source,website,phone,whatsapp")
    ok = Counter(r["rubro_fuente"] for r in rows if contactable(r))
    from . import rubros
    fijas, no = rubros.consultas(), rubros.apagadas()
    qs = [q for q in dict.fromkeys((s["recoleccion"].get("consultas") or []) + list(fijas) + (store.get_kv("consultas_ia") or [])) if q not in no]
    return {q: {"n": sum((usos.get(q) or {}).values()), "ok": ok.get(q, 0), "zonas": dict(usos.get(q) or {}), "fija": fijas.get(q) or ""} for q in qs}


def elegir_busquedas(s, zonas, cuantas, rng=random):
    """Elige (consulta, provincia): la consulta con mejor pinta y, para ella, la provincia menos explorada."""
    rend, out = rendimiento(s), []
    for _ in range(cuantas):
        # las que son de un solo lugar (el Mercado Central) se agotan: a la segunda vez Google devuelve lo mismo
        rend = {q: r for q, r in rend.items() if not r["fija"] or (r["fija"] in zonas and r["zonas"].get(r["fija"], 0) < 2)}
        if not rend:
            break
        q = max(rend, key=lambda x: rng.gammavariate(1 + rend[x]["ok"], 1 / (0.7 + rend[x]["n"])))
        z = rend[q]["fija"] or min(zonas, key=lambda x: ((rend[q]["zonas"].get(x, 0) + rng.random() * .5) / PESO.get(x, 1), rng.random()))
        rend[q]["zonas"][z] = rend[q]["zonas"].get(z, 0) + 1
        rend[q]["n"] += 1
        out.append((q, z))
    return out


def lugar(q, z):
    """(ciudad, página) que toca: recorre las ciudades de la provincia y recién después pide la página siguiente. Así nunca pregunta dos veces lo mismo."""
    from . import rubros, sources
    k = ((store.get_kv("usos_busqueda") or {}).get(q) or {}).get(z, 0)
    cs = [] if rubros.consultas().get(q) else sources.CIUDADES.get(z) or []
    if not cs:
        return "", 1 + k
    h = zlib.crc32(q.encode())  # cada búsqueda arranca en otra ciudad, más seguido en las primeras (las más grandes)
    return cs[(min(h % len(cs), h // 97 % len(cs)) + k) % len(cs)], 1 + k // len(cs)


def elegir_fuente(ricas, s, rng=random):
    """Fichas de Google Maps o búsqueda web: usa más la que trae más clientes con mail o celular por consulta."""
    if len(ricas) < 2:
        return ricas[0]
    usos = store.get_kv("usos_fuente") or {}
    rows = store.todas("pr_leads", [("source", "in", ["Web", "Google Maps"]), ("tipo", "eq", "cliente"), ("score", "gte", int(s["envio"]["score_minimo"]))], "id",
                       "id,name,agenda,source,website,email,phone,whatsapp")
    ok = Counter({"Web": "web", "Google Maps": "google"}.get(r["source"]) for r in rows if contactable(r))
    n = {"web": 30, "google": 0}  # la búsqueda web ya se usó unas 30 veces antes de empezar a contar
    return max(ricas, key=lambda x: rng.gammavariate(1 + ok[x], 1 / (0.7 + n[x] + usos.get(x, 0))))


def anotar_fuentes(xs):
    usos = store.get_kv("usos_fuente") or {}
    for x in xs:
        usos[x] = usos.get(x, 0) + 1
    store.set_kv("usos_fuente", usos)


def anotar_busquedas(picks):
    usos = store.get_kv("usos_busqueda") or {}
    for q, z in picks:
        usos.setdefault(q, {})
        usos[q][z] = usos[q].get(z, 0) + 1
    store.set_kv("usos_busqueda", usos)


def renovar_busquedas(s):
    """Cuando las búsquedas se gastan, la IA propone otras parecidas a las que mejor anduvieron. Las que no traen nada se dejan de usar."""
    rend = rendimiento(s)
    gastadas = [q for q, r in rend.items() if r["n"] >= 6 and r["ok"] < r["n"] * .5]
    if len(gastadas) * 2 < len(rend) or reciente("consultas_renovadas", hours=12):
        return []
    from . import ai
    store.set_kv("consultas_renovadas", store.now_iso())
    buenas = sorted((q for q in rend if rend[q]["ok"]), key=lambda q: -rend[q]["ok"] / max(1, rend[q]["n"]))[:5]
    nuevas = [q for q in ai.nuevas_busquedas(s, buenas, list(rend)) if q not in rend]
    viejas = [q for q in (store.get_kv("consultas_ia") or []) if not (rend.get(q) and rend[q]["n"] >= 8 and rend[q]["ok"] < rend[q]["n"] * .2)]
    store.set_kv("consultas_ia", (viejas + nuevas)[-30:])
    if nuevas:
        store.log("Se me ocurrieron búsquedas nuevas: " + ", ".join(nuevas[:4]))
    return nuevas


# ---------------------------------------------------------------- cómo escribir
def elegir_estilo(variantes, rng=random):
    """Una opción por dimensión: {'saludo': 2, 'arranque': 0, ...}"""
    pts = store.get_kv("estilos_puntos") or {}
    out = {}
    for dim, opts in variantes.items():
        p = pts.get(dim) or {}
        hist = [p.get(str(i)) or [0, 0] for i in range(len(opts))]  # [enviados, puntos]
        out[dim] = max(range(len(opts)), key=lambda i: rng.betavariate(1 + hist[i][1], 3 + max(0, hist[i][0] - hist[i][1])))
    return out


def anotar_estilo(email_id, estilo):
    d = store.get_kv("estilos_mail") or {}
    d[str(email_id)] = [estilo.get(k, 0) for k in DIMENSIONES]
    store.set_kv("estilos_mail", dict(list(d.items())[-400:]))


def aprender():
    """Una vez por hora: cruza cada mail enviado hace más de 2 días con lo que pasó (respuesta 1 punto, WhatsApp 0,6, entró a la web 0,2)."""
    if reciente("aprendio", minutes=60):
        return
    store.set_kv("aprendio", store.now_iso())
    estilos = store.get_kv("estilos_mail") or {}
    if not estilos:
        return
    from . import stats
    hecho = {r["lead_id"]: r for r in stats.mail_stats(days=90)["empresas"]}
    sent = store.select("pr_emails", [("id", "in", list(estilos)), ("status", "eq", "enviado"), ("sent_at", "lte", store.ago_iso(days=2))], cols="id,lead_id", limit=500)
    pts = {}
    for e in sent:
        r = hecho.get(e["lead_id"]) or {}
        p = 1 if r.get("status") in ("respondio", "compro") else .6 if r.get("wa") else .2 if r.get("clicks") else 0
        for dim, i in zip(DIMENSIONES, estilos[str(e["id"])]):
            c = pts.setdefault(dim, {}).setdefault(str(i), [0, 0])
            c[0] += 1
            c[1] = round(c[1] + p, 2)
    store.set_kv("estilos_puntos", pts)


def resumen(s, variantes):
    """Para la pantalla: qué búsquedas rinden y qué forma de escribir va ganando (solo cuando hay datos suficientes)."""
    rend = rendimiento(s)
    top = sorted(({"q": q, "n": r["n"], "ok": r["ok"]} for q, r in rend.items() if r["n"] or r["ok"]), key=lambda x: (-x["ok"], x["n"]))[:5]
    pts, estilo = store.get_kv("estilos_puntos") or {}, []
    total = sum(v[0] for v in (pts.get("arranque") or {}).values())
    if total >= 20:
        for dim in ("arranque", "largo", "cierre"):
            ops = [(v[1] / v[0], int(i)) for i, v in (pts.get(dim) or {}).items() if v[0] >= 4]
            if ops and max(ops)[0] > 0:
                estilo.append({"dim": dim, "txt": variantes[dim][max(ops)[1]].split(":")[0]})
    return {"busquedas": top, "estilo": estilo, "mails_medidos": total}
