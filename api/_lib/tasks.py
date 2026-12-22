"""Cola de tareas. Vercel corta cada función a los 60 s, así que todo trabajo largo
(buscar, leer webs, analizar con IA) se parte en tareas chicas que se procesan de a poco:
  - mientras el panel está abierto, el navegador va pidiendo "tick"
  - si configurás el cron (ver README), también se procesan solas en segundo plano.
"""
import time

from . import ai, emailbuild, leads, sources, store
from .config import GOOGLE_MAPS_API_KEY


def enqueue(kind, payload, grp=None):
    return store.insert("pr_tasks", {"kind": kind, "payload": payload, "status": "pendiente", "tries": 0,
                                     "grp": grp, "created_at": store.now_iso()})


def enqueue_analysis(leads_, grp=None):
    if leads_:
        now = store.now_iso()
        store.db().insert("pr_tasks", [{"kind": "analyze", "payload": {"lead_id": l["id"]}, "status": "pendiente", "tries": 0,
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


def analyze_lead(lead_id, s):
    lead = store.one("pr_leads", [("id", "eq", lead_id)])
    if not lead:
        return
    lead = leads.enrich(lead)
    a = ai.analyze(lead, _objetivo(lead, s), s)
    extra = {}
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
        elif src == "google":
            found = sources.google(p["query"], p.get("zone"), int(p.get("max") or 40))
        elif src == "web":
            found, directories = sources.web_to_leads(sources.web(p["query"], p.get("zone"), int(p.get("max") or 20)), p["query"])
            for url in directories:  # las páginas que son listados de empresas las lee la IA aparte
                enqueue("page", {"url": url, "search_id": p["search_id"], "auto_analyze": p.get("auto_analyze", True)}, task.get("grp"))
        elif src == "datos":
            found = _datos(p)
        else:
            found = sources.osm(p.get("keywords") or [p["query"]], p.get("zone"), int(p.get("max") or 120))
        nuevas = leads.upsert_many([dict(f, search_id=p["search_id"]) for f in found])
        nuevos = len(nuevas)
        if p.get("auto_analyze", True):
            enqueue_analysis(nuevas, task.get("grp"))
        srch = store.one("pr_searches", [("id", "eq", p["search_id"])])
        if srch:
            store.update_id("pr_searches", srch["id"], {"found": (srch.get("found") or 0) + len(found), "nuevos": (srch.get("nuevos") or 0) + nuevos})
    elif k == "analyze":
        analyze_lead(p["lead_id"], s)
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
    """Recolección automática: cada ciclo arma unas pocas búsquedas nuevas rotando consultas y provincias.
    Solo junta y analiza empresas (van a Agenda → Sugeridos). Nunca contacta a nadie."""
    h = s["recoleccion"]
    if not h.get("activo") and not force:
        return {"motivo": "Recolección apagada"}
    if not force:
        last = store.get_kv("ultima_recoleccion")
        if last and store.parse_iso(last) > store.parse_iso(store.ago_iso(minutes=100)):
            return {"motivo": "Ya corrió hace poco"}
    if pending_count() > 60:
        return {"motivo": "Hay muchas tareas pendientes, espera a que se procesen"}
    zonas = h.get("zonas") or sources.PROVINCIAS
    srcs = [x for x in h.get("fuentes") or [] if x != "google" or GOOGLE_MAPS_API_KEY]
    # Mezclamos fuentes para que cada ciclo traiga de distintos lados
    import random
    combos = []
    if "google" in srcs:
        combos += [("google", q, z) for q in h.get("consultas") or [] for z in zonas]
    if "web" in srcs and sources.web_available():
        combos += [("web", q, z) for q in h.get("consultas") or [] for z in zonas]
    if "datos" in srcs:
        combos += [("datos", kw, "Argentina") for kw in (h.get("palabras") or [])]
    if "osm" in srcs and h.get("palabras"):
        combos += [("osm", None, z) for z in zonas]
    if not combos:
        return {"motivo": "No hay búsquedas configuradas (Ajustes → Recolección)"}
    random.Random(len(combos)).shuffle(combos)  # orden fijo (misma semilla) pero intercalado entre fuentes y provincias
    cur = int(store.get_kv("cursor_recoleccion") or 0) % len(combos)
    picked = [combos[(cur + i) % len(combos)] for i in range(min(int(h.get("por_ciclo") or 2), len(combos)))]
    store.set_kv("cursor_recoleccion", (cur + len(picked)) % len(combos))
    srch = store.insert("pr_searches", {"objetivo": h.get("objetivo") or s["busqueda"]["objetivo"],
                                        "queries": [q or "OSM: " + ", ".join(h["palabras"][:3]) for _, q, _ in picked],
                                        "zones": sorted({z for _, _, z in picked}), "sources": sorted({x for x, _, _ in picked}) + ["auto"],
                                        "status": "corriendo", "found": 0, "nuevos": 0, "created_at": store.now_iso()})
    for src, q, z in picked:
        enqueue("search", {"search_id": srch["id"], "source": src, "query": q or h.get("objetivo", ""), "keywords": h.get("palabras") or [],
                           "zone": z, "max": int(h.get("max_por_busqueda") or 20), "auto_analyze": True}, "s%s" % srch["id"])
    store.set_kv("ultima_recoleccion", store.now_iso())
    return {"busquedas": len(picked), "search_id": srch["id"], "vuelta": "%s/%s" % ((cur + len(picked)) % len(combos) or len(combos), len(combos))}


def paused():
    """Pausa guardada en la base: vale para todos los dispositivos y para la tarea automática, hasta tocar Reanudar."""
    return bool(store.get_kv("cola_pausada"))


def set_paused(on):
    store.set_kv("cola_pausada", bool(on))


def tick(budget_s=40, cron=False):
    t0 = time.time()
    s = store.get_settings()
    # tareas trabadas (una función que murió a mitad de camino) vuelven a la cola
    store.update("pr_tasks", [("status", "eq", "procesando"), ("claimed_at", "lt", store.ago_iso(minutes=5))], {"status": "pendiente"})
    done = errors = 0
    failed = set()  # si una tarea falla, no la reintentamos en esta misma pasada (que avancen las demás)
    stop = paused()
    while not stop and time.time() - t0 < budget_s:
        nxt = [t for t in store.select("pr_tasks", [("status", "eq", "pendiente")], order="id", limit=len(failed) + 1) if t["id"] not in failed]
        if not nxt:
            break
        task = nxt[0]
        if task["kind"] in ("search", "page") and time.time() - t0 > 12:
            break  # las búsquedas tardan hasta ~35 s: si no entran en esta pasada, van en la próxima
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
        except sources.SinCupo as e:  # no es una falla: se saltea y listo
            store.update_id("pr_tasks", task["id"], {"status": "ok", "done_at": store.now_iso(), "error": str(e)[:300]})
            done += 1
        except Exception as e:
            store.update_id("pr_tasks", task["id"], {"status": "pendiente" if tries < max_tries else "error", "error": str(e)[:300]})
            if task["kind"] == "analyze" and tries >= 2:
                store.update_id("pr_leads", (task.get("payload") or {}).get("lead_id"), {"last_error": str(e)[:300]})
            errors += 1
            failed.add(task["id"])
        stop = paused()  # se mira después de cada tarea: al pausar, termina la que está haciendo y frena
    _finish_searches()
    out = {"hechas": done, "errores": errors, "pendientes": pending_count(), "pausada": stop}
    if stop and not out["pendientes"]:
        set_paused(False)  # no queda nada: que la próxima búsqueda no arranque pausada
        out["pausada"] = False
    if cron:
        out["recoleccion"] = {"motivo": "En pausa"} if out["pausada"] else harvest_step(s)
        out["pendientes"] = pending_count()
        try:
            from . import mail
        except ImportError:
            mail = None
        if mail:
            last = store.get_kv("ultimo_chequeo_respuestas")
            if not last or store.parse_iso(last) < store.parse_iso(store.ago_iso(minutes=30)):
                try:
                    out["respuestas"] = mail.check_replies()
                except Exception as e:
                    out["respuestas"] = {"error": str(e)[:200]}
                store.set_kv("ultimo_chequeo_respuestas", store.now_iso())
            out["piloto"] = mail.autopilot_step(s)
        store.set_kv("ultimo_cron", {"at": store.now_iso(), "piloto": out.get("piloto")})
    return out
