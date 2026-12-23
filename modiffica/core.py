"""Datos comunes de Modiffica: versión, carpetas, ajustes y fuentes."""
import json, os, re, sys
from pathlib import Path
from . import idioma

APP = "Modiffica"
BRAND = "TallerAdam"
VERSION = "1.5.1"
REPO = "aratio-nipido/Modiffica"   # donde se publican las versiones
RUNTIME = 1                        # sube solo cuando cambian Python, Qt o PyMuPDF: entonces hace falta el instalador completo
DEVELOPER = "Adam"
WIN = sys.platform == "win32"
ROOT = Path(__file__).resolve().parent.parent
DATA = idioma.DATA
TIENDA = (ROOT / "tienda.txt").is_file()   # la versión de Microsoft Store: la actualiza Windows, no Modiffica
DATA.mkdir(parents=True, exist_ok=True)

DEFAULTS = {
    "tema": "oscuro", "accent": "mango", "idioma": "auto", "updates": True, "skip_version": "", "version_vista": "",
    "recientes": [], "destacados": [], "carpetas": [], "carpeta": "", "zoom": "ancho", "panel": True, "bienvenida": True,
    "fuente": "Arial", "tamano": 14, "color": "#000000", "negrita": False, "cursiva": False, "alinear": 0,
    # Comentarios: color y grosor de dibujos y formas
    "c_color": "#D23C2D", "c_grosor": 2,
    # Sellos: fecha y nombre debajo del texto
    "sello_fecha": True, "sello_nombre": "",
    # Medir
    "medir_tipo": "distancia", "medir_unidad": "cm", "medir_escala": 1,
    # Preferencias
    "letra": "normal", "al_abrir": "inicio", "miniaturas": True, "guardar_recientes": True, "carpeta_fija": "",
    "copia_antes": True,          # antes se llamaba «copia» y venía apagado: con otro nombre se enciende también a quien ya tenía Modiffica
    # Aviso «Más programas de Adam» (familia.py)
    "familia": True, "familia_visto": False, "familia_fecha": 0,
    # Ofrecer Modiffica como programa predeterminado (predeterminado.py) y última vez que se ofreció
    "predeterminado": True, "predeterminado_fecha": 0,
    # Recuento anónimo (recuento.py): "" sin contestar, "si" o "no"; si ya se contó este equipo y el último mes contado
    "recuento": "", "recuento_alta": False, "recuento_mes": "",
}
ZOOMS = ("ancho", "pagina", "50", "75", "100", "125", "150", "200")
CHOICES = {"recuento": ("", "si", "no"), "tema": ("claro", "oscuro", "sistema"), "idioma": tuple(k for k, _n in idioma.LANGS), "alinear": (0, 1, 2),
           "letra": ("pequena", "normal", "grande"), "medir_tipo": ("distancia", "area"), "medir_unidad": ("cm", "mm", "in", "pt"),
           "medir_escala": (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000), "al_abrir": ("inicio", "ultimo"), "zoom": ZOOMS}
KEEP = ("recientes", "destacados", "carpetas", "carpeta", "skip_version", "version_vista", "familia_visto", "familia_fecha",
        "predeterminado_fecha", "recuento", "recuento_alta", "recuento_mes")   # lo que no borra «Restablecer»
LIMITS = {"tamano": (4, 200), "c_grosor": (1, 12), "familia_fecha": (0, 2 ** 40), "predeterminado_fecha": (0, 2 ** 40)}


def clean(saved):
    """Se queda solo con los ajustes conocidos y con valores válidos."""
    out = {}
    for k, v in (saved.items() if isinstance(saved, dict) else ()):
        if k not in DEFAULTS or type(v) is not type(DEFAULTS[k]):
            continue
        if k in LIMITS and not LIMITS[k][0] <= v <= LIMITS[k][1] or k in CHOICES and v not in CHOICES[k]:
            continue
        if isinstance(v, list) and not all(isinstance(x, str) for x in v):
            continue
        if k in ("color", "c_color") and not re.fullmatch(r"#[0-9a-fA-F]{6}", v):
            continue
        out[k] = v
    return out


class Settings(dict):
    def __init__(self):
        super().__init__(json.loads(json.dumps(DEFAULTS)))
        self.path = DATA / "ajustes.json"
        try:
            self.update(clean(json.loads(self.path.read_text("utf-8"))))
        except (OSError, ValueError):
            pass

    def put(self, key, value):
        self[key] = value
        try:
            tmp = self.path.with_suffix(".tmp")
            tmp.write_text(json.dumps(dict(self), ensure_ascii=False, indent=1), "utf-8")
            tmp.replace(self.path)
        except OSError:
            pass

    def folder(self):
        """Carpeta en la que empiezan Abrir, Guardar como… : la elegida en Preferencias o la última usada."""
        fixed = self["carpeta_fija"]
        if fixed and os.path.isdir(fixed):
            return fixed
        docs = Path.home() / "Documents"
        return self["carpeta"] or str(docs if docs.is_dir() else Path.home())

    def reset(self):
        """Vuelve a las preferencias de fábrica; conserva recientes, destacados y carpetas."""
        keep = {k: self[k] for k in KEEP}
        self.clear()
        self.update(json.loads(json.dumps(DEFAULTS)), **keep)
        self.put("tema", DEFAULTS["tema"])

    def add_recent(self, path):
        if not self["guardar_recientes"]:
            return
        rec = [p for p in self["recientes"] if os.path.normcase(p) != os.path.normcase(path)]
        self.put("recientes", [path, *rec][:30])


# ---------- fuentes ----------
# Se guardan dentro del PDF (solo las letras usadas), así se ve igual en cualquier ordenador.
# Archivos de Windows: normal, negrita, cursiva, negrita cursiva. Si faltan, se usa una parecida.
FONTS = {
    "Arial": (("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"), "sans"),
    "Calibri": (("calibri.ttf", "calibrib.ttf", "calibrii.ttf", "calibriz.ttf"), "sans"),
    "Segoe UI": (("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf"), "sans"),
    "Verdana": (("verdana.ttf", "verdanab.ttf", "verdanai.ttf", "verdanaz.ttf"), "sans"),
    "Times New Roman": (("times.ttf", "timesbd.ttf", "timesi.ttf", "timesbi.ttf"), "serif"),
    "Georgia": (("georgia.ttf", "georgiab.ttf", "georgiai.ttf", "georgiaz.ttf"), "serif"),
    "Courier New": (("cour.ttf", "courbd.ttf", "couri.ttf", "courbi.ttf"), "mono"),
}
# Sustitutas en Linux (para probar) y, como último recurso, las 14 de serie de PDF (sin €, comillas tipográficas…).
_SUBST = {
    "sans": ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "LiberationSans-Italic.ttf", "LiberationSans-BoldItalic.ttf"),
    "serif": ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf", "LiberationSerif-Italic.ttf", "LiberationSerif-BoldItalic.ttf"),
    "mono": ("LiberationMono-Regular.ttf", "LiberationMono-Bold.ttf", "LiberationMono-Italic.ttf", "LiberationMono-BoldItalic.ttf"),
}
_BASE14 = {"sans": ("helv", "hebo", "heit", "hebi"), "serif": ("tiro", "tibo", "tiit", "tibi"), "mono": ("cour", "cobo", "coit", "cobi")}


def _font_dirs():
    if WIN:
        win = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        return [win, Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft" / "Windows" / "Fonts"]
    return [Path("/usr/share/fonts/truetype/liberation"), Path("/usr/share/fonts/truetype/liberation2"), Path.home() / ".fonts"]


_found = {}


def font_file(family, bold=False, italic=False):
    """(nombre interno, archivo o None) para insertar texto con PyMuPDF."""
    files, kind = FONTS.get(family, FONTS["Arial"])
    idx = (1 if bold else 0) + (2 if italic else 0)    # mismo orden que en FONTS
    key = family, idx
    if key not in _found:
        hit = None
        for name in (files[idx], _SUBST[kind][idx]):
            for d in _font_dirs():
                if (d / name).is_file():
                    hit = d / name
                    break
            if hit:
                break
        _found[key] = hit
    hit = _found[key]
    if hit:
        return "M" + re.sub(r"\W", "", hit.stem)[:20], str(hit)
    return _BASE14[kind][idx], None


# Letras muy usadas que se dibujaron para ocupar lo mismo que una de la lista, o que se le parecen mucho.
_TWINS = {"carlito": "Calibri", "arimo": "Arial", "tinos": "Times New Roman", "cousine": "Courier New", "gelasio": "Georgia",
          "selawik": "Segoe UI", "dejavusansmono": "Courier New", "dejavusans": "Verdana", "bitstreamverasansmono": "Courier New",
          "bitstreamverasans": "Verdana"}
_SANS = re.compile(r"sans|helvet|gothic|grotes|^cmss|^lmss")
_SERIF = re.compile(r"serif|times|termes|garamond|cambria|caladea|palatino|palladio|pagella|bookman|schoolbook|antiqua|minion|baskerville"
                    r"|bodoni|didot|caslon|constantia|libertine|merriweather|playfair|charter|utopia|nimbusrom|mincho|rockwell"
                    r"|^cm(r|b|bx|ti|bxti|sl|csc)\d|^sfrm|^lmroman")


def guess_family(fontname, flags, serif=None):
    """La fuente de la lista más parecida a la que trae el PDF. `serif` es una función que mira la propia fuente y dice
    si lleva remates (None si no se sabe); solo se llama cuando el nombre no lo aclara."""
    n = re.sub(r"[^a-z0-9]", "", (fontname or "").lower())
    for fam in FONTS:
        if fam.lower().replace(" ", "") in n:
            return fam
    for name, fam in _TWINS.items():
        if name in n:
            return fam
    if "courier" in n or re.search(r"mono(?!t)|^cmtt|^lmtt", n) or flags & 8:      # «mono», pero no «Monotype»
        return "Courier New"
    if _SANS.search(n):
        return "Arial"
    if _SERIF.search(n):
        return "Times New Roman"
    # Ojo: MuPDF marca «con remates» (4) toda fuente que no diga lo contrario (Inter, por ejemplo). Solo sirve si falta la marca.
    return "Times New Roman" if flags & 4 and serif and serif() else "Arial"
