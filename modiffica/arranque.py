"""Animación corta del logo al arrancar (≈2,5 s): el cursor escribe en la hoja y luego cambia lo escrito.
Sale solo la primera vez que se usa Modiffica, antes de que se abra la ventana, y un clic se la salta."""
from PySide6.QtCore import QEasingCurve, QEventLoop, QPointF, QRectF, Qt, QTimer, QVariantAnimation, Signal
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QApplication, QWidget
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
    """Sale antes que la ventana. Al llegar al final se queda quieta y avisa con «ready»; mientras tanto se prepara
    la ventana y, cuando ya se ve, finish() hace el desvanecido encima de ella."""
    ready = Signal()

    def __init__(self, parent=None):
        super().__init__(parent, Qt.SplashScreen | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setAttribute(Qt.WA_ShowWithoutActivating)       # el teclado es para la ventana de Modiffica
        self.setFixedSize(280, 280)
        self.t, self.held = 0.0, False
        # Dos tramos: la animación hasta quedarse quieta, y el desvanecido cuando ya se ve la ventana.
        self.anim = QVariantAnimation(self, startValue=0.0, endValue=float(OUT), duration=OUT)
        self.fade = QVariantAnimation(self, startValue=float(OUT), endValue=float(TOTAL), duration=TOTAL - OUT)
        for an in (self.anim, self.fade):
            an.setEasingCurve(QEasingCurve.Linear)
            an.valueChanged.connect(self.step)
        self.anim.finished.connect(self.hold)
        self.fade.finished.connect(self.close)

    def start(self):
        """Se centra en la pantalla y empieza a moverse."""
        self.move(self.screen().availableGeometry().center() - self.rect().center())
        self.show()
        self.raise_()
        self.anim.start()

    def hold(self):
        if not self.held:
            self.held = True
            self.step(float(OUT))
            self.ready.emit()

    def finish(self):
        """La ventana ya está abierta: el logo se desvanece."""
        self.anim.stop()
        self.held = True
        self.fade.start()

    def step(self, t):
        self.t = t
        self.update()

    def mousePressEvent(self, _e):
        """Un clic se salta la animación."""
        if not self.held:
            self.anim.stop()
            self.hold()


    def paintEvent(self, _e):
        q = QPainter(self)
        self.draw(q)
        q.end()

    def frame(self):
        """El fotograma actual como imagen (para las pruebas y las capturas)."""
        img = QImage(self.size(), QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        q = QPainter(img)
        self.draw(q)
        q.end()
        return img

    def draw(self, q):
        t = self.t
        o = 1 - part(t, OUT, TOTAL) if t > OUT else 1.0     # desvanecido final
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


def toca(s):
    """True solo la primera vez que se abre Modiffica: «version_vista» se guarda al abrir la ventana y ya no se borra
    (ni al actualizar ni con «Restablecer preferencias»)."""
    return not s["version_vista"]


def start():
    """Saca el logo y empieza a moverse, sin esperar: mientras tanto se puede ir preparando la ventana.
    Devuelve la ventanita, o None si no se ha podido mostrar."""
    try:
        sp = Splash()
        sp.start()
        for _ in range(3):                                   # que el primer dibujo salga ya en pantalla
            QApplication.processEvents()
        return sp
    except Exception:                                        # la animación nunca debe impedir que se abra el programa
        return None


def wait(sp):
    """Espera a que la animación llegue al final (o a que se la salten con un clic). Sigue a la vista hasta finish()."""
    if sp is None:
        return None
    try:
        if not sp.held:
            loop = QEventLoop()
            sp.ready.connect(loop.quit)
            QTimer.singleShot(TOTAL + 2000, loop.quit)       # por si acaso: nunca se queda esperando
            loop.exec()
        return sp
    except Exception:
        return None


def play():
    """Muestra la animación y espera a que llegue al final. Devuelve la ventanita (o None)."""
    return wait(start())
