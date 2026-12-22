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

# --- Los textos de los mails, por línea del catálogo (subcategoría). Escritos a mano: la IA solo decide a quién, con qué y qué nombrar de ellos.
# art: Las/Los · hace: completa "clipeadoras: ..." · usa: preguntas si lo usarían ellos · vende: por qué les conviene tenerlo si revenden
LINEAS = {
    "Clipeadoras": {"que": "clipeadoras", "art": "Las", "detalle": "Hay manuales, neumáticas y eléctricas, según cuánto cierren por día.",
        "hace": ["cierran la tripa o la bolsa con un clip, en lugar de atarla a mano", "ponen el clip y queda cerrado, sin hilo ni nudos", "sirven para embutidos, bolsas y redes, y cierran con un clip metálico"],
        "usa": ["¿Hoy cierran a mano o ya usan clip?", "¿Cómo cierran hoy, con hilo o con clip?", "¿Qué cierran más, embutidos o bolsas?"],
        "vende": ["El que compra la máquina después necesita los clips, y también los traemos.", "Van junto con los clips, que se gastan y se vuelven a comprar."], "asunto": ["¿Hilo o clip?", "Cerrar embutidos con clip", "Clipeadoras y clips"],
        "segun": [(r"embut|tripa|chacin|salam|chori|fiambr|carnic|frigor", 5), (r"bolsa|hielo|verdura|fruta|malla", 14)]},
    "Atadoras de Embutidos": {"que": "atadoras de embutidos", "art": "Las", "detalle": "Hay una manual y una eléctrica.",
        "hace": ["atan los chorizos y las salchichas todos del mismo largo", "hacen el atado con hilo, parejo, sin ir uno por uno a mano"],
        "usa": ["¿Hoy los atan a mano?", "¿Cuánta gente tienen atando en un día de elaboración?"], "vende": ["La pide el que ya hace chorizos en cantidad y se cansó de atar a mano."], "asunto": ["Atado de chorizos", "¿Atan a mano?"]},
    "Embutidoras": {"que": "embutidoras", "art": "Las", "detalle": "Van de 3 a 15 litros las manuales, y de 10 a 25 las eléctricas.",
        "hace": ["empujan la carne adentro de la tripa, con boquillas de distinto grosor", "cargan la tripa a manija o con motor, según el modelo"],
        "usa": ["¿Cuántos litros cargan por tanda?", "¿Hoy embuten a manija o con motor?"], "vende": ["Las compra desde el que hace chorizos en su casa hasta la carnicería que elabora."], "asunto": ["Embutidoras", "¿A manija o con motor?", "Para hacer chorizos"]},
    "Picadoras": {"que": "picadoras de carne", "art": "Las", "detalle": "Son del 12, del 22 y del 32, y también traemos cuchillas y discos de repuesto.",
        "hace": ["hay manuales, a manija, y eléctricas con discos de 6 y 8 mm", "las eléctricas vienen con discos de 6 y 8 mm"],
        "usa": ["¿Con qué picadora trabajan, del 22 o del 32?", "¿Cada cuánto cambian la cuchilla y el disco?"], "vende": ["Las cuchillas y los discos se gastan, así que el cliente vuelve."], "asunto": ["Picadoras y discos", "Cuchillas y discos para picadora", "¿Picadora del 22 o del 32?"]},
    "Mezcladoras": {"que": "mezcladoras de carne", "art": "Las", "detalle": "Van de 20 a 60 litros, manuales y eléctricas.",
        "hace": ["mezclan la carne con el condimento con paletas de acero, sin meter las manos", "amasan la carne picada con los condimentos en una batea de acero"],
        "usa": ["¿Hoy mezclan a mano?", "¿De cuántos kilos hacen cada pastón?"], "vende": ["Es lo que sigue después de la picadora para el que empieza a elaborar."], "asunto": ["¿Mezclan a mano?", "Mezcladoras de carne"]},
    "Cortadoras de Fiambre": {"que": "cortadoras de fiambre", "art": "Las", "detalle": "Hay de 220, 250 y 300 mm.",
        "hace": ["son eléctricas y se les regula el grosor de la feta", "cortan la feta del grosor que elijan"],
        "usa": ["¿Qué medida de disco usan en el mostrador?", "¿Cuántas cortadoras tienen andando?"], "vende": ["Hay tres medidas, para el local chico y para el que corta todo el día."], "asunto": ["Cortadoras de fiambre", "Para el mostrador", "¿Qué disco usan?"]},
    "Tiernizadores": {"que": "tiernizadores de carne", "art": "Los", "detalle": "Hay uno manual y uno eléctrico.",
        "hace": ["ablandan el corte para milanesas pasándolo entre cuchillas", "marcan la carne de los dos lados y la dejan tierna, sin golpearla"],
        "usa": ["¿Las milanesas las ablandan a mano?", "¿Venden muchas milanesas por día?"], "vende": ["Los busca la carnicería que vende milanesas preparadas."], "asunto": ["Milanesas más tiernas", "¿Ablandan a mano?"]},
    "Hamburguesas": {"que": "formadoras de hamburguesas", "art": "Las", "detalle": "Hay una de 100 mm y otra doble, de 100 y 150.",
        "hace": ["sacan todas las hamburguesas del mismo tamaño", "prensan el medallón y sale siempre igual"],
        "usa": ["¿Las hamburguesas las arman a mano?", "¿De qué tamaño las hacen?"], "vende": ["Van bien al lado de la picadora, para el mismo cliente."], "asunto": ["Hamburguesas todas iguales", "¿Las arman a mano?"]},
    "Ralladores": {"que": "ralladores eléctricos", "art": "Los", "detalle": "", "hace": ["rallan queso, pan y chocolate", "sirven para queso, pan rallado y chocolate"],
        "usa": ["¿El queso lo compran rallado o lo rallan ustedes?"], "vende": ["Los buscan las fiambrerías y las fábricas de pastas."], "asunto": ["Queso rallado en el momento", "Ralladores eléctricos"]},
    "Peladoras": {"que": "peladoras de papa", "art": "Las", "detalle": "Van de 5 a 20 kilos por carga.",
        "hace": ["se carga la papa, gira y sale pelada", "pelan de a 5, 10, 15 o 20 kilos por vez"],
        "usa": ["¿Hoy las pelan a mano?", "¿Entregan algo ya pelado o va todo entero?", "¿Cuántos kilos de papa usan por día?"], "vende": ["Las piden rotiserías, comedores y restaurantes que hacen papas fritas."], "asunto": ["Papas peladas", "¿Pelan a mano?", "Peladoras de papa"]},
    "Multiprocesadoras": {"que": "multiprocesadoras de verdura", "art": "Las", "detalle": "Vienen con 5 o 7 discos, y hay un juego aparte para cortar en cubos.",
        "hace": ["cortan en rodajas y rallan según el disco que le pongan", "rallan, rebanan y cortan verdura cambiando el disco"],
        "usa": ["¿La verdura la cortan a mano?", "¿Entregan algo ya cortado?"], "vende": ["Las piden cocinas de restaurantes y casas de viandas."], "asunto": ["Verdura ya cortada", "¿Cortan a mano?"]},
    "Exprimidores": {"que": "exprimidores de cítricos", "art": "Los", "detalle": "", "hace": ["son a palanca, de acero, para naranja, pomelo y limón", "exprimen a palanca, sin motor ni enchufe"],
        "usa": ["¿Venden jugo exprimido en el local?"], "vende": ["Los buscan bares, verdulerías y puestos de jugos."], "asunto": ["Jugo en el momento", "Exprimidores a palanca"]},
    "Delantales": {"que": "delantales y mangas de TPU", "art": "Los", "detalle": "Hay para hombre y mujer, con y sin mangas.", "hace": ["son impermeables y se limpian con agua", "no dejan pasar el agua ni la grasa"],
        "usa": ["¿Qué delantal usan hoy en la sala?"], "vende": ["Es ropa de trabajo que se repone, y la usa todo el personal."], "asunto": ["Delantales para la sala", "Delantales impermeables"]},
    "Atadoras": {"que": "atadoras para vid y hortalizas", "art": "Las", "detalle": "También traemos los rollos de cinta y los clips.",
        "hace": ["atan la planta al alambre con cinta y clip, con una sola mano", "sirven para atar viñas, tomates y pimientos al tutor"],
        "usa": ["¿Hoy atan con hilo?", "¿Cuántas hileras atan por temporada?"], "vende": ["La cinta y los clips se gastan todas las temporadas, y también los traemos."], "asunto": ["Atar con cinta y clip", "Atadoras de vid", "¿Atan con hilo?"]},
    "Injertadora": {"que": "herramientas para injertar", "art": "Las", "detalle": "Hay tijeras, navajas, cinta y pasta cicatrizante.", "hace": ["la tijera hace el corte en U, V u omega para que las dos partes encajen", "son tijeras con cuchillas intercambiables, navajas y cinta para injertos"],
        "usa": ["¿Los injertos los hacen ustedes?"], "vende": ["La cinta y la pasta se reponen cada temporada."], "asunto": ["Para injertar", "Tijeras y cinta para injertos"]},
    "Tijeras": {"que": "tijeras de poda", "art": "Las", "detalle": "También hay de mano, para cortar de cerca.", "hace": ["las extensibles llegan a las ramas altas sin escalera"],
        "usa": ["¿Podan mucho en altura?"], "vende": ["Se venden todo el invierno, que es cuando se poda."], "asunto": ["Tijeras de poda", "Podar sin escalera"]},
    "Llaves Pistola": {"que": "pistolas de impacto neumáticas", "art": "Las", "detalle": "También traemos acoples, mangueras y filtros.", "hace": ["aflojan y ajustan tuercas con aire comprimido", "van con el compresor y sacan tuercas de rueda"],
        "usa": ["¿Trabajan más con autos o con camiones?"], "vende": ["El que lleva la pistola casi siempre necesita también el acople y la manguera."], "asunto": ["Pistolas de impacto", "Para el taller"]},
    "Pistolas para Pintar": {"que": "pistolas para pintar", "art": "Las", "detalle": "Hay por gravedad, por succión y con tolva para revestimiento.", "hace": ["van con el compresor, y hay para retoques, para chapa y para paredes"],
        "usa": ["¿Pintan ustedes o lo mandan afuera?"], "vende": ["Hay para el que retoca una pieza y para el que pinta una pared."], "asunto": ["Pistolas para pintar"]},
    "Graseras": {"que": "engrasadoras", "art": "Las", "detalle": "", "hace": ["hay una manual y una neumática, de 400 cc"], "usa": ["¿Engrasan a mano o con aire?"], "vende": ["Las buscan talleres, lubricentros y gente de campo."], "asunto": ["Engrasadoras"]},
    "Abrochadoras": {"que": "abrochadoras para alambre", "art": "Las", "detalle": "Hay manuales y neumáticas, y también los clips.", "hace": ["unen alambre con un clip, para jaulas, cercos y colchones", "cierran un clip alrededor de los dos alambres, sin retorcer con pinza"],
        "usa": ["¿Hoy unen el alambre a mano?"], "vende": ["Los clips se gastan y se vuelven a comprar, y también los traemos."], "asunto": ["Unir alambre con clip", "Abrochadoras y clips"]},
    "Revocadoras": {"que": "revocadoras neumáticas", "art": "Las", "detalle": "Hay para pared, para techo y una doble.", "hace": ["se cargan con el material y lo proyectan contra la pared con aire", "tiran el revoque con el compresor, en lugar de a cuchara"],
        "usa": ["¿Revocan a cuchara o con máquina?"], "vende": ["Las piden los que hacen obra y ya tienen compresor."], "asunto": ["¿Revocan a cuchara?", "Revocadoras neumáticas"]},
    "Acoples": {"que": "repuestos para compresor", "art": "Los", "detalle": "", "hace": ["son acoples, mangueras, filtros, presostatos, válvulas y manómetros"], "usa": ["¿Qué repuesto les cuesta más conseguir?"], "vende": ["El que tiene un compresor, tarde o temprano necesita alguno."], "asunto": ["Repuestos para compresor"]},
}

# --- Cómo se muestra cada producto en los mails: (nombre, qué hace). Los que no están acá los redacta la IA una vez a partir del catálogo.
FICHAS = {
    5: ("Clipeadora manual y neumática", "Cierra salames, chorizos y otros embutidos con un clip."), 14: ("Clipeadora para bolsas y redes", "Cierra bolsas y redes de malla con un clip."),
    54: ("Clipeadora doble manual", "Pone dos clips juntos en embutidos, bolsas de hielo y redes."), 55: ("Clipeadora neumática con mesa", "Cierra con aire comprimido. Viene con su mesa de acero inoxidable."),
    56: ("Clipeadora eléctrica para bolsas y redes", "Cierra bolsas y redes. Viene con una caja de 2.000 clips."), 179: ("Clipeadora doble eléctrica con tolva", "Pone dos clips y corta la bolsa en el mismo movimiento."),
    11: ("Atadora de embutidos manual", "Ata los embutidos parejos, uno atrás del otro."), 103: ("Atadora de embutidos eléctrica", "Ata salchichas y chorizos de corrido, con motor."), 6: ("Pinza abrochadora para tripa", "Cierra a mano la tripa de salamines y chorizos."),
    8: ("Embutidora horizontal de 3 litros", "A manija, para tandas chicas de embutidos."), 10: ("Embutidora manual de 3 litros", "Para salchichas, morcillas y chorizos. Viene con 4 boquillas."), 60: ("Embutidora manual de 5 litros", "Para salchichas, morcillas y chorizos, a manija."),
    70: ("Embutidora manual de 7 litros", "Para salchichas, morcillas y chorizos, a manija."), 63: ("Embutidora manual de 10 litros", "Para salchichas, morcillas y chorizos, a manija."), 64: ("Embutidora manual de 15 litros", "Para salchichas, morcillas y chorizos, a manija."),
    100: ("Embutidora eléctrica de 10 litros", "Embute chorizos y salchichas con motor. De acero inoxidable."), 77: ("Embutidora eléctrica de 15 litros", "Embute chorizos y salchichas con motor. De acero inoxidable."), 101: ("Embutidora eléctrica de 25 litros", "Embute chorizos y salchichas con motor. De acero inoxidable."),
    164: ("Picadora de carne eléctrica del 12", "Viene con discos de 6 y 8 mm y cuchilla de acero."), 165: ("Picadora de carne eléctrica del 22", "Viene con discos de 6 y 8 mm y cuchilla de acero."), 84: ("Picadora de carne eléctrica del 32", "Viene con discos de 6 y 8 mm y cuchilla de acero."), 13: ("Picadora de carne eléctrica del 32", "Viene con discos de 6 y 8 mm."),
    66: ("Picadora de mesa del 12, a manija", "Pica carne con disco de 5 mm."), 67: ("Picadora manual del 22", "Pica carne a manija, con disco de 5 mm."), 79: ("Picadora manual del 32", "Pica carne a manija, con disco de 5 mm."),
    86: ("Mezcladora de carne de 20 litros", "Mezcla la carne con los condimentos con 4 paletas."), 85: ("Mezcladora de carne de 30 litros", "Mezcla la carne con los condimentos con 4 paletas."), 78: ("Mezcladora de carne de 40 litros", "Mezcla la carne con los condimentos, a manija."),
    91: ("Mezcladora de carne de 30 litros", "Mezcla la carne con los condimentos, con motor o a manija."), 92: ("Mezcladora de carne de 40 litros", "Mezcla la carne con los condimentos, con motor o a manija."), 96: ("Mezcladora de carne de 50 litros", "Mezcla la carne con los condimentos, con motor o a manija."), 88: ("Mezcladora de carne de 60 litros", "Mezcla la carne con los condimentos, con motor o a manija."),
    172: ("Cortadora de fiambre de 220 mm", "Eléctrica, para cortar fiambre y queso en fetas."), 87: ("Cortadora de fiambre de 250 mm", "Eléctrica, para cortar fiambre y queso en fetas."), 12: ("Cortadora de fiambre de 300 mm", "Eléctrica. Se regula el grosor de la feta."),
    102: ("Tiernizador de carne manual", "Ablanda los cortes para milanesas pasándolos entre cuchillas."), 90: ("Tiernizador de carne eléctrico", "Ablanda los cortes para milanesas, con motor."), 69: ("Formadora de hamburguesas de 100 mm", "Prensa medallones iguales. De acero inoxidable."), 95: ("Formadora doble de hamburguesas", "Hace medallones de 100 y de 150 mm. De acero inoxidable."),
    93: ("Rallador eléctrico", "Ralla queso, pan y chocolate."), 168: ("Peladora de papas de 5 kilos", "Pela 5 kilos de papa por carga."), 169: ("Peladora de papas de 10 kilos", "Pela 10 kilos de papa por carga."), 82: ("Peladora de papas de 10 kilos", "Pela 10 kilos de papa por carga."),
    171: ("Peladora de papas de 15 kilos", "Pela 15 kilos de papa por carga."), 83: ("Peladora de papas de 15 kilos", "Pela 15 kilos de papa por carga."), 167: ("Peladora de papas de 15 kilos", "Pela 15 kilos por carga. Con motor directo."), 170: ("Peladora de papas de 20 kilos", "Pela 20 kilos de papa por carga."), 166: ("Peladora de papas de 20 kilos", "Pela 20 kilos de papa por carga. Con motor directo."),
    7: ("Cortadora de papas bastón", "Corta la papa en bastones de tres medidas."), 81: ("Cortadora de papas en bastón y cuña", "Hace cuatro cortes distintos."), 9: ("Multiprocesadora con 5 discos", "Corta, ralla y rebana verdura."), 71: ("Multiprocesadora con 7 discos", "Corta, ralla y rebana verdura."),
    59: ("Exprimidor de cítricos a palanca", "De acero inoxidable, para naranja, pomelo y limón."), 104: ("Exprimidor de cítricos reforzado", "A palanca, de fundición, para uso intensivo."), 62: ("Exprimidor de limas y limones", "De mano, de metal esmaltado."),
    182: ("Delantal impermeable de TPU", "No deja pasar agua ni grasa y se limpia con agua."), 183: ("Delantal impermeable de TPU para mujer", "No deja pasar agua ni grasa y se limpia con agua."), 185: ("Delantal de TPU con mangas y espalda", "Cubre brazos y espalda. Impermeable."), 184: ("Mangas de TPU de 43 cm", "Cubren el antebrazo. Impermeables."),
    16: ("Atadora para vid y hortalizas", "Ata viñas, tomates y pimientos al tutor con cinta y clip."), 17: ("Tijera injertadora", "Hace cortes de injerto en U, V y omega. Con estuche y 3 cuchillas."), 21: ("Pistola de impacto neumática", "Viene con 10 tubos."), 29: ("Pistola de impacto para camión", "Viene con tubos de 30 y 32 mm."), 131: ("Pistola de impacto para gomería", "Encastre de 1/2 pulgada, con regulador."),
    137: ("Pinza abrochadora para alambrados", "Une alambres con clip. Viene con 2.500 clips."), 140: ("Abrochadora neumática", "Une alambre con clip para jaulas, colchones y paneles."), 3: ("Revocadora neumática para pared", "Proyecta revoque fino y grueso con aire comprimido."), 136: ("Revocadora neumática doble", "Para pared y techo. De acero inoxidable."),
}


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
