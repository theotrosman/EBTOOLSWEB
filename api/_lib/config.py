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

# --- Mercado Libre: la aplicación creada en developers.mercadolibre.com.ar (Mis aplicaciones) ---
ML_APP_ID = env("ML_APP_ID")
ML_APP_SECRET = env("ML_APP_SECRET")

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
# Todos los secretos juntos, para taparlos si alguno se cuela en un mensaje de error o en el diario
CLAVES = sorted({x for k, v in os.environ.items() if re.search(r"KEY|SECRET|PASS|TOKEN|_PIN$", k, re.I) for x in (v.strip(), v.replace(" ", "")) if len(x) >= 8 and x != SUPABASE_PUBLIC_KEY}, key=len, reverse=True)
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


# Lo que el bot sabe del resto del panel (api/_lib/ayuda.py tiene lo de Prospección). [clave] = pestaña a la que puede llevar
GUIA_PANEL = """PANEL DE EBTOOLS (lo de afuera de Prospección). El menú está a la izquierda (en el celular, arriba):
[productos] Productos: el catálogo de la web, una tarjeta con foto por producto. Tocar la foto o Editar lo abre; el tachito lo borra y no se puede deshacer. Arriba se busca, se elige la categoría y el orden. Los botones naranjas (Sin foto, Sin categoría, Sin descripción) muestran lo que falta completar.
- + Nuevo producto abre el formulario: lo obligatorio es el nombre y al menos una categoría. Además: foto (tocar para elegir o arrastrarla), descripción corta y completa, disponibilidad (Disponible, Sin stock, Bajo pedido), Visible en el sitio, Cartelito de color (EN OFERTA, NUEVO), más fotos y videos, productos recomendados. Al final, Guardar.
- Para sacar un producto de la web sin perderlo: Editar, apagar Visible en el sitio y Guardar.
- Importar: cargar muchos juntos pegando una lista en formato JSON; es para alguien que sepa de eso.
[categorias] Categorías: los grupos grandes del catálogo. + Nueva categoría. En Editar se cambia el nombre, el dibujo, el lugar en que sale y qué productos tiene.
[subcategorias] Subcategorías: van adentro de una categoría. En Editar se eligen sus productos.
[compra] Detalle de compra: arma un PDF con el logo para mandarle al cliente que compra. Se busca el producto y se toca, se pone cantidad y precio por unidad (los precios los escribe la persona, no salen del catálogo) y el total se calcula solo. Agregar otra cosa suma un envío o algo que no está en el catálogo. Después van los datos del cliente y, si hace falta, moneda, IVA, descuento, forma de pago y entrega. Al lado se ve cómo queda. Descargar PDF lo baja; en el celular, Compartir lo manda directo por WhatsApp. La fecha se pone sola con la del día; se puede cambiar a mano y con Poner la de hoy vuelve. También puede salir como Presupuesto. No es una factura fiscal: dice "Documento no válido como factura". Los últimos quedan guardados abajo, solo en ese dispositivo, y se pueden volver a abrir.
[portada] Portada: los cuatro cuadros que se ven apenas se entra a la web. En cada uno se elige la categoría y, con Cambiar foto, qué producto pone la foto; con las flechas cambian de lugar. Hay que tocar Guardar cambios y se ve en el momento.
[orden] Orden: en qué lugar sale cada producto, en todo el catálogo o adentro de una categoría (se elige arriba). Se toca el número de cada uno y se escribe en qué lugar va (es lo más rápido en el celular), o se arrastran o se usan las flechas. Una línea marca hasta dónde se ve al abrir, antes de Ver más. Hay que tocar Guardar cambios.
En Portada, Orden y Banner, la barra Guardar cambios aparece abajo recién cuando se cambió algo, con Descartar al lado. Si se sale sin guardar, el panel pregunta si guardar o descartar.
[banner] Banner: el aviso de arriba de todo en la web. Se escribe el texto, se prende Mostrar banner en el sitio y se toca Guardar cambios. Al lado se ve cómo queda. Para sacarlo se apaga y se guarda.
[estadisticas] Estadísticas de la web, en cuatro partes: Resumen (consultas por WhatsApp, personas, visitas), Productos (los más vistos, los que nadie abrió, qué buscan y qué no encuentran), Personas (de dónde llegan, a qué hora, de qué provincia) y Recorridos (el paso a paso de cada visita). Arriba se elige el período, o un día puntual con Elegir fecha. Una persona puede entrar varias veces: cada vez es una visita, que termina con 30 minutos sin actividad.
[mail] Mail: empresas que entraron a la web desde un mail de Prospección, qué miraron y si consultaron.
[prospeccion] Prospección: buscar clientes nuevos y escribirles. Se entra con PIN.
[stock] Stock: cuánto hay de cada producto. Escanear abre la cámara; también se busca por nombre. Al tocar un producto: Entró suma, Salió resta (con el motivo) y Contar guarda lo que se contó de verdad. La primera vez hay que contarlo. Cuando sale por una venta se elige cuál; si no está en la lista, No está: anotarla la anota ahí mismo con el nombre del cliente y la mercadería sale igual. Me equivoqué, deshacer, corrige lo recién anotado. En Movimientos está todo lo que pasó, con número: se busca escribiendo cliente, producto, persona o fecha (por ejemplo: clips luis ayer), con Filtros se elige qué hizo, por qué y entre qué fechas, y Bajar planilla lo guarda; quien administra puede borrar uno con el tacho (el stock se corrige solo): Sacarlo de la cuenta lo guarda en Ver borrados, para Restablecer, y Borrar para siempre no deja copia. Borrar estos hace lo mismo con todo lo que muestra la búsqueda, por ejemplo las pruebas. En Baches están los conteos que no dieron y quién movió ese producto.
[etiquetas] Etiquetas y QR: se toca un producto, o Una familia entera (como todos los clips), y sale el sticker. Se elige qué dice: Cómo se usa o Pedir más. Salen en blanco y negro, como hace la impresora de etiquetas; Con fondo de color es para la imprenta y arranca siempre desactivado. Se elige el tamaño, las copias y se toca Imprimir, o se descarga la imagen.
[ventas] Ventas: + Anotar venta guarda a quién se le vendió y qué. Las de Mercado Libre no se anotan: van a entrar solas cuando se conecte la cuenta, solo las hechas desde ese momento; mientras tanto, al escanear la salida se toca Es de Mercado Libre y se pone el número de la etiqueta del envío. Anotarla no resta stock: queda Por despachar hasta que alguien escanea el producto en Stock, toca Salió, motivo Venta, y elige esa venta. Corregir, Cancelar venta y Terminar así la cambian. En Por confirmar están las que anotó quien escaneaba porque no aparecían: Confirmar deja completar los datos y Esta venta no existe la marca en rojo en el resumen. Si nadie la confirma en el día, también queda en rojo. Con la cuenta conectada, en Publicaciones se elige a qué producto corresponde cada una, una sola vez.
[pedidos] Pedidos: lo que piden los clientes al escanear el QR. Responder abre WhatsApp; Lo tomo yo lo pone a nombre de quien lo atiende; Anotar venta lo pasa a Ventas y Descartar lo cierra.
[usuarios] Usuarios: solo lo ve quien administra. + Nuevo usuario crea la cuenta de una persona: nombre, usuario, PIN de 6 números (el panel sugiere uno) y qué secciones puede usar. Se entra una vez y la sesión queda abierta. Con 5 PIN mal seguidos hay que esperar 15 minutos, o que quien administra ponga otro PIN. Al tocar a una persona se cambian los permisos, se pone otro PIN o se desactiva a alguien, que deja de poder entrar en el momento. Abajo está el historial: quién cambió cada cosa. Cada persona ve en el menú solo las secciones que tiene habilitadas."""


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
    {"rubro": "Bazares gastronómicos", "productos": ["Picadoras", "Embutidoras", "Cortadoras de Fiambre", "Peladoras", "Exprimidores"], "buscar": [
        "bazar gastronómico", "bazar gastronómico mayorista", "vajilla y utensilios gastronómicos", "menaje para restaurantes y hoteles", "cuchillería y afilado para carnicerías", "insumos para bares y restaurantes"]},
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
        "ferretería mayorista", "distribuidora de herramientas", "pinturería industrial", "service de compresores de aire", "bulonera y herramientas"]},
    {"rubro": "Talleres y gomerías", "productos": ["Llaves Pistola", "Graseras", "Pistolas para Pintar", "Arenadoras"], "buscar": [
        "gomería de camiones", "lubricentro sucursales", "arenado y granallado de metales"]},
    {"rubro": "Alambrados, jaulas y construcción", "productos": ["Abrochadoras", "Gaviones", "Revocadoras", "Clips"], "buscar": [
        "fábrica de alambrados perimetrales", "fábrica de jaulas", "fábrica de gaviones", "empresa de revoque proyectado"]},
]
# --- Los textos de los mails, por línea del catálogo (subcategoría). Escritos a mano, en tono formal: la IA solo decide a quién, con qué y qué nombrar de ellos.
# giro: cómo nos presentamos · hace: qué hace la línea · modelos: qué hay · vende: se agrega cuando la empresa revende · segun: producto a mostrar según lo que hacen ellos
_ALIM = "importadores directos de maquinaria e insumos para la industria alimenticia"
_AGRO = "importadores directos de herramientas e insumos para el agro"
_NEUM = "importadores directos de herramientas neumáticas y repuestos para compresores"
_OBRA = "importadores directos de herramientas para la construcción y la industria"
LINEAS = {
    "Clipeadoras": {"que": "clipeadoras", "giro": _ALIM, "modelos": "Contamos con modelos manuales, neumáticos y eléctricos, y también con los clips correspondientes.",
        "hace": ["Las clipeadoras cierran embutidos, bolsas y redes con un clip metálico, en reemplazo del atado manual con hilo.", "Se trata de equipos que cierran la tripa o la bolsa con un clip metálico, lo que reemplaza el atado a mano."],
        "vende": "Al tratarse de un equipo que utiliza clips, el cliente que lo incorpora luego repone el insumo.", "segun": [(r"embut|tripa|chacin|salam|chori|fiambr|carnic|frigor", 5), (r"bolsa|hielo|verdura|fruta|malla", 14)]},
    "Atadoras de Embutidos": {"que": "atadoras de embutidos", "giro": _ALIM, "modelos": "Contamos con un modelo manual y uno eléctrico.",
        "hace": ["Las atadoras realizan el atado de chorizos y salchichas con hilo, con una medida pareja entre unidades."], "vende": "Es un equipo pensado para elaboradores que hoy realizan el atado a mano."},
    "Embutidoras": {"que": "embutidoras", "giro": _ALIM, "modelos": "Contamos con modelos manuales de 3 a 15 litros y eléctricos de 10 a 25 litros.",
        "hace": ["Las embutidoras cargan la tripa con la preparación y trabajan con boquillas de distintos diámetros."], "vende": "La variedad de capacidades cubre desde el elaborador artesanal hasta la carnicería con producción propia."},
    "Picadoras": {"que": "picadoras de carne", "giro": _ALIM, "modelos": "Contamos con modelos manuales y eléctricos en los tamaños 12, 22 y 32, y con cuchillas y discos de repuesto.",
        "hace": ["Las picadoras eléctricas se entregan con discos de 6 y 8 mm, y las manuales con disco de 5 mm."], "vende": "Las cuchillas y los discos son piezas de recambio, por lo que el cliente vuelve a comprarlas."},
    "Mezcladoras": {"que": "mezcladoras de carne", "giro": _ALIM, "modelos": "Contamos con modelos de 20 a 60 litros, manuales y eléctricos.",
        "hace": ["Las mezcladoras integran la carne con los condimentos mediante paletas de acero, en reemplazo del amasado a mano."], "vende": "Acompañan a la picadora y a la embutidora en el equipamiento de un elaborador."},
    "Cortadoras de Fiambre": {"que": "cortadoras de fiambre", "giro": _ALIM, "modelos": "Contamos con modelos eléctricos con disco de 220, 250 y 300 mm.",
        "hace": ["Las cortadoras permiten regular el espesor de la feta y están pensadas para el trabajo diario en mostrador."], "vende": "Las tres medidas cubren tanto al comercio chico como al de mayor volumen de corte."},
    "Tiernizadores": {"que": "tiernizadores de carne", "giro": _ALIM, "modelos": "Contamos con un modelo manual y uno eléctrico.",
        "hace": ["Los tiernizadores ablandan los cortes para milanesas al pasarlos entre cuchillas, en reemplazo del golpeado a mano."], "vende": "Es un equipo habitual en carnicerías que venden milanesas preparadas."},
    "Hamburguesas": {"que": "formadoras de hamburguesas", "giro": _ALIM, "modelos": "Contamos con un modelo de 100 mm y uno doble, de 100 y 150 mm, ambos de acero inoxidable.",
        "hace": ["Las formadoras prensan medallones de carne de tamaño uniforme."], "vende": "Acompañan a la picadora en el equipamiento de una carnicería o hamburguesería."},
    "Ralladores": {"que": "ralladores eléctricos", "giro": _ALIM, "modelos": "", "hace": ["Los ralladores procesan queso, pan y chocolate, y están pensados para uso comercial."], "vende": "Es un equipo habitual en fiambrerías, queserías y fábricas de pastas."},
    "Peladoras": {"que": "peladoras de papa", "giro": _ALIM, "modelos": "Contamos con modelos de 5, 10, 15 y 20 kilos por carga.",
        "hace": ["Las peladoras procesan la papa por carga, en reemplazo del pelado a mano.", "Se trata de equipos industriales que pelan la papa por carga, sin necesidad de hacerlo a mano."], "vende": "Son equipos habituales en rotiserías, comedores, hoteles y restaurantes."},
    "Multiprocesadoras": {"que": "multiprocesadoras de verdura", "giro": _ALIM, "modelos": "Contamos con modelos de 5 y 7 discos, y con un juego adicional para cortar en cubos.",
        "hace": ["Las multiprocesadoras cortan, rallan y rebanan verdura según el disco que se coloque."], "vende": "Son equipos habituales en cocinas de restaurantes, comedores y elaboradores de viandas."},
    "Exprimidores": {"que": "exprimidores de cítricos", "giro": _ALIM, "modelos": "Contamos con un modelo de acero inoxidable, uno reforzado de fundición y uno de mano para limas y limones.",
        "hace": ["Los exprimidores funcionan a palanca, sin conexión eléctrica."], "vende": "Son equipos habituales en bares, verdulerías y puestos de jugos."},
    "Delantales": {"que": "delantales y mangas de TPU", "giro": _ALIM, "modelos": "Contamos con modelos para hombre y mujer, con y sin mangas.",
        "hace": ["Los delantales son impermeables, protegen del agua y la grasa, y se limpian con agua."], "vende": "Al ser indumentaria de trabajo, se repone con regularidad."},
    "Atadoras": {"que": "atadoras para vid y hortalizas", "giro": _AGRO, "modelos": "Contamos también con los rollos de cinta y los clips correspondientes.",
        "hace": ["Las atadoras fijan la planta al tutor con cinta y clip, y se utilizan en viñedos, tomates, pimientos y otras hortalizas."], "vende": "La cinta y los clips se reponen en cada temporada."},
    "Injertadora": {"que": "herramientas para injertar", "giro": _AGRO, "modelos": "La línea incluye tijeras, navajas, cinta y pasta cicatrizante.", "hace": ["Las tijeras injertadoras realizan cortes en U, V y omega, para que las dos partes encajen."], "vende": "La cinta y la pasta cicatrizante se reponen en cada temporada."},
    "Tijeras": {"que": "tijeras de poda", "giro": _AGRO, "modelos": "Contamos con modelos de mano, extensibles y para poda en altura.", "hace": ["Las tijeras extensibles permiten alcanzar las ramas altas sin necesidad de escalera."], "vende": "Es una línea con demanda en cada temporada de poda."},
    "Llaves Pistola": {"que": "pistolas de impacto neumáticas", "giro": _NEUM, "modelos": "Contamos también con acoples, mangueras y filtros.", "hace": ["Las pistolas de impacto ajustan y aflojan tuercas con aire comprimido, y hay modelos para autos y para camiones."], "vende": "Se complementan con los acoples y las mangueras, que también importamos."},
    "Pistolas para Pintar": {"que": "pistolas para pintar", "giro": _NEUM, "modelos": "Contamos con modelos por gravedad, por succión y con tolva para revestimientos.", "hace": ["Las pistolas funcionan con compresor y cubren trabajos de retoque, chapa y paredes."], "vende": "La variedad de modelos cubre tanto al taller como a la obra."},
    "Graseras": {"que": "engrasadoras", "giro": _NEUM, "modelos": "Contamos con modelos manuales y neumáticos de 400 cc.", "hace": ["Las engrasadoras se utilizan en talleres, lubricentros y maquinaria agrícola."], "vende": ""},
    "Abrochadoras": {"que": "abrochadoras para alambre", "giro": _OBRA, "modelos": "Contamos con modelos manuales y neumáticos, y también con los clips correspondientes.", "hace": ["Las abrochadoras unen alambres con un clip metálico, y se utilizan en jaulas, cercos, paneles y colchones."], "vende": "Los clips son un insumo que el cliente repone de manera habitual."},
    "Revocadoras": {"que": "revocadoras neumáticas", "giro": _OBRA, "modelos": "Contamos con modelos para pared, para techo y uno doble.", "hace": ["Las revocadoras proyectan el material sobre la superficie con aire comprimido, en reemplazo de la aplicación a cuchara."], "vende": "Son equipos para contratistas que ya trabajan con compresor."},
    "Acoples": {"que": "repuestos para compresores", "giro": _NEUM, "modelos": "", "hace": ["La línea incluye acoples, mangueras, filtros, presostatos, válvulas y manómetros."], "vende": "Son piezas de recambio que el cliente repone con regularidad."},
}
GIRO = "importadores directos de herramientas e insumos industriales"  # para las líneas que no están arriba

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


# --- Sentido común del filtro: casos ya resueltos que la IA usa de vara. Los que corregís desde el panel se suman solos.
CASOS = [
    ("Casa de insumos para la industria alimenticia: envasadoras, clipeadoras, multiprocesadoras y embalajes", "compite", "ya vende las mismas máquinas, y es un proveedor más grande"),
    ("Distribuidora para carnicerías: cuchillos, tripas, delantales, y también embutidoras, picadoras y mezcladoras", "compite", "los insumos no importan: ya vende las máquinas"),
    ("Ferretería industrial con pistolas de impacto, amoladoras neumáticas y compresores de varias marcas", "compite", "ya tiene la misma línea neumática"),
    ("Fabrica tripas naturales y vende especias y aditivos para embutidos. No vende máquinas", "si", "se las revendería a sus clientes, que hacen embutidos"),
    ("Fábrica de chacinados: salames, jamones y chorizos propios", "si", "las usaría todos los días para cerrar y embutir"),
    ("Distribuidora de frutas y verduras que abastece restaurantes y hoteles", "si", "usaría peladoras y multiprocesadoras para entregar pelado y cortado"),
    ("Cadena de carnicerías con cinco locales que venden milanesas y hamburguesas", "si", "usaría picadoras, tiernizadores y formadoras"),
    ("Bazar gastronómico: vajilla, ollas y utensilios para bares", "si", "revendería cortadoras de fiambre y exprimidores, que hoy no tiene"),
    ("Verdulería que arma bolsones y reparte a domicilio", "si", "usaría una clipeadora de bolsas y un exprimidor"),
    ("Mayorista de bebidas y almacén", "no", "no procesa nada ni les vende a los que procesan"),
    ("Exporta parrillas, carbón y cuchillos para asado", "no", "comparte el tema de la carne, pero no hace ni revende nada de esto"),
    ("Insumos para heladería, pastelería y cafetería", "no", "las máquinas son para carne, papa y verdura"),
    ("Portal, revista, cámara empresaria, escuela o blog del rubro", "no", "no compra máquinas"),
]
# Una o dos máquinas por línea, para que la IA elija con qué escribirle a cada uno.
DESTACADOS = [5, 14, 103, 60, 77, 165, 92, 12, 102, 95, 93, 171, 9, 59, 182, 16, 17, 21, 136, 137]

# --- Competencia: las líneas propias que delatan a otro vendedor de lo mismo, y cómo reconocerlas en su web.
COMPITE = {
    "clipeadora": r"clip(?:p?e)?adoras?\b", "atadora de embutidos": r"atadoras? de (?:embutidos|chorizos|salchichas)", "embutidora": r"embutidoras?\b", "picadora de carne": r"picadoras?\b(?! de (?:hielo|papel|ramas))",
    "mezcladora de carne": r"(?:mezcladoras?|amasadoras?) (?:de|para) carnes?|mezcladoras?\b", "cortadora de fiambre": r"cortadoras? de fiambres?", "tiernizadora": r"tiernizador[ae]?s?\b|ablandador[ae]s? de carne", "hamburguesera": r"hamburgueser[ao]s?\b(?! artesanal)|formadoras? de hamburguesas",
    "peladora de papas": r"peladoras? (?:de )?papas?|peladoras? industrial", "multiprocesadora": r"multiprocesadoras?\b|procesadoras? de (?:verduras|alimentos|vegetales)", "pistola de impacto": r"(?:pistolas?|llaves?) (?:de )?impacto", "pistola para pintar": r"(?:pistolas?|sopletes?) (?:de|para) pintar",
    "amoladora neumática": r"amoladoras? (?:recta )?neum[aá]tica", "revocadora": r"revocadoras?\b", "atadora de vid": r"atadoras? (?:de|para) (?:vid|viñ|tomate|planta)", "abrochadora neumática": r"abrochadoras? neum[aá]tica",
}
COMPITE_NUCLEO = ("clipeadora", "atadora de embutidos", "revocadora")  # con una sola de estas ya alcanza


DEFAULT_SETTINGS = {
    "negocio": {
        "nombre": "EBTOOLS",
        "web": "https://www.ebtools.com.ar",
        "whatsapp": "5491171349389",
        "descripcion": ("Importadores directos de herramientas e insumos industriales en Argentina: "
                        "clipeadoras y clips para embutidos, embutidoras, picadoras, maquinaria gastronómica, "
                        "herramientas neumáticas, grampas y clavos, repuestos de compresor, herramientas para "
                        "construcción y agro. Envíos a todo el país."),
        "firma": "Equipo EBTOOLS\nwww.ebtools.com.ar · WhatsApp +54 9 11 7134-9389",
        "remitente": "EBTOOLS",
        "tono": "cercano y profesional, español rioplatense (vos)",
        "logo": "https://www.ebtools.com.ar/assets/logo.png",
        "color": "#F47B20",
    },
    "links": {
        "inicio": "{web}/?m={lead}&c={campania}",
        "producto": "{web}/producto/{id}?m={lead}&c={campania}",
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
                      "ferretería industrial mayorista"],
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
        "exigencia": "exigente",    # filtro antes de escribirle a alguien: normal | exigente | muy_exigente
        "estilo": "diseno",         # diseno = logo, fotos y botones | personal = solo texto corto
        "adjuntar_fotos": True,
        "productos_por_mail": 1,      # con uno se parece más a un mail escrito a mano que a una publicidad
    },
}
