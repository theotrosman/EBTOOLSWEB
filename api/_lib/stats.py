"""Estadísticas de los mails: enviados (pr_emails) cruzados con lo que hicieron en la web
(analytics_events: mail_click, product_view, whatsapp_click), por empresa y por producto."""
import re
from collections import Counter, defaultdict

from . import catalog, leads, store

BOT_ISP_RE = re.compile(r"amazon|aws|google llc|google cloud|microsoft|azure|vercel|digitalocean|ovh|hetzner|linode|akamai|"
                        r"cloudflare|oracle|leaseweb|contabo|vultr|m247|scaleway|fastly|alibaba|tencent|datacenter|hosting|server|cdn", re.I)


def _events(since_iso, types, session_ids=None):
    if store.mode() != "supabase":
        return []
    where = [("type", "in", types)]
    if since_iso:
        where.append(("created_at", "gte", since_iso))
    if session_ids is not None:
        out = []
        ids = list(session_ids)
        for i in range(0, len(ids), 80):
            out += store.select("analytics_events", where + [("session_id", "in", ids[i:i + 80])], limit=5000,
                                cols="created_at,session_id,type,product_id,meta")
        return out
    return store.select("analytics_events", where, order="created_at", desc=True, limit=5000,
                        cols="created_at,session_id,type,product_id,meta")


def visitas(days=7):
    """Cada visita a la web que empezó en un mail: {sesion, lead_id, at, vio: [productos], wa}. Sin bots."""
    since = store.ago_iso(days=days)
    por = defaultdict(list)
    for c in _events(since, ["mail_click"]):
        if c.get("session_id"):
            por[c["session_id"]].append(c)
    sigue = defaultdict(list)
    for e in _events(since, ["product_view", "whatsapp_click", "consult_list", "geo"], por) if por else []:
        sigue[e["session_id"]].append(e)
    pmap = {str(p["id"]): p["name"] for p in catalog.products()} if por else {}
    out = []
    for sid, cs in por.items():
        evs = sigue[sid]
        lid = next((x for x in (leads.lead_id_from_token((c.get("meta") or {}).get("lead")) for c in cs) if x), None)
        if lid is None or any(e["type"] == "geo" and BOT_ISP_RE.search((e.get("meta") or {}).get("isp") or "") for e in evs):
            continue
        vio = dict.fromkeys(pmap[str(x["product_id"])] for x in cs + evs if str(x.get("product_id")) in pmap)
        out.append({"sesion": sid, "lead_id": lid, "at": min(c["created_at"] for c in cs), "vio": list(vio), "wa": any(e["type"] in ("whatsapp_click", "consult_list") for e in evs)})
    return out


def mail_stats(days=30):
    since = store.ago_iso(days=days) if days else None
    w_sent = [("status", "eq", "enviado")] + ([("sent_at", "gte", since)] if since else [])
    sent = store.select("pr_emails", w_sent, order="sent_at", desc=True, limit=5000)
    clicks = _events(since, ["mail_click"])
    sess = {c["session_id"] for c in clicks if c.get("session_id")}
    after = _events(since, ["product_view", "whatsapp_click", "consult_list", "geo"], sess) if sess else []
    by_sess = defaultdict(list)
    for e in after:
        by_sess[e["session_id"]].append(e)
    bot_sess = {sid for sid, evs in by_sess.items() if any(e["type"] == "geo" and BOT_ISP_RE.search((e.get("meta") or {}).get("isp") or "") for e in evs)}
    clicks = [c for c in clicks if c.get("session_id") not in bot_sess]

    per_lead = defaultdict(lambda: {"clicks": 0, "wa": 0, "views": 0, "last": None, "products": Counter()})
    prod_clicks, prod_wa, day = Counter(), Counter(), defaultdict(lambda: {"enviados": 0, "clicks": 0, "wa": 0})
    lead_of_sess = {}
    for c in clicks:
        lid = leads.lead_id_from_token((c.get("meta") or {}).get("lead"))
        if lid is None:
            continue
        lead_of_sess.setdefault(c["session_id"], lid)
        pl = per_lead[lid]
        pl["clicks"] += 1
        pl["last"] = max(pl["last"] or "", c["created_at"])
        if c.get("product_id"):
            prod_clicks[str(c["product_id"])] += 1
            pl["products"][str(c["product_id"])] += 1
        day[c["created_at"][:10]]["clicks"] += 1
    for sid, lid in lead_of_sess.items():
        for e in by_sess.get(sid, []):
            if e["type"] == "product_view":
                per_lead[lid]["views"] += 1
            elif e["type"] in ("whatsapp_click", "consult_list"):
                per_lead[lid]["wa"] += 1
                day[e["created_at"][:10]]["wa"] += 1
                ids = {e.get("product_id")} | set((e.get("meta") or {}).get("products") or (e.get("meta") or {}).get("ids") or [])
                for pid in filter(None, ids):
                    prod_wa[str(pid)] += 1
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
