"""Medir objetos: distancias y rectángulos (ancho, alto y área) sobre la página, en cm, mm, pulgadas o puntos,
y con la escala de un plano (1:50, 1:100…) para saber la medida real."""
import math
from .idioma import tr

UNITS = ("cm", "mm", "in", "pt")
PER_PT = {"cm": 2.54 / 72, "mm": 25.4 / 72, "in": 1 / 72, "pt": 1.0}
SCALES = (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000)


def unit_names():
    return [(tr('centímetros (cm)'), "cm"), (tr('milímetros (mm)'), "mm"), (tr('pulgadas (in)'), "in"), (tr('puntos (pt)'), "pt")]


def real(pts, unit, scale):
    """Medida real de `pts` puntos del papel en esa unidad y escala. Con escala, los cm grandes pasan a metros."""
    v = pts * PER_PT[unit] * scale
    if scale > 1 and unit == "cm" and v >= 100:
        return v / 100, "m"
    if scale > 1 and unit == "mm" and v >= 1000:
        return v / 1000, "m"
    return v, unit


def num(v):
    """Número con coma decimal y sin ceros de más: 12,5 · 3 · 0,25."""
    text = f"{v:.2f}" if abs(v) < 10 else f"{v:.1f}" if abs(v) < 1000 else f"{v:.0f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return text.replace(".", ",")


def distance_text(a, b, unit, scale):
    d = math.hypot(b[0] - a[0], b[1] - a[1])
    v, u = real(d, unit, scale)
    return f"{num(v)} {u}"


def area_text(a, b, unit, scale):
    """«12,5 × 8 cm · 100 cm²»."""
    w, h = abs(b[0] - a[0]), abs(b[1] - a[1])
    vw, u = real(w, unit, scale)
    vh, u2 = real(h, unit, scale)
    if u2 != u:                                   # un lado en m y el otro no: los dos en la misma
        f = PER_PT[unit] * scale
        vw, vh = w * f, h * f
        u = unit
    return f"{num(vw)} × {num(vh)} {u} · {num(vw * vh)} {u}²"
