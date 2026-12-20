"""Seleccionar el texto que trae el PDF arrastrando el ratón, y el menú que sale encima (como en Acrobat):
comentar, resaltar, subrayar, tachar, negrita, cursiva, copiar el texto y editarlo."""
import pymupdf
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QGuiApplication, QKeySequence
from PySide6.QtWidgets import QFrame, QHBoxLayout, QVBoxLayout, QWidget
from .idioma import tr


def word_at(words, u, margin=1.0):
    """Índice de la palabra que hay justo en el punto `u` (medidas de la página sin girar), o None."""
    for i, w in enumerate(words):
        r = pymupdf.Rect(w["rect"]) + (-margin, -margin, margin, margin)
        if r.contains(u):
            return i
    return None


def nearest_word(words, u):
    """Índice de la palabra más cercana al punto: primero la de su misma altura (la línea), luego la más próxima."""
    best, score = None, None
    for i, w in enumerate(words):
        x0, y0, x1, y1 = w["rect"]
        dy = max(0, y0 - u.y, u.y - y1)
        dx = max(0, x0 - u.x, u.x - x1)
        s = dy * 1000 + dx
        if score is None or s < score:
            best, score = i, s
    return best


def line_rects(words, a, b):
    """Una caja por cada línea con palabras elegidas (de la a a la b), para pintarlas o marcarlas."""
    out, cur, last = [], None, None
    for w in words[min(a, b):max(a, b) + 1]:
        r = pymupdf.Rect(w["rect"])
        if cur is not None and w["line"] == last:
            cur |= r
        else:
            if cur is not None:
                out.append(cur)
            cur, last = r, w["line"]
    if cur is not None:
        out.append(cur)
    return out


def joined_text(words, a, b):
    """El texto elegido: palabras de la misma línea separadas por espacios y cada línea en la suya."""
    lines, last = [], None
    for w in words[min(a, b):max(a, b) + 1]:
        if w["line"] == last:
            lines[-1].append(w["text"])
        else:
            lines.append([w["text"]])
            last = w["line"]
    return "\n".join(" ".join(ln) for ln in lines)


class TextMenu(QWidget):
    """Menú flotante para el texto elegido. Se crea una vez; `show_for` lo abre con las acciones de ese momento."""

    def __init__(self, win, canvas):
        super().__init__(win, Qt.Popup | Qt.FramelessWindowHint | Qt.NoDropShadowWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFocusPolicy(Qt.StrongFocus)
        self.canvas = canvas
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        box = QFrame()
        box.setObjectName("textmenu")
        box.setAttribute(Qt.WA_StyledBackground)
        outer.addWidget(box)
        v = QVBoxLayout(box)
        v.setContentsMargins(6, 6, 6, 6)
        v.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(2)

        def act(fn):
            return lambda: (self.hide(), fn())

        c = canvas
        self.icons = {
            "comentar": win.tool_button("nota", tr('Añadir un comentario'), act(c.comment_selection)),
            "resaltar": win.tool_button("resaltar", tr('Resaltar texto'), act(lambda: c.mark_selection("resaltar"))),
            "subrayar": win.tool_button("subrayar", tr('Subrayar texto'), act(lambda: c.mark_selection("subrayar"))),
            "tachar": win.tool_button("tachar", tr('Tachar texto'), act(lambda: c.mark_selection("tachar"))),
            "sep": None,
            "negrita": win.tool_button("negrita", tr('Negrita (toda la línea)'), act(lambda: c.style_selection("bold"))),
            "cursiva": win.tool_button("cursiva", tr('Cursiva (toda la línea)'), act(lambda: c.style_selection("italic"))),
        }
        for k, b in self.icons.items():
            if b is None:
                s = QFrame()
                s.setObjectName("sep")
                s.setFixedSize(1, 22)
                top.addSpacing(4)
                top.addWidget(s)
                top.addSpacing(4)
            else:
                top.addWidget(b)
        v.addLayout(top)
        line = QFrame()
        line.setObjectName("sep")
        line.setFixedHeight(1)
        v.addSpacing(3)
        v.addWidget(line)
        v.addSpacing(3)

        def item(icon, text, fn, key=None):
            b = win.tool_button(icon, text, act(fn), text, key=key)
            v.addWidget(b, 0, Qt.AlignLeft)
            return b

        self.b_copy = item("copiar", tr('Copiar texto'), c.copy_selection, "Ctrl+C")
        self.b_edit = item("cambiar", tr('Editar texto'), c.edit_selection)
        self.b_unmark = item("goma", tr('Quitar resaltado, subrayado y tachado'), c.unmark_selection)

    def keyPressEvent(self, e):
        if e.matches(QKeySequence.Copy):
            self.hide()
            self.canvas.copy_selection()
            return
        super().keyPressEvent(e)

    def show_for(self, global_pos, has_marks):
        self.b_unmark.setVisible(has_marks)
        self.adjustSize()
        screen = QGuiApplication.screenAt(global_pos) or QGuiApplication.primaryScreen()
        area = screen.availableGeometry()
        x = min(max(area.left(), global_pos.x() - self.width() // 2), area.right() - self.width())
        y = global_pos.y()
        if y + self.height() > area.bottom():          # no cabe debajo: encima de la selección
            y = global_pos.y() - self.height() - 40
        self.move(QPoint(x, max(area.top(), y)))
        self.show()
        self.raise_()
        self.setFocus()
