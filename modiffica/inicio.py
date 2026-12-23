"""Lo que se ve antes de abrir un PDF, al estilo de Acrobat: la barra de arriba (Menú, Inicio, Crear),
la pantalla de inicio (Recientes, Destacados, carpetas) y la ventana para combinar archivos."""
import os, time
from pathlib import Path
from PySide6.QtCore import QStandardPaths, QUrl, Qt
from PySide6.QtGui import QDesktopServices, QIcon, QKeySequence
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QDialog, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                               QLineEdit, QListWidget, QListWidgetItem, QMenu, QPushButton, QSizePolicy, QStackedWidget, QToolButton,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)
from . import core, pestanas, style
from .idioma import tr, trf
from .piezas import button, fmt_size, label, row

LIST_MAX = 1000          # PDFs como mucho por carpeta (las carpetas enormes no bloquean la ventana)


def same(a, b):
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def system_folders():
    """(clave, nombre, carpeta) de las carpetas de Windows que se muestran en «Archivos»."""
    out = []
    for key, name, loc, fallback in (("docs", tr('Mis documentos'), QStandardPaths.DocumentsLocation, "Documents"),
                                     ("escritorio", tr('Escritorio'), QStandardPaths.DesktopLocation, "Desktop"),
                                     ("descargas", tr('Descargas'), QStandardPaths.DownloadLocation, "Downloads")):
        path = QStandardPaths.writableLocation(loc) or str(Path.home() / fallback)
        out.append((key, name, path))
    return out


def pdfs_in(folder):
    """Los PDF de una carpeta (sin entrar en subcarpetas), del más reciente al más antiguo."""
    found = []
    with os.scandir(folder) as it:
        for e in it:
            if e.name.lower().endswith(".pdf") and not e.name.startswith((".", "~$")):
                try:
                    if e.is_file():
                        found.append((e.stat().st_mtime, e.path))
                except OSError:
                    pass
    found.sort(reverse=True)
    return [p for _t, p in found[:LIST_MAX]]


def when(t):
    """Fecha corta y fácil de leer."""
    now = time.time()
    lt, ln = time.localtime(t), time.localtime(now)
    if lt[:3] == ln[:3]:
        return trf('Hoy, {0}', time.strftime("%H:%M", lt))
    if lt[:3] == time.localtime(now - 86400)[:3]:
        return trf('Ayer, {0}', time.strftime("%H:%M", lt))
    return time.strftime("%d/%m/%Y", lt)


def star_icon(color, filled):
    path = "M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.8l-5.2 2.8 1-5.8-4.3-4.1 5.9-.8z"
    fill = color if filled else "none"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="{fill}" stroke="{color}" stroke-width="1.8" '
           f'stroke-linejoin="round"><path d="{path}"/></svg>')
    return QIcon(style.pix(svg, 64))


class ToolCard(QPushButton):
    """Tarjeta de herramienta: icono, título y una línea de explicación."""

    def __init__(self, icon, title, text, slot):
        super().__init__()
        self.setObjectName("toolcard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(112)
        self.icon_name = icon
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 12, 14, 12)
        v.setSpacing(4)
        self.ico = QLabel()
        self.ico.setAttribute(Qt.WA_TransparentForMouseEvents)
        v.addWidget(self.ico)
        t = label(title, "h3")
        d = label(text, "dim", True)
        for w in (t, d):
            w.setAttribute(Qt.WA_TransparentForMouseEvents)
            v.addWidget(w)
        v.addStretch()
        self.setAccessibleName(title)
        self.setToolTip(text)
        self.clicked.connect(lambda *_: slot())

    def recolor(self, color):
        self.ico.setPixmap(style.icon(self.icon_name, color).pixmap(24, 24))


class Home(QWidget):
    """Pantalla de inicio: a la izquierda las secciones; a la derecha herramientas y la lista de PDFs."""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.setObjectName("welcome")
        self.setAttribute(Qt.WA_StyledBackground)
        self.section = "recientes"
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)

        # ----- columna de secciones -----
        side = QWidget()
        side.setObjectName("homeside")
        side.setAttribute(Qt.WA_StyledBackground)
        side.setMinimumWidth(260)              # que quepan en una línea la versión y el engranaje; crece un poco con la letra grande
        side.setMaximumWidth(290)
        side.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Preferred)
        sv = QVBoxLayout(side)
        sv.setContentsMargins(12, 14, 12, 12)
        sv.setSpacing(2)
        self.group = QButtonGroup(self)
        self.navs = {}
        sv.addWidget(self.nav("recientes", tr('Recientes'), "reloj"))
        sv.addWidget(self.nav("destacados", tr('Destacados'), "estrella"))
        sv.addSpacing(14)
        sv.addWidget(label(tr('Archivos'), "sidehead"))
        for key, name, _p in system_folders():
            sv.addWidget(self.nav(key, name, "carpeta"))
        sv.addSpacing(14)
        sv.addWidget(label(tr('Otro almacenamiento'), "sidehead"))
        equipo = self.nav(None, tr('Mi equipo'), "equipo")
        equipo.setToolTip(tr('Buscar un PDF en cualquier carpeta del equipo'))
        equipo.clicked.connect(lambda *_: self.win.open_dialog())
        sv.addWidget(equipo)
        self.extra = QVBoxLayout()
        self.extra.setSpacing(2)
        sv.addLayout(self.extra)
        add = QPushButton(tr('Agregar carpeta'))
        add.setObjectName("sidelink")
        add.setCursor(Qt.PointingHandCursor)
        add.setToolTip(tr('Añade una carpeta a esta lista para ver sus PDF de un vistazo'))
        add.clicked.connect(lambda *_: self.add_folder())
        sv.addWidget(add)
        sv.addStretch()
        brand = label(trf('{0} · de {1}', core.APP + " " + core.VERSION, core.BRAND), "dim", True)
        brand.setContentsMargins(8, 0, 0, 0)
        self.gear = win.tool_button("ajustes", tr('Preferencias'), win.open_settings, key="Ctrl+K")
        self.gear.setObjectName("homegear")
        self.gear.setAccessibleName(tr('Preferencias'))
        foot = row(brand)
        foot.setStretch(0, 1)
        foot.addWidget(self.gear, 0, Qt.AlignVCenter)
        sv.addLayout(foot)
        h.addWidget(side)

        # ----- zona principal -----
        main = QWidget()
        mv = QVBoxLayout(main)
        mv.setContentsMargins(28, 22, 28, 18)
        mv.setSpacing(10)
        allt = QPushButton(tr('Ver todas las herramientas'))
        allt.setObjectName("sidelink")
        allt.setCursor(Qt.PointingHandCursor)
        allt.clicked.connect(lambda *_: self.win.show_tools())
        mv.addLayout(row(label(tr('Herramientas'), "h2"), None, allt))
        cards = QHBoxLayout()
        cards.setSpacing(12)
        self.cards = [
            ToolCard("cambiar", tr('Editar un PDF'), tr('Cambia o añade textos e imágenes.'), self.win.open_dialog),
            ToolCard("pagina", tr('Crear un PDF'), tr('A partir de imágenes o en blanco.'), self.win.create_from_images),
            ToolCard("combinar", tr('Combinar archivos'), tr('Junta varios PDF en uno solo.'), self.win.combine),
            ToolCard("organizar", tr('Organizar páginas'), tr('Gira, borra y ordena las páginas.'), self.win.open_dialog),
        ]
        for c in self.cards:
            cards.addWidget(c, 1)
        mv.addLayout(cards)
        mv.addSpacing(12)
        self.title = label("", "h1")
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('Buscar en esta lista'))
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(260)
        self.search.textChanged.connect(self.filter)
        self.go = button(tr('Abrir un PDF'), self.win.open_dialog, True)
        mv.addLayout(row(self.title, None, self.search, self.go))
        self.where = label("", "dim")
        self.where.setTextInteractionFlags(Qt.TextSelectableByMouse)
        mv.addWidget(self.where)

        self.list = QTreeWidget()
        self.list.setObjectName("files")
        self.list.setColumnCount(4)
        self.list.setHeaderLabels([tr('Nombre'), tr('Carpeta'), tr('Modificado'), tr('Tamaño')])
        self.list.setRootIsDecorated(False)
        self.list.setUniformRowHeights(True)
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.setContextMenuPolicy(Qt.CustomContextMenu)
        self.list.customContextMenuRequested.connect(self.menu)
        self.list.itemActivated.connect(lambda it, _c: self.win.open_path(it.data(0, Qt.UserRole)))
        self.list.itemClicked.connect(self.clicked)
        hd = self.list.header()
        hd.setStretchLastSection(False)
        hd.setSectionResizeMode(0, QHeaderView.Stretch)
        hd.setSectionResizeMode(1, QHeaderView.Interactive)
        for c in (2, 3):
            hd.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        hd.resizeSection(1, 240)
        self.empty = label("", "dim", True)
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setObjectName("emptylist")
        self.body = QStackedWidget()
        self.body.addWidget(self.list)
        self.body.addWidget(self.empty)
        mv.addWidget(self.body, 1)
        h.addWidget(main, 1)
        self.fill_extra()

    # ---------- secciones ----------
    def nav(self, key, text, icon):
        b = QPushButton(text)
        b.setObjectName("homenav")
        b.setCursor(Qt.PointingHandCursor)
        b.icon_name = icon
        if key:
            b.setCheckable(True)
            self.group.addButton(b)
            self.navs[key] = b
            b.clicked.connect(lambda *_: self.show_section(key))
        return b

    def fill_extra(self):
        """Las carpetas que ha añadido el usuario, debajo de «Mi equipo»."""
        while self.extra.count():
            w = self.extra.takeAt(0).widget()
            if w:
                self.group.removeButton(w)
                w.deleteLater()
        for k in [k for k in self.navs if k.startswith("carpeta:")]:
            del self.navs[k]
        for path in self.win.s["carpetas"]:
            b = self.nav("carpeta:" + path, Path(path).name or path, "carpeta")
            b.setToolTip(path)
            b.setContextMenuPolicy(Qt.CustomContextMenu)
            b.customContextMenuRequested.connect(lambda _pos, p=path, b=b: self.folder_menu(p, b))
            self.extra.addWidget(b)
        self.recolor()

    def folder_menu(self, path, b):
        m = QMenu(self)
        m.addAction(tr('Abrir la carpeta en el Explorador'), lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(path)))
        m.addAction(tr('Quitar de la lista'), lambda: self.remove_folder(path))
        m.exec(b.mapToGlobal(b.rect().bottomLeft()))

    def add_folder(self):
        start = self.win.s.folder()
        path = QFileDialog.getExistingDirectory(self, tr('Agregar carpeta'), start)
        if not path:
            return
        path = os.path.abspath(path)
        if not any(same(path, p) for p in self.win.s["carpetas"]):
            self.win.s.put("carpetas", [*self.win.s["carpetas"], path])
            self.fill_extra()
        self.show_section("carpeta:" + next(p for p in self.win.s["carpetas"] if same(p, path)))

    def remove_folder(self, path):
        self.win.s.put("carpetas", [p for p in self.win.s["carpetas"] if p != path])
        if self.section == "carpeta:" + path:
            self.section = "recientes"
        self.fill_extra()
        self.refresh()

    def recolor(self):
        c = self.win.colors if hasattr(self.win, "colors") else None
        if not c:
            return
        for b in self.findChildren(QPushButton, "homenav"):
            b.setIcon(style.icon(b.icon_name, c["dim"]))
        for card in self.cards if hasattr(self, "cards") else ():
            card.recolor(c["accent"])
        self.go.setIcon(style.icon("abrir", c["onaccent"]))

    # ---------- lista ----------
    def show_section(self, key):
        self.section = key
        self.search.clear()
        self.refresh()

    def refresh(self):
        if self.section not in self.navs:
            self.section = "recientes"
        self.navs[self.section].setChecked(True)
        self.recolor()
        s, key = self.win.s, self.section
        error = None
        folder = None
        if key == "recientes":
            title, paths = tr('Recientes'), [p for p in s["recientes"] if os.path.isfile(p)]
            empty = tr('Aún no has abierto ningún PDF.\nPulsa «Abrir un PDF» o arrastra uno a esta ventana.')
        elif key == "destacados":
            title, paths = tr('Destacados'), [p for p in s["destacados"] if os.path.isfile(p)]
            empty = tr('No tienes PDF destacados.\nPulsa la estrella junto a un archivo para tenerlo siempre a mano aquí.')
        else:
            if key.startswith("carpeta:"):
                folder = key[len("carpeta:"):]
                title = Path(folder).name or folder
            else:
                _k, title, folder = next(f for f in system_folders() if f[0] == key)
            empty = tr('En esta carpeta no hay ningún PDF.')
            try:
                paths = pdfs_in(folder)
            except OSError:
                paths, error = [], tr('No se puede leer esta carpeta: no existe o no tienes permiso.')
        self.title.setText(title)
        self.where.setText(folder or "")
        self.where.setVisible(bool(folder))
        self.list.setColumnHidden(1, bool(folder))
        self.list.clear()
        starred = s["destacados"]
        dim, accent = (self.win.colors["dim"], self.win.colors["accent"]) if hasattr(self.win, "colors") else ("#888", "#F0A53A")
        on, off = star_icon(accent, True), star_icon(dim, False)
        for p in paths:
            try:
                st = os.stat(p)
            except OSError:
                continue
            it = QTreeWidgetItem([Path(p).name, str(Path(p).parent), when(st.st_mtime), fmt_size(st.st_size)])
            it.setData(0, Qt.UserRole, p)
            it.setToolTip(0, p)
            it.setToolTip(1, str(Path(p).parent))
            fav = any(same(p, x) for x in starred)
            it.setData(0, Qt.UserRole + 1, fav)
            it.setIcon(0, on if fav else off)
            it.setTextAlignment(3, Qt.AlignRight | Qt.AlignVCenter)
            self.list.addTopLevelItem(it)
        self.empty.setText(error or empty)
        self.filter()

    def filter(self):
        text = self.search.text().strip().lower()
        shown = 0
        for i in range(self.list.topLevelItemCount()):
            it = self.list.topLevelItem(i)
            hide = bool(text) and text not in it.text(0).lower()
            it.setHidden(hide)
            shown += not hide
        if not shown and text:
            self.empty.setText(trf('Nada coincide con «{0}».', self.search.text().strip()))
        self.body.setCurrentIndex(0 if shown else 1)

    def clicked(self, it, col):
        """La estrella (el icono a la izquierda del nombre) marca o quita el destacado."""
        if col != 0:
            return
        pos = self.list.viewport().mapFromGlobal(self.cursor().pos())
        r = self.list.visualItemRect(it)
        if pos.x() - r.left() <= 30:
            self.toggle_star([it.data(0, Qt.UserRole)])

    def toggle_star(self, paths):
        starred = list(self.win.s["destacados"])
        if all(any(same(p, x) for x in starred) for p in paths):
            starred = [x for x in starred if not any(same(p, x) for p in paths)]
        else:
            starred += [p for p in paths if not any(same(p, x) for x in starred)]
        self.win.s.put("destacados", starred)
        self.refresh()

    def menu(self, pos):
        it = self.list.itemAt(pos)
        if not it:
            return
        paths = [i.data(0, Qt.UserRole) for i in self.list.selectedItems()] or [it.data(0, Qt.UserRole)]
        p = it.data(0, Qt.UserRole)
        m = QMenu(self)
        m.addAction(tr('Abrir'), lambda: self.win.open_path(p))
        fav = all(any(same(x, y) for y in self.win.s["destacados"]) for x in paths)
        m.addAction(tr('Quitar de destacados') if fav else tr('Destacar'), lambda: self.toggle_star(paths))
        m.addAction(tr('Mostrar en la carpeta'), lambda: show_in_folder(p))
        if self.section == "recientes":
            m.addSeparator()
            m.addAction(tr('Quitar de recientes'), lambda: self.forget(paths))
        m.exec(self.list.viewport().mapToGlobal(pos))

    def forget(self, paths):
        self.win.s.put("recientes", [x for x in self.win.s["recientes"] if not any(same(x, p) for p in paths)])
        self.refresh()


def show_in_folder(path):
    if core.WIN:
        from PySide6.QtCore import QProcess
        QProcess.startDetached("explorer.exe", ["/select,", os.path.normpath(path)])
    else:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(path).parent)))


class CombineDialog(QDialog):
    """Elegir varios PDF y su orden para juntarlos en uno."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.setWindowTitle(tr('Combinar archivos'))
        self.setMinimumSize(560, 440)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 22, 24, 20)
        v.setSpacing(10)
        v.addWidget(label(tr('Combinar archivos'), "h1"))
        v.addWidget(label(tr('Se juntan en este orden. Arrástralos para cambiarlo.'), "dim", True))
        self.list = QListWidget()
        self.list.setObjectName("combine")
        self.list.setDragDropMode(QAbstractItemView.InternalMove)
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.model().rowsInserted.connect(self.update_buttons)
        self.list.model().rowsRemoved.connect(self.update_buttons)
        v.addWidget(self.list, 1)
        self.ok = button(tr('Combinar'), self.accept, True)
        v.addLayout(row(button(tr('Añadir archivos…'), self.add), button(tr('Quitar'), self.remove), None,
                        button(tr('Cancelar'), self.reject), self.ok))
        self.update_buttons()

    def add(self):
        start = self.win.s.folder()
        paths, _f = QFileDialog.getOpenFileNames(self, tr('Añadir archivos'), start, tr('Documentos PDF') + " (*.pdf)")
        for p in paths:
            it = QListWidgetItem(style.icon("pagina", self.win.colors["dim"]), Path(p).name)
            it.setData(Qt.UserRole, os.path.abspath(p))
            it.setToolTip(p)
            self.list.addItem(it)
        if paths:
            self.win.s.put("carpeta", str(Path(paths[-1]).parent))

    def remove(self):
        for it in self.list.selectedItems():
            self.list.takeItem(self.list.row(it))

    def update_buttons(self, *_):
        self.ok.setEnabled(self.list.count() >= 2)

    def paths(self):
        return [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]


def build_top(win):
    """Barra de arriba, siempre visible: Menú, Inicio, una pestaña por PDF abierto, Crear… y a la derecha Actualizar y,
    fuera del inicio (que lo tiene abajo a la izquierda), el engranaje de Preferencias."""
    bar = QWidget()
    bar.setObjectName("top")
    bar.setAttribute(Qt.WA_StyledBackground)
    h = QHBoxLayout(bar)
    h.setContentsMargins(8, 5, 8, 5)
    h.setSpacing(6)
    win.b_menu = win.tool_button("menu", tr('Menú'), lambda: None, tr('Menú'))
    win.b_menu.setMenu(build_menu(win))
    win.b_menu.setPopupMode(QToolButton.InstantPopup)
    win.b_home = win.tool_button("inicio", tr('Inicio'), win.show_home, check=True)
    win.tabs = pestanas.Tabs()
    win.tabs.chosen.connect(lambda i: win.set_doc(win.docs[i]))
    win.tabs.tabMoved.connect(lambda a, b: win.docs.insert(b, win.docs.pop(a)))
    win.tabs.close_asked.connect(lambda i: win.close_docs([win.docs[i]]))
    win.tabs.close_others.connect(lambda i: win.close_docs([d for d in win.docs if d is not win.docs[i]]))
    win.tabs.close_all.connect(lambda: win.close_docs(list(win.docs)))
    win.b_create = win.tool_button("mas", tr('Crear'), lambda: None, tr('Crear'))
    cm = QMenu(win.b_create)
    cm.addAction(tr('PDF a partir de imágenes…'), win.create_from_images)
    cm.addAction(tr('PDF en blanco'), win.create_blank)
    cm.addSeparator()
    cm.addAction(tr('Combinar archivos en un PDF…'), win.combine)
    win.b_create.setMenu(cm)
    win.b_create.setPopupMode(QToolButton.InstantPopup)
    win.b_create.setObjectName("create")
    win.b_tools = win.tool_button("herramientas", tr('Todas las herramientas'), lambda: win.show_tools(), tr('Herramientas'), check=True)
    for w in (win.b_menu, win.b_home, win.tabs, win.b_create, win.b_tools):
        h.addWidget(w)
    h.addStretch()
    win.b_update = QToolButton()
    win.b_update.setText(tr('Actualizar'))
    win.b_update.setObjectName("main")
    win.b_update.setProperty("label", True)
    win.b_update.setCursor(Qt.PointingHandCursor)
    win.b_update.clicked.connect(lambda: win.updater and win.updater.offer())
    win.b_update.hide()
    win.b_settings = win.tool_button("ajustes", tr('Preferencias'), win.open_settings, key="Ctrl+K")
    h.addWidget(win.b_update)
    h.addWidget(win.b_settings)
    return bar


def build_menu(win):
    """El «Menú» de arriba a la izquierda. Los atajos se muestran (tras el tabulador) pero los gestiona la ventana."""
    m = QMenu(win)
    m.setObjectName("mainmenu")
    need_doc = []

    def act(menu, text, slot, key=None, doc=False):
        a = menu.addAction(text + (f"\t{QKeySequence(key).toString(QKeySequence.NativeText)}" if key else ""))
        a.triggered.connect(lambda *_: slot())
        if doc:
            need_doc.append(a)
        return a

    act(m, tr('&Abrir…'), win.open_dialog, "Ctrl+O")
    recent = m.addMenu(tr('Abrir archivos &recientes'))
    act(m, tr('&Crear PDF a partir de imágenes…'), win.create_from_images)
    act(m, tr('Crear PDF en &blanco'), win.create_blank)
    act(m, tr('Co&mbinar archivos…'), win.combine)
    act(m, tr('&Todas las herramientas'), win.show_tools)
    m.addSeparator()
    act(m, tr('&Guardar'), win.save, "Ctrl+S", True)
    act(m, tr('Guardar c&omo…'), win.save_as, "Shift+Ctrl+S", True)
    act(m, tr('&Exportar a Word, texto o imagen…'), win.export, None, True)
    act(m, tr('Convertir a solo te&xto…'), win.plain_text)
    act(m, tr('&Imprimir…'), win.print_doc, "Ctrl+P", True)
    act(m, tr('Cerrar el arc&hivo'), win.close_doc, "Ctrl+W", True)
    m.addSeparator()
    undo = act(m, tr('&Deshacer'), win.undo, "Ctrl+Z", True)
    redo = act(m, tr('Re&hacer'), win.redo, "Ctrl+Y", True)
    view = m.addMenu(tr('&Ver'))
    zoom = [act(view, tr('Acercar'), lambda: win.canvas.step_zoom(True), "Ctrl++", True),
            act(view, tr('Alejar'), lambda: win.canvas.step_zoom(False), "Ctrl+-", True),
            act(view, tr('Ajustar al ancho'), lambda: win.canvas.fit_width(), "Ctrl+0", True),
            act(view, tr('Página entera'), lambda: win.canvas.fit_page(), None, True)]
    view.addSeparator()
    act(view, tr('Tema claro'), lambda: win.set_theme("claro"))
    act(view, tr('Tema oscuro'), lambda: win.set_theme("oscuro"))
    m.addSeparator()
    helpm = m.addMenu(tr('A&yuda'))
    act(helpm, tr('Atajos de teclado'), win.show_keys)
    act(helpm, tr('Buscar actualizaciones…'), lambda: win.open_settings(check=True))
    act(helpm, tr('Ver el código en GitHub'), lambda: QDesktopServices.openUrl(QUrl(f"https://github.com/{core.REPO}")))
    act(helpm, trf('Acerca de {0}', core.APP), win.open_settings)
    act(m, tr('&Preferencias…'), win.open_settings, "Ctrl+K")
    m.addSeparator()
    act(m, tr('&Salir de la aplicación'), win.close, "Ctrl+Q")

    def fill_recent():
        recent.clear()
        rec = [p for p in win.s["recientes"] if os.path.isfile(p)][:10]
        for i, p in enumerate(rec):
            a = recent.addAction(f"&{(i + 1) % 10}  {Path(p).name}", lambda p=p: win.open_path(p))
            a.setToolTip(p)
        if not rec:
            recent.addAction(tr('(ninguno)')).setEnabled(False)
        recent.setToolTipsVisible(True)

    def before():
        has = win.doc is not None
        for a in need_doc + zoom:
            a.setEnabled(has)
        undo.setEnabled(has and bool(win.doc.undo_stack))
        redo.setEnabled(has and bool(win.doc.redo_stack))
        fill_recent()

    m.aboutToShow.connect(before)
    return m
