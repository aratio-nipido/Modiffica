"""Animación corta del logo al arrancar (≈2,5 s): el cursor escribe en la hoja y luego cambia lo escrito.
Sale encima de la ventana cuando esta ya está abierta: no retrasa el arranque, y un clic la quita al momento."""
from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget
from . import core

BG, PAGE, BACK, LINES, ACCENT = (QColor(c) for c in ("#12352F", "#EEF2F0", "#2B5A52", "#9AA9A5", "#E9A23B"))
TOTAL = 2450          # ms
OUT = 2150            # a partir de aquí se desvanece


def part(t, a, b):
    """Avance de 0 a 1 de un tramo [a, b] de la animación (en ms), con salida suave."""
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return 1 - (1 - x) ** 3


def lin(t, a, b):
    """Como part(), pero a ritmo constante (para lo que se escribe)."""
    return min(max((t - a) / (b - a), 0.0), 1.0)


def page(x, y, w, h, fold):
    p = QPainterPath(QPointF(x, y))
    for q in ((x + w - fold, y), (x + w, y + fold), (x + w, y + h), (x, y + h)):
        p.lineTo(*q)
    p.closeSubpath()
    return p


class Splash(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent, Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setAttribute(Qt.WA_ShowWithoutActivating)       # el teclado sigue en la ventana de Modiffica
        self.setFixedSize(280, 280)
        self.t = 0.0
        self.anim = QVariantAnimation(self, startValue=0.0, endValue=float(TOTAL), duration=TOTAL)
        self.anim.setEasingCurve(QEasingCurve.Linear)
        self.anim.valueChanged.connect(self.step)
        self.anim.finished.connect(self.close)

    def start(self, over=None):
        """Se centra sobre «over» (la ventana) o sobre la pantalla, y empieza a moverse."""
        area = over.frameGeometry() if over is not None and over.isVisible() else self.screen().availableGeometry()
        self.move(area.center() - self.rect().center())
        self.show()
        self.raise_()
        self.anim.start()

    def step(self, t):
        self.t = t
        self.update()

    def mousePressEvent(self, _e):
        self.close()

    def paintEvent(self, _e):
        t = self.t
        o = 1 - part(t, OUT, TOTAL) if t > OUT else 1.0     # desvanecido final
        q = QPainter(self)
        q.setRenderHint(QPainter.Antialiasing)
        # La baldosa verde crece un poco al aparecer.
        s = .82 + .18 * part(t, 0, 300)
        q.translate(140, 140)
        q.scale(s, s)
        q.translate(-140, -140)
        q.setOpacity(part(t, 0, 200) * o)
        q.setPen(Qt.NoPen)
        q.setBrush(BG)
        q.drawRoundedRect(QRectF(0, 0, 280, 280), 56, 56)
        # El resto se dibuja en las medidas del logo (64 × 64), algo más arriba para dejar sitio al nombre.
        q.translate(140 - 32 * 3.1, 18)
        q.scale(3.1, 3.1)
        # Hoja de atrás (la original): aparece y se inclina.
        a = part(t, 150, 550)
        q.save()
        q.setOpacity(a * o)
        q.translate(32, 34)
        q.rotate(-12 * a)
        q.translate(-32, -34)
        q.setBrush(BACK)
        q.drawPath(page(14, 14, 28, 38, 10))
        q.restore()
        # Hoja de delante (la modificada): sube desde abajo.
        a = part(t, 280, 680)
        q.save()
        q.setOpacity(a * o)
        q.translate(0, 8 * (1 - a))
        q.setBrush(PAGE)
        q.drawPath(page(22, 13, 28, 40, 10))
        # Esquina doblada en naranja.
        f = part(t, 550, 800)
        if f:
            q.setBrush(ACCENT)
            q.drawPolygon([QPointF(40, 13), QPointF(40, 13 + 10 * f), QPointF(40 + 10 * f, 23)])
        # El cursor de texto escribe las dos líneas...
        g1, g2 = lin(t, 650, 900), lin(t, 950, 1250)
        sel = part(t, 1350, 1550)                    # ...vuelve atrás seleccionando la última palabra...
        gone = t >= 1600                             # ...la borra...
        new = lin(t, 1650, 1850)                     # ...y escribe otra en su lugar, en naranja.
        q.setPen(QPen(LINES, 3, Qt.SolidLine, Qt.RoundCap))
        if g1:
            q.drawLine(QPointF(28, 30), QPointF(28 + 15 * g1, 30))
        if g2:
            q.drawLine(QPointF(28, 37), QPointF(28 + (6 if gone else 16 * g2), 37))
        if sel and not gone:
            q.setPen(Qt.NoPen)
            c = QColor(ACCENT)
            c.setAlphaF(.4)
            q.setBrush(c)
            q.drawRect(QRectF(46 - 9.5 * sel, 33.5, 9.5 * sel, 7))
        if new:
            q.setPen(QPen(ACCENT, 3, Qt.SolidLine, Qt.RoundCap))
            q.drawLine(QPointF(37, 37), QPointF(37 + 5 * new, 37))
        if g1 and not 1950 < t < 2050:               # al final parpadea una vez
            if not g2:
                x, y = 30.5 + 15 * g1, 30.5
            else:
                x, y = (30 + 16 * g2 - 9.5 * sel if not gone else 36.5 + 8.5 * new), 37.5
            q.setPen(QPen(ACCENT, 2.4, Qt.SolidLine, Qt.RoundCap))
            for a1, b1 in (((x, y - 4.5), (x, y + 4.5)), ((x - 2.5, y - 4.5), (x + 2.5, y - 4.5)), ((x - 2.5, y + 4.5), (x + 2.5, y + 4.5))):
                q.drawLine(QPointF(*a1), QPointF(*b1))
        q.restore()
        q.resetTransform()
        # El nombre, debajo.
        q.translate(140, 140)
        q.scale(s, s)
        q.translate(-140, -140)
        q.setOpacity(part(t, 500, 900) * o)
        f = QFont(q.font())
        f.setPixelSize(30)
        f.setWeight(QFont.Bold)
        q.setFont(f)
        q.setPen(PAGE)
        q.drawText(QRectF(0, 214, 280, 44), Qt.AlignCenter, core.APP)
        q.end()
