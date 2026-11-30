"""
Resolución de rutas y carga de JSON compatible con desarrollo y binarios PyInstaller/Nuitka.

En desarrollo: BASE apunta a 02-Python/ (raíz del proyecto).
Compilado:     BASE apunta a sys._MEIPASS (directorio de extracción temporal).
"""
import json
import sys
from pathlib import Path


def _base() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)          # PyInstaller runtime
    return Path(__file__).parents[2]       # …/app/core/paths.py → 02-Python/


BASE       = _base()
THEME_FILE = BASE / "config" / "theme.json"
CONFIG_DIR = BASE / "config" / "texts"


def load_json(path: Path) -> dict:
    """Lee un archivo JSON con codificación UTF-8 (necesario en Windows)."""
    return json.loads(path.read_text(encoding="utf-8"))


THEME = load_json(THEME_FILE)
