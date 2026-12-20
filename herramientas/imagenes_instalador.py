"""Dibuja las imágenes del asistente de instalación con el logo y los colores de Modiffica (TallerAdam).

Crea en instalador/imagenes/:
- lateral-*.png: la franja de la izquierda de las páginas de bienvenida y final.
- logo-*.png: el logo de arriba a la derecha del resto de páginas.
Varios tamaños para que se vea nítido con cualquier escala de Windows (100 %, 125 %, 150 %, 200 %, 250 %).
Solo hace falta volver a ejecutarlo si cambia el logo (style.LOGO) o los colores.

Uso:  python herramientas/imagenes_instalador.py
"""
import os, sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

app = QApplication([])
from modiffica import style  # noqa: E402

VERDE, VERDE2, NARANJA, CLARO, GRIS = (QColor(c) for c in ("#12352F", "#1C4A42", "#E9A23B", "#EEF2F0", "#9AA9A5"))
DESTINO = ROOT / "instalador" / "imagenes"
ESCALAS = (100, 125, 150, 200, 250)


def logo(q, rect):
    QSvgRenderer(QByteArray(style.LOGO.encode())).render(q, rect)


def texto(q, rect, s, size, color, bold=False, spacing=0):
    f = QFont("Segoe UI")
    f.setPixelSize(max(1, round(size)))
    f.setBold(bold)
    f.setLetterSpacing(QFont.AbsoluteSpacing, spacing)
    q.setFont(f)
    q.setPen(color)
    q.drawText(rect, Qt.AlignHCenter | Qt.AlignTop, s)


def lateral(escala):
    k = escala / 100
    w, h = round(164 * k), round(314 * k)          # tamaño de WizardStyle=modern a esa escala
    img = QImage(w, h, QImage.Format_RGB32)
    q = QPainter(img)
    q.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
    g = QLinearGradient(0, 0, 0, h)
    g.setColorAt(0, VERDE2)
    g.setColorAt(1, VERDE)
    q.fillRect(img.rect(), g)
    # Hojas de fondo, muy suaves, como en la animación de arranque.
    q.setPen(Qt.NoPen)
    q.setBrush(QColor(255, 255, 255, 10))
    for x, y, r in ((-30, 210, -14), (90, 230, 10)):
        q.save()
        q.translate(x * k, y * k)
        q.rotate(r)
        q.drawRoundedRect(QRectF(0, 0, 100 * k, 130 * k), 6 * k, 6 * k)
        q.restore()
    s = 96 * k
    logo(q, QRectF((w - s) / 2, 52 * k, s, s))
    texto(q, QRectF(0, 162 * k, w, 30 * k), "Modiffica", 24 * k, CLARO, bold=True)
    q.setPen(QPen(NARANJA, 3 * k, Qt.SolidLine, Qt.RoundCap))
    q.drawLine(round(w / 2 - 16 * k), round(200 * k), round(w / 2 + 16 * k), round(200 * k))
    texto(q, QRectF(0, 210 * k, w, 22 * k), "PDF", 13 * k, NARANJA, bold=True, spacing=3 * k)
    texto(q, QRectF(0, h - 34 * k, w, 20 * k), "TallerAdam", 11.5 * k, GRIS, spacing=.6 * k)
    q.end()
    return img


def pequeno(escala):
    s = round(55 * escala / 100)                    # tamaño de WizardSmallImageFile en modern
    img = QImage(s, s, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    q = QPainter(img)
    q.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
    logo(q, QRectF(0, 0, s, s))
    q.end()
    return img


DESTINO.mkdir(parents=True, exist_ok=True)
for e in ESCALAS:
    lateral(e).save(str(DESTINO / f"lateral-{e}.png"))
    pequeno(e).save(str(DESTINO / f"logo-{e}.png"))
print("Imágenes guardadas en", DESTINO)
