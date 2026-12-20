"""Panel de la derecha del PDF, al estilo de Acrobat: «Editar», «Rellenar y firmar»… y la barrita vertical
con un botón para cada uno (pulsar el del panel abierto lo oculta)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QMenu, QStackedWidget, QToolButton, QVBoxLayout, QWidget
from .idioma import tr
from .piezas import label

PANEL_W = 272


def section(text):
    return label(text.upper(), "panelhead")


MODES = ("editar", "rellenar")


def page(win, title):
    """Una página del panel con su título y la ✕. Devuelve (página, layout, item) — item(...) añade un botón."""
    w = QWidget()
    v = QVBoxLayout(w)
    v.setContentsMargins(16, 14, 12, 14)
    v.setSpacing(4)
    close = win.tool_button("cerrar", tr('Ocultar el panel'), lambda: win.show_panel(False))
    v.addLayout(_row(label(title, "h2"), None, close))
    v.addSpacing(10)

    def item(icon, text, slot, check=False, key=None, tip=None):
        b = win.tool_button(icon, tip or text, slot, text, check=check, key=key)
        b.setObjectName("panelbtn")
        v.addWidget(b, 0, Qt.AlignLeft)
        return b
    return w, v, item


def build_panel(win):
    """Devuelve (panel, barrita). Los botones de herramientas quedan en win.panel_tools y win.fill_tools para marcarlos con set_tool."""
    panel = QWidget()
    panel.setObjectName("editpanel")
    panel.setAttribute(Qt.WA_StyledBackground)
    panel.setFixedWidth(PANEL_W)
    pv = QVBoxLayout(panel)
    pv.setContentsMargins(0, 0, 0, 0)
    win.panel_stack = QStackedWidget()
    pv.addWidget(win.panel_stack)
    w, v, item = page(win, tr('Editar'))
    win.panel_stack.addWidget(w)

    v.addWidget(section(tr('Modificar página')))
    pages = QHBoxLayout()
    pages.setSpacing(2)
    win.pn_pages = [win.tool_button("girar_izq", tr('Girar página a la izquierda'), lambda: win.rotate(-90)),
                    win.tool_button("girar_der", tr('Girar página a la derecha'), lambda: win.rotate(90)),
                    win.tool_button("borrar", tr('Borrar página'), win.delete_pages)]
    for b in win.pn_pages:
        b.setObjectName("panelicon")
        pages.addWidget(b)
    pages.addStretch()
    v.addLayout(pages)
    win.pn_organize = item("organizar", tr('Organizar páginas'), win.organize_pages,
                           tip=tr('Muestra las miniaturas: arrástralas para cambiar el orden'))
    v.addSpacing(12)
    v.addWidget(section(tr('Agregar contenido')))
    win.panel_tools = {
        "texto": item("texto", tr('Texto'), lambda: win.set_tool("texto"), True, "T", tr('Añadir texto: haz clic donde quieras escribir')),
        "cambiar": item("cambiar", tr('Cambiar texto'), lambda: win.set_tool("cambiar"), True, "E", tr('Cambiar un texto o una imagen que ya trae el PDF')),
    }
    win.pn_image = item("imagen", tr('Imagen'), win.insert_image, key="I", tip=tr('Insertar una imagen'))
    win.pn_replace = item("reemplazar", tr('Reemplazar imagen'), win.replace_image,
                          tip=tr('Pon otra imagen en lugar de una que ya trae el PDF (o de la imagen elegida)'))
    win.pn_header = item("encabezado", tr('Encabezado y pie de página'), win.header_footer,
                         tip=tr('Añade un texto arriba o abajo de cada página, por ejemplo el número de página'))
    win.pn_watermark = item("marca", tr('Marca de agua'), win.watermark,
                            tip=tr('Pone un texto grande y transparente en el centro de las páginas, como «CONFIDENCIAL»'))
    v.addSpacing(12)
    v.addWidget(section(tr('Otras opciones')))
    item("combinar", tr('Combinar archivos'), win.combine)
    item("imprimir", tr('Imprimir'), win.print_doc, key="Ctrl+P")
    v.addStretch()
    win.panel_stack.addWidget(fill_page(win))

    rail = QWidget()
    rail.setObjectName("rail")
    rail.setAttribute(Qt.WA_StyledBackground)
    rv = QVBoxLayout(rail)
    rv.setContentsMargins(5, 10, 5, 10)
    rv.setSpacing(6)
    win.rail = {}
    for mode, icon, tip in (("editar", "cambiar", tr('Editar')), ("rellenar", "firma", tr('Rellenar y firmar'))):
        b = win.tool_button(icon, tip, lambda m=mode: win.toggle_panel(m), check=True)
        b.setObjectName("railbtn")
        rv.addWidget(b)
        win.rail[mode] = b
    win.b_panel = win.rail["editar"]
    tools = win.tool_button("herramientas", tr('Todas las herramientas'), lambda: win.show_tools())
    tools.setObjectName("railbtn")
    rv.addWidget(tools)
    rv.addStretch()
    return panel, rail


def fill_page(win):
    """«Rellenar y firmar»: campos del formulario, texto, marcas, fecha, firma e iniciales."""
    w, v, item = page(win, tr('Rellenar y firmar'))
    v.addWidget(section(tr('Rellenar')))
    win.fill_tools = {
        "campos": item("campos", tr('Rellenar formulario'), win.fill_fields, True,
                       tip=tr('Haz clic en los recuadros del formulario para escribir, marcar o elegir')),
        "texto": item("texto", tr('Escribir texto'), lambda: win.set_tool("texto"), True, "T", tr('Añadir texto: haz clic donde quieras escribir')),
        "fecha": item("fecha", tr('Fecha de hoy'), lambda: win.set_tool("fecha"), True, tip=tr('Haz clic donde quieras poner la fecha de hoy')),
    }
    marks = QHBoxLayout()
    marks.setSpacing(2)
    win.pn_marks = [win.tool_button("si", tr('Marca de sí (✓): haz clic donde ponerla'), lambda: win.put_mark("si")),
                    win.tool_button("no", tr('Marca de no (✗): haz clic donde ponerla'), lambda: win.put_mark("no")),
                    win.tool_button("punto", tr('Punto (●): haz clic donde ponerlo'), lambda: win.put_mark("punto"))]
    for b in win.pn_marks:
        b.setObjectName("panelicon")
        marks.addWidget(b)
    marks.addStretch()
    v.addLayout(marks)
    v.addSpacing(12)
    v.addWidget(section(tr('Firmar')))
    win.pn_sign = item("firma", tr('Añadir firma'), lambda: win.sign("firma"), tip=tr('Pon tu firma: la primera vez la creas'))
    win.pn_initials = item("iniciales", tr('Añadir iniciales'), lambda: win.sign("iniciales"), tip=tr('Pon tus iniciales: la primera vez las creas'))
    mine = item("ajustes", tr('Mis firmas'), lambda: None)
    m = QMenu(mine)
    m.addAction(tr('Crear otra firma…'), lambda: win.sign("firma", new=True))
    m.addAction(tr('Crear otras iniciales…'), lambda: win.sign("iniciales", new=True))
    m.addSeparator()
    m.addAction(tr('Borrar la firma y las iniciales guardadas'), win.forget_signatures)
    mine.setMenu(m)
    mine.setPopupMode(QToolButton.InstantPopup)
    v.addSpacing(6)
    v.addWidget(label(tr('La firma se pone como una imagen. No es un certificado digital.'), "dim", True))
    v.addStretch()
    return w


def _row(*items):
    h = QHBoxLayout()
    h.setContentsMargins(0, 0, 0, 0)
    for i in items:
        h.addStretch() if i is None else h.addWidget(i)
    return h
