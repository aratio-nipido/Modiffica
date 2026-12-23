"""Ventana de Preferencias (Menú → Preferencias, Ctrl+K): todo lo que se puede personalizar y Actualizar.

Los cambios se aplican y se guardan al momento; no hay botón de aceptar.
"""
import os
from pathlib import Path
from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QColorDialog, QDialog, QFileDialog, QGridLayout, QHBoxLayout,
                               QMessageBox, QPushButton, QScrollArea, QSpinBox, QStackedWidget, QVBoxLayout, QWidget)
from . import core, familia, idioma, predeterminado, style
from .idioma import tr, trf
from .piezas import button, combo, label, row

PAGES = [("general", 'General'), ("aspecto", 'Apariencia'), ("vista", 'Documentos'), ("texto", 'Texto nuevo'),
         ("guardar", 'Guardar'), ("actualizar", 'Actualizar'), ("acerca", 'Acerca de')]


class PrefsDialog(QDialog):
    def __init__(self, win, page=None):
        super().__init__(win)
        self.win, self.s = win, win.s
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setWindowTitle(tr('Preferencias'))
        self.resize(860, 600)
        self.setMinimumSize(720, 480)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        body = QHBoxLayout()
        body.setSpacing(0)
        nav = QWidget()
        nav.setObjectName("homeside")
        nav.setAttribute(Qt.WA_StyledBackground)
        nav.setFixedWidth(210)
        nv = QVBoxLayout(nav)
        nv.setContentsMargins(12, 18, 12, 12)
        nv.setSpacing(2)
        nv.addWidget(label(tr('Preferencias'), "h2"))
        nv.addSpacing(10)
        self.stack, self.navs, group = QStackedWidget(), {}, QButtonGroup(self)
        for key, name in PAGES:
            b = QPushButton(tr(name))
            b.setObjectName("setnav")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.clicked.connect(lambda *_, k=key: self.show_page(k))
            group.addButton(b)
            nv.addWidget(b)
            self.navs[key] = b
            self.stack.addWidget(self.scroll(getattr(self, "page_" + key)()))
        nv.addStretch()
        body.addWidget(nav)
        body.addWidget(self.stack, 1)
        v.addLayout(body, 1)
        v.addLayout(row(button(tr('Restablecer preferencias'), self.reset, tip=tr('Vuelve a las opciones de fábrica. No borra tus recientes, destacados ni carpetas.')),
                        None, button(tr('Cerrar'), self.accept, True), margins=(16, 10, 16, 14)))
        self.show_page(page if page in self.navs else "general")
        if win.updater:
            win.updater.said.connect(self.up_said)
            win.updater.found.connect(self.up_refresh)

    # ---------- piezas ----------
    @staticmethod
    def scroll(page):
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QScrollArea.NoFrame)
        sc.setObjectName("scroll")
        page.setObjectName("prefpage")
        sc.setWidget(page)
        sc.viewport().setAutoFillBackground(False)
        return sc

    @staticmethod
    def page(title, text=None):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(28, 22, 28, 18)
        v.setSpacing(10)
        v.addWidget(label(tr(title), "h1"))
        if text:
            v.addWidget(label(text, "dim", True))
        v.addSpacing(6)
        g = QGridLayout()
        g.setHorizontalSpacing(16)
        g.setVerticalSpacing(12)
        g.setColumnStretch(1, 1)
        v.addLayout(g)
        return w, v, g

    @staticmethod
    def field(g, text, widget, note=None):
        r = g.rowCount()
        lab = label(text)
        g.addWidget(lab, r, 0, Qt.AlignLeft | Qt.AlignVCenter)
        if isinstance(widget, QHBoxLayout):
            g.addLayout(widget, r, 1)
        else:
            g.addWidget(widget, r, 1)
        if note:
            g.addWidget(label(note, "dim", True), r + 1, 1)

    @staticmethod
    def check_box(text, value, slot):
        c = QCheckBox(text)
        c.setChecked(value)
        c.toggled.connect(slot)
        return c

    def show_page(self, key):
        self.navs[key].setChecked(True)
        self.navs[key].setFocus()
        self.stack.setCurrentIndex([k for k, _n in PAGES].index(key))
        self.current = key

    # ---------- General ----------
    def page_general(self):
        w, v, g = self.page('General')
        self.lang = combo([(tr(n), k) for k, n in idioma.LANGS], self.s["idioma"])
        self.lang.currentIndexChanged.connect(self.lang_changed)
        self.field(g, tr('Idioma'), self.lang)
        self.lang_note = label(tr('El idioma cambiará la próxima vez que abras Modiffica.'), "dim", True)
        self.lang_note.hide()
        g.addWidget(self.lang_note, g.rowCount(), 1)
        self.start = combo([(tr('Mostrar la pantalla de inicio'), "inicio"), (tr('Abrir el último PDF'), "ultimo")], self.s["al_abrir"])
        self.start.currentIndexChanged.connect(lambda *_: self.s.put("al_abrir", self.start.currentData()))
        self.field(g, tr('Al abrir Modiffica'), self.start)
        self.folder_lbl = label("", None, True)
        self.b_folder_last = button(tr('Usar la última'), lambda: self.set_folder(""))
        self.field(g, tr('Carpeta para abrir y guardar'), self.folder_lbl)
        g.addLayout(row(button(tr('Elegir carpeta…'), self.pick_folder), self.b_folder_last, None), g.rowCount(), 1)
        self.set_folder(self.s["carpeta_fija"], save=False)
        v.addSpacing(8)
        self.welcome = self.check_box(tr('Mostrar la barra de bienvenida en el inicio (con el buscador de herramientas)'), self.s["bienvenida"],
                                      self.win.show_welcome)
        v.addWidget(self.welcome)
        if predeterminado.posible():
            v.addSpacing(14)
            v.addWidget(label(tr('Abrir los PDF con Modiffica'), "h2"))
            self.default_msg = label("", "dim", True)
            self.b_default = button(tr('Abrir siempre los PDF con Modiffica…'), self.make_default)
            v.addWidget(self.default_msg)
            v.addLayout(row(self.b_default, None))
            self.default_refresh()
        v.addSpacing(14)
        v.addWidget(label(tr('Archivos recientes'), "h2"))
        self.remember = self.check_box(tr('Recordar los PDF que abro (lista de Recientes)'), self.s["guardar_recientes"],
                                       lambda on: self.s.put("guardar_recientes", on))
        v.addWidget(self.remember)
        self.b_clear = button(tr('Borrar la lista de recientes'), self.clear_recent)
        self.clear_msg = label("", "dim")
        v.addLayout(row(self.b_clear, self.clear_msg, None))
        v.addStretch()
        return w

    def make_default(self):
        dlg = predeterminado.Aviso(self.win, self)
        dlg.finished.connect(self.default_refresh)
        dlg.open()

    def default_refresh(self, *_):
        on = predeterminado.es_predeterminado()
        self.default_msg.setText(tr('Los PDF de este equipo ya se abren con Modiffica.') if on else
                                 tr('Ahora los PDF se abren con otro programa.'))
        self.b_default.setVisible(not on)

    def lang_changed(self):
        self.s.put("idioma", self.lang.currentData())
        self.lang_note.show()

    def set_folder(self, path, save=True):
        if save:
            self.s.put("carpeta_fija", path)
        self.folder_lbl.setText(path or tr('La última que usaste'))
        self.b_folder_last.setEnabled(bool(path))

    def pick_folder(self):
        path = QFileDialog.getExistingDirectory(self, tr('Carpeta para abrir y guardar'), self.s.folder())
        if path:
            self.set_folder(os.path.normpath(path))

    def clear_recent(self):
        self.s.put("recientes", [])
        self.win.home.refresh()
        self.clear_msg.setText(tr('Lista borrada.'))

    # ---------- Apariencia ----------
    def page_aspecto(self):
        w, v, g = self.page('Apariencia')
        self.theme = combo([(tr('Oscuro'), "oscuro"), (tr('Claro'), "claro"), (tr('Como Windows'), "sistema")], self.s["tema"])
        self.theme.currentIndexChanged.connect(lambda *_: self.put_style("tema", self.theme.currentData()))
        self.field(g, tr('Tema'), self.theme)
        swatches, self.accents = QHBoxLayout(), QButtonGroup(self)
        swatches.setSpacing(10)
        for k, (name, color, hover, _t) in style.ACCENTS.items():
            b = QPushButton()
            b.setCheckable(True)
            b.setChecked(k == self.s["accent"])
            b.setToolTip(tr(name))
            b.setAccessibleName(tr(name))
            b.setCursor(Qt.PointingHandCursor)
            b.setFixedSize(34, 34)
            b.colors = color, hover
            b.clicked.connect(lambda *_, k=k: self.put_style("accent", k))
            self.accents.addButton(b)
            swatches.addWidget(b)
        swatches.addStretch()
        self.paint_swatches()
        self.field(g, tr('Color de acento'), swatches)
        self.size = combo([(tr('Pequeña'), "pequena"), (tr('Normal'), "normal"), (tr('Grande'), "grande")], self.s["letra"])
        self.size.currentIndexChanged.connect(lambda *_: self.put_style("letra", self.size.currentData()))
        self.field(g, tr('Tamaño de la letra'), self.size, tr('El de los menús, botones y listas de Modiffica (no cambia tus PDF).'))
        v.addStretch()
        return w

    def put_style(self, key, value):
        self.s.put(key, value)
        self.win.apply_style()
        self.paint_swatches()

    def paint_swatches(self):
        ring = self.win.colors["text"]          # el aro del color elegido, visible en tema claro y oscuro
        for b in self.accents.buttons():
            color, hover = b.colors
            b.setStyleSheet(f"QPushButton {{ background: {color}; border: 3px solid {self.win.colors['bg']}; border-radius: 17px; padding: 0; }}"
                            f"QPushButton:hover {{ background: {hover}; }} QPushButton:checked {{ border-color: {ring}; }}"
                            f"QPushButton:focus {{ border-color: {self.win.colors['accent']}; }} QPushButton:checked:focus {{ border-color: {ring}; }}")

    # ---------- Documentos ----------
    def page_vista(self):
        w, v, g = self.page('Documentos', tr('Cómo se ve un PDF al abrirlo.'))
        zooms = [(tr('Ajustar al ancho'), "ancho"), (tr('Página entera'), "pagina")] + [(f"{z} %", z) for z in core.ZOOMS[2:]]
        self.zoom = combo(zooms, self.s["zoom"])
        self.zoom.currentIndexChanged.connect(lambda *_: self.s.put("zoom", self.zoom.currentData()))
        self.field(g, tr('Zoom al abrir'), self.zoom)
        v.addSpacing(8)
        self.thumbs = self.check_box(tr('Mostrar las miniaturas de las páginas a la izquierda'), self.s["miniaturas"], self.set_thumbs)
        self.panel = self.check_box(tr('Mostrar el panel Editar a la derecha'), self.s["panel"], self.win.show_panel)
        v.addWidget(self.thumbs)
        v.addWidget(self.panel)
        v.addStretch()
        return w

    def set_thumbs(self, on):
        self.s.put("miniaturas", on)
        self.win.thumbs.setVisible(on)

    # ---------- Texto nuevo ----------
    def page_texto(self):
        w, v, g = self.page('Texto nuevo', tr('Cómo empieza el texto que añades con «Añadir texto». También cambia al elegir otro estilo en la barra de texto.'))
        self.font = combo([(f, f) for f in core.FONTS], self.s["fuente"])
        self.font.currentIndexChanged.connect(lambda *_: self.put_text("fuente", self.font.currentData()))
        self.field(g, tr('Fuente'), self.font)
        self.tsize = QSpinBox(minimum=core.LIMITS["tamano"][0], maximum=core.LIMITS["tamano"][1], suffix=" pt")
        self.tsize.setValue(self.s["tamano"])
        self.tsize.valueChanged.connect(lambda n: self.put_text("tamano", n))
        self.field(g, tr('Tamaño'), self.tsize)
        self.color = QPushButton()
        self.color.setObjectName("swatch")
        self.color.setCursor(Qt.PointingHandCursor)
        self.color.setToolTip(tr('Color del texto'))
        self.color.clicked.connect(self.pick_color)
        self.field(g, tr('Color'), row(self.color, None))
        self.bold = self.check_box(tr('Negrita'), self.s["negrita"], lambda on: self.put_text("negrita", on))
        self.italic = self.check_box(tr('Cursiva'), self.s["cursiva"], lambda on: self.put_text("cursiva", on))
        self.field(g, tr('Estilo'), row(self.bold, self.italic, None))
        self.align = combo([(tr('Izquierda'), 0), (tr('Centro'), 1), (tr('Derecha'), 2)], self.s["alinear"])
        self.align.currentIndexChanged.connect(lambda *_: self.put_text("alinear", self.align.currentData()))
        self.field(g, tr('Alineación'), self.align)
        v.addSpacing(10)
        self.sample = label(tr('Así se verá el texto nuevo'), "card")
        self.sample.setMinimumHeight(70)
        v.addWidget(self.sample)
        v.addStretch()
        self.show_sample()
        return w

    def pick_color(self):
        c = QColorDialog.getColor(QColor(self.s["color"]), self, tr('Color del texto'))
        if c.isValid():
            self.put_text("color", c.name())

    def put_text(self, key, value):
        self.s.put(key, value)
        self.show_sample()
        cv = self.win.canvas
        sel = cv.selected_items()
        self.win.selection_changed(cv.obj(sel[0].oid) if sel else None)     # la barra de texto muestra el estilo nuevo

    def show_sample(self):
        s = self.s
        self.color.setStyleSheet(f"background: {s['color']};")
        px = max(10, min(40, round(s["tamano"] * 96 / 72)))
        align = ("left", "center", "right")[s["alinear"]]
        self.sample.setStyleSheet(f"background: white; color: {s['color']}; font-family: '{s['fuente']}'; font-size: {px}px; "
                                  f"font-weight: {700 if s['negrita'] else 400}; font-style: {'italic' if s['cursiva'] else 'normal'}; "
                                  f"padding: 12px 16px; border-radius: 10px;")
        self.sample.setAlignment({"left": Qt.AlignLeft, "center": Qt.AlignHCenter, "right": Qt.AlignRight}[align] | Qt.AlignVCenter)

    # ---------- Guardar ----------
    def page_guardar(self):
        w, v, _g = self.page('Guardar')
        self.copy = self.check_box(tr('Guardar una copia del PDF original antes de cambiarlo'), self.s["copia_antes"],
                                   lambda on: self.s.put("copia_antes", on))
        v.addWidget(self.copy)
        v.addWidget(label(tr('La primera vez que guardas cambios sobre un PDF, el original se queda al lado como «nombre (original).pdf». '
                             'Así siempre puedes volver atrás.'), "dim", True))
        v.addStretch()
        return w

    # ---------- Actualizar ----------
    def page_actualizar(self):
        w, v, _g = self.page('Actualizar')
        v.addWidget(label(trf('Tienes Modiffica {0}.', core.VERSION), "h2"))
        self.up_msg = label("", "dim", True)
        v.addWidget(self.up_msg)
        if core.TIENDA:
            self.up_msg.setText(tr('Esta es la versión de Microsoft Store: Windows la actualiza sola.'))
            v.addLayout(row(button(tr('Abrir Microsoft Store'), lambda: QDesktopServices.openUrl(QUrl("ms-windows-store://downloadsandupdates"))), None))
            self.add_count(v)
            v.addStretch()
            return w
        self.b_check = button(tr('Buscar actualizaciones'), self.check)
        self.b_update = button(tr('Actualizar ahora'), self.update_now, True)
        v.addLayout(row(self.b_check, self.b_update, None))
        v.addSpacing(8)
        self.auto = self.check_box(tr('Actualizar Modiffica automáticamente'), self.s["updates"], self.set_auto)
        v.addWidget(self.auto)
        v.addWidget(label(tr('Cada vez que abres Modiffica (y cada 12 horas) mira si hay una versión nueva. Si la hay, la descarga sin molestarte '
                             'y la instala al cerrar el programa, nunca con cambios sin guardar. Tus ajustes se conservan.'), "dim", True))
        v.addWidget(label(tr('Si la versión nueva necesita el instalador completo, te avisa con el botón «Actualizar» arriba a la derecha.'), "dim", True))
        self.add_count(v)
        self.skipped = label("", "dim", True)
        self.b_unskip = button(tr('Volver a avisarme'), self.unskip)
        v.addLayout(row(self.skipped, self.b_unskip, None))
        v.addSpacing(8)
        v.addLayout(row(button(tr('Ver todas las versiones'), lambda: QDesktopServices.openUrl(QUrl(f"https://github.com/{core.REPO}/releases"))), None))
        v.addStretch()
        self.up_refresh()
        return w

    def up_refresh(self):
        if core.TIENDA:
            return
        up = self.win.updater
        new = up.new if up else None
        self.b_check.setEnabled(bool(up))
        self.b_update.setVisible(bool(new))
        if new and up.waiting():
            self.up_msg.setText(trf('La versión {0} ya está descargada: se instalará al cerrar Modiffica. '
                                    'Pulsa «Actualizar ahora» para reiniciar ya.', new["version"]))
        elif new:
            self.up_msg.setText(trf('Hay una versión nueva: {0}', new["version"]))
        elif not up:
            self.up_msg.setText(tr('Las actualizaciones no están disponibles en este equipo.'))
        skip = self.s["skip_version"]
        self.skipped.setText(trf('Saltaste la versión {0}: no te avisará de ella.', skip) if skip else "")
        self.skipped.setVisible(bool(skip))
        self.b_unskip.setVisible(bool(skip))

    def up_said(self, text):
        if text:
            self.up_msg.setText(text)
        self.up_refresh()

    def add_count(self, v):
        v.addSpacing(8)
        self.count = self.check_box(tr('Contar este equipo de forma anónima'), self.s["recuento"] == "si", self.set_count)
        v.addWidget(self.count)
        v.addWidget(label(tr('Suma uno al mes a un contador de GitHub, para que Adam sepa en cuántos equipos se usa Modiffica. '
                             'No envía nada tuyo ni de tus PDF.'), "dim", True))

    def set_count(self, on):
        self.s.put("recuento", "si" if on else "no")
        if getattr(self.win, "recuento", None):
            self.win.recuento.check()

    def set_auto(self, on):
        self.s.put("updates", on)
        up = self.win.updater
        if on and up and up.new:
            up.prefetch()

    def check(self):
        self.show_page("actualizar")
        if self.win.updater:
            self.win.updater.check(True)

    def update_now(self):
        if self.win.updater and self.win.updater.new:
            self.win.updater.offer()
            self.up_refresh()

    def unskip(self):
        self.s.put("skip_version", "")
        self.up_refresh()

    # ---------- Acerca de ----------
    def page_acerca(self):
        w, v, _g = self.page('Acerca de')
        v.addWidget(label(trf('{0} {1} · de {2} · hecho por {3}', core.APP, core.VERSION, core.BRAND, core.DEVELOPER), "h2"))
        v.addWidget(label(tr('Software libre (licencia AGPL-3.0). Usa PyMuPDF (AGPL-3.0) y Qt (LGPL-3.0).'), "dim", True))
        v.addWidget(label(trf('Tus preferencias se guardan en {0}', str(Path(core.DATA) / "ajustes.json")), "dim", True))
        v.addLayout(row(button(tr('Ver el código'), lambda: QDesktopServices.openUrl(QUrl(f"https://github.com/{core.REPO}"))),
                        button(tr('Atajos de teclado'), self.win.show_keys), None))
        if core.TIENDA:                          # la Store no deja ofrecer programas que no estén en ella
            v.addStretch()
            return w
        v.addSpacing(14)
        v.addWidget(label(trf('Más programas de {0}', core.DEVELOPER), "h2"))
        for p in familia.PROGRAMAS:
            v.addWidget(familia.tarjeta(p))
        self.family = self.check_box(tr('Recordármelos de vez en cuando al abrir Modiffica'), self.s["familia"],
                                     lambda on: self.s.put("familia", on))
        v.addWidget(self.family)
        v.addStretch()
        return w

    # ---------- restablecer ----------
    def reset(self):
        box = QMessageBox(QMessageBox.Question, tr('Restablecer preferencias'),
                          tr('¿Volver a las preferencias de fábrica? Tus recientes, destacados y carpetas no se borran.'), parent=self)
        yes = box.addButton(tr('Restablecer'), QMessageBox.AcceptRole)
        box.addButton(tr('Cancelar'), QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is not yes:
            return
        self.s.reset()
        win, page = self.win, self.current
        win.apply_style()
        win.thumbs.setVisible(self.s["miniaturas"])
        win.show_panel(self.s["panel"])
        win.show_page(win.stack.currentIndex())
        self.accept()
        QTimer.singleShot(0, lambda: win.open_settings(page=page))
