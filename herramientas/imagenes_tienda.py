"""Dibuja los iconos del paquete de Microsoft Store con el logo de Modiffica.

Crea en instalador/tienda/imagenes/ los iconos que pide AppxManifest.xml, en varios tamaños para que se vean nítidos.
Solo hace falta volver a ejecutarlo si cambia el logo (style.LOGO).

Uso:  python herramientas/imagenes_tienda.py
"""
import os, sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QImage, QPainter
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

app = QApplication([])
from modiffica import style  # noqa: E402

DESTINO = ROOT / "instalador" / "tienda" / "imagenes"


def icono(nombre, w, h, parte):
    """El logo centrado en una imagen transparente de w × h; parte = lo que ocupa del alto."""
    img = QImage(w, h, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    q = QPainter(img)
    q.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    s = round(h * parte)
    svg = style.LOGO_SMALL if s <= 32 else style.LOGO
    QSvgRenderer(QByteArray(svg.encode())).render(q, QRectF((w - s) // 2, (h - s) // 2, s, s))
    q.end()
    img.save(str(DESTINO / f"{nombre}.png"))


DESTINO.mkdir(parents=True, exist_ok=True)
for e in (100, 125, 150, 200, 400):
    k = e / 100
    for nombre, w, h, parte in (("StoreLogo", 50, 50, 1), ("Square44x44Logo", 44, 44, 1), ("Square150x150Logo", 150, 150, .5), ("Wide310x150Logo", 310, 150, .5)):
        icono(f"{nombre}.scale-{e}", int(w * k + .5), int(h * k + .5), parte)
for s in (16, 20, 24, 32, 40, 48, 64, 256):          # barra de tareas, menú Inicio y Explorador
    for forma in ("", "_altform-unplated", "_altform-lightunplated"):
        icono(f"Square44x44Logo.targetsize-{s}{forma}", s, s, 1)
print("Iconos guardados en", DESTINO)
