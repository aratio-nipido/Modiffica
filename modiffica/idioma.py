"""Idioma de la interfaz. Los textos del programa están escritos en español;
en otro idioma se buscan en su diccionario (si falta alguno, se queda en español)."""
import json, os
from pathlib import Path

# Para añadir un idioma: un archivo como ingles.py con su diccionario TEXTOS, y una línea aquí y en _load.
LANGS = [("auto", "Automático (el de Windows)"), ("es", "Español"), ("en", "English")]
DATA = Path(os.environ.get("MODIFFICA_DATA") or (Path(os.environ.get("APPDATA", Path.home() / ".config")) / "Modiffica"))


def _wanted():
    try:
        saved = json.loads((DATA / "ajustes.json").read_text("utf-8"))
    except (OSError, ValueError):
        saved = None
    want = saved.get("idioma") if isinstance(saved, dict) else None
    return want if want in ("es", "en") else system()


def system():
    from PySide6.QtCore import QLocale
    lang = QLocale.system().language()
    return "es" if lang in (QLocale.Spanish, QLocale.Catalan, QLocale.Galician, QLocale.Basque) else "en"


def _load(lang):
    if lang == "en":
        from .ingles import TEXTOS
        return TEXTOS
    return {}


LANG = _wanted()
_TEXTOS = _load(LANG)


def usar(lang):
    """Cambia el idioma de lo que se construya a partir de ahora (antes de crear la ventana)."""
    global LANG, _TEXTOS
    LANG, _TEXTOS = lang, _load(lang)


def tr(text):
    return _TEXTOS.get(text, text)


def trf(text, *args):
    return tr(text).format(*args)
