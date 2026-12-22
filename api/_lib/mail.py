"""Envío de mails (SMTP), detección de respuestas / BAJA (IMAP) y piloto automático.

El piloto automático arranca APAGADO y solo se prende desde el panel (Prospección → Envíos).
"""
import email
import email.header
import imaplib
import re
import smtplib
import ssl
from datetime import timedelta
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, make_msgid, parseaddr

from . import emailbuild, http, store
from .config import (IMAP_HOST, SMTP_HOST, SMTP_PASS, SMTP_PORT, SMTP_USER, TELEGRAM_BOT_TOKEN,
                     TELEGRAM_CHAT_ID)

MAX_INLINE_BYTES = 450_000   # fotos más pesadas van por link en vez de adjuntas
MAX_TOTAL_BYTES = 2_500_000


def configured():
    return bool(SMTP_USER and SMTP_PASS)


def notify(text):
    if not (TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID):
        return
    try:
        http.post("https://api.telegram.org/bot%s/sendMessage" % TELEGRAM_BOT_TOKEN,
                  json_body={"chat_id": TELEGRAM_CHAT_ID, "text": text[:3500], "disable_web_page_preview": True}, timeout=10)
    except Exception:
        pass


def _smtp():
    if SMTP_PORT == 465:
        s = smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=30, context=ssl.create_default_context())
    else:
        s = smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30)
        s.starttls(context=ssl.create_default_context())
    s.login(SMTP_USER, SMTP_PASS)
    return s


def test_connection():
    if not configured():
        return False, "Faltan SMTP_USER y SMTP_PASS en Vercel."
    try:
        with _smtp():
            pass
        return True, "Conexión OK con %s" % SMTP_HOST
    except Exception as e:
        return False, str(e)


def build_message(lead, em, s, to_addr=None):
    images, total = [], [0]

    def cid_for(url):
        if not s["envio"].get("adjuntar_fotos", True):
            return url
        try:
            r = http.get(url, timeout=15, max_bytes=MAX_INLINE_BYTES + 1)
            if len(r.body) > MAX_INLINE_BYTES and "/storage/v1/object/public/" in url:  # muy pesada: la misma foto, achicada
                r = http.get(url.replace("/object/public/", "/render/image/public/") + "?width=360&resize=contain&quality=75",
                             timeout=15, max_bytes=MAX_INLINE_BYTES + 1)
        except Exception:
            return url
        ctype = r.headers.get("content-type", "")
        if r.status != 200 or not ctype.startswith("image/") or len(r.body) > MAX_INLINE_BYTES or total[0] + len(r.body) > MAX_TOTAL_BYTES:
            return url
        total[0] += len(r.body)
        cid = make_msgid(domain="foto.local")[1:-1]
        images.append((cid, r.body, ctype.split("/")[1].split(";")[0], url.rsplit("/", 1)[-1][:60]))
        return "cid:" + cid

    html, text, links = emailbuild.render(lead, em, s, cid_for=cid_for)
    msg = MIMEMultipart("related")
    alt = MIMEMultipart("alternative")
    alt.attach(MIMEText(text, "plain", "utf-8"))
    alt.attach(MIMEText(html, "html", "utf-8"))
    msg.attach(alt)
    for cid, data, sub, fname in images:
        part = MIMEImage(data, _subtype="jpeg" if sub == "jpg" else sub)
        part.add_header("Content-ID", "<%s>" % cid)
        part.add_header("Content-Disposition", "inline", filename=fname)
        msg.attach(part)
    msg["Subject"] = em["subject"]
    msg["From"] = formataddr((s["negocio"].get("remitente") or s["negocio"]["nombre"], SMTP_USER))
    msg["To"] = to_addr or em["to_addr"]
    msg["Reply-To"] = SMTP_USER
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=SMTP_USER.split("@")[-1] or "mail.local")
    msg["List-Unsubscribe"] = "<mailto:%s?subject=BAJA>" % SMTP_USER
    return msg


def send_custom(lead, em, s, to):
    """Mail escrito a mano desde el panel. No toca la agenda ni cuenta para el envío automático."""
    if not configured():
        raise RuntimeError("Todavía no conectaste el mail (faltan SMTP_USER y SMTP_PASS en Vercel).")
    with _smtp() as smtp:
        for t in to:
            smtp.send_message(build_message(lead, em, s, to_addr=t))


def send_email(email_id, s, test_to=None):
    em = store.one("pr_emails", [("id", "eq", email_id)])
    if not em:
        raise ValueError("No existe el borrador")
    lead = store.one("pr_leads", [("id", "eq", em["lead_id"])])
    if not configured():
        raise RuntimeError("Todavía no conectaste el mail (faltan SMTP_USER y SMTP_PASS en Vercel).")
    if test_to:
        msg = build_message(lead, em, s, to_addr=test_to)
        msg.replace_header("Subject", "[PRUEBA] " + em["subject"])
        with _smtp() as smtp:
            smtp.send_message(msg)
        return {"ok": True, "test": True}
    if em["status"] == "enviado":
        raise RuntimeError("Ese mail ya se envió.")
    if lead.get("do_not_contact") or lead.get("status") == "baja" or (lead.get("status") == "respondio" and em["kind"] == "seguimiento"):
        store.update_id("pr_emails", em["id"], {"status": "cancelado", "error": "La empresa pidió no ser contactada o ya respondió."})
        raise RuntimeError("La empresa está marcada para no contactar (o ya respondió).")
    to = (em.get("to_addr") or lead.get("email") or "").strip()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", to):
        store.update_id("pr_emails", em["id"], {"status": "error", "error": "Sin mail válido"})
        raise RuntimeError("La empresa no tiene un mail válido.")
    msg = build_message(lead, dict(em, to_addr=to), s)
    try:
        with _smtp() as smtp:
            smtp.send_message(msg)
    except Exception as e:
        store.update_id("pr_emails", em["id"], {"status": "error", "error": str(e)[:300]})
        raise
    store.update_id("pr_emails", em["id"], {"status": "enviado", "sent_at": store.now_iso(), "to_addr": to, "message_id": msg["Message-ID"]})
    store.update_id("pr_leads", lead["id"], {"status": "contactado", "contacted_at": store.now_iso(),
                                             "agenda": "contactado" if lead.get("agenda") != "no" else "no"})
    store.log("Mail enviado a %s (%s)" % (lead["name"], to))
    return {"ok": True}


# =========================================================================== respuestas
def _hdr(msg, name):
    return " ".join(str(email.header.make_header(email.header.decode_header(msg.get(name, "")))).split())


def delivery_report(days=2):
    """Qué pasó con los últimos mails: cuáles figuran en Enviados y cuáles rebotaron (y por qué).
    De la casilla solo mira los que mandó esta herramienta (llevan el aviso de BAJA) y los avisos de rebote a esas direcciones."""
    if not configured():
        raise RuntimeError("Todavía no conectaste el mail (faltan SMTP_USER y SMTP_PASS en Vercel).")
    since = (store.local_now() - timedelta(days=days)).strftime("%d-%b-%Y")
    sent, bounces = [], {}
    m = imaplib.IMAP4_SSL(IMAP_HOST, 993, timeout=25)
    try:
        m.login(SMTP_USER, SMTP_PASS)
        box = "Sent"
        for line in m.list()[1] or []:
            g = re.match(rb'\(([^)]*)\) (?:"[^"]*"|NIL) (.+)$', line or b"")
            if g and b"\\Sent" in g.group(1):
                box = g.group(2).decode("ascii", "ignore")
        if m.select(box, readonly=True)[0] == "OK":
            _, data = m.search(None, "SINCE", since, "HEADER", "List-Unsubscribe", "BAJA")
            for i in (data[0] or b"").split()[-25:]:
                _, parts = m.fetch(i, "(BODY.PEEK[HEADER.FIELDS (TO SUBJECT DATE)])")
                msg = email.message_from_bytes(b"".join(p[1] for p in parts if isinstance(p, tuple)))
                d = email.utils.parsedate_to_datetime(msg["Date"]) if msg.get("Date") else None
                sent.append({"to": parseaddr(msg.get("To", ""))[1].lower(), "subject": _hdr(msg, "Subject"), "at": d.isoformat() if d else None})
        mine = {x["to"] for x in sent}
        if mine and m.select("INBOX", readonly=True)[0] == "OK":
            _, data = m.search(None, "SINCE", since, "FROM", "mailer-daemon")
            for i in (data[0] or b"").split()[-25:]:
                _, parts = m.fetch(i, "(BODY.PEEK[]<0.20000>)")
                raw = b"".join(p[1] for p in parts if isinstance(p, tuple)).decode("utf-8", "ignore")
                who = re.search(r"(?:X-Failed-Recipients:|Final-Recipient:\s*rfc822;)\s*([^\s,;]+@[^\s,;]+)", raw, re.I)
                why = re.search(r"Diagnostic-Code:\s*smtp;\s*((?:.+\r?\n)(?:[ \t]+.+\r?\n)*)", raw, re.I)
                if who and who.group(1).lower() in mine:
                    bounces[who.group(1).lower()] = " ".join((why.group(1) if why else "Rebotó, sin motivo informado").split())[:240]
    finally:
        try:
            m.logout()
        except Exception:
            pass
    for x in sent:
        x["error"] = bounces.get(x["to"])
    return sent[::-1]


def check_replies(days=10):
    if not configured():
        return {"checked": 0}
    sent = store.select("pr_emails", [("status", "eq", "enviado"), ("sent_at", "gte", store.ago_iso(days=60))], limit=2000)
    by_addr = {}
    for e in sent:
        if e.get("to_addr"):
            by_addr[e["to_addr"].lower()] = e["lead_id"]
    if not by_addr:
        return {"checked": 0}
    since = (store.local_now() - timedelta(days=days)).strftime("%d-%b-%Y")
    found = []
    m = imaplib.IMAP4_SSL(IMAP_HOST, 993, timeout=30)
    try:
        m.login(SMTP_USER, SMTP_PASS)
        m.select("INBOX", readonly=True)
        _, data = m.search(None, "SINCE", since)
        ids = (data[0] or b"").split()[-300:]
        for i in ids:
            _, parts = m.fetch(i, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT)] BODY.PEEK[TEXT]<0.1500>)")
            raw = b"".join(p[1] for p in parts if isinstance(p, tuple))
            msg = email.message_from_bytes(raw)
            addr = parseaddr(msg.get("From", ""))[1].lower()
            if addr == SMTP_USER.lower() or addr not in by_addr:
                continue
            subj = str(email.header.make_header(email.header.decode_header(msg.get("Subject", ""))))
            found.append((by_addr[addr], subj, raw.decode("utf-8", "ignore")))
    finally:
        try:
            m.logout()
        except Exception:
            pass
    news = 0
    for lead_id, subj, body in found:
        lead = store.one("pr_leads", [("id", "eq", lead_id)])
        if not lead or lead["status"] in ("respondio", "baja"):
            continue
        baja = bool(re.search(r"\bbaja\b|\bunsubscribe\b|no me escriban|no quiero recibir", subj + " " + body[:600], re.I))
        store.update_id("pr_leads", lead_id, {"status": "baja" if baja else "respondio", "replied_at": store.now_iso(),
                                               "do_not_contact": True if baja else lead.get("do_not_contact")})
        store.update("pr_emails", [("lead_id", "eq", lead_id), ("status", "in", ["borrador", "aprobado"])], {"status": "cancelado"})
        news += 1
        notify(("🚫 %s pidió la BAJA" if baja else "📩 %s respondió tu mail: %s") % (lead["name"], subj))
    return {"checked": len(found), "nuevas": news}


# =========================================================================== piloto automático
def autopilot_step(s):
    e = s["envio"]
    if not e.get("activo"):
        return {"accion": "nada", "motivo": "Envío automático apagado"}
    if not configured():
        return {"accion": "nada", "motivo": "Mail sin conectar"}
    ln = store.local_now()
    if ln.weekday() not in (e.get("dias") or []) or not (int(e["hora_desde"]) <= ln.hour < int(e["hora_hasta"])):
        return {"accion": "nada", "motivo": "Fuera del horario configurado"}
    sent_today = store.count("pr_emails", [("status", "eq", "enviado"), ("sent_at", "gte", store.today_start_iso())])
    if sent_today >= int(e["max_por_dia"]):
        return {"accion": "nada", "motivo": "Tope diario alcanzado (%s)" % sent_today}
    last = store.select("pr_emails", [("status", "eq", "enviado")], order="sent_at", desc=True, limit=1)
    if last and last[0].get("sent_at") and store.parse_iso(last[0]["sent_at"]) > store.parse_iso(store.ago_iso(minutes=int(e["intervalo_min"]))):
        return {"accion": "nada", "motivo": "Esperando el intervalo entre mails"}

    auto = e.get("modo") == "auto"
    # 1) Seguimientos de los que no respondieron
    dias = int(e.get("seguimiento_dias") or 0)
    if dias > 0:
        due = store.select("pr_leads", [("status", "eq", "contactado"), ("contacted_at", "lte", store.ago_iso(days=dias)),
                                        ("do_not_contact", "eq", False)], order="contacted_at", limit=5)
        for lead in due:
            if store.count("pr_emails", [("lead_id", "eq", lead["id"]), ("kind", "eq", "seguimiento")]) == 0:
                d = emailbuild.make_draft(lead, "seguimiento", s)
                store.update_id("pr_emails", d["id"], {"status": "aprobado" if auto else "borrador"})
                store.update_id("pr_leads", lead["id"], {"status": "contactado"})
                break
    # 2) En modo automático, preparar el próximo mail para la mejor empresa sin contactar
    if auto and store.count("pr_emails", [("status", "eq", "aprobado")]) == 0:
        cands = store.select("pr_leads", [("tipo", "eq", "cliente"), ("score", "gte", int(e["score_minimo"])),
                                          ("status", "eq", "analizado"), ("do_not_contact", "eq", False)],
                             order="score", desc=True, limit=10)
        for lead in cands:
            if lead.get("email"):
                d = emailbuild.make_draft(lead, "inicial", s)
                store.update_id("pr_emails", d["id"], {"status": "aprobado"})
                break
    # 3) Mandar el aprobado más viejo
    nxt = store.select("pr_emails", [("status", "eq", "aprobado")], order="created_at", limit=1)
    if not nxt:
        return {"accion": "nada", "motivo": "No hay mails aprobados para enviar"}
    try:
        send_email(nxt[0]["id"], s)
        return {"accion": "enviado", "email_id": nxt[0]["id"]}
    except Exception as ex:
        store.log("Piloto: error enviando #%s: %s" % (nxt[0]["id"], ex), "error")
        return {"accion": "error", "motivo": str(ex)[:200]}
