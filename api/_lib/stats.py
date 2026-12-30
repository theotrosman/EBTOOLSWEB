"""Estadísticas de los mails: enviados (pr_emails) cruzados con lo que hicieron en la web
(analytics_events: mail_click, product_view, whatsapp_click), por empresa y por producto."""
import re
from collections import Counter, defaultdict
from datetime import timedelta

from . import catalog, leads, store

BOT_ISP_RE = re.compile(r"amazon|aws|google llc|google cloud|microsoft|azure|vercel|digitalocean|ovh|hetzner|linode|akamai|"
                        r"cloudflare|oracle|leaseweb|contabo|vultr|m247|scaleway|fastly|alibaba|tencent|datacenter|hosting|server|cdn", re.I)


def _events(desde, tipos, personas=None):
    """Lo que pasó en la web, del más viejo al más nuevo. `personas`: solo de esos navegadores."""
    if store.mode() != "supabase":
        return []
    where = [("type", "in", tipos)] + ([("created_at", "gte", desde)] if desde else [])
    tandas = [[]] if personas is None else [[("visitor_id", "in", personas[i:i + 80])] for i in range(0, len(personas), 80)]
    out = [e for t in tandas for e in store.todas("analytics_events", where + t, "id", "id,created_at,session_id,visitor_id,type,product_id,meta")]
    return sorted((dict(e, meta=e.get("meta") or {}) for e in out), key=lambda e: (store.parse_iso(e["created_at"]), e["id"]))


def _del_mail(desde):
    """(entradas, vistas, consultas, visitas de robots). Se sigue a la persona, el código al azar de su navegador, y no a la visita: si abre otra pestaña o vuelve
    otro día y ahí consulta, también cuenta. Cada cosa lleva la entrada desde un mail a la que se debe ("entrada"). Los toques seguidos, en el mismo minuto,
    son una sola consulta: «Enviar por WhatsApp» anota dos. La pantalla Visitas desde mails hace lo mismo (delMail, en js/panel.js)."""
    entradas = _events(desde, ["mail_click"])
    if not entradas:
        return [], [], [], set()
    cuando = lambda e: store.parse_iso(e["created_at"])
    es_consulta = lambda e: e["type"] in ("whatsapp_click", "consult_list")
    # la consulta se manda en el momento y la entrada, un segundo después
    sigue = _events((cuando(entradas[0]) - timedelta(minutes=1)).isoformat(), ["product_view", "whatsapp_click", "consult_list", "geo"], sorted({e["visitor_id"] for e in entradas if e.get("visitor_id")}))
    # los antivirus abren los links de los mails desde un centro de datos, pero no tocan los botones de la web
    persona = {e["visitor_id"] for e in sigue if es_consulta(e) and e["meta"].get("where") != "mail"}
    robots = {e["session_id"] for e in sigue if e["type"] == "geo" and BOT_ISP_RE.search(e["meta"].get("isp") or "") and e["visitor_id"] not in persona}
    entradas = [e for e in entradas if e["session_id"] not in robots]
    de, vistas, consultas, ultima = defaultdict(list), [], [], {}
    for e in entradas:
        de[e.get("visitor_id")].append(e)
    for e in sigue:
        suyas = de.get(e["visitor_id"]) or []
        entrada = next((x for x in reversed(suyas) if cuando(x) <= cuando(e)), None) or next((x for x in suyas if x["session_id"] == e["session_id"]), None)
        if not entrada or e["session_id"] in robots:
            continue
        if e["type"] == "product_view":
            vistas.append(dict(e, entrada=entrada))
        elif es_consulta(e):
            ids = [str(x) for x in [e.get("product_id")] + list(e["meta"].get("products") or e["meta"].get("ids") or []) if x]
            c = ultima.get(e["visitor_id"])
            if not c or c["mail"] != (e["meta"].get("where") == "mail") or cuando(e) - c["fin"] > timedelta(minutes=1):
                c = ultima[e["visitor_id"]] = dict(e, entrada=entrada, mail=e["meta"].get("where") == "mail", ids=[])
                consultas.append(c)
            c["fin"] = cuando(e)
            c["ids"] = list(dict.fromkeys(c["ids"] + ids))
    return entradas, vistas, consultas, robots


def visitas(days=7):
    """Cada visita a la web que empezó en un mail, y las que hizo después esa persona si en ellas consultó:
    {sesion, lead_id, at, vio: [productos], wa: cuándo consultó o None, volvio}. Sin bots."""
    entradas, vistas, consultas, _ = _del_mail(store.ago_iso(days=days))
    pmap = {str(p["id"]): p["name"] for p in catalog.products()} if entradas else {}
    out = {}
    for e in entradas:
        out.setdefault(e["session_id"], {"e": e, "at": e["created_at"], "vio": [e], "wa": None, "volvio": False})
    for c in consultas:
        v = out.setdefault(c["session_id"], {"e": c["entrada"], "at": c["created_at"], "vio": [], "wa": None, "volvio": True})
        v["wa"] = v["wa"] or c["created_at"]
        v["vio"] += [{"product_id": i} for i in c["ids"]]
    for x in vistas:
        if x["session_id"] in out:
            out[x["session_id"]]["vio"].append(x)
    con = [dict(v, sesion=sid, lead_id=leads.lead_id_from_token(v["e"]["meta"].get("lead")),
                vio=list(dict.fromkeys(pmap[str(x["product_id"])] for x in v["vio"] if str(x.get("product_id")) in pmap))) for sid, v in out.items()]
    return [{k: x for k, x in v.items() if k != "e"} for v in con if v["lead_id"] is not None]


def mail_stats(days=30):
    since = store.ago_iso(days=days) if days else None
    w_sent = [("status", "eq", "enviado")] + ([("sent_at", "gte", since)] if since else [])
    sent = store.select("pr_emails", w_sent, order="sent_at", desc=True, limit=5000)
    clicks, vistas, consultas, bot_sess = _del_mail(since)
    de = lambda e: leads.lead_id_from_token(e["meta"].get("lead"))

    per_lead = defaultdict(lambda: {"clicks": 0, "wa": 0, "views": 0, "last": None, "products": Counter()})
    prod_clicks, prod_wa, day = Counter(), Counter(), defaultdict(lambda: {"enviados": 0, "clicks": 0, "wa": 0})
    for c in clicks:
        lid = de(c)
        if lid is None:
            continue
        pl = per_lead[lid]
        pl["clicks"] += 1
        pl["last"] = max(pl["last"] or "", c["created_at"])
        if c.get("product_id"):
            prod_clicks[str(c["product_id"])] += 1
            pl["products"][str(c["product_id"])] += 1
        day[c["created_at"][:10]]["clicks"] += 1
    for v in vistas:
        if de(v["entrada"]) is not None:
            per_lead[de(v["entrada"])]["views"] += 1
    for x in consultas:
        lid = de(x["entrada"])
        if lid is not None:
            per_lead[lid]["wa"] += 1
            day[x["created_at"][:10]]["wa"] += 1
            prod_wa.update(x["ids"])
    for e in sent:
        day[(e.get("sent_at") or "")[:10]]["enviados"] += 1

    sent_leads = {e["lead_id"] for e in sent}
    lead_ids = list(sent_leads | set(per_lead))
    names = {}
    for i in range(0, len(lead_ids), 150):
        for l in store.select("pr_leads", [("id", "in", lead_ids[i:i + 150])], cols="id,name,city,province,status,email"):
            names[l["id"]] = l
    pmap = {str(p["id"]): p for p in catalog.products()}
    last_sent = {}
    for e in sent:
        last_sent.setdefault(e["lead_id"], e.get("sent_at"))
    table = []
    for lid in lead_ids:
        l = names.get(lid) or {"name": "Empresa #%s" % lid}
        pl = per_lead.get(lid) or {"clicks": 0, "wa": 0, "views": 0, "last": None, "products": Counter()}
        table.append({"lead_id": lid, "name": l["name"], "zona": l.get("city") or l.get("province") or "", "status": l.get("status"),
                      "enviado": last_sent.get(lid), "clicks": pl["clicks"], "vistas": pl["views"], "wa": pl["wa"], "ultimo_click": pl["last"],
                      "productos": [pmap.get(k, {}).get("name", "#" + k) for k, _ in pl["products"].most_common(3)]})
    table.sort(key=lambda r: (r["wa"], r["clicks"], r["enviado"] or ""), reverse=True)
    clicked = {lid for lid, v in per_lead.items() if v["clicks"]}
    wa_leads = {lid for lid, v in per_lead.items() if v["wa"]}
    replied = store.count("pr_leads", [("status", "in", ["respondio", "compro"])])
    bajas = store.count("pr_leads", [("status", "eq", "baja")])
    pct = lambda a, b: round(100 * a / b) if b else 0
    return {
        "fuente_web": store.mode() == "supabase",
        "kpis": {"enviados": len(sent), "empresas_contactadas": len(sent_leads), "empresas_click": len(clicked),
                 "ctr": pct(len(clicked & sent_leads), len(sent_leads)),
                 "clicks": len(clicks), "consultas_wa": sum(v["wa"] for v in per_lead.values()), "empresas_wa": len(wa_leads),
                 "conversion_wa": pct(len(wa_leads), len(sent_leads)), "respondieron": replied, "bajas": bajas,
                 "bots_ignorados": len(bot_sess)},
        "por_dia": [dict(d=k, **v) for k, v in sorted(day.items()) if k],
        "productos_click": [{"id": k, "name": pmap.get(k, {}).get("name", "#" + k), "img": pmap.get(k, {}).get("img", ""), "n": n} for k, n in prod_clicks.most_common(12)],
        "productos_wa": [{"id": k, "name": pmap.get(k, {}).get("name", "#" + k), "img": pmap.get(k, {}).get("img", ""), "n": n} for k, n in prod_wa.most_common(12)],
        "empresas": table[:300],
    }
