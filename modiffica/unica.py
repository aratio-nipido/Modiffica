"""Modiffica abierto una sola vez.

El primer Modiffica que se abre escucha en un canal local. Si se vuelve a ejecutar (acceso directo, menú Inicio,
doble clic en un PDF o «Abrir con»), el nuevo no abre otra ventana: pasa sus archivos al que ya está abierto,
que se pone al frente y abre cada PDF en una pestaña, y el nuevo se cierra.
"""
import contextlib, hashlib, json, os, sys
from PySide6.QtCore import QLockFile, QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from . import core

ESPERA = 2000      # ms: si el que está abierto no contesta en este tiempo (colgado), se abre uno nuevo igualmente


def nombre():
    """Un canal por usuario y por carpeta de datos (así las pruebas no chocan con el Modiffica de verdad)."""
    quien = os.environ.get("USERNAME") or os.environ.get("USER") or ""
    h = hashlib.sha1(f"{quien}|{core.DATA}".lower().encode("utf-8")).hexdigest()[:12]
    return f"TallerAdam.Modiffica.{h}"


def archivos(argv):
    """Los PDF que vienen en la línea de órdenes, con la ruta completa."""
    return [os.path.abspath(a) for a in argv[1:] if a.lower().endswith(".pdf") and os.path.isfile(a)]


@contextlib.contextmanager
def turno():
    """De uno en uno: sin esto, dos Modiffica que arrancan a la vez no se ven el uno al otro y salen dos ventanas.
    Si no llega el turno en un tiempo prudente, se sigue igualmente."""
    lock = QLockFile(str(core.DATA / "arranque.lock"))
    lock.tryLock(5 * ESPERA)
    try:
        yield
    finally:
        lock.unlock()


def avisar(argv=None):
    """Si ya hay un Modiffica abierto, le pasa los archivos y devuelve True (este proceso debe cerrarse)."""
    argv = sys.argv if argv is None else argv
    s = QLocalSocket()
    s.connectToServer(nombre())
    if not s.waitForConnected(ESPERA):
        return False
    if core.WIN:
        try:                                     # deja que el abierto se ponga delante (Windows solo se lo permite a quien tiene el foco)
            import ctypes
            ctypes.windll.user32.AllowSetForegroundWindow(-1)
        except Exception:
            pass
    s.write((json.dumps({"archivos": archivos(argv)}) + "\n").encode("utf-8"))
    s.waitForBytesWritten(ESPERA)               # puede decir False si ya salió todo: lo que cuenta es la respuesta
    ok = s.waitForReadyRead(ESPERA) and bytes(s.readAll()).startswith(b"ok")
    s.disconnectFromServer()
    return ok


class Servidor(QObject):
    """Escucha a los Modiffica que se abren después. «pedido» lleva la lista de PDF que hay que abrir."""
    pedido = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.srv = QLocalServer(self)
        self.srv.setSocketOptions(QLocalServer.UserAccessOption)
        self.srv.newConnection.connect(self.entra)
        if not self.srv.listen(nombre()):
            QLocalServer.removeServer(nombre())  # en Linux/Mac puede quedar el de un Modiffica que se cerró mal
            self.srv.listen(nombre())

    def escuchando(self):
        return self.srv.isListening()

    def cerrar(self):
        """Deja de escuchar (p. ej. antes de reiniciar tras actualizar, para que la versión nueva sí abra ventana)."""
        self.srv.close()

    def entra(self):
        while self.srv.hasPendingConnections():
            c = self.srv.nextPendingConnection()
            c.buf = b""
            c.readyRead.connect(lambda c=c: self.lee(c))
            c.disconnected.connect(c.deleteLater)

    def lee(self, c):
        c.buf += bytes(c.readAll())
        if b"\n" not in c.buf:
            return
        try:
            files = [f for f in json.loads(c.buf.split(b"\n", 1)[0].decode("utf-8")).get("archivos", []) if isinstance(f, str)]
        except Exception:
            files = []
        c.write(b"ok\n")
        c.flush()
        self.pedido.emit(files)
