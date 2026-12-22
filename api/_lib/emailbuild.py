"""Arma los borradores y el HTML de cada mail: texto de la IA + productos con foto y link
+ botón de WhatsApp con mensaje listo. Los links son los normales de la web con ?m=<empresa>."""
import html as htmllib
import urllib.parse

from . import ai, catalog, cerebro, leads, store


def make_links(lead, product_ids, wa_text, s, campaign):
    web = s["negocio"]["web"].rstrip("/")
    tok = leads.token(lead)
    q = lambda v: urllib.parse.quote(str(v), safe="")
    fmt = lambda tpl, **kw: tpl.format(web=web, lead=q(tok), campania=q(campaign or ""), whatsapp=s["negocio"].get("whatsapp", ""), **kw)
    L = s["links"]
    return {
        "inicio": fmt(L["inicio"]),
        "productos": {str(pid): fmt(L["producto"], id=pid) for pid in product_ids},
        "whatsapp": fmt(L["whatsapp"], productos=",".join(str(p) for p in product_ids), texto=q(wa_text or "")),
    }


def make_draft(lead, kind, s, estricto=False):
    """Crea un borrador con la IA. No envía nada."""
    analysis = lead.get("analysis") or {}
    n = 1 if s["envio"].get("estilo") == "personal" else int(s["envio"].get("productos_por_mail") or 1)
    prods = catalog.by_ids((analysis.get("productos") or [])[:4])
    out = ai.write_email(lead, analysis, prods, kind, s, estricto)  # de los que podrían servirle, la IA elige de cuál hablar
    prods = [p for i in out["productos"] for p in prods if p["id"] == i][:n] or prods[:n]
    row = {"lead_id": lead["id"], "kind": kind, "campaign": s["envio"].get("campania") or "prospeccion",
           "to_addr": lead.get("email") or "", "subject": out["subject"], "body": out["body"],
           "products": [p["id"] for p in prods], "wa_text": out["wa_text"], "status": "borrador", "created_at": store.now_iso()}
    em = store.insert("pr_emails", row)
    if out.get("estilo_v") and lead.get("source") != "Simulador":
        cerebro.anotar_estilo(em["id"], out["estilo_v"])
    if lead.get("status") in ("nuevo", "enriquecido", "analizado"):
        store.update_id("pr_leads", lead["id"], {"status": "borrador"})
    return dict(em, revisado=bool(out.get("revisado")))


def _p(text):
    paras = [x.strip() for x in (text or "").split("\n\n") if x.strip()]
    return "".join('<p style="margin:0 0 14px;line-height:1.55">%s</p>' % htmllib.escape(x).replace("\n", "<br>") for x in paras)


def _render_personal(lead, em, s):
    """Como lo escribiría una persona: texto, a lo sumo el link del producto, la firma y cómo pedir que no escriban más."""
    n = s["negocio"]
    prods = catalog.by_ids(em.get("products") or [])
    links = make_links(lead, [p["id"] for p in prods], em.get("wa_text"), s, em.get("campaign"))
    firma = n.get("firma") or n["nombre"]
    baja = 'Si prefieren que no les escribamos más, respondan "baja" y listo.'
    url = lambda p: links["productos"][str(p["id"])]
    intro = "Se los dejo acá para que lo vean:" if len(prods) == 1 else "Les dejo los links:"
    items = "<br>".join('<a href="%s">%s</a>' % (url(p), htmllib.escape(p["name"])) for p in prods)
    html = """<!DOCTYPE html><html><body><div style="font-family:Arial,Helvetica,sans-serif;font-size:14px;color:#222;max-width:620px">%s%s%s
<p style="margin:18px 0 0;font-size:12px;color:#777">%s</p></div></body></html>""" % (
        _p(em.get("body")), '<p style="margin:0 0 14px;line-height:1.55">%s<br>%s</p>' % (intro, items) if prods else "",
        _p(firma), htmllib.escape(baja))
    text = "\n\n".join(x for x in (em.get("body") or "", intro + "\n" + "\n".join("%s: %s" % (p["name"], url(p)) for p in prods) if prods else "",
                                   firma, baja) if x)
    return html, text, links


def _render_campania(lead, em, s, cid_for):
    """El mail de la campaña: logo, el texto, el producto con foto grande, un botón y la firma.
    Un solo producto y dos links a propósito: muchas tarjetas y muchos links son lo que manda un mail a Promociones."""
    from . import ai
    n = s["negocio"]
    color = n.get("color") or "#F47B20"
    tope = 99 if em.get("campaign") == "prueba" else max(1, int(s["envio"].get("productos_por_mail") or 1))
    prods = [] if em.get("kind") == "seguimiento" else catalog.by_ids(em.get("products") or [])[:tope]  # el segundo mail sigue el hilo: solo texto
    links = make_links(lead, [p["id"] for p in prods], em.get("wa_text"), s, em.get("campaign"))
    foto = lambda u: (cid_for(u) if cid_for else u) if u else ""
    e = htmllib.escape
    F = "font-family:'Helvetica Neue',Helvetica,Arial,sans-serif"
    # dos bloques que en el celular se acomodan uno abajo del otro, sin depender de media queries
    card = lambda p, f: """<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="margin:0 0 14px;background:#faf6f1;border-radius:16px"><tr><td style="padding:14px;font-size:0;text-align:left">
%s<div style="display:inline-block;width:100%%;max-width:290px;vertical-align:middle"><div style="padding:12px 10px 12px 16px;%s">
<div style="font-size:20px;line-height:1.25;font-weight:700;color:#141414;margin:0 0 8px">%s</div>
<div style="font-size:15px;line-height:1.5;color:#4a4a4a;margin:0 0 14px">%s</div>
<a href="%s" style="font-size:15px;font-weight:700;color:%s;text-decoration:underline">Ver fotos y medidas</a></div></div></td></tr></table>""" % (
        '<div style="display:inline-block;width:100%%;max-width:250px;vertical-align:middle"><img src="%s" width="250" alt="%s" style="display:block;width:100%%;max-width:250px;height:auto;border-radius:12px;background:#fff"></div>' % (
            foto(p["img"]), e(f["nombre"])) if p.get("img") else "",
        F, e(f["nombre"]), e(f["linea"].rstrip(".") + "."), links["productos"][str(p["id"])], "#b9500c" if color.upper() == "#F47B20" else color)
    cards = "".join(card(p, ai.lindo(p)) for p in prods)
    logo = '<img src="%s" alt="%s" height="40" style="display:block;height:40px;width:auto;margin:0 0 14px"><div style="width:56px;height:4px;border-radius:2px;background:%s;margin:0 0 24px"></div>' % (
        foto(n["logo"]), e(n["nombre"]), color) if n.get("logo") and prods else ""
    boton = """<p style="margin:20px 0 26px"><a href="%s" style="display:inline-block;background:#1fa855;color:#ffffff;text-decoration:none;font-weight:700;font-size:16px;padding:14px 26px;border-radius:999px">Escríbannos por WhatsApp</a></p>""" % links["whatsapp"] if prods else ""
    texto = "".join('<p style="margin:0 0 16px;font-size:16px;line-height:1.6;color:#222222">%s</p>' % e(x.strip()).replace("\n", "<br>") for x in (em.get("body") or "").split("\n\n") if x.strip())
    firma, baja = n.get("firma") or n["nombre"], 'Si no desean recibir más mensajes nuestros, respondan este mail con la palabra BAJA.'
    f1, _, f2 = firma.partition("\n")
    html = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head><body style="margin:0;padding:0;background:#ffffff">
<table role="presentation" width="100%%" cellpadding="0" cellspacing="0"><tr><td style="padding:22px 18px"><div style="max-width:580px;%s">
%s%s%s%s<div style="border-top:1px solid #ececec;padding-top:16px;font-size:14px;line-height:1.55;color:#555555"><b style="color:#141414">%s</b>%s</div>
<p style="margin:14px 0 0;font-size:12px;line-height:1.5;color:#8a8a8a">%s</p></div></td></tr></table></body></html>""" % (
        F, logo, texto, '<div style="height:8px"></div>' + cards if cards else "", boton, e(f1), "<br>" + e(f2).replace("\n", "<br>") if f2 else "", e(baja))
    text = "\n\n".join(x for x in (em.get("body") or "", "\n".join("%s: %s" % (ai.lindo(p)["nombre"], links["productos"][str(p["id"])]) for p in prods),
                                   "WhatsApp: " + links["whatsapp"] if prods else "", firma, baja) if x)
    return html, text, links


def render(lead, em, s, cid_for=None):
    """Devuelve (html, texto, links). cid_for(url) -> 'cid:...' para fotos adjuntas; None = fotos por URL."""
    if (em.get("estilo") or s["envio"].get("estilo")) == "personal":
        return _render_personal(lead, em, s)
    if em.get("kind") in ("inicial", "seguimiento"):
        return _render_campania(lead, em, s, cid_for)
    n = s["negocio"]
    color = n.get("color") or "#F47B20"
    prods = catalog.by_ids(em.get("products") or [])
    links = make_links(lead, [p["id"] for p in prods], em.get("wa_text"), s, em.get("campaign"))
    cards = []
    for p in prods:
        url = links["productos"][str(p["id"])]
        img = (cid_for(p["img"]) if cid_for else p["img"]) if p.get("img") else ""
        cards.append("""
<tr><td style="padding:0 0 14px">
 <table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="border:1px solid #e8e8e8;border-radius:10px">
  <tr>
   %s
   <td style="padding:14px 16px;vertical-align:middle;font-family:Arial,Helvetica,sans-serif">
    <div style="font-weight:700;font-size:15px;color:#0f0f0f;margin:0 0 4px">%s</div>
    <div style="font-size:13px;color:#555;line-height:1.45;margin:0 0 10px">%s</div>
    <a href="%s" style="display:inline-block;background:#0f0f0f;color:#fff;text-decoration:none;font-size:13px;font-weight:700;padding:8px 14px;border-radius:6px">Ver producto</a>
   </td>
  </tr>
 </table>
</td></tr>""" % (
            ('<td width="130" style="padding:10px;vertical-align:middle"><a href="%s"><img src="%s" width="120" alt="%s" '
             'style="display:block;width:120px;max-width:120px;height:auto;border-radius:6px;border:0"></a></td>'
             % (url, img, htmllib.escape(p["name"]))) if img else "",
            htmllib.escape(p["name"]), htmllib.escape(p.get("short") or p.get("subcategoria") or p.get("categoria") or ""), url))
    firma = htmllib.escape(n.get("firma") or n["nombre"]).replace("\n", "<br>")
    html = """<!DOCTYPE html><html><body style="margin:0;padding:0;background:#f5f5f5">
<table role="presentation" width="100%%" cellpadding="0" cellspacing="0" style="background:#f5f5f5"><tr><td align="center" style="padding:24px 12px">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" style="max-width:600px;width:100%%;background:#fff;border-radius:12px">
 <tr><td style="padding:22px 28px;border-bottom:3px solid %s"><a href="%s"><img src="%s" alt="%s" height="34" style="display:block;height:34px;border:0"></a></td></tr>
 <tr><td style="padding:26px 28px 8px;font-family:Arial,Helvetica,sans-serif;font-size:15px;color:#222">%s</td></tr>
 <tr><td style="padding:4px 28px 0"><table role="presentation" width="100%%" cellpadding="0" cellspacing="0">%s</table></td></tr>
 <tr><td align="center" style="padding:12px 28px 6px;font-family:Arial,Helvetica,sans-serif">
   <a href="%s" style="display:inline-block;background:#25D366;color:#fff;text-decoration:none;font-weight:700;font-size:15px;padding:13px 24px;border-radius:8px">Consultar por WhatsApp</a>
   <div style="margin-top:12px"><a href="%s" style="color:%s;font-size:14px;font-weight:700;text-decoration:none">Ver catálogo completo →</a></div>
 </td></tr>
 <tr><td style="padding:22px 28px 26px;font-family:Arial,Helvetica,sans-serif;font-size:14px;color:#444;line-height:1.5">%s</td></tr>
</table>
<div style="max-width:600px;font-family:Arial,Helvetica,sans-serif;font-size:11px;color:#999;padding:14px 10px;line-height:1.5">
 %sSi no querés recibir más mails, respondé con la palabra BAJA.
</div>
</td></tr></table></body></html>""" % (
        color, links["inicio"], n.get("logo") or "", htmllib.escape(n["nombre"]), _p(em.get("body")), "".join(cards),
        links["whatsapp"], links["inicio"], color, firma,
        "" if em.get("kind") == "libre" else "Te escribimos porque tu empresa figura en directorios comerciales públicos. ")
    text = "%s\n\n%s\n\nConsultanos por WhatsApp: %s\nCatálogo: %s\n\n%s\n\n--\nSi no querés recibir más mails, respondé BAJA." % (
        em.get("body") or "",
        "\n".join("• %s: %s" % (p["name"], links["productos"][str(p["id"])]) for p in prods),
        links["whatsapp"], links["inicio"], n.get("firma") or n["nombre"])
    return html, text, links
