"""Panel «Editar» a la derecha del PDF, al estilo de Acrobat, y la barrita vertical que lo muestra u oculta."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QToolButton, QVBoxLayout, QWidget
from .idioma import tr
from .piezas import label

PANEL_W = 272


def section(text):
    return label(text.upper(), "panelhead")


def build_panel(win):
    """Devuelve (panel, barrita). Los botones de herramientas quedan en win.panel_tools para marcarlos con set_tool."""
    panel = QWidget()
    panel.setObjectName("editpanel")
    panel.setAttribute(Qt.WA_StyledBackground)
    panel.setFixedWidth(PANEL_W)
    v = QVBoxLayout(panel)
    v.setContentsMargins(16, 14, 12, 14)
    v.setSpacing(4)
    close = win.tool_button("cerrar", tr('Ocultar el panel'), lambda: win.show_panel(False))
    v.addLayout(_row(label(tr('Editar'), "h2"), None, close))
    v.addSpacing(10)

    def item(icon, text, slot, check=False, key=None, tip=None):
        b = win.tool_button(icon, tip or text, slot, text, check=check, key=key)
        b.setObjectName("panelbtn")
        v.addWidget(b, 0, Qt.AlignLeft)
        return b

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

    rail = QWidget()
    rail.setObjectName("rail")
    rail.setAttribute(Qt.WA_StyledBackground)
    rv = QVBoxLayout(rail)
    rv.setContentsMargins(5, 10, 5, 10)
    rv.setSpacing(6)
    win.b_panel = win.tool_button("cambiar", tr('Editar'), lambda: win.show_panel(not win.panel.isVisible()), check=True)
    win.b_panel.setObjectName("railbtn")
    rv.addWidget(win.b_panel)
    tools = win.tool_button("herramientas", tr('Todas las herramientas'), lambda: win.show_tools())
    tools.setObjectName("railbtn")
    rv.addWidget(tools)
    rv.addStretch()
    return panel, rail


def _row(*items):
    h = QHBoxLayout()
    h.setContentsMargins(0, 0, 0, 0)
    for i in items:
        h.addStretch() if i is None else h.addWidget(i)
    return h
