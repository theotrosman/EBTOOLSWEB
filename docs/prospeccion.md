# 🎯 Prospección — búsqueda de clientes con IA

Pestaña nueva dentro de `/panel`: busca clientes por rubro, los analiza con IA (Groq), arma la
**Agenda de clientes** (tarjetero), detecta competencia, escribe mails personalizados con fotos,
links y botón de WhatsApp, y mide quién entró a la web desde cada mail.

Todo queda detrás de un **PIN** (3 intentos cada 4 horas por dispositivo). La interfaz de la
herramienta no está en los archivos públicos del sitio: se descarga recién con el PIN correcto.

## Cómo está armado

| Parte | Dónde |
|---|---|
| Teclado del PIN (único archivo público) | `js/prospector-gate.js` + estilos en `css/panel.css` |
| API (Python, sin dependencias, Vercel) | `api/prospector.py` → `api/_lib/*.py` |
| Interfaz (se entrega solo con PIN) | `api/_lib/ui/prospector.js` / `.css` |
| Tablas en Supabase | `db/schema.sql` |
| Recolección automática cada 2 h | `.github/workflows/prospector.yml` |
| Clicks de los mails en la web | `js/analytics.js` (links con `?m=empresa`) + pestaña **📧 Mail** |

El catálogo se lee **directo** de las tablas `products` / `categories` / `subcategories` de la
misma base. No hay copias.

## Puesta en marcha (una sola vez)

1. **Supabase** → SQL Editor → pegar y correr `db/schema.sql`.
2. **Vercel** → Project → Settings → Environment Variables:

   | Variable | Para qué |
   |---|---|
   | `PANEL_PIN` | el PIN de acceso |
   | `SESSION_SECRET` | texto largo al azar (firma las sesiones) |
   | `SUPABASE_SERVICE_ROLE_KEY` | Supabase → Project Settings → API Keys → Secret key (`sb_secret_…`) |
   | `GROQ_API_KEY_2` y `GROQ_API_KEY` | IA. La 2 se usa primero; la 1 queda de respaldo cuando la 2 se queda sin cupo |
   | `CRON_SECRET` | el mismo valor que el secret de GitHub (paso 3) |
   | `GOOGLE_MAPS_API_KEY` | opcional: Places API (New) |
   | `SERPER_API_KEY` (o `BRAVE_SEARCH_API_KEY`) | opcional: búsqueda web. Serper da 2500 gratis sin tarjeta |
   | `SMTP_USER` / `SMTP_PASS` | cuando conectes el mail (Gmail: contraseña de aplicación) |
   | `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | opcional: aviso cuando alguien responde |

   Después de cargar variables hay que hacer **Redeploy**.
3. **GitHub** → Settings → Secrets and variables → Actions → New secret `CRON_SECRET` (mismo valor
   que en Vercel). Desde ahí la recolección corre sola cada 2 horas.

## Qué hace sola y qué no

- **Recolección automática** (prendida): cada 2 h busca empresas nuevas en Google Maps, la web,
  datos abiertos (datos.gob.ar) y OpenStreetMap, lee sus webs y la IA deja las mejores en
  **Agenda → Sugeridos**. No contacta a nadie.
- **Envío automático de mails**: arranca **apagado**. Se prende solo desde *Ajustes → Envío automático*,
  con tope diario, intervalo, horario y días. Modo "solo lo que apruebo" o "automático total".
- **Primero las empresas nuevas**: el segundo mail (a quien no contestó) se escribe y sale solo cuando
  no queda ninguna nueva lista. Con la campaña prendida nunca deja de buscar: cada 15 min si le quedan
  pocas, cada 1 h o 1 h 40 si tiene reserva, siempre dentro de los cupos gratis y con los mismos filtros.
- **Serper (2.500 búsquedas gratis, por única vez)**: por día gasta 1/45 de lo que queda por encima de
  300, tres cuartos en encontrar empresas y un cuarto en buscar mails que faltan. Esas 300 quedan para los
  filtros (hasta 2 por empresa antes de escribirle). Con empresas de sobra para mails y la lista de
  WhatsApp llena busca solo en OpenStreetMap y datos abiertos, que no gastan. Los números están en `api/_lib/sources.py`.
- **WhatsApp**: trata de tener 15 listos y repone de a 3 por vuelta (`cerebro.WA_LISTA`, `whatsapp.POR_VUELTA`). No salen
  solos: los mandás vos, porque un número que le escribe automáticamente a desconocidos termina bloqueado. Primero van las que no
  publican mail; las que sí, solo si a la campaña le sobran, y a los 4 días sin mandar les escribe la campaña. Sin ninguna nueva en la
  lista, suma a las que no contestaron el mail (pasados los días del segundo mail) o les rebotó: una vez cada una, y si les mandás
  el WhatsApp ya no reciben el segundo mail. Nunca ofrece
  dos veces el mismo número. El celular lo saca de la ficha de Google, el botón o el texto de su web, OpenStreetMap y los mismos
  resultados con los que busca el mail; además relee gratis la web de los clientes a los que les falta.
- Las respuestas y los pedidos de **BAJA** se detectan leyendo la bandeja (IMAP): frenan los
  seguimientos y marcan a la empresa.

## Fuentes

Google Maps (API oficial), búsqueda web (Brave/Serper), datos.gob.ar (listados públicos de
establecimientos), páginas de cámaras/directorios leídas por la IA, OpenStreetMap y la web de cada
empresa. Solo se leen páginas que lo permiten (`robots.txt`). Bases pagas (Claves, BDAR, Index,
Nuevos Negocios) entran por **importación de CSV/Excel**.

## Probar en tu compu

```bash
python3 scripts/dev_server.py
```

Abrí `http://localhost:8787/__prospector`. Sin `SUPABASE_SERVICE_ROLE_KEY` usa una base SQLite local
(`.local/`) y no toca nada real. El tracker de la web no registra visitas desde localhost.
