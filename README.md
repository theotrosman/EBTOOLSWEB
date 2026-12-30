# EBTOOLS — Sitio web y catálogo

Sitio web y catálogo de productos de **EBTOOLS**, importadores y distribuidores de herramientas y equipamiento industrial en Argentina — neumáticas, construcción, agro, gastronomía y más.

---

## El proyecto

EBTOOLS necesitaba una presencia digital que transmitiera seriedad y facilitara el contacto con clientes. Se construyó un sitio completo: landing institucional, catálogo de productos con filtros, y página de detalle por producto — todo conectado a una base de datos en vivo para que el equipo pueda actualizar el catálogo sin tocar código.

---

## Diseño

El sitio sigue una filosofía de diseño editorial e industrial: tipografía grande con tracking negativo, espaciado generoso entre secciones, paleta reducida (negro, blanco, naranja EBTOOLS). Cada detalle apunta a que el usuario entienda qué es el negocio y cómo contactar en el menor tiempo posible.

Algunos detalles de craft:
- **Cards con elevación real** — sombra + borde naranja sutil al hover, la imagen escala levemente, el nombre del producto vira a naranja. El hover comunica "esto es clickeable" sin gritarlo.
- **Sticky image en la página de producto** — mientras el usuario lee la descripción, la imagen del producto queda fija a la izquierda. Patrón clásico de e-commerce que hace la experiencia más cómoda.
- **Watermark numbers en "Por qué elegirnos"** — números 01–02–03–04 en enorme detrás de cada card, visibles al hover. Detalle que sorprende pero se entiende de inmediato.
- **Categorías con frosted glass** — las etiquetas de categoría sobre las fotos de producto usan `backdrop-filter: blur` para flotar limpiamente sobre cualquier imagen.
- **Transiciones de página** — fade-out/fade-in entre páginas, scroll suave a secciones sin mostrar `#hash` en la URL.
- **Press feedback** — todos los botones, filtros y cards escalan levemente al presionar (`scale(0.97)`). Feedback instantáneo que hace el sitio sentir responsivo.
- **Videos en el carrusel** — los videos del producto (YouTube o archivo directo) se integran al carrusel de imágenes con un botón de play grande centrado, igual al patrón de YouTube. No hay sección separada de videos.
- **Easings custom** — se usan curvas `cubic-bezier` propias en lugar de los easings nativos del navegador, que son demasiado suaves para sentir intencional.

---

## Catálogo y filtros

- Buscador en tiempo real por nombre o categoría
- Filtros por categoría (primer nivel) y subcategoría (segundo nivel)
- Cada producto puede pertenecer a múltiples categorías y subcategorías
- Carrusel de imágenes + videos por producto
- Página de detalle con descripción, imágenes, videos y productos relacionados
- Portada con cuatro cuadros (categoría + foto de un producto) que se eligen en el panel

---

## Backoffice (`/panel.html`)

Panel de administración con login, pensado para que cualquier persona del equipo pueda operar sin saber de desarrollo.

**Productos**
- Alta, edición y borrado de productos
- Subida de imágenes por drag & drop o URL
- Galería de imágenes adicionales y videos por producto
- Descripción corta y completa (soporta saltos de línea)
- Control de visibilidad (ocultar sin borrar)
- Etiqueta de color configurable (EN OFERTA, NUEVO, etc.)
- Avisos automáticos cuando un producto no tiene categoría o subcategoría asignada

**Categorías y subcategorías**
- Alta, edición y borrado
- Selector visual de íconos (SVG) para cada categoría
- Orden en el catálogo configurable (campo `sort`)
- Búsqueda por nombre de categoría/subcategoría **o por nombre de producto** — escribís un producto y ves en qué categorías aparece
- Filtro de subcategorías por categoría padre

**Portada**
- Los cuatro cuadros de arriba del inicio: qué categoría va en cada uno y qué producto pone la foto

**Orden**
- En qué lugar sale cada producto, en todo el catálogo, en una categoría o en una subcategoría

**Stock**
- Sumar, restar y contar, escaneando el QR con la cámara o buscando el producto. Se cuenta a ciegas: el sistema avisa si no coincide, sin decir cuánto esperaba
- Movimientos numerados, con cuánto había antes y después. El buscador entiende cliente, producto, persona, nota, número y fecha ("clips luis ayer"), se combina con filtros y se baja en una planilla. Baches: los conteos que no dieron y quién movió ese producto desde el anterior
- Quien administra puede borrar un movimiento y restablecerlo: el stock se calcula de nuevo y el borrado queda en Borrados, con quién lo borró y cuándo
- También puede borrar para siempre pruebas y registros (`limpiar`): movimientos, ventas, pedidos y renglones del historial, de a uno o todos los que muestra la búsqueda. No queda copia, solo el hueco en la numeración

**Ventas**
- Se anota qué se vendió y a quién. No resta stock: queda por despachar hasta que se escanea la salida y se elige la venta
- **Verificación con el QR**: un solo interruptor para todas las ventas, en Ventas, solo para quien administra (`qr_guardar`). Arranca apagada, hasta que el stock esté contado. Apagada, nadie escanea: de las anotadas se dice si ya salieron, al anotarlas o después; las de Mercado Libre se cierran solas cuando allá dicen que el paquete salió (`_salieron`), y ninguna aparece en el resumen por no estar escaneada. Al prenderla se vuelve a preguntar allá y queda para escanear lo que todavía no salió. Solo restan de los productos ya contados
- Si al escanear la venta no está en la lista, quien no tiene Ventas la anota ahí mismo (`stock_vender`) y la mercadería sale igual. Queda sin confirmar hasta que alguien de Ventas la confirma o dice que no existe (`venta_confirmar`); la que no se confirma en el día sale en rojo en el resumen
- Las de Mercado Libre entran solas por su conexión oficial (`api/_lib/mercadolibre.py`, con `ML_APP_ID` y `ML_APP_SECRET`): la cuenta principal da permiso una vez desde Ventas, y entran solo las ventas hechas desde ese momento. Qué sale del depósito con cada publicación lo dice siempre una persona, en Publicaciones, con el texto de la publicación a la vista: el título no dice cuántas cajas trae ni con qué insumos viene. Un kit lleva varios productos, cada uno con su cantidad (`ademas`), y cada venta resta todo lo que lleva. Las que manda Mercado Libre desde su depósito (Full) entran marcadas (`de_full`): cuentan como venta, no restan y no hay que despacharlas. Mientras la cuenta no está conectada no se anotan: al escanear la salida se toca Es de Mercado Libre y se pone el número de la etiqueta del envío
- **Informes** (`js/informes.js`): un Excel con las ventas de un día, una semana, un mes, un año o los días que se elijan, para quien administra. Se arma en el navegador (`js/planilla.js`), sin bibliotecas. Dice desde qué fecha y hora hay ventas de Mercado Libre: desde que se conectó la cuenta
- De lo que todavía no se contó, Stock muestra en amarillo lo que dice Mercado Libre que queda (`stock_de_ml`), como **provisorio**: es para mirar, no se mueve ni deja movimientos, las ventas anotadas no lo tocan y desaparece cuando se cuenta. Vale la publicación activa que más tenga. Lo que está en Full va aparte (`en_full`) y en la pantalla se ven los dos números juntos, «Nuestro» y «Full»: no está en nuestro depósito
- `products.lleva` dice qué sale al vender un producto cuando no es solo él (`partes_de`): un kit que se arma con otros, el mismo producto cargado dos veces en la web (ninguno de los dos tiene stock propio) o una máquina que viene con algo más. Se vende con su nombre, y cada parte se cuenta, se escanea y resta por su lado

**Etiquetas y QR**
- Stickers en blanco y negro para impresoras térmicas, con un dibujo por tipo de producto y el QR adentro (`js/escenas.js`, `assets/stickers`), o con fondo de color para imprenta (arranca siempre apagado). Los de clips preguntan siempre "¿Es tu última caja de clips?". Uno por producto o uno para toda una familia (todos los clips)
- El cliente escanea y ve la guía de su máquina (`q.html`; las propias de cada una en `js/guias.js`, las generales en `js/usos.js`), con pedacitos de su video (`assets/guias`), o pide insumos: el pedido queda en **Pedidos** y se abre WhatsApp con el mensaje escrito
- Los insumos en 3D que se apilan al pedir están en `js/pila.js`

**Usuarios**
- Una cuenta por persona, con usuario y PIN de 6 números, y permisos por sección. La sesión queda abierta en el dispositivo
- Cada uno puede poner su foto de perfil, que se guarda en chico adentro de su ficha
- Cinco PIN mal seguidos frenan la entrada 15 minutos; desactivar a alguien vale en el momento
- Historial numerado de quién hizo qué, que no se puede cambiar y solo borra quien administra, con un botón que revisa que no falte nada
- Los permisos los controla la base (`db/schema.sql`), no solo la pantalla

---

## Cómo está ordenado

| Carpeta | Qué hay |
|---|---|
| `/*.html` | Inicio, ficha, panel, preguntas frecuentes y legales |
| `producto/` `categoria/` `equipamiento/` `guias/` `fotos/` | Páginas y fotos que **genera** `scripts/prerender.py`. No se editan a mano |
| `js/` `css/` | Código y estilos. `js/seguro.js` revisa todo lo que entra o sale de la base |
| `api/` | Prospección, detrás del PIN del panel. Ver [docs/prospeccion.md](docs/prospeccion.md) |
| `db/` | `schema.sql` es la base completa: tablas, reglas y permisos |
| `tests/` | Pruebas del sitio, la API y el panel. Corren solas en cada cambio; en tu compu, `python3 -m unittest discover tests` |
| `scripts/` | Generar las páginas, avisar a los buscadores y el servidor local |

Para verlo en tu compu: `python3 scripts/dev_server.py` y abrir `http://localhost:8787`.

---

## Contacto

- **WhatsApp:** +54 9 11 7134-9389
- **Instagram:** [@Ebtools](https://www.instagram.com/Ebtools)
- **MercadoLibre:** [EBTOOLS](https://www.mercadolibre.com.ar/pagina/elbahiense)

---

## Licencia

© 2026 El Bahiense S.A.I.C. (EBTOOLS). Todos los derechos reservados: el repositorio es público, pero no es código abierto. Ver [LICENSE](LICENSE) y [AVISOS-DE-TERCEROS.md](AVISOS-DE-TERCEROS.md).
