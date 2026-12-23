"""La lista del día para WhatsApp: empresas con celular y sin mail, ya filtradas y con el mensaje escrito.

Los WhatsApp no salen solos a propósito: un número que manda mensajes automáticos a desconocidos termina bloqueado.
El bot elige, controla y escribe; mandarlo es un toque desde el panel.
"""
import random

from . import ai, catalog, cerebro, contactos, emailbuild, filtro, leads, registro, store, telefono

LISTA = 8  # cuántas trata de tener listas


def _sin():
    """Celulares que probaste y no tienen WhatsApp."""
    return set(store.get_kv("wa_no_tienen") or [])


def numero(lead, sin=()):
    """El celular en formato internacional, o '' si es un fijo, no se sabe o ya se probó y no tiene WhatsApp."""
    n = telefono.whatsapp(lead.get("phone"), lead.get("whatsapp"))
    return "" if n in sin else n


def numeros(rows):
    """Le agrega a cada empresa su número de WhatsApp: todo el panel usa este, así no hay dos maneras de armarlo."""
    sin = _sin() if rows else ()
    for l in rows:
        l["wa_num"] = numero(l, sin)
    return rows


def no_tiene(lead):
    """Lo probaste y WhatsApp dijo que ese número no existe: no se ofrece más, en ninguna pantalla."""
    n = numero(lead)
    if n:
        store.set_kv("wa_no_tienen", sorted(_sin() | {n})[-5000:])
    quitar(lead["id"])


def mensaje(lead, plan, p, s):
    """El mismo tono que los mails, más corto. Los textos salen de config.LINEAS, no de la IA."""
    neg, linea, revende = s["negocio"]["nombre"], ai._linea(p), plan["relacion"] == "revende"
    ellos = (plan.get("de_ellos") or "").strip().rstrip(".")
    ellos = ellos[:1].lower() + ellos[1:] if ai.DE_ELLOS.match(ellos) else ""
    link = emailbuild.make_links(lead, [p["id"]], "", s, "whatsapp")["productos"][str(p["id"])]
    precios = "precios mayoristas" if revende else "precios"
    uno = "Nos comunicamos de %s, %s." % (neg, linea["giro"])
    dos = ("Vimos que %s y consideramos que nuestra línea de %s puede resultarles útil." if ellos else "Queremos presentarles nuestra línea de %s%s.") % ((ellos, linea["que"]) if ellos else (linea["que"], ""))
    return "\n\n".join(x for x in (
        random.choice(["Buen día.", "Hola, buen día.", "Estimados, buen día."]) + " " + uno + " " + dos, linea["modelos"],
        "%s: %s" % (ai.lindo(p)["nombre"], link),
        random.choice(["Si les interesa, con gusto les enviamos %s. ¿Con quién podríamos coordinarlo?", "¿Podrían indicarnos quién está a cargo de las compras? Con gusto le enviamos %s."]) % precios) if x)


def texto_para(lead, s):
    """El mensaje formal con el que se abre el WhatsApp desde cualquier parte del panel. No gasta IA."""
    a = lead.get("analysis") or {}
    if (a.get("wa") or {}).get("texto"):
        return a["wa"]["texto"]
    f = a.get("filtro") or {}
    p = catalog.by_ids([x for x in [f.get("producto")] + (a.get("productos") or [])[:1] if x])[:1]
    if lead.get("tipo") != "cliente" or lead.get("source") == "Celular" or not p:
        return ""
    return mensaje(lead, {"relacion": f.get("relacion") or "usa", "de_ellos": f.get("de_ellos")}, p[0], s)


def _ids():
    return [i for i in store.get_kv("wa_lista") or []]


def _vigentes(ids):
    """Sale de la lista la que ya se contactó, se descartó o consiguió mail (a esa le escribe la campaña)."""
    if not ids:
        return []
    rows, sin = {r["id"]: r for r in store.select("pr_leads", [("id", "in", ids)])}, _sin()
    return [rows[i] for i in ids if i in rows and numero(rows[i], sin) and rows[i]["status"] == "analizado" and rows[i]["tipo"] == "cliente" and not rows[i].get("email")
            and not rows[i].get("do_not_contact") and rows[i].get("agenda") != "no" and ((rows[i].get("analysis") or {}).get("wa") or {}).get("texto")]


def candidatas(s, n):
    vistas = set(store.get_kv("wa_vistas") or []) | set(_ids())
    rows = store.select("pr_leads", [("tipo", "eq", "cliente"), ("score", "gte", int(s["envio"]["score_minimo"])), ("status", "eq", "analizado"), ("do_not_contact", "eq", False)],
                        order="score", desc=True, limit=1000, cols="id,name,email,phone,whatsapp,website,source,agenda,score,reviews")
    hechas, sin = contactos.ya_buscadas(), _sin()
    rows = [r for r in rows if r["id"] not in vistas and not r.get("email") and r.get("agenda") != "no" and r.get("source") not in ("Celular", "Simulador")
            and leads.nombre_ok(r.get("name")) and not leads.de_afuera(r) and numero(r, sin)]
    # primero las que ya se buscó y no tienen mail publicado: a las otras quizás les pueda escribir la campaña
    return [r["id"] for r in sorted(rows, key=lambda r: (contactos.falta(r, hechas), -(r["score"] or 0), -(r.get("reviews") or 0)))][:n]


def preparar(lead_id, s):
    """Filtra una empresa y, si pasa, le deja el mensaje escrito. El filtro es el mismo de los mails; como acá mirás vos antes de mandar,
    no se le exige que las pruebas sobren."""
    lead = store.one("pr_leads", [("id", "eq", lead_id)])
    store.set_kv("wa_vistas", ([i for i in store.get_kv("wa_vistas") or [] if i != lead_id] + [lead_id])[-3000:])
    if not lead or lead.get("email") or lead.get("status") != "analizado" or not numero(lead, _sin()):
        return False
    plan, prods = filtro.juzgar(lead, catalog.by_ids(((lead.get("analysis") or {}).get("productos") or [])[:4]), s, True)
    if plan["fallo"] == "compite":
        filtro.marcar(lead, plan["motivo"])
        return False
    if plan["fallo"] != "si" and plan["motivo"] != filtro.SIN_PRUEBAS:
        store.update_id("pr_leads", lead["id"], {"tipo": "descartar", "score": 20, "last_error": ("No encaja: %s" % plan["motivo"])[:300]})
        store.log("Dejé afuera a %s: %s" % (lead["name"], plan["motivo"]))
        return False
    p = next((p for p in prods if p["id"] == plan["producto"]), None) or (prods or [None])[0]
    if not p:
        return False
    ai.lindos([p])
    a = dict(lead.get("analysis") or {}, wa={"texto": mensaje(lead, plan, p, s), "producto": p["id"], "at": store.now_iso()})
    store.update_id("pr_leads", lead["id"], {"analysis": a})
    store.set_kv("wa_lista", [i for i in _ids() if i != lead["id"]] + [lead["id"]])
    return True


def paso(s):
    """En cada vuelta del reloj repone de a 2 lo que falte en la lista."""
    if not (s["envio"].get("activo") or s["recoleccion"].get("activo")) or cerebro.reciente("ia_descansa", minutes=20):
        return 0
    if store.count("pr_tasks", [("kind", "eq", "whatsapp"), ("status", "in", ["pendiente", "procesando"])]):
        return 0
    ids = _ids()
    vivas = [r["id"] for r in _vigentes(ids)]
    if vivas != ids:
        store.set_kv("wa_lista", vivas)
    nuevas = candidatas(s, min(2, LISTA - len(vivas))) if len(vivas) < LISTA else []
    for i in nuevas:
        store.insert("pr_tasks", {"kind": "whatsapp", "payload": {"lead_id": i}, "status": "pendiente", "tries": 0, "grp": "whatsapp", "created_at": store.now_iso()})
    return len(nuevas)


def mandados(dias=30, tope=40):
    """Los que ya tildaste, estén en la lista o los hayas mandado desde la Agenda. Sale del registro: es una sola verdad para todo el panel."""
    evs = [e for e in registro.vigentes(registro._todas(store.ago_iso(days=dias))) if e["hecho"].get("tipo") == "whatsapp"]
    por = {}
    for e in sorted(evs, key=lambda e: e["hecho"]["at"], reverse=True):
        por.setdefault(e["hecho"]["lead_id"], e)
    ids = list(por)[:tope]
    rows = {r["id"]: r for r in store.select("pr_leads", [("id", "in", ids)], cols="id,name,city,province,status")} if ids else {}
    return [{"id": i, "evento": por[i]["id"], "at": por[i]["hecho"]["at"], "resultado": por[i]["hecho"]["datos"].get("resultado"), "name": rows[i]["name"], "status": rows[i]["status"],
             "lugar": ", ".join(dict.fromkeys(x for x in (rows[i].get("city"), rows[i].get("province")) if x))} for i in ids if i in rows]


def volver(lead):
    """Se destildó: vuelve a la lista de pendientes, arriba de todo."""
    if ((lead.get("analysis") or {}).get("wa") or {}).get("texto"):
        store.set_kv("wa_lista", [lead["id"]] + [i for i in _ids() if i != lead["id"]])


def lista(s):
    out, ya = [], mandados()
    hoy = store.today_start_iso()
    for l in _vigentes(_ids()):
        a = l["analysis"]
        p = (catalog.by_ids([a["wa"]["producto"]]) or [None])[0]
        out.append({"id": l["id"], "name": l["name"], "lugar": ", ".join(dict.fromkeys(x for x in (l.get("city"), l.get("province")) if x)), "rubro": a.get("rubro") or l.get("types") or "",
                    "phone": l.get("phone") or "", "numero": numero(l), "texto": a["wa"]["texto"], "score": l.get("score"), "rating": l.get("rating"), "reviews": l.get("reviews"),
                    "motivo": (a.get("filtro") or {}).get("que_vende") or a.get("resumen") or "", "producto": {"name": ai.lindo(p)["nombre"], "img": p.get("img") or ""} if p else None})
    return {"lista": out, "mandados": ya, "hechos": sum(store.parse_iso(x["at"]) >= store.parse_iso(hoy) for x in ya), "meta": LISTA, "preparando": store.count("pr_tasks", [("kind", "eq", "whatsapp"), ("status", "in", ["pendiente", "procesando"])])}


def quitar(lead_id):
    store.set_kv("wa_lista", [i for i in _ids() if i != lead_id])
