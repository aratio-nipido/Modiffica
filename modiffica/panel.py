"""Panel de la derecha del PDF, al estilo de Acrobat: «Editar», «Rellenar y firmar»… y la barrita vertical
con un botón para cada uno (pulsar el del panel abierto lo oculta)."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QComboBox, QHBoxLayout, QListWidget, QMenu, QPushButton,
                               QStackedWidget, QToolButton, QVBoxLayout, QWidget)
from .idioma import tr
from .piezas import label

PANEL_W = 272


def section(text):
    return label(text.upper(), "panelhead")


MODES = ("editar", "rellenar", "comentar", "medir")


def ink_colors():
    return [("#D23C2D", tr('Rojo')), ("#F2C14E", tr('Amarillo')), ("#2E9E5B", tr('Verde')), ("#2F6FDB", tr('Azul')),
            ("#8E4FD6", tr('Morado')), ("#111111", tr('Negro'))]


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
    win.panel_stack.addWidget(comment_page(win))
    win.panel_stack.addWidget(measure_page(win))

    rail = QWidget()
    rail.setObjectName("rail")
    rail.setAttribute(Qt.WA_StyledBackground)
    rv = QVBoxLayout(rail)
    rv.setContentsMargins(5, 10, 5, 10)
    rv.setSpacing(6)
    win.rail = {}
    for mode, icon, tip in (("editar", "cambiar", tr('Editar')), ("rellenar", "firma", tr('Rellenar y firmar')),
                            ("comentar", "nota", tr('Comentarios')), ("medir", "medir", tr('Medir objetos'))):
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
    win.pn_stamp = item("sello", tr('Agregar un sello'), win.stamp, tip=tr('«Aprobado», «Pagado», la fecha… o tu propio sello'))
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


def comment_page(win):
    """«Comentarios»: notas, resaltar, subrayar, tachar, dibujar y formas, y la lista de comentarios del PDF."""
    w, v, item = page(win, tr('Comentarios'))
    v.addWidget(section(tr('Añadir')))
    grid = [("nota", "nota", tr('Nota: haz clic donde ponerla')), ("resaltar", "resaltar", tr('Resaltar: arrastra sobre el texto')),
            ("subrayar", "subrayar", tr('Subrayar: arrastra sobre el texto')), ("tachar", "tachar", tr('Tachar: arrastra sobre el texto')),
            ("dibujar", "lapiz", tr('Dibujar a mano alzada')), ("rect", "rectangulo", tr('Rectángulo')),
            ("ovalo", "ovalo", tr('Óvalo')), ("linea", "linea", tr('Línea')), ("flecha", "flecha", tr('Flecha'))]
    win.comment_tools = {}
    rows = None
    for i, (key, icon, tip) in enumerate(grid):
        if i % 5 == 0:
            rows = QHBoxLayout()
            rows.setSpacing(2)
            v.addLayout(rows)
        b = win.tool_button(icon, tip + ("" if key in ("nota",) else "  ·  " + tr('Esc para terminar')), lambda k=key: win.set_tool(k), check=True)
        b.setObjectName("panelicon")
        rows.addWidget(b)
        win.comment_tools[key] = b
    rows.addStretch()
    v.addSpacing(6)
    colors = QHBoxLayout()
    colors.setSpacing(6)
    win.c_swatches = QButtonGroup(w)
    for color, name in ink_colors():
        b = QPushButton()
        b.setObjectName("cswatch")
        b.setCheckable(True)
        b.setFixedSize(22, 22)
        b.setCursor(Qt.PointingHandCursor)
        b.setToolTip(name)
        b.setAccessibleName(name)
        b.setStyleSheet(f"QPushButton {{ background: {color}; }}")
        b.setChecked(color == win.s["c_color"])
        b.clicked.connect(lambda *_, c=color: win.s.put("c_color", c))
        win.c_swatches.addButton(b)
        colors.addWidget(b)
    colors.addStretch()
    v.addLayout(colors)
    win.c_width = QComboBox()
    for name, px in ((tr('Fino'), 1), (tr('Normal'), 2), (tr('Grueso'), 4), (tr('Muy grueso'), 7)):
        win.c_width.addItem(name, px)
    win.c_width.setCurrentIndex(max(0, win.c_width.findData(win.s["c_grosor"])))
    win.c_width.currentIndexChanged.connect(lambda *_: win.s.put("c_grosor", win.c_width.currentData()))
    win.c_width.setToolTip(tr('Grosor de los dibujos y las formas'))
    v.addWidget(win.c_width)
    v.addSpacing(12)
    v.addWidget(section(tr('Comentarios de este PDF')))
    win.c_list = QListWidget()
    win.c_list.setObjectName("comments")
    win.c_list.setSelectionMode(QAbstractItemView.SingleSelection)
    win.c_list.setWordWrap(True)
    win.c_list.itemClicked.connect(lambda it: win.go_to_comment(it))
    win.c_list.itemActivated.connect(lambda it: win.edit_comment_item(it))
    win.c_list.setContextMenuPolicy(Qt.CustomContextMenu)
    win.c_list.customContextMenuRequested.connect(win.comment_list_menu)
    v.addWidget(win.c_list, 1)
    return w


def measure_page(win):
    """«Medir objetos»: distancia o rectángulo, unidad, escala del plano y la medida."""
    from . import medir
    w, v, item = page(win, tr('Medir objetos'))
    v.addWidget(section(tr('Qué medir')))
    win.measure_tools = {
        "distancia": item("linea", tr('Distancia'), lambda: win.set_measure("distancia"), True, tip=tr('Arrastra de un punto a otro')),
        "area": item("rectangulo", tr('Ancho, alto y área'), lambda: win.set_measure("area"), True, tip=tr('Arrastra para dibujar un rectángulo')),
    }
    v.addSpacing(10)
    v.addWidget(section(tr('Unidad')))
    win.m_unit = QComboBox()
    for name, u in medir.unit_names():
        win.m_unit.addItem(name, u)
    win.m_unit.setCurrentIndex(max(0, win.m_unit.findData(win.s["medir_unidad"])))
    win.m_unit.currentIndexChanged.connect(lambda *_: (win.s.put("medir_unidad", win.m_unit.currentData()), win.canvas.clear_measure()))
    v.addWidget(win.m_unit)
    v.addSpacing(6)
    v.addWidget(section(tr('Escala')))
    win.m_scale = QComboBox()
    for n in medir.SCALES:
        win.m_scale.addItem(tr('1:1 (tamaño real del papel)') if n == 1 else f"1:{n}", n)
    win.m_scale.setCurrentIndex(max(0, win.m_scale.findData(win.s["medir_escala"])))
    win.m_scale.currentIndexChanged.connect(lambda *_: (win.s.put("medir_escala", win.m_scale.currentData()), win.canvas.clear_measure()))
    win.m_scale.setToolTip(tr('En un plano a escala 1:100, 1 cm del papel son 100 cm (1 m) de verdad'))
    v.addWidget(win.m_scale)
    v.addSpacing(12)
    v.addWidget(section(tr('Medida')))
    win.m_result = label(tr('Arrastra sobre la página para medir.'), "measure", True)
    win.m_result.setTextInteractionFlags(Qt.TextSelectableByMouse)
    v.addWidget(win.m_result)
    win.m_keep = item("mas", tr('Añadir la medida al PDF'), lambda: win.canvas.keep_measure(),
                      tip=tr('Deja la línea y la medida escrita en el PDF, como un comentario'))
    win.m_copy = item("copiar", tr('Copiar la medida'), win.copy_measure)
    v.addStretch()
    return w


def _row(*items):
    h = QHBoxLayout()
    h.setContentsMargins(0, 0, 0, 0)
    for i in items:
        h.addStretch() if i is None else h.addWidget(i)
    return h
