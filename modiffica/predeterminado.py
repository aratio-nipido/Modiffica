"""Abrir los PDF con Modiffica: «Abrir con» y programa predeterminado de Windows.

- «Abrir con»: el registro del usuario dice que Modiffica abre PDF, con su nombre y su icono (el programa que arranca es
  pythonw.exe; sin esos datos Windows enseñaría «Python»). Lo escribe el instalador (instalador/modiffica.iss) y aquí se
  completa en los equipos que se actualizan solos, que no pasan por el instalador. Los datos deben ser los mismos en los dos.
- Predeterminado: Windows no deja que un programa se ponga solo. Modiffica lo ofrece al abrir un PDF, lleva a la pantalla de
  Windows donde se confirma y espera a que la persona lo elija.
"""
import os, sys, time
from urllib.parse import quote
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QCheckBox, QDialog, QVBoxLayout
from . import core
from .idioma import tr
from .piezas import button, label, row

DIAS = 30                                    # días entre «Ahora no» y la siguiente vez que se ofrece
PROGID = "TallerAdam.Modiffica.PDF"
APPID = "TallerAdam.Modiffica"
CLASE = rf"Software\Classes\{PROGID}"
CAPACIDADES = CLASE + r"\Capabilities"       # dentro de la clase: al desinstalar se borra con ella
DESCRIPCION = "Editor de PDF gratis de TallerAdam"
PYTHONW = core.ROOT / "python" / "pythonw.exe"


def claves():
    """(clave de HKCU, nombre del valor, texto) de todo lo que Windows necesita."""
    icono = str(core.ROOT / "modiffica.ico")
    return [
        (CLASE, "", "PDF (Modiffica)"),
        (CLASE, "AppUserModelID", APPID),
        (CLASE + r"\DefaultIcon", "", icono),
        (CLASE + r"\Application", "ApplicationName", core.APP),
        (CLASE + r"\Application", "ApplicationDescription", DESCRIPCION),
        (CLASE + r"\Application", "ApplicationCompany", core.BRAND),
        (CLASE + r"\Application", "ApplicationIcon", icono),
        (CLASE + r"\Application", "AppUserModelID", APPID),
        (CLASE + r"\shell\open", "FriendlyAppName", core.APP),
        (CLASE + r"\shell\open\command", "", f'"{PYTHONW}" -s "{core.ROOT / "Modiffica.pyw"}" "%1"'),
        (CAPACIDADES, "ApplicationName", core.APP),
        (CAPACIDADES, "ApplicationDescription", DESCRIPCION),
        (CAPACIDADES, "ApplicationIcon", icono),
        (CAPACIDADES + r"\FileAssociations", ".pdf", PROGID),
        (r"Software\Classes\.pdf\OpenWithProgids", PROGID, ""),
        (r"Software\RegisteredApplications", core.APP, CAPACIDADES),
    ]


def leer(clave, nombre):
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, clave) as k:
            return winreg.QueryValueEx(k, nombre)[0]
    except OSError:
        return None


def registrado():
    return all(leer(c, n) == v for c, n, v in claves())


def paquete():
    """Identificador de la aplicación si se instaló desde Microsoft Store (allí «Abrir con» lo pone el paquete); si no, None."""
    import ctypes
    n = ctypes.c_uint32(256)
    buf = ctypes.create_unicode_buffer(n.value)
    return buf.value if ctypes.windll.kernel32.GetCurrentApplicationUserModelId(ctypes.byref(n), buf) == 0 else None


def posible():
    """Solo en Windows y con Modiffica instalado (no al ejecutar el código suelto)."""
    return core.WIN and (PYTHONW.exists() or bool(paquete()))


def registrar(pedido=False):
    """Escribe lo que falte. Al arrancar (pedido=False) solo si ya estaba en «Abrir con»: quien lo quitó al instalar no lo quiere."""
    if not posible() or paquete() or registrado() or not pedido and leer(CLASE, "") is None:
        return
    import ctypes, winreg
    for clave, nombre, valor in claves():
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, clave) as k:
            winreg.SetValueEx(k, nombre, 0, winreg.REG_SZ, valor)
    ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, None, None)     # SHCNE_ASSOCCHANGED: que Windows lo lea ya


def es_predeterminado():
    """¿Los PDF se abren con Modiffica al hacer doble clic?"""
    import ctypes
    tienda = paquete()
    n = ctypes.c_uint32(1024)
    buf = ctypes.create_unicode_buffer(n.value)
    que = 21 if tienda else 20               # ASSOCSTR_APPID o ASSOCSTR_PROGID
    if ctypes.windll.shlwapi.AssocQueryStringW(0, que, ".pdf", None, buf, ctypes.byref(n)) != 0:
        return False
    return buf.value.lower() == (tienda or PROGID).lower()


def abrir_windows():
    """La página de Modiffica en Configuración → Aplicaciones predeterminadas (en Windows 10, la página general)."""
    registrar(True)
    tienda = paquete()
    os.startfile("ms-settings:defaultapps?" + (f"registeredAUMID={quote(tienda, safe='')}" if tienda else f"registeredAppUser={core.APP}"))


def toca(s):
    """¿Hay que ofrecerlo al abrir un PDF?"""
    return s["predeterminado"] and time.time() - s["predeterminado_fecha"] >= DIAS * 86400 and posible() and not es_predeterminado()


class Aviso(QDialog):
    """Se queda abierta con los pasos mientras la persona elige en Windows, y se cierra sola cuando ya está."""

    def __init__(self, win, parent=None):
        super().__init__(parent or win)
        self.win = win
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(tr('Abrir los PDF con Modiffica'))
        self.setFixedWidth(500)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 22, 24, 20)
        v.setSpacing(12)
        v.addWidget(label(tr('¿Abrir siempre los PDF con Modiffica?'), "h2", True))
        v.addWidget(label(tr('Todos los PDF de este equipo se abrirán con Modiffica al hacer doble clic. Windows pide que lo confirmes tú:'), None, True))
        once = core.WIN and sys.getwindowsversion().build >= 22000
        pasos = (tr('1. Pulsa «Elegir en Windows»: se abre la página de Modiffica en la Configuración.\n'
                    '2. Pulsa el programa que sale en «.pdf», elige Modiffica y confirma.') if once else
                 tr('1. Pulsa «Elegir en Windows»: se abre Aplicaciones predeterminadas.\n'
                    '2. Baja hasta «Elegir aplicaciones predeterminadas por tipo de archivo».\n'
                    '3. Busca «.pdf», pulsa el programa que sale al lado y elige Modiffica.'))
        for paso in pasos.split("\n"):
            v.addWidget(label(paso, None, True))
        v.addWidget(label(tr('Puedes cambiarlo cuando quieras en Preferencias → General.'), "dim", True))
        self.nunca = QCheckBox(tr('No volver a mostrar'))
        self.nunca.setChecked(not win.s["predeterminado"])
        self.no, self.yes = button(tr('Ahora no'), self.reject), button(tr('Elegir en Windows'), self.elegir, True)
        v.addLayout(row(self.nunca, None, self.no, self.yes))
        self.timer = QTimer(self, interval=1000, timeout=self.mirar)

    def showEvent(self, e):
        self.setFixedHeight(self.layout().totalHeightForWidth(self.width()))     # los textos partidos, enteros
        super().showEvent(e)

    def elegir(self):
        try:
            abrir_windows()
        except OSError:
            self.win.toast(tr('No se ha podido abrir la Configuración de Windows.'))
            return
        self.no.setText(tr('Cerrar'))
        self.timer.start()

    def mirar(self):
        if es_predeterminado():
            self.accept()
            self.win.toast(tr('Listo: los PDF se abren con Modiffica.'))

    def done(self, r):
        self.timer.stop()
        self.win.s.put("predeterminado", not self.nunca.isChecked())
        super().done(r)


def mostrar(win):
    """Lo ofrece si toca. No bloquea: se puede seguir usando Modiffica."""
    if not win.isVisible() or any(isinstance(c, QDialog) and c.isVisible() for c in win.findChildren(QDialog)) or not toca(win.s):
        return None
    win.s.put("predeterminado_fecha", int(time.time()))
    dlg = Aviso(win)
    dlg.show()
    dlg.raise_()
    return dlg
