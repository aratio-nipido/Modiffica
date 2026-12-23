"""Rellenar y firmar: marcas (✓ ✗ ●), la fecha, los campos de formulario y la firma (escrita, dibujada o de una imagen).

La firma es una imagen que se pone en la página, como hacen la mayoría de programas para «firmar» un PDF.
No es un certificado digital: no sirve para trámites que piden firma electrónica cualificada.
"""
import time
from PySide6.QtCore import QBuffer, QIODevice, QPointF, QRect, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontDatabase, QFontMetricsF, QImage, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                               QPushButton, QStackedWidget, QVBoxLayout, QWidget)
from . import core
from .idioma import tr
from .piezas import button, label, row

FOLDER = core.DATA / "firmas"
INK = [('Negro', "#111111"), ('Azul', "#1A3C8F")]          # el nombre se traduce al enseñarlo
# Letras de Windows que parecen escritas a mano (se usan las que haya).
HANDS = ["Segoe Script", "Ink Free", "Lucida Handwriting", "Segoe Print", "Brush Script MT", "Gabriola", "Mistral", "Freestyle Script"]


# ---------- imágenes ----------
def png(img):
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


def mark_image(kind, color="#111111", size=160):
    """Imagen de una marca para rellenar: «si» ✓, «no» ✗ o «punto» ●. Fondo transparente."""
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    c = QColor(color)
    s = size / 24
    if kind == "punto":
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawEllipse(QPointF(12 * s, 12 * s), 7 * s, 7 * s)
    else:
        pen = QPen(c, 3 * s, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        p.setPen(pen)
        path = QPainterPath()
        if kind == "si":
            path.moveTo(4 * s, 13 * s)
            path.lineTo(9.5 * s, 18.5 * s)
            path.lineTo(20 * s, 5.5 * s)
        else:
            path.moveTo(5 * s, 5 * s)
            path.lineTo(19 * s, 19 * s)
            path.moveTo(19 * s, 5 * s)
            path.lineTo(5 * s, 19 * s)
        p.drawPath(path)
    p.end()
    return img


def crop(img, pad=6):
    """Recorta el borde transparente que sobra alrededor de una imagen."""
    img = img.convertToFormat(QImage.Format_ARGB32)
    w, h = img.width(), img.height()
    data = memoryview(img.constBits()).cast("B")
    bpl = img.bytesPerLine()
    x0, y0, x1, y1 = w, h, -1, -1
    for y in range(h):
        row_ = data[y * bpl: y * bpl + w * 4]
        alphas = row_[3::4]
        if any(alphas):
            xs = [i for i, a in enumerate(alphas) if a]
            x0, x1 = min(x0, xs[0]), max(x1, xs[-1])
            y0 = min(y0, y)
            y1 = y
    if x1 < 0:
        return img
    r = QRect(x0, y0, x1 - x0 + 1, y1 - y0 + 1).adjusted(-pad, -pad, pad, pad).intersected(img.rect())
    return img.copy(r)


def clear_background(img, limit=215):
    """Hace transparente el fondo claro de una firma escaneada o fotografiada (el papel)."""
    if img.width() > 900:
        img = img.scaledToWidth(900, Qt.SmoothTransformation)
    img = img.convertToFormat(QImage.Format_ARGB32)
    w, h, bpl = img.width(), img.height(), img.bytesPerLine()
    buf = bytearray(memoryview(img.constBits()).cast("B")[:bpl * h])
    for y in range(h):
        base = y * bpl
        for x in range(base, base + w * 4, 4):
            b, g, r = buf[x], buf[x + 1], buf[x + 2]
            light = (r * 30 + g * 59 + b * 11) // 100
            if light >= limit:
                buf[x + 3] = 0
            elif light > limit - 60:                      # borde suave
                buf[x + 3] = buf[x + 3] * (limit - light) // 60
    out = QImage(bytes(buf), w, h, bpl, QImage.Format_ARGB32).copy()
    return out


def typed_image(text, family, color, px=110):
    """La firma escrita con una letra que parece a mano."""
    f = QFont(family)
    f.setPixelSize(px)
    if family not in HANDS:
        f.setItalic(True)
    fm = QFontMetricsF(f)
    w = int(fm.horizontalAdvance(text) + px)
    h = int(fm.height() + px * .6)
    img = QImage(max(1, w), max(1, h), QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(QPointF(px * .5, px * .3 + fm.ascent()), text)
    p.end()
    return crop(img)


def hands():
    """Letras para la firma escrita: las de mano que tenga el ordenador y, si no hay ninguna, una cursiva."""
    have = set(QFontDatabase.families())
    found = [f for f in HANDS if f in have]
    return found or ["Georgia" if "Georgia" in have else QFont().defaultFamily()]


# ---------- firmas guardadas ----------
def saved_path(kind):
    return FOLDER / ("iniciales.png" if kind == "iniciales" else "firma.png")


def saved(kind):
    """La firma o las iniciales guardadas (bytes PNG) o None."""
    try:
        return saved_path(kind).read_bytes()
    except OSError:
        return None


def save(kind, data):
    FOLDER.mkdir(parents=True, exist_ok=True)
    tmp = saved_path(kind).with_suffix(".tmp")
    tmp.write_bytes(data)
    tmp.replace(saved_path(kind))


def forget(kind):
    try:
        saved_path(kind).unlink()
    except OSError:
        pass


def today():
    return time.strftime("%d/%m/%Y")


# ---------- ventana para crear la firma ----------
class Pad(QWidget):
    """Recuadro blanco donde se firma con el ratón (o con el dedo o un lápiz en pantallas táctiles)."""
    changed = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("pad")
        self.setMinimumSize(520, 190)
        self.setCursor(Qt.CrossCursor)
        self.setAttribute(Qt.WA_StyledBackground)
        self.strokes, self.color = [], "#111111"

    def clear(self):
        self.strokes = []
        self.update()
        self.changed.emit()

    def empty(self):
        return not any(len(s) > 1 for s in self.strokes)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.strokes.append([e.position()])
            self.update()

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.LeftButton and self.strokes:
            self.strokes[-1].append(e.position())
            self.update()

    def mouseReleaseEvent(self, e):
        if self.strokes and len(self.strokes[-1]) == 1:        # un clic: un punto
            pt = self.strokes[-1][0]
            self.strokes[-1].append(pt + QPointF(.6, .6))
        self.update()
        self.changed.emit()

    def paths(self, scale=1.0):
        path = QPainterPath()
        for s in self.strokes:
            if len(s) < 2:
                continue
            path.moveTo(s[0] * scale)
            for a, b in zip(s[1:], s[2:]):                     # curvas suaves entre puntos
                path.quadTo(a * scale, (a + b) * (scale / 2))
            path.lineTo(s[-1] * scale)
        return path

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), Qt.white)
        p.setPen(QPen(QColor("#C9D1D3"), 1, Qt.DashLine))
        y = self.height() * .72
        p.drawLine(QPointF(24, y), QPointF(self.width() - 24, y))
        p.setPen(QPen(QColor(self.color), 2.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(self.paths())
        p.end()

    def image(self):
        k = 3                                            # más resolución que en pantalla
        img = QImage(self.width() * k, self.height() * k, QImage.Format_ARGB32)
        img.fill(Qt.transparent)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(self.color), 2.6 * k, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPath(self.paths(k))
        p.end()
        return crop(img, 8)


class SignatureDialog(QDialog):
    """Crear la firma o las iniciales: escribirlas, dibujarlas o elegir una imagen."""

    def __init__(self, win, kind="firma"):
        super().__init__(win)
        self.win, self.kind = win, kind
        title = tr('Crear tus iniciales') if kind == "iniciales" else tr('Crear tu firma')
        self.setWindowTitle(title)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 22, 24, 20)
        v.setSpacing(10)
        v.addWidget(label(title, "h1"))
        tabs = QHBoxLayout()
        tabs.setSpacing(0)
        self.tabs, group = [], QButtonGroup(self)
        for i, name in enumerate((tr('Escribir'), tr('Dibujar'), tr('Imagen'))):
            b = QPushButton(name)
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda *_, i=i: self.show_tab(i))
            group.addButton(b)
            tabs.addWidget(b)
            self.tabs.append(b)
        tabs.addStretch()
        v.addLayout(tabs)
        self.stack = QStackedWidget()
        v.addWidget(self.stack)

        # Escribir
        w = QWidget()
        wv = QVBoxLayout(w)
        wv.setContentsMargins(0, 6, 0, 0)
        self.name = QLineEdit()
        self.name.setPlaceholderText(tr('Tus iniciales') if kind == "iniciales" else tr('Tu nombre y apellidos'))
        self.name.textChanged.connect(self.refresh)
        self.hand = QComboBox()
        for f in hands():
            self.hand.addItem(f, f)
        self.hand.currentIndexChanged.connect(self.refresh)
        wv.addLayout(row(self.name, self.hand))
        self.typed = QLabel()
        self.typed.setObjectName("pad")
        self.typed.setAlignment(Qt.AlignCenter)
        self.typed.setMinimumSize(520, 150)
        wv.addWidget(self.typed)
        self.stack.addWidget(w)

        # Dibujar
        w = QWidget()
        wv = QVBoxLayout(w)
        wv.setContentsMargins(0, 6, 0, 0)
        self.pad = Pad()
        self.pad.changed.connect(self.refresh)
        wv.addWidget(self.pad)
        wv.addLayout(row(label(tr('Firma con el ratón sobre la línea.'), "dim"), None, button(tr('Borrar'), self.pad.clear)))
        self.stack.addWidget(w)

        # Imagen
        w = QWidget()
        wv = QVBoxLayout(w)
        wv.setContentsMargins(0, 6, 0, 0)
        self.picked = QLabel(tr('Elige una foto o un escaneo de tu firma sobre papel blanco.'))
        self.picked.setObjectName("pad")
        self.picked.setAlignment(Qt.AlignCenter)
        self.picked.setMinimumSize(520, 150)
        self.picked.setWordWrap(True)
        wv.addWidget(self.picked)
        self.no_bg = QCheckBox(tr('Quitar el fondo blanco del papel'))
        self.no_bg.setChecked(True)
        self.no_bg.toggled.connect(self.refresh)
        wv.addLayout(row(button(tr('Elegir imagen…'), self.pick), self.no_bg, None))
        self.stack.addWidget(w)
        self.raw = None

        self.ink = QComboBox()
        for name, color in ((tr(n), c) for n, c in INK):
            self.ink.addItem(name, color)
        self.ink.currentIndexChanged.connect(self.recolor)
        self.keep = QCheckBox(tr('Guardarla para la próxima vez'))
        self.keep.setChecked(True)
        v.addLayout(row(label(tr('Color')), self.ink, None, self.keep))
        v.addWidget(label(tr('Se pone como una imagen en la página. No es un certificado digital.'), "dim", True))
        self.ok = button(tr('Aceptar'), self.accept, True)
        v.addLayout(row(None, button(tr('Cancelar'), self.reject), self.ok))
        self.show_tab(0)

    def show_tab(self, i):
        self.tabs[i].setChecked(True)
        self.stack.setCurrentIndex(i)
        if i == 0:
            self.name.setFocus()
        self.refresh()

    def recolor(self):
        self.pad.color = self.ink.currentData()
        self.pad.update()
        self.refresh()

    def pick(self):
        exts = " ".join(f"*.{e}" for e in ("png", "jpg", "jpeg", "bmp", "gif", "webp", "tif", "tiff"))
        path, _f = QFileDialog.getOpenFileName(self, tr('Elegir imagen…'), self.win.s.folder(), tr('Imágenes') + f" ({exts})")
        if path:
            img = QImage(path)
            if img.isNull():
                self.picked.setText(tr('No se pudo abrir esa imagen.'))
                self.raw = None
            else:
                self.raw = img
            self.refresh()

    def image(self):
        """La firma tal como quedará (QImage con fondo transparente) o None si aún no hay nada."""
        i = self.stack.currentIndex()
        if i == 0:
            text = self.name.text().strip()
            return typed_image(text, self.hand.currentData(), self.ink.currentData()) if text else None
        if i == 1:
            return None if self.pad.empty() else self.pad.image()
        if self.raw is None:
            return None
        return crop(clear_background(self.raw)) if self.no_bg.isChecked() else self.raw

    def refresh(self, *_):
        img = self.image()
        self.ok.setEnabled(img is not None and not img.isNull())
        i = self.stack.currentIndex()
        if i == 0:
            self.typed.setPixmap(self.fit(img, self.typed.size()) if img else QPixmap())
        elif i == 2 and img is not None:
            self.picked.setPixmap(self.fit(img, self.picked.size()))

    @staticmethod
    def fit(img, size):
        pix = QPixmap.fromImage(img)
        box = QSize(max(40, size.width() - 30), max(30, size.height() - 30))
        if pix.width() > box.width() or pix.height() > box.height():
            pix = pix.scaled(box, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        return pix

    def result(self):
        """(bytes PNG, ancho, alto) de la firma; la guarda si se ha pedido."""
        img = self.image()
        data = png(img)
        if self.keep.isChecked():
            save(self.kind, data)
        return data, img.width(), img.height()
