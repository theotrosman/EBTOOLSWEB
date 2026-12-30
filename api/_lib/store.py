"""Acceso a datos. En Vercel usa Supabase (PostgREST con la service role key).
Sin SUPABASE_SERVICE_ROLE_KEY usa un SQLite local (modo prueba en tu compu).

Filtros: lista de tuplas (columna, operador, valor)
  operadores: eq, neq, gt, gte, lt, lte, in, is (None), ilike (con %)
"""
import json
import re
import sqlite3
import sys
import threading
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from . import ajeno, http
from .config import ROOT, SUPABASE_SERVICE_KEY, SUPABASE_URL, TZ_OFFSET_H

JSON_COLS = {"analysis", "emails", "queries", "zones", "sources", "products", "payload", "value", "meta", "permisos"}
TABLES = {
    "pr_searches": "id integer primary key autoincrement, objetivo text, queries text, zones text, sources text, status text default 'corriendo', found integer default 0, nuevos integer default 0, created_at text",
    "pr_leads": ("id integer primary key autoincrement, dedupe_key text unique, name text, source text, source_ref text, search_id integer, "
                 "address text, city text, province text, phone text, email text, emails text, whatsapp text, instagram text, website text, "
                 "maps_url text, rating real, reviews integer, types text, rubro_fuente text, cuit text, site_text text, status text default 'nuevo', "
                 "tipo text, score integer, analysis text, notes text, do_not_contact integer default 0, last_error text, contacted_at text, "
                 "replied_at text, agenda text, destacado integer default 0, foto text, foto_ref text, created_at text, updated_at text"),
    "pr_emails": ("id integer primary key autoincrement, lead_id integer, kind text default 'inicial', campaign text, to_addr text, subject text, "
                  "body text, products text, wa_text text, status text default 'borrador', error text, message_id text, created_at text, sent_at text"),
    "pr_tasks": "id integer primary key autoincrement, kind text, payload text, status text default 'pendiente', tries integer default 0, error text, grp text, created_at text, claimed_at text, done_at text",
    "pr_settings": "key text primary key, value text",
    "pr_reports": "id integer primary key autoincrement, kind text, content text, created_at text",
    "pr_pin_attempts": "id integer primary key autoincrement, device text, ip text, ok integer, created_at text",
    "pr_log": "id integer primary key autoincrement, level text, msg text, created_at text",
    "panel_usuarios": "id text primary key, usuario text unique, nombre text, es_admin integer default 0, permisos text, activo integer default 1, visto_at text, created_at text",
    "panel_intentos": "id integer primary key autoincrement, created_at text, usuario text, ip text, ok integer default 0",
    "ml_cuenta": ("id integer primary key default 1, user_id integer, nickname text default '', access_token text, refresh_token text, vence text, candado text default '1970-01-01T00:00:00+00:00', "
                  "desde text, hasta text, sincronizado text default '1970-01-01T00:00:00+00:00', publicado text default '1970-01-01T00:00:00+00:00', error text, conecto text default '', con_stock integer default 0, "
                  "salidas text default '1970-01-01T00:00:00+00:00', con_full integer default 0"),
    "ml_publicaciones": "item text, variante text default '', titulo text default '', foto text default '', sku text default '', product_id integer, unidades integer default 1, ignorar integer default 0, vinculo text default '', stock integer, en_full integer, inventario text default '', activa integer default 1, primary key (item, variante)",
    "ml_lineas": "orden text, item text, variante text default '', venta_id integer, cantidad integer, cancelada integer default 0, envio text default ''",
    "panel_historial": "id integer primary key autoincrement, created_at text, quien text, quien_nombre text, accion text, cosa text, cosa_id text, nombre text, detalle text",
}


def now_iso():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ago_iso(**kw):
    return (datetime.now(timezone.utc) - timedelta(**kw)).isoformat(timespec="seconds")


def local_now():
    return datetime.now(timezone.utc) + timedelta(hours=TZ_OFFSET_H)


def today_start_iso():
    """00:00 de hoy en Argentina, expresado en UTC."""
    ln = local_now().replace(hour=0, minute=0, second=0, microsecond=0)
    return (ln - timedelta(hours=TZ_OFFSET_H)).replace(tzinfo=timezone.utc).isoformat(timespec="seconds")


def parse_iso(s):
    s = re.sub(r"\.\d+", "", str(s or "")).replace("Z", "+00:00").replace(" ", "T")
    d = datetime.fromisoformat(s)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def mode():
    return "supabase" if SUPABASE_SERVICE_KEY else "local"


PAGED = {"pr_leads", "pr_emails"}


# =========================================================================== Supabase
class _Rest:
    def __init__(self):
        self.base = SUPABASE_URL + "/rest/v1/"
        # Claves nuevas (sb_secret_...) van solo en "apikey"; las viejas (JWT service_role) también como Bearer.
        # Comprimido pesa de 3 a 5 veces menos, y lo que baja cuenta para la cuota de Supabase.
        self.h = {"apikey": SUPABASE_SERVICE_KEY, "User-Agent": "ebtools-prospector-server/1.0", "Accept-Encoding": "gzip"}
        if not SUPABASE_SERVICE_KEY.startswith("sb_"):
            self.h["Authorization"] = "Bearer " + SUPABASE_SERVICE_KEY

    @staticmethod
    def _val(v):
        if isinstance(v, bool):
            return "true" if v else "false"
        return str(v)

    def _params(self, where):
        out = []
        for col, op, val in where or []:
            if op == "in":
                items = ",".join('"%s"' % re.sub(r'["\\]', "", str(x)) for x in val) if val else '""'
                out.append((col, "in.(%s)" % items))
            elif op == "is":
                out.append((col, "is.null" if val is None else "is.%s" % self._val(val)))
            elif op == "ilike":
                out.append((col, "ilike." + str(val).replace("%", "*")))
            elif op == "cs":
                out.append((col, "cs." + str(val)))
            else:
                out.append((col, "%s.%s" % (op, self._val(val))))
        return out

    def _call(self, method, table, params=None, body=None, prefer=None):
        url = self.base + table + ("?" + urllib.parse.urlencode(params) if params else "")
        h = dict(self.h)
        if prefer:
            h["Prefer"] = prefer
        r = http.request(method, url, json_body=body, headers=h, timeout=30)
        if r.status >= 300:
            raise RuntimeError("Supabase %s %s: %s" % (r.status, table, r.text[:300]))
        return r

    def select(self, table, where=None, order=None, desc=False, limit=None, offset=None, cols="*"):
        p = [("select", cols)] + self._params(where)
        if order:
            # sin dato, al final; y a igual valor desempata el id, para que las páginas no repitan ni salteen filas
            tie = ",id.desc" if table in PAGED and order != "id" else ""
            p.append(("order", "%s.%s.nullslast%s" % (order, "desc" if desc else "asc", tie)))
        if limit:
            p.append(("limit", str(limit)))
        if offset:
            p.append(("offset", str(offset)))
        return self._call("GET", table, p).json() or []

    def count(self, table, where=None):
        p = [("select", "id")] + self._params(where) + [("limit", "1")]
        r = self._call("GET", table, p, prefer="count=exact")
        rng = r.headers.get("content-range", "*/0")
        return int(rng.split("/")[-1] or 0) if rng.split("/")[-1] != "*" else 0

    def insert(self, table, rows):
        return self._call("POST", table, None, rows, prefer="return=representation").json() or []

    def update(self, table, where, fields):
        return self._call("PATCH", table, self._params(where), fields, prefer="return=representation").json() or []

    def rpc(self, funcion, datos):
        return self._call("POST", "rpc/" + funcion, None, datos).json()

    def upsert(self, table, rows, on_conflict):
        return self._call("POST", table, [("on_conflict", on_conflict)], rows,
                          prefer="return=representation,resolution=merge-duplicates").json() or []

    def delete(self, table, where):
        self._call("DELETE", table, self._params(where), prefer="return=minimal")


# =========================================================================== SQLite local
class _Local:
    OPS = {"eq": "=", "neq": "!=", "gt": ">", "gte": ">=", "lt": "<", "lte": "<=", "ilike": "like"}

    def __init__(self):
        (ROOT / ".local").mkdir(exist_ok=True)
        self.path = ROOT / ".local" / "prospector.db"
        self.lock = threading.RLock()
        with self._con() as c:
            for t, cols in TABLES.items():
                c.execute("create table if not exists %s (%s)" % (t, cols))
            for col in ("agenda text", "destacado integer default 0", "foto text", "foto_ref text"):
                try:
                    c.execute("alter table pr_leads add column " + col)
                except sqlite3.OperationalError:
                    pass

    def _con(self):
        c = sqlite3.connect(self.path, timeout=30, check_same_thread=False)
        c.row_factory = sqlite3.Row
        return c

    @staticmethod
    def _enc(row):
        return {k: (json.dumps(v, ensure_ascii=False) if k in JSON_COLS and v is not None and not isinstance(v, str)
                    else int(v) if isinstance(v, bool) else v) for k, v in row.items()}

    @staticmethod
    def _dec(row):
        d = dict(row)
        for k in JSON_COLS & d.keys():
            if isinstance(d[k], str):
                try:
                    d[k] = json.loads(d[k])
                except json.JSONDecodeError:
                    pass
        for b in ("do_not_contact", "destacado"):
            if b in d:
                d[b] = bool(d[b])
        if "ok" in d and d["ok"] is not None:
            d["ok"] = bool(d["ok"])
        return d

    def _where(self, where):
        parts, vals = [], []
        for col, op, val in where or []:
            if not re.match(r"^\w+$", col):
                raise ValueError("columna inválida")
            if op == "in":
                if not val:
                    parts.append("0")
                    continue
                parts.append("%s in (%s)" % (col, ",".join("?" * len(val))))
                vals += list(val)
            elif op == "is":
                parts.append("%s is null" % col if val is None else "%s = ?" % col)
                if val is not None:
                    vals.append(int(val) if isinstance(val, bool) else val)
            else:
                parts.append("%s %s ?" % (col, self.OPS[op]))
                vals.append(int(val) if isinstance(val, bool) else val)
        return (" where " + " and ".join(parts)) if parts else "", vals

    def select(self, table, where=None, order=None, desc=False, limit=None, offset=None, cols="*"):
        w, v = self._where(where)
        sql = "select %s from %s%s" % (cols if re.match(r"^[\w,\s*]+$", cols) else "*", table, w)
        if order:
            sql += " order by %s %s%s" % (order, "desc" if desc else "asc", ", id desc" if table in PAGED and order != "id" else "")
        if limit:
            sql += " limit %d" % int(limit)
            if offset:
                sql += " offset %d" % int(offset)
        with self._con() as c:
            return [self._dec(r) for r in c.execute(sql, v).fetchall()]

    def count(self, table, where=None):
        w, v = self._where(where)
        with self._con() as c:
            return c.execute("select count(*) from %s%s" % (table, w), v).fetchone()[0]

    def insert(self, table, rows):
        rows = rows if isinstance(rows, list) else [rows]
        out = []
        with self.lock, self._con() as c:
            for row in rows:
                r = self._enc(row)
                cur = c.execute("insert into %s (%s) values (%s)" % (table, ",".join(r), ",".join("?" * len(r))), list(r.values()))
                key = "key" if table == "pr_settings" else "rowid"
                kv = row.get("key") if key == "key" else cur.lastrowid
                out.append(self._dec(c.execute("select * from %s where %s=?" % (table, key), (kv,)).fetchone()))
        return out

    def update(self, table, where, fields):
        r = self._enc(fields)
        w, v = self._where(where)
        with self.lock, self._con() as c:
            ids = [x[0] for x in c.execute("select rowid from %s%s" % (table, w), v).fetchall()]
            if not ids:
                return []
            c.execute("update %s set %s where rowid in (%s)" % (table, ",".join("%s=?" % k for k in r), ",".join("?" * len(ids))),
                      list(r.values()) + ids)
            return [self._dec(x) for x in c.execute("select * from %s where rowid in (%s)" % (table, ",".join("?" * len(ids))), ids)]

    def upsert(self, table, rows, on_conflict):
        rows = rows if isinstance(rows, list) else [rows]
        out = []
        for row in rows:
            cual = [(c, "eq", row[c]) for c in on_conflict.split(",")]
            out += self.update(table, cual, row) if self.select(table, cual) else self.insert(table, row)
        return out

    def delete(self, table, where):
        w, v = self._where(where)
        with self.lock, self._con() as c:
            c.execute("delete from %s%s" % (table, w), v)


_db = None


def db():
    global _db
    if _db is None:
        _db = _Rest() if mode() == "supabase" else _Local()
    return _db


# =========================================================================== atajos
def select(*a, **kw):
    return db().select(*a, **kw)


def todas(table, where, order, cols, desc=False):
    """Todas las filas: la base entrega hasta mil por consulta."""
    n = 0
    while True:
        tanda = select(table, where, order=order, desc=desc, limit=1000, offset=n, cols=cols)
        yield from tanda
        if len(tanda) < 1000:
            return
        n += 1000


def one(table, where, **kw):
    r = db().select(table, where, limit=1, **kw)
    return r[0] if r else None


def count(table, where=None):
    return db().count(table, where)


def insert_varias(table, rows):
    """Todas en un solo pedido. Devuelve las guardadas."""
    return db().insert(table, [ajeno.ficha(r) for r in rows] if table == "pr_leads" else rows) if rows else []


def insert(table, row):
    r = db().insert(table, ajeno.ficha(row) if table == "pr_leads" else row)
    return r[0] if r else None


def update(table, where, fields):
    if table == "pr_leads":
        fields = dict(ajeno.ficha(fields), updated_at=now_iso())
    return db().update(table, where, fields)


def update_id(table, id_, fields):
    r = update(table, [("id", "eq", id_)], fields)
    return r[0] if r else None


def delete(table, where):
    db().delete(table, where)


def parallel(**jobs):
    """Corre varias consultas a la vez y devuelve {nombre: resultado}: la pantalla espera la más lenta, no la suma."""
    if mode() == "local":
        return {k: f() for k, f in jobs.items()}
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {k: ex.submit(f) for k, f in jobs.items()}
        return {k: f.result() for k, f in futs.items()}


PEDIDOS = {"usuario_guardar": "guardar un usuario", "entrar": "entrar al panel", "login": "entrar a Prospección", "preguntar": "contestar una pregunta", "ml_traer": "traer las ventas de Mercado Libre",
           "ml_conectar": "conectar Mercado Libre", "respaldo_nuevo": "hacer la copia", "cron": "la tarea automática"}


def claro(msg):
    """El diario lo lee gente: qué falló y qué pasó, sin códigos ni la respuesta cruda de la base."""
    def motivo(m):
        n = int(m[1])
        return "la base no dio permiso." if n in (401, 403) else "la base está con problemas: hay que probar de nuevo en un rato." if n >= 500 or n == 429 else "la base no aceptó un dato."
    t = re.sub(r"Supabase(?: Auth)? (\d{3})\b.*", motivo, str(msg), flags=re.S)
    return re.sub(r"^Error en (\w+): ", lambda m: "No se pudo %s: " % PEDIDOS[m[1]] if m[1] in PEDIDOS else "Algo falló en Prospección: ", t)


def log(msg, level="info"):
    if claro(msg) != str(msg):  # el detalle, para quien arregla: queda en los registros del servidor
        print(str(msg)[:1500], file=sys.stderr)
    try:
        insert("pr_log", {"level": level, "msg": claro(msg)[:500], "created_at": now_iso()})
    except Exception:
        pass


# ---------- settings ----------
def get_settings():
    from .config import DEFAULT_SETTINGS
    stored = {r["key"]: r["value"] for r in select("pr_settings")}
    out = {}
    for sec, defaults in DEFAULT_SETTINGS.items():
        val = stored.get(sec)
        out[sec] = dict(defaults, **val) if isinstance(defaults, dict) and isinstance(val, dict) else defaults
    return out


def save_settings(section, value):
    db().upsert("pr_settings", {"key": section, "value": value}, "key")


def get_kv(key, default=None):
    r = one("pr_settings", [("key", "eq", key)])
    return r["value"] if r else default


def rpc(funcion, **datos):
    """Una función de la base (db/schema.sql), con la clave del servidor."""
    return db().rpc(funcion, datos)


def upsert(table, rows, on_conflict):
    return db().upsert(table, rows, on_conflict)


def set_kv(key, value):
    db().upsert("pr_settings", {"key": key, "value": value}, "key")
