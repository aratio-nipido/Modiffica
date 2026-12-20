"""Agregar un sello: «APROBADO», «PAGADO», «RECIBIDO»… con la fecha y el nombre si se quiere,
un sello con tu propio texto o una imagen tuya (el sello de la empresa escaneado, por ejemplo).

El sello se pone como una imagen con un clic, igual que la firma: luego se puede mover, cambiar de tamaño o borrar.
"""
import hashlib, time
from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QIcon, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QDialog, QFileDialog, QGridLayout, QLineEdit, QMenu,
                               QToolButton, QVBoxLayout)
from . import core
from .idioma import tr
from .piezas import button, label, row
from .relleno import clear_background, crop, png

FOLDER = core.DATA / "sellos"
GREEN, BLUE, RED, GREY = "#1E8A4C", "#2259C4", "#C62D2D", "#5E6B6E"


def stock():
    """Los sellos de siempre: (texto, color)."""
    return [(tr('APROBADO'), GREEN), (tr('PAGADO'), GREEN), (tr('RECIBIDO'), BLUE), (tr('REVISADO'), BLUE),
            (tr('FINAL'), BLUE), (tr('CONFIDENCIAL'), RED), (tr('URGENTE'), RED), (tr('ANULADO'), RED),
            (tr('BORRADOR'), GREY), (tr('COPIA'), GREY)]


def stamp_image(text, color, lines=(), scale=4):
    """Dibuja un sello: marco redondeado doble y el texto en mayúsculas; debajo, más pequeño, la fecha o el nombre."""
    big = QFont("Arial")
    big.setBold(True)
    big.setPixelSize(26 * scale)
    big.setLetterSpacing(QFont.PercentageSpacing, 106)
    small = QFont("Arial")
    small.setBold(True)
    small.setPixelSize(11 * scale)
    fb, fs = QFontMetricsF(big), QFontMetricsF(small)
    lines = [ln for ln in lines if ln]
    text = text.upper()
    pad = 14 * scale
    w = max([fb.horizontalAdvance(text)] + [fs.horizontalAdvance(ln) for ln in lines]) + pad * 2
    h = fb.height() + sum(fs.height() + 2 * scale for _ in lines) + pad * 1.3
    img = QImage(int(w + 4 * scale), int(h + 4 * scale), QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    c = QColor(color)
    box = QRectF(2 * scale, 2 * scale, w, h)
    fill = QColor(c)
    fill.setAlpha(22)
    p.setPen(QPen(c, 3 * scale))
    p.setBrush(fill)
    p.drawRoundedRect(box, 9 * scale, 9 * scale)
    p.setPen(QPen(c, 1 * scale))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(box.adjusted(5 * scale, 5 * scale, -5 * scale, -5 * scale), 6 * scale, 6 * scale)
    p.setPen(c)
    p.setFont(big)
    y = box.top() + pad * .65
    p.drawText(QRectF(box.left(), y, box.width(), fb.height()), Qt.AlignHCenter | Qt.AlignVCenter, text)
    y += fb.height()
    p.setFont(small)
    for ln in lines:
        p.drawText(QRectF(box.left(), y, box.width(), fs.height()), Qt.AlignHCenter | Qt.AlignVCenter, ln)
        y += fs.height() + 2 * scale
    p.end()
    return img


def my_stamps():
    """Sellos propios (imágenes) guardados, del más nuevo al más viejo."""
    try:
        return sorted(FOLDER.glob("*.png"), key=lambda f: f.stat().st_mtime, reverse=True)
    except OSError:
        return []


def keep_stamp(data):
    FOLDER.mkdir(parents=True, exist_ok=True)
    path = FOLDER / (hashlib.sha1(data).hexdigest()[:12] + ".png")
    path.write_bytes(data)
    return path


class StampDialog(QDialog):
    """Elegir el sello: uno de los de siempre, uno con tu texto o una imagen tuya."""

    def __init__(self, win):
        super().__init__(win)
        self.win, self.s = win, win.s
        self.setWindowTitle(tr('Agregar un sello'))
        self.choice = None                       # ("texto", texto, color) o ("imagen", ruta)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 22, 24, 20)
        v.setSpacing(10)
        v.addWidget(label(tr('Agregar un sello'), "h1"))
        v.addWidget(label(tr('Elige uno y haz clic en la página donde ponerlo. Luego lo puedes mover o cambiar de tamaño.'), "dim", True))
        self.date = QCheckBox(tr('Con la fecha de hoy'))
        self.date.setChecked(self.s["sello_fecha"])
        self.name = QLineEdit(self.s["sello_nombre"])
        self.name.setPlaceholderText(tr('Nombre (opcional), p. ej. «Ana López»'))
        self.date.toggled.connect(self.redraw)
        self.name.textChanged.connect(self.redraw)
        v.addLayout(row(self.date, self.name))
        self.grid = QGridLayout()
        self.grid.setSpacing(8)
        v.addLayout(self.grid)
        self.group = QButtonGroup(self)
        self.buttons = []
        for i, (text, color) in enumerate(stock()):
            b = self.tile(("texto", text, color))
            self.grid.addWidget(b, i // 5, i % 5)
        v.addSpacing(6)
        v.addWidget(label(tr('Tu propio sello'), "h3"))
        self.custom = QLineEdit()
        self.custom.setPlaceholderText(tr('Escribe el texto, p. ej. «ENTREGADO»'))
        self.custom.setMaxLength(30)
        self.color = QComboBox()
        for name, c in ((tr('Rojo'), RED), (tr('Verde'), GREEN), (tr('Azul'), BLUE), (tr('Gris'), GREY)):
            self.color.addItem(name, c)
        self.custom.textChanged.connect(self.pick_custom)
        self.color.currentIndexChanged.connect(self.pick_custom)
        v.addLayout(row(self.custom, self.color))
        self.mine = QGridLayout()
        self.mine.setSpacing(8)
        v.addLayout(self.mine)
        v.addLayout(row(button(tr('Usar una imagen…'), self.pick_image, tip=tr('Por ejemplo, el sello de tu empresa escaneado. Se guarda para la próxima vez.')), None))
        self.ok = button(tr('Poner el sello'), self.accept, True)
        v.addLayout(row(None, button(tr('Cancelar'), self.reject), self.ok))
        self.fill_mine()
        self.buttons[0].setChecked(True)
        self.choice = self.buttons[0].choice
        self.redraw()

    def lines(self):
        out = []
        if self.date.isChecked():
            out.append(time.strftime("%d/%m/%Y"))
        if self.name.text().strip():
            out.append(self.name.text().strip())
        return out

    def tile(self, choice):
        b = QToolButton()
        b.setObjectName("stamptile")
        b.setCheckable(True)
        b.setCursor(Qt.PointingHandCursor)
        b.setIconSize(QSize(132, 56))
        b.setFixedSize(150, 72)
        b.choice = choice
        b.clicked.connect(lambda *_, b=b: self.chosen(b))
        b.setContextMenuPolicy(Qt.CustomContextMenu)
        if choice[0] == "imagen":
            b.customContextMenuRequested.connect(lambda _p, b=b: self.mine_menu(b))
            b.setToolTip(tr('Clic derecho para quitarlo de la lista'))
        else:
            b.setToolTip(choice[1])
        self.group.addButton(b)
        self.buttons.append(b)
        return b

    def chosen(self, b):
        self.choice = b.choice
        self.ok.setEnabled(True)

    def pick_custom(self, *_):
        text = self.custom.text().strip()
        if text:
            self.group.setExclusive(False)
            for b in self.buttons:
                b.setChecked(False)
            self.group.setExclusive(True)
            self.choice = ("texto", text, self.color.currentData())
        self.ok.setEnabled(bool(text) or any(b.isChecked() for b in self.buttons))

    def redraw(self, *_):
        lines = self.lines()
        for b in self.buttons:
            if b.choice[0] == "texto":
                b.setIcon(QIcon(QPixmap.fromImage(stamp_image(b.choice[1], b.choice[2], lines, 2))))

    def fill_mine(self):
        for b in [b for b in self.buttons if b.choice[0] == "imagen"]:
            self.group.removeButton(b)
            self.buttons.remove(b)
            b.deleteLater()
        for i, path in enumerate(my_stamps()[:10]):
            b = self.tile(("imagen", path))
            b.setIcon(QIcon(QPixmap(str(path))))
            self.mine.addWidget(b, i // 5, i % 5)

    def mine_menu(self, b):
        m = QMenu(self)
        m.addAction(tr('Quitar de mis sellos'), lambda: (b.choice[1].unlink(missing_ok=True), self.fill_mine()))
        m.exec(b.mapToGlobal(b.rect().center()))

    def pick_image(self):
        exts = " ".join(f"*.{e}" for e in ("png", "jpg", "jpeg", "bmp", "gif", "webp", "tif", "tiff"))
        path, _f = QFileDialog.getOpenFileName(self, tr('Usar una imagen…'), self.s.folder(), tr('Imágenes') + f" ({exts})")
        if not path:
            return
        img = QImage(path)
        if img.isNull():
            return
        if not img.hasAlphaChannel():                     # escaneado sobre papel: fuera el fondo blanco
            img = crop(clear_background(img))
        saved = keep_stamp(png(img))
        self.fill_mine()
        for b in self.buttons:
            if b.choice == ("imagen", saved):
                b.setChecked(True)
                self.chosen(b)

    def result(self):
        """(bytes PNG, ancho en puntos, alto en puntos). Recuerda la fecha y el nombre para la próxima vez."""
        self.s.put("sello_fecha", self.date.isChecked())
        self.s.put("sello_nombre", self.name.text().strip())
        if self.choice[0] == "imagen":
            img = QImage(str(self.choice[1]))
            width = 120.0
        else:
            img = stamp_image(self.choice[1], self.choice[2], self.lines())
            width = max(90.0, min(220.0, img.width() / 4 * .75))
        return png(img), width, width * img.height() / max(1, img.width())
