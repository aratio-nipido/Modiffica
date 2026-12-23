"""La zona central: las páginas una debajo de otra, y todo lo que se hace sobre ellas con el ratón."""
import pymupdf
from PySide6.QtCore import QPointF, QRectF, QSizeF, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QImage, QKeySequence, QPainter, QPainterPath, QPen, QPixmap, QTextOption
from PySide6.QtWidgets import (QApplication, QStyle, QGraphicsItem, QGraphicsObject, QGraphicsPathItem, QGraphicsPixmapItem, QGraphicsRectItem, QGraphicsScene,
                               QGraphicsView, QInputDialog, QLineEdit, QMenu, QPlainTextEdit, QToolTip)
from . import documento as D, seleccion as S
from .idioma import tr

PX = 96 / 72          # píxeles de pantalla por punto de PDF al 100 %
GAP = 18              # separación entre páginas, en puntos
HANDLE = 9            # tamaño del tirador para cambiar el tamaño, en píxeles
ZOOM_MIN, ZOOM_MAX = .1, 6.0
BIG = 16_000_000      # píxeles: una página más grande que esto (zoom alto) se dibuja entera en borroso y nítido solo lo que se ve
SELECT_TOOLS = ("cursor", "resaltar", "subrayar", "tachar")     # herramientas con las que se elige texto del PDF arrastrando
DRAW_TOOLS = ("dibujar", "rect", "ovalo", "linea", "flecha")   # se dibujan arrastrando


def to_q(r):
    return QRectF(r.x0, r.y0, r.width, r.height)


def to_f(q):
    return pymupdf.Rect(q.left(), q.top(), q.right(), q.bottom())


class PageItem(QGraphicsRectItem):
    def __init__(self, key, w, h):
        super().__init__(0, 0, w, h)
        self.key, self.img, self.made = key, None, None
        self.detail, self.detail_rect, self.detail_made = None, None, None     # con zoom alto: el trozo que se ve, nítido
        self.setPen(Qt.NoPen)
        self.setBrush(Qt.white)
        self.setZValue(0)

    def paint(self, p, opt, widget=None):
        r = self.rect()
        p.fillRect(r.translated(1.5, 2.5), QColor(0, 0, 0, 60))
        p.fillRect(r, Qt.white)
        if self.img is not None:
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(r, self.img)
        if self.detail is not None:
            p.drawImage(self.detail_rect, self.detail)

    def forget(self):
        self.img = self.made = self.detail = self.detail_rect = self.detail_made = None


class ObjItem(QGraphicsObject):
    """Un texto o una imagen añadidos: se pueden seleccionar, mover y cambiar de tamaño."""

    def __init__(self, canvas, oid):
        super().__init__()
        self.canvas, self.oid, self.size, self.img, self.made = canvas, oid, QSizeF(10, 10), None, None
        self.resizing, self.start = False, None
        self.setFlags(QGraphicsItem.ItemIsSelectable | QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemSendsGeometryChanges)
        self.setAcceptHoverEvents(True)
        self.setZValue(2)

    def handle_len(self):
        return HANDLE / max(.01, self.canvas.scale_px())

    def boundingRect(self):
        h = self.handle_len()
        return QRectF(-2, -2, self.size.width() + h + 4, self.size.height() + h + 4)

    def rect(self):
        return QRectF(0, 0, self.size.width(), self.size.height())

    def handle_rect(self):
        h = self.handle_len()
        return QRectF(self.size.width() - h / 2, self.size.height() - h / 2, h, h)

    def paint(self, p, opt, widget=None):
        if self.img is not None:
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(self.rect(), self.img)
        hover = bool(opt.state & QStyle.State_MouseOver)
        if self.isSelected() or hover:
            pen = QPen(QColor(self.canvas.accent), 0, Qt.DashLine if not self.isSelected() else Qt.SolidLine)
            pen.setCosmetic(True)
            pen.setWidthF(1.5)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRect(self.rect())
        if self.isSelected():
            p.setBrush(QColor(self.canvas.accent))
            p.setPen(QPen(Qt.white, 0))
            p.drawRect(self.handle_rect())

    def hoverMoveEvent(self, e):
        self.setCursor(Qt.SizeFDiagCursor if self.isSelected() and self.handle_rect().contains(e.pos()) else Qt.SizeAllCursor)

    def mousePressEvent(self, e):
        self.start = (QPointF(self.pos()), QSizeF(self.size))
        if e.button() == Qt.LeftButton and self.isSelected() and self.handle_rect().contains(e.pos()):
            self.resizing = True
            e.accept()
            return
        super().mousePressEvent(e)

    def mouseMoveEvent(self, e):
        if self.resizing:
            self.prepareGeometryChange()
            p = e.pos()
            o = self.canvas.obj(self.oid)
            if o and o["kind"] == "imagen" and not e.modifiers() & Qt.ShiftModifier:
                # Las imágenes mantienen su forma (Mayús para deformarlas).
                ratio = self.start[1].height() / max(1, self.start[1].width())
                w = max(8, p.x())
                self.size = QSizeF(w, w * ratio)
            else:
                self.size = QSizeF(max(20, p.x()), max(8, p.y()))
            self.update()
            return
        super().mouseMoveEvent(e)

    def mouseReleaseEvent(self, e):
        was = self.resizing
        self.resizing = False
        super().mouseReleaseEvent(e)
        if self.start and (was or self.pos() != self.start[0]):
            self.canvas.moved(self)
        self.start = None

    def mouseDoubleClickEvent(self, e):
        o = self.canvas.obj(self.oid)
        if o and o["kind"] == "texto":
            self.canvas.edit_item(self)
        else:
            super().mouseDoubleClickEvent(e)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemSelectedHasChanged:
            QTimer.singleShot(0, self.canvas.selection_changed)
        return super().itemChange(change, value)


class Tag(QGraphicsItem):
    """Etiqueta con la medida: siempre del mismo tamaño en pantalla, sea cual sea el zoom."""

    def __init__(self, parent, color):
        super().__init__(parent)
        self.text, self.color = "", QColor(color)
        self.setFlag(QGraphicsItem.ItemIgnoresTransformations)
        self.setZValue(6)

    def set_text(self, text):
        self.prepareGeometryChange()
        self.text = text

    def boundingRect(self):
        from PySide6.QtGui import QFontMetricsF
        w = QFontMetricsF(QApplication.font()).horizontalAdvance(self.text) + 16
        return QRectF(-w / 2, -30, w, 24)

    def paint(self, p, opt, widget=None):
        r = self.boundingRect()
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(self.color)
        p.drawRoundedRect(r, 6, 6)
        p.setPen(Qt.white)
        p.drawText(r, Qt.AlignCenter, self.text)


class Editor(QPlainTextEdit):
    """Caja donde se escribe. Se coloca encima de la página mientras se edita un texto."""
    done = Signal(bool)

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("editor")
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setWordWrapMode(QTextOption.WrapAtWordBoundaryOrAnywhere)
        self.document().setDocumentMargin(0)
        self.textChanged.connect(self.grow)
        self.base_h = 20

    def grow(self):
        h = int(self.document().size().height() * self.fontMetrics().lineSpacing()) + 6
        self.setFixedHeight(max(self.base_h, h))

    def keyPressEvent(self, e):
        if e.key() == Qt.Key_Escape or e.key() in (Qt.Key_Return, Qt.Key_Enter) and e.modifiers() & Qt.ControlModifier:
            self.done.emit(True)
            return
        if e.key() in (Qt.Key_Return, Qt.Key_Enter) and not e.modifiers() & Qt.ShiftModifier and self.continue_list():
            return
        super().keyPressEvent(e)

    def continue_list(self):
        """Intro en una línea de lista («• algo», «2. algo»): la línea nueva empieza igual (2. pasa a 3.).
        Intro en una viñeta vacía la quita y acaba la lista. Mayús+Intro salta de línea sin viñeta."""
        cur = self.textCursor()
        block = cur.block().text()
        nxt = D.next_item(block)
        if nxt is None or cur.positionInBlock() < len(block) - len(block.lstrip()):
            return False
        m = D.LIST_ITEM.match(block)
        if not block[m.end():].strip():               # viñeta vacía: se quita
            cur.movePosition(cur.MoveOperation.StartOfBlock)
            cur.movePosition(cur.MoveOperation.EndOfBlock, cur.MoveMode.KeepAnchor)
            cur.insertText("")
            return True
        cur.insertText("\n" + nxt)
        self.setTextCursor(cur)
        return True

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        if e.reason() != Qt.PopupFocusReason:
            self.done.emit(True)


class Canvas(QGraphicsView):
    page_changed = Signal(int)
    selected = Signal(object)          # el objeto seleccionado (dict) o None
    zoom_changed = Signal(float)
    tool_done = Signal()
    say = Signal(str)

    def __init__(self, win):
        super().__init__()
        self.win, self.doc, self.items, self.zoom, self.fit = win, None, {}, 1.0, "ancho"   # fit: "ancho", "pagina" o False
        self.tool, self.accent, self.current = "cursor", "#F0A53A", -1
        self.editing, self.hover_line, self.lines_cache = None, None, {}
        self.words_cache, self.marks_cache, self.images_cache = {}, {}, {}
        self.replace_next = False         # «Reemplazar imagen» sin imagen elegida: la próxima que se saque se reemplaza
        self.tsel, self.selecting, self.text_menu = None, False, None   # texto del PDF elegido con el ratón
        self.placing, self.ghost = None, None     # herramienta «colocar»: imagen que se pone donde se hace clic (firma, marca…)
        self.field_boxes, self.field_edit, self.fields_cache = [], None, {}
        self.drawing, self.comments_cache = None, {}
        self.placing_view = False                 # falta llevar el PDF recién puesto a su sitio (place_view)
        self.measure = None                       # la última medida: dict(page, kind, a, b, text, line, tag)
        self.setObjectName("desk")
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.Antialiasing | QPainter.SmoothPixmapTransform)
        self.setViewportUpdateMode(QGraphicsView.SmartViewportUpdate)
        self.setTransformationAnchor(QGraphicsView.NoAnchor)
        self.setDragMode(QGraphicsView.NoDrag)
        self.setMouseTracking(True)
        self.setAcceptDrops(False)
        self.highlight = None
        self.timer = QTimer(self, singleShot=True, interval=40, timeout=self.render_visible)
        self.verticalScrollBar().valueChanged.connect(self.scrolled)
        self.horizontalScrollBar().valueChanged.connect(self.scrolled)

    # ---------- utilidades ----------
    def scale_px(self):
        return self.zoom * PX

    def obj(self, oid):
        return self.doc.find_obj(oid)[1] if self.doc else None

    def page_of(self, item):
        return item.parentItem()

    def set_colors(self, colors):
        self.accent = colors["accent"]
        self.setBackgroundBrush(QColor(colors["side"]))
        self.viewport().update()

    # ---------- documento ----------
    def set_doc(self, doc):
        self.finish_edit()
        if self.doc and not self.placing_view:    # si no llegó a colocarse, vale lo que ya tuviera apuntado
            top = self.mapToScene(self.viewport().rect().topLeft())
            self.doc.view = dict(fit=self.fit, zoom=self.zoom, top=top)
        self.doc = doc
        self.clear_caches()
        self.current = -1
        start = self.win.s["zoom"]          # zoom al abrir, elegido en Preferencias
        if doc and doc.view:                # ya estaba abierto en otra pestaña: como se dejó
            self.fit, self.zoom = doc.view["fit"], doc.view["zoom"]
        elif start in ("ancho", "pagina"):
            self.fit = start
        else:
            self.fit, self.zoom = False, int(start) / 100
        self.rebuild()
        self.placing_view = bool(doc)
        if doc:
            QTimer.singleShot(0, lambda: self.place_view(doc))

    def place_view(self, doc):
        """Lleva el PDF recién puesto a la primera página o a donde se dejó al cambiar de pestaña."""
        if self.doc is not doc or not self.placing_view:
            return                          # mientras tanto se ha pasado a otro
        self.placing_view = False
        if not doc.view:
            return self.go_to(0)
        self.translate_view(doc.view["top"] - self.mapToScene(self.viewport().rect().topLeft()))
        self.current = self.current_index()
        self.page_changed.emit(self.current)

    def rebuild(self):
        keep = self.current_index()
        self.finish_edit(commit=False)
        self.clear_text_selection()
        sc = self.scene()
        self.finish_field(False)
        sc.clear()
        self.items, self.highlight, self.hover_line = {}, None, None
        self.ghost, self.field_boxes, self.drawing, self.measure = None, [], None, None
        if not self.doc:
            return
        sizes = [(e["key"], *self.doc.size(e["key"])) for e in self.doc.pages]
        maxw = max(w for _k, w, _h in sizes)
        y = GAP
        for key, w, h in sizes:
            it = PageItem(key, w, h)
            it.setPos((maxw - w) / 2, y)
            sc.addItem(it)
            self.items[key] = it
            y += h + GAP
        sc.setSceneRect(-GAP * 2, 0, maxw + GAP * 4, y)
        self.refresh_objects()
        if self.fit:
            self.refit()
        else:
            self.apply_zoom()
        if keep >= 0:
            self.go_to(min(keep, len(sizes) - 1))
        self.timer.start()

    def refresh_objects(self):
        """Pone en pantalla los textos e imágenes añadidos tal como están en el documento."""
        if not self.doc:
            return
        sel = {i.oid for i in self.scene().selectedItems() if isinstance(i, ObjItem)}
        for key, page in self.items.items():
            want = {o["id"]: o for o in self.doc.objects(key)}
            have = {c.oid: c for c in page.childItems() if isinstance(c, ObjItem)}
            for oid, c in have.items():
                if oid not in want:
                    self.scene().removeItem(c)
            pg = self.doc.page(key)
            for oid, o in want.items():
                c = have.get(oid)
                if c is None:
                    c = ObjItem(self, oid)
                    c.setParentItem(page)
                d = pymupdf.Rect(o["rect"]) * pg.rotation_matrix
                c.prepareGeometryChange()
                c.setPos(d.x0, d.y0)
                c.size = QSizeF(d.width, d.height)
                c.setSelected(oid in sel)
                c.update()
        self.timer.start()

    def changed(self, what):
        if what == "paginas":
            self.clear_caches()
            self.rebuild()
        elif what == "objetos":
            self.clear_text_selection()
            self.refresh_objects()
        elif what == "contenido":           # cambia lo que trae una página (p. ej. un resaltado): se vuelve a pintar
            self.clear_caches()
            self.clear_text_selection()
            self.timer.start()
        self.show_fields(self.tool == "campos")

    def clear_caches(self):
        self.fields_cache.clear()
        self.comments_cache.clear()
        self.lines_cache.clear()
        self.words_cache.clear()
        self.marks_cache.clear()
        self.images_cache.clear()

    # ---------- dibujar ----------
    def visible_pages(self, margin=1.0):
        r = self.mapToScene(self.viewport().rect()).boundingRect()
        r.adjust(0, -r.height() * margin, 0, r.height() * margin)
        return [it for it in self.items.values() if it.sceneBoundingRect().intersects(r)]

    def render_visible(self):
        if not self.doc:
            return
        dpr = self.devicePixelRatioF()
        s = self.scale_px() * dpr
        near = self.visible_pages()
        now = set(id(i) for i in self.visible_pages(0))
        todo = sorted(near, key=lambda i: id(i) not in now)
        view = self.mapToScene(self.viewport().rect()).boundingRect()
        done = 0
        for it in todo:
            rot = self.doc.entry(it.key)["rot"]
            r = it.rect()
            # Con zoom alto la página entera serían cientos de MB: se dibuja entera a menos resolución
            # y, encima, nítido solo el trozo que se ve (y un poco alrededor).
            sb = s if r.width() * r.height() * s * s <= BIG else (BIG / (r.width() * r.height())) ** .5
            want = (round(sb, 3), self.doc.version, rot)
            if it.made != want:
                it.img, it.made = D.render_page(self.doc.page(it.key), sb), want
                it.update()
                done += 1
            if sb < s and id(it) in now:
                seen = it.mapFromScene(view).boundingRect() & r
                if it.detail_rect is None or it.detail_made != (round(s, 3), self.doc.version, rot) or not it.detail_rect.contains(seen):
                    m = max(seen.width(), seen.height()) * .5
                    clip = seen.adjusted(-m, -m, m, m) & r
                    it.detail = D.render_page(self.doc.page(it.key), s, (clip.left(), clip.top(), clip.right(), clip.bottom()))
                    it.detail_rect, it.detail_made = clip, (round(s, 3), self.doc.version, rot)
                    it.update()
                    done += 1
            elif it.detail is not None:
                it.detail = it.detail_rect = it.detail_made = None
                it.update()
            for c in it.childItems():
                if isinstance(c, ObjItem):
                    o = self.obj(c.oid)
                    if not o:
                        continue
                    so = min(s, (BIG / max(1.0, c.size.width() * c.size.height())) ** .5)   # lo añadido, igual de limitado
                    want_o = (round(so, 3), rot, tuple((k, v) for k, v in o.items() if k != "data"), id(o.get("data")))
                    if c.made != want_o:
                        c.img, c.made = D.render_obj(o, rot, so), want_o
                        c.update()
                        done += 1
            if done >= 4:                   # poco a poco, para que la ventana no se congele en PDFs grandes
                self.timer.start(1)
                return
        keep = set(id(i) for i in near)
        for it in self.items.values():      # libera memoria de páginas lejanas
            if id(it) not in keep and (it.img is not None or it.detail is not None):
                it.forget()

    def drawBackground(self, p, rect):
        p.fillRect(rect, self.backgroundBrush())

    # ---------- zoom y desplazamiento ----------
    def apply_zoom(self, anchor=None):
        anchor_scene = self.mapToScene(anchor) if anchor is not None else None
        center = self.mapToScene(self.viewport().rect().center())
        self.setTransform(self.transform().fromScale(self.scale_px(), self.scale_px()))
        if anchor_scene is not None:
            now = self.mapToScene(anchor)
            self.translate_view(anchor_scene - now)
        else:
            self.centerOn(center)
        self.place_editor()
        self.zoom_changed.emit(self.zoom)
        self.timer.start()

    def translate_view(self, d):
        s = self.scale_px()
        self.horizontalScrollBar().setValue(int(self.horizontalScrollBar().value() + d.x() * s))
        self.verticalScrollBar().setValue(int(self.verticalScrollBar().value() + d.y() * s))

    def set_zoom(self, z, anchor=None):
        self.finish_edit()
        self.fit = False
        self.zoom = max(ZOOM_MIN, min(ZOOM_MAX, z))
        self.apply_zoom(anchor)

    def step_zoom(self, up, anchor=None):
        steps = [.25, .33, .5, .67, .75, .9, 1, 1.1, 1.25, 1.5, 1.75, 2, 2.5, 3, 4, 5, 6]
        z = self.zoom
        nxt = next((s for s in steps if s > z + .001), steps[-1]) if up else next((s for s in reversed(steps) if s < z - .001), steps[0])
        self.set_zoom(nxt, anchor)

    def refit(self):
        self.fit_page() if self.fit == "pagina" else self.fit_width()

    def fit_page(self):
        """Una página entera a la vista."""
        if not self.items:
            return
        self.fit = "pagina"
        tallest = max(it.rect().height() for it in self.items.values()) + GAP
        by_h = (self.viewport().height() - 4) / (tallest * PX)
        by_w = (self.viewport().width() - 4) / (self.scene().sceneRect().width() * PX)
        self.zoom = max(ZOOM_MIN, min(ZOOM_MAX, by_h, by_w))
        self.apply_zoom()

    def fit_width(self):
        if not self.items:
            return
        self.fit = "ancho"
        total = self.scene().sceneRect().width()
        avail = self.viewport().width() - 4
        if self.verticalScrollBar().isHidden() and self.scene().sceneRect().height() * avail / total > self.viewport().height():
            avail -= self.verticalScrollBar().sizeHint().width()       # va a salir la barra de desplazamiento
        self.zoom = max(ZOOM_MIN, min(ZOOM_MAX, avail / (total * PX)))
        self.apply_zoom()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if self.fit and self.items:
            idx = self.current_index()
            self.refit()
            if idx >= 0:
                self.go_to(idx, keep_offset=True)

    def wheelEvent(self, e):
        if e.modifiers() & Qt.ControlModifier:
            self.step_zoom(e.angleDelta().y() > 0, e.position().toPoint())
            return
        super().wheelEvent(e)

    def scrolled(self):
        self.place_editor()
        self.timer.start()
        idx = self.current_index()
        if idx != self.current and idx >= 0:
            self.current = idx
            self.page_changed.emit(idx)

    def current_index(self):
        if not self.doc or not self.items:
            return -1
        c = self.mapToScene(self.viewport().rect().center()).y()
        best, dist = 0, None
        for i, e in enumerate(self.doc.pages):
            it = self.items.get(e["key"])
            if not it:
                continue
            r = it.sceneBoundingRect()
            d = 0 if r.top() <= c <= r.bottom() + GAP else min(abs(r.top() - c), abs(r.bottom() - c))
            if dist is None or d < dist:
                best, dist = i, d
                if d == 0:
                    break
        return best

    def go_to(self, idx, keep_offset=False):
        if not self.doc or not 0 <= idx < len(self.doc.pages):
            return
        it = self.items[self.doc.pages[idx]["key"]]
        top = it.sceneBoundingRect().top() - GAP / 2
        self.verticalScrollBar().setValue(int(self.mapFromScene(QPointF(0, top)).y() + self.verticalScrollBar().value()))
        self.current = idx
        self.page_changed.emit(idx)

    def current_key(self):
        i = self.current_index()
        return self.doc.pages[i]["key"] if i >= 0 else None

    # ---------- selección ----------
    def selected_items(self):
        return [i for i in self.scene().selectedItems() if isinstance(i, ObjItem)]

    def selection_changed(self):
        sel = self.selected_items()
        self.selected.emit(self.obj(sel[0].oid) if len(sel) == 1 else None)

    def select(self, oid):
        self.scene().clearSelection()
        for page in self.items.values():
            for c in page.childItems():
                if isinstance(c, ObjItem) and c.oid == oid:
                    c.setSelected(True)
                    return c

    def delete_selected(self):
        sel = self.selected_items()
        if not sel:
            return False
        self.doc.begin()
        for it in sel:
            self.doc.remove(it.oid, record=False)
        return True

    def moved(self, item):
        """Al soltar tras mover o cambiar el tamaño: se apunta en el documento, en un solo paso de deshacer.
        Con varios seleccionados, Qt los mueve todos pero solo avisa al que se arrastró: se miran todos."""
        changes = []
        for it in dict.fromkeys([item, *self.selected_items()]):
            o = self.obj(it.oid)
            if not o or it.parentItem() is None:
                continue
            u = to_f(QRectF(it.pos(), it.size)) * self.doc.page(it.parentItem().key).derotation_matrix
            rect = [u.x0, u.y0, u.x1, u.y1]
            if any(abs(a - b) > .01 for a, b in zip(rect, o["rect"])):
                changes.append((it.oid, rect))
        if changes:
            self.doc.begin()
            for oid, rect in changes:
                self.doc.update(oid, record=False, rect=rect)

    # ---------- ratón ----------
    def page_at(self, scene_pt):
        for it in self.items.values():
            if it.sceneBoundingRect().contains(scene_pt):
                return it
        return None

    def line_at(self, page, scene_pt):
        key = (page.key, self.doc.version, self.doc.entry(page.key)["rot"])
        if key not in self.lines_cache:
            self.lines_cache[key] = self.doc.lines(page.key)
        pg = self.doc.page(page.key)
        local = page.mapFromScene(scene_pt)
        u = pymupdf.Point(local.x(), local.y()) * pg.derotation_matrix
        for ln in self.lines_cache[key]:
            if pymupdf.Rect(ln["rect"]).contains(u):
                return ln, to_q(pymupdf.Rect(ln["rect"]) * pg.rotation_matrix)
        return None, None

    def show_highlight(self, page, qrect):
        if self.highlight is None or self.highlight.scene() is None:
            self.highlight = QGraphicsRectItem()
            self.highlight.setZValue(1)
            self.scene().addItem(self.highlight)
        c = QColor(self.accent)
        pen = QPen(c, 0)
        pen.setCosmetic(True)
        self.highlight.setPen(pen)
        c.setAlpha(45)
        self.highlight.setBrush(c)
        self.highlight.setParentItem(page)
        self.highlight.setRect(qrect.adjusted(-1.5, -1.5, 1.5, 1.5))
        self.highlight.show()

    def hide_highlight(self):
        if self.highlight is not None and self.highlight.scene() is not None:
            self.highlight.hide()

    def mouseMoveEvent(self, e):
        if self.selecting and e.buttons() & Qt.LeftButton:
            self.extend_text_selection(self.mapToScene(e.position().toPoint()))
            return
        if self.drawing:
            self.extend_drawing(self.mapToScene(e.position().toPoint()))
            return
        if self.measure and self.measure.get("active"):
            self.extend_measure(self.mapToScene(e.position().toPoint()))
            return
        super().mouseMoveEvent(e)
        if not self.doc or e.buttons():
            return
        sp = self.mapToScene(e.position().toPoint())
        under = self.itemAt(e.position().toPoint())
        if self.tool == "colocar":
            self.move_ghost(sp)
            return
        if self.tool == "fecha":
            self.viewport().setCursor(Qt.IBeamCursor if self.page_at(sp) else Qt.ArrowCursor)
            return
        if self.tool in DRAW_TOOLS or self.tool in ("nota", "medir"):
            self.viewport().setCursor(Qt.CrossCursor if self.page_at(sp) else Qt.ArrowCursor)
            return
        if self.tool in SELECT_TOOLS[1:]:
            page = self.page_at(sp)
            on_word = page is not None and self.word_index(page, sp) is not None
            self.viewport().setCursor(Qt.IBeamCursor if on_word else Qt.ArrowCursor)
            return
        if self.tool == "campos":
            page = self.page_at(sp)
            f = self.field_at(page, sp) if page else None
            self.viewport().setCursor(Qt.ArrowCursor if not f or f["readonly"] else
                                      Qt.IBeamCursor if f["kind"] == "texto" else Qt.PointingHandCursor)
            if f and f["name"]:
                QToolTip.showText(e.globalPosition().toPoint(), f["name"], self.viewport())
            return
        if self.tool == "cursor" and not isinstance(under, ObjItem):
            page = self.page_at(sp)
            on_word = page is not None and self.word_index(page, sp) is not None
            self.viewport().setCursor(Qt.IBeamCursor if on_word else Qt.ArrowCursor)
            note = self.note_at(page, sp) if page is not None else ""
            if note:
                QToolTip.showText(e.globalPosition().toPoint(), note, self.viewport())
            elif QToolTip.isVisible():
                QToolTip.hideText()
            return
        if self.tool == "cambiar" and not isinstance(under, ObjItem):
            page = self.page_at(sp)
            ln, q = self.line_at(page, sp) if page else (None, None)
            if ln:
                self.show_highlight(page, q)
                self.viewport().setCursor(Qt.IBeamCursor)
                return
            im, q = self.image_at(page, sp) if page else (None, None)
            if im:
                self.show_highlight(page, q)
                self.viewport().setCursor(Qt.PointingHandCursor)
                return
            self.hide_highlight()
            self.viewport().setCursor(Qt.ArrowCursor)
        elif self.tool == "texto" and not isinstance(under, ObjItem):
            self.viewport().setCursor(Qt.IBeamCursor if self.page_at(sp) else Qt.ArrowCursor)
        elif not isinstance(under, ObjItem):
            self.viewport().setCursor(Qt.ArrowCursor)

    def mousePressEvent(self, e):
        if self.editing:
            self.finish_edit()
        if not self.doc or e.button() != Qt.LeftButton:
            return super().mousePressEvent(e)
        pos = e.position().toPoint()
        sp = self.mapToScene(pos)
        under = self.itemAt(pos)
        self.clear_text_selection()
        if isinstance(under, ObjItem):
            if self.tool == "texto" and self.obj(under.oid)["kind"] == "texto":
                self.scene().clearSelection()
                under.setSelected(True)
                return self.edit_item(under)
            return super().mousePressEvent(e)
        page = self.page_at(sp)
        if self.tool == "colocar":
            if page:
                self.place_here(page, sp)
            return
        if self.tool == "fecha":
            if page:
                self.date_here(page, sp)
            return
        if self.tool == "campos":
            if page:
                self.click_field(page, sp)
            return
        if self.tool == "nota":
            if page:
                self.note_here(page, sp)
            return
        if self.tool in DRAW_TOOLS:
            if page:
                self.start_drawing(page, sp)
            return
        if self.tool == "medir":
            if page:
                self.start_measure(page, sp)
            return
        if self.tool in SELECT_TOOLS and page:
            i = self.word_index(page, sp)
            if i is not None:                      # empieza a elegir texto del PDF
                self.scene().clearSelection()
                self.tsel = dict(page=page, a=i, b=i, boxes=[], press=pos)
                self.selecting = True
                return
        if self.tool == "texto" and page:
            self.scene().clearSelection()
            return self.new_text(page, page.mapFromScene(sp))
        if self.tool == "cambiar" and page:
            ln, _q = self.line_at(page, sp)
            if ln:
                self.hide_highlight()
                o = self.doc.take_line(page.key, ln)
                self.clear_caches()
                self.render_visible()
                it = self.select(o["id"])
                if it:
                    self.edit_item(it, fresh=True)
                return
            im, _q = self.image_at(page, sp)
            if im:
                self.hide_highlight()
                self.take_image(page, im)
                return
            self.say.emit(tr('Pasa el ratón por encima de un texto o una imagen del PDF y haz clic para cambiarlo.'))
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        if self.selecting and e.button() == Qt.LeftButton:
            self.selecting = False
            if (e.position().toPoint() - self.tsel["press"]).manhattanLength() < 4:
                self.clear_text_selection()        # un clic sin arrastrar no elige nada
            elif self.tool in SELECT_TOOLS[1:]:
                self.mark_selection(self.tool)     # con «Resaltar», «Subrayar» o «Tachar» se marca al soltar
            else:
                self.open_text_menu()
            return
        if self.drawing and e.button() == Qt.LeftButton:
            self.finish_drawing()
            return
        if self.measure and self.measure.get("active") and e.button() == Qt.LeftButton:
            self.measure["active"] = False
            if self.measure["a"] == self.measure["b"]:
                self.clear_measure()
            self.win.measured(self.measure["text"] if self.measure else "")
            return
        super().mouseReleaseEvent(e)

    def mouseDoubleClickEvent(self, e):
        """Doble clic en una palabra del PDF: la elige y saca el menú (como en Acrobat)."""
        if self.doc and self.tool == "cursor" and e.button() == Qt.LeftButton:
            pos = e.position().toPoint()
            sp = self.mapToScene(pos)
            page = None if isinstance(self.itemAt(pos), ObjItem) else self.page_at(sp)
            i = self.word_index(page, sp) if page else None
            if i is not None:
                self.selecting = False
                self.tsel = dict(page=page, a=i, b=i, boxes=[])
                self.draw_text_selection()
                self.open_text_menu()
                return
        super().mouseDoubleClickEvent(e)

    def keyPressEvent(self, e):
        if e.matches(QKeySequence.Copy) and self.tsel:
            self.copy_selection()
            return
        if e.matches(QKeySequence.SelectAll) and self.select_all_text():
            return
        if e.key() in (Qt.Key_Delete, Qt.Key_Backspace) and self.delete_selected():
            return
        if e.key() == Qt.Key_Escape:
            self.stop_placing()
            self.cancel_drawing()
            self.clear_measure()
            self.clear_text_selection()
            self.scene().clearSelection()
            self.tool_done.emit()
            return
        if e.matches(QKeySequence.Paste) and self.paste():
            return
        super().keyPressEvent(e)

    def paste(self):
        img = QApplication.clipboard().image()
        if img.isNull() or not self.doc:
            return False
        self.win.insert_image_data(img)
        return True

    # ---------- imágenes que trae el PDF ----------
    def image_at(self, page, scene_pt):
        """La imagen del PDF que hay en ese punto (la más pequeña si hay varias) y su caja en pantalla."""
        key = (page.key, self.doc.version, self.doc.entry(page.key)["rot"])
        if key not in self.images_cache:
            self.images_cache[key] = self.doc.images(page.key)
        u = self.unrotated(page, scene_pt)
        hits = [im for im in self.images_cache[key] if pymupdf.Rect(im["rect"]).contains(u)]
        if not hits:
            return None, None
        im = min(hits, key=lambda im: pymupdf.Rect(im["rect"]).get_area())
        return im, to_q(pymupdf.Rect(im["rect"]) * self.doc.page(page.key).rotation_matrix)

    def take_image(self, page, im):
        """Saca una imagen del PDF para moverla, cambiarle el tamaño, borrarla o reemplazarla."""
        o = self.doc.take_image(page.key, im)
        if o is None:
            self.say.emit(tr('Esa imagen no se puede cambiar.'))
            return None
        self.clear_caches()
        self.render_visible()
        self.tool_done.emit()
        self.select(o["id"])
        if self.replace_next:
            self.replace_next = False
            QTimer.singleShot(0, self.win.replace_image)
        else:
            self.say.emit(tr('Imagen lista: muévela, cambia su tamaño, bórrala o reemplázala.'))
        return o

    def contextMenuEvent(self, e):
        """Clic derecho en una imagen (del PDF o añadida): reemplazarla, moverla o borrarla."""
        if not self.doc or self.editing:
            return super().contextMenuEvent(e)
        pos = e.pos()
        sp = self.mapToScene(pos)
        under = self.itemAt(pos)
        m = QMenu(self)
        cpage = None if isinstance(under, ObjItem) else self.page_at(sp)
        com = self.comment_at(cpage, sp, False) if cpage else None
        if com:
            m.addAction(tr('Editar el texto del comentario…'), lambda: self.win.edit_comment(cpage.key, com))
            m.addAction(tr('Borrar comentario'), lambda: self.doc.delete_comment(cpage.key, com["xref"]))
            m.exec(e.globalPos())
            return
        if isinstance(under, ObjItem) and self.obj(under.oid) and self.obj(under.oid)["kind"] == "imagen":
            self.scene().clearSelection()
            under.setSelected(True)
            m.addAction(tr('Reemplazar imagen…'), self.win.replace_image)
            m.addAction(tr('Borrar imagen'), self.delete_selected)
        else:
            page = None if isinstance(under, ObjItem) else self.page_at(sp)
            im, _q = self.image_at(page, sp) if page else (None, None)
            if not im:
                return super().contextMenuEvent(e)

            def take(then=None):
                o = self.take_image(page, im)
                if o and then:
                    then()
            m.addAction(tr('Reemplazar imagen…'), lambda: (setattr(self, "replace_next", True), take()))
            m.addAction(tr('Mover o cambiar el tamaño'), take)
            m.addAction(tr('Borrar imagen'), lambda: take(self.delete_selected))
        m.exec(e.globalPos())

    # ---------- elegir texto del PDF ----------
    def page_words(self, page):
        key = (page.key, self.doc.version, self.doc.entry(page.key)["rot"])
        if key not in self.words_cache:
            self.words_cache[key] = self.doc.words(page.key)
        return self.words_cache[key]

    def page_marks(self, page):
        key = (page.key, self.doc.version, self.doc.entry(page.key)["rot"])
        if key not in self.marks_cache:
            self.marks_cache[key] = self.doc.marks(page.key)
        return self.marks_cache[key]

    def unrotated(self, page, scene_pt):
        local = page.mapFromScene(scene_pt)
        return pymupdf.Point(local.x(), local.y()) * self.doc.page(page.key).derotation_matrix

    def word_index(self, page, scene_pt):
        return S.word_at(self.page_words(page), self.unrotated(page, scene_pt))

    def note_at(self, page, scene_pt):
        c = self.comment_at(page, scene_pt)
        return c["text"] if c else ""

    def page_comments(self, page):
        key = (page.key, self.doc.version, self.doc.entry(page.key)["rot"])
        if key not in self.comments_cache:
            self.comments_cache[key] = self.doc.page_comments(page.key)
        return self.comments_cache[key]

    def comment_at(self, page, scene_pt, with_text=True):
        """El comentario que hay en ese punto (el más pequeño si se tocan varios); con `with_text`, solo los que tienen texto."""
        u = self.unrotated(page, scene_pt)
        hits = [c for c in self.page_comments(page) if (c["text"] or not with_text) and pymupdf.Rect(c["rect"]).contains(u)]
        return min(hits, key=lambda c: pymupdf.Rect(c["rect"]).get_area()) if hits else None

    def extend_text_selection(self, scene_pt):
        t = self.tsel
        if not t:
            return
        i = S.nearest_word(self.page_words(t["page"]), self.unrotated(t["page"], scene_pt))
        if i is not None and (i != t["b"] or not t["boxes"]):
            t["b"] = i
            self.draw_text_selection()

    def selection_rects(self):
        """Cajas (medidas de la página sin girar) de las líneas elegidas."""
        t = self.tsel
        return S.line_rects(self.page_words(t["page"]), t["a"], t["b"]) if t else []

    def draw_text_selection(self):
        t = self.tsel
        for b in t["boxes"]:
            if b.scene() is not None:
                self.scene().removeItem(b)
        t["boxes"] = []
        pg = self.doc.page(t["page"].key)
        c = QColor(self.accent)
        c.setAlpha(80)
        for r in self.selection_rects():
            box = QGraphicsRectItem(to_q(r * pg.rotation_matrix), t["page"])
            box.setPen(Qt.NoPen)
            box.setBrush(c)
            box.setZValue(1)
            t["boxes"].append(box)

    def clear_text_selection(self):
        t, self.tsel, self.selecting = self.tsel, None, False
        if t:
            for b in t["boxes"]:
                if b.scene() is not None:
                    self.scene().removeItem(b)

    def select_all_text(self):
        """Ctrl+A: todo el texto de la página que se está viendo."""
        if not self.doc or self.tool != "cursor" or self.editing:
            return False
        key = self.current_key()
        page = self.items.get(key) if key is not None else None
        words = self.page_words(page) if page else []
        if not words:
            return False
        self.clear_text_selection()
        self.tsel = dict(page=page, a=0, b=len(words) - 1, boxes=[])
        self.draw_text_selection()
        return True

    def selection_marks(self):
        """Marcas (resaltados…) que tocan el texto elegido."""
        rects = [r + (-.5, -.5, .5, .5) for r in self.selection_rects()]
        return [m["xref"] for m in self.page_marks(self.tsel["page"]) if any(pymupdf.Rect(m["rect"]).intersects(r) for r in rects)]

    def open_text_menu(self):
        if not self.tsel or not self.tsel["boxes"]:
            return
        if self.text_menu is None:
            self.text_menu = S.TextMenu(self.win, self)
        last = self.tsel["boxes"][-1].sceneBoundingRect()
        first = self.tsel["boxes"][0].sceneBoundingRect()
        x = (min(first.left(), last.left()) + max(first.right(), last.right())) / 2
        pt = self.viewport().mapToGlobal(self.mapFromScene(QPointF(x, max(first.bottom(), last.bottom()))))
        pt.setY(pt.y() + 8)
        self.text_menu.show_for(pt, bool(self.selection_marks()))

    def selected_text(self):
        t = self.tsel
        return S.joined_text(self.page_words(t["page"]), t["a"], t["b"]) if t else ""

    def copy_selection(self):
        text = self.selected_text()
        if text:
            QApplication.clipboard().setText(text)
            self.say.emit(tr('Texto copiado.'))

    def mark_selection(self, kind, note=""):
        t = self.tsel
        if not t:
            return
        rects = self.selection_rects()
        self.clear_text_selection()
        self.doc.mark(t["page"].key, rects, kind, note)

    def comment_selection(self):
        if not self.tsel:
            return
        text, ok = QInputDialog.getMultiLineText(self.win, tr('Comentario'), tr('Escribe el comentario. Se verá al pasar el ratón por el texto resaltado.'))
        if ok and text.strip():
            self.mark_selection("comentar", text.strip())

    def unmark_selection(self):
        if self.tsel:
            xrefs = self.selection_marks()
            key = self.tsel["page"].key
            self.clear_text_selection()
            self.doc.unmark(key, xrefs)

    def selected_lines(self):
        """Líneas del PDF (como las da Document.lines) que tienen alguna palabra elegida, en orden."""
        t = self.tsel
        words = self.page_words(t["page"])
        lines = self.doc.lines(t["page"].key)
        out = []
        for w in words[min(t["a"], t["b"]):max(t["a"], t["b"]) + 1]:
            c = pymupdf.Rect(w["rect"])
            mid = pymupdf.Point((c.x0 + c.x1) / 2, (c.y0 + c.y1) / 2)
            ln = next((ln for ln in lines if pymupdf.Rect(ln["rect"]).contains(mid)), None)
            if ln is not None and not any(ln is x for x in out):
                out.append(ln)
        return out

    def style_selection(self, prop):
        """Negrita o cursiva en las líneas elegidas. Se cambia la línea entera: pasa a ser un texto que se puede mover y retocar."""
        if not self.tsel:
            return
        key, lines = self.tsel["page"].key, self.selected_lines()
        self.clear_text_selection()
        if not lines:
            return
        value = not all(ln[prop] for ln in lines)
        objs = self.doc.take_lines(key, lines, **{prop: value})
        self.clear_caches()
        self.render_visible()
        if objs:
            self.select(objs[-1]["id"])

    def edit_selection(self):
        """Pasa la línea elegida a modo escribir, como con «Cambiar texto»."""
        if not self.tsel:
            return
        key, lines = self.tsel["page"].key, self.selected_lines()
        self.clear_text_selection()
        if not lines:
            return
        o = self.doc.take_line(key, lines[0])
        self.clear_caches()
        self.render_visible()
        it = self.select(o["id"])
        if it:
            self.edit_item(it, fresh=True)

    # ---------- colocar firmas, marcas y sellos ----------
    def start_placing(self, data, w, h, hint=""):
        """Lo siguiente que se haga clic en una página pone ahí esta imagen (w × h puntos, derecha como se ve la página)."""
        self.finish_edit()
        self.clear_text_selection()
        self.placing = dict(data=data, w=w, h=h)
        img = QImage.fromData(data)
        if self.ghost is None or self.ghost.scene() is None:
            self.ghost = QGraphicsPixmapItem()
            self.ghost.setZValue(5)
            self.ghost.setOpacity(.55)
            self.ghost.setTransformationMode(Qt.SmoothTransformation)
            self.scene().addItem(self.ghost)
        pix = QPixmap.fromImage(img)
        self.ghost.setPixmap(pix)
        self.ghost.setScale(w / max(1, pix.width()))
        self.ghost.hide()
        self.viewport().setCursor(Qt.CrossCursor)
        if hint:
            self.say.emit(hint)

    def move_ghost(self, sp):
        if not self.placing or self.ghost is None:
            return
        page = self.page_at(sp)
        self.ghost.setVisible(page is not None)
        self.ghost.setPos(sp.x() - self.placing["w"] / 2, sp.y() - self.placing["h"] / 2)
        self.viewport().setCursor(Qt.CrossCursor if page else Qt.ForbiddenCursor)

    def stop_placing(self):
        self.placing = None
        if self.ghost is not None and self.ghost.scene() is not None:
            self.ghost.hide()

    def place_here(self, page, sp):
        p = self.placing
        if not p:
            return
        local = page.mapFromScene(sp)
        o = self.win.add_image_at(page.key, p["data"], p["w"], p["h"], (local.x(), local.y()))
        self.stop_placing()
        self.tool_done.emit()
        if o:
            self.select(o["id"])

    def date_here(self, page, sp):
        """Pone la fecha de hoy donde se ha hecho clic, con el estilo del texto nuevo."""
        from .relleno import today
        local = page.mapFromScene(sp)
        st = self.style_defaults()
        x, y = local.x(), local.y() - st["size"] * .6
        w = st["size"] * 6
        pg = self.doc.page(page.key)
        u = to_f(QRectF(x, y, w, st["size"] * 1.3)) * pg.derotation_matrix
        o = dict(kind="texto", text=today(), rot=self.doc.entry(page.key)["rot"], rect=[u.x0, u.y0, u.x1, u.y1], **st)
        D.fit_text(o)
        o = self.doc.add(page.key, o)
        self.tool_done.emit()
        self.select(o["id"])

    # ---------- comentarios: notas, dibujos y formas ----------
    def note_here(self, page, sp):
        text, ok = QInputDialog.getMultiLineText(self.win, tr('Nota'), tr('Escribe la nota. Se verá al pasar el ratón por el icono.'))
        if ok and text.strip():
            u = self.unrotated(page, sp)
            self.doc.add_note(page.key, (u.x - 8, u.y - 8), text.strip())
            self.tool_done.emit()

    def draw_pen(self):
        pen = QPen(QColor(self.win.s["c_color"]), self.win.s["c_grosor"], Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        return pen

    def start_drawing(self, page, sp):
        local = page.mapFromScene(sp)
        item = QGraphicsPathItem(page)
        item.setPen(self.draw_pen())
        item.setZValue(3)
        self.drawing = dict(page=page, kind=self.tool, pts=[local], item=item)

    def extend_drawing(self, sp):
        d = self.drawing
        local = d["page"].mapFromScene(sp)
        r = d["page"].rect()
        local.setX(min(max(local.x(), r.left()), r.right()))       # sin salirse de la página
        local.setY(min(max(local.y(), r.top()), r.bottom()))
        if d["kind"] == "dibujar":
            d["pts"].append(local)
        else:
            d["pts"] = [d["pts"][0], local]
        d["item"].setPath(self.shape_path(d["kind"], d["pts"]))

    @staticmethod
    def shape_path(kind, pts):
        path = QPainterPath()
        if len(pts) < 2:
            return path
        a, b = pts[0], pts[-1]
        if kind == "dibujar":
            path.moveTo(a)
            for p in pts[1:]:
                path.lineTo(p)
        elif kind == "rect":
            path.addRect(QRectF(a, b).normalized())
        elif kind == "ovalo":
            path.addEllipse(QRectF(a, b).normalized())
        else:
            path.moveTo(a)
            path.lineTo(b)
            if kind == "flecha":
                import math
                ang = math.atan2(b.y() - a.y(), b.x() - a.x())
                for da in (2.6, -2.6):
                    path.moveTo(b)
                    path.lineTo(b + QPointF(math.cos(ang + da) * 10, math.sin(ang + da) * 10))
        return path

    def cancel_drawing(self):
        d, self.drawing = self.drawing, None
        if d and d["item"].scene() is not None:
            self.scene().removeItem(d["item"])

    def finish_drawing(self):
        d = self.drawing
        self.cancel_drawing()
        if not d or len(d["pts"]) < 2:
            return
        pg = self.doc.page(d["page"].key)
        pts = [pymupdf.Point(p.x(), p.y()) * pg.derotation_matrix for p in d["pts"]]
        color, width = self.win.s["c_color"], float(self.win.s["c_grosor"])
        if d["kind"] == "dibujar":
            self.doc.add_ink(d["page"].key, [[(p.x, p.y) for p in pts]], color, width)
        else:
            self.doc.add_shape(d["page"].key, d["kind"], pts[0], pts[-1], color, width)

    # ---------- medir ----------
    def start_measure(self, page, sp):
        self.clear_measure()
        local = page.mapFromScene(sp)
        line = QGraphicsPathItem(page)
        pen = QPen(QColor(self.accent), 2)
        pen.setCosmetic(True)
        line.setPen(pen)
        line.setZValue(5)
        tag = Tag(page, self.accent)
        self.measure = dict(page=page, kind=self.win.s["medir_tipo"], a=local, b=local, text="", line=line, tag=tag, active=True)

    def extend_measure(self, sp):
        from . import medir
        m = self.measure
        local = m["page"].mapFromScene(sp)
        r = m["page"].rect()
        local.setX(min(max(local.x(), r.left()), r.right()))
        local.setY(min(max(local.y(), r.top()), r.bottom()))
        m["b"] = local
        a, b = (m["a"].x(), m["a"].y()), (local.x(), local.y())
        unit, scale = self.win.s["medir_unidad"], self.win.s["medir_escala"]
        path = QPainterPath()
        if m["kind"] == "area":
            path.addRect(QRectF(m["a"], local).normalized())
            m["text"] = medir.area_text(a, b, unit, scale)
            m["tag"].setPos(QRectF(m["a"], local).normalized().center())
        else:
            import math
            path.moveTo(m["a"])
            path.lineTo(local)
            ang = math.atan2(b[1] - a[1], b[0] - a[0]) + math.pi / 2
            for pt in (m["a"], local):                      # rayitas en los extremos
                d = QPointF(math.cos(ang), math.sin(ang)) * (5 / max(.01, self.scale_px()))
                path.moveTo(pt - d)
                path.lineTo(pt + d)
            m["text"] = medir.distance_text(a, b, unit, scale)
            m["tag"].setPos((m["a"] + local) / 2)
        m["line"].setPath(path)
        m["tag"].set_text(m["text"])
        m["tag"].update()
        self.win.measured(m["text"])

    def clear_measure(self):
        m, self.measure = self.measure, None
        if m:
            for it in (m["line"], m["tag"]):
                if it.scene() is not None:
                    self.scene().removeItem(it)
            self.win.measured("")

    def keep_measure(self):
        """Pasa la medida al PDF: la línea o el rectángulo y la medida escrita al lado (como comentario)."""
        m = self.measure
        if not m or not m["text"] or m.get("active"):
            return False
        pg = self.doc.page(m["page"].key)
        a = pymupdf.Point(m["a"].x(), m["a"].y()) * pg.derotation_matrix
        b = pymupdf.Point(m["b"].x(), m["b"].y()) * pg.derotation_matrix
        self.clear_measure()
        self.doc.add_measure(m["page"].key, m["kind"], a, b, m["text"], self.win.s["c_color"])
        return True

    # ---------- campos de formulario ----------
    def page_fields(self, page):
        key = (page.key, self.doc.version, self.doc.entry(page.key)["rot"])
        if key not in self.fields_cache:
            self.fields_cache[key] = self.doc.fields(page.key)
        return self.fields_cache[key]

    def field_at(self, page, sp):
        u = self.unrotated(page, sp)
        return next((f for f in self.page_fields(page) if pymupdf.Rect(f["rect"]).contains(u)), None)

    def show_fields(self, on):
        """Con «Rellenar campos», un recuadro de color marca cada campo del formulario."""
        for b in self.field_boxes:
            if b.scene() is not None:
                self.scene().removeItem(b)
        self.field_boxes = []
        if not on or not self.doc:
            return
        c = QColor(self.accent)
        for page in self.items.values():
            pg = self.doc.page(page.key)
            for f in self.page_fields(page):
                box = QGraphicsRectItem(to_q(pymupdf.Rect(f["rect"]) * pg.rotation_matrix), page)
                pen = QPen(c, 0)
                pen.setCosmetic(True)
                box.setPen(pen)
                fill = QColor(c)
                fill.setAlpha(18 if f["readonly"] else 40)
                box.setBrush(fill)
                box.setZValue(1)
                self.field_boxes.append(box)

    def click_field(self, page, sp):
        f = self.field_at(page, sp)
        if not f:
            self.say.emit(tr('Haz clic en un campo del formulario (los recuadros de color) para rellenarlo.'))
            return
        if f["readonly"]:
            self.say.emit(tr('Ese campo no se puede cambiar: el PDF lo tiene bloqueado.'))
            return
        if f["kind"] in ("casilla", "opcion"):
            self.doc.set_field(page.key, f["xref"], not f["value"] if f["kind"] == "casilla" else True)
            return
        if f["kind"] == "lista":
            m = QMenu(self)
            for opt in f["options"]:
                a = m.addAction(opt, lambda opt=opt: self.doc.set_field(page.key, f["xref"], opt))
                a.setCheckable(True)
                a.setChecked(opt == f["value"])
            m.exec(self.viewport().mapToGlobal(self.mapFromScene(sp)))
            return
        self.edit_field(page, f)

    def edit_field(self, page, f):
        """Caja para escribir encima del campo de texto. Intro o hacer clic fuera lo guarda; Esc lo deja como estaba."""
        self.finish_field()
        pg = self.doc.page(page.key)
        r = to_q(pymupdf.Rect(f["rect"]) * pg.rotation_matrix)
        tl = self.mapFromScene(page.mapToScene(r.topLeft()))
        br = self.mapFromScene(page.mapToScene(r.bottomRight()))
        ed = (QPlainTextEdit if f["multiline"] else QLineEdit)(self.viewport())
        ed.setObjectName("editor")
        ed.setPlainText(f["value"]) if f["multiline"] else ed.setText(f["value"])
        ed.setGeometry(QRectF(tl, br).toRect().adjusted(-1, -1, 1, 1))
        ed.setStyleSheet(f"font-size: {max(9, round(min(12, r.height() * .62) * self.scale_px()))}px; padding: 0 3px;")
        self.field_edit = dict(editor=ed, key=page.key, f=f)
        if isinstance(ed, QLineEdit):
            ed.returnPressed.connect(lambda: QTimer.singleShot(0, self.finish_field))
            ed.editingFinished.connect(lambda: QTimer.singleShot(0, self.finish_field))
        ed.installEventFilter(self)
        ed.show()
        ed.setFocus()

    def eventFilter(self, obj, e):
        fe = self.field_edit
        if fe and obj is fe["editor"]:
            from PySide6.QtCore import QEvent
            if e.type() == QEvent.KeyPress and e.key() == Qt.Key_Escape:
                QTimer.singleShot(0, lambda: self.finish_field(False))
                return True
            if e.type() == QEvent.FocusOut and isinstance(obj, QPlainTextEdit):
                QTimer.singleShot(0, self.finish_field)
        return super().eventFilter(obj, e)

    def finish_field(self, commit=True):
        fe, self.field_edit = self.field_edit, None
        if not fe:
            return
        ed = fe["editor"]
        text = ed.toPlainText() if isinstance(ed, QPlainTextEdit) else ed.text()
        ed.removeEventFilter(self)
        ed.hide()
        ed.deleteLater()
        if commit and self.doc and text != fe["f"]["value"]:
            self.doc.set_field(fe["key"], fe["f"]["xref"], text)

    # ---------- textos ----------
    def style_defaults(self):
        s = self.win.s
        return dict(font=s["fuente"], size=float(s["tamano"]), color=s["color"], bold=s["negrita"], italic=s["cursiva"], align=s["alinear"])

    def new_text(self, page, local):
        """Empieza a escribir un texto nuevo donde se ha hecho clic."""
        pr = page.rect()
        st = self.style_defaults()
        x = max(0, min(local.x(), pr.right() - 40))
        y = max(0, min(local.y() - st["size"] * .6, pr.bottom() - st["size"]))
        w = max(60, min(260, pr.right() - x - 8))
        self.open_editor(page, None, QRectF(x, y, w, st["size"] * 1.3), dict(kind="texto", text="", rot=self.doc.entry(page.key)["rot"], **st))

    def edit_item(self, item, fresh=False):
        o = self.obj(item.oid)
        if not o:
            return
        item.hide()
        self.open_editor(self.page_of(item), item, QRectF(item.pos(), item.size), dict(o), fresh)

    def open_editor(self, page, item, rect, o, fresh=False):
        self.finish_edit()
        ed = Editor(self.viewport())
        ed.setPlainText(o["text"])
        self.editing = dict(editor=ed, page=page, item=item, rect=rect, o=o, fresh=fresh)
        self.style_editor()
        self.place_editor()
        ed.show()
        ed.setFocus()
        cur = ed.textCursor()
        cur.movePosition(cur.MoveOperation.End)
        ed.setTextCursor(cur)
        ed.done.connect(lambda _c: QTimer.singleShot(0, self.finish_edit))
        ed.grow()

    def style_editor(self, **changes):
        """Aplica el estilo del texto a la caja donde se escribe (también si se cambia mientras se escribe)."""
        if not self.editing:
            return
        ed, o = self.editing["editor"], self.editing["o"]
        o.update(changes)
        # La hoja de estilo general fija el tamaño de letra de todo: aquí se cambia también con estilo.
        px = max(6, round(o["size"] * self.scale_px()))
        ed.setStyleSheet(f"color: {o['color']}; font-family: '{o['font']}'; font-size: {px}px; "
                         f"font-weight: {700 if o['bold'] else 400}; font-style: {'italic' if o['italic'] else 'normal'};")
        doc_opt = ed.document().defaultTextOption()
        doc_opt.setAlignment({0: Qt.AlignLeft, 1: Qt.AlignHCenter, 2: Qt.AlignRight}.get(o["align"], Qt.AlignLeft))
        ed.document().setDefaultTextOption(doc_opt)
        ed.grow()

    def place_editor(self):
        if not self.editing:
            return
        ed, page, rect = self.editing["editor"], self.editing["page"], self.editing["rect"]
        tl = self.mapFromScene(page.mapToScene(rect.topLeft()))
        w = max(40, round(rect.width() * self.scale_px()))
        ed.base_h = max(16, round(rect.height() * self.scale_px()))
        ed.setGeometry(tl.x(), tl.y(), w + 4, max(ed.base_h, ed.height()))
        ed.grow()

    def finish_edit(self, commit=True):
        self.finish_field(commit)
        ed_info, self.editing = self.editing, None
        if not ed_info:
            return
        ed, page, item, rect, o = ed_info["editor"], ed_info["page"], ed_info["item"], ed_info["rect"], ed_info["o"]
        text = ed.toPlainText().rstrip()
        ed.hide()
        ed.deleteLater()
        if item is not None and item.scene() is not None:
            item.show()
        if not commit or not self.doc:
            return
        if item is None:                           # texto nuevo
            if not text.strip():
                return
            pg = self.doc.page(page.key)
            u = to_f(rect) * pg.derotation_matrix
            o.update(text=text, rect=[u.x0, u.y0, u.x1, u.y1])
            D.fit_text(o)
            new = self.doc.add(page.key, o)
            self.select(new["id"])
            self.tool_done.emit()
            return
        cur = self.obj(item.oid)
        if not cur:
            return
        if ed_info["fresh"] and text == cur["text"]:
            self.doc.cancel_last()                 # se abrió un texto del PDF y no se cambió: queda como estaba
            return
        if not text.strip():
            self.doc.remove(item.oid, record=not ed_info["fresh"])
        elif text != cur["text"]:
            self.doc.update(item.oid, record=not ed_info["fresh"], text=text)
        self.select(item.oid)
