"""Todas las acciones de /api/prospector?a=<accion>. Solo 'pin_status', 'login' y 'cron'
son públicas; el resto exige el token que se obtiene con el PIN."""
import csv
import io
import json
import re
import secrets
import time
from pathlib import Path

from . import ai, ajeno, auth, ayuda, buscador, carpetas, catalog, cerebro, contactos, emailbuild, filtro, leads, mercadolibre, registro, rubros, sources, stats, store, tasks, usuarios, whatsapp
from .config import BOT_NOMBRE, CLAVES, con_nombre, DEFAULT_SETTINGS, GOOGLE_MAPS_API_KEY, GOOGLE_TOPE_MES, GROQ_API_KEY, SMTP_USER

try:
    from . import mail
except ImportError:  # el template público no trae envío de mails
    mail = None

UI_DIR = Path(__file__).resolve().parent / "ui"
LIST_COLS = ("id,name,source,city,province,phone,email,website,maps_url,rating,reviews,types,status,tipo,score,"
             "do_not_contact,created_at,updated_at,contacted_at,last_error,search_id,agenda")
AGENDA_COLS = LIST_COLS + ",address,whatsapp,instagram,analysis,notes,destacado,foto,rubro_fuente"


class ApiError(Exception):
    def __init__(self, status, msg):
        super().__init__(msg)
        self.status, self.msg = status, msg


def _int(v, d=0):
    try:
        return int(v)
    except (TypeError, ValueError):
        return d


def _lead(id_):
    lead = store.one("pr_leads", [("id", "eq", _int(id_))])
    if not lead:
        raise ApiError(404, "No existe la empresa")
    return lead


# =========================================================================== acciones
def a_status(b, s):
    n = lambda table, *w: (lambda: store.count(table, list(w)))
    sts = ("nuevo", "enriquecido", "analizado", "borrador", "contactado", "respondio", "compro", "baja", "descartado")
    ems, tps = ("borrador", "aprobado", "enviado", "error"), ("cliente", "competidor", "descartar")
    r = store.parallel(
        **{"c_" + x: n("pr_leads", ("status", "eq", x)) for x in sts},
        **{"t_" + x: n("pr_leads", ("tipo", "eq", x), ("source", "neq", "Simulador")) for x in tps},
        **{"e_" + x: n("pr_emails", ("status", "eq", x)) for x in ems},
        hoy=n("pr_emails", ("status", "eq", "enviado"), ("sent_at", "gte", store.today_start_iso())),
        pend=tasks.pending_count, pausa=tasks.paused, cron=lambda: store.get_kv("ultimo_cron"), prods=lambda: len(catalog.products()),
        wa=lambda: len(whatsapp._ids()), quedan=lambda: sources.web_quedan() if sources.SERPER_API_KEY else None)
    return {
        "modo_db": store.mode(),
        "features": {"mail": mail is not None},
        "keys": {"groq": bool(GROQ_API_KEY), "google": bool(GOOGLE_MAPS_API_KEY or sources.SERPER_API_KEY), "web": sources.web_available(), "smtp": bool(mail and mail.configured()),
                 "supabase": store.mode() == "supabase"},
        "smtp_user": re.sub(r"^(.{2}).*(@.*)$", r"\1***\2", SMTP_USER) if (mail and mail.configured()) else "",
        "counts": {x: r["c_" + x] for x in sts}, "tipos": {x: r["t_" + x] for x in tps}, "emails": {x: r["e_" + x] for x in ems},
        "enviados_hoy": r["hoy"], "pendientes": r["pend"], "pausada": r["pausa"], "ultimo_cron": r["cron"],
        "google": dict(sources.google_uso(), tope=GOOGLE_TOPE_MES) if GOOGLE_MAPS_API_KEY else None,
        "settings": s, "defaults": DEFAULT_SETTINGS, "provincias": sources.PROVINCIAS, "productos": r["prods"], "busquedas_gratis": r["quedan"], "whatsapp": r["wa"],
    }


def a_settings_save(b, s):
    sec = b.get("section")
    if sec not in DEFAULT_SETTINGS:
        raise ApiError(400, "Sección inválida")
    base = s[sec] if b.get("merge") else DEFAULT_SETTINGS[sec]  # merge: cambia solo lo que viene
    val = dict(base, **{k: v for k, v in (b.get("value") or {}).items() if k in DEFAULT_SETTINGS[sec]})
    store.save_settings(sec, val)
    if sec == "envio" and val.get("activo") != s[sec].get("activo"):
        store.set_kv("campania_frenada", None)
        store.log("Envío automático %s (modo %s)" % ("ACTIVADO" if val.get("activo") else "apagado", val.get("modo")))
    return {"ok": True, "settings": store.get_settings()}


def a_catalog(b, s):
    return {"productos": catalog.products(force=bool(b.get("refresh")))}


def a_suggest(b, s):
    obj = (b.get("objetivo") or s["busqueda"]["objetivo"]).strip()
    return ai.suggest(obj, s)


def a_search_start(b, s):
    obj = (b.get("objetivo") or "").strip() or s["busqueda"]["objetivo"]
    queries = [q.strip() for q in b.get("queries") or [] if q.strip()][:20]
    keywords = [k.strip() for k in b.get("keywords") or [] if k.strip()][:12]
    zones = [z for z in b.get("zones") or [] if z][:24] or ["Argentina"]
    srcs = [x for x in b.get("sources") or [] if x in ("google", "osm", "web", "datos")]
    if "google" in srcs and not (GOOGLE_MAPS_API_KEY or sources.SERPER_API_KEY):
        srcs.remove("google")
    if "web" in srcs and not sources.web_available():
        srcs.remove("web")
    if not srcs:
        raise ApiError(400, "Elegí al menos una fuente disponible.")
    if not queries and not keywords:
        raise ApiError(400, "Escribí al menos una búsqueda.")
    for x in store.select("pr_searches", [("status", "eq", "corriendo"), ("created_at", "gte", store.ago_iso(minutes=10))], limit=20):
        if (x["objetivo"], x["queries"], x["zones"], x["sources"]) == (obj, queries, zones, srcs):
            return {"search": x, "tareas": 0, "repetida": True}  # se tocó Buscar más de una vez
    srch = store.insert("pr_searches", {"objetivo": obj, "queries": queries, "zones": zones, "sources": srcs, "status": "corriendo",
                                        "found": 0, "nuevos": 0, "created_at": store.now_iso()})
    grp, n = "s%s" % srch["id"], 0
    for z in zones:
        if "google" in srcs:
            for q in queries:
                tasks.enqueue("search", {"search_id": srch["id"], "source": "google", "query": q, "zone": z,
                                         "max": _int(b.get("max"), s["busqueda"]["max_por_consulta"]),
                                         "auto_analyze": b.get("auto_analyze", True)}, grp)
                n += 1
        if "web" in srcs:
            for q in queries:
                tasks.enqueue("search", {"search_id": srch["id"], "source": "web", "query": q, "zone": z, "max": 20,
                                         "auto_analyze": b.get("auto_analyze", True)}, grp)
                n += 1
        if "osm" in srcs:
            tasks.enqueue("search", {"search_id": srch["id"], "source": "osm", "query": obj, "keywords": keywords or queries[:4],
                                     "zone": z, "auto_analyze": b.get("auto_analyze", True)}, grp)
            n += 1
    if "datos" in srcs:
        for kw in (keywords or queries[:2])[:4]:
            # una sola lectura por palabra: el listado es nacional y se filtra por provincia al leerlo
            tasks.enqueue("search", {"search_id": srch["id"], "source": "datos", "query": kw, "zones": zones,
                                     "auto_analyze": b.get("auto_analyze", True)}, grp)
            n += 1
    return {"search": srch, "tareas": n}


def a_page_import(b, s):
    url = ajeno.link(b.get("url"))
    if not url:
        raise ApiError(400, "Pegá la dirección completa de la página (https://…).")
    srch = store.insert("pr_searches", {"objetivo": b.get("objetivo") or s["busqueda"]["objetivo"], "queries": ["Página: " + url[:120]],
                                        "zones": [], "sources": ["pagina"], "status": "corriendo", "found": 0, "nuevos": 0, "created_at": store.now_iso()})
    tasks.enqueue("page", {"url": url, "search_id": srch["id"], "auto_analyze": True}, "s%s" % srch["id"])
    return {"search": srch}


def a_searches(b, s):
    return {"searches": store.select("pr_searches", order="id", desc=True, limit=50)}


def a_import(b, s):
    rows = b.get("rows") or []
    if not rows:
        raise ApiError(400, "El archivo está vacío.")
    label = (b.get("source") or "Importado").strip()[:40]
    found, mapping = sources.parse_table(rows[:1000], label)
    # Las planillas largas llegan en tandas: la primera crea la búsqueda y las demás siguen sobre esa.
    srch = store.one("pr_searches", [("id", "eq", _int(b["search_id"]))]) if b.get("search_id") else None
    srch = srch or store.insert("pr_searches", {"objetivo": (b.get("objetivo") or s["busqueda"]["objetivo"]), "queries": ["Archivo: " + label],
                                                "zones": [], "sources": ["archivo"], "status": "corriendo", "found": 0, "nuevos": 0,
                                                "created_at": store.now_iso()})
    nuevas = leads.upsert_many([dict(f, search_id=srch["id"]) for f in found])
    if b.get("auto_analyze", True):
        tasks.enqueue_analysis(nuevas, "s%s" % srch["id"])
    store.update_id("pr_searches", srch["id"], {"found": (srch.get("found") or 0) + len(found), "nuevos": (srch.get("nuevos") or 0) + len(nuevas),
                                                "status": "corriendo"})
    table = [r for r in rows[:30] if any(str(c or "").strip() for c in r)]
    cab = next((r for r in table[:10] if len(sources.map_columns([str(c or "") for c in r])) >= 2), table[0] if table else [])
    return {"leidas": len(found), "nuevas": len(nuevas), "columnas": mapping, "cabecera": cab, "search_id": srch["id"]}


def _lead_filters(b):
    w = [("source", "neq", "Simulador")]
    if b.get("tipo"):
        w.append(("tipo", "eq", b["tipo"]) if b["tipo"] != "sin" else ("tipo", "is", None))
    if b.get("status"):
        w.append(("status", "eq", b["status"]))
    if b.get("q"):
        w.append(("name", "ilike", "%" + b["q"].strip() + "%"))
    if b.get("min_score"):
        w.append(("score", "gte", _int(b["min_score"])))
    if b.get("con_mail"):
        w.append(("email", "neq", ""))
    if b.get("search_id"):
        w.append(("search_id", "eq", _int(b["search_id"])))
    return w


def _con_contactos(rows):
    """Le agrega a cada empresa qué se le mandó y cuándo: de ahí salen los tildes de todo el panel."""
    r = registro.resumen([l["id"] for l in rows])
    for l in rows:
        l["contactos"] = r.get(l["id"]) or {}
    return whatsapp.numeros(rows)


def a_leads(b, s):
    w = _lead_filters(b)
    page, per = max(_int(b.get("page"), 1), 1), min(max(_int(b.get("per"), 50), 10), 200)
    order = {"score": "score", "nuevos": "id", "nombre": "name", "actualizados": "updated_at"}.get(b.get("sort"), "score")
    rows = store.select("pr_leads", w, order=order, desc=order != "name", limit=per, offset=(page - 1) * per, cols=LIST_COLS)
    _con_contactos(rows)
    return {"leads": rows, "total": store.count("pr_leads", w), "page": page, "per": per}


def a_lead(b, s):
    lead = _lead(b.get("id"))
    lead["emails_list"] = store.select("pr_emails", [("lead_id", "eq", lead["id"])], order="id", desc=True)
    ai.clean_analysis(lead.get("analysis"))
    lead["productos"] = catalog.by_ids((lead.get("analysis") or {}).get("productos") or [])
    lead["token"] = leads.token(lead)
    lead["wa_texto"] = whatsapp.texto_para(lead, s)
    lead["carpeta"] = carpetas.de(lead["id"])
    _con_contactos([lead])
    return {"lead": lead}


def a_lead_update(b, s):
    lead = _lead(b.get("id"))
    allowed = {"notes", "tipo", "status", "email", "do_not_contact", "phone", "website", "name", "score"}
    fields = {k: v for k, v in (b.get("fields") or {}).items() if k in allowed}
    if fields.get("do_not_contact"):
        store.update("pr_emails", [("lead_id", "eq", lead["id"]), ("status", "in", ["borrador", "aprobado"])], {"status": "cancelado"})
    return {"lead": store.update_id("pr_leads", lead["id"], fields)}


def a_leads_bulk(b, s):
    ids = [_int(i) for i in (b.get("ids") or []) if _int(i)][:500]
    act = b.get("action")
    n = 0
    for i in ids:
        if act == "analyze":
            tasks.enqueue("analyze", {"lead_id": i})
        elif act == "draft":
            tasks.enqueue("draft", {"lead_id": i, "kind": "inicial"})
        elif act == "discard":
            store.update_id("pr_leads", i, {"status": "descartado"})
        elif act == "dnc":
            store.update_id("pr_leads", i, {"do_not_contact": True})
            store.update("pr_emails", [("lead_id", "eq", i), ("status", "in", ["borrador", "aprobado"])], {"status": "cancelado"})
        elif act == "competidor":
            filtro.corregir(_lead(i), "compite")
        elif act == "cliente":
            filtro.corregir(_lead(i), "si")
        elif act == "delete":
            store.delete("pr_emails", [("lead_id", "eq", i)])
            store.delete("pr_leads", [("id", "eq", i)])
        else:
            raise ApiError(400, "Acción inválida")
        n += 1
    return {"ok": True, "n": n, "pendientes": tasks.pending_count()}


def a_leads_export(b, s):
    rows = store.select("pr_leads", _lead_filters(b), order="score", desc=True, limit=20000)
    out = io.StringIO()
    cols = ["name", "tipo", "score", "status", "email", "phone", "website", "city", "province", "address", "types", "source", "maps_url"]
    w = csv.writer(out)
    w.writerow(cols + ["resumen", "productos_recomendados"])
    seguro = registro.limpiar_celda  # un nombre que empieza con = se abriría como fórmula en Excel
    for r in rows:
        a = r.get("analysis") or {}
        w.writerow([seguro(r.get(c) or "") for c in cols] + [seguro(a.get("resumen", "")), seguro(", ".join(p["name"] for p in catalog.by_ids(a.get("productos") or [])))])
    return {"csv": "\ufeff" + out.getvalue()}


def a_tick(b, s):
    return tasks.tick(budget_s=min(_int(b.get("budget"), 25), 45))


def a_tasks(b, s):
    return {"pendientes": tasks.pending_count(),
            "errores": store.select("pr_tasks", [("status", "eq", "error")], order="id", desc=True, limit=20)}


def a_tasks_clear(b, s):
    store.update("pr_tasks", [("status", "in", ["pendiente", "procesando"])], {"status": "cancelada"})
    tasks.set_paused(False)
    return {"ok": True}


def a_queue_pause(b, s):
    tasks.set_paused(b.get("on"))
    return {"pausada": bool(b.get("on")), "pendientes": tasks.pending_count()}


def a_competitors(b, s):
    rows = store.select("pr_leads", [("tipo", "eq", "competidor"), ("source", "neq", "Simulador")], order="reviews", desc=True, limit=500)
    for r in rows:
        r.pop("site_text", None)
    rep = store.select("pr_reports", [("kind", "eq", "competencia")], order="id", desc=True, limit=1)
    return {"competidores": rows, "informe": rep[0] if rep else None}


def a_report(b, s):
    rows = store.select("pr_leads", [("tipo", "eq", "competidor"), ("source", "neq", "Simulador")], order="reviews", desc=True, limit=60)
    if not rows:
        raise ApiError(400, "Todavía no hay competidores detectados. Buscá y analizá empresas primero.")
    content = ai.competitor_report(rows, s)
    return {"informe": store.insert("pr_reports", {"kind": "competencia", "content": content, "created_at": store.now_iso()})}


# ---------- mails ----------
def a_emails(b, s):
    w = [("status", "eq", b["status"])] if b.get("status") else [("status", "neq", "prueba")]
    rows = store.select("pr_emails", w, order="id", desc=True, limit=min(_int(b.get("limit"), 100), 500))
    names = {}
    ids = list({r["lead_id"] for r in rows})
    for i in range(0, len(ids), 150):
        for l in store.select("pr_leads", [("id", "in", ids[i:i + 150])], cols="id,name,city,province,score"):
            names[l["id"]] = l
    for r in rows:
        r["lead"] = names.get(r["lead_id"])
    return {"emails": rows}


def a_email(b, s):
    em = store.one("pr_emails", [("id", "eq", _int(b.get("id")))])
    if not em:
        raise ApiError(404, "No existe el mail")
    lead = _lead(em["lead_id"])
    html, text, links = emailbuild.render(lead, em, s)
    return {"email": em, "lead": {k: lead.get(k) for k in ("id", "name", "email", "emails", "city", "province", "score", "tipo")},
            "html": html, "text": text, "links": links}


def a_email_update(b, s):
    em = store.one("pr_emails", [("id", "eq", _int(b.get("id")))])
    if not em or em["status"] == "enviado":
        raise ApiError(400, "Ese mail no se puede editar.")
    allowed = {"subject", "body", "products", "wa_text", "to_addr", "status"}
    f = {k: v for k, v in (b.get("fields") or {}).items() if k in allowed}
    if "status" in f and f["status"] not in ("borrador", "aprobado", "cancelado"):
        raise ApiError(400, "Estado inválido")
    return {"email": store.update_id("pr_emails", em["id"], f)}


def a_email_regen(b, s):
    em = store.one("pr_emails", [("id", "eq", _int(b.get("id")))])
    if not em or em["status"] == "enviado":
        raise ApiError(400, "Ese mail no se puede regenerar.")
    lead = _lead(em["lead_id"])
    a = lead.get("analysis") or {}
    cand = catalog.by_ids(list(dict.fromkeys((a.get("productos") or []) + (em.get("products") or []))))
    try:
        out = ai.write_email(lead, a, cand, em.get("kind"), s, bool(b.get("estricto")))
    except (ai.NoEncaja, ai.Compite) as e:
        return {"email": em, "revisado": False, "no_encaja": str(e)}
    prods = (out["productos"] or [p["id"] for p in cand])[:max(1, int(s["envio"].get("productos_por_mail") or 1))]
    return {"email": store.update_id("pr_emails", em["id"], {"subject": out["subject"], "body": out["body"], "wa_text": out["wa_text"], "products": prods}), "revisado": out["revisado"]}


def a_draft_now(b, s):
    lead = _lead(b.get("id"))
    if lead.get("do_not_contact"):
        raise ApiError(400, "Esta empresa está marcada para no contactar.")
    if not lead.get("analysis"):
        tasks.analyze_lead(lead["id"], s)
        lead = _lead(lead["id"])
    return {"email": emailbuild.make_draft(lead, b.get("kind") or "inicial", s)}


def a_analyze_now(b, s):
    lead = _lead(b.get("id"))
    if b.get("refetch"):
        store.update_id("pr_leads", lead["id"], {"site_text": None})
    tasks.analyze_lead(lead["id"], s)
    return a_lead({"id": lead["id"]}, s)


def a_contacto(b, s):
    """Busca el mail y el teléfono de una empresa ahora. Con probar=true muestra lo que encontró sin guardarlo."""
    lead = _lead(b.get("id"))
    if not contactos.disponible():
        raise ApiError(400, "No quedan búsquedas gratis por hoy.")
    vistos = []
    out, pistas = contactos.procesar(lead["id"], guardar=not b.get("probar"), vistos=vistos)
    if not b.get("probar") and out.get("site_text"):
        tasks.enqueue_analysis([lead], "contactos")
    return {"hallado": {k: v for k, v in out.items() if k != "site_text"}, "pistas": pistas, **({"vistos": vistos} if b.get("probar") else {})}


def a_contactos_buscar(b, s):
    """Pone en cola las que faltan, de a tandas."""
    return {"en_cola": tasks.contactos_step(s, min(max(_int(b.get("n"), 40), 1), 80))}


def a_registro(b, s):
    """Todo lo que pasó, del más nuevo al más viejo. Con lead_id, solo lo de esa empresa."""
    if b.get("lead_id"):
        evs = sorted(registro.de_empresa(_int(b["lead_id"])), key=lambda e: (e["hecho"].get("at") or "", e["id"]), reverse=True)
        fuera = registro.anuladas(evs)
        return {"items": [dict(e, anulado=e["id"] in fuera) for e in evs], "total": len(evs), "contactos": registro.resumen([_int(b["lead_id"])]).get(_int(b["lead_id"])) or {}}
    if _int(b.get("page"), 1) == 1:
        try:
            registro.completar()
        except Exception as e:
            store.log("Registro: %s" % str(e)[:150], "warn")
    return registro.listar(_int(b.get("dias"), 30), str(b.get("grupo") or ""), str(b.get("q") or "").strip(), max(_int(b.get("page"), 1), 1))


def a_registro_anotar(b, s):
    """Lo que hiciste vos: WhatsApp, llamada, visita o una nota suelta."""
    lead, canal, res = _lead(b.get("id")), b.get("canal"), b.get("resultado") or None
    texto = (b.get("texto") or "").strip()[:4000]
    if canal not in ("whatsapp", "llamada", "visita", "nota") or (res and res not in registro.RESULTADOS):
        raise ApiError(400, "Elegí cómo fue el contacto.")
    if b.get("listo"):  # tildaste que mandaste el mensaje que ya estaba escrito
        texto = texto or whatsapp.texto_para(lead, s)
    if not texto and not res and not b.get("listo"):
        raise ApiError(400, "Contá qué pasó, aunque sea en una línea.")
    ev = registro.anotar(lead, canal, "vos", "vos:%s:%s" % (store.now_iso(), secrets.token_hex(4)), texto=texto, resultado=res,
                         nota=_nota_wa(lead) if b.get("listo") else None if texto else registro.RESULTADOS[res] + ".")
    if canal == "whatsapp" and ev:
        whatsapp.quitar(lead["id"])
    if canal != "nota":
        f = {"agenda": "contactado"} if lead.get("agenda") != "no" else {}
        if lead.get("status") not in ("respondio", "baja", "compro"):
            f["status"] = "contactado" if res in (None, "no_atendio") else "respondio"
            f["contacted_at" if f["status"] == "contactado" else "replied_at"] = store.now_iso()
        if res != "no_atendio":  # ya lo contactaste vos: que no le caiga además un mail automático
            _frenar_mails(lead["id"], "Ya lo contactaste vos")
        if f:
            store.update_id("pr_leads", lead["id"], f)
    return a_registro({"lead_id": lead["id"]}, s) if ev else {"items": [], "total": 0}


def _nota_wa(lead):
    p = (catalog.by_ids([((lead.get("analysis") or {}).get("wa") or {}).get("producto") or ((lead.get("analysis") or {}).get("filtro") or {}).get("producto")]) or [None])[0]
    return "Le mandaste el WhatsApp" + (" ofreciéndole: %s." % ai.lindo(p)["nombre"].lower() if p else ".")


def _frenar_mails(lead_id, por):
    store.update("pr_emails", [("lead_id", "eq", lead_id), ("status", "in", ["borrador", "aprobado"])], {"status": "cancelado", "error": por})


def a_registro_anular(b, s):
    """Destildar: no borra el renglón (el registro no se edita), anota que no fue y la empresa vuelve a como estaba."""
    lead = _lead(b.get("id"))
    evs = registro.de_empresa(lead["id"])
    ev = next((e for e in registro.vigentes(evs) if e["id"] == _int(b.get("evento"))), None)
    if not ev or ev["hecho"].get("quien") != "vos" or ev["hecho"]["tipo"] not in ("whatsapp", "llamada", "visita", "nota", "compra"):
        raise ApiError(400, "Eso no se puede destildar.")
    registro.anotar(lead, "anulada", "vos", "anula:%s" % ev["id"], nota="Destildaste: %s." % registro.NOMBRES[ev["hecho"]["tipo"]].lower(), anula=ev["id"])
    evs = [e["hecho"] for e in registro.vigentes(registro.de_empresa(lead["id"]))]
    quedan = [h["tipo"] for h in evs]
    if lead.get("status") == "compro" and "compra" not in quedan and any(t in registro.CONTACTO + ("respuesta",) for t in quedan):  # vuelve a la etapa anterior
        hablaron = "respuesta" in quedan or any(h["datos"].get("resultado") in ("hable", "interesa", "no_interesa", "despues") for h in evs)
        lead = store.update_id("pr_leads", lead["id"], {"status": "respondio" if hablaron else "contactado"})
    elif lead.get("status") in ("contactado", "respondio", "compro") and not any(t in registro.CONTACTO + ("respuesta", "compra") for t in quedan):
        f = {"status": "analizado" if lead.get("tipo") else "nuevo", "contacted_at": None, "replied_at": None}
        if lead.get("agenda") == "contactado":
            f["agenda"] = "si" if lead.get("source") in ("Celular", "Manual") else None
        lead = store.update_id("pr_leads", lead["id"], f)
        whatsapp.volver(lead)
    return a_registro({"lead_id": lead["id"]}, s)


def a_compra(b, s):
    """Te compró: la tarjeta pasa a cliente y queda anotado qué se llevó."""
    lead = _lead(b.get("id"))
    prods = catalog.by_ids(b.get("productos") or [])
    que = ", ".join([ai.lindo(p)["nombre"] for p in prods] + [x for x in [" ".join(str(b.get("que") or "").split())[:300]] if x])
    if not que:
        raise ApiError(400, "Elegí o escribí qué te compró.")
    registro.anotar(lead, "compra", "vos", "compra:%s:%s" % (store.now_iso(), secrets.token_hex(3)), texto=que, nota="Compró: %s." % que.rstrip("."), productos=[p["name"] for p in prods])
    store.update_id("pr_leads", lead["id"], dict({"status": "compro"}, **({"agenda": "contactado"} if lead.get("agenda") != "no" else {})))
    _frenar_mails(lead["id"], "Ya te compró")
    whatsapp.quitar(lead["id"])
    return a_registro({"lead_id": lead["id"]}, s)


def _carpetas(f):
    try:
        f()
    except ValueError as e:
        raise ApiError(400, str(e))
    return {"carpetas": carpetas.todas()}


def a_carpetas(b, s):
    return {"carpetas": carpetas.todas()}


def a_carpeta_guardar(b, s):
    out = {}
    r = _carpetas(lambda: out.update(id=carpetas.guardar(b.get("nombre"), b.get("id"))))
    return dict(r, **out)


def a_carpeta_borrar(b, s):
    return _carpetas(lambda: carpetas.borrar(str(b.get("id") or "")))


def a_carpeta_meter(b, s):
    """Guarda una tarjeta en una carpeta (o la saca, sin carpeta). Con nombre, crea la carpeta y la guarda en el mismo toque."""
    lead, out = _lead(b.get("id")), {}

    def f():
        out["carpeta"] = carpetas.guardar(b["nombre"]) if b.get("nombre") else b.get("carpeta") or None
        carpetas.meter(lead["id"], out["carpeta"])
    return dict(_carpetas(f), **out)


def a_whatsapp_lista(b, s):
    """Las empresas de hoy para escribirles vos por WhatsApp, con el mensaje listo."""
    return whatsapp.lista(s)


def a_whatsapp_quitar(b, s):
    lead = _lead(b.get("id"))
    whatsapp.no_tiene(lead) if b.get("no_tiene") else whatsapp.quitar(lead["id"])
    return whatsapp.lista(s)


def a_registro_notas(b, s):
    """Pide los resúmenes que falten sin hacer esperar a quien anotó. Sin cupo de IA, se escriben en la próxima vuelta."""
    try:
        return {"notas": registro.poner_notas(4)}
    except Exception:
        return {"notas": 0}


def a_registro_toque(b, s):
    """Tocaste WhatsApp o Llamar desde el panel. No prueba que hayas hablado: por eso no cuenta como contacto."""
    lead, canal = _lead(b.get("id")), "WhatsApp" if b.get("canal") == "whatsapp" else "Llamada"
    registro.intentar(lead, "abrio", "vos", "abrio:%s:%s" % (canal, store.now_iso()[:15]), texto=str(b.get("texto") or "")[:1000], canal=canal,
                      nota="Abriste WhatsApp con un mensaje listo." if canal == "WhatsApp" else "Tocaste Llamar.")
    return {"ok": True}


def a_registro_verificar(b, s):
    gmail = None
    if mail and mail.configured():
        registro.completar()
        gmail = mail.enviados_ids()
    return {"verificado": registro.verificar(gmail)}


def a_registro_export(b, s):
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(registro.COLUMNAS)
    for f in registro.filas(_int(b.get("dias"), 0)):
        w.writerow([registro.limpiar_celda(x) for x in f])
    return {"csv": "\ufeff" + out.getvalue()}


def a_filtrar(b, s):
    """Con id, muestra si esa empresa es competencia y por qué, sin tocar nada. Sin id, repasa a todas las que figuran como clientes."""
    if b.get("id"):
        lead = _lead(b["id"])
        sitio = filtro.adentro_de_su_sitio(lead)
        f = {} if sitio else filtro.juzgar(lead, catalog.by_ids((lead.get("analysis") or {}).get("productos") or []), s, True)[0]
        return {"name": lead["name"], "por_su_web": filtro.por_su_web(lead), "adentro_de_su_sitio": sitio, "juicio": f}
    return {"fuera": filtro.repasar()}


def a_filtro_corregir(b, s):
    """Vos decís qué es: queda marcado y el filtro lo usa de ejemplo de ahí en más."""
    if b.get("fallo") not in ("compite", "no", "si"):
        raise ApiError(400, "Elegí si es competencia, si no es cliente o si sí lo es.")
    return {"lead": filtro.corregir(_lead(b.get("id")), b["fallo"], b.get("por"))}


def a_rubros(b, s):
    """Los rubros que busca solo, con lo que rindió cada uno."""
    rend = cerebro.rendimiento(s)
    out = []
    for r in rubros.todos():
        xs = [rend.get(q) or {"n": 0, "ok": 0} for q, _ in r["buscar"]]
        out.append({"rubro": r["rubro"], "activo": r["activo"], "propio": bool(r.get("propio")), "n": sum(x["n"] for x in xs), "ok": sum(x["ok"] for x in xs),
                    "buscar": [{"q": q, "zona": z, "n": x["n"], "ok": x["ok"]} for (q, z), x in zip(r["buscar"], xs)],
                    "productos": [{"id": p["id"], "name": p["name"], "img": p.get("img")} for p in rubros.productos(r, por_linea=2, tope=8)]})
    return {"rubros": out}


def a_rubro_agregar(b, s):
    t = (b.get("texto") or "").strip()
    if len(t) < 3:
        raise ApiError(400, "Escribí qué tipo de empresa querés buscar.")
    try:
        r = rubros.agregar(t, s)
    except ValueError as e:
        raise ApiError(400, str(e))
    return dict(a_rubros(b, s), nuevo=r["rubro"])


def a_rubro_cambiar(b, s):
    if b.get("borrar"):
        rubros.borrar(b.get("rubro"))
    else:
        rubros.prender(b.get("rubro"), bool(b.get("activo")))
    return a_rubros(b, s)


def _need_mail():
    if mail is None:
        raise ApiError(400, "Esta versión no incluye envío de mails.")


def a_email_send(b, s):
    _need_mail()
    try:
        return mail.send_email(_int(b.get("id")), s)
    except (RuntimeError, ValueError) as e:
        raise ApiError(400, str(e))


def a_email_test(b, s):
    _need_mail()
    to = [x.strip() for x in re.split(r"[,;\s]+", b.get("to") or "") if "@" in x][:10]
    if not to:
        raise ApiError(400, "Poné al menos un mail de destino.")
    try:
        for t in to:
            mail.send_email(_int(b.get("id")), s, test_to=t)
    except Exception as e:
        store.log("Falló el envío a %s: %s" % (t, str(e)[:200]), "error")
        raise ApiError(400, "No se pudo enviar a %s: %s" % (t, str(e)[:200]))
    store.log("Enviado desde el simulador o como copia a " + ", ".join(to))
    return {"ok": True, "enviados": to}


def a_mail_report(b, s):
    _need_mail()
    try:
        return {"desde": SMTP_USER, "envios": mail.delivery_report()}
    except Exception as e:
        raise ApiError(400, "No pude revisar la casilla: %s" % str(e)[:200])


def a_mail_custom(b, s):
    """Mail escrito a mano: con preview devuelve cómo queda; sin preview lo manda a las direcciones indicadas."""
    _need_mail()
    subject, body = (b.get("subject") or "").strip()[:200], (b.get("body") or "").strip()[:8000]
    prods = [p["id"] for p in catalog.by_ids((b.get("productos") or [])[:6])]
    lead = {"id": 0, "name": "Mail a mano"}
    em = {"kind": "libre", "campaign": "mail-a-mano", "estilo": "diseno" if b.get("diseno") else "personal", "subject": " ".join(subject.split()), "body": body, "products": prods,
          "wa_text": (b.get("wa_text") or "").strip()[:300] or "Hola! Recibí un mail de %s y quiero hacer una consulta." % s["negocio"]["nombre"]}
    if b.get("preview"):
        return {"html": emailbuild.render(lead, em, s)[0]}
    raw = [x for x in re.split(r"[,;\s]+", (b.get("to") or "").lower()) if x]
    malos = [x for x in raw if not re.match(r"^[^@\s<>]+@[^@\s<>]+\.[^@\s<>]+$", x)]
    if malos:
        raise ApiError(400, "Este mail no parece válido: %s" % ", ".join(malos)[:120])
    to = list(dict.fromkeys(raw))
    if not to or len(to) > 10:
        raise ApiError(400, "Poné entre 1 y 10 mails de destino.")
    if not em["subject"] or not body:
        raise ApiError(400, "Falta el asunto o el texto.")
    bajas = [x["email"] for x in store.select("pr_leads", [("email", "in", to), ("do_not_contact", "eq", True)])]
    if bajas:
        raise ApiError(400, "Pidieron no recibir más mails: %s" % ", ".join(bajas))
    try:
        salieron = mail.send_custom(lead, em, s, to)
    except Exception as e:
        raise ApiError(400, "No se pudo enviar: %s" % str(e)[:200])
    store.log("Mail a mano enviado a %s: %s" % (", ".join(to), em["subject"]))
    for t, mid in salieron or []:
        for x in store.select("pr_leads", [("email", "eq", t), ("source", "neq", "Simulador")], limit=1):
            registro.intentar(x, "mano", "vos", "mano:" + mid, asunto=em["subject"], texto=body, para=t, message_id=mid, productos=[p["name"] for p in catalog.by_ids(prods)])
    return {"ok": True, "enviados": to}


def a_mail_test(b, s):
    _need_mail()
    ok, msg = mail.test_connection()
    return {"ok": ok, "msg": msg}


def a_check_replies(b, s):
    _need_mail()
    return mail.check_replies()


def a_campaign(b, s):
    """Estado de la campaña; con run=True antes da un paso (respeta apagado, horario y topes)."""
    _need_mail()
    if b.get("seguir"):
        store.set_kv("campania_frenada", None)
        store.log("Campaña: se decidió seguir pese a los rebotes")
    hizo = mail.autopilot_step(s) if b.get("run") else None
    return dict(mail.campaign_state(s), hizo=hizo)


def a_autopilot_run(b, s):
    """Ejecuta UN paso del piloto ahora (respeta todo: si está apagado no hace nada)."""
    _need_mail()
    return mail.autopilot_step(s)


def a_stats(b, s):
    return stats.mail_stats(days=_int(b.get("days"), 30) if b.get("days") not in (None, "", 0, "0") else None)


def a_log(b, s):
    return {"log": store.select("pr_log", order="id", desc=True, limit=100)}


# ---------- simulador ----------
def a_sim_generate(b, s):
    """Empresa ficticia + intereses concretos -> análisis + borrador. Nunca entra al piloto automático."""
    name = (b.get("name") or "").strip() or "Empresa de prueba"
    site_text = ""
    if b.get("website"):
        try:
            site_text = leads.scrape(b["website"]).get("site_text", "")
        except Exception:
            site_text = ""
    interes = (b.get("intereses") or "").strip()
    lead = store.insert("pr_leads", {
        "dedupe_key": "sim:%s:%s" % (leads.slugify(name), store.now_iso()), "name": name, "source": "Simulador",
        "city": b.get("city") or "", "province": b.get("province") or "", "types": b.get("rubro") or "",
        "rubro_fuente": b.get("rubro") or "", "website": b.get("website") or "", "email": "",
        "site_text": ("Intereses y contexto: %s\n%s" % (interes, site_text)).strip(), "status": "prueba",
        "do_not_contact": False, "created_at": store.now_iso(), "updated_at": store.now_iso()})
    s2 = json.loads(json.dumps(s))
    if b.get("tono"):
        s2["negocio"]["tono"] = b["tono"]
    if b.get("n_productos"):
        s2["envio"]["productos_por_mail"] = max(1, min(_int(b["n_productos"], 3), 6))
    analysis = ai.analyze(lead, b.get("objetivo") or s["busqueda"]["objetivo"], s2)
    if b.get("productos"):
        analysis["productos"] = [p["id"] for p in catalog.by_ids(b["productos"])]
    lead = store.update_id("pr_leads", lead["id"], {"analysis": analysis, "tipo": analysis["tipo"], "score": analysis["score"]})
    variants = []
    for _ in range(max(1, min(_int(b.get("variantes"), 1), 3))):
        em = emailbuild.make_draft(lead, b.get("kind") or "inicial", s2)
        em = dict(store.update_id("pr_emails", em["id"], {"status": "prueba", "campaign": "prueba"}), revisado=em["revisado"])
        html, text, links = emailbuild.render(lead, em, s)
        variants.append({"email": em, "html": html, "links": links})
    store.update_id("pr_leads", lead["id"], {"status": "prueba"})
    return {"lead": lead, "analysis": analysis, "productos": catalog.by_ids(analysis.get("productos") or []), "variantes": variants}


def a_sim_history(b, s):
    rows = store.select("pr_leads", [("source", "eq", "Simulador")], order="id", desc=True, limit=30,
                        cols="id,name,types,city,province,score,tipo,created_at")
    return {"sims": rows}


def a_sim_analyze_url(b, s):
    url = (b.get("url") or "").strip()
    if not url:
        raise ApiError(400, "Pegá la web de la empresa.")
    info = leads.scrape(url)
    fake = {"name": b.get("name") or leads.domain_of(url) or url, "website": url, "site_text": info.get("site_text", ""), "source": "Simulador"}
    a = ai.analyze(fake, b.get("objetivo") or s["busqueda"]["objetivo"], s)
    return {"analysis": a, "productos": catalog.by_ids(a.get("productos") or []), "emails": info.get("emails", []),
            "whatsapp": info.get("whatsapp"), "instagram": info.get("instagram"), "leido": (info.get("site_text") or "")[:600]}


def a_sim_reply(b, s):
    msg = (b.get("mensaje") or "").strip()
    if not msg:
        raise ApiError(400, "Pegá el mensaje del cliente.")
    lead = _lead(b["lead_id"]) if b.get("lead_id") else {"name": b.get("name") or ""}
    out = ai.reply_draft(msg, lead, s)
    out["productos_info"] = catalog.by_ids(out.get("productos") or [])
    return out


def a_sim_clear(b, s):
    sims = store.select("pr_leads", [("source", "eq", "Simulador")], cols="id", limit=2000)
    for r in sims:
        store.delete("pr_emails", [("lead_id", "eq", r["id"])])
    store.delete("pr_leads", [("source", "eq", "Simulador")])
    return {"ok": True, "borrados": len(sims)}


# ---------- agenda (tarjetero) ----------
COLUMNS = ("sugeridos", "agenda", "contactado", "descartado")


def _col_where(col, b, s):
    if col == "todas":
        w = [("score", "gte", _int(b["min_score"]))] if b.get("min_score") else []
    elif col == "sugeridos":
        w = [("agenda", "is", None), ("tipo", "eq", "cliente"), ("score", "gte", max(_int(s["recoleccion"].get("agenda_score"), 60), _int(b.get("min_score")))),
             ("do_not_contact", "eq", False), ("status", "neq", "contactado")]
    else:
        w = [("agenda", "eq", {"agenda": "si", "contactado": "contactado", "descartado": "no"}[col])]
        if b.get("min_score"):
            w.append(("score", "gte", _int(b["min_score"])))
    w.append(("source", "neq", "Simulador"))
    if b.get("q"):
        w.append(("name", "ilike", "%" + b["q"].strip() + "%"))
    if b.get("province"):
        w.append(("province", "ilike", "%" + b["province"].strip() + "%"))
    if b.get("con_mail"):
        w.append(("email", "neq", ""))
    if b.get("con_tel"):
        w.append(("phone", "neq", ""))
    if b.get("destacadas"):
        w.append(("destacado", "eq", True))
    if b.get("rubro"):
        w.append(("types", "ilike", "%" + b["rubro"].strip() + "%")) if store.mode() == "local" else w.append(("analysis->>rubro", "ilike", "%" + b["rubro"].strip() + "%"))
    if b.get("producto"):
        w.append(("analysis", "ilike", '%' + str(_int(b["producto"])) + '%')) if store.mode() == "local" else w.append(("analysis->productos", "cs", "[%s]" % _int(b["producto"])))
    return w


ETAPAS = {"nueva": ["nuevo", "enriquecido", "analizado", "borrador"], "escrita": ["contactado", "baja"], "respondio": ["respondio"], "cliente": ["compro"]}


def _ids_de(w, filas=False):
    out = []
    while len(out) < 5000:
        rows = store.select("pr_leads", w, order="id", desc=True, limit=1000, offset=len(out), cols="id,name,score,updated_at,contacted_at,agenda")
        out += rows
        if len(rows) < 1000:
            break
    return out if filas else [r["id"] for r in out]


def _de_etapa(etapa, b, s):
    """Las de un color, sin las descartadas. Nuevas: las mejores primero. Clientes: por nombre. El resto: lo más reciente arriba."""
    if etapa == "nueva":
        rows = [r for w in _nuevas(b, s) for r in _ids_de(w, True)]
    else:
        rows = [r for r in _ids_de([("status", "in", ETAPAS[etapa]), ("source", "neq", "Simulador")], True) if r.get("agenda") != "no"]
    orden = b.get("orden") or {"nueva": "puntaje", "cliente": "nombre"}.get(etapa, "")
    if orden == "nombre":
        rows.sort(key=lambda r: leads.slugify(r["name"], 80))
    elif orden == "puntaje":
        rows.sort(key=lambda r: -(r.get("score") or 0))
    else:
        rows.sort(key=lambda r: r.get("contacted_at") or r.get("updated_at") or "", reverse=True)
    return [r["id"] for r in rows]


def _contar_etapa(e):
    w = [("status", "in", ETAPAS[e]), ("source", "neq", "Simulador")]
    return store.count("pr_leads", w) - store.count("pr_leads", w + [("agenda", "eq", "no")])  # aparte: "distinto de no" deja afuera a las que no tienen nada


def _nuevas(b, s):
    """Las que nadie contactó: sugeridas y guardadas."""
    return [_col_where(c, b, s) + [("status", "in", ETAPAS["nueva"])] for c in ("sugeridos", "agenda")]


def _en_toda_la_agenda(b, s):
    """Buscar, elegir un color o abrir una carpeta mira en todas las pestañas a la vez. Devuelve los ids en orden y por qué apareció cada uno."""
    ids, por = None, {}
    if b.get("carpeta"):
        ids = sorted(carpetas.ids(b["carpeta"]), reverse=True)
    if b.get("q"):
        hallados = buscador.buscar(str(b["q"])[:120])
        por = {i: x for i, x in hallados if x}
        ids = [i for i, _ in hallados if ids is None or i in set(ids)]
    if b.get("etapa") in ETAPAS:
        et = _de_etapa(b["etapa"], dict(b, q="", carpeta=""), s)
        ids = et if ids is None else [i for i in ids if i in set(et)]
    return ids, por


def a_board(b, s):
    """Una columna por pantalla (paginada) + los totales de todas, para no cargar todo junto."""
    col = b.get("columna") if b.get("columna") in COLUMNS else "sugeridos"
    page, per = max(_int(b.get("page"), 1), 1), min(max(_int(b.get("per"), 12), 6), 48)
    ids, por = _en_toda_la_agenda(b, s)
    if ids is not None:
        filtros = _col_where("todas", dict(b, q=""), s)
        if len(filtros) > 1 and ids:  # además hay provincia, puntaje, etc.
            pasan = set()
            for i in range(0, len(ids), 200):
                pasan.update(_ids_de(filtros + [("id", "in", ids[i:i + 200])]))
            ids = [i for i in ids if i in pasan]
        trozo = ids[(page - 1) * per:page * per]
        filas = {r["id"]: r for r in store.select("pr_leads", [("id", "in", trozo)], cols=AGENDA_COLS)} if trozo else {}
        rows, total = [filas[i] for i in trozo if i in filas], len(ids)
        return _tablero(col, rows, page, per, total, b, s, por, todas=True)
    w = _col_where(col, b, s)
    order = "score" if col == "sugeridos" else "updated_at"
    if b.get("orden") == "puntaje":
        order = "score"
    elif b.get("orden") == "nombre":
        order = "name"
    rows = store.select("pr_leads", w, order=order, desc=order != "name", limit=per, offset=(page - 1) * per, cols=AGENDA_COLS)
    return _tablero(col, rows, page, per, None, b, s, {}, w=w)


def _tablero(col, rows, page, per, total, b, s, por, w=None, todas=False):
    lindos, cps = store.get_kv("productos_lindos") or {}, store.get_kv("carpetas_de") or {}
    for r in rows:
        ai.clean_analysis(r.get("analysis"))
        r["productos"] = catalog.by_ids((r.get("analysis") or {}).get("productos") or [])
        r["token"] = leads.token(r)
        r["wa_texto"] = whatsapp.texto_para(r, s)
        f = (r.get("analysis") or {}).get("filtro") or {}
        p = (catalog.by_ids([f["producto"]]) if f.get("producto") else r["productos"])[:1]
        r["ofrecer"] = {"id": p[0]["id"], "name": ai.lindo(p[0], lindos)["nombre"], "img": p[0].get("img") or ""} if p else None
        r["carpeta"], r["coincide"] = cps.get(str(r["id"])), por.get(r["id"])
    _con_contactos(rows)
    base = dict(b, q="", etapa="", carpeta="")
    n = store.parallel(**{"c_" + c: (lambda c=c: store.count("pr_leads", _col_where(c, base, s))) for c in COLUMNS},
                       **{"e_" + e: (lambda e=e: _contar_etapa(e)) for e in ("escrita", "respondio", "cliente")},
                       e_nueva=lambda: sum(store.count("pr_leads", x) for x in _nuevas(base, s)))
    return {"columna": col, "todas": todas, "items": rows, "page": page, "per": per, "total": store.count("pr_leads", w) if total is None else total,
            "totales": {c: n["c_" + c] for c in COLUMNS}, "etapas": {e: n["e_" + e] for e in ETAPAS}, "carpetas": carpetas.todas(),
            "ultima_recoleccion": store.get_kv("ultima_recoleccion"), "recoleccion": s["recoleccion"], "pendientes": tasks.pending_count()}


def a_agenda_set(b, s):
    lead = _lead(b.get("id"))
    fields = {}
    if "columna" in b:
        col = b["columna"]
        if col not in COLUMNS:
            raise ApiError(400, "Columna inválida")
        fields["agenda"] = {"sugeridos": None, "agenda": "si", "contactado": "contactado", "descartado": "no"}[col]
        if col == "contactado" and lead.get("status") not in ("contactado", "respondio", "baja", "compro"):
            fields.update(status="contactado", contacted_at=store.now_iso())
    if "destacado" in b:
        fields["destacado"] = bool(b["destacado"])
    if "notes" in b:
        fields["notes"] = str(b["notes"])[:4000]
    if not fields:
        raise ApiError(400, "Nada para cambiar")
    out = store.update_id("pr_leads", lead["id"], fields)
    if "columna" in b and fields["agenda"] != lead.get("agenda"):
        nota = {"contactado": "La pasaste a Contactados.", "no": "La descartaste."}.get(fields["agenda"]) or ("La sacaste de Descartados." if lead.get("agenda") == "no" else "")
        if nota:
            registro.intentar(lead, "movida", "vos", "movida:%s:%s" % (store.now_iso(), secrets.token_hex(3)), nota=nota)
        if fields["agenda"] in ("contactado", "no"):  # lo que decidís en la Agenda manda en todo lo demás
            _frenar_mails(lead["id"], "La pasaste a Contactados" if fields["agenda"] == "contactado" else "La descartaste")
            whatsapp.quitar(lead["id"])
    return {"lead": out}


def a_lead_add(b, s):
    name = (b.get("name") or "").strip()
    if not name:
        raise ApiError(400, "Poné al menos el nombre de la empresa.")
    lead, is_new = leads.upsert({"name": name, "source": "Manual", "phone": (b.get("phone") or "").strip(),
                                 "email": (b.get("email") or "").strip().lower(), "website": (b.get("website") or "").strip(),
                                 "city": (b.get("city") or "").strip(), "province": (b.get("province") or "").strip(),
                                 "address": (b.get("address") or "").strip(), "rubro_fuente": (b.get("rubro") or "").strip()})
    store.update_id("pr_leads", lead["id"], {"agenda": "si", "notes": (b.get("notes") or "").strip() or lead.get("notes")})
    if b.get("ya_compro") and lead.get("status") != "compro":
        ya_eran_clientes([lead["id"]])
    if b.get("analizar", True):
        tasks.enqueue("analyze", {"lead_id": lead["id"]})
    return {"lead": lead, "nueva": is_new, "pendientes": tasks.pending_count()}


def a_contacts_import(b, s):
    """Contactos del celular (selector de Android o archivo .vcf) → Mi agenda. La IA solo los ve si se pide."""
    rows = [c for c in b.get("contacts") or [] if isinstance(c, dict)]
    if not rows:
        raise ApiError(400, "No elegiste ningún contacto.")
    if len(rows) > 40:
        raise ApiError(400, "Mandá hasta 40 contactos por tanda.")
    try:
        return _guardar_contactos(rows, b)
    except RuntimeError:  # otra carga guardó alguno en el medio: al reintentar ya figura como existente
        return _guardar_contactos(rows, b)


def _guardar_contactos(rows, b):
    out = _save_contacts(rows, b.get("analizar"))
    if b.get("ya_compro"):
        ya_eran_clientes([r["id"] for r in store.select("pr_leads", [("agenda", "eq", "si"), ("source", "eq", "Celular"), ("status", "in", ETAPAS["nueva"])], limit=1000, cols="id")])
    return out


YA_CLIENTE = "Ya era cliente tuyo de antes."


def ya_eran_clientes(ids):
    """Pasa empresas a cliente sin una venta puntual. Cada una lleva su renglón en el registro, escrito de a tandas para que entre en un pedido."""
    n = 0
    for i in range(0, len(ids), 100):
        filas = store.select("pr_leads", [("id", "in", ids[i:i + 100]), ("status", "in", ETAPAS["nueva"] + ["contactado", "respondio"])], limit=100)
        if filas:
            registro.anotar_varios(filas, "compra", "vos", "ya-cliente", nota=YA_CLIENTE)
            store.update("pr_leads", [("id", "in", [f["id"] for f in filas])], {"status": "compro", "agenda": "contactado"})
            n += len(filas)
    return n


def agenda_vieja():
    """Una sola vez: "Mi agenda" eran los que ya habían comprado, así que pasan a cliente (negro). Se guarda la lista por si hay que volver atrás."""
    if store.get_kv("agenda_a_clientes"):
        return 0
    ids = [r["id"] for r in store.select("pr_leads", [("agenda", "eq", "si"), ("source", "neq", "Simulador"), ("status", "in", ETAPAS["nueva"])], limit=1000, cols="id")]
    store.set_kv("agenda_a_clientes", {"at": store.now_iso(), "ids": ids})
    n = ya_eran_clientes(ids)
    if n:
        store.log("Pasé a clientes a los %s que tenías en Mi agenda" % n)
    return n


def _save_contacts(rows, analizar):
    """Guarda la tanda entera en 2 pedidos a la base (antes eran 3 por contacto)."""
    now, items = store.now_iso(), []
    for c in rows:
        tels = [str(t).strip()[:40] for t in c.get("tels") or [] if str(t).strip()]
        mails = [str(m).strip().lower()[:120] for m in c.get("emails") or [] if "@" in str(m)]
        if tels or mails:
            name = str(c.get("name") or "").strip()[:120] or (tels + mails)[0]
            items.append((leads.dedupe_key({"name": name, "source": "Celular", "phone": tels[0] if tels else "",
                                            "email": mails[0] if mails else ""}), name, tels, mails))
    old = {r["dedupe_key"]: r for r in store.select("pr_leads", [("dedupe_key", "in", [i[0] for i in items])])} if items else {}
    new, existentes = {}, 0
    for key, name, tels, mails in items:
        ex = old.get(key) or new.get(key)
        if not ex:
            extra = tels[1:] + mails[1:]
            new[key] = {"name": name, "source": "Celular", "phone": tels[0] if tels else None, "email": mails[0] if mails else None,
                        "agenda": "si", "notes": "Otros datos: " + ", ".join(extra) if extra else None, "dedupe_key": key,
                        "status": "nuevo", "do_not_contact": False, "created_at": now, "updated_at": now}
            continue
        existentes += 1
        ch = {}
        if ex.get("agenda") not in ("si", "contactado"):
            ch["agenda"] = "si"
        if tels and not ex.get("phone"):
            ch["phone"] = tels[0]
        elif tels and re.sub(r"\D", "", tels[0])[-10:] not in re.sub(r"\D", "", "%s %s" % (ex.get("phone"), ex.get("notes") or "")):
            ch["notes"] = ((ex.get("notes") or "") + "\nOtro teléfono: %s (%s)" % (tels[0], name)).strip()  # mismo mail, otra persona
        if ch and key in new:
            ex.update(ch)
        elif ch:
            store.update_id("pr_leads", ex["id"], ch)
            ex.update(ch)
    saved = store.insert_varias("pr_leads", list(new.values()))
    if analizar:
        tasks.enqueue_analysis(saved)
    return {"nuevos": len(saved), "existentes": existentes, "pendientes": len(saved) if analizar else 0}


def a_harvest_now(b, s):
    return tasks.harvest_step(s, force=True)


def a_ui(b, s):
    """La interfaz completa solo se entrega con un token válido: no está en los archivos públicos del sitio."""
    js = con_nombre((UI_DIR / "prospector.js").read_text(encoding="utf-8")).replace("__BOT_NOMBRE__", re.sub(r"[^\w .-]", "", BOT_NOMBRE))
    css = (UI_DIR / "prospector.css").read_text(encoding="utf-8")
    return {"js": js, "css": css}


ACTIONS = {k[2:]: v for k, v in globals().items() if k.startswith("a_")}


# =========================================================================== entrada
def _sin_claves(e):
    """Un mensaje de error a veces trae la dirección completa del pedido, con la clave adentro."""
    t = str(e)
    for k in CLAVES:
        t = t.replace(k, "***")
    return re.sub(r"(?i)((?:key|token|apikey|authorization)[=:]\s*(?:bearer\s+)?)[^\s&\"')]+", r"\1***", t)


def handle(method, query, body, headers, ip):
    ai.hasta(time.time() + 52)
    a = re.sub(r"\W", "", str(query.get("a") or body.get("a") or ""))[:40]
    adentro = False
    if not a and auth.is_cron(headers):  # el reloj de Vercel llama a la ruta pelada, con la clave en el encabezado
        a = "cron"
    try:
        if a == "entrar":  # al panel, con usuario y PIN
            return usuarios.entrar(body, auth._ip_hash(ip))
        if a == "cron":
            if not auth.is_cron(headers):
                return 401, {"error": "cron no autorizado"}
            t0 = time.time()
            try:
                mercadolibre.traer(presupuesto=12)
            except Exception as e:  # que Mercado Libre falle no frena lo demás
                store.log("Mercado Libre: %s" % _sin_claves(e), "warn")
            try:
                store.rpc("resumenes_al_dia")  # el resumen de cada día que terminó
            except Exception as e:
                store.log("Resúmenes: %s" % _sin_claves(e), "warn")
            if auth.pausa():  # ventas y resúmenes siguen anotándose; buscar y escribirle a gente, no
                return 200, {"pausa": True}
            return 200, tasks.tick(budget_s=45 - (time.time() - t0), cron=True)
        if a in ("respaldo_ui", "respaldo_nuevo"):  # el respaldo: no está en los archivos públicos del sitio, y solo se entrega a quien administra
            quien = auth.yo(headers.get("x-panel", ""), en_pausa=True)
            if not quien or not (quien.get("admin") is True or quien.get("reanuda") is True):
                return 404, {"error": "Acción desconocida: " + a}
            if a == "respaldo_nuevo":
                return usuarios.respaldo(quien, body.get("pin"), auth._ip_hash(ip))
            return 200, {k: (UI_DIR / ("respaldo." + k)).read_text(encoding="utf-8") for k in ("js", "css")}
        if auth.pausa() and not (auth.yo(headers.get("x-panel", "")) or {}).get("admin"):  # reanudado solo para quien administra: a esa persona sí
            return 423, {"error": "El panel no está disponible por ahora."}
        if a == "pin_status":
            return 200, auth.status(headers.get("x-device", ""), ip)
        if a == "login":
            return auth.login(body.get("pin"), headers.get("x-device", "") or body.get("device", ""), ip)
        tok = headers.get("authorization", "")[7:] if headers.get("authorization", "").startswith("Bearer ") else ""
        if a == "preguntar":  # se puede preguntar desde todo el panel; los datos de clientes, solo con el PIN
            con_pin = auth.check_token(tok)
            if not con_pin and not auth.del_panel(headers.get("x-panel", "")):
                return 401, {"error": "Volvé a entrar al panel para preguntar."}
            try:
                return 200, ayuda.responder(body, store.get_settings(), con_pin)
            except ValueError as e:
                return 400, {"error": str(e)}
        if a == "usuario_guardar":  # las cuentas del panel: no van con el PIN sino con la sesión de alguien que administra
            jefe = auth.yo(headers.get("x-panel", ""))
            if not jefe or jefe.get("admin") is not True:
                return 403, {"error": "Solo quien administra el panel puede manejar usuarios."}
            adentro = True  # si algo falla, a quien administra se le dice qué
            try:
                return 200, usuarios.guardar(body, jefe)
            except ValueError as e:
                return 400, {"error": str(e)}
        if a in ("ml_traer", "ml_dudosas", "ml_conectar", "ml_volver", "ml_desconectar"):  # Mercado Libre: con la sesión del panel
            quien = auth.yo(headers.get("x-panel", ""))
            jefe, puede = bool(quien) and quien.get("admin") is True, set((quien or {}).get("permisos") or [])
            if not (jefe or a == "ml_traer" and puede & {"ventas", "escaneo"} or a == "ml_dudosas" and "ventas" in puede):
                return 403, {"error": "Tu usuario no puede hacer eso."}
            adentro = jefe
            try:
                return 200, {"ml_traer": mercadolibre.traer, "ml_dudosas": mercadolibre.dudosas, "ml_conectar": lambda: mercadolibre.conectar(quien),
                             "ml_volver": lambda: mercadolibre.volver(body, quien), "ml_desconectar": lambda: mercadolibre.desconectar(quien)}[a]()
            except ValueError as e:
                return 400, {"error": str(e)}
        if not auth.check_token(tok):
            return 401, {"error": "Sesión vencida. Ingresá el PIN de nuevo.", "need_pin": True}
        adentro = True
        fn = ACTIONS.get(a)
        if not fn:
            return 404, {"error": "Acción desconocida: " + a}
        return 200, fn(body, store.get_settings())
    except ApiError as e:
        return e.status, {"error": e.msg}
    except Exception as e:  # nunca devolvemos un 500 mudo: el panel muestra el motivo
        store.log("Error en %s: %s" % (a, _sin_claves(e)), "error")
        # a quien no entró con el PIN no se le cuenta qué falló adentro
        return 500, {"error": _sin_claves(e)[:400] if adentro else "Algo falló de nuestro lado. Probá de nuevo en un rato."}
