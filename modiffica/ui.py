"""Ventana principal de Modiffica."""
import os, shutil, sys
from pathlib import Path
import pymupdf
from PySide6.QtCore import QBuffer, QEventLoop, QIODevice, QPoint, QProcess, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QColorDialog, QComboBox, QDialog, QFileDialog, QFrame,
                               QHBoxLayout, QInputDialog, QLineEdit, QListWidget, QListWidgetItem, QMainWindow,
                               QMenu, QMessageBox, QProgressDialog, QSpinBox, QStackedWidget, QStyle, QStyledItemDelegate, QToolButton,
                               QVBoxLayout, QWidget)
from . import core, documento as D, encabezado, exportar, herramientas, idioma, inicio, leer, marca, panel, relleno, sellos, solotexto, style
from .idioma import tr, trf
from .lienzo import Canvas
from .piezas import label

IMAGE_EXT = ("png", "jpg", "jpeg", "bmp", "gif", "webp", "tif", "tiff")
THUMB_W = 132


def separator():
    f = QFrame()
    f.setObjectName("sep")
    f.setFixedSize(1, 24)
    return f


class ThumbDelegate(QStyledItemDelegate):
    """Miniatura centrada con su número debajo."""

    def sizeHint(self, opt, index):
        return QSize(THUMB_W + 24, thumb_size(index).height() + 34)

    def paint(self, p, opt, index):
        p.save()
        r = opt.rect
        if opt.state & QStyle.State_Selected or opt.state & QStyle.State_MouseOver:
            win = opt.widget.window()
            c = QColor(win.colors["sel"] if opt.state & QStyle.State_Selected else win.colors["hover"])
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            p.drawRoundedRect(r.adjusted(4, 2, -4, -2), 8, 8)
        img = index.data(Qt.UserRole + 1)
        size = thumb_size(index)
        w, h = size.width(), size.height()
        box = QRect(r.center().x() - w // 2, r.top() + 8, w, h)
        p.fillRect(box.translated(1, 2), QColor(0, 0, 0, 50))
        p.fillRect(box, Qt.white)
        if isinstance(img, QImage) and not img.isNull():
            p.drawImage(box, img)
        p.setPen(QColor(opt.widget.window().colors["text" if opt.state & QStyle.State_Selected else "dim"]))
        p.drawText(QRect(r.left(), box.bottom() + 4, r.width(), 20), Qt.AlignCenter, str(index.row() + 1))
        p.restore()


def thumb_size(index):
    """Tamaño de la miniatura: el de su imagen o, si aún no está hecha (o se soltó), el que tendrá."""
    img = index.data(Qt.UserRole + 1)
    if isinstance(img, QImage) and not img.isNull():
        return img.size()
    size = index.data(Qt.UserRole + 3)
    return size if isinstance(size, QSize) else QSize(THUMB_W, int(THUMB_W * 1.35))


class Thumbs(QListWidget):
    """Miniaturas de las páginas. Solo se hacen las que se ven y las de alrededor; las lejanas se sueltan para no
    gastar memoria (con 1000 páginas eran unos 100 MB)."""
    NEAR, KEEP = 8, 40          # filas alrededor de lo que se ve: las que se hacen y las que se guardan

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setObjectName("thumbs")
        self.setItemDelegate(ThumbDelegate(self))
        self.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFixedWidth(THUMB_W + 50)
        self.setUniformItemSizes(False)
        self.setMouseTracking(True)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.menu)
        self.model().rowsMoved.connect(lambda *_: QTimer.singleShot(0, self.win.thumbs_moved))
        self.timer = QTimer(self, singleShot=True, interval=30, timeout=self.render_some)
        self.verticalScrollBar().valueChanged.connect(lambda *_: self.timer.start())

    def fill(self, doc):
        cur = self.currentRow()
        chosen = set(self.selected_keys()) if len(self.selectedItems()) > 1 else set()   # p. ej. tras girar varias
        self.blockSignals(True)
        self.clear()
        if doc:
            for e in doc.pages:
                it = QListWidgetItem()
                it.setData(Qt.UserRole, e["key"])
                page = self.win.canvas.items.get(e["key"])
                if page is not None:               # el tamaño que tendrá, para que la lista no salte al hacerla
                    r = page.rect()
                    it.setData(Qt.UserRole + 3, QSize(THUMB_W, max(1, round(r.height() * THUMB_W / max(1, r.width())))))
                it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled)
                self.addItem(it)
        self.blockSignals(False)
        if doc and cur >= 0:
            self.setCurrentRow(min(cur, self.count() - 1), QItemSelectionModel_Current())
        kept = [self.item(i) for i in range(self.count()) if self.item(i).data(Qt.UserRole) in chosen]
        if len(kept) > 1:                        # siguen elegidas las mismas páginas
            for it in kept:
                it.setSelected(True)
        self.timer.start()

    def keys(self):
        return [self.item(i).data(Qt.UserRole) for i in range(self.count())]

    def selected_keys(self):
        return [i.data(Qt.UserRole) for i in self.selectedItems()]

    def stale(self):
        for i in range(self.count()):
            self.item(i).setData(Qt.UserRole + 2, None)
        self.timer.start()

    def showEvent(self, e):
        super().showEvent(e)
        self.timer.start()

    def visible_rows(self):
        """Primera y última fila que se ven (o -1, -1 si no hay ninguna)."""
        n = self.count()
        if not n:
            return -1, -1
        view = self.viewport().rect()
        first = self.indexAt(view.topLeft() + QPoint(THUMB_W // 2, 2)).row()
        last = self.indexAt(view.bottomLeft() + QPoint(THUMB_W // 2, -2)).row()
        return max(0, first), (last if last >= 0 else n - 1)

    def render_some(self):
        doc = self.win.doc
        if not doc or not self.isVisible():
            return
        first, last = self.visible_rows()
        if first < 0:
            return
        n, done = self.count(), 0
        near = list(range(first, last + 1)) + [i for d in range(1, self.NEAR + 1) for i in (last + d, first - d) if 0 <= i < n]
        for i in near:
            it = self.item(i)
            key = it.data(Qt.UserRole)
            try:
                e = doc.entry(key)
            except KeyError:
                continue
            sig = (doc.version, e["rot"], tuple(tuple((k, v) for k, v in o.items() if k != "data") for o in doc.objects(key)))
            if it.data(Qt.UserRole + 2) == sig:
                continue
            img = self.win.thumb_image(key)
            it.setData(Qt.UserRole + 3, img.size())
            it.setData(Qt.UserRole + 1, img)
            it.setData(Qt.UserRole + 2, sig)
            done += 1
            if done >= 6:
                self.timer.start(1)
                return
        lo, hi = first - self.KEEP, last + self.KEEP      # las lejanas se sueltan; se rehacen al volver a verlas
        for i in range(n):
            if not lo <= i <= hi:
                it = self.item(i)
                if it.data(Qt.UserRole + 1) is not None:
                    it.setData(Qt.UserRole + 1, None)
                    it.setData(Qt.UserRole + 2, None)

    def menu(self, pos):
        if not self.itemAt(pos):
            return
        m = QMenu(self)
        m.addAction(tr('Girar a la izquierda'), lambda: self.win.rotate(-90))
        m.addAction(tr('Girar a la derecha'), lambda: self.win.rotate(90))
        m.addSeparator()
        m.addAction(tr('Borrar página'), self.win.delete_pages)
        m.exec(self.viewport().mapToGlobal(pos))


def QItemSelectionModel_Current():
    from PySide6.QtCore import QItemSelectionModel
    return QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Current


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.s = core.Settings()
        self.doc, self.icons, self.updater = None, [], None
        self.docs = []                           # los PDF abiertos, uno por pestaña; self.doc es el que se ve
        self.to_open = []                        # PDF que han llegado de fuera y esperan su turno (open_files)
        self.open_timer = QTimer(self, singleShot=True, timeout=self.open_next)
        self.setWindowIcon(style.logo())
        self.resize(1280, 860)
        self.setMinimumSize(820, 560)
        self.setAcceptDrops(True)
        central = QWidget()
        cv = QVBoxLayout(central)
        cv.setContentsMargins(0, 0, 0, 0)
        cv.setSpacing(0)
        cv.addWidget(inicio.build_top(self))
        self.welcome = herramientas.WelcomeBar(self)
        cv.addWidget(self.welcome)
        self.stack = QStackedWidget()
        cv.addWidget(self.stack, 1)
        self.setCentralWidget(central)
        self.home = inicio.Home(self)
        self.stack.addWidget(self.home)
        self.stack.addWidget(self.build_editor())
        self.tools_page = herramientas.ToolsPage(self)
        self.stack.addWidget(self.tools_page)
        self.before_tools = 0
        self.apply_style()
        self.show_home()
        self.update_title()
        self.statusBar().setSizeGripEnabled(False)
        self.shortcuts()
        self.set_tool("cursor")
        self.measured("")
        self.update_buttons()
        QGuiApplication.styleHints().colorSchemeChanged.connect(lambda *_: self.s["tema"] == "sistema" and self.apply_style())

    # ---------- construir ----------
    def tool_button(self, name, tip, slot, text=None, check=False, key=None):
        b = QToolButton()
        b.setToolTip(tip + (f"  ({QKeySequence(key).toString(QKeySequence.NativeText)})" if key else ""))
        b.setIconSize(QSize(20, 20))
        b.setCursor(Qt.PointingHandCursor)
        b.setFocusPolicy(Qt.TabFocus)
        if text:
            b.setText(text)
            b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            b.setProperty("label", True)
        b.setCheckable(check)
        b.clicked.connect(lambda *_: slot())
        self.icons.append((b, name))
        if hasattr(self, "colors"):              # creado después de aplicar el tema (p. ej. el menú del texto elegido)
            b.setIcon(style.icon(name, self.colors["text"]))
        return b

    def build_editor(self):
        page = QWidget()
        v = QVBoxLayout(page)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        bar = QWidget()
        bar.setObjectName("bar")
        bar.setAttribute(Qt.WA_StyledBackground)
        h = QHBoxLayout(bar)
        h.setContentsMargins(10, 6, 10, 6)
        h.setSpacing(4)
        self.b_open = self.tool_button("abrir", tr('Abrir'), self.open_dialog, tr('Abrir'), key=QKeySequence.Open)
        self.b_save = self.tool_button("guardar", tr('Guardar'), self.save, tr('Guardar'), key=QKeySequence.Save)
        m = QMenu(self.b_save)
        m.addAction(tr('Guardar como…'), self.save_as)
        self.b_save.setMenu(m)
        self.b_save.setPopupMode(QToolButton.MenuButtonPopup)
        self.tools = {
            "cursor": self.tool_button("cursor", tr('Seleccionar y mover'), lambda: self.set_tool("cursor"), check=True, key="Esc"),
            "texto": self.tool_button("texto", tr('Añadir texto: haz clic donde quieras escribir'), lambda: self.set_tool("texto"), tr('Añadir texto'), check=True, key="T"),
            "cambiar": self.tool_button("cambiar", tr('Cambiar un texto o una imagen que ya trae el PDF'), lambda: self.set_tool("cambiar"), tr('Cambiar texto'), check=True, key="E"),
        }
        self.b_image = self.tool_button("imagen", tr('Insertar una imagen'), self.insert_image, tr('Imagen'), key="I")
        self.b_rl = self.tool_button("girar_izq", tr('Girar página a la izquierda'), lambda: self.rotate(-90))
        self.b_rr = self.tool_button("girar_der", tr('Girar página a la derecha'), lambda: self.rotate(90))
        self.b_del = self.tool_button("borrar", tr('Borrar página'), self.delete_pages)
        self.b_undo = self.tool_button("deshacer", tr('Deshacer'), self.undo, key=QKeySequence.Undo)
        self.b_redo = self.tool_button("rehacer", tr('Rehacer'), self.redo, key="Ctrl+Y")
        self.page_box = QLineEdit()
        self.page_box.setObjectName("pagebox")
        self.page_box.setAlignment(Qt.AlignCenter)
        self.page_box.returnPressed.connect(self.jump)
        self.page_count = label("/ 0", "dim")
        self.b_zout = self.tool_button("menos", tr('Alejar'), lambda: self.canvas.step_zoom(False), key=QKeySequence.ZoomOut)
        self.zoom_btn = QToolButton()
        self.zoom_btn.setText("100 %")
        self.zoom_btn.setProperty("label", True)
        self.zoom_btn.setPopupMode(QToolButton.InstantPopup)
        self.zoom_btn.setCursor(Qt.PointingHandCursor)
        zm = QMenu(self.zoom_btn)
        zm.addAction(tr('Ajustar al ancho'), lambda: self.canvas.fit_width())
        zm.addAction(tr('Página entera'), lambda: self.canvas.fit_page())
        for z in (50, 75, 100, 125, 150, 200, 300):
            zm.addAction(f"{z} %", lambda z=z: self.canvas.set_zoom(z / 100))
        self.zoom_btn.setMenu(zm)
        self.b_zin = self.tool_button("mas", tr('Acercar'), lambda: self.canvas.step_zoom(True), key=QKeySequence.ZoomIn)
        for w in (self.b_open, self.b_save, separator(), *self.tools.values(), self.b_image, separator(),
                  self.b_rl, self.b_rr, self.b_del, separator(), self.b_undo, self.b_redo):
            h.addWidget(w)
        h.addStretch()
        for w in (self.page_box, self.page_count, separator(), self.b_zout, self.zoom_btn, self.b_zin):
            h.addWidget(w)
        v.addWidget(bar)
        v.addWidget(self.build_props())
        body = QHBoxLayout()
        body.setSpacing(0)
        self.thumbs = Thumbs(self)
        self.thumbs.itemClicked.connect(lambda it: self.canvas.go_to(self.thumbs.row(it)))
        self.canvas = Canvas(self)
        self.canvas.page_changed.connect(self.page_changed)
        self.canvas.zoom_changed.connect(lambda z: self.zoom_btn.setText(f"{round(z * 100)} %"))
        self.canvas.selected.connect(self.selection_changed)
        self.canvas.tool_done.connect(lambda: self.set_tool("cursor"))
        self.canvas.say.connect(lambda t: self.statusBar().showMessage(t, 5000))
        body.addWidget(self.thumbs)
        body.addWidget(self.canvas, 1)
        self.panel_mode = "editar"
        self.panel, rail = panel.build_panel(self)
        body.addWidget(self.panel)
        body.addWidget(rail)
        v.addLayout(body, 1)                     # antes de mostrar nada: un widget suelto que se muestra es una ventana aparte
        self.show_panel(self.s["panel"])
        self.thumbs.setVisible(self.s["miniaturas"])
        return page

    def build_props(self):
        """Barra con el estilo del texto: aparece al escribir o al seleccionar un texto."""
        self.props = QWidget()
        self.props.setObjectName("props")
        self.props.setAttribute(Qt.WA_StyledBackground)
        h = QHBoxLayout(self.props)
        h.setContentsMargins(12, 5, 12, 5)
        h.setSpacing(6)
        self.p_font = QComboBox()
        for fam in core.FONTS:
            self.p_font.addItem(fam, fam)
            self.p_font.setItemData(self.p_font.count() - 1, QFont(fam), Qt.FontRole)
        self.p_size = QSpinBox(minimum=4, maximum=200, suffix=" pt")
        self.p_bold = QToolButton(text=tr('N'), checkable=True, toolTip=tr('Negrita'))
        f = self.p_bold.font()
        f.setBold(True)
        self.p_bold.setFont(f)
        self.p_italic = QToolButton(text=tr('C'), checkable=True, toolTip=tr('Cursiva'))
        f = self.p_italic.font()
        f.setItalic(True)
        self.p_italic.setFont(f)
        self.p_color = QToolButton(toolTip=tr('Color del texto'))
        self.p_color.setObjectName("swatch")
        self.p_color.clicked.connect(self.pick_color)
        self.p_align = []
        for i, (name, tip) in enumerate((("izquierda", tr('Alinear a la izquierda')), ("centro", tr('Centrar')), ("derecha", tr('Alinear a la derecha')))):
            b = self.tool_button(name, tip, lambda i=i: self.set_prop("align", i), check=True)
            self.p_align.append(b)
        self.p_list = self.tool_button("vinetas", tr('Viñetas: pone o quita «•» delante de cada línea'), self.toggle_bullets)
        self.p_replace = self.tool_button("reemplazar", tr('Poner otra imagen en su lugar'), self.replace_image, tr('Reemplazar imagen'))
        self.p_hint = label("", "dim")
        self.p_title = label(tr('Texto:'), "h3")
        h.addWidget(self.p_title)
        self.p_sep = separator()
        for w in (self.p_font, self.p_size, self.p_bold, self.p_italic, self.p_color, self.p_sep, *self.p_align, self.p_list, self.p_replace):
            h.addWidget(w)
        h.addSpacing(10)
        h.addWidget(self.p_hint, 1)
        self.p_delete = self.tool_button("borrar", tr('Borrar el elemento seleccionado'), lambda: self.canvas.delete_selected(), key=QKeySequence.Delete)
        h.addWidget(self.p_delete)
        self.p_font.currentIndexChanged.connect(lambda *_: self.set_prop("font", self.p_font.currentData()))
        self.p_size.valueChanged.connect(lambda v: self.set_prop("size", float(v)))
        self.p_bold.toggled.connect(lambda v: self.set_prop("bold", v))
        self.p_italic.toggled.connect(lambda v: self.set_prop("italic", v))
        self.props.hide()
        self.prop_target = None
        return self.props

    def shortcuts(self):
        # Cada tecla una sola vez: si dos atajos usan la misma (en Windows, Rehacer ya es Ctrl+Y), Qt no ejecuta ninguno.
        seen = set()
        for keys, fn in ((QKeySequence.Open, self.open_dialog), (QKeySequence.Save, self.save), (QKeySequence.SaveAs, self.save_as),
                         (QKeySequence.Undo, self.undo), ((QKeySequence.Redo, "Ctrl+Y", "Ctrl+Shift+Z"), self.redo),
                         ((QKeySequence.ZoomIn, "Ctrl+="), lambda: self.canvas.step_zoom(True)),
                         (QKeySequence.ZoomOut, lambda: self.canvas.step_zoom(False)), ("Ctrl+0", lambda: self.canvas.fit_width()),
                         ("Ctrl+P", self.print_doc), ("Ctrl+W", self.close_doc), ("Ctrl+K", self.open_settings),
                         ("Ctrl+Q", self.close), ("Ctrl+N", self.create_blank),
                         ("Ctrl+Tab", lambda: self.next_tab(1)), ("Ctrl+Shift+Tab", lambda: self.next_tab(-1)),
                         ("T", lambda: self.set_tool("texto")), ("E", lambda: self.set_tool("cambiar")), ("I", self.insert_image)):
            for key in keys if isinstance(keys, tuple) else (keys,):
                for seq in QKeySequence.keyBindings(key) if isinstance(key, QKeySequence.StandardKey) else [QKeySequence(key)]:
                    name = seq.toString()
                    if not name or name in seen:
                        continue
                    seen.add(name)
                    sc = QShortcut(seq, self)
                    sc.setContext(Qt.WindowShortcut)
                    sc.activated.connect(lambda fn=fn, plain=isinstance(key, str) and len(key) == 1: self.shortcut(fn, plain))

    def shortcut(self, fn, plain=False):
        if self.canvas.editing or plain and isinstance(QApplication.focusWidget(), (QLineEdit, QSpinBox)):
            return                                       # escribiendo: las letras son texto
        if plain and self.stack.currentIndex() != 1:
            return                                       # T, E, I solo con el PDF a la vista
        fn()

    # ---------- aspecto ----------
    def theme(self):
        """«claro» u «oscuro»; con «sistema», el que tenga Windows."""
        if self.s["tema"] != "sistema":
            return self.s["tema"]
        return "claro" if QGuiApplication.styleHints().colorScheme() == Qt.ColorScheme.Light else "oscuro"

    def apply_style(self):
        theme = self.theme()
        self.colors = style.colors(theme, self.s["accent"])
        QApplication.instance().setStyleSheet(style.qss(theme, self.s["accent"], core.DATA / "estilo", self.s["letra"]))
        for b, name in self.icons:
            b.setIcon(style.icon(name, self.colors["text"]))
        self.canvas.set_colors(self.colors)
        self.update_swatch()
        self.tabs.recolor(self.colors)
        self.welcome.recolor(self.colors)
        self.home.refresh()
        self.tools_page.refresh()

    def update_swatch(self):
        self.p_color.setStyleSheet(f"background: {self.current_style()['color']};")

    @staticmethod
    def doc_name(doc):
        return Path(doc.path).name if doc.path else tr('Sin título')

    def update_title(self):
        if self.doc:
            name = self.doc_name(self.doc)
            self.setWindowTitle(f"{'● ' if self.doc.dirty else ''}{name} — {core.APP}")
            self.tabs.rename(self.docs.index(self.doc), name, self.doc.path, self.doc.dirty)
        else:
            self.setWindowTitle(core.APP)
        self.tabs.setVisible(bool(self.docs))

    def bring_front(self, files=()):
        """Otro intento de abrir Modiffica: se pone al frente esta ventana y, si traía PDF, se abren aquí."""
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()
        if core.WIN:
            try:
                import ctypes
                ctypes.windll.user32.SetForegroundWindow(int(self.winId()))
            except Exception:
                pass
        modal = QApplication.activeModalWidget()
        if modal:                                # hay una ventana a medias (Preferencias, guardar…): primero esa
            modal.raise_()
            modal.activateWindow()
            if files:
                self.toast(tr('El PDF se abrirá en cuanto cierres esta ventana.'))
        self.open_files(files)

    def toast(self, text, *_):
        self.statusBar().showMessage(text, 8000)

    # ---------- abrir ----------
    def open_dialog(self):
        start = self.s.folder()
        paths, _f = QFileDialog.getOpenFileNames(self, tr('Abrir un PDF'), start, tr('Documentos PDF') + " (*.pdf)")
        for path in paths:
            self.open_path(path)

    def open_files(self, files):
        """Abre PDF que llegan de fuera (Windows, otro Modiffica), cada uno en su pestaña. Al elegir varios en el
        Explorador llegan de uno en uno y muy seguidos, así que hacen cola."""
        self.to_open += [f for f in files if os.path.isfile(f)]
        if self.to_open and not self.open_timer.isActive():
            self.open_timer.start(0)

    def open_next(self):
        if not self.to_open:
            return
        if QApplication.activeModalWidget() or QApplication.activePopupWidget() or QApplication.overrideCursor():
            return self.open_timer.start(200)    # hay algo a medias (guardar, una contraseña…): cambiar de PDF ahora lo estropearía
        path = self.to_open.pop(0)
        self.open_timer.start(0)
        self.open_path(path)

    def find_doc(self, path):
        """El PDF ya abierto que está en ese archivo, o None."""
        return next((d for d in self.docs if d.path and inicio.same(d.path, path)), None)

    def open_path(self, path):
        """Abre un PDF en una pestaña nueva; si ya estaba abierto, pasa a la suya."""
        path = os.path.abspath(path)
        already = self.find_doc(path)
        if already:
            return self.set_doc(already)
        try:
            doc = D.Document.open(path)
        except PermissionError:
            doc = self.ask_password(path)
            if not doc:
                return
        except FileNotFoundError:
            return QMessageBox.warning(self, core.APP, tr('Ese archivo ya no existe.'))
        except Exception:
            return QMessageBox.warning(self, core.APP, tr('No se pudo abrir: el archivo no es un PDF o está dañado.'))
        self.set_doc(doc)
        self.s.add_recent(path)
        self.s.put("carpeta", str(Path(path).parent))
        if doc.locked:
            self.toast(tr('Este PDF tenía contraseña. Al guardar, se guardará sin ella.'))

    def ask_password(self, path):
        text = tr('Este PDF está protegido. Escribe su contraseña:')
        while True:
            pw, ok = QInputDialog.getText(self, core.APP, text, QLineEdit.Password)
            if not ok:
                return None
            try:
                return D.Document.open(path, pw)
            except PermissionError:
                text = tr('Contraseña incorrecta. Inténtalo otra vez:')

    def set_doc(self, doc):
        """Pone un PDF a la vista, en una pestaña nueva si no la tenía. Con None los cierra todos, sin preguntar."""
        if doc and doc is self.doc:
            return self.show_doc()
        self.set_tool("cursor")                  # termina lo que se estuviera escribiendo, aún en el PDF de antes
        if doc is None:
            self.docs.clear()
            while self.tabs.count():
                self.tabs.removeTab(0)
        elif doc not in self.docs:
            self.docs.append(doc)
            self.tabs.add(self.doc_name(doc), doc.path, doc.dirty)
        if self.doc:
            self.doc.changed.disconnect(self.doc_changed)
        self.doc = doc
        if doc:
            doc.changed.connect(self.doc_changed)
        self.canvas.set_doc(doc)
        self.thumbs.fill(doc)
        self.refresh_comments()
        self.page_count.setText(f"/ {len(doc.pages)}" if doc else "/ 0")
        self.update_title()
        self.update_buttons()
        self.show_doc() if doc else self.show_home()

    def doc_changed(self, what):
        self.canvas.changed(what)
        if what in ("paginas", "contenido"):
            self.refresh_comments()
        if what == "paginas":
            self.thumbs.fill(self.doc)
            self.page_count.setText(f"/ {len(self.doc.pages)}")
            self.page_changed(max(0, self.canvas.current_index()))
        else:
            self.thumbs.timer.start()
        self.update_title()
        self.update_buttons()
        self.selection_changed(self.canvas.selected_items() and self.canvas.obj(self.canvas.selected_items()[0].oid))

    def update_buttons(self):
        has = self.doc is not None
        for b in (self.b_save, self.b_image, self.b_rl, self.b_rr, self.b_del, *self.tools.values(), *self.panel_tools.values(),
                  *self.pn_pages, self.pn_organize, self.pn_image, self.pn_replace, self.pn_header, self.pn_watermark,
                  *self.fill_tools.values(), *self.pn_marks, self.pn_sign, self.pn_initials, self.pn_stamp, *self.comment_tools.values(),
                  *self.measure_tools.values()):
            b.setEnabled(has)
        self.b_undo.setEnabled(has and bool(self.doc.undo_stack))
        self.b_redo.setEnabled(has and bool(self.doc.redo_stack))

    def thumb_image(self, key):
        """Miniatura de una página con lo añadido encima."""
        w, h = self.doc.size(key)
        s = THUMB_W / max(1, w)
        img = D.render_page(self.doc.page(key), s)
        rot = self.doc.entry(key)["rot"]
        objs = self.doc.objects(key)
        if objs:
            img = img.convertToFormat(QImage.Format_ARGB32)
            p = QPainter(img)
            pg = self.doc.page(key)
            for o in objs:
                d = pymupdf.Rect(o["rect"]) * pg.rotation_matrix
                p.drawImage(QRect(round(d.x0 * s), round(d.y0 * s), max(1, round(d.width * s)), max(1, round(d.height * s))),
                            D.render_obj(o, rot, s * 2))
            p.end()
        return img

    # ---------- herramientas ----------
    def set_tool(self, name):
        self.canvas.finish_edit()
        self.canvas.clear_text_selection()
        self.canvas.replace_next = False
        if name != "colocar":
            self.canvas.stop_placing()
        self.canvas.tool = name
        self.canvas.hide_highlight()
        self.canvas.show_fields(name == "campos")
        for k, b in (*self.tools.items(), *self.panel_tools.items(), *self.fill_tools.items(), *self.comment_tools.items()):
            b.setChecked(k == name)
        for k, b in self.measure_tools.items():
            b.setChecked(name == "medir" and k == self.s["medir_tipo"])
        if name != "medir":
            self.canvas.clear_measure()
        hints = {"texto": tr('Haz clic en la página donde quieras escribir.'),
                 "cambiar": tr('Haz clic en un texto o una imagen del PDF para cambiarlo.'),
                 "fecha": tr('Haz clic donde quieras poner la fecha de hoy.'),
                 "campos": tr('Haz clic en un campo del formulario (los recuadros de color) para rellenarlo.'),
                 "nota": tr('Haz clic donde quieras poner la nota.'),
                 "resaltar": tr('Arrastra sobre el texto para resaltarlo. Esc para terminar.'),
                 "subrayar": tr('Arrastra sobre el texto para subrayarlo. Esc para terminar.'),
                 "tachar": tr('Arrastra sobre el texto para tacharlo. Esc para terminar.'),
                 "dibujar": tr('Arrastra para dibujar. Esc para terminar.'),
                 "rect": tr('Arrastra para dibujar la forma. Esc para terminar.'), "ovalo": tr('Arrastra para dibujar la forma. Esc para terminar.'),
                 "linea": tr('Arrastra para dibujar la forma. Esc para terminar.'), "flecha": tr('Arrastra para dibujar la forma. Esc para terminar.'),
                 "medir": tr('Arrastra sobre la página para medir. Esc para terminar.')}
        if name in hints and self.doc:
            self.statusBar().showMessage(hints[name], 6000)
        self.selection_changed(None if name != "cursor" else self.current_selection())

    def current_selection(self):
        sel = self.canvas.selected_items() if self.doc else []
        return self.canvas.obj(sel[0].oid) if len(sel) == 1 else None

    def current_style(self):
        o = self.prop_target
        if o:
            return o
        s = self.s
        return dict(font=s["fuente"], size=float(s["tamano"]), color=s["color"], bold=s["negrita"], italic=s["cursiva"], align=s["alinear"])

    def selection_changed(self, o):
        self.prop_target = o if o and o.get("kind") == "texto" else None
        show_text = bool(self.prop_target) or self.canvas.tool in ("texto",)
        image = bool(o) and o.get("kind") == "imagen"
        self.props.setVisible(bool(self.doc) and (show_text or image))
        for w in (self.p_title, self.p_font, self.p_size, self.p_bold, self.p_italic, self.p_color, self.p_sep, *self.p_align, self.p_list):
            w.setVisible(show_text)
        self.p_replace.setVisible(image)
        self.p_delete.setVisible(bool(o))
        self.p_hint.setText(tr('Imagen seleccionada: arrástrala para moverla y usa la esquina para cambiar su tamaño (Mayús para deformarla).') if image else
                            tr('Doble clic en un texto para escribir en él.') if self.prop_target else "")
        st = self.current_style()
        for w in (self.p_font, self.p_size, self.p_bold, self.p_italic):
            w.blockSignals(True)
        self.p_font.setCurrentIndex(max(0, self.p_font.findData(st["font"])))
        self.p_size.setValue(round(st["size"]))
        self.p_bold.setChecked(st["bold"])
        self.p_italic.setChecked(st["italic"])
        for i, b in enumerate(self.p_align):
            b.setChecked(st["align"] == i)
        for w in (self.p_font, self.p_size, self.p_bold, self.p_italic):
            w.blockSignals(False)
        self.update_swatch()

    def set_prop(self, key, value):
        names = {"font": "fuente", "size": "tamano", "color": "color", "bold": "negrita", "italic": "cursiva", "align": "alinear"}
        self.s.put(names[key], int(value) if key == "size" else value)    # lo próximo que se escriba usará este estilo
        self.canvas.style_editor(**{key: value})                           # si se está escribiendo, se ve ya
        if self.prop_target and self.doc:
            o = self.doc.update(self.prop_target["id"], **{key: value})
            self.prop_target = o
        if key == "align":
            for i, b in enumerate(self.p_align):
                b.setChecked(value == i)
        self.update_swatch()

    def pick_color(self):
        c = QColorDialog.getColor(QColor(self.current_style()["color"]), self, tr('Color del texto'))
        if c.isValid():
            self.set_prop("color", c.name())

    def toggle_bullets(self):
        """Pone o quita las viñetas del texto que se está escribiendo o del texto elegido."""
        ed = self.canvas.editing
        if ed:
            box = ed["editor"]
            box.setPlainText(D.toggle_bullets(box.toPlainText()))
            cur = box.textCursor()
            cur.movePosition(cur.MoveOperation.End)
            box.setTextCursor(cur)
            box.setFocus()
        elif self.prop_target and self.doc:
            self.prop_target = self.doc.update(self.prop_target["id"], text=D.toggle_bullets(self.prop_target["text"]))

    def pick_image(self, title):
        """Pide una imagen. Devuelve (QImage, bytes) o None."""
        exts = " ".join(f"*.{e}" for e in IMAGE_EXT)
        path, _f = QFileDialog.getOpenFileName(self, title, self.s.folder(), tr('Imágenes') + f" ({exts})")
        if not path:
            return None
        img = QImage(path)
        if img.isNull():
            QMessageBox.warning(self, core.APP, tr('No se pudo abrir esa imagen.'))
            return None
        if path.lower().endswith((".png", ".jpg", ".jpeg")):
            return img, Path(path).read_bytes()
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        img.save(buf, "PNG")
        return img, bytes(buf.data())

    def replace_image(self):
        """Reemplaza la imagen elegida. Sin ninguna elegida, pide hacer clic en una imagen del PDF."""
        if not self.doc:
            return
        o = self.current_selection()
        if not o or o.get("kind") != "imagen":
            self.set_tool("cambiar")
            self.canvas.replace_next = True
            self.statusBar().showMessage(tr('Haz clic en la imagen que quieras reemplazar.'), 8000)
            return
        got = self.pick_image(tr('Reemplazar imagen'))
        if got:
            img, data = got
            self.doc.replace_image(o["id"], data, img.width(), img.height())
            self.canvas.select(o["id"])

    def insert_image(self):
        if not self.doc:
            return
        self.canvas.finish_edit()
        exts = " ".join(f"*.{e}" for e in IMAGE_EXT)
        path, _f = QFileDialog.getOpenFileName(self, tr('Insertar una imagen'), self.s.folder(), tr('Imágenes') + f" ({exts})")
        if path:
            img = QImage(path)
            if img.isNull():
                return QMessageBox.warning(self, core.APP, tr('No se pudo abrir esa imagen.'))
            data = Path(path).read_bytes() if path.lower().endswith((".png", ".jpg", ".jpeg")) else None
            self.insert_image_data(img, data)

    def insert_image_data(self, img, data=None):
        if data is None:                     # formatos que PyMuPDF no siempre entiende: se pasan a PNG
            buf = QBuffer()
            buf.open(QIODevice.WriteOnly)
            img.save(buf, "PNG")
            data = bytes(buf.data())
        key = self.canvas.current_key()
        if key is None:
            return
        page = self.canvas.items[key]
        pw, ph = page.rect().width(), page.rect().height()
        w = min(img.width() * .75, pw * .5)
        h = w * img.height() / max(1, img.width())
        if h > ph * .6:
            h = ph * .6
            w = h * img.width() / max(1, img.height())
        o = self.add_image_at(key, data, w, h)
        self.set_tool("cursor")
        self.canvas.select(o["id"])

    def add_image_at(self, key, data, w, h, center=None):
        """Pone una imagen de w × h puntos en la página, derecha tal como se ve. Sin `center`, en el centro de lo que se ve."""
        page = self.canvas.items[key]
        pg = self.doc.page(key)
        pw, ph = page.rect().width(), page.rect().height()
        if center is None:
            view = self.canvas.mapToScene(self.canvas.viewport().rect()).boundingRect()
            vis = page.mapRectFromScene(view).intersected(page.rect())
            center = (vis.center().x(), vis.center().y()) if not vis.isEmpty() else (pw / 2, ph / 2)
        cx = min(max(center[0], w / 2), pw - w / 2) if w < pw else pw / 2       # que no se salga de la página
        cy = min(max(center[1], h / 2), ph - h / 2) if h < ph else ph / 2
        d = pymupdf.Rect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        u = d * pg.derotation_matrix
        u.normalize()
        return self.doc.add(key, dict(kind="imagen", data=data, rect=[u.x0, u.y0, u.x1, u.y1], rot=self.doc.entry(key)["rot"]))

    # ---------- panel Editar ----------
    def show_panel(self, on, mode=None):
        """Muestra u oculta el panel de la derecha; `mode` elige cuál («editar», «rellenar»…)."""
        if mode:
            self.panel_mode = mode
            self.panel_stack.setCurrentIndex(panel.MODES.index(mode))
        self.panel.setVisible(on)
        for m, b in self.rail.items():
            b.setChecked(on and m == self.panel_mode)
        if on != self.s["panel"]:
            self.s.put("panel", on)

    def toggle_panel(self, mode):
        """Botón de la barrita: abre ese panel; si ya estaba abierto, lo oculta."""
        self.show_panel(not (self.panel.isVisible() and self.panel_mode == mode), mode)

    # ---------- medir ----------
    def open_measure(self):
        self.show_panel(True, "medir")
        self.set_measure(self.s["medir_tipo"])

    def set_measure(self, kind):
        self.s.put("medir_tipo", kind)
        self.set_tool("medir")

    def measured(self, text):
        """La medida de ahora (mientras se arrastra y al soltar) en el panel."""
        self.m_result.setText(text or tr('Arrastra sobre la página para medir.'))
        done = bool(text) and not (self.canvas.measure or {}).get("active")
        self.m_keep.setEnabled(done)
        self.m_copy.setEnabled(done)

    def copy_measure(self):
        m = self.canvas.measure
        if m and m["text"]:
            QApplication.clipboard().setText(m["text"])
            self.toast(tr('Medida copiada.'))

    # ---------- sellos ----------
    def stamp(self):
        """Elegir un sello y ponerlo con un clic."""
        if not self.doc:
            return
        self.canvas.finish_edit()
        dlg = sellos.StampDialog(self)
        if dlg.exec() != QDialog.Accepted:
            return
        data, w, h = dlg.result()
        self.set_tool("colocar")
        self.canvas.start_placing(data, w, h, tr('Haz clic donde quieras poner el sello. Luego puedes moverlo o cambiar su tamaño.'))

    # ---------- exportar ----------
    def export(self):
        """Exportar el PDF (con los cambios hechos) a imágenes, texto o Word."""
        if not self.doc:
            return
        self.canvas.finish_edit()
        dlg = exportar.ExportDialog(self)
        if dlg.exec() != QDialog.Accepted:
            return
        opt = dlg.value()
        self.last_export = opt["fmt"]
        fmt = opt["fmt"]
        stem = Path(self.doc.path).stem if self.doc.path else Path(getattr(self.doc, "suggest", None) or tr('Documento')).stem
        folder = Path(self.doc.path).parent if self.doc.path else Path(self.s.folder())
        if self.s["carpeta_fija"] and os.path.isdir(self.s["carpeta_fija"]):
            folder = Path(self.s["carpeta_fija"])
        kinds = {"png": tr('Imagen PNG') + " (*.png)", "jpg": tr('Imagen JPG') + " (*.jpg *.jpeg)",
                 "txt": tr('Texto') + " (*.txt)", "docx": tr('Documento de Word') + " (*.docx)"}
        path, _f = QFileDialog.getSaveFileName(self, tr('Exportar como'), str(folder / f"{stem}.{fmt}"), kinds[fmt])
        if not path:
            return
        if not path.lower().endswith("." + fmt) and not (fmt == "jpg" and path.lower().endswith(".jpeg")):
            path += "." + fmt
        done = self.export_to(opt, path)
        if not done:
            return
        text = trf('Exportado: {0}', Path(done[0]).name) if len(done) == 1 else trf('{0} imágenes exportadas en {1}', len(done), Path(path).parent)
        self.exported(tr('Exportar un PDF'), done, text)

    def exported(self, title, done, text):
        """Avisa de que ya está guardado y deja abrirlo o verlo en su carpeta."""
        box = QMessageBox(QMessageBox.Information, title, text, parent=self)
        opn = box.addButton(tr('Abrir'), QMessageBox.AcceptRole) if len(done) == 1 else None
        show = box.addButton(tr('Mostrar en la carpeta'), QMessageBox.ActionRole)
        box.addButton(tr('Cerrar'), QMessageBox.RejectRole)
        box.exec()
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        if opn is not None and box.clickedButton() is opn:
            QDesktopServices.openUrl(QUrl.fromLocalFile(done[0]))
        elif box.clickedButton() is show:
            inicio.show_in_folder(done[0])

    def progress(self, text, parent=None):
        return Progress(parent or self, text, 1)

    def plain_text(self, paths=()):
        """«Convertir a solo texto»: con esos archivos, con el PDF abierto (y sus cambios) o eligiéndolos."""
        dlg = solotexto.TextDialog(self)
        if paths:
            entries = [solotexto.Entry(Path(p).name, os.path.abspath(p)) for p in paths]
        elif self.doc:
            self.canvas.finish_edit()
            name = Path(self.doc.path or getattr(self.doc, "suggest", None) or tr('Documento') + ".pdf").name
            entries = [solotexto.Entry(name, data=self.doc.build().tobytes())]
        else:
            entries = None
        QTimer.singleShot(0, lambda: dlg.add(entries) if entries else dlg.pick())
        dlg.exec()

    def export_to(self, opt, path):
        """Hace la exportación (sin preguntar nada), con barra de progreso. Devuelve los archivos creados, o None si no se
        pudo o se canceló."""
        fmt = opt["fmt"]
        QApplication.setOverrideCursor(Qt.WaitCursor)
        pdf, error = self.doc.build(), None
        pages = exportar.page_range(pdf, opt["first"], opt["last"])
        bar = Progress(self, tr('Exportando…'), len(pages))
        try:
            if fmt in ("png", "jpg"):
                done = exportar.export_images(pdf, str(Path(path).parent), Path(path).stem, fmt, opt["dpi"], pages, bar)
            elif fmt == "txt":
                exportar.export_text(pdf, path, pages, bar)
                done = [path]
            else:
                exportar.export_docx(pdf, path, pages, bar)
                done = [path]
        except exportar.Cancelado:
            done = None
        except (OSError, RuntimeError) as e:
            error = e
        finally:
            bar.close()
            pdf.close()
            QApplication.restoreOverrideCursor()
        if error is not None:
            QMessageBox.warning(self, core.APP, tr('No se pudo exportar: el archivo está abierto en otro programa o no tienes permiso.') + f"\n\n{error}")
            return None
        if done is None:
            self.statusBar().showMessage(tr('Exportación cancelada.'), 4000)
            return None
        self.s.put("carpeta", str(Path(path).parent))
        return done

    # ---------- comentarios ----------
    def open_comments(self):
        self.show_panel(True, "comentar")
        self.set_tool("cursor")
        self.refresh_comments()

    @staticmethod
    def kind_name(kind):
        return {"nota": tr('Nota'), "texto": tr('Texto'), "resaltar": tr('Resaltado'), "subrayar": tr('Subrayado'), "tachar": tr('Tachado'),
                "dibujo": tr('Dibujo'), "rect": tr('Rectángulo'), "ovalo": tr('Óvalo'), "linea": tr('Línea'), "flecha": tr('Flecha'),
                "sello": tr('Sello'), "medida": tr('Medida')}.get(kind, tr('Nota'))

    KIND_ICONS = {"nota": "nota", "texto": "texto", "resaltar": "resaltar", "subrayar": "subrayar", "tachar": "tachar",
                  "dibujo": "lapiz", "rect": "rectangulo", "ovalo": "ovalo", "linea": "linea", "flecha": "flecha", "sello": "sello", "medida": "medir"}

    def refresh_comments(self):
        """La lista «Comentarios de este PDF» del panel."""
        lst = self.c_list
        lst.clear()
        if not self.doc:
            return
        dim = self.colors["dim"] if hasattr(self, "colors") else "#888"
        for c in self.doc.comments():
            title = trf('Página {0} · {1}', c["page"] + 1, self.kind_name(c["kind"]))
            it = QListWidgetItem(style.icon(self.KIND_ICONS.get(c["kind"], "nota"), dim), title + ("\n" + c["text"] if c["text"] else ""))
            it.setData(Qt.UserRole, c)
            it.setToolTip(c["text"] or title)
            lst.addItem(it)
        if not lst.count():
            it = QListWidgetItem(tr('Aún no hay comentarios. Elige una herramienta de arriba.'))
            it.setFlags(Qt.NoItemFlags)
            lst.addItem(it)

    def go_to_comment(self, it):
        c = it.data(Qt.UserRole)
        if c:
            self.canvas.go_to(c["page"])

    def edit_comment_item(self, it):
        c = it.data(Qt.UserRole)
        if c:
            self.edit_comment(c["key"], c)

    def edit_comment(self, key, c):
        text, ok = QInputDialog.getMultiLineText(self, tr('Comentario'), tr('Texto del comentario:'), c["text"])
        if ok and text != c["text"]:
            self.doc.set_comment(key, c["xref"], text.strip())

    def comment_list_menu(self, pos):
        it = self.c_list.itemAt(pos)
        c = it.data(Qt.UserRole) if it else None
        if not c:
            return
        m = QMenu(self)
        m.addAction(tr('Ir a la página'), lambda: self.canvas.go_to(c["page"]))
        m.addAction(tr('Editar el texto del comentario…'), lambda: self.edit_comment(c["key"], c))
        m.addAction(tr('Borrar comentario'), lambda: self.doc.delete_comment(c["key"], c["xref"]))
        m.exec(self.c_list.viewport().mapToGlobal(pos))

    # ---------- rellenar y firmar ----------
    def open_fill(self):
        """Abre el panel «Rellenar y firmar»; si el PDF es un formulario, ya listo para rellenar sus campos."""
        self.show_panel(True, "rellenar")
        if self.doc and self.doc.has_fields():
            self.set_tool("campos")

    def fill_fields(self):
        if not self.doc:
            return
        self.show_panel(True, "rellenar")
        if not self.doc.has_fields():
            self.set_tool("texto")
            self.toast(tr('Este PDF no tiene campos de formulario: haz clic donde quieras escribir.'))
            return
        self.set_tool("campos")

    def put_mark(self, kind):
        """Marca ✓, ✗ o ● del color del texto nuevo: se pone donde se haga clic."""
        if not self.doc:
            return
        data = relleno.png(relleno.mark_image(kind, self.s["color"]))
        size = max(8.0, float(self.s["tamano"]))
        self.set_tool("colocar")
        self.canvas.start_placing(data, size, size, tr('Haz clic donde quieras poner la marca. Esc para cancelar.'))

    def sign(self, kind="firma", new=False):
        """Pone la firma (o las iniciales) guardada donde se haga clic. Si no hay ninguna, o con `new`, primero se crea."""
        if not self.doc:
            return
        self.canvas.finish_edit()
        data = None if new else relleno.saved(kind)
        if data is None:
            dlg = relleno.SignatureDialog(self, kind)
            if dlg.exec() != QDialog.Accepted:
                return
            data, w, h = dlg.result()
        else:
            img = QImage.fromData(data)
            w, h = img.width(), img.height()
        width = 54.0 if kind == "iniciales" else 150.0          # puntos: 1,9 cm y 5,3 cm
        height = width * h / max(1, w)
        if height > width * .6 and kind != "iniciales":         # firmas muy altas: que no ocupen media página
            height = width * .6
            width = height * w / max(1, h)
        self.set_tool("colocar")
        self.canvas.start_placing(data, width, height, tr('Haz clic donde quieras poner la firma. Luego puedes moverla o cambiar su tamaño.')
                                  if kind == "firma" else tr('Haz clic donde quieras poner las iniciales.'))

    def forget_signatures(self):
        box = QMessageBox(QMessageBox.Question, core.APP, tr('¿Borrar la firma y las iniciales guardadas? Las que ya están puestas en tus PDF no cambian.'), parent=self)
        yes = box.addButton(tr('Borrar'), QMessageBox.AcceptRole)
        box.addButton(tr('Cancelar'), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is yes:
            relleno.forget("firma")
            relleno.forget("iniciales")
            self.toast(tr('Firma e iniciales borradas.'))

    def header_footer(self):
        if not self.doc:
            return
        self.canvas.finish_edit()
        self.set_tool("cursor")
        dlg = encabezado.HeaderFooterDialog(self, getattr(self, "last_hf", None))
        if dlg.exec() != QDialog.Accepted:
            return
        hf = dlg.value()
        self.last_hf = hf                     # la próxima vez se abre con lo mismo
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            n = self.doc.add_header_footer(hf)
        finally:
            QApplication.restoreOverrideCursor()
        if n:
            self.toast(trf('Encabezado y pie añadidos en {0} páginas. Puedes quitarlos con Ctrl+Z.', n) if n > 1 else
                       tr('Encabezado y pie añadidos. Puedes quitarlos con Ctrl+Z.'))

    def watermark(self):
        if not self.doc:
            return
        self.canvas.finish_edit()
        self.set_tool("cursor")
        dlg = marca.WatermarkDialog(self, getattr(self, "last_wm", None))
        if dlg.exec() != QDialog.Accepted:
            return
        wm = dlg.value()
        self.last_wm = wm                     # la próxima vez se abre con lo mismo
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            n = self.doc.add_watermark(wm)
        finally:
            QApplication.restoreOverrideCursor()
        if n:
            self.toast(trf('Marca de agua puesta en {0} páginas. Puedes quitarla con Ctrl+Z.', n) if n > 1 else
                       tr('Marca de agua puesta. Puedes quitarla con Ctrl+Z.'))

    def organize_pages(self):
        """Las páginas se organizan en las miniaturas: se muestran y se explica cómo."""
        self.thumbs.show()
        self.thumbs.setFocus()
        self.statusBar().showMessage(tr('Arrastra las miniaturas para cambiar el orden. Clic derecho para girar o borrar; Ctrl o Mayús para elegir varias.'), 8000)

    # ---------- páginas ----------
    def target_pages(self):
        keys = self.thumbs.selected_keys()
        if not keys:
            k = self.canvas.current_key()
            keys = [k] if k is not None else []
        return keys

    def rotate(self, delta):
        if self.doc:
            self.canvas.finish_edit()
            self.doc.rotate(set(self.target_pages()), delta)

    def delete_pages(self):
        if not self.doc:
            return
        keys = self.target_pages()
        if not keys:
            return
        self.canvas.finish_edit()
        if not self.doc.delete(set(keys)):
            QMessageBox.information(self, core.APP, tr('Un PDF necesita al menos una página: no se pueden borrar todas.'))
        else:
            self.toast(tr('Página borrada. Puedes deshacerlo con Ctrl+Z.') if len(keys) == 1 else
                       trf('{0} páginas borradas. Puedes deshacerlo con Ctrl+Z.', len(keys)))

    def thumbs_moved(self):
        if self.doc:
            self.doc.reorder(self.thumbs.keys())

    def page_changed(self, idx):
        if not self.doc:
            return
        self.page_box.setText(str(idx + 1))
        if self.thumbs.currentRow() != idx and len(self.thumbs.selectedItems()) <= 1:
            self.thumbs.blockSignals(True)
            self.thumbs.setCurrentRow(idx, QItemSelectionModel_Current())
            self.thumbs.blockSignals(False)
            self.thumbs.scrollToItem(self.thumbs.item(idx))

    def jump(self):
        try:
            self.canvas.go_to(int(self.page_box.text()) - 1)
        except ValueError:
            pass
        self.canvas.setFocus()

    def undo(self):
        if self.doc:
            self.canvas.finish_edit()
            self.doc.undo()

    def redo(self):
        if self.doc:
            self.canvas.finish_edit()
            self.doc.redo()

    # ---------- guardar ----------
    def save(self):
        if not self.doc:
            return False
        self.canvas.finish_edit()
        if not self.doc.path:
            return self.save_as()
        if self.breaks_signature():
            how = self.ask_signed(True)
            if how != "guardar":
                return how == "copia" and self.save_as(asked=True)
        return self.write(self.doc.path)

    def save_as(self, asked=False):
        if not self.doc:
            return False
        self.canvas.finish_edit()
        if not asked and self.breaks_signature() and self.ask_signed(False) != "guardar":
            return False
        if self.doc.path:
            base = Path(self.doc.path)
            suggest = str(base.with_name(base.stem + tr(' (editado)') + ".pdf"))
        else:                                # PDF nuevo (creado o combinado): aún no tiene nombre
            folder = Path(self.s.folder())
            suggest = str(folder / (getattr(self.doc, "suggest", None) or tr('Documento') + ".pdf"))
        path, _f = QFileDialog.getSaveFileName(self, tr('Guardar como'), suggest, tr('Documentos PDF') + " (*.pdf)")
        if not path:
            return False
        if not path.lower().endswith(".pdf"):
            path += ".pdf"
        if self.find_doc(path) not in (None, self.doc):
            QMessageBox.warning(self, core.APP, tr('Ese archivo está abierto en otra pestaña. Ciérrala o guarda con otro nombre.'))
            return False
        return self.write(path)

    def untouched(self):
        """El archivo ya está tal como se ve: no hace falta volver a escribirlo (y así no se estropea su firma digital).
        Los que tenían contraseña sí se escriben, porque se guardan sin ella."""
        d = self.doc
        return bool(d.path) and not d.dirty and not d.locked and os.path.isfile(d.path)

    def breaks_signature(self):
        return self.doc.signed and not self.untouched()

    def ask_signed(self, copy):
        """Avisa de que la firma digital dejará de valer. Devuelve "guardar", "copia" o "" (cancelar)."""
        box = QMessageBox(QMessageBox.Warning, core.APP, tr('Este PDF tiene una firma digital. Si guardas los cambios, la firma dejará de valer.'), parent=self)
        if copy:
            box.setInformativeText(tr('Para conservar el PDF firmado tal como está, guarda los cambios en una copia.'))
        other = box.addButton(tr('Guardar en una copia…'), QMessageBox.AcceptRole) if copy else None
        yes = box.addButton(tr('Guardar de todos modos'), QMessageBox.DestructiveRole if copy else QMessageBox.AcceptRole)
        no = box.addButton(tr('Cancelar'), QMessageBox.RejectRole)
        box.setDefaultButton(other or yes)
        box.setEscapeButton(no)
        box.exec()
        hit = box.clickedButton()
        return "guardar" if hit is yes else "copia" if copy and hit is other else ""

    def write(self, path):
        QApplication.setOverrideCursor(Qt.WaitCursor)
        self.statusBar().showMessage(tr('Guardando…'))
        QApplication.processEvents(QEventLoop.ExcludeUserInputEvents)      # que se vea el aviso antes de empezar
        try:
            same = os.path.isfile(path) and bool(self.doc.path) and os.path.isfile(self.doc.path) and os.path.samefile(path, self.doc.path)
            if not (same and self.untouched()):
                self.keep_copy(path)
                if self.doc.signed and self.untouched():       # sin cambios: se copia tal cual y la firma sigue valiendo
                    shutil.copy2(self.doc.path, path)
                    self.doc.path = path
                    self.doc.changed.emit("estado")
                else:
                    self.doc.save(path)
                self.doc.copied = path       # lo que hay ahora en el archivo ya es de este Modiffica: no hace falta otra copia
        except PermissionError:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, core.APP, tr('No se pudo guardar: el archivo está abierto en otro programa o no tienes permiso. Ciérralo o usa «Guardar como».'))
            return False
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.warning(self, core.APP, tr('No se pudo guardar el PDF.') + f"\n\n{e}")
            return False
        QApplication.restoreOverrideCursor()
        self.statusBar().clearMessage()
        self.s.add_recent(path)
        self.update_title()
        self.toast(trf('Guardado en {0}', path))
        return True

    def keep_copy(self, path):
        """Con la preferencia «copia_antes», antes de cambiar un PDF por primera vez se guarda el original junto a él."""
        if not self.s["copia_antes"] or not os.path.isfile(path) or getattr(self.doc, "copied", None) == path:
            return
        p = Path(path)
        dest = p.with_name(p.stem + ' (original)' + p.suffix)
        n = 2
        while dest.exists():
            dest = p.with_name(f"{p.stem} (original {n}){p.suffix}")
            n += 1
        shutil.copy2(p, dest)

    def can_leave(self, doc):
        """Antes de cerrar un PDF: si tiene cambios, lo pone a la vista y pregunta. False si no hay que cerrarlo."""
        self.canvas.finish_edit()
        if not doc.dirty:
            return True
        self.set_doc(doc)
        box = QMessageBox(QMessageBox.Question, core.APP, trf('¿Guardar los cambios de «{0}» antes de cerrarlo?', self.doc_name(doc)), parent=self)
        yes = box.addButton(tr('Guardar'), QMessageBox.AcceptRole)
        no = box.addButton(tr('No guardar'), QMessageBox.DestructiveRole)
        box.addButton(tr('Cancelar'), QMessageBox.RejectRole)
        box.setDefaultButton(yes)
        box.exec()
        if box.clickedButton() is yes:
            return self.save()
        return box.clickedButton() is no

    def closeEvent(self, e):
        if all(self.can_leave(d) for d in list(self.docs)):
            e.accept()
        else:
            e.ignore()

    # ---------- arrastrar archivos ----------
    def dragEnterEvent(self, e):
        urls = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if urls and (urls[0].lower().endswith(".pdf") or self.doc and urls[0].lower().rsplit(".", 1)[-1] in IMAGE_EXT
                     or urls[0].lower().rsplit(".", 1)[-1] in leer.EXTENSIONS):
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if not paths:
            return
        path = paths[0]
        if path.lower().endswith(".pdf"):
            self.open_files([p for p in paths if p.lower().endswith(".pdf")])
        elif path.lower().rsplit(".", 1)[-1] in leer.EXTENSIONS:      # un Word, un Excel…: solo se le puede sacar el texto
            QTimer.singleShot(0, lambda: self.plain_text(paths))
        elif self.doc:
            img = QImage(path)
            if not img.isNull():
                self.insert_image_data(img, Path(path).read_bytes() if path.lower().endswith((".png", ".jpg", ".jpeg")) else None)

    # ---------- ajustes ----------
    def open_settings(self, check=False, page=None):
        from .preferencias import PrefsDialog
        dlg = PrefsDialog(self, "actualizar" if check else page)
        if check:
            QTimer.singleShot(0, dlg.check)
        dlg.exec()

    def set_theme(self, theme):
        self.s.put("tema", theme)
        self.apply_style()

    def show_keys(self):
        keys = [("Ctrl+O", tr('Abrir un PDF')), ("Ctrl+S", tr('Guardar')), ("Shift+Ctrl+S", tr('Guardar como')),
                ("Ctrl+P", tr('Imprimir')), ("Ctrl+W", tr('Cerrar el PDF')), ("Ctrl+N", tr('PDF en blanco')),
                ("Ctrl+Tab", tr('Pasar a la pestaña siguiente')), ("Ctrl+Shift+Tab", tr('Pasar a la pestaña anterior')),
                ("Ctrl+Z", tr('Deshacer')), ("Ctrl+Y", tr('Rehacer')), ("T", tr('Añadir texto')), ("E", tr('Cambiar texto')),
                ("I", tr('Insertar una imagen')), ("Supr", tr('Borrar el elemento seleccionado')), ("Esc", tr('Seleccionar y mover')),
                ("Ctrl+C", tr('Copiar el texto elegido del PDF')), ("Ctrl+A", tr('Elegir todo el texto de la página')),
                ("Ctrl++ / Ctrl+-", tr('Acercar / alejar')), ("Ctrl+0", tr('Ajustar al ancho')), ("Ctrl+K", tr('Preferencias')),
                ("Ctrl+Q", tr('Salir de la aplicación'))]
        native = lambda k: QKeySequence(k).toString(QKeySequence.NativeText) if "/" not in k and k != "Supr" else k
        text = "\n".join(f"{native(k)}\t{what}" for k, what in keys)
        QMessageBox.information(self, tr('Atajos de teclado'), text)

    # ---------- inicio y pestañas ----------
    def show_home(self):
        self.canvas.finish_edit()
        self.home.refresh()
        self.show_page(0)
        self.statusBar().clearMessage()

    def show_doc(self):
        if not self.doc:
            return self.show_home()
        self.show_page(1)

    def show_page(self, i):
        """0 inicio, 1 el PDF, 2 «Todas las herramientas». La barra de bienvenida solo sale en el inicio."""
        self.stack.setCurrentIndex(i)
        self.b_home.setChecked(i == 0)
        self.b_settings.setVisible(i != 0)       # en el inicio, el engranaje está abajo a la izquierda
        self.tabs.show_as(self.docs.index(self.doc) if self.doc else -1, i == 1)
        self.b_tools.setChecked(i == 2)
        self.welcome.setVisible(i == 0 and self.s["bienvenida"])

    def show_welcome(self, on):
        self.s.put("bienvenida", on)
        self.welcome.setVisible(on and self.stack.currentIndex() == 0)
        if not on:
            self.toast(tr('Barra de bienvenida oculta. Puedes volver a mostrarla en Preferencias → General.'))

    # ---------- «Todas las herramientas» ----------
    def show_tools(self, text=""):
        self.canvas.finish_edit()
        if self.stack.currentIndex() != 2:
            self.before_tools = self.stack.currentIndex()
        self.tools_page.refresh()
        self.tools_page.search.setText(text)
        self.show_page(2)
        self.tools_page.search.setFocus()
        self.tools_page.search.end(False)

    def hide_tools(self):
        self.show_doc() if self.before_tools == 1 and self.doc else self.show_home()

    def run_tool(self, tool):
        """Usa una herramienta. Si necesita un PDF y no hay ninguno abierto, primero se elige uno."""
        if tool.needs_doc:
            if not self.doc:
                self.open_dialog()
                if not self.doc:
                    return
            self.show_doc()
        else:
            self.hide_tools()
        tool.run(self)

    def create_menu(self):
        """«Crear un PDF»: a partir de imágenes o en blanco."""
        from PySide6.QtGui import QCursor
        m = QMenu(self)
        m.addAction(tr('PDF a partir de imágenes…'), self.create_from_images)
        m.addAction(tr('PDF en blanco'), self.create_blank)
        m.exec(QCursor.pos())

    def next_tab(self, step):
        """Ctrl+Tab: la pestaña siguiente (o la anterior), dando la vuelta al llegar al final."""
        if self.doc:
            self.set_doc(self.docs[(self.docs.index(self.doc) + step) % len(self.docs)])

    def close_doc(self):
        if self.doc:
            self.close_docs([self.doc])

    def close_docs(self, docs):
        """Cierra esas pestañas, preguntando por las que tengan cambios. Con «Cancelar» no se cierran las que faltan."""
        for doc in docs:
            seen, page = self.doc, self.stack.currentIndex()
            if not self.can_leave(doc):
                return
            i = self.docs.index(doc)
            if len(self.docs) == 1:
                self.set_doc(None)
                return
            if seen is doc:                      # al cerrar la que se ve, se pasa a la de al lado
                seen = self.docs[i + 1 if i + 1 < len(self.docs) else i - 1]
            self.set_doc(seen)
            del self.docs[i]
            self.tabs.removeTab(i)
            self.show_page(page)                 # si se estaba en el inicio, se sigue en él

    # ---------- crear PDF nuevos ----------
    def new_doc(self, data, suggest):
        doc = D.Document(data)
        doc.dirty = True                     # aún no está guardado: al cerrar se pregunta
        doc.suggest = suggest
        self.set_doc(doc)
        self.update_title()

    def create_blank(self):
        self.new_doc(D.blank_pdf(), tr('Documento') + ".pdf")

    def create_from_images(self):
        exts = " ".join(f"*.{e}" for e in IMAGE_EXT)
        paths, _f = QFileDialog.getOpenFileNames(self, tr('Crear un PDF a partir de imágenes'), self.s.folder(),
                                                 tr('Imágenes') + f" ({exts})")
        if not paths:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            images, bad = [], []
            for p in paths:
                got = image_for_pdf(p)
                (images.append(got) if got else bad.append(Path(p).name))
            data = D.images_pdf(images) if images else None
        finally:
            QApplication.restoreOverrideCursor()
        self.s.put("carpeta", str(Path(paths[0]).parent))
        if bad:
            QMessageBox.warning(self, core.APP, tr('No se pudieron abrir estas imágenes:') + "\n" + "\n".join(bad))
        if data:
            self.new_doc(data, (Path(paths[0]).stem if len(paths) == 1 else tr('Imágenes')) + ".pdf")

    def combine(self):
        dlg = inicio.CombineDialog(self)
        QTimer.singleShot(0, dlg.add)
        if dlg.exec() != QDialog.Accepted:
            return
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            data = D.combine_pdfs(dlg.paths())
        except PermissionError as e:
            QApplication.restoreOverrideCursor()
            return QMessageBox.warning(self, core.APP, trf('«{0}» tiene contraseña. Ábrelo, guárdalo sin contraseña y vuelve a combinar.', Path(str(e)).name))
        except Exception:
            QApplication.restoreOverrideCursor()
            return QMessageBox.warning(self, core.APP, tr('No se pudieron combinar: alguno de los archivos no es un PDF o está dañado.'))
        QApplication.restoreOverrideCursor()
        self.new_doc(data, tr('Combinado') + ".pdf")

    # ---------- imprimir ----------
    def print_doc(self):
        if not self.doc:
            return
        from PySide6.QtPrintSupport import QPrintDialog, QPrinter
        self.canvas.finish_edit()
        n = len(self.doc.pages)
        pr = QPrinter(QPrinter.HighResolution)
        pr.setDocName(Path(self.doc.path).name if self.doc.path else core.APP)
        dlg = QPrintDialog(pr, self)
        dlg.setMinMax(1, n)
        if dlg.exec() != QDialog.Accepted:
            return
        first, last = 1, n
        if pr.printRange() == QPrinter.PageRange and pr.fromPage() > 0:
            first, last = pr.fromPage(), min(n, pr.toPage() or n)
        QApplication.setOverrideCursor(Qt.WaitCursor)
        bar = Progress(self, tr('Imprimiendo…'), last - first + 1)
        try:
            print_pdf(self.doc.build(), pr, first, last, bar)
        finally:
            bar.close()
            QApplication.restoreOverrideCursor()

    def leave_for(self, program, args):
        """Cierra Modiffica y abre otro programa (el instalador o la versión nueva)."""
        self.left = True                         # que al cerrar no se instale nada más por detrás
        for doc in self.docs:
            doc.dirty = False
        if getattr(self, "unica", None):
            self.unica.cerrar()                  # que la versión nueva no crea que este sigue abierto
        QProcess.startDetached(program, args, str(Path.home()))
        QApplication.instance().quit()


class Progress:
    """Barra de progreso con «Cancelar» para lo que va página a página (exportar, imprimir).
    Solo sale si tarda más de medio segundo. Llamarla con (k, n) devuelve False si se ha cancelado."""

    def __init__(self, parent, text, n):
        self.dlg = QProgressDialog(text, tr('Cancelar'), 0, max(1, n), parent)
        self.dlg.setWindowTitle(core.APP)
        self.dlg.setWindowModality(Qt.WindowModal)
        self.dlg.setMinimumDuration(500)
        self.dlg.setAutoReset(False)
        self.dlg.setValue(0)

    def __call__(self, k, n):
        self.dlg.setMaximum(max(1, n))
        self.dlg.setValue(min(k, self.dlg.maximum()))
        QApplication.processEvents()
        return not self.dlg.wasCanceled()

    def close(self):
        self.dlg.close()
        self.dlg.deleteLater()


def image_for_pdf(path):
    """(ancho, alto, bytes) de una imagen lista para meterla en un PDF, ya girada según su EXIF. None si no se puede leer."""
    from PySide6.QtGui import QImageReader, QImageIOHandler
    r = QImageReader(path)
    r.setAutoTransform(True)
    img = r.read()
    if img.isNull():
        return None
    raw = path.lower().endswith((".png", ".jpg", ".jpeg"))
    if raw and r.transformation() == QImageIOHandler.TransformationNone:
        return img.width(), img.height(), Path(path).read_bytes()
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    if img.hasAlphaChannel():
        img.save(buf, "PNG")
    else:
        img.save(buf, "JPG", 92)
    return img.width(), img.height(), bytes(buf.data())


def print_pdf(pdf, printer, first, last, progress=None):
    """Imprime las páginas first..last (desde 1) de un PDF de PyMuPDF, cada una ajustada al papel.
    `progress(k, n)` dice por dónde va; si devuelve False, se cancela lo que queda."""
    p = QPainter(printer)
    try:
        dpi = min(printer.resolution(), 300)
        area = QRect(0, 0, printer.width(), printer.height())
        for i in range(first - 1, last):
            if progress is not None and not progress(i - first + 1, last - first + 1):
                printer.abort()
                break
            if i > first - 1:
                printer.newPage()
            img = D.render_page(pdf[i], dpi / 72)
            size = img.size().scaled(area.size(), Qt.KeepAspectRatio)
            target = QRect(0, 0, size.width(), size.height())
            target.moveCenter(area.center())
            p.drawImage(target, img)
    finally:
        p.end()
        pdf.close()


def main():
    if core.WIN and not core.TIENDA:             # en la Store, el nombre para la barra de tareas lo pone el paquete
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("TallerAdam.Modiffica")
    app = QApplication(sys.argv)
    app.setApplicationName(core.APP)
    app.setOrganizationName(core.BRAND)
    app.setStyle("Fusion")
    from PySide6.QtCore import QLibraryInfo, QTranslator

    def poner_qt():                          # botones y ventanas propias de Qt (p. ej. elegir color) en el idioma elegido
        qt_tr = QTranslator(app)
        if qt_tr.load(f"qtbase_{idioma.LANG}", QLibraryInfo.path(QLibraryInfo.TranslationsPath)):
            app.installTranslator(qt_tr)
    unica = None
    try:
        from . import unica as U
        with U.turno():                          # con varios PDF elegidos en el Explorador arrancan varios Modiffica a la vez
            # Tras actualizar, el Modiffica viejo aún se está cerrando: la versión nueva no le pasa nada, abre su ventana.
            if "--actualizado" not in sys.argv and U.avisar():
                return 0                         # ya estaba abierto: se ha traído al frente (con el PDF, si venía uno)
            unica = U.Servidor(app)
    except Exception:                            # si algo falla aquí, mejor abrir otra ventana que no abrir ninguna
        unica = None
    if update_on_start():                        # con la ventana de otro Modiffica abierta ya habría salido arriba
        if unica:
            unica.cerrar()
        return 0                                 # se abre la versión nueva en su lugar
    early = []                                   # si alguien abre Modiffica otra vez durante la animación
    if unica:
        def wait(files):
            early.extend(files)
        unica.pedido.connect(wait)
    from . import arranque, elegir_idioma
    if elegir_idioma.toca(core.Settings()):
        elegir_idioma.preguntar()                 # antes que nada: la animación y la ventana ya salen en el idioma elegido
    poner_qt()
    # La primera vez, el logo sale antes que la ventana, que se prepara mientras se mueve. Las demás, la ventana directamente.
    splash = arranque.start() if arranque.toca(core.Settings()) else None
    w = Window()
    w.unica = unica
    if unica:
        unica.pedido.disconnect(wait)
        unica.pedido.connect(w.bring_front)
    try:
        if not core.TIENDA:
            from .updater import Updater
            w.updater = Updater(w)
            w.updater.found.connect(lambda: w.b_update.setVisible(bool(w.updater.new)))
    except Exception:
        w.updater = None
    splash = arranque.wait(splash)               # la ventana sale cuando acaba la animación (si la hay)
    w.show()
    if splash is not None:
        splash.finish()                      # y se desvanece encima de ella
    try:
        from . import recuento
        w.recuento = recuento.Recuento(w)
    except Exception:                        # sin recuento, Modiffica funciona igual
        w.recuento = None
    try:
        from . import familia
        espera = arranque.TOTAL - arranque.OUT + 400     # cuando ya ha terminado la animación del logo
        if w.recuento and not w.s["recuento"]:
            QTimer.singleShot(espera, lambda: recuento.preguntar(w))    # una ventana cada vez: el otro aviso, al abrir otro día
        elif not abrir_con(w, unica, espera) and familia.toca(w.s):
            QTimer.singleShot(espera, lambda: familia.mostrar(w))
    except Exception:                        # el aviso tampoco
        pass
    files = [a for a in sys.argv[1:] if a.lower().endswith(".pdf") and os.path.isfile(a)]
    if not files and w.s["al_abrir"] == "ultimo":
        files = [p for p in w.s["recientes"][:1] if os.path.isfile(p)]
    w.open_files(files + early)
    seen = w.s["version_vista"]
    if seen != core.VERSION:                     # vale igual si se actualizó al cerrar, al abrir o con el instalador
        if seen or "--actualizado" in sys.argv:
            QTimer.singleShot(arranque.TOTAL, lambda: w.toast(trf('Modiffica actualizado a la versión {0}.', core.VERSION)))
        w.s.put("version_vista", core.VERSION)
    QTimer.singleShot(20000, lambda: [shutil.rmtree(p, ignore_errors=True) for p in (core.ROOT / "modiffica.anterior", core.DATA / "actualizacion")])
    code = app.exec()
    update_on_close(w)
    return code


def abrir_con(w, unica, espera):
    """Completa «Abrir con» y, si Modiffica se ha abierto con un PDF (ahora o más tarde), ofrece abrirlos siempre así.
    True si se va a ofrecer ahora."""
    from . import predeterminado, unica as U
    try:
        predeterminado.registrar()
    except OSError:                          # registro protegido: Modiffica funciona igual
        pass
    if unica:
        unica.pedido.connect(lambda files: files and QTimer.singleShot(1500, lambda: predeterminado.mostrar(w)))
    if not U.archivos(sys.argv) or not predeterminado.toca(w.s):
        return False
    QTimer.singleShot(espera, lambda: predeterminado.mostrar(w))
    return True


def update_on_start():
    """Si quedó una versión descargada sin instalar (p. ej. se apagó el equipo con Modiffica abierto), se instala antes de
    abrir la ventana y se abre la nueva. True si se ha hecho."""
    if core.TIENDA:
        return False
    try:
        from . import updater
        if "--actualizado" in sys.argv or not updater.PENDING.exists() or not core.Settings()["updates"] or not updater.apply_pending():
            return False
    except Exception:
        return False
    QProcess.startDetached(sys.executable, ["-s", str(core.ROOT / "Modiffica.pyw"), "--actualizado", *sys.argv[1:]], str(Path.home()))
    return True


def update_on_close(w):
    """Al cerrar Modiffica, instala la versión que se descargó mientras estaba abierto: la próxima vez ya se abre la nueva."""
    if core.TIENDA:
        return
    try:
        from . import updater
        if getattr(w, "left", False) or not w.s["updates"] or not updater.PENDING.exists():
            return
        if w.unica:
            w.unica.cerrar()                     # si alguien abre Modiffica justo ahora, que no espere a este
        updater.apply_pending()
    except Exception:
        pass
