"""La primera vez que se abre Modiffica pregunta el idioma: español o inglés.
Sale antes que el logo y la ventana, para que todo lo demás ya se vea en el idioma elegido."""
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QDialog, QLabel, QVBoxLayout
from . import arranque, core, idioma, style
from .piezas import button, label, row

IDIOMAS = [(k, n) for k, n in idioma.LANGS if k != "auto"]


def toca(s):
    """Solo la primera vez, y si no hay ya un idioma elegido (quien actualiza no lo ve)."""
    return arranque.toca(s) and s["idioma"] == "auto"


class Pregunta(QDialog):
    """Un botón por idioma; elegir uno sigue adelante. Los textos van en los dos idiomas porque aún no se sabe cuál."""

    def __init__(self):
        super().__init__(None, Qt.Dialog | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        self.lang = None
        self.setWindowTitle(f"{core.APP} — Idioma / Language")
        self.setWindowIcon(style.logo())
        self.setFixedWidth(440)
        v = QVBoxLayout(self)
        v.setContentsMargins(28, 26, 28, 22)
        v.setSpacing(6)
        logo = QLabel()
        logo.setPixmap(style.pix(style.LOGO, 128))
        logo.setFixedSize(64, 64)
        logo.setScaledContents(True)
        v.addWidget(logo, 0, Qt.AlignHCenter)
        v.addSpacing(8)
        for text, name in (("¿En qué idioma quieres usar Modiffica?", "h2"), ("Which language would you like to use?", "dim")):
            t = label(text, name, True)
            t.setAlignment(Qt.AlignCenter)
            v.addWidget(t)
        v.addSpacing(12)
        self.picks = {}
        for k, name in IDIOMAS:
            b = self.picks[k] = button(name, lambda k=k: self.pick(k))
            b.setObjectName("langpick")
        h = row(*self.picks.values())
        for i in range(h.count()):
            h.setStretch(i, 1)
        v.addLayout(h)
        v.addSpacing(10)
        t = label("Puedes cambiarlo después en Preferencias.\nYou can change it later in Preferences.", "dim", True)
        t.setAlignment(Qt.AlignCenter)
        v.addWidget(t)
        first = self.picks[idioma.LANG]          # el de Windows, listo para aceptarlo con Intro
        first.setDefault(True)
        first.setFocus()

    def pick(self, lang):
        self.lang = lang
        self.accept()


def preguntar():
    """Enseña la pregunta y espera. Si se cierra sin elegir, Modiffica sigue en el idioma de Windows."""
    app = QApplication.instance()
    salir = app.quitOnLastWindowClosed()
    app.setQuitOnLastWindowClosed(False)         # al cerrarse esta ventana todavía no hay otra: que no se cierre el programa
    try:
        s = core.Settings()
        theme = s["tema"]
        if theme == "sistema":
            theme = "claro" if QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Light else "oscuro"
        app.setStyleSheet(style.qss(theme, s["accent"], core.DATA / "estilo", s["letra"]))
        dlg = Pregunta()
        dlg.exec()
        if dlg.lang:
            s.put("idioma", dlg.lang)
            idioma.usar(dlg.lang)
        dlg.deleteLater()
        app.sendPostedEvents(dlg, QEvent.DeferredDelete)
    except Exception:                            # la pregunta nunca debe impedir que se abra el programa
        pass
    finally:
        app.setQuitOnLastWindowClosed(salir)
