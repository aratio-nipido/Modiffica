"""Las pestañas de arriba: una por cada PDF abierto, en el mismo orden que Window.docs."""
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QMenu, QSizePolicy, QTabBar, QToolButton
from . import style
from .idioma import tr

NAME_MAX = 28          # letras del nombre que caben en una pestaña; entero, en la ayuda al pasar el ratón


class Tabs(QTabBar):
    chosen = Signal(int)          # clic en esa pestaña (también si ya era la actual, p. ej. desde el inicio)
    close_asked = Signal(int)
    close_others = Signal(int)
    close_all = Signal()

    def __init__(self):
        super().__init__()
        self.setObjectName("doctabs")
        self.setDrawBase(False)
        self.setExpanding(False)
        self.setMovable(True)
        self.setUsesScrollButtons(True)
        self.setElideMode(Qt.ElideNone)
        self.setIconSize(QSize(18, 18))
        self.setCursor(Qt.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)      # con muchas, se encogen y salen las flechas
        self.colors = None
        self.setProperty("here", False)
        self.setFocusPolicy(Qt.NoFocus)           # con el teclado se cambia con Ctrl+Tab

    # ---------- lo que muestra ----------
    def add(self, name, path, dirty):
        """Pestaña nueva al final."""
        i = self.addTab("")
        b = QToolButton(self)
        b.setObjectName("tabclose")
        b.setToolTip(tr('Cerrar el PDF'))
        b.setAccessibleName(tr('Cerrar el PDF'))
        b.setCursor(Qt.PointingHandCursor)
        b.setFocusPolicy(Qt.NoFocus)
        b.setIconSize(QSize(14, 14))
        b.clicked.connect(lambda *_: self.close_clicked(b))
        self.setTabButton(i, QTabBar.RightSide, b)
        self.rename(i, name, path, dirty)
        self.recolor(self.colors)
        return i

    def close_clicked(self, button):
        for i in range(self.count()):
            if self.tabButton(i, QTabBar.RightSide) is button:
                return self.close_asked.emit(i)

    def rename(self, i, name, path, dirty):
        short = name if len(name) <= NAME_MAX else name[:NAME_MAX - 1] + "…"
        self.setTabText(i, short.replace("&", "&&") + (" ●" if dirty else ""))      # un solo & sería un atajo de teclado
        self.setTabToolTip(i, path or name)

    def show_as(self, i, here):
        """Marca la pestaña del PDF elegido; `here` es False en el inicio, donde no se ve ningún PDF."""
        self.setCurrentIndex(i)
        if self.property("here") != here:
            self.setProperty("here", here)
            self.style().unpolish(self)
            self.style().polish(self)
            self.update()

    def recolor(self, colors):
        self.colors = colors
        if not colors:
            return
        for name, icon in (("ScrollLeftButton", "pestanas_izq"), ("ScrollRightButton", "pestanas_der")):
            b = self.findChild(QToolButton, name)       # las flechas de Qt, que con este estilo salen sin dibujo
            if b:
                b.setArrowType(Qt.NoArrow)
                b.setIcon(style.icon(icon, colors["text"]))
        for i in range(self.count()):
            self.setTabIcon(i, style.icon("pagina", colors["text"]))
            self.tabButton(i, QTabBar.RightSide).setIcon(style.icon("cerrar", colors["text"]))

    # ---------- ratón ----------
    def mousePressEvent(self, e):
        i = self.tabAt(e.position().toPoint())
        if e.button() != Qt.LeftButton:
            return                                # el botón central cierra al soltarlo y el derecho abre el menú: ninguno la elige
        super().mousePressEvent(e)
        if i >= 0:
            self.chosen.emit(i)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MiddleButton:
            i = self.tabAt(e.position().toPoint())
            if i >= 0:
                self.close_asked.emit(i)
            return
        super().mouseReleaseEvent(e)

    def wheelEvent(self, e):
        e.ignore()                                # girar la rueda aquí no cambia de PDF sin querer

    def contextMenuEvent(self, e):
        i = self.tabAt(e.pos())
        if i < 0:
            return
        m = QMenu(self)
        m.addAction(tr('Cerrar'), lambda: self.close_asked.emit(i))
        m.addAction(tr('Cerrar las demás'), lambda: self.close_others.emit(i)).setEnabled(self.count() > 1)
        m.addAction(tr('Cerrar todas'), self.close_all.emit)
        m.exec(e.globalPos())
