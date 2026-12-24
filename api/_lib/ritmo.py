"""El ritmo de la campaña: cuántos mails salen hoy y a qué hora cada uno.

- Cada día se sortea un plan nuevo: más mails a media mañana y media tarde, casi nada al mediodía, y pausas siempre distintas.
- Arranca con pocos por día y va subiendo hasta el tope elegido, que es lo que más cuida a una cuenta nueva.
- Un turno que no se pudo usar se pierde: nunca se "ponen al día" mandando varios juntos.
"""
import hashlib
import random
from datetime import date, timedelta, timezone

from . import store
from .config import SESSION_SECRET, TZ_OFFSET_H

PRIMER_DIA = 5       # mails del primer día
CRECE = 1.3          # cuánto sube por cada día que mandó
VENTANA_MIN = 75     # minutos que tiene un turno para usarse (los relojes gratuitos no son puntuales)
SEPARACION_MIN = 5
# Qué tan activa es cada hora para una empresa. Cada día se deforma al azar, así dos días nunca son iguales.
ACTIVIDAD = {7: .5, 8: .8, 9: 1.1, 10: 1.5, 11: 1.4, 12: .7, 13: .3, 14: .7, 15: 1.3, 16: 1.2, 17: .8, 18: .5, 19: .3}


# Días que se trabaja solo hasta cierta hora (minutos desde las 0 h). Después no busca, no escribe y no manda; sí lee respuestas.
MEDIA_JORNADA = {(12, 24): 15 * 60 + 30}


def fin(day, h2):
    """Minuto en que termina ese día."""
    return min(h2 * 60, MEDIA_JORNADA.get((day.month, day.day), 24 * 60))


def cerrado(ln=None):
    """¿Ya terminó la media jornada de hoy?"""
    ln = ln or store.local_now()
    return ln.hour * 60 + ln.minute >= MEDIA_JORNADA.get((ln.month, ln.day), 24 * 60)


def cupo(tope, dias_previos):
    return max(1, min(int(tope), int(PRIMER_DIA * CRECE ** min(dias_previos, 30))))


def plan(day, h1, h2, n):
    """Minutos (desde las 0 h) en que sale cada mail ese día. Mismo día y opciones = mismo plan; sin la clave no se puede predecir."""
    seed = "%s|%s|%s|%s|%s" % (SESSION_SECRET, day.isoformat(), h1, h2, n)
    rng = random.Random(hashlib.sha256(seed.encode()).hexdigest())
    n = max(1, round(n * rng.uniform(.75, 1)))
    tope = fin(day, h2)
    hours = [h for h in range(h1, h2) if h * 60 < tope]
    if not hours:
        return []
    weights = [ACTIVIDAD.get(h, .2) * rng.uniform(.4, 1.8) for h in hours]
    out = []
    for _ in range(n * 60):
        if len(out) == n:
            break
        t = rng.choices(hours, weights)[0] * 60 + rng.uniform(0, 60)
        if t < tope and all(abs(t - x) >= SEPARACION_MIN + rng.expovariate(1 / 4) for x in out):
            out.append(t)
    return sorted(out)


def _pascua(y):
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = (a + 11 * h + 22 * k) // 451
    return date(y, (h + k - 7 * m + 114) // 31, (h + k - 7 * m + 114) % 31 + 1)


def feriado(d):
    """Feriados argentinos y el 31/12: esos días nadie manda mails de trabajo. El 24/12 es media jornada."""
    if (d.month, d.day) in {(1, 1), (3, 24), (4, 2), (5, 1), (5, 25), (6, 20), (7, 9), (12, 8), (12, 25), (12, 31)}:
        return True
    if (d - _pascua(d.year)).days in (-48, -47, -2):  # carnaval y viernes santo
        return True
    for m, n in ((6, 17), (8, 17), (10, 12), (11, 20)):  # trasladables: al lunes
        f = date(d.year, m, n)
        f += timedelta(days={1: -1, 2: -2, 3: 4, 4: 3}.get(f.weekday(), 0))
        if d == f:
            return True
    return False


def _local(iso):
    return store.parse_iso(iso).astimezone(timezone.utc) + timedelta(hours=TZ_OFFSET_H)


def to_utc(t):
    return (t - timedelta(hours=TZ_OFFSET_H)).isoformat(timespec="seconds")


def _slots(day0, e, n):
    return [day0 + timedelta(minutes=m) for m in plan(day0.date(), int(e["hora_desde"]), int(e["hora_hasta"]), n)]


def hoy(s):
    """El plan de hoy y lo que ya salió. Horas en 'reloj argentino'."""
    e, ln = s["envio"], store.local_now()
    rows = store.select("pr_emails", [("status", "eq", "enviado")], order="sent_at", desc=True, limit=1000, cols="id,sent_at")
    sent = sorted(_local(r["sent_at"]) for r in rows if r.get("sent_at"))
    today = [t for t in sent if t.date() == ln.date()]
    prev = len({t.date() for t in sent if t.date() < ln.date()})
    day0 = ln.replace(hour=0, minute=0, second=0, microsecond=0)
    ok = bool(e.get("dias")) and int(e["hora_hasta"]) > int(e["hora_desde"])
    n = cupo(e["max_por_dia"], prev)
    habil = lambda t: t.weekday() in e["dias"] and not feriado(t.date())
    slots = _slots(day0, e, n) if ok and habil(ln) else []
    nxt = next((t for t in slots if t > ln), None)
    if ok and not nxt:
        for i in range(1, 15):
            d = day0 + timedelta(days=i)
            sl = _slots(d, e, cupo(e["max_por_dia"], prev + bool(today))) if habil(d) else []
            if sl:
                nxt = sl[0]
                break
    return {"ok": ok, "ahora": ln, "turnos": slots, "enviados": today, "ultimo": sent[-1] if sent else None, "proximo": nxt, "cupo": n, "hasta": -(-fin(ln, int(e["hora_hasta"])) // 60), "fin": fin(ln, int(e["hora_hasta"]))}


def turno(r):
    """¿Toca mandar uno ahora? Sí, si hay un turno reciente que todavía nadie usó."""
    past = [t for t in r["turnos"] if t <= r["ahora"]]
    if not past or r["ahora"].hour * 60 + r["ahora"].minute >= r["fin"] or len(r["enviados"]) >= len(r["turnos"]) or r["ahora"] - past[-1] > timedelta(minutes=VENTANA_MIN):
        return False
    last = r["ultimo"]
    return not last or (last < past[-1] and r["ahora"] - last >= timedelta(minutes=SEPARACION_MIN))
