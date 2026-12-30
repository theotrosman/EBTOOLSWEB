"""La lista para WhatsApp: empresas nuevas con celular, ya filtradas y con el mensaje escrito. Es por donde más contestan.
Primero van las que no publican su mail; si a la campaña le sobran empresas, también las que lo publican (a esas no se les manda el mail mientras esperan).
Cuando no queda ninguna nueva, suma a las que no contestaron el mail o les rebotó: una sola vez cada una, y abajo de las nuevas que vayan apareciendo.

Los WhatsApp no salen solos a propósito: un número que manda mensajes automáticos a desconocidos termina bloqueado.
El bot elige, controla y escribe; mandarlo es un toque desde el panel.
"""
import random
from concurrent.futures import ThreadPoolExecutor

from . import ai, catalog, cerebro, emailbuild, filtro, leads, registro, store, telefono

LISTA = cerebro.WA_LISTA
POR_VUELTA = 3   # cuántas filtra y escribe por vuelta del reloj
REPASO = 6       # cuántas webs vuelve a leer por vuelta para encontrar el celular
ESPERA_DIAS = 4  # si no le mandaste el WhatsApp y tiene mail, le escribe la campaña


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


def mensaje(lead, plan, p, s, por_mail=False):
    """El mismo tono que los mails, más corto. Los textos salen de config.LINEAS, no de la IA. Con por_mail, a quien ya se le escribió y no contestó."""
    neg, linea, revende = s["negocio"]["nombre"], ai._linea(p), plan["relacion"] == "revende"
    ellos = (plan.get("de_ellos") or "").strip().rstrip(".")
    ellos = ellos[:1].lower() + ellos[1:] if ai.DE_ELLOS.match(ellos) else ""
    link = emailbuild.make_links(lead, [p["id"]], "", s, "whatsapp")["productos"][str(p["id"])]
    precios = "precios mayoristas" if revende else "precios"
    uno = "Nos comunicamos de %s, %s." % (neg, linea["giro"])
    dos = ("Vimos que %s y consideramos que nuestra línea de %s puede resultarles útil." if ellos else "Queremos presentarles nuestra línea de %s%s.") % ((ellos, linea["que"]) if ellos else (linea["que"], ""))
    if por_mail:
        dos = "Les habíamos escrito por mail para presentarles nuestra línea de %s. Les dejamos la información también por acá, por si les resulta más cómodo." % linea["que"]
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


def _ids(segunda=False):
    return list(store.get_kv("wa_segunda" if segunda else "wa_lista") or [])


def cuantos():
    return min(LISTA, len(_ids()) + len(_ids(True)))


def _espera(lead, s):
    """Si no le mandaste y la campaña todavía le puede escribir, no espera para siempre: pasados unos días le escribe ella."""
    vence = lead["analysis"]["wa"].get("vence", bool(lead.get("email")))
    return not vence or not s["envio"].get("activo") or store.parse_iso(lead["analysis"]["wa"]["at"]) > store.parse_iso(store.ago_iso(days=ESPERA_DIAS))


def _vigentes(ids, s, segunda=False):
    """Sale de la lista la que ya se contactó (o contestó), se descartó o esperó demasiado teniendo mail."""
    if not ids:
        return []
    rows, sin = {r["id"]: r for r in store.select("pr_leads", [("id", "in", ids)])}, _sin()
    return [rows[i] for i in ids if i in rows and numero(rows[i], sin) and rows[i]["status"] == ("contactado" if segunda else "analizado") and rows[i]["tipo"] == "cliente"
            and not rows[i].get("do_not_contact") and rows[i].get("agenda") != "no" and ((rows[i].get("analysis") or {}).get("wa") or {}).get("texto") and _espera(rows[i], s)]


def _ya_hablados():
    """Números a los que no hay que ofrecerles: ya se les escribió, contestaron, pidieron la baja o están en la lista. Una cadena suele repetir el número."""
    return _numeros([("status", "in", ["contactado", "respondio", "compro", "baja", "descartado"])], [("do_not_contact", "eq", True)], [("id", "in", _ids() or [0])])


def _numeros(*filtros):
    return {numero(r) for w in filtros for r in store.todas("pr_leads", w, "id", "id,phone,whatsapp")} - {""}


def _clientes(s, cols):
    """Empresas nuevas que pasaron el puntaje, de mejor a peor."""
    rows = store.todas("pr_leads", [("tipo", "eq", "cliente"), ("score", "gte", int(s["envio"]["score_minimo"])), ("status", "eq", "analizado"), ("do_not_contact", "eq", False)],
                       "score", "id,name,email,phone,whatsapp,website,source,agenda,score,reviews" + cols, desc=True)
    return [r for r in rows if cerebro.se_ofrece(r)]


def candidatas(s, n):
    vistas, sin, usados = set(store.get_kv("wa_vistas") or []) | set(_ids()), _sin(), _ya_hablados()
    # las que tienen mail, solo si a la campaña le sobran: si no, se quedaría sin nuevas y les volvería a escribir a las mismas
    con_mail = max(0, cerebro.listas(s) - cerebro.meta(s)) if s["envio"].get("activo") else n
    out = []
    for r in sorted(_clientes(s, ""), key=lambda r: (bool(r.get("email")), -(r["score"] or 0), -(r.get("reviews") or 0))):
        num = numero(r, sin)
        if len(out) == n or (r.get("email") and not con_mail):
            break
        if num and num not in usados and r["id"] not in vistas:
            usados.add(num)
            con_mail -= bool(r.get("email"))
            out.append(r["id"])
    return out


def _mails():
    """Por empresa, qué pasó con los mails del bot: {id: "llego" | "reboto"}, las que ya recibieron el segundo y las que tienen uno por salir."""
    paso, segundo, por_salir = {}, set(), set()
    for m in store.todas("pr_emails", [("kind", "in", ["inicial", "seguimiento"])], "id", "id,lead_id,kind,status,error"):
        if m["status"] in ("borrador", "aprobado"):
            por_salir.add(m["lead_id"])
        elif m["status"] == "enviado":
            segundo |= {m["lead_id"]} if m["kind"] == "seguimiento" else set()
            paso[m["lead_id"]] = "llego" if not m.get("error") or paso.get(m["lead_id"]) == "llego" else "reboto"
    return paso, segundo, por_salir


def sin_respuesta(s, n):
    """Las que no contestaron el mail después de los días que se espera para insistir, o a las que les rebotó. Afuera las que ya hablaste vos."""
    dias, vistas, sin = int(s["envio"].get("seguimiento_dias") or 0) or 5, set(store.get_kv("wa_vistas2") or []) | set(_ids(True)), _sin()
    corte, (paso_, _, por_salir), personas = store.parse_iso(store.ago_iso(days=dias)), _mails(), registro.en_persona()
    rows = list(store.todas("pr_leads", [("status", "eq", "contactado")], "score",
                            "id,name,email,phone,whatsapp,website,source,agenda,score,reviews,tipo,do_not_contact,contacted_at", desc=True))
    usados = _numeros([("status", "in", ["respondio", "compro", "baja", "descartado"])], [("do_not_contact", "eq", True)], [("id", "in", _ids() + _ids(True) or [0])]) \
        | {numero(r) for r in rows if r["id"] in personas}
    out = []
    for r in sorted(rows, key=lambda r: (paso_.get(r["id"]) != "reboto", -(r["score"] or 0), -(r.get("reviews") or 0))):  # a las que les rebotó nunca les llegó nada
        num, que = numero(r, sin), paso_.get(r["id"])
        if len(out) < n and que and num and num not in usados and r["id"] not in vistas | personas | por_salir and r.get("tipo") == "cliente" and not r.get("do_not_contact") \
                and (r.get("score") or 0) >= int(s["envio"]["score_minimo"]) and cerebro.se_ofrece(r) and (que == "reboto" or r.get("contacted_at") and store.parse_iso(r["contacted_at"]) < corte):
            usados.add(num)
            out.append(r["id"])
    return out


def _sin_celular(s, n):
    """Clientes con web a los que todavía no se les conoce un celular. Cada web se vuelve a leer una sola vez."""
    hechas = set(store.get_kv("wa_repasadas") or [])
    return [r["id"] for r in _clientes(s, "") if r["id"] not in hechas and leads.domain_of(r.get("website") or "") and not numero(r)][:n]


def repasar(ids):
    """Vuelve a leer la web de esas empresas buscando su celular. No gasta búsquedas ni IA."""
    store.set_kv("wa_repasadas", ([i for i in store.get_kv("wa_repasadas") or [] if i not in ids] + list(ids))[-8000:])

    def una(lead):
        try:
            num = next(iter(telefono.en_texto(lead.get("site_text"))), "") or numero({"whatsapp": leads.scrape(lead["website"]).get("whatsapp")})
        except Exception:
            return ""
        if num:
            store.update_id("pr_leads", lead["id"], {"whatsapp": "https://wa.me/" + num})
        return num and lead["name"]
    rows = [l for l in store.select("pr_leads", [("id", "in", list(ids))]) if not numero(l)]
    hay = [x for x in ThreadPoolExecutor(REPASO).map(una, rows) if x]
    if hay:
        store.log("Encontré en su web el WhatsApp de " + ", ".join(hay))
    return len(hay)


def preparar(lead_id, s, segunda=False):
    """Filtra una empresa y, si pasa, le deja el mensaje escrito. El filtro es el mismo de los mails; como acá mirás vos antes de mandar,
    no se le exige que las pruebas sobren."""
    lead = store.one("pr_leads", [("id", "eq", lead_id)])
    _vista("wa_vistas2" if segunda else "wa_vistas", lead_id)
    if not lead or lead.get("status") != ("contactado" if segunda else "analizado") or not numero(lead, _sin()):
        return False
    if lead.get("email") and not segunda:  # los mismos controles que hace la campaña antes de escribirle
        from . import mail
        if store.count("pr_emails", [("to_addr", "eq", lead["email"]), ("status", "eq", "enviado")]) or mail._es_competencia(lead):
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
    wa = {"producto": p["id"], "at": store.now_iso()}
    if segunda:
        paso_, segundo, _ = _mails()
        wa["segunda"] = paso_.get(lead["id"]) or "llego"
        wa["vence"] = wa["segunda"] == "llego" and lead["id"] not in segundo and int(s["envio"].get("seguimiento_dias") or 0) > 0  # todavía le toca el segundo mail
    wa["texto"] = mensaje(lead, plan, p, s, wa.get("segunda") == "llego")
    store.update_id("pr_leads", lead["id"], {"analysis": dict(lead.get("analysis") or {}, wa=wa)})
    store.set_kv("wa_segunda" if segunda else "wa_lista", [i for i in _ids(segunda) if i != lead["id"]] + [lead["id"]])
    store.log("Dejé listo el WhatsApp para %s%s" % (lead["name"], {"llego": ", que no contestó el mail", "reboto": ", que no recibió el mail"}.get(wa.get("segunda"), "")))
    return True


def _vista(key, lead_id):
    store.set_kv(key, ([i for i in store.get_kv(key) or [] if i != lead_id] + [lead_id])[-3000:])


def _encolar(kind, payload):
    store.insert("pr_tasks", {"kind": kind, "payload": payload, "status": "pendiente", "tries": 0, "grp": "whatsapp", "created_at": store.now_iso()})


def paso(s):
    """En cada vuelta del reloj repone lo que falte en la lista y relee webs para encontrar más celulares."""
    if not (s["envio"].get("activo") or s["recoleccion"].get("activo")):
        return 0
    vivas, viejas = ([r["id"] for r in _vigentes(_ids(x), s, x)] for x in (False, True))
    for key, xs, x in (("wa_lista", vivas, False), ("wa_segunda", viejas, True)):
        if xs != _ids(x):
            store.set_kv(key, xs)
    en_cola = lambda kind: store.count("pr_tasks", [("kind", "eq", kind), ("status", "in", ["pendiente", "procesando"])])
    if not en_cola("celular"):
        faltan = _sin_celular(s, REPASO)
        if faltan:
            _encolar("celular", {"lead_ids": faltan})
    if len(vivas) >= LISTA or cerebro.reciente("ia_descansa", minutes=20) or en_cola("whatsapp"):
        return 0
    nuevas = candidatas(s, min(POR_VUELTA, LISTA - len(vivas)))
    for i in nuevas:
        _encolar("whatsapp", {"lead_id": i})
    otras = sin_respuesta(s, min(POR_VUELTA, LISTA - len(viejas))) if not nuevas and not vivas and len(viejas) < LISTA else []  # solo si no queda ninguna nueva
    for i in otras:
        _encolar("whatsapp", {"lead_id": i, "segunda": True})
    return len(nuevas) + len(otras)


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
    """Se destildó: vuelve a la lista de pendientes, arriba de todo, y la espera cuenta desde ahora."""
    a = lead.get("analysis") or {}
    segunda = lead.get("status") == "contactado"
    if (a.get("wa") or {}).get("texto") and segunda == bool(a["wa"].get("segunda")):
        store.update_id("pr_leads", lead["id"], {"analysis": dict(a, wa=dict(a["wa"], at=store.now_iso()))})
        store.set_kv("wa_segunda" if segunda else "wa_lista", [lead["id"]] + [i for i in _ids(segunda) if i != lead["id"]])


def lista(s):
    out, ya = [], mandados()
    hoy = store.today_start_iso()
    for l in (_vigentes(_ids(), s) + _vigentes(_ids(True), s, True))[:LISTA]:  # las nuevas siempre arriba
        a = l["analysis"]
        p = (catalog.by_ids([a["wa"]["producto"]]) or [None])[0]
        out.append({"id": l["id"], "name": l["name"], "lugar": ", ".join(dict.fromkeys(x for x in (l.get("city"), l.get("province")) if x)), "rubro": a.get("rubro") or l.get("types") or "",
                    "phone": l.get("phone") or "", "numero": numero(l), "texto": a["wa"]["texto"], "score": l.get("score"), "antes": a["wa"].get("segunda") or "", "rating": l.get("rating"), "reviews": l.get("reviews"),
                    "motivo": (a.get("filtro") or {}).get("que_vende") or a.get("resumen") or "", "producto": {"name": ai.lindo(p)["nombre"], "img": p.get("img") or ""} if p else None})
    return {"lista": out, "mandados": ya, "hechos": sum(store.parse_iso(x["at"]) >= store.parse_iso(hoy) for x in ya), "meta": LISTA, "espera": ESPERA_DIAS, "preparando": store.count("pr_tasks", [("kind", "eq", "whatsapp"), ("status", "in", ["pendiente", "procesando"])])}


def quitar(lead_id):
    for key, x in (("wa_lista", False), ("wa_segunda", True)):
        if lead_id in _ids(x):
            store.set_kv(key, [i for i in _ids(x) if i != lead_id])


def sacar(lead_id):
    """La sacaste vos: tampoco se ofrece más adelante, aunque no conteste el mail."""
    quitar(lead_id)
    _vista("wa_vistas2", lead_id)
