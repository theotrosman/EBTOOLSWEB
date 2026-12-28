"""Envío de mails (SMTP), detección de respuestas / BAJA (IMAP) y piloto automático.

El piloto automático arranca APAGADO y solo se prende desde el panel (Prospección → Envíos).
"""
import email
import email.header
import imaplib
import re
import smtplib
import ssl
import time
from datetime import timedelta, timezone
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, make_msgid, parseaddr

from . import ajeno, ai, catalog, cerebro, contactos, emailbuild, filtro, http, leads, registro, ritmo, sources, store
from .config import (con_nombre, CRON_SECRET, REPO, IMAP_HOST, SMTP_HOST, SMTP_PASS, SMTP_PORT, SMTP_USER, TELEGRAM_BOT_TOKEN,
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
    msg["Subject"] = ajeno.renglon(em["subject"], 200)  # un renglón de más en el asunto agregaría destinatarios
    msg["From"] = formataddr((s["negocio"].get("remitente") or s["negocio"]["nombre"], SMTP_USER))
    msg["To"] = ajeno.renglon(to_addr or em["to_addr"], 200)
    msg["Reply-To"] = SMTP_USER
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=SMTP_USER.split("@")[-1] or "mail.local")
    if em.get("ref"):  # el segundo mail va en el mismo hilo que el primero
        msg["In-Reply-To"] = msg["References"] = em["ref"]
    # Marca propia para reconocerlos después en Enviados. Cómo darse de baja va escrito en el mail; el encabezado de lista
    # (List-Unsubscribe) es para envíos masivos y a este volumen solo sirve para que lo tomen por publicidad.
    msg["X-Contacto"] = str(em.get("kind") or "libre")
    return msg


def send_custom(lead, em, s, to):
    """Mail escrito a mano desde el panel. No toca la agenda ni cuenta para el envío automático."""
    if not configured():
        raise RuntimeError("Todavía no conectaste el mail (faltan SMTP_USER y SMTP_PASS en Vercel).")
    out = []
    with _smtp() as smtp:
        for t in to:
            msg = build_message(lead, em, s, to_addr=t)
            smtp.send_message(msg)
            out.append((t, msg["Message-ID"]))
    return out


def send_email(email_id, s, test_to=None):
    em = store.one("pr_emails", [("id", "eq", email_id)])
    if not em:
        raise ValueError("No existe el borrador")
    lead = store.one("pr_leads", [("id", "eq", em["lead_id"])])
    if not configured():
        raise RuntimeError("Todavía no conectaste el mail (faltan SMTP_USER y SMTP_PASS en Vercel).")
    if test_to:
        msg = build_message(lead, em, s, to_addr=test_to)
        with _smtp() as smtp:
            smtp.send_message(msg)
        return {"ok": True, "test": True}
    if em["status"] == "enviado":
        raise RuntimeError("Ese mail ya se envió.")
    if lead.get("do_not_contact") or lead.get("status") == "baja" or (lead.get("status") in ("respondio", "compro") and em["kind"] == "seguimiento"):
        store.update_id("pr_emails", em["id"], {"status": "cancelado", "error": "La empresa pidió no ser contactada o ya respondió."})
        raise RuntimeError("La empresa está marcada para no contactar (o ya respondió).")
    to = (em.get("to_addr") or lead.get("email") or "").strip()
    if not ajeno.correo(to):
        store.update_id("pr_emails", em["id"], {"status": "error", "error": "Sin mail válido"})
        raise RuntimeError("La empresa no tiene un mail válido.")
    if em["kind"] == "seguimiento":
        prev = store.select("pr_emails", [("lead_id", "eq", lead["id"]), ("kind", "eq", "inicial"), ("status", "eq", "enviado")], order="id", desc=True, limit=1)
        if prev and prev[0].get("message_id"):
            em = dict(em, ref=prev[0]["message_id"], subject="Re: " + re.sub(r"^(?:re:\s*)+", "", prev[0]["subject"], flags=re.I))
    msg = build_message(lead, dict(em, to_addr=to), s)
    try:
        with _smtp() as smtp:
            smtp.send_message(msg)
    except Exception as e:
        store.update_id("pr_emails", em["id"], {"status": "error", "error": str(e)[:300]})
        raise
    store.update_id("pr_emails", em["id"], {"status": "enviado", "sent_at": store.now_iso(), "to_addr": to, "message_id": msg["Message-ID"], "error": None})
    store.update_id("pr_leads", lead["id"], {"status": "contactado", "contacted_at": store.now_iso(),
                                             "agenda": "contactado" if lead.get("agenda") != "no" else "no"})
    try:
        registro.mail_enviado(lead, dict(em, to_addr=to, sent_at=store.now_iso(), message_id=msg["Message-ID"]))
    except Exception as e:  # el mail ya salió: completar() lo anota en la próxima vuelta
        store.log("No pude anotar en el registro: %s" % str(e)[:150], "warn")
    store.log("Le escribí a %s" % lead["name"] if em["kind"] != "seguimiento" else "Le volví a escribir a %s" % lead["name"])
    return {"ok": True}


# =========================================================================== respuestas
def _hdr(msg, name):
    return " ".join(str(email.header.make_header(email.header.decode_header(msg.get(name, "")))).split())


def _enviados(m):
    """Abre la carpeta Enviados, se llame como se llame en cada idioma."""
    box = "Sent"
    for line in m.list()[1] or []:
        g = re.match(rb'\(([^)]*)\) (?:"[^"]*"|NIL) (.+)$', line or b"")
        if g and b"\\Sent" in g.group(1):
            box = g.group(2).decode("ascii", "ignore")
    return m.select(box, readonly=True)[0] == "OK"


def _nuestro(h):
    return bool(h.get("X-Contacto")) or "BAJA" in (h.get("List-Unsubscribe") or "")


def _cabeceras(m, ids, campos):
    """Encabezados de muchos mails en un solo pedido: {número: mensaje}"""
    if not ids:
        return {}
    _, parts = m.fetch(b",".join(ids), "(BODY.PEEK[HEADER.FIELDS (%s)])" % campos)
    return {p[0].split()[0]: email.message_from_bytes(p[1]) for p in parts if isinstance(p, tuple)}


def _fecha(msg):
    try:
        return email.utils.parsedate_to_datetime(msg["Date"]).astimezone(timezone.utc).isoformat(timespec="seconds")
    except (TypeError, ValueError):
        return store.now_iso()


def enviados_ids(days=90):
    """Los Message-ID que figuran en Enviados de los mails que mandó esta herramienta: la prueba de que salieron."""
    since = store.local_now() - timedelta(days=days)
    m = imaplib.IMAP4_SSL(IMAP_HOST, 993, timeout=25)
    try:
        m.login(SMTP_USER, SMTP_PASS)
        ids = m.search(None, "SINCE", since.strftime("%d-%b-%Y"))[1][0].split() if _enviados(m) else []
        out = {(h.get("Message-ID") or "").strip() for h in _cabeceras(m, ids[-2000:], "MESSAGE-ID").values()}
    finally:
        try:
            m.logout()
        except Exception:
            pass
    return {"ids": out, "desde": store.ago_iso(days=days)}


def delivery_report(days=2):
    """Qué pasó con los últimos mails: cuáles figuran en Enviados y cuáles rebotaron (y por qué).
    De la casilla solo mira los que mandó esta herramienta (llevan la marca X-Contacto) y los avisos de rebote a esas direcciones."""
    if not configured():
        raise RuntimeError("Todavía no conectaste el mail (faltan SMTP_USER y SMTP_PASS en Vercel).")
    since = (store.local_now() - timedelta(days=days)).strftime("%d-%b-%Y")
    sent, bounces = [], {}
    m = imaplib.IMAP4_SSL(IMAP_HOST, 993, timeout=25)
    try:
        m.login(SMTP_USER, SMTP_PASS)
        if _enviados(m):
            _, data = m.search(None, "SINCE", since)
            nuestros = [x for x in _cabeceras(m, (data[0] or b"").split()[-300:], "TO SUBJECT DATE LIST-UNSUBSCRIBE X-CONTACTO").values() if _nuestro(x)]
            for msg in nuestros[-25:]:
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


CITA = re.compile(r"(?m)^\s*>|^.{0,120}\b(?:escribi[oó]|wrote|ha scritto)\s*:\s*$|^-{2,}\s*(?:Original|Mensaje)|^_{8,}|^De:\s|^From:\s|^El (?:lun|mar|mi[eé]|jue|vie|s[aá]b|dom)\b.{5,}", re.I)
AUTO = re.compile(r"respuesta autom[aá]tica|autorespuesta|automatic reply|auto.?reply|fuera de (?:la )?oficina|out of (?:the )?office|de vacaciones", re.I)
PIDE_BAJA = re.compile(r"\bbaja\b|\bunsubscribe\b|no (?:me|nos) (?:escriban|manden|env[ií]en|contacten)|no (?:quiero|queremos|deseo) (?:recibir|m[aá]s)|(?:sacar|borrar|quitar|eliminar)(?:me|nos)\b", re.I)


def texto_respuesta(msg):
    """Lo que escribió la persona, sin el mail nuestro citado abajo (que dice BAJA en el pie y confundiría todo)."""
    plain = html = ""
    for part in msg.walk():
        if part.get_content_maintype() != "text" or part.get_filename():
            continue
        body = (part.get_payload(decode=True) or b"").decode(part.get_content_charset() or "utf-8", "ignore")
        if part.get_content_subtype() == "plain":
            plain = plain or body
        else:
            html = html or body
    if not plain and html:
        html = re.split(r"(?i)<blockquote|class=[\"']gmail_quote|id=[\"']?divRplyFwdMsg", html)[0]
        plain = re.sub(r"<[^>]*(?:>|$)", " ", re.sub(r"(?i)<br\s*/?>|</(?:p|div)>", "\n", html))
    cut = CITA.search(plain)
    return re.sub(r"[ \t]+", " ", plain[:cut.start()] if cut else plain).strip()[:1500]


def check_replies(days=10):
    """Lee la casilla: marca quién respondió, quién pidió la baja y frena los seguimientos. Las respuestas automáticas no cuentan."""
    if not configured():
        return {"checked": 0}
    sent = store.select("pr_emails", [("status", "eq", "enviado"), ("sent_at", "gte", store.ago_iso(days=60))], limit=2000, cols="id,lead_id,to_addr,message_id")
    by_addr = {e["to_addr"].lower(): e["lead_id"] for e in sent if e.get("to_addr")}
    by_id = {e["message_id"]: e["lead_id"] for e in sent if e.get("message_id")}
    if not by_addr:
        return {"checked": 0}
    since = (store.local_now() - timedelta(days=days)).strftime("%d-%b-%Y")
    vistos = {e["hecho"].get("ref") for e in registro._todas()}
    found, propios = [], []
    m = imaplib.IMAP4_SSL(IMAP_HOST, 993, timeout=30)
    cuerpo = lambda i: email.message_from_bytes(b"".join(p[1] for p in m.fetch(i, "(BODY.PEEK[]<0.60000>)")[1] if isinstance(p, tuple)))
    try:
        m.login(SMTP_USER, SMTP_PASS)
        m.select("INBOX", readonly=True)
        _, data = m.search(None, "SINCE", since)
        for i, head in _cabeceras(m, (data[0] or b"").split()[-300:], "FROM IN-REPLY-TO REFERENCES MESSAGE-ID").items():
            addr = parseaddr(head.get("From", ""))[1].lower()
            if addr == SMTP_USER.lower() or re.match(r"mailer-daemon|postmaster", addr):
                continue
            refs = re.findall(r"<[^>]+>", "%s %s" % (head.get("In-Reply-To", ""), head.get("References", "")))
            lead_id = next((by_id[x] for x in refs if x in by_id), None) or by_addr.get(addr)  # también si contesta otra persona de la empresa
            mid = "resp:" + (head.get("Message-ID") or "%s %s" % (addr, i.decode())).strip()
            if lead_id and mid not in vistos:
                found.append((lead_id, mid, addr, cuerpo(i)))
        # lo que les contestaste vos a mano desde Gmail: solo mira a quién va, y abre únicamente los que son para empresas ya contactadas
        if _enviados(m):
            _, data = m.search(None, "SINCE", since)
            for i, head in _cabeceras(m, (data[0] or b"").split()[-300:], "TO MESSAGE-ID LIST-UNSUBSCRIBE X-CONTACTO").items():
                to, mid = parseaddr(head.get("To", ""))[1].lower(), "gmail:" + (head.get("Message-ID") or "").strip()
                if to in by_addr and not _nuestro(head) and mid != "gmail:" and mid not in vistos:
                    propios.append((by_addr[to], mid, to, cuerpo(i)))
    finally:
        try:
            m.logout()
        except Exception:
            pass
    news = 0
    for lead_id, ref, addr, msg in found:
        lead = store.one("pr_leads", [("id", "eq", lead_id)])
        if not lead:
            continue
        subj, body = _hdr(msg, "Subject"), texto_respuesta(msg)
        dato = dict(at=_fecha(msg), asunto=subj, texto=body, de=addr, message_id=ref[5:])
        if (msg.get("Auto-Submitted") or "no").lower() != "no" or msg.get("X-Autoreply") or AUTO.search(subj + " " + body[:200]):
            registro.intentar(lead, "auto", "empresa", ref, nota="Contestó un mensaje automático.", **dato)
            continue
        baja = bool(PIDE_BAJA.search(body[:600]) or re.match(r"\W*(?:re:\s*)?baja\W*$", subj, re.I))
        primera = lead["status"] not in ("respondio", "baja", "compro")
        if primera or (baja and lead["status"] != "baja"):
            store.update_id("pr_leads", lead_id, {"status": "baja" if baja else "respondio", "replied_at": lead.get("replied_at") or store.now_iso(),
                                                  "do_not_contact": True if baja else lead.get("do_not_contact")})
            store.update("pr_emails", [("lead_id", "eq", lead_id), ("status", "in", ["borrador", "aprobado"])], {"status": "cancelado"})
        # se anota al final: si algo de arriba falla, en la próxima vuelta se vuelve a procesar entera
        registro.intentar(lead, "baja" if baja else "respuesta", "empresa", ref, nota="Pidió no recibir más mails." if baja else None, **dato)
        news += 1
        store.log("%s pidió no recibir más mails" % lead["name"] if baja else ("¡%s respondió! %s" if primera else "%s volvió a escribir: %s") % (lead["name"], body[:120]))
        notify(("🚫 %s pidió la BAJA" if baja else "📩 %s respondió tu mail: %s") % ((lead["name"],) if baja else (lead["name"], subj)))
    for lead_id, ref, to, msg in propios:
        lead = store.one("pr_leads", [("id", "eq", lead_id)])
        if lead:
            registro.intentar(lead, "gmail", "vos", ref, at=_fecha(msg), asunto=_hdr(msg, "Subject"), texto=texto_respuesta(msg), para=to, message_id=ref[6:])
    return {"checked": len(found), "nuevas": news}


# =========================================================================== piloto automático
def _gate(s, r=None):
    """¿Puede salir un mail ahora? -> (listo | espera | descansa | trabado, por qué, próximo momento en UTC)"""
    r = r or ritmo.hoy(s)
    nxt = ritmo.to_utc(r["proximo"]) if r["proximo"] else None
    if not r["ok"]:
        return "trabado", "No hay días u horario elegidos", None
    if ritmo.turno(r):
        return "listo", "", None
    if r["proximo"] and r["proximo"].date() == r["ahora"].date():
        if not r["enviados"] and r["ahora"].hour < int(s["envio"]["hora_desde"]):
            return "descansa", "Está fuera de horario", nxt
        return "espera", "Espera al próximo turno del plan de hoy", nxt
    return "descansa", "Terminó por hoy" if r["turnos"] else "Hoy no trabaja", nxt


def _health(s):
    """Una vez por hora mira los rebotes. Si son muchos, frena la campaña: insistir es lo que arruina una cuenta."""
    last = store.get_kv("salud_mail")
    if last and store.parse_iso(last) > store.parse_iso(store.ago_iso(minutes=60)):
        return
    store.set_kv("salud_mail", store.now_iso())
    rep = delivery_report(days=4)
    bad = {x["to"]: x["error"] for x in rep if x["error"]}
    for to, why in bad.items():
        store.update("pr_emails", [("to_addr", "eq", to), ("status", "eq", "enviado")], {"error": "Rebotó: " + why})
        store.update("pr_leads", [("email", "eq", to)], {"last_error": "El mail rebotó: " + why})
        for em in store.select("pr_emails", [("to_addr", "eq", to), ("status", "eq", "enviado")], limit=5):
            lead = store.one("pr_leads", [("id", "eq", em["lead_id"])])
            if lead:
                registro.intentar(lead, "rebote", "empresa", "rebote:%s" % em["id"], asunto=em["subject"], texto=why, para=to, nota="El mail no llegó: la casilla lo rechazó.")
    if len(bad) >= 2 and len(bad) / len({x["to"] for x in rep}) >= 0.15:
        store.set_kv("campania_frenada", "Rebotaron %s mails de los últimos %s." % (len(bad), len({x["to"] for x in rep})))
        store.log("Campaña frenada sola: demasiados rebotes", "error")


def campaign_state(s):
    """Todo lo que la pantalla de campaña necesita para contar, en criollo, qué está haciendo el bot."""
    e = s["envio"]
    auto = e.get("modo") == "auto"
    cnt = lambda st, *w: (lambda: store.count("pr_emails", [("status", "eq", st), *w]))
    d = store.parallel(
        clientes=lambda: store.select("pr_leads", [("tipo", "eq", "cliente"), ("do_not_contact", "eq", False)], order="score", desc=True, limit=1000,
                                      cols="id,name,email,phone,website,agenda,source,score,status"),
        buscadas=contactos.ya_buscadas,
        aprobados=cnt("aprobado"), borradores=cnt("borrador"),
        ultimos=lambda: store.select("pr_emails", [("status", "eq", "enviado")], order="sent_at", desc=True, limit=3, cols="id,lead_id,to_addr,sent_at"),
        cron=lambda: store.get_kv("ultimo_cron"), ritmo=lambda: ritmo.hoy(s), freno=lambda: store.get_kv("campania_frenada"),
        respondio=lambda: store.count("pr_leads", [("status", "in", ["respondio", "compro"])]),
        p_busco=lambda: sum(len(x.get("queries") or []) for x in store.select("pr_searches", [("created_at", "gte", store.today_start_iso())], limit=200, cols="queries")),
        p_hallo=lambda: store.count("pr_leads", [("created_at", "gte", store.today_start_iso()), ("source", "neq", "Celular"), ("source", "neq", "Simulador")]),
        p_resp=lambda: store.count("pr_leads", [("status", "eq", "respondio"), ("replied_at", "gte", store.today_start_iso())]), aprende=lambda: cerebro.resumen(s, ai.VARIANTES),
        diario=lambda: store.select("pr_log", [("level", "neq", "warn")], order="id", desc=True, limit=30), sin_web=lambda: cerebro.reciente("web_caido", hours=24))
    r = d["ritmo"]
    cli = [r for r in d["clientes"] if r.get("agenda") != "no" and r.get("source") not in ("Celular", "Simulador")]
    ready = [r["score"] or 0 for r in cli if cerebro.es_objetivo(r) and r["status"] == "analizado"]
    minimo = int(e["score_minimo"])
    listas = {str(n): sum(x >= n for x in ready) for n in {45, 60, 75, minimo}}
    names = {r["id"]: r["name"] for r in store.select("pr_leads", [("id", "in", [u["lead_id"] for u in d["ultimos"]])], cols="id,name")} if d["ultimos"] else {}
    at = (d["cron"] or {}).get("at")
    out = {"activo": bool(e.get("activo")), "modo": "auto" if auto else "aprobar", "hoy": len(r["enviados"]), "tope": len(r["turnos"]) or r["cupo"],
           "subiendo": r["cupo"] < int(e["max_por_dia"]), "max": int(e["max_por_dia"]), "frenada": bool(d["freno"]),
           "respondieron": d["respondio"], "parte": {"busco": d["p_busco"], "hallo": d["p_hallo"], "escribio": len(r["enviados"]), "respondieron": d["p_resp"]}, "aprende": d["aprende"], "sin_web": d["sin_web"], "meta": cerebro.meta(s, r["cupo"]),
           "diario": [{"at": x["created_at"], "msg": x["msg"], "mal": x["level"] == "error"} for x in d["diario"]],
           "plan": {"turnos": [t.hour * 60 + t.minute for t in r["turnos"]], "enviados": [t.hour * 60 + t.minute for t in r["enviados"]],
                    "ahora": r["ahora"].hour * 60 + r["ahora"].minute, "desde": int(e["hora_desde"]), "hasta": r["hasta"]},
           "clientes": len(cli), "con_mail": sum(bool(r.get("email")) for r in cli),
           "solo_tel": sum(bool(r.get("phone")) and not r.get("email") for r in cli),
           "faltan": sum(contactos.falta(x, d["buscadas"]) and x["status"] == "analizado" and (x["score"] or 0) >= minimo for x in cli),
           "listas": listas, "score": minimo, "aprobados": d["aprobados"], "borradores": d["borradores"], "proximo": None,
           "ultimos": [{"name": names.get(u["lead_id"], u["to_addr"]), "at": u["sent_at"]} for u in d["ultimos"]],
           "motor": {"at": at, "ok": bool(at) and store.parse_iso(at) > store.parse_iso(store.ago_iso(hours=5)), "clave": bool(CRON_SECRET), "repo": REPO}}
    n = listas[str(minimo)]
    est, why, nxt = _gate(s, r)

    def say(estado, titulo, detalle, proximo=None):
        return dict(out, estado=estado, titulo=con_nombre(titulo), detalle=con_nombre(detalle), proximo=proximo)
    if not out["activo"]:
        return say("dormido", "El bot está dormido", "No se manda ningún mail solo. Elegí las opciones de abajo y prendelo cuando quieras.")
    if not configured():
        return say("trabado", "El bot no puede trabajar", "Falta conectar tu mail.")
    if ritmo.cerrado(r["ahora"]):
        return say("descansa", "El bot ya terminó por hoy", "Hoy trabajó hasta las %d:%02d. Mientras tanto sigue leyendo las respuestas." % divmod(r["fin"], 60), nxt)
    if d["freno"]:
        return say("trabado", "El bot se frenó solo", d["freno"] + " Seguir así puede hacer que Gmail te bloquee: mirá en Mails cuáles rebotaron.")
    if not d["aprobados"] and not (auto and n):
        if not auto and d["borradores"]:
            return say("espera", "El bot te está esperando", "Hay %s mail%s escrito%s para que revises. Los que apruebes salen solos." % (
                (d["borradores"],) + (("s", "s") if d["borradores"] != 1 else ("", ""))))
        if not n:
            if s["recoleccion"].get("activo"):
                return say("busca", "El bot está buscando empresas", "Se quedó sin empresas para escribirles y salió a buscar más. Cuando encuentra una con mail, sigue solo.")
            return say("busca", "El bot no tiene a quién escribirle", "Ya les escribió a todas las que cumplen. Cuando aparezcan nuevas, sigue solo." if d["ultimos"]
                       else "Ninguna empresa con mail llega al puntaje que elegiste.")
        return say("trabaja", "El bot está escribiendo", "Arma los mails y los deja en Para revisar. No manda nada hasta que los apruebes.")
    if est in ("trabado", "descansa"):
        return say(est, "El bot no puede trabajar" if est == "trabado" else "El bot está descansando", why + ".", nxt)
    return say("trabaja", "El bot está trabajando", "Escribe cada mail distinto y lo manda a una hora sorteada.", nxt)


NO_PASO = con_nombre("El control del bot no lo aprobó")
REHACER = con_nombre("El bot lo está rehaciendo")


def _es_competencia(lead):
    """Antes de escribirle busca adentro de su sitio si vende las mismas máquinas. Sin búsquedas gratis, alcanza con lo que ya se leyó."""
    try:
        por = filtro.adentro_de_su_sitio(lead)
    except sources.SinCupo:
        por = filtro.por_su_web(lead)
    if por:
        filtro.marcar(lead, por)
    return bool(por)


def _no_encaja(lead, motivo):
    """Al ir a escribirle se vio que no tiene motivo para comprar: deja de contar como cliente y no se le escribe."""
    store.update_id("pr_leads", lead["id"], {"tipo": "descartar", "score": 20, "status": "analizado", "last_error": ("No encaja: %s" % motivo)[:300]})
    store.log("Dejé afuera a %s: %s" % (lead["name"], motivo))


def _resolver_borrador(s, kind):
    """En automático nadie revisa borradores: el bot rehace uno, lo aprueba si pasa el control y lo descarta si no pasa en 2 intentos.
    No toca los de contactos del celular ni los que escribiste vos. Devuelve True si trabajó en alguno."""
    if cerebro.reciente("revisando", minutes=2):  # lo está haciendo el panel abierto o la otra vuelta del reloj
        return True
    for d in store.select("pr_emails", [("status", "eq", "borrador"), ("kind", "eq", kind)], order="created_at", limit=30):
        lead = store.one("pr_leads", [("id", "eq", d["lead_id"])]) or {}
        if not cerebro.es_objetivo(lead) or lead.get("tipo") != "cliente":
            continue
        cancelar = lambda why: store.update_id("pr_emails", d["id"], {"status": "cancelado", "error": why})
        if lead.get("do_not_contact") or lead.get("status") in ("respondio", "compro", "baja", "descartado"):
            cancelar("La empresa pidió no ser contactada, ya respondió o está descartada.")
            continue
        to = leads.mail_valido(lead)
        if not to:
            cancelar("Su mail no recibe correo")
            store.update_id("pr_leads", lead["id"], {"email": None, "last_error": "Su mail no recibe correo: " + (lead.get("email") or ""),
                                                     **({"status": "analizado"} if lead.get("status") == "borrador" else {})})
            continue
        if d["kind"] == "inicial" and store.count("pr_emails", [("to_addr", "eq", to), ("status", "eq", "enviado")]):
            cancelar("A esa casilla ya se le escribió")
            continue
        if _es_competencia(lead):
            continue
        antes = d.get("error")
        m = re.search(r"intento (\d)", antes or "")
        n = int(m.group(1)) + 1 if m else 1
        marca = "%s (intento %d)" % (REHACER, n)
        if not store.update("pr_emails", [("id", "eq", d["id"]), ("status", "eq", "borrador"), ("error", "eq", antes) if antes else ("error", "is", None)],
                            {"error": marca}):
            continue  # lo tomó otra vuelta
        store.set_kv("revisando", store.now_iso())
        # solo si sigue siendo el mismo borrador: nunca vuelve a la cola uno que mientras tanto se aprobó o se mandó
        guardar = lambda f: store.update("pr_emails", [("id", "eq", d["id"]), ("status", "eq", "borrador"), ("error", "eq", marca)], f)
        try:
            cand = catalog.by_ids(list(dict.fromkeys(((lead.get("analysis") or {}).get("productos") or []) + (d.get("products") or []))))
            out = ai.write_email(lead, lead.get("analysis") or {}, cand, d["kind"], s, True)
        except ai.Compite as e:
            filtro.marcar(lead, str(e))
            store.set_kv("revisando", None)
            return True
        except ai.NoEncaja as e:
            guardar({"status": "cancelado", "error": "No encaja: %s" % e})
            _no_encaja(lead, e)
            store.set_kv("revisando", None)
            return True
        except Exception:
            guardar({"error": antes})  # sin cupo de IA: no gasta intento
            store.set_kv("revisando", None)
            raise
        tope = max(1, int(s["envio"].get("productos_por_mail") or 1))
        f = {"subject": out["subject"], "body": out["body"], "wa_text": out["wa_text"], "to_addr": to, "products": (out["productos"] or [p["id"] for p in cand])[:tope]}
        if to != lead["email"]:
            store.update_id("pr_leads", lead["id"], {"email": to})
        if out.get("revisado"):
            if guardar(dict(f, status="aprobado", error=None)):
                if out.get("estilo_v"):
                    cerebro.anotar_estilo(d["id"], out["estilo_v"])
                store.log("Revisé y aprobé el mail para %s" % lead["name"])
        elif n >= 2:
            if guardar(dict(f, status="cancelado", error=NO_PASO)):
                store.log("Descarté el mail para %s: no quedó bien ni rehaciéndolo" % lead["name"], "warn")
        else:
            guardar(f)
        store.set_kv("revisando", None)
        return True
    return False


def _prepare(s, auto):
    """Deja mails listos: en automático, uno aprobado por adelantado; si revisás vos, hasta 10 borradores esperándote.
    Siempre primero las empresas nuevas: el segundo mail se escribe solo cuando no queda ninguna. Devuelve True si hay una nueva en camino."""
    e = s["envio"]
    tope = 1 if auto else min(10, int(e["max_por_dia"]))
    esperando = lambda op: store.count("pr_emails", [("status", "eq", "aprobado" if auto else "borrador"), ("kind", op, "seguimiento")])
    if (auto and _resolver_borrador(s, "inicial")) or esperando("neq") >= tope or _escribir_nuevo(s, auto):
        return True
    if auto and _resolver_borrador(s, "seguimiento"):
        return False
    dias = int(e.get("seguimiento_dias") or 0)
    if dias > 0 and esperando("eq") < tope:
        _escribir_segundo(s, auto, dias)
    return False


def _de_a_mil(table, where, order, cols):
    """Todas las filas: la base entrega hasta mil por consulta."""
    n = 0
    while True:
        tanda = store.select(table, where, order=order, limit=1000, offset=n, cols=cols)
        yield from tanda
        if len(tanda) < 1000:
            return
        n += 1000


def _escribir_segundo(s, auto, dias):
    """El segundo mail, para la empresa que hace más tiempo espera y todavía no lo recibió. Nunca hay un tercero."""
    primero, segundo = set(), set()
    for m in _de_a_mil("pr_emails", [("kind", "in", ["inicial", "seguimiento"])], "id", "id,lead_id,kind,status,error"):
        if m["kind"] == "seguimiento":
            segundo.add(m["lead_id"])
        elif m["status"] == "enviado" and not m.get("error"):
            primero.add(m["lead_id"])  # solo a quien ya le escribió esta herramienta: marcar una tarjeta como contactada a mano no dispara un mail
    faltan = primero - segundo
    for r in _de_a_mil("pr_leads", [("status", "eq", "contactado"), ("tipo", "eq", "cliente"), ("contacted_at", "lte", store.ago_iso(days=dias)),
                                    ("do_not_contact", "eq", False)], "contacted_at", "id"):
        if r["id"] in faltan:
            d = emailbuild.make_draft(store.one("pr_leads", [("id", "eq", r["id"])]), "seguimiento", s)
            if auto and d["revisado"]:
                store.update_id("pr_emails", d["id"], {"status": "aprobado"})
            return


def _escribir_nuevo(s, auto):
    """Le escribe a la mejor empresa nueva. Devuelve False solo si no queda ninguna."""
    t0 = time.time()
    for r in cerebro.nuevas(s):
        if time.time() - t0 > 14:  # sigue con las demás en la próxima vuelta
            return True
        lead = store.one("pr_leads", [("id", "eq", r["id"]), ("status", "eq", "analizado")])
        if not lead:
            continue
        if store.count("pr_emails", [("to_addr", "eq", lead["email"]), ("status", "eq", "enviado")]):
            store.update_id("pr_leads", lead["id"], {"status": "contactado"})  # misma casilla que otra empresa ya contactada
            continue
        ok = leads.mail_valido(lead)
        if ok != lead["email"]:
            store.update_id("pr_leads", lead["id"], {"email": ok or None, "last_error": None if ok else "Su mail no recibe correo: " + lead["email"]})
            if not ok:
                continue
            lead["email"] = ok
        if _es_competencia(lead):
            continue
        if not store.update("pr_leads", [("id", "eq", lead["id"]), ("status", "eq", "analizado")], {"status": "borrador"}):
            continue  # la tomó otra pestaña
        try:
            d = emailbuild.make_draft(lead, "inicial", s, estricto=auto)
        except (ai.Compite, ai.NoEncaja) as ex:
            filtro.marcar(lead, str(ex)) if isinstance(ex, ai.Compite) else _no_encaja(lead, ex)
            continue
        except Exception:
            store.update_id("pr_leads", lead["id"], {"status": "analizado"})
            raise
        if auto and d["revisado"]:
            store.update_id("pr_emails", d["id"], {"status": "aprobado"})
        elif auto:  # el control no lo dejó pasar: lo rehace solo en la próxima vuelta
            store.log("El mail para %s no quedó bien: lo voy a rehacer" % lead["name"], "warn")
        return True
    return False


def autopilot_step(s):
    """Un paso de la campaña: deja un mail preparado y, si toca, manda UNO."""
    e = s["envio"]
    if not e.get("activo"):
        return {"accion": "nada", "motivo": "Envío automático apagado"}
    if not configured():
        return {"accion": "nada", "motivo": "Mail sin conectar"}
    if ritmo.cerrado():
        return {"accion": "nada", "motivo": "Media jornada: ya terminó por hoy"}
    auto = e.get("modo") == "auto"
    try:
        hay_nuevas = _prepare(s, auto)
    except Exception as ex:  # sin cupo de IA igual tienen que salir los ya aprobados
        store.log("Campaña: no se pudo escribir un mail (%s)" % str(ex)[:150], "warn")
        hay_nuevas = cerebro.listas(s) > 0
    try:
        _health(s)
    except Exception as ex:
        store.log("Campaña: no se pudieron revisar los rebotes (%s)" % str(ex)[:120], "warn")
    if store.get_kv("campania_frenada"):
        return {"accion": "nada", "motivo": "Frenada por rebotes"}
    est, why, _ = _gate(s)
    if est != "listo":
        return {"accion": "nada", "motivo": why}
    aprobado = lambda op: store.select("pr_emails", [("status", "eq", "aprobado"), ("kind", op, "seguimiento")], order="created_at", limit=1)
    nxt = aprobado("neq")
    if not nxt and auto and hay_nuevas:  # el turno dura más de una hora: no se gasta en un segundo mail
        return {"accion": "nada", "motivo": "Está preparando el mail para una empresa nueva"}
    nxt = nxt or aprobado("eq")
    if not nxt:
        return {"accion": "nada", "motivo": "No hay mails aprobados para enviar"}
    if cerebro.reciente("enviando", minutes=3):  # el reloj de Vercel y el de GitHub pueden caer juntos
        return {"accion": "nada", "motivo": "Ya se está mandando uno"}
    store.set_kv("enviando", store.now_iso())
    em = nxt[0]
    # Se reserva antes de mandarlo: si hay dos pestañas abiertas o se corta en el medio, nunca sale dos veces.
    if not store.update("pr_emails", [("id", "eq", em["id"]), ("status", "eq", "aprobado")],
                        {"status": "error", "error": "Se cortó mientras se enviaba. Fijate en Enviados de tu Gmail antes de reintentar."}):
        return {"accion": "nada", "motivo": "Lo está mandando otra pestaña"}
    try:
        send_email(em["id"], s)
        lead = store.one("pr_leads", [("id", "eq", em["lead_id"])]) or {}
        return {"accion": "enviado", "email_id": em["id"], "a": lead.get("name") or em.get("to_addr")}
    except Exception as ex:
        store.log("Campaña: error enviando #%s: %s" % (em["id"], ex), "error")
        return {"accion": "error", "motivo": str(ex)[:200]}
