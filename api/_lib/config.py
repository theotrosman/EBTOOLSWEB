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
# --- A quién buscar. "búsqueda | Provincia" = solo ahí; sin barra va rotando por todo el país.
# "productos" son líneas del catálogo (categoría o subcategoría), de la más a la menos indicada.
RUBROS = [
    {"rubro": "Frigoríficos", "productos": ["Clipeadoras", "Picadoras", "Delantales", "Mezcladoras"], "buscar": [
        "frigorífico venta mayorista de carne", "matadero frigorífico regional", "frigorífico de cerdos", "frigorífico avícola", "sala de desposte de carne vacuna", "frigorífico de cordero y carnes exóticas"]},
    {"rubro": "Carnicerías", "productos": ["Picadoras", "Tiernizadores", "Hamburguesas", "Delantales", "Embutidoras"], "buscar": [
        "cadena de carnicerías sucursales", "carnicería con envíos a domicilio", "carnicería premium cortes seleccionados", "carnicería mayorista", "venta de carne por mayor para restaurantes", "carnes envasadas al vacío venta online"]},
    {"rubro": "Chacinados y embutidos", "productos": ["Embutidoras", "Clipeadoras", "Atadoras de Embutidos", "Mezcladoras", "Pinzas Manuales"], "buscar": [
        "fábrica de chacinados", "fábrica de embutidos artesanales", "elaboración de salames y jamones", "fábrica de chorizos y morcillas", "productor de salame artesanal", "fábrica de salchichas"]},
    {"rubro": "Fiambrerías y queserías", "productos": ["Cortadoras de Fiambre", "Ralladores", "Clipeadoras"], "buscar": [
        "fiambrería y quesería", "cadena de fiambrerías", "distribuidora de fiambres y quesos", "picadas y tablas de fiambres a domicilio", "rotisería y fiambrería", "fábrica de quesos venta mayorista"]},
    {"rubro": "Charcuterías", "productos": ["Cortadoras de Fiambre", "Embutidoras", "Atadoras de Embutidos"], "buscar": [
        "charcutería artesanal", "charcutería gourmet tienda online", "delicatessen jamones y quesos importados", "ahumados y curados artesanales"]},
    {"rubro": "Hamburguesas y milanesas", "productos": ["Hamburguesas", "Picadoras", "Tiernizadores", "Mezcladoras"], "buscar": [
        "fábrica de hamburguesas", "hamburguesas congeladas mayorista", "fábrica de milanesas y rebozados", "cadena de hamburgueserías", "elaboración de medallones de carne"]},
    {"rubro": "Pollerías y granjas", "productos": ["Clipeadoras", "Picadoras", "Delantales"], "buscar": [
        "distribuidora de pollos por mayor", "pollo trozado mayorista", "cadena de pollerías granja", "granja de productos frescos con delivery"]},
    {"rubro": "Verdulerías y fruterías", "productos": ["Clipeadora", "Exprimidores", "Peladoras", "Multiprocesadoras"], "buscar": [
        "verdulería con envíos a domicilio", "cadena de verdulerías", "frutas y verduras por mayor", "bolsón de verduras agroecológicas", "frutería mayorista"]},
    # tipo Palta Sagrada: mayoristas de frutas, verduras e insumos que abastecen restaurantes, catering y cocinas grandes
    {"rubro": "Proveedores de restaurantes", "productos": ["Peladoras", "Multiprocesadoras", "Exprimidores", "Clipeadora"], "buscar": [
        "distribuidora de frutas y verduras para restaurantes", "proveedor de verduras para hoteles y catering", "distribuidora de paltas", "mayorista de insumos para sushi",
        "verduras peladas y cortadas para gastronomía", "papas peladas para restaurantes", "proveedor gastronómico integral restaurantes", "distribuidora de alimentos para grandes cocinas"]},
    {"rubro": "Mercados concentradores", "productos": ["Peladoras", "Clipeadora", "Cortadoras de Fiambre", "Multiprocesadoras"], "buscar": [
        "distribuidor gastronómico mercado central | Buenos Aires", "puesto frutas y verduras mercado central tapiales | Buenos Aires", "distribuidora de carnes mercado central | Buenos Aires",
        "fiambres y quesos mayorista mercado central | Buenos Aires", "puestos mercado regional la plata frutihortícola | Buenos Aires", "mercado de productores rosario distribuidora | Santa Fe",
        "mercado de abasto córdoba distribuidora | Córdoba", "mercofrut puestos mayoristas | Tucumán", "mercado cooperativo guaymallén mayorista | Mendoza"]},
    {"rubro": "Bazares y equipamiento gastronómico", "productos": ["Picadoras", "Embutidoras", "Cortadoras de Fiambre", "Peladoras", "Exprimidores"], "buscar": [
        "bazar gastronómico", "bazar gastronómico mayorista", "equipamiento para carnicerías", "máquinas para gastronomía venta", "equipamiento para restaurantes y hoteles", "maquinaria para industria alimenticia"]},
    {"rubro": "Insumos, tripas y envases", "productos": ["Clipeadoras", "Clips", "Atadoras de Embutidos", "Pinzas Manuales"], "buscar": [
        "tripas y condimentos para embutidos", "distribuidora de bolsas y envases", "envases descartables mayorista", "mallas y redes para alimentos", "bolsas para vacío y film mayorista", "especias y aditivos para la industria cárnica"]},
    {"rubro": "Catering, viandas y comedores", "productos": ["Peladoras", "Multiprocesadoras", "Cortadoras de Fiambre", "Exprimidores"], "buscar": [
        "servicio de catering para empresas", "concesionario de comedores industriales", "viandas congeladas saludables", "cocina industrial elaboración de comidas", "cadena de parrillas restaurante"]},
    {"rubro": "Papas, congelados y pastas", "productos": ["Peladoras", "Multiprocesadoras", "Picadoras", "Ralladores"], "buscar": [
        "distribuidora de papas fritas congeladas", "fábrica de snacks papas fritas", "fábrica de empanadas mayorista", "fábrica de pastas frescas"]},
    {"rubro": "Supermercados y mayoristas", "productos": ["Cortadoras de Fiambre", "Picadoras", "Clipeadoras"], "buscar": [
        "supermercado mayorista", "distribuidora de alimentos por mayor", "cadena de supermercados regional"]},
    {"rubro": "Viñedos, huertas y viveros", "productos": ["Atadoras", "Injertadora", "Tijeras", "Serruchos"], "buscar": [
        "vivero de frutales", "insumos para viñedos y frutales", "productor de tomate bajo invernadero", "agropecuaria insumos para huerta y poda", "empaque de frutas en malla"]},
    {"rubro": "Ferreterías y compresores", "productos": ["Llaves Pistola", "Sopletes", "Acoples", "Mangueras", "Pistolas para Pintar"], "buscar": [
        "ferretería mayorista", "distribuidora de herramientas", "herramientas neumáticas venta", "repuestos de compresores de aire", "bulonera y herramientas"]},
    {"rubro": "Talleres y gomerías", "productos": ["Llaves Pistola", "Graseras", "Pistolas para Pintar", "Arenadoras"], "buscar": [
        "gomería de camiones", "lubricentro sucursales", "arenado y granallado de metales"]},
    {"rubro": "Alambrados, jaulas y construcción", "productos": ["Abrochadoras", "Gaviones", "Revocadoras", "Clips"], "buscar": [
        "fábrica de alambrados perimetrales", "fábrica de jaulas", "fábrica de gaviones", "empresa de revoque proyectado"]},
]
# --- Mails de muestra: la IA copia el tono y la forma de estos (no el contenido). Cambialos y cambia cómo escribe.
EJEMPLOS_MAIL = [
    ("fábrica de chacinados, hacen salames y chorizos secos", "¿Cómo cierran los salames?",
     "Hola, ¿cómo andan?\n\nVimos que hacen salames y chorizos secos. Nosotros importamos clipeadoras: cierran la tripa con un clip, en lugar de atarla a mano con hilo.\n\nLa manual alcanza para tandas chicas y la neumática va mejor si cierran todos los días. ¿Hoy cómo lo hacen?"),
    ("distribuidora que les vende tripas, hilos y cuchillos a carnicerías", "Clipeadoras para sumar al catálogo",
     "Buen día.\n\nVimos que ya les venden tripas, hilos y redes a las carnicerías. Nosotros importamos lo que va justo después: la clipeadora y los clips para cerrar.\n\nEl que compra la máquina después vuelve por los clips, así que puede quedar bien al lado de lo que ya tienen. ¿Quién ve las compras ahí?"),
    ("distribuidora de frutas y verduras para restaurantes", "Papas ya peladas",
     "Hola, ¿cómo va?\n\nLes escribimos porque abastecen a restaurantes y muchas cocinas prefieren recibir la papa ya pelada. Traemos peladoras industriales de 5 a 20 kilos por carga.\n\n¿Hoy entregan algo pelado o cortado, o va todo entero?"),
    ("bazar gastronómico con venta a comercios", "Cortadoras de fiambre",
     "Buenas, ¿cómo va?\n\nVimos que equipan bares y fiambrerías. Importamos cortadoras de fiambre de 220, 250 y 300 mm, y también picadoras y embutidoras.\n\nSi quieren, les mandamos fotos y medidas para ver si les sirve alguna. ¿A quién se las pasamos?"),
    ("cadena de carnicerías", "Hamburguesas en el mostrador",
     "Hola, gente.\n\nUna pregunta: ¿las hamburguesas las arman a mano? Traemos una formadora de acero inoxidable que las saca todas iguales, de 100 mm, y una doble que también hace de 150.\n\nSi les interesa les mandamos fotos."),
]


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
        "productos_por_mail": 1,      # con uno se parece más a un mail escrito a mano que a una publicidad
    },
}
