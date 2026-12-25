"""Pruebas de EBTOOLS. Todas, sin instalar nada:  python3 -m unittest discover tests
Las del navegador (tests/test_navegador.py) se saltean si no está Playwright; en GitHub corren siempre.
No tocan la base real ni mandan nada: la API usa una base de prueba y el navegador, un catálogo inventado."""
import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(RAIZ / "api"), str(RAIZ / "scripts")]

# Claves de mentira, puestas antes de leer la configuración. Vacías las que harían salir a internet.
os.environ.update({"PANEL_PIN": "482913", "SESSION_SECRET": "secreto-de-prueba", "CRON_SECRET": "reloj-de-prueba", "SUPABASE_URL": "https://prueba.invalid"})
for k in list(os.environ):
    if k.upper().startswith(("SUPABASE_SERVICE", "SUPABASE_SECRET", "GROQ_", "GOOGLE_", "SERPER_", "BRAVE_", "SMTP_", "TELEGRAM_")):
        del os.environ[k]

from _lib import config, store  # noqa: E402

config.SUPABASE_SERVICE_KEY = store.SUPABASE_SERVICE_KEY = ""  # aunque haya un .env en la compu, nunca la base real
CARPETA = tempfile.TemporaryDirectory(prefix="ebtools-pruebas-")
store.ROOT = Path(CARPETA.name)
