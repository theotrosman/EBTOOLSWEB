"""Cola de tareas. Vercel corta cada función a los 60 s, así que todo trabajo largo
(buscar, leer webs, analizar con IA) se parte en tareas chicas que se procesan de a poco:
  - mientras el panel está abierto, el navegador va pidiendo "tick"
  - si configurás el cron (ver README), también se procesan solas en segundo plano.
"""
import random
import time

from . import ai, cerebro, contactos, emailbuild, filtro, leads, registro, ritmo, rubros, sources, store, telefono, whatsapp
from .config import GOOGLE_MAPS_API_KEY, GOOGLE_TOPE_MES


def enqueue(kind, payload, grp=None):
    return store.insert("pr_tasks", {"kind": kind, "payload": payload, "status": "pendiente", "tries": 0,
                                     "grp": grp, "created_at": store.now_iso()})


def enqueue_analysis(leads_, grp=None, diferir=False):
    """Primero las que tienen celular o web: son a las que se les va a poder escribir."""
    if leads_:
        now = store.now_iso()
        leads_ = sorted(leads_, key=lambda l: not (l.get("website") or telefono.whatsapp(l.get("phone"), l.get("whatsapp"))))
        store.db().insert("pr_tasks", [{"kind": "analyze", "payload": {"lead_id": l["id"], **({"diferir": True} if diferir else {})}, "status": "pendiente", "tries": 0,
                                        "grp": grp, "created_at": now} for l in leads_])


def pending_count():
    return store.count("pr_tasks", [("status", "in", ["pendiente", "procesando"])])


def _objetivo(lead, s):
    if lead.get("source") == "Manual":
        return "Lo agregué a mano: elegí cualquier producto del catálogo que le sirva según su rubro"
    if lead.get("search_id"):
        srch = store.one("pr_searches", [("id", "eq", lead["search_id"])])
        if srch and srch.get("objetivo"):
            return srch["objetivo"]
    return s["busqueda"]["objetivo"]


def analyze_lead(lead_id, s, diferir=False):
    lead = store.one("pr_leads", [("id", "eq", lead_id)])
    if not lead:
        return
    lead = leads.enrich(lead)
    if (lead.get("source") or "").startswith("Web") and not any(lead.get(k) for k in ("email", "phone", "whatsapp")):
        store.update_id("pr_leads", lead_id, {"status": "enriquecido", "last_error": "Sin datos de contacto en su web"})
        return  # sin forma de contactarla no vale gastar cupo de IA
    if filtro.de_otro_pais(lead):
        store.update_id("pr_leads", lead_id, {"status": "analizado", "tipo": "descartar", "score": 0, "last_error": None,
                                              "analysis": {"tipo": "descartar", "score": 0, "por_que": "No es de Argentina: su web, su mail o su teléfono son de otro país."}})
        return
    if diferir and not cerebro.contactable(lead):
        store.update_id("pr_leads", lead_id, {"last_error": None})
        return  # no tiene ni mail ni celular: la IA la mira cuando está desocupada (ver rescatar), así el cupo va primero a las que se les puede escribir
    a = ai.analyze(lead, rubros.objetivo(lead.get("rubro_fuente")) or _objetivo(lead, s), s)
    extra = {}
    por = filtro.por_su_web(lead) if a["tipo"] == "cliente" else ""
    if por:  # la IA mira el rubro; esto mira qué vende de verdad
        a.update(tipo="competidor", score=0, por_que="Es competencia: %s." % por)
    # En los resultados web el nombre sale del título de la página: si la IA encontró el verdadero en la web, queda ese
    nombre = str(a.pop("nombre", None) or "").strip()
    if (lead.get("source") or "").startswith("Web"):
        visto = leads.slugify("%s %s" % (lead.get("site_text") or "", lead.get("website") or ""), 9000).replace("-", "")
        if leads.nombre_ok(nombre) and leads.slugify(nombre, 80).replace("-", "") in visto:
            extra["name"] = nombre
        else:
            extra["name"] = leads.nombre_de_titulo(lead["name"], leads.domain_of(lead.get("website") or ""))
    # Solo pedimos la foto de Google (tiene costo) para las que van a aparecer en la Agenda
    if a["tipo"] == "cliente" and a["score"] >= int(s["recoleccion"].get("agenda_score") or 60) and lead.get("foto_ref") \
            and not (lead.get("foto") or "").startswith("https://lh"):
        try:
            extra["foto"] = sources.google_photo(lead["foto_ref"]) or lead.get("foto")
        except Exception:
            pass
    store.update_id("pr_leads", lead_id, dict(extra, **{"analysis": a, "tipo": a["tipo"], "score": a["score"],
                                          "status": "analizado" if lead["status"] in ("nuevo", "enriquecido", "analizado") else lead["status"],
                                          "last_error": None}))


def _datos(p):
    """datos.gob.ar a veces no responde: si falla, se saltea una hora en vez de frenar toda la cola esperándolo."""
    caido = store.get_kv("datos_caido")
    if caido and store.parse_iso(caido) > store.parse_iso(store.ago_iso(minutes=60)):
        return []
    try:
        return sources.datos_abiertos(p.get("query") or (p.get("keywords") or [""])[0], zone=p.get("zones") or p.get("zone"))
    except Exception as e:
        store.set_kv("datos_caido", store.now_iso())
        store.log("datos.gob.ar no responde (%s): lo salteo por una hora" % str(e)[:80], "warn")
        return []


def _run(task, s):
    p = task.get("payload") or {}
    k = task["kind"]
    if k in ("search", "page"):
        src = p.get("source")
        if k == "page":
            found = sources.from_page(p["url"])
        elif src == "google" and GOOGLE_MAPS_API_KEY:
            found = sources.google(p["query"], p.get("zone"), int(p.get("max") or 40))
        elif src == "google":
            found = sources.fichas(p["query"], p.get("zone"), p.get("ciudad") or "", int(p.get("pagina") or 1), min(int(p.get("max") or 10), 20))
            ya = {r["source_ref"] for r in store.select("pr_leads", [("source_ref", "in", [f["source_ref"] for f in found if f["source_ref"]] or ["-"])], cols="source_ref")}
            found = [f for f in found if f["source_ref"] not in ya]
        elif src == "web":
            found, directories = sources.web_to_leads(sources.web(p["query"], ", ".join(x for x in (p.get("ciudad"), p.get("zone")) if x), int(p.get("max") or 20), pagina=int(p.get("pagina") or 1)), p["query"])
            for url in directories:  # las páginas que son listados de empresas las lee la IA aparte
                enqueue("page", {"url": url, "search_id": p["search_id"], "auto_analyze": p.get("auto_analyze", True)}, task.get("grp"))
        elif src == "datos":
            found = _datos(p)
        else:
            found = sources.osm(p.get("keywords") or [p["query"]], p.get("zone"), int(p.get("max") or 120))
        nuevas = leads.upsert_many([dict(f, search_id=p["search_id"]) for f in found])
        nuevos = len(nuevas)
        if p.get("auto_analyze", True):
            enqueue_analysis(nuevas, task.get("grp"), p.get("diferir"))
        srch = store.one("pr_searches", [("id", "eq", p["search_id"])])
        if srch:
            store.update_id("pr_searches", srch["id"], {"found": (srch.get("found") or 0) + len(found), "nuevos": (srch.get("nuevos") or 0) + nuevos})
        if nuevos and p.get("source") in ("web", "google", "osm"):
            store.log("Encontré %s empresa%s nueva%s%s" % (nuevos, "s" if nuevos > 1 else "", "s" if nuevos > 1 else "", " en " + p["zone"] if p.get("zone") else ""))
    elif k == "contacto":
        enqueue_analysis(contactos.procesar_varias(p["lead_ids"]), task.get("grp"))
    elif k == "whatsapp":
        whatsapp.preparar(p["lead_id"], s, bool(p.get("segunda")))
    elif k == "celular":
        whatsapp.repasar(p["lead_ids"])
    elif k == "analyze":
        analyze_lead(p["lead_id"], s, p.get("diferir"))
    elif k == "draft":
        lead = store.one("pr_leads", [("id", "eq", p["lead_id"])])
        if lead and not lead.get("do_not_contact"):
            if not lead.get("analysis"):
                analyze_lead(lead["id"], s)
                lead = store.one("pr_leads", [("id", "eq", p["lead_id"])])
            emailbuild.make_draft(lead, p.get("kind", "inicial"), s)
    else:
        raise ValueError("Tarea desconocida: " + k)


def _finish_searches():
    for srch in store.select("pr_searches", [("status", "eq", "corriendo")], limit=20):
        grp = "s%s" % srch["id"]
        if store.count("pr_tasks", [("grp", "eq", grp), ("status", "in", ["pendiente", "procesando"])]) == 0:
            store.update_id("pr_searches", srch["id"], {"status": "lista"})


def harvest_step(s, force=False):
    """Sale a buscar empresas cuando hacen falta, con las búsquedas que mejor vienen rindiendo.
    Solo junta y analiza (van a Agenda → Sugeridos)."""
    h = s["recoleccion"]
    if not h.get("activo") and not force:
        return {"motivo": "Recolección apagada"}
    if pending_count() > 25:
        return {"motivo": "Primero termina de analizar las que ya encontró"}
    if not force:
        ok, why = cerebro.toca_buscar(s)
        if not ok:
            return {"motivo": why}
    zonas = h.get("zonas") or sources.PROVINCIAS
    srcs, n = h.get("fuentes") or [], max(1, int(h.get("por_ciclo") or 2))
    sobran = not force and cerebro.sobran(s)
    ricas = [x for x in ("google", "web") if x in srcs and _fuente_ok(x, force, sobran)]  # las que traen webs y mails
    libres = [x for x in ("osm", "datos") if x in srcs and h.get("palabras")]
    picked, donde = [], {}
    if ricas:
        try:
            cerebro.renovar_busquedas(s)
        except Exception as e:
            store.log("No pude pensar búsquedas nuevas: %s" % str(e)[:120], "warn")
        qz = list(dict.fromkeys(cerebro.elegir_busquedas(s, zonas, n)))  # la misma dos veces en una vuelta traería lo mismo
        donde = {(q, z): cerebro.lugar(q, z) for q, z in qz}
        cerebro.anotar_busquedas(qz)
        picked = [(cerebro.elegir_fuente(ricas, s), q, z) for q, z in qz]
        cerebro.anotar_fuentes([x for x, _, _ in picked])
    if libres and (not picked or random.random() < .25):
        x = random.choice(libres)
        picked.append((x, None, random.choice(zonas)) if x == "osm" else (x, random.choice(h["palabras"]), "Argentina"))
    if not picked:
        return {"motivo": "Tiene empresas para muchos días: cuida las búsquedas gratis" if sobran else "Sin cupo por hoy o sin búsquedas configuradas (Ajustes → Avanzado)"}
    srch = store.insert("pr_searches", {"objetivo": h.get("objetivo") or s["busqueda"]["objetivo"],
                                        "queries": [q or "OSM: " + ", ".join(h["palabras"][:3]) for _, q, _ in picked],
                                        "zones": sorted({z for _, _, z in picked}), "sources": sorted({x for x, _, _ in picked}) + ["auto"],
                                        "status": "corriendo", "found": 0, "nuevos": 0, "created_at": store.now_iso()})
    for src, q, z in picked:
        enqueue("search", {"search_id": srch["id"], "source": src, "query": q or h.get("objetivo", ""), "keywords": h.get("palabras") or [],
                           "zone": z, "ciudad": donde.get((q, z), ("", 1))[0], "pagina": donde.get((q, z), ("", 1))[1], "diferir": True,
                           "max": 10 if src in ("google", "web") and not (src == "google" and GOOGLE_MAPS_API_KEY) else int(h.get("max_por_busqueda") or 20), "auto_analyze": True}, "s%s" % srch["id"])
    store.set_kv("ultima_recoleccion", store.now_iso())
    store.log("Salí a buscar: " + "; ".join("%s en %s" % (q or "comercios del mapa", (donde.get((q, z), ("",))[0] if x == "google" else "") or z) for x, q, z in picked))
    return {"busquedas": len(picked), "search_id": srch["id"], "vuelta": "ok"}


def contactos_step(s, n=None):
    """Pone en cola la búsqueda de WhatsApp y mail de los clientes que no los tienen, de a 4 y empezando por los mejores."""
    if not (s["recoleccion"].get("activo") or s["envio"].get("activo") or n) or not contactos.disponible():
        return 0
    if not n and (store.count("pr_tasks", [("kind", "eq", "contacto"), ("status", "in", ["pendiente", "procesando"])]) or cerebro.sobran(s)):
        return 0
    n = n or min(3 * contactos.POR_TAREA, contactos.alcanza_para())
    ids = contactos.elegir(s, n) if n else []
    for i in range(0, len(ids), contactos.POR_TAREA):
        enqueue("contacto", {"lead_ids": ids[i:i + contactos.POR_TAREA]}, "contactos")
    if ids:
        store.log("Salí a buscar el WhatsApp y el mail de %s empresa%s que no tenía%s" % (len(ids), *(("s", "n") if len(ids) > 1 else ("", ""))))
    return len(ids)


def _fuente_ok(x, force, sobran=False):
    if x == "google" and GOOGLE_MAPS_API_KEY:
        return sources.google_uso()["busquedas"] < GOOGLE_TOPE_MES
    if x == "google" and not sources.SERPER_API_KEY:
        return False
    return sources.web_available() and not cerebro.reciente("web_caido", hours=24) and (force or not sobran and sources.web_uso()["n"] < sources.web_cupo(cerebro.WEB_POR_DIA, "n"))


def rescatar():
    """Empresas que quedaron sin analizar porque la IA se quedó sin cupo: vuelven a la cola de a poco."""
    if store.count("pr_tasks", [("status", "in", ["pendiente", "procesando"]), ("kind", "neq", "celular")]):  # releer webs no usa IA
        return 0
    rows = store.select("pr_leads", [("status", "in", ["nuevo", "enriquecido"]), ("created_at", "gte", store.ago_iso(days=30)),
                                     ("source", "neq", "Celular")], order="id", desc=True, limit=200, cols="id,source,last_error,email,phone,whatsapp,website,reviews")
    rows = [r for r in rows if r["source"] != "Simulador" and (not r.get("last_error") or "Groq" in r["last_error"])]
    rows = sorted(rows, key=lambda r: (not (r.get("email") or telefono.whatsapp(r.get("phone"), r.get("whatsapp"))), not r.get("website"), -(r.get("reviews") or 0)))[:4]
    enqueue_analysis(rows, "rescate")
    return len(rows)


def paused():
    """Pausa guardada en la base: vale para todos los dispositivos y para la tarea automática, hasta tocar Reanudar."""
    return bool(store.get_kv("cola_pausada"))


def set_paused(on):
    store.set_kv("cola_pausada", bool(on))


def _una_vez():
    """Arreglos de datos que se hacen una sola vez, después de publicar un cambio."""
    try:
        from . import router
        router.agenda_vieja()
    except Exception as e:
        store.log("Pasar Mi agenda a clientes: %s" % str(e)[:150], "error")


def _campania(s):
    """Respuestas y campaña. Van antes que las búsquedas: si el tiempo se acaba, que lo que falte sea buscar y no mandar."""
    t0 = time.time()
    store.set_kv("ultimo_cron", {"at": store.now_iso()})
    try:
        from . import mail
    except ImportError:
        return {}
    out = {}
    last = store.get_kv("ultimo_chequeo_respuestas")
    if not last or store.parse_iso(last) < store.parse_iso(store.ago_iso(minutes=30)):
        try:
            out["respuestas"] = mail.check_replies()
        except Exception as e:
            out["respuestas"] = {"error": str(e)[:200]}
        store.set_kv("ultimo_chequeo_respuestas", store.now_iso())
    try:
        out["piloto"] = mail.autopilot_step(s)
    except Exception as e:
        out["piloto"] = {"accion": "error", "motivo": str(e)[:200]}
        store.log("Campaña: %s" % str(e)[:150], "error")
    store.set_kv("ultimo_cron", {"at": store.now_iso(), "piloto": out["piloto"]})
    if time.time() - t0 < 25:
        try:
            registro.al_dia()
        except Exception as e:
            store.log("Registro: %s" % str(e)[:150], "warn")
    return out


LARGAS = ("search", "page", "contacto", "celular")  # tardan hasta ~35 s: si no entran en esta pasada, van en la próxima
CON_DOS_IA = ("whatsapp", "draft")                  # tampoco se empiezan sobre la hora


def _proxima(fallaron, sin_ia, van):
    """La tarea que sigue. Van por orden de llegada, pero un WhatsApp pasa adelante de los análisis, y lo que ya no entra en esta vuelta no frena al resto."""
    puede = ["search", "contacto", "celular"] if sin_ia else list(LARGAS + CON_DOS_IA) + ["analyze"]
    puede = [k for k in puede if not (van > 12 and k in LARGAS) and not (van > 24 and k in CON_DOS_IA)]

    def primera(kinds):
        w = [("status", "eq", "pendiente"), ("kind", "in", kinds)]
        return next((t for t in store.select("pr_tasks", w, order="id", limit=len(fallaron) + 1) if t["id"] not in fallaron), None) if kinds else None
    t = primera(puede)
    return (primera(["whatsapp"]) or t) if t and t["kind"] == "analyze" and "whatsapp" in puede else t


def tick(budget_s=40, cron=False):
    t0 = time.time()
    s = store.get_settings()
    # tareas trabadas (una función que murió a mitad de camino) vuelven a la cola
    store.update("pr_tasks", [("status", "eq", "procesando"), ("claimed_at", "lt", store.ago_iso(minutes=5))], {"status": "pendiente"})
    if cron:
        _una_vez()
    camp = _campania(s) if cron else {}
    if cron and ritmo.cerrado():  # lo que quede en la cola sigue mañana
        return {"hechas": 0, "errores": 0, "pendientes": 0, "motivo": "Media jornada: ya terminó por hoy", **camp}
    done = errors = 0
    failed = set()  # si una tarea falla, no la reintentamos en esta misma pasada (que avancen las demás)
    stop = paused()
    sin_ia = cerebro.reciente("ia_descansa", minutes=5)  # la IA llegó a su límite: mientras tanto, solo búsquedas
    while not stop and time.time() - t0 < budget_s:
        task = _proxima(failed, sin_ia, time.time() - t0)
        if not task:
            break
        max_tries = 4 if task["kind"] == "search" and (task.get("payload") or {}).get("source") == "osm" else 2  # OpenStreetMap a veces está saturado: reintenta más
        tries = (task.get("tries") or 0) + 1
        if tries > max_tries:  # se cortó por tiempo en todas las pasadas anteriores
            store.update_id("pr_tasks", task["id"], {"status": "error", "error": (task.get("error") or "Se cortó por tiempo varias veces")[:300]})
            continue
        # el intento se cuenta al tomarla: si la función muere a mitad de camino, no se repite para siempre
        claimed = store.update("pr_tasks", [("id", "eq", task["id"]), ("status", "eq", "pendiente")],
                               {"status": "procesando", "claimed_at": store.now_iso(), "tries": tries})
        if not claimed:
            continue  # otra ejecución la tomó
        try:
            _run(task, s)
            store.update_id("pr_tasks", task["id"], {"status": "ok", "done_at": store.now_iso(), "error": None})
            done += 1
        except sources.SinCupo as e:  # no es una falla: se saltea y listo (los contactos quedan para cuando haya cupo)
            store.update_id("pr_tasks", task["id"], {"status": "cancelada" if task["kind"] == "contacto" else "ok", "done_at": store.now_iso(), "error": str(e)[:300]})
            done += 1
        except ai.SinTiempo as e:  # no falló nada: se retoma en la próxima vuelta sin gastar un intento
            store.update_id("pr_tasks", task["id"], {"status": "pendiente", "tries": tries - 1, "error": str(e)})
            break
        except Exception as e:
            if "límite de Groq" in str(e):  # no es culpa de la empresa: no gasta intento y se retoma en un rato
                store.update_id("pr_tasks", task["id"], {"status": "pendiente", "tries": tries - 1, "error": str(e)[:300]})
                store.set_kv("ia_descansa", store.now_iso())
                sin_ia = True
                continue
            store.update_id("pr_tasks", task["id"], {"status": "pendiente" if tries < max_tries else "error", "error": str(e)[:300]})
            if task["kind"] == "analyze" and tries >= 2:
                store.update_id("pr_leads", (task.get("payload") or {}).get("lead_id"), {"last_error": str(e)[:300]})
            errors += 1
            failed.add(task["id"])
        stop = paused()  # se mira después de cada tarea: al pausar, termina la que está haciendo y frena
    _finish_searches()
    out = {"hechas": done, "errores": errors, "pendientes": pending_count(), "pausada": stop, "ia_descansa": sin_ia, **camp}
    if stop and not out["pendientes"]:
        set_paused(False)  # no queda nada: que la próxima búsqueda no arranque pausada
        out["pausada"] = False
    # lo de fondo solo si queda tiempo: Vercel corta a los 60 s. Si no entra ahora, lo hace la próxima vuelta, con la cola ya más corta.
    def alcanza():
        return time.time() - t0 < 42
    if cron:
        for job in (cerebro.aprender, rescatar):
            if not alcanza():
                break
            try:
                job()
            except Exception as e:
                store.log("Tarea de fondo: %s" % str(e)[:150], "warn")
        try:
            out["contactos"] = contactos_step(s) if alcanza() and not out["pausada"] else 0
        except Exception as e:
            store.log("No pude buscar contactos: %s" % str(e)[:150], "warn")
        try:
            out["whatsapp"] = whatsapp.paso(s) if alcanza() and not out["pausada"] else 0
        except Exception as e:
            store.log("No pude preparar los WhatsApp: %s" % str(e)[:150], "warn")
        out["recoleccion"] = {"motivo": "En pausa"} if out["pausada"] else harvest_step(s) if alcanza() else {"motivo": "No quedaba tiempo en esta vuelta"}
        out["pendientes"] = pending_count()
    return out
