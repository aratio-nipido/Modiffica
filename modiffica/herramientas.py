"""La barra de bienvenida de la pantalla de inicio y la pantalla «Todas las herramientas», con su buscador.

Cada herramienta es una entrada de TOOLS: para añadir una nueva, basta con poner aquí su icono, nombre,
explicación, palabras para encontrarla y qué hace al pulsarla.
"""
import unicodedata
from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea, QSizePolicy,
                               QVBoxLayout, QWidget)
from . import core, style
from .idioma import tr
from .piezas import label

# Iconos propios de cada herramienta, a dos tonos: «C» es el color de la herramienta.
# Se dibujan en una cuadrícula de 32 × 32.
ICONS = {
    "editar": '<path d="M8 4h11l6 6v18H8z"/><path d="M19 4v6h6"/><path d="M12 24l1-4 8-8 3 3-8 8z" stroke-width="2.4"/>',
    "crear": '<path d="M8 4h11l6 6v18H8z"/><path d="M19 4v6h6"/><circle cx="23" cy="23" r="6" fill="C" stroke="none"/>'
             '<path d="M23 20v6M20 23h6" stroke="#fff" stroke-width="2"/>',
    "combinar": '<path d="M4 6h9l4 4v11H4z"/><path d="M15 11h9l4 4v13H15z" opacity=".55"/><path d="M10 24v3h5M12 25l3 2-3 2" stroke-width="2"/>',
    "organizar": '<rect x="5" y="5" width="9" height="10" rx="1.5"/><rect x="18" y="5" width="9" height="10" rx="1.5"/>'
                 '<rect x="5" y="19" width="9" height="10" rx="1.5" opacity=".55"/><path d="M19 24h8M23 20v8" stroke-width="2.4"/>',
    "comentar": '<path d="M5 7a3 3 0 0 1 3-3h16a3 3 0 0 1 3 3v12a3 3 0 0 1-3 3H14l-6 5v-5a3 3 0 0 1-3-3z"/>'
                '<path d="M10 11h12M10 16h8" stroke-width="2.4"/>',
    "firmar": '<path d="M20 4l6 6-12 12H8v-6z"/><path d="M17 7l6 6" opacity=".55"/>'
              '<path d="M4 28c3-3 5-3 6-1s3 2 5 0 4-2 5 0 3 1 6-1" stroke-width="2.2"/>',
    "exportar": '<path d="M6 4h11l6 6v6"/><path d="M6 4v24h12"/><path d="M17 4v6h6"/>'
                '<path d="M17 23h11M24 19l4 4-4 4" stroke-width="2.4"/>',
    "solotexto": '<path d="M7 4h18v24H7z" opacity=".55"/><path d="M12 12v-2.5h8V12M16 9.5V17" stroke-width="2.4"/><path d="M12 21h8M12 24.5h5" stroke-width="1.8"/>',
    "sello": '<path d="M13 15v-4a3 3 0 1 1 6 0v4"/><path d="M6 19h20v4H6z"/><path d="M8 15h16v4H8z" opacity=".55"/>'
             '<path d="M6 28h20" stroke-width="2.4"/>',
    "medir": '<path d="M3 21 21 3l8 8-18 18z"/><path d="M8 16l3 3M12 12l2 2M16 8l3 3M20 4l2 2" stroke-width="1.8"/>',
    "encabezado": '<path d="M7 4h18v24H7z"/><path d="M11 8h10M11 24h10" stroke-width="2.8"/><path d="M11 13h10M11 17h7" opacity=".55"/>',
    "marca": '<path d="M7 4h18v24H7z"/><path d="M11 22l10-12" stroke-width="3" opacity=".55"/>',
    "imprimir": '<path d="M9 11V4h14v7"/><rect x="4" y="11" width="24" height="11" rx="2"/><path d="M9 18h14v10H9z"/>'
                '<path d="M12 22h8M12 25h5" opacity=".55"/>',
}


def tool_icon(name, color, size=40):
    body = ICONS[name].replace('"C"', f'"{color}"')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32" fill="none" stroke="{color}" stroke-width="2" '
           f'stroke-linecap="round" stroke-linejoin="round">{body}</svg>')
    return style.pix(svg, size)


def plain(text):
    """Sin mayúsculas ni tildes, para buscar «medir» y encontrar «Medir»."""
    t = unicodedata.normalize("NFD", text.lower())
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")


class Tool:
    """Una herramienta. `run(win)` la usa; si `needs_doc`, antes hace falta un PDF abierto (se pide si no hay)."""

    def __init__(self, key, icon, color, title, text, words, run, needs_doc=True):
        self.key, self.icon, self.color, self.title, self.text = key, icon, color, title, text
        self.words, self.run, self.needs_doc = words, run, needs_doc

    def matches(self, query):
        q = plain(query).split()
        hay = plain(" ".join((self.title, self.text, self.words)))
        return all(w in hay for w in q)


def kw(words):
    """Palabras para encontrar una herramienta: en el idioma elegido y también en español."""
    return tr(words) + " " + words


def tools():
    """Todas las herramientas, en el orden en que se ven. Los textos se traducen al crearlas."""
    return [
        Tool("editar", "editar", "#FF7A66", tr('Editar un PDF'), tr('Cambia o añade textos e imágenes.'),
             kw('modificar cambiar escribir texto imagen corregir'), lambda w: (w.show_panel(True), w.set_tool("cambiar"))),
        Tool("rellenar", "firmar", "#A884FF", tr('Rellenar y firmar'), tr('Rellena formularios y pon tu firma o tus iniciales.'),
             kw('firma firmar formulario campos casilla iniciales fecha rellenar'), lambda w: w.open_fill()),
        Tool("comentar", "comentar", "#F2C14E", tr('Agregar comentarios'), tr('Notas, resaltado, dibujo a mano, flechas y formas.'),
             kw('comentario nota resaltar subrayar tachar dibujar flecha rectangulo circulo revisar'), lambda w: w.open_comments()),
        Tool("exportar", "exportar", "#2EC4B6", tr('Exportar un PDF'), tr('A Word, a texto o cada página como imagen PNG o JPG.'),
             kw('convertir word docx imagen png jpg jpeg texto txt guardar como'), lambda w: w.export()),
        Tool("solotexto", "solotexto", "#8FB8C9", tr('Convertir a solo texto'), tr('De un PDF, Word, Excel, web… se queda solo el texto.'),
             kw('extraer sacar copiar letras word docx excel powerpoint txt limpiar relleno quitar imagenes'), lambda w: w.plain_text(), needs_doc=False),
        Tool("sello", "sello", "#E2557A", tr('Agregar un sello'), tr('«Aprobado», «Pagado», la fecha… o tu propio sello.'),
             kw('sello estampar aprobado pagado recibido confidencial borrador fecha empresa'), lambda w: w.stamp()),
        Tool("crear", "crear", "#F0A53A", tr('Crear un PDF'), tr('A partir de imágenes o en blanco.'),
             kw('nuevo imagen foto escanear blanco'), lambda w: w.create_menu(), needs_doc=False),
        Tool("combinar", "combinar", "#4C8DFF", tr('Combinar archivos'), tr('Junta varios PDF en uno solo.'),
             kw('unir juntar fusionar varios'), lambda w: w.combine(), needs_doc=False),
        Tool("organizar", "organizar", "#5FD39A", tr('Organizar páginas'), tr('Gira, borra y ordena las páginas.'),
             kw('girar rotar borrar eliminar ordenar mover paginas'), lambda w: w.organize_pages()),
        Tool("encabezado", "encabezado", "#3FB6A8", tr('Encabezado y pie de página'), tr('Números de página, fecha o un texto en cada página.'),
             kw('numerar numero pagina fecha pie cabecera'), lambda w: w.header_footer()),
        Tool("marca", "marca", "#9AA7FF", tr('Marca de agua'), tr('Un texto grande y transparente, como «CONFIDENCIAL».'),
             kw('confidencial borrador transparente fondo'), lambda w: w.watermark()),
        Tool("imprimir", "imprimir", "#5DB7E8", tr('Imprimir'), tr('Imprime todo el PDF o solo algunas páginas.'),
             kw('impresora papel'), lambda w: w.print_doc()),
        Tool("medir", "medir", "#C08BFF", tr('Medir objetos'), tr('Distancias, áreas y planos a escala.'),
             kw('medir regla distancia area longitud plano escala centimetros'), lambda w: w.open_measure()),
    ]


class Tile(QPushButton):
    """Una herramienta en la pantalla «Todas las herramientas»: icono, nombre, explicación y «Abrir»."""

    def __init__(self, tool, slot, parent=None):
        super().__init__(parent)
        self.tool = tool
        self.setObjectName("tooltile")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedSize(212, 212)
        self.setAccessibleName(tool.title)
        self.setToolTip(tool.text)
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 16, 14, 14)
        v.setSpacing(6)
        self.ico = QLabel()
        self.ico.setAlignment(Qt.AlignCenter)
        self.ico.setPixmap(tool_icon(tool.icon, tool.color, 44))
        t = label(tool.title, "tiletitle", True)
        t.setAlignment(Qt.AlignCenter)
        d = label(tool.text, "dim", True)
        d.setAlignment(Qt.AlignCenter | Qt.AlignTop)
        self.go = label("", "tilego")
        self.go.setAlignment(Qt.AlignCenter)
        for w in (self.ico, t, d):
            w.setAttribute(Qt.WA_TransparentForMouseEvents)
            v.addWidget(w)
        v.addStretch()
        self.go.setAttribute(Qt.WA_TransparentForMouseEvents)
        v.addWidget(self.go, 0, Qt.AlignHCenter)
        self.clicked.connect(lambda *_: slot(tool))

    def set_doc(self, has_doc):
        self.go.setText(tr('Usar en este PDF') if has_doc and self.tool.needs_doc else
                        tr('Elegir un PDF') if self.tool.needs_doc else tr('Abrir'))


class ToolsPage(QWidget):
    """Pantalla «Todas las herramientas»: buscador arriba y las herramientas en cuadrícula."""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setObjectName("welcome")
        self.setAttribute(Qt.WA_StyledBackground)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        head = QWidget()
        head.setObjectName("toolshead")
        head.setAttribute(Qt.WA_StyledBackground)
        h = QHBoxLayout(head)
        h.setContentsMargins(22, 10, 14, 10)
        h.addWidget(label(tr('Todas las herramientas'), "h2"))
        h.addStretch()
        close = QPushButton(tr('Cerrar'))
        close.setCursor(Qt.PointingHandCursor)
        close.setToolTip(tr('Volver a donde estabas') + "  (Esc)")
        close.clicked.connect(lambda *_: win.hide_tools())
        h.addWidget(close)
        v.addWidget(head)

        body = QWidget()
        bv = QVBoxLayout(body)
        bv.setContentsMargins(28, 22, 28, 22)
        bv.setSpacing(18)
        self.search = QLineEdit()
        self.search.setObjectName("toolsearch")
        self.search.setPlaceholderText(tr('Buscar cualquier herramienta'))
        self.search.setClearButtonEnabled(True)
        self.search.addAction(style.icon("buscar", "#888"), QLineEdit.LeadingPosition)
        self.search.textChanged.connect(self.filter)
        self.search.returnPressed.connect(self.first)
        self.search.setMaximumWidth(1140)
        bv.addWidget(self.search, 0, Qt.AlignHCenter)
        self.search.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.grid_box = QWidget()
        self.grid = QGridLayout(self.grid_box)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(16)
        self.grid.setVerticalSpacing(16)
        bv.addWidget(self.grid_box, 0, Qt.AlignHCenter)
        self.none = label("", "dim", True)
        self.none.setAlignment(Qt.AlignCenter)
        bv.addWidget(self.none)
        bv.addStretch()
        sc = QScrollArea()
        sc.setObjectName("scroll")
        sc.setWidgetResizable(True)
        sc.setFrameShape(QScrollArea.NoFrame)
        body.setObjectName("welcome")
        sc.setWidget(body)
        v.addWidget(sc, 1)
        self.scroll = sc
        self.tiles = [Tile(t, self.use, self.grid_box) for t in tools()]   # con su padre: si no, al mostrarse serían ventanitas sueltas
        self.cols = 0
        self.filter()

    def use(self, tool):
        self.win.run_tool(tool)

    def first(self):
        shown = [t for t in self.tiles if not t.isHidden()]
        if shown:
            self.use(shown[0].tool)

    def refresh(self):
        has = self.win.doc is not None
        for t in self.tiles:
            t.set_doc(has)
        dim = self.win.colors["dim"] if hasattr(self.win, "colors") else "#888"
        self.search.actions()[0].setIcon(style.icon("buscar", dim))

    def filter(self, *_):
        q = self.search.text().strip()
        shown = [t for t in self.tiles if t.tool.matches(q)]
        for t in self.tiles:
            t.setVisible(t in shown)
        self.none.setText(tr('Ninguna herramienta coincide con «{0}».').format(q) if q and not shown else "")
        self.none.setVisible(bool(q and not shown))
        self.place(force=True)

    def place(self, force=False):
        avail = max(1, self.scroll.viewport().width() - 56)
        cols = max(1, min(5, (avail + 16) // (212 + 16)))
        if cols == self.cols and not force:
            return
        self.cols = cols
        while self.grid.count():
            self.grid.takeAt(0)
        shown = [t for t in self.tiles if not t.isHidden()]
        for i, t in enumerate(shown):
            self.grid.addWidget(t, i // cols, i % cols)
        self.search.setFixedWidth(min(1140, cols * 212 + (cols - 1) * 16) if shown else min(1140, avail))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        QTimer.singleShot(0, self.place)

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape:
            self.win.hide_tools()
            return
        super().keyPressEvent(e)


class WelcomeBar(QWidget):
    """Barra de arriba de la pantalla de inicio: logo, «Te damos la bienvenida a Modiffica», buscador de herramientas y ✕."""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setObjectName("welcomebar")
        self.setAttribute(Qt.WA_StyledBackground)
        h = QHBoxLayout(self)
        h.setContentsMargins(16, 8, 10, 8)
        h.setSpacing(10)
        self.logo = QLabel()
        self.logo.setPixmap(style.pix(style.LOGO, 56).scaled(28, 28, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self.logo.setFixedSize(28, 28)
        h.addWidget(self.logo)
        self.hello = QLabel()
        self.hello.setObjectName("hello")
        self.hello.setTextFormat(Qt.RichText)
        h.addWidget(self.hello)
        h.addStretch()
        self.search = QLineEdit()
        self.search.setObjectName("barsearch")
        self.search.setPlaceholderText(tr('Buscar herramientas'))
        self.search.setClearButtonEnabled(True)
        self.search.setFixedWidth(240)
        self.search.addAction(style.icon("buscar", "#888"), QLineEdit.LeadingPosition)
        self.search.textEdited.connect(self.typed)
        self.search.returnPressed.connect(lambda: self.typed(self.search.text()))
        h.addWidget(self.search)
        self.all = QPushButton(tr('Todas las herramientas'))
        self.all.setObjectName("main")
        self.all.setCursor(Qt.PointingHandCursor)
        self.all.clicked.connect(lambda *_: win.show_tools())
        h.addWidget(self.all)
        self.close = QPushButton()
        self.close.setObjectName("barclose")
        self.close.setCursor(Qt.PointingHandCursor)
        self.close.setToolTip(tr('Ocultar esta barra (puedes volver a mostrarla en Preferencias)'))
        self.close.setAccessibleName(tr('Ocultar la barra de bienvenida'))
        self.close.setIconSize(QSize(16, 16))
        self.close.clicked.connect(lambda *_: win.show_welcome(False))
        h.addWidget(self.close)

    def typed(self, text):
        """Al escribir, se abre «Todas las herramientas» ya filtrada, y se sigue escribiendo allí."""
        if not text.strip():
            return
        self.search.clear()
        self.win.show_tools(text)

    def recolor(self, c):
        name = f'<span style="color:{c["text"]}; font-weight:600;">{core.APP}</span>'
        self.hello.setText(tr('Te damos la bienvenida a {0}').format(name))
        self.close.setIcon(style.icon("cerrar", c["dim"]))
        self.search.actions()[0].setIcon(style.icon("buscar", c["dim"]))
