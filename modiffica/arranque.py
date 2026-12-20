"""Animación corta del logo al arrancar (≈1,4 s). Sale encima de la ventana mientras esta se termina de preparar:
no retrasa el arranque, y un clic la quita al momento."""
from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt, QVariantAnimation
from PySide6.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget
from . import core

BG, PAGE, BACK, LINES, ACCENT = (QColor(c) for c in ("#12352F", "#EEF2F0", "#2B5A52", "#9AA9A5", "#E9A23B"))
TOTAL = 1400          # ms
OUT = 1100            # a partir de aquí se desvanece


def part(t, a, b):
    """Avance de 0 a 1 de un tramo [a, b] de la animación (en ms), con salida suave."""
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return 1 - (1 - x) ** 3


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
        # Las dos líneas de texto se escriben de izquierda a derecha.
        q.setPen(QPen(LINES, 3, Qt.SolidLine, Qt.RoundCap))
        for y, w, a0 in ((30, 15, 650), (37, 8, 760)):
            g = part(t, a0, a0 + 220)
            if g:
                q.drawLine(QPointF(28, y), QPointF(28 + w * g, y))
        # El cursor aparece, parpadea una vez y se queda.
        if t > 900 and not 1020 < t < 1100:
            q.setPen(QPen(ACCENT, 2.4, Qt.SolidLine, Qt.RoundCap))
            for a1, b1 in (((40, 33), (40, 42)), ((37.5, 33), (42.5, 33)), ((37.5, 42), (42.5, 42))):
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
