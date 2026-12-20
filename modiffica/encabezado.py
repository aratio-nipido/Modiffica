"""Ventana «Encabezado y pie de página», como la de Acrobat: seis huecos (izquierda, centro y derecha,
arriba y abajo), fuente, márgenes, páginas y una vista previa de la página actual."""
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPixmap
from PySide6.QtWidgets import (QButtonGroup, QColorDialog, QComboBox, QDialog, QDoubleSpinBox, QGridLayout, QLabel,
                               QLineEdit, QRadioButton, QSpinBox, QToolButton, QVBoxLayout, QHBoxLayout)
from . import core, documento as D
from .idioma import tr, trf
from .piezas import button, label, row

MM = 72 / 25.4             # puntos por milímetro
PREVIEW = 300              # alto de la vista previa, en píxeles


def default_hf():
    return dict(font="Arial", size=10.0, color="#000000", bold=False, top=12 * MM, bottom=12 * MM, side=18 * MM,
                texts={k: "" for k in D.HF_SLOTS})


class HeaderFooterDialog(QDialog):
    def __init__(self, win, hf=None):
        super().__init__(win)
        self.win, self.doc = win, win.doc
        self.key = win.canvas.current_key()
        hf = hf or default_hf()
        self.color = hf["color"]
        self.setWindowTitle(tr('Encabezado y pie de página'))
        outer = QHBoxLayout(self)
        outer.setContentsMargins(24, 22, 24, 20)
        outer.setSpacing(22)
        v = QVBoxLayout()
        v.setSpacing(10)
        outer.addLayout(v, 1)
        v.addWidget(label(tr('Encabezado y pie de página'), "h1"))

        # Fuente
        self.font = QComboBox()
        for fam in core.FONTS:
            self.font.addItem(fam, fam)
            self.font.setItemData(self.font.count() - 1, QFont(fam), Qt.FontRole)
        self.font.setCurrentIndex(max(0, self.font.findData(hf["font"])))
        self.size = QSpinBox(minimum=4, maximum=72, suffix=" pt", value=round(hf["size"]))
        self.bold = QToolButton(text=tr('N'), checkable=True, toolTip=tr('Negrita'), checked=hf.get("bold", False))
        f = self.bold.font()
        f.setBold(True)
        self.bold.setFont(f)
        self.swatch = QToolButton(toolTip=tr('Color del texto'))
        self.swatch.setObjectName("swatch")
        self.swatch.clicked.connect(self.pick_color)
        v.addLayout(row(label(tr('Fuente')), self.font, self.size, self.bold, self.swatch, None))

        # Los seis huecos
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        g.setVerticalSpacing(6)
        for c, name in enumerate((tr('Izquierda'), tr('Centro'), tr('Derecha'))):
            g.addWidget(label(name, "dim"), 0, c + 1)
        self.fields = {}
        for r, (pre, name) in enumerate((("h", tr('Encabezado')), ("f", tr('Pie de página')))):
            g.addWidget(label(name, "h3"), r + 1, 0)
            for c, side in enumerate("lcr"):
                e = QLineEdit(hf["texts"].get(pre + side, ""))
                e.setMinimumWidth(180)
                e.setAccessibleName(f"{name} {side}")
                e.textChanged.connect(self.later)
                e.installEventFilter(self)
                g.addWidget(e, r + 1, c + 1)
                self.fields[pre + side] = e
        self.last_field = self.fields["fc"]
        v.addLayout(g)
        v.addLayout(row(button(tr('Insertar número de página'), lambda: self.insert(tr('[página]'))),
                        button(tr('Insertar total de páginas'), lambda: self.insert("[total]")),
                        button(tr('Insertar fecha'), lambda: self.insert(tr('[fecha]'))), None))
        v.addWidget(label(trf('Ejemplo: «Página {0} de {1}» pone «Página 3 de 10».', tr('[página]'), "[total]"), "dim", True))

        # Márgenes
        def mm(value):
            s = QDoubleSpinBox(minimum=0, maximum=100, decimals=0, suffix=" mm", value=round(value / MM))
            s.valueChanged.connect(self.later)
            return s
        self.top, self.bottom, self.side = mm(hf["top"]), mm(hf["bottom"]), mm(hf["side"])
        v.addLayout(row(label(tr('Márgenes:')), label(tr('arriba')), self.top, label(tr('abajo')), self.bottom,
                        label(tr('lados')), self.side, None))

        # Páginas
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
        v.addWidget(label(tr('Se escribe en las páginas como texto fijo. Si luego cambias el orden o borras páginas, '
                             'los números no cambian: ponlo al final. Ctrl+Z lo quita.'), "dim", True))
        v.addStretch()
        self.ok = button(tr('Aplicar'), self.accept, True)
        v.addLayout(row(None, button(tr('Cancelar'), self.reject), self.ok))

        # Vista previa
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
        self.font.currentIndexChanged.connect(self.later)
        self.size.valueChanged.connect(self.later)
        self.bold.toggled.connect(self.later)
        self.update_swatch()
        self.update_preview()

    def eventFilter(self, obj, ev):
        if ev.type() == ev.Type.FocusIn and obj in self.fields.values():
            self.last_field = obj               # los botones «Insertar…» escriben en el último hueco usado
        return False

    def insert(self, mark):
        self.last_field.insert(mark)
        self.last_field.setFocus()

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
        return dict(font=self.font.currentData(), size=float(self.size.value()), color=self.color, bold=self.bold.isChecked(),
                    top=self.top.value() * MM, bottom=self.bottom.value() * MM, side=self.side.value() * MM,
                    texts={k: e.text() for k, e in self.fields.items()}, first=first, last=last)

    def update_preview(self):
        if self.key is None:
            return
        hf = self.value()
        if not hf["first"] <= self.doc.index(self.key) + 1 <= hf["last"]:
            hf = dict(hf, texts={})                    # esta página queda fuera: se ve sin nada
        w, h = self.doc.size(self.key)
        scale = min(PREVIEW / max(1, h), PREVIEW / max(1, w))
        img = self.doc.preview_header_footer(self.key, hf, scale * self.devicePixelRatioF())
        pm = QPixmap.fromImage(img)
        pm.setDevicePixelRatio(self.devicePixelRatioF())
        self.preview.setPixmap(pm)
        self.where.setText(trf('Página {0} de {1}', self.doc.index(self.key) + 1, len(self.doc.pages)))
        self.ok.setEnabled(any(e.text().strip() for e in self.fields.values()))
