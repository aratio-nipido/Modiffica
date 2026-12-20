"""Ventana «Marca de agua», como la de Acrobat: un texto grande, transparente e inclinado en el centro de las páginas,
con vista previa de la página actual."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QColorDialog, QComboBox, QDialog, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QRadioButton, QSpinBox, QToolButton, QVBoxLayout)
from . import core
from .idioma import tr, trf
from .piezas import button, label, row

PREVIEW = 300


def default_wm():
    return dict(text=tr('CONFIDENCIAL'), font="Arial", size=72.0, color="#808080", bold=True, opacity=.3, angle=45)


class WatermarkDialog(QDialog):
    def __init__(self, win, wm=None):
        super().__init__(win)
        self.win, self.doc = win, win.doc
        self.key = win.canvas.current_key()
        wm = wm or default_wm()
        self.color = wm["color"]
        self.setWindowTitle(tr('Marca de agua'))
        outer = QHBoxLayout(self)
        outer.setContentsMargins(24, 22, 24, 20)
        outer.setSpacing(22)
        v = QVBoxLayout()
        v.setSpacing(10)
        outer.addLayout(v, 1)
        v.addWidget(label(tr('Marca de agua'), "h1"))

        self.text = QLineEdit(wm["text"])
        self.text.setMinimumWidth(320)
        self.text.setPlaceholderText(tr('Escribe el texto de la marca'))
        self.font = QComboBox()
        for fam in core.FONTS:
            self.font.addItem(fam, fam)
            self.font.setItemData(self.font.count() - 1, QFont(fam), Qt.FontRole)
        self.font.setCurrentIndex(max(0, self.font.findData(wm["font"])))
        self.size = QSpinBox(minimum=8, maximum=300, suffix=" pt", value=round(wm["size"]))
        self.bold = QToolButton(text=tr('N'), checkable=True, toolTip=tr('Negrita'), checked=wm.get("bold", False))
        f = self.bold.font()
        f.setBold(True)
        self.bold.setFont(f)
        self.swatch = QToolButton(toolTip=tr('Color del texto'))
        self.swatch.setObjectName("swatch")
        self.swatch.clicked.connect(self.pick_color)
        self.opacity = QSpinBox(minimum=5, maximum=100, singleStep=5, suffix=" %", value=round(wm["opacity"] * 100))
        self.angle = QComboBox()
        for text, a in ((tr('Diagonal hacia arriba'), 45), (tr('Horizontal'), 0), (tr('Diagonal hacia abajo'), -45), (tr('Vertical'), 90)):
            self.angle.addItem(text, a)
        self.angle.setCurrentIndex(max(0, self.angle.findData(wm["angle"])))

        g = QGridLayout()
        g.setHorizontalSpacing(10)
        g.setVerticalSpacing(10)
        g.addWidget(label(tr('Texto')), 0, 0)
        g.addWidget(self.text, 0, 1)
        g.addWidget(label(tr('Fuente')), 1, 0)
        g.addLayout(row(self.font, self.size, self.bold, self.swatch, None), 1, 1)
        g.addWidget(label(tr('Opacidad')), 2, 0)
        g.addLayout(row(self.opacity, label(tr('(menos es más transparente)'), "dim"), None), 2, 1)
        g.addWidget(label(tr('Inclinación')), 3, 0)
        g.addLayout(row(self.angle, None), 3, 1)
        g.setColumnStretch(1, 1)
        v.addLayout(g)

        n = len(self.doc.pages)
        self.all = QRadioButton(tr('Todas las páginas'), checked=True)
        self.some = QRadioButton(tr('Desde la página'))
        grp = QButtonGroup(self)
        grp.addButton(self.all)
        grp.addButton(self.some)
        self.first = QSpinBox(minimum=1, maximum=n, value=1)
        self.last = QSpinBox(minimum=1, maximum=n, value=n)
        for w in (self.first, self.last):
            w.valueChanged.connect(lambda *_: (self.some.setChecked(True), self.later()))
        self.all.toggled.connect(self.later)
        v.addLayout(row(self.all, self.some, self.first, label(tr('hasta')), self.last, None))
        v.addWidget(label(tr('Se pone encima de lo que ya hay en la página y queda fija en el PDF. Ctrl+Z la quita.'), "dim", True))
        v.addStretch()
        self.ok = button(tr('Aplicar'), self.accept, True)
        v.addLayout(row(None, button(tr('Cancelar'), self.reject), self.ok))

        pv = QVBoxLayout()
        pv.addWidget(label(tr('Vista previa'), "h3"))
        self.preview = QLabel()
        self.preview.setObjectName("preview")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumSize(round(PREVIEW * .75), PREVIEW)
        pv.addWidget(self.preview)
        self.where = label("", "dim")
        self.where.setAlignment(Qt.AlignCenter)
        pv.addWidget(self.where)
        pv.addStretch()
        outer.addLayout(pv)

        self.timer = QTimer(self, singleShot=True, interval=150, timeout=self.update_preview)
        self.text.textChanged.connect(self.later)
        self.font.currentIndexChanged.connect(self.later)
        self.angle.currentIndexChanged.connect(self.later)
        for w in (self.size, self.opacity):
            w.valueChanged.connect(self.later)
        self.bold.toggled.connect(self.later)
        self.update_swatch()
        self.update_preview()

    def pick_color(self):
        c = QColorDialog.getColor(QColor(self.color), self, tr('Color del texto'))
        if c.isValid():
            self.color = c.name()
            self.update_swatch()
            self.later()

    def update_swatch(self):
        self.swatch.setStyleSheet(f"background: {self.color};")

    def later(self, *_):
        self.timer.start()

    def value(self):
        n = len(self.doc.pages)
        first, last = (self.first.value(), self.last.value()) if self.some.isChecked() else (1, n)
        return dict(text=self.text.text(), font=self.font.currentData(), size=float(self.size.value()), color=self.color,
                    bold=self.bold.isChecked(), opacity=self.opacity.value() / 100, angle=self.angle.currentData(),
                    first=first, last=last)

    def update_preview(self):
        self.ok.setEnabled(bool(self.text.text().strip()))
        if self.key is None:
            return
        wm = self.value()
        if not wm["first"] <= self.doc.index(self.key) + 1 <= wm["last"]:
            wm = dict(wm, text="")                       # esta página queda fuera: se ve sin marca
        w, h = self.doc.size(self.key)
        scale = min(PREVIEW / max(1, h), PREVIEW / max(1, w))
        pm = QPixmap.fromImage(self.doc.preview_watermark(self.key, wm, scale * self.devicePixelRatioF()))
        pm.setDevicePixelRatio(self.devicePixelRatioF())
        self.preview.setPixmap(pm)
        self.where.setText(trf('Página {0} de {1}', self.doc.index(self.key) + 1, len(self.doc.pages)))
