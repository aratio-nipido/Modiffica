"""Aviso «Más programas de Adam»: una ventana pequeña, en el centro, que cuenta que Modiffica lo hace Adam
y enseña sus otros programas (logo, una línea de lo que hacen y un enlace).

Sale la primera vez que se abre Modiffica (tras instalarlo o tras actualizar a una versión que lo trae)
y después una vez cada HORAS horas de uso, siempre al abrir y cuando ya ha terminado la animación del logo.
Se puede quitar con «No volver a mostrar» o en Preferencias → Acerca de.
"""
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QCheckBox, QDialog, QFrame, QHBoxLayout, QLabel, QLayout, QVBoxLayout
from . import core, style
from .idioma import tr, trf
from .piezas import button, label, row

HORAS = 20            # horas de uso (con Modiffica abierto) entre un aviso y el siguiente
PASO = 5 * 60         # cada cuánto se suma el tiempo de uso, en segundos

# Para añadir otro programa: una entrada más aquí (y su descripción en ingles.py).
ATRAPA_LOGO = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="15" fill="#12352F"/>'
               '<path d="M32 11v25M21 26l11 11 11-11" fill="none" stroke="#E9A23B" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/>'
               '<path d="M11 33c2 13 10 20 21 20s19-7 21-20" fill="none" stroke="#EEF2F0" stroke-width="6" stroke-linecap="round"/></svg>')
PROGRAMAS = [
    dict(nombre="Atrapa", logo=ATRAPA_LOGO, url="https://github.com/aratio-nipido/Atrapa",
         texto='Descarga vídeos y música de Internet, convierte y recorta tus archivos. Gratis y sin anuncios.'),
]


def toca(s):
    """¿Hay que enseñar el aviso al abrir?"""
    if not s["familia"]:
        return False
    return not s["familia_visto"] or s["familia_uso"] >= HORAS * 3600


def contar_uso(win):
    """Suma el tiempo que Modiffica está abierto (de PASO en PASO, para no escribir el archivo de ajustes a cada rato)."""
    t = QTimer(win)
    t.setInterval(PASO * 1000)
    t.timeout.connect(lambda: win.s.put("familia_uso", min(win.s["familia_uso"] + PASO, 10 ** 7)))
    t.start()
    return t


def tarjeta(p):
    """Logo, nombre, una línea de lo que hace y el enlace de un programa."""
    card = QFrame()
    card.setObjectName("card")
    h = QHBoxLayout(card)
    h.setContentsMargins(12, 10, 12, 10)
    h.setSpacing(12)
    logo = QLabel()
    logo.setPixmap(style.pix(p["logo"], 44))
    logo.setFixedSize(44, 44)
    h.addWidget(logo, 0, Qt.AlignTop)
    v = QVBoxLayout()
    v.setSpacing(2)
    v.addWidget(label(p["nombre"], "h3"))
    desc = label(tr(p["texto"]), "dim", True)
    desc.setFixedWidth(250)         # ancho fijo: así la ventana calcula bien el alto del texto partido
    v.addWidget(desc)
    h.addLayout(v, 1)
    b = button(trf('Ver {0}', p["nombre"]), lambda: QDesktopServices.openUrl(QUrl(p["url"])), tip=p["url"])
    h.addWidget(b, 0, Qt.AlignVCenter)
    return card


class Aviso(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(trf('Más programas de {0}', core.DEVELOPER))
        v = QVBoxLayout(self)
        v.setSizeConstraint(QLayout.SetFixedSize)
        v.setContentsMargins(22, 20, 22, 16)
        v.setSpacing(10)
        v.addWidget(label(trf('{0} lo hace {1}', core.APP, core.DEVELOPER), "h2"))
        v.addWidget(label(trf('{0} tiene más programas gratis, por si te interesan:', core.DEVELOPER), "dim"))
        for p in PROGRAMAS:
            v.addWidget(tarjeta(p))
        v.addSpacing(4)
        self.nunca = QCheckBox(tr('No volver a mostrar'))
        v.addLayout(row(self.nunca, None, button(tr('Cerrar'), self.accept, True)))

    def done(self, r):
        if self.nunca.isChecked():
            self.win.s.put("familia", False)
        super().done(r)


def mostrar(win):
    """Enseña el aviso si toca y apunta que se ha visto. Devuelve la ventana (o None)."""
    if not toca(win.s) or not win.isVisible() or otra_ventana(win):
        return None
    win.s.put("familia_visto", True)
    win.s.put("familia_uso", 0)
    dlg = Aviso(win)
    dlg.show()                    # no bloquea: se puede seguir usando Modiffica
    dlg.raise_()
    return dlg


def otra_ventana(win):
    """Si ya hay otra ventana encima (p. ej. guardar), el aviso espera a la próxima vez."""
    return any(isinstance(c, QDialog) and c.isVisible() for c in win.findChildren(QDialog))
