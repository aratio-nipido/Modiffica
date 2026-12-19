"""Piezas pequeñas de interfaz compartidas (las mismas que en Atrapa)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QLayout, QPushButton


def fmt_size(n):
    n = float(n or 0)
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit in ("B", "KB") else f"{n:.1f} {unit}"
        n /= 1024


def label(text="", name=None, wrap=False):
    l = QLabel(text)
    l.setTextFormat(Qt.PlainText)      # nombres de archivo y textos de fuera: nunca como HTML
    l.setWordWrap(wrap)
    if name:
        l.setObjectName(name)
    return l


def button(text, slot, main=False, tip=None):
    b = QPushButton(text)
    b.clicked.connect(lambda *_: slot())
    b.setCursor(Qt.PointingHandCursor)
    if main:
        b.setObjectName("main")
    if tip:
        b.setToolTip(tip)
    return b


def combo(options, value=None):
    c = QComboBox()
    for text, data in options:
        c.addItem(text, data)
    if value is not None:
        c.setCurrentIndex(max(0, c.findData(value)))
    return c


def row(*items, margins=(0, 0, 0, 0)):
    h = QHBoxLayout()
    h.setContentsMargins(*margins)
    h.setSpacing(8)
    for i in items:
        if i is None:
            h.addStretch()
        elif isinstance(i, QLayout):
            h.addLayout(i)
        else:
            h.addWidget(i)
    return h
