"""Configuración del prospector. Todo lo secreto viene de variables de entorno
(Vercel -> Settings -> Environment Variables, o un archivo .env local que NO se sube)."""
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _load_dotenv():
    f = ROOT / ".env"
    if not f.exists():
        return
    for line in f.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv()


def env(key, default=""):
    return (os.environ.get(key) or os.environ.get(key.lower()) or default).strip()  # también en minúscula


# --- Supabase (misma base que el sitio) ---
SUPABASE_URL = env("SUPABASE_URL", "https://orrvqtrjvzksvgstkjle.supabase.co").rstrip("/")
SUPABASE_PUBLIC_KEY = env("SUPABASE_ANON_KEY", "sb_publishable_HdN7h-7jwukoaRFIDI6vWg_Nhg7Q1Z5")
SUPABASE_SERVICE_KEY = env("SUPABASE_SERVICE_ROLE_KEY") or env("SUPABASE_SECRET_KEY")

# --- Acceso ---
PANEL_PIN = env("PANEL_PIN")
SESSION_SECRET = env("SESSION_SECRET")
CRON_SECRET = env("CRON_SECRET")
REPO = "/".join(x for x in (env("VERCEL_GIT_REPO_OWNER"), env("VERCEL_GIT_REPO_SLUG")) if x)  # Vercel los completa solo
PIN_MAX_TRIES = 3           # por dispositivo
PIN_WINDOW_H = 4            # horas
PIN_IP_MAX_TRIES = 10       # respaldo anti-bypass (alguien que borra el id del dispositivo)
SESSION_HOURS = 12

# --- IA / fuentes ---
def _groq_keys():
    """GROQ_API_KEY, GROQ_API_KEY_2, GROQ_API_KEY_3... (también en minúscula). Se rotan al llegar al límite."""
    found = []
    for k, v in os.environ.items():
        m = re.match(r"^groq_api_key(?:_(\d+))?$", k, re.I)
        if m and v.strip():
            found.append((int(m.group(1) or 1), v.strip()))
    keys = []
    # La 2 va primero (la principal); la 1 y las demás quedan de respaldo.
    for _, v in sorted(found, key=lambda x: (0 if x[0] == 2 else 1, x[0])):
        if v not in keys:
            keys.append(v)
    return keys


GROQ_API_KEYS = _groq_keys()
GROQ_API_KEY = GROQ_API_KEYS[0] if GROQ_API_KEYS else ""
GROQ_MODELS = [m.strip() for m in env("GROQ_MODELS", "openai/gpt-oss-120b,openai/gpt-oss-20b,qwen/qwen3.8-27b").split(",") if m.strip()]
GOOGLE_MAPS_API_KEY = env("GOOGLE_MAPS_API_KEY")
GOOGLE_TOPE_MES = int(env("GOOGLE_TOPE_MES", "900") or 0)  # pedidos por mes de cada tipo; el límite gratis de Google es 1000
BRAVE_SEARCH_API_KEY = env("BRAVE_SEARCH_API_KEY")   # búsqueda web (pide tarjeta)
SERPER_API_KEY = env("SERPER_API_KEY")               # búsqueda web: 2500 gratis, sin tarjeta

# --- Mail (opcional) ---
SMTP_HOST = env("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(env("SMTP_PORT", "465") or 465)
SMTP_USER = env("SMTP_USER")
SMTP_PASS = env("SMTP_PASS").replace(" ", "")
IMAP_HOST = env("IMAP_HOST", "imap.gmail.com")

TELEGRAM_BOT_TOKEN = env("TELEGRAM_BOT_TOKEN")
TELEGRAM_CHAT_ID = env("TELEGRAM_CHAT_ID")

TZ_OFFSET_H = -3  # Argentina

BOT_NOMBRE = env("BOT_NOMBRE", "EBoti")  # cómo se llama el bot en el panel; vacío = "el bot". Nunca aparece en los mails


def con_nombre(text):
    """"El bot está dormido" -> "EBoti está dormido"."""
    if not BOT_NOMBRE:
        return text
    for a, b in ((r"\bdel bot\b", "de " + BOT_NOMBRE), (r"\bal bot\b", "a " + BOT_NOMBRE), (r"\b[Ee]l bot\b", BOT_NOMBRE)):
        text = re.sub(a, b, text)
    return text


# Valores por defecto de la configuración editable desde el panel (tabla pr_settings).
DEFAULT_SETTINGS = {
    "negocio": {
        "nombre": "EBTOOLS",
        "web": "https://www.ebtools.com.ar",
        "whatsapp": "5491171349389",
        "descripcion": ("Importadores directos de herramientas e insumos industriales en Argentina: "
                        "clipeadoras y clips para embutidos, embutidoras, picadoras, maquinaria gastronómica, "
                        "herramientas neumáticas, grampas y clavos, repuestos de compresor, herramientas para "
                        "construcción y agro. Envíos a todo el país y precios de importador para mayoristas."),
        "firma": "Equipo EBTOOLS\nwww.ebtools.com.ar · WhatsApp +54 9 11 7134-9389",
        "remitente": "EBTOOLS",
        "tono": "cercano y profesional, español rioplatense (vos)",
        "logo": "https://www.ebtools.com.ar/assets/logo.png",
        "color": "#F47B20",
    },
    "links": {
        "inicio": "{web}/?m={lead}&c={campania}",
        "producto": "{web}/producto?id={id}&m={lead}&c={campania}",
        "whatsapp": "{web}/?m={lead}&c={campania}&wa=1&wp={productos}&wt={texto}",
    },
    "busqueda": {
        "objetivo": "Mayoristas y distribuidores que puedan usar o revender clipeadoras y clips EBTOOLS",
        "max_por_consulta": 40,
        "fuentes": ["google", "osm"],
    },
    "recoleccion": {
        "activo": True,             # junta clientes nuevos sola cada 2 h (GitHub Actions). NO contacta a nadie.
        "objetivo": "Mayoristas y distribuidores que puedan usar o revender clipeadoras y clips EBTOOLS",
        "consultas": ["distribuidora insumos para carnicerías", "mayorista insumos para frigoríficos",
                      "insumos para chacinados y embutidos", "distribuidora de tripas para embutidos",
                      "mayorista equipamiento gastronómico", "ferretería industrial mayorista"],
        "palabras": ["frigorif", "chacinad", "embutid", "carnic", "tripa"],
        "zonas": [],                # vacío = va rotando por todas las provincias
        "fuentes": ["google", "web", "datos", "osm"],
        "por_ciclo": 3,             # búsquedas nuevas en cada ciclo
        "max_por_busqueda": 20,
        "agenda_score": 60,         # puntaje mínimo para sugerirlo en la Agenda
    },
    "envio": {
        "activo": False,            # el envío automático arranca APAGADO
        "modo": "aprobar",          # aprobar = solo manda lo que aprobaste | auto = arma y manda solo
        "score_minimo": 60,
        "max_por_dia": 25,
        "hora_desde": 9,
        "hora_hasta": 18,
        "dias": [0, 1, 2, 3, 4],    # 0 = lunes
        "seguimiento_dias": 5,      # 0 = sin seguimiento
        "campania": "prospeccion",
        "estilo": "diseno",         # diseno = logo, fotos y botones | personal = solo texto corto
        "adjuntar_fotos": True,
        "productos_por_mail": 3,
    },
}
