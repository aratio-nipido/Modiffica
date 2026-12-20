"""El PDF abierto y todos sus cambios, sin nada de ventanas.

Cómo se guarda el trabajo mientras se edita:
- `src` es el PDF tal como se abrió. Solo cambia al modificar un texto que ya traía.
- `pages` es la lista de páginas que se verán, en orden: de qué página de `src` sale cada una y su giro.
  Girar, borrar y reordenar solo cambian esta lista, por eso son instantáneos.
- `objs` guarda, por página, lo añadido encima (textos e imágenes). Se puede mover y cambiar
  hasta guardar; al guardar se escribe dentro del PDF.
Todas las medidas están en puntos de la página sin girar, que es lo que usa PyMuPDF.
"""
import copy, itertools, os, re, tempfile
import pymupdf
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QImage
from . import core

UNDO_MAX = 60
HEAVY_MAX = 400_000_000   # bytes de copias enteras del PDF que puede guardar el historial (cambiar textos en PDFs grandes)
_ids = itertools.count(1)


def new_id():
    return next(_ids)


def rgb(color):
    c = color.lstrip("#")
    return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))


def hex_color(n):
    return "#%06x" % (n & 0xFFFFFF)


def text_width(o):
    """Ancho de la caja en el sentido en que se lee el texto."""
    r = pymupdf.Rect(o["rect"])
    return r.width if o["rot"] in (0, 180) else r.height


def put_text(page, rect, o):
    """Escribe un texto añadido. Se usa igual para verlo en pantalla y para guardarlo, así coinciden."""
    name, file = core.font_file(o["font"], o["bold"], o["italic"])
    return page.insert_textbox(rect, o["text"], fontsize=o["size"], fontname=name, fontfile=file,
                               color=rgb(o["color"]), rotate=o["rot"], align=o["align"])


def fix_spaces(pdf):
    """En Arial (y otras de Windows) el espacio y el espacio duro son la misma letra, y PyMuPDF anota los espacios
    como espacios duros: al copiar o buscar en el PDF, «con Modiffica» no se encontraba. Se anotan como espacios."""
    done = set()
    for page in pdf:
        for xref, _ext, kind, _base, name, _enc in page.get_fonts():
            if xref in done or kind != "Type0" or not name.startswith("M"):    # solo las fuentes que pone Modiffica
                continue
            done.add(xref)
            ref = pdf.xref_get_key(xref, "ToUnicode")
            if ref[0] != "xref":
                continue
            tu = int(ref[1].split()[0])
            data = pdf.xref_stream(tu)
            fixed = re.sub(rb"<00[aA]0>", b"<0020>", data)
            if fixed != data:
                pdf.update_stream(tu, fixed)


def put_image(page, rect, o):
    page.insert_image(rect, stream=o["data"], rotate=o["rot"], keep_proportion=False)


def text_height(o, width=None):
    """Alto que necesita el texto para que quepa entero con ese ancho."""
    w = max(10.0, width or text_width(o))
    tmp = pymupdf.open()
    page = tmp.new_page(width=w, height=20000)
    left = put_text(page, page.rect, {**o, "rot": 0})
    tmp.close()
    return max(o["size"] * 1.2, 20000 - left) + 1


def fit_text(o):
    """Ajusta el alto de la caja al texto, sin mover su esquina de inicio."""
    h = text_height(o)
    x0, y0, x1, y1 = o["rect"]
    rot = o["rot"]
    if rot == 0:
        y1 = y0 + h
    elif rot == 90:
        x1 = x0 + h
    elif rot == 180:
        y0 = y1 - h
    else:
        x0 = x1 - h
    o["rect"] = [x0, y0, x1, y1]


def render_obj(o, page_rot, scale):
    """Imagen de un objeto añadido tal como quedará en el PDF, ya girada como se ve la página."""
    r = pymupdf.Rect(o["rect"])
    tmp = pymupdf.open()
    page = tmp.new_page(width=max(1, r.width), height=max(1, r.height))
    try:
        if o["kind"] == "texto":
            put_text(page, page.rect, o)
        else:
            put_image(page, page.rect, o)
    except (RuntimeError, ValueError):
        pass
    page.set_rotation(page_rot)
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=True)
    img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGBA8888).copy()
    tmp.close()
    return img


def render_page(page, scale):
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
    return QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format_RGB888).copy()


class Document(QObject):
    changed = Signal(str)      # "paginas" (cambia la lista), "contenido" (cambia lo que se ve en una página), "objetos", "estado"

    def __init__(self, data, path=None, password=None):
        super().__init__()
        self.src = pymupdf.open(stream=data, filetype="pdf")
        self.locked = self.src.needs_pass
        if self.locked and not (password and self.src.authenticate(password)):
            raise PermissionError("password")
        if not self.src.page_count:
            raise ValueError("empty")
        self.path, self.data_len = path, len(data)
        self.pages = [dict(key=new_id(), src=i, rot=self.src[i].rotation) for i in range(self.src.page_count)]
        self.objs = {}
        self.undo_stack, self.redo_stack = [], []
        self.version = 0          # sube cada vez que cambia el contenido de `src`
        self.dirty = False

    @classmethod
    def open(cls, path, password=None):
        with open(path, "rb") as f:
            data = f.read()                  # leído entero: así se puede guardar encima del mismo archivo
        return cls(data, path, password)

    # ---------- consultas ----------
    def page(self, key):
        e = self.entry(key)
        p = self.src[e["src"]]
        if p.rotation != e["rot"]:
            p.set_rotation(e["rot"])
        return p

    def entry(self, key):
        for e in self.pages:
            if e["key"] == key:
                return e
        raise KeyError(key)

    def index(self, key):
        return next(i for i, e in enumerate(self.pages) if e["key"] == key)

    def size(self, key):
        r = self.page(key).rect
        return r.width, r.height

    def objects(self, key):
        return self.objs.setdefault(key, [])

    def find_obj(self, oid):
        for key, lst in self.objs.items():
            for o in lst:
                if o["id"] == oid:
                    return key, o
        return None, None

    def lines(self, key):
        """Líneas de texto que trae la página, con su estilo, para poder cambiarlas."""
        out = []
        for b in self.page(key).get_text("dict", flags=pymupdf.TEXTFLAGS_TEXT)["blocks"]:
            for ln in b.get("lines", ()):
                spans = [s for s in ln["spans"] if s["text"].strip()]
                if not spans:
                    continue
                d = ln["dir"]
                rot = {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}.get((round(d[0]), round(d[1])))
                if rot is None:
                    continue
                s = max(spans, key=lambda s: len(s["text"]))
                out.append(dict(rect=list(ln["bbox"]), rot=rot, text="".join(x["text"] for x in ln["spans"]).strip(),
                                size=round(s["size"], 1), color=hex_color(s["color"]), font=core.guess_family(s["font"], s["flags"]),
                                bold=bool(s["flags"] & 16) or "bold" in s["font"].lower(),
                                italic=bool(s["flags"] & 2) or "italic" in s["font"].lower() or "oblique" in s["font"].lower(),
                                origin=list(spans[0]["origin"]), asc=spans[0].get("ascender", .9)))
        return out

    # ---------- deshacer ----------
    def _state(self, heavy):
        return dict(pages=copy.deepcopy(self.pages), objs={k: [dict(o) for o in v] for k, v in self.objs.items()},
                    src=self.src.tobytes() if heavy else None, version=self.version, dirty=self.dirty)

    @staticmethod
    def _trim(stack):
        """Olvida los pasos más antiguos si hay demasiados o si las copias del PDF ocupan demasiada memoria."""
        del stack[:-UNDO_MAX]
        while len(stack) > 1 and sum(len(st["src"]) for st in stack if st["src"] is not None) > HEAVY_MAX:
            del stack[0]

    def begin(self, heavy=False):
        """Llamar justo antes de cada cambio. `heavy` si va a cambiar `src` (se guarda una copia entera)."""
        self.undo_stack.append(self._state(heavy))
        self.redo_stack.clear()
        self._trim(self.undo_stack)
        self.dirty = True

    def cancel_last(self):
        """Deshace el último paso sin dejarlo para rehacer, como si no hubiera pasado (p. ej. abrir un texto y no cambiarlo)."""
        if not self.undo_stack:
            return
        st = self.undo_stack.pop()
        self.pages, self.objs = st["pages"], st["objs"]
        if st["src"] is not None:
            self.src = pymupdf.open(stream=st["src"], filetype="pdf")
            self.version += 1
        self.dirty = st["dirty"]
        self.changed.emit("paginas")

    def _swap(self, take, give):
        if not take:
            return False
        st = take.pop()
        give.append(self._state(st["src"] is not None))
        self._trim(give)
        self.pages, self.objs = st["pages"], st["objs"]
        if st["src"] is not None:
            self.src = pymupdf.open(stream=st["src"], filetype="pdf")
            self.version += 1
        self.dirty = True
        self.changed.emit("paginas")
        return True

    def undo(self):
        return self._swap(self.undo_stack, self.redo_stack)

    def redo(self):
        return self._swap(self.redo_stack, self.undo_stack)

    # ---------- páginas ----------
    def rotate(self, keys, delta):
        self.begin()
        for e in self.pages:
            if e["key"] in keys:
                e["rot"] = (e["rot"] + delta) % 360
        self.changed.emit("paginas")

    def delete(self, keys):
        if len(keys) >= len(self.pages):
            return False
        self.begin()
        self.pages = [e for e in self.pages if e["key"] not in keys]
        self.changed.emit("paginas")
        return True

    def reorder(self, keys):
        if keys == [e["key"] for e in self.pages]:
            return
        self.begin()
        by = {e["key"]: e for e in self.pages}
        self.pages = [by[k] for k in keys]
        self.changed.emit("paginas")

    # ---------- objetos ----------
    def add(self, key, o, record=True):
        if record:
            self.begin()
        o.setdefault("id", new_id())
        self.objects(key).append(o)
        self.changed.emit("objetos")
        return o

    def update(self, oid, record=True, **kw):
        key, o = self.find_obj(oid)
        if not o:
            return None
        if record:
            self.begin()
        o.update(kw)
        if o["kind"] == "texto" and ({"text", "size", "font", "bold", "italic", "rect"} & kw.keys()):
            fit_text(o)
        self.changed.emit("objetos")
        return o

    def remove(self, oid, record=True):
        key, o = self.find_obj(oid)
        if o:
            if record:
                self.begin()
            self.objs[key].remove(o)
            self.changed.emit("objetos")

    def take_line(self, key, line):
        """Quita una línea que trae el PDF y la convierte en un texto añadido, para poder cambiarla."""
        self.begin(heavy=True)
        page = self.page(key)
        r = pymupdf.Rect(line["rect"])
        shrink = (0, r.height * .15, 0, -r.height * .15) if line["rot"] in (0, 180) else (r.width * .15, 0, -r.width * .15, 0)
        page.add_redact_annot(r + shrink, fill=False, cross_out=False)
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
        self.version += 1
        o = dict(kind="texto", text=line["text"], font=line["font"], size=line["size"], color=line["color"],
                 bold=line["bold"], italic=line["italic"], align=0, rot=line["rot"])
        # La caja empieza donde empezaba la línea y es algo más ancha, para que el texto no salte de línea al cambiarlo.
        x0, y0, x1, y1 = r
        pr = page.rect * page.derotation_matrix     # página sin girar
        # Llega hasta donde acaba el texto en el otro lado de la página (mismo margen), o algo más que la línea.
        if line["rot"] == 0:
            rect = [x0, y0, max(x1 + 20, pr.x1 - (x0 - pr.x0)), y1]
        elif line["rot"] == 180:
            rect = [min(x0 - 20, pr.x0 + (pr.x1 - x1)), y0, x1, y1]
        elif line["rot"] == 90:
            rect = [x0, min(y0 - 20, pr.y0 + (pr.y1 - y1)), x1, y1]
        else:
            rect = [x0, y0, x1, max(y1 + 20, pr.y1 - (y0 - pr.y0))]
        o["rect"] = rect
        fit_text(o)
        return self.add(key, o, record=False)

    # ---------- guardar ----------
    def build(self):
        """El PDF final, con todo aplicado."""
        out = pymupdf.open(stream=self.src.tobytes(), filetype="pdf")
        out.select([e["src"] for e in self.pages])
        for i, e in enumerate(self.pages):
            page = out[i]
            page.set_rotation(e["rot"])
            for o in self.objs.get(e["key"], ()):
                r = pymupdf.Rect(o["rect"])
                if o["kind"] == "texto":
                    if o["text"].strip():
                        if put_text(page, r, o) < 0:          # no cabe: se agranda la caja hasta que quepa
                            o2 = dict(o)
                            fit_text(o2)
                            put_text(page, pymupdf.Rect(o2["rect"]) + (0, 0, 2, 2), o2)
                else:
                    put_image(page, r, o)
        fix_spaces(out)
        try:
            out.subset_fonts()
        except Exception:
            pass
        return out

    def save(self, path):
        out = self.build()
        folder = os.path.dirname(os.path.abspath(path))
        fd, tmp = tempfile.mkstemp(".pdf", ".modiffica-", folder)
        os.close(fd)
        try:
            out.save(tmp, garbage=3, deflate=True)
            out.close()
            os.replace(tmp, path)            # el original no se toca hasta que el nuevo está entero
        except BaseException:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
        self.path, self.dirty = path, False
        self.changed.emit("estado")


# ---------- crear PDF nuevos ----------
A4 = (595.0, 842.0)


def blank_pdf():
    """Un PDF con una página A4 en blanco."""
    out = pymupdf.open()
    out.new_page(width=A4[0], height=A4[1])
    return out.tobytes()


def images_pdf(images):
    """Un PDF con una imagen por página. `images`: lista de (ancho, alto, bytes PNG o JPG).
    Cada página es un A4 girado como la imagen, con la imagen centrada y un margen."""
    out = pymupdf.open()
    for w, h, data in images:
        pw, ph = A4 if h >= w else A4[::-1]
        page = out.new_page(width=pw, height=ph)
        m = 28
        page.insert_image(pymupdf.Rect(m, m, pw - m, ph - m), stream=data, keep_proportion=True)
    return out.tobytes()


def combine_pdfs(paths):
    """Junta varios PDF, en ese orden, en uno solo. Lanza PermissionError(ruta) si alguno tiene contraseña."""
    out = pymupdf.open()
    for path in paths:
        with pymupdf.open(path) as src:
            if src.needs_pass:
                raise PermissionError(path)
            out.insert_pdf(src)
    if not out.page_count:
        raise ValueError("empty")
    return out.tobytes(garbage=3, deflate=True)
