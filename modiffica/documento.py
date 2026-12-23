"""El PDF abierto y todos sus cambios, sin nada de ventanas.

Cómo se guarda el trabajo mientras se edita:
- `src` es el PDF tal como se abrió. Solo cambia al modificar un texto que ya traía.
- `pages` es la lista de páginas que se verán, en orden: de qué página de `src` sale cada una y su giro.
  Girar, borrar y reordenar solo cambian esta lista, por eso son instantáneos.
- `objs` guarda, por página, lo añadido encima (textos e imágenes). Se puede mover y cambiar
  hasta guardar; al guardar se escribe dentro del PDF.
Todas las medidas están en puntos de la página sin girar, que es lo que usa PyMuPDF.
"""
import atexit, copy, glob, itertools, math, os, re, shutil, struct, tempfile, time, warnings
import pymupdf
from PySide6.QtCore import QBuffer, QIODevice, QObject, Signal
from PySide6.QtGui import QImage, QTransform
from . import core

UNDO_MAX = 60
HEAVY_MAX = 2_000_000_000   # bytes de copias enteras del PDF que puede guardar el historial en disco (cambiar textos en PDFs grandes)
_ids = itertools.count(1)


def new_id():
    return next(_ids)


# ---------- copias para deshacer ----------
# Los cambios que tocan el PDF (resaltar, comentar, cambiar un texto…) guardan antes una copia entera para poder deshacer.
# Van a una carpeta temporal y no a la memoria: con un escaneado de 70 MB, cinco resaltados ocupaban 350 MB más.
_snap_dir = None


def snap_dir():
    global _snap_dir
    if _snap_dir is None or not os.path.isdir(_snap_dir):
        base = tempfile.gettempdir()
        for old in glob.glob(os.path.join(base, "modiffica-deshacer-*")):       # de un Modiffica que se cerró de golpe hace tiempo
            try:
                if time.time() - os.path.getmtime(old) > 2 * 86400:
                    shutil.rmtree(old, ignore_errors=True)
            except OSError:
                pass
        _snap_dir = tempfile.mkdtemp(prefix="modiffica-deshacer-")
        atexit.register(shutil.rmtree, _snap_dir, True)
    return _snap_dir


class Snapshot:
    """Una copia del PDF en un archivo temporal. El archivo se borra solo cuando ya nadie guarda la copia.
    Si no se puede escribir (disco lleno…), la copia se queda en memoria como antes."""

    def __init__(self, pdf):
        self.path, self.data = None, None
        try:
            fd, self.path = tempfile.mkstemp(".pdf", "", snap_dir())
            os.close(fd)
            pdf.save(self.path)
            self.size = os.path.getsize(self.path)
        except (OSError, RuntimeError, ValueError):
            self.drop()
            self.path, self.data = None, pdf.tobytes()
            self.size = len(self.data)

    def open(self):
        data = self.data
        if data is None:
            with open(self.path, "rb") as f:
                data = f.read()
        return pymupdf.open(stream=data, filetype="pdf")

    def drop(self):
        try:
            if self.path:
                os.remove(self.path)
        except Exception:                      # también al cerrar Python, cuando ya no queda casi nada
            pass

    def __del__(self):
        self.drop()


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
    if file:
        name = free_font_name(page, name)
    return page.insert_textbox(rect, o["text"], fontsize=o["size"], fontname=name, fontfile=file,
                               color=rgb(o["color"]), rotate=o["rot"], align=o["align"])


def free_font_name(page, name):
    """Un PDF guardado antes con Modiffica ya trae una fuente con este nombre, pero recortada a las letras que usaba.
    Si se reutilizara, lo nuevo saldría con cuadraditos: entonces se usa otro nombre (M…2, M…3…)."""
    used = {f[4]: f[3] for f in page.get_fonts()}          # nombre en la página: nombre de la fuente
    n, i = name, 1
    while n in used and "+" in used[n]:                   # «ABCDEF+Arial» = fuente recortada
        i += 1
        n = f"{name[:18]}{i}"
    return n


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
            fixed = nbsp_to_space(data)
            if fixed != data:
                pdf.update_stream(tu, fixed)


def nbsp_to_space(cmap):
    """Cambia en un ToUnicode el espacio duro (U+00A0) por un espacio normal sin mover nada más.
    Ojo: en un rango «<de> <a> <00a0>» las letras siguientes del rango (á, ñ…) se cuentan a partir de 00A0,
    así que el rango se parte en tres: lo de antes, el espacio y lo de después (desde 00A1)."""
    def fix_range(m):
        a, b, dst = int(m[1], 16), int(m[2], 16), int(m[3], 16)
        k = 0xA0 - dst
        if not 0 <= k <= b - a:
            return m[0], 0
        w = len(m[1])
        h = lambda n: b"<" + format(n, f"0{w}x").encode() + b">"
        parts = []
        if k > 0:
            parts.append(h(a) + b" " + h(a + k - 1) + b" <" + m[3] + b">")
        parts.append(h(a + k) + b" " + h(a + k) + b" <0020>")
        if a + k < b:
            parts.append(h(a + k + 1) + b" " + h(b) + b" <00a1>")
        return b"\n".join(parts), len(parts) - 1

    def fix_block(m):
        added = 0

        def one(mm):
            nonlocal added
            text, extra = fix_range(mm)
            added += extra
            return text
        body = re.sub(rb"<([0-9a-fA-F]+)>\s*<([0-9a-fA-F]+)>\s*<(00[0-9a-fA-F]{2})>", one, m[2])
        return str(int(m[1]) + added).encode() + b" beginbfrange" + body + b"endbfrange"

    cmap = re.sub(rb"(\d+)\s+beginbfrange(.*?)endbfrange", fix_block, cmap, flags=re.S)
    return re.sub(rb"beginbfchar.*?endbfchar", lambda m: re.sub(rb"(<[0-9a-fA-F]+>\s*)<00[aA]0>", rb"\1<0020>", m[0]), cmap, flags=re.S)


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


def is_signed(data):
    """¿Lleva una firma digital que cubre el archivo tal como está? La firma dice qué bytes cubre (todo menos el hueco donde
    va ella misma). Si el PDF se volvió a escribir después, ese hueco ya no coincide: la firma ya no valía."""
    for m in re.finditer(rb"/ByteRange\s*\[\s*0\s+(\d+)\s+(\d+)\s+(\d+)\s*\]", data):
        a, b, n = map(int, m.groups())
        if a < b and b + n <= len(data) and b"<" in data[max(0, a - 1):a + 1] and b">" in data[b - 1:b + 1]:
            return True
    return False


def font_serif(pdf, xref):
    """¿La fuente tiene remates? True, False o None si no lo dice."""
    try:
        data = pdf.extract_font(xref)[3] or b""
        for i in range(struct.unpack(">H", data[4:6])[0] if len(data) > 12 and data[:4] in (b"\0\1\0\0", b"OTTO", b"true") else 0):
            tag, _sum, at, _len = struct.unpack(">4sIII", data[12 + 16 * i:28 + 16 * i])
            if tag == b"OS/2":
                family, panose = data[at + 30], data[at + 32:at + 34]      # clase de letra y «Panose»: tipo y remates
                if panose[0] == 2 and panose[1] > 1:
                    return panose[1] < 11
                if family:
                    return family in (1, 2, 3, 4, 5, 7)
        obj = pdf.xref_object(xref)
        for key in ("DescendantFonts", "FontDescriptor"):                  # la descripción que da el PDF de la fuente
            m = re.search(rf"/{key}\s*\[?\s*(\d+) 0 R", obj)
            if m:
                obj = pdf.xref_object(int(m[1]))
                m = re.match(r"\s*\[\s*(\d+) 0 R", obj)                    # la lista también puede ir aparte
                if m:
                    obj = pdf.xref_object(int(m[1]))
        m = re.search(r"/Flags (\d+)", obj)
        return True if m and int(m[1]) & 2 else None
    except Exception:
        return None


def render_page(page, scale, clip=None):
    """Imagen de la página (o solo del trozo `clip`, en medidas de la página tal como se ve)."""
    pix = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False, clip=clip)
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
        self.signed = is_signed(data)     # con firma digital: deja de valer al guardar cambios
        self._serif = {}                  # nombre de fuente: si lleva remates
        self.pages = [dict(key=new_id(), src=i, rot=self.src[i].rotation) for i in range(self.src.page_count)]
        self.objs = {}
        self.undo_stack, self.redo_stack = [], []
        self.version = 0          # sube cada vez que cambia el contenido de `src`
        self.dirty = False
        self.view = None          # por dónde se quedó en la pantalla (lo usa el lienzo al cambiar de pestaña)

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

    def family(self, key, span):
        """La fuente de Modiffica que más se parece a la de este texto."""
        name = span["font"]

        def serif():
            if name not in self._serif:
                plain = lambda s: re.sub(r"\W", "", s.split("+")[-1]).lower()
                xref = next((f[0] for f in self.page(key).get_fonts(full=True) if plain(f[3]) == plain(name)), 0)
                self._serif[name] = font_serif(self.src, xref) if xref else None
            return self._serif[name]
        return core.guess_family(name, span["flags"], serif)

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
                                size=round(s["size"], 1), color=hex_color(s["color"]), font=self.family(key, s),
                                bold=bool(s["flags"] & 16) or "bold" in s["font"].lower(),
                                italic=bool(s["flags"] & 2) or "italic" in s["font"].lower() or "oblique" in s["font"].lower(),
                                origin=list(spans[0]["origin"]), asc=spans[0].get("ascender", .9)))
        return out

    # ---------- deshacer ----------
    def _state(self, heavy):
        return dict(pages=copy.deepcopy(self.pages), objs={k: [dict(o) for o in v] for k, v in self.objs.items()},
                    src=Snapshot(self.src) if heavy else None, version=self.version, dirty=self.dirty)

    @staticmethod
    def _trim(stack):
        """Olvida los pasos más antiguos si hay demasiados o si las copias del PDF ocupan demasiada memoria."""
        del stack[:-UNDO_MAX]
        while len(stack) > 1 and sum(st["src"].size for st in stack if st["src"] is not None) > HEAVY_MAX:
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
            self.src = st["src"].open()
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
            self.src = st["src"].open()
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
        return self._take_line(key, line)

    def take_lines(self, key, lines, **style):
        """Como take_line con varias líneas a la vez (un solo paso de deshacer), y les cambia el estilo (negrita…)."""
        if not lines:
            return []
        self.begin(heavy=True)
        out = []
        for line in lines:
            o = self._take_line(key, line)
            if style:
                self.update(o["id"], record=False, **style)
            out.append(o)
        return out

    def _take_line(self, key, line):
        page = self.page(key)
        line = dict(line, text=clean_bullet(line["text"]))
        mark = bullet_before(self.lines(key), line)
        if mark:                                   # la viñeta está suelta delante: se lleva con la línea
            r = pymupdf.Rect(mark["rect"])
            shrink = (0, r.height * .15, 0, -r.height * .15) if mark["rot"] in (0, 180) else (r.width * .15, 0, -r.width * .15, 0)
            page.add_redact_annot(r + shrink, fill=False, cross_out=False)
            line = dict(line, text="• " + line["text"], rect=list(pymupdf.Rect(line["rect"]) | r))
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

    # ---------- imágenes que trae el PDF ----------
    def images(self, key):
        """Imágenes de la página que se pueden sacar para moverlas o reemplazarlas: dict(rect, xref, transform)."""
        out = []
        for info in self.page(key).get_image_info(xrefs=True):
            r = pymupdf.Rect(info["bbox"])
            if info.get("xref") and not r.is_empty and r.width > 2 and r.height > 2:
                out.append(dict(rect=list(r), xref=info["xref"], transform=list(info["transform"])))
        return out

    def take_image(self, key, img):
        """Quita una imagen que trae el PDF y la convierte en una imagen añadida: se puede mover, cambiar de tamaño,
        borrar o reemplazar. Se deshace con Ctrl+Z."""
        data = image_png(self.src, img["xref"], img["transform"])
        if data is None:
            return None
        self.begin(heavy=True)
        page = self.page(key)
        r = pymupdf.Rect(img["rect"])
        others = [pymupdf.Rect(o["rect"]) for o in self.images(key) if o["rect"] != img["rect"] or o["xref"] != img["xref"]]
        alone = not any((o & r).get_area() > 1 for o in others)
        page.add_redact_annot(r, fill=False, cross_out=False)
        # Si otra imagen la toca (p. ej. un fondo), solo se borra lo que hay justo debajo y no la imagen entera de al lado.
        page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_REMOVE if alone else pymupdf.PDF_REDACT_IMAGE_PIXELS,
                              graphics=pymupdf.PDF_REDACT_LINE_ART_NONE, text=pymupdf.PDF_REDACT_TEXT_NONE)
        self.version += 1
        return self.add(key, dict(kind="imagen", data=data, rect=list(r), rot=0), record=False)

    def replace_image(self, oid, data, width, height):
        """Pone otra imagen en lugar de una añadida: ocupa la misma caja, sin deformarse, y derecha tal como se ve la página."""
        key, o = self.find_obj(oid)
        if not o or o["kind"] != "imagen":
            return None
        pg = self.page(key)
        box = pymupdf.Rect(o["rect"]) * pg.rotation_matrix        # tal como se ve
        box.normalize()
        f = min(box.width / max(1, width), box.height / max(1, height))
        w, h = width * f, height * f
        c = box.tl + (box.br - box.tl) * .5
        u = pymupdf.Rect(c.x - w / 2, c.y - h / 2, c.x + w / 2, c.y + h / 2) * pg.derotation_matrix
        u.normalize()
        return self.update(oid, data=data, rect=list(u), rot=self.entry(key)["rot"])

    # ---------- palabras, marcas y comentarios ----------
    def words(self, key):
        """Palabras que trae la página, en orden de lectura: dict(rect, text, line), `line` = (bloque, línea)."""
        return [dict(rect=list(w[:4]), text=w[4], line=(w[5], w[6]))
                for w in self.page(key).get_text("words") if w[4].strip()]

    def mark(self, key, rects, kind, note=""):
        """Resalta, subraya o tacha (kind) esas zonas de la página; `note` es un comentario que se ve al pasar el ratón.
        Las zonas van en medidas de la página sin girar. Se deshace con Ctrl+Z."""
        rects = [pymupdf.Rect(r) for r in rects if not pymupdf.Rect(r).is_empty]
        if not rects:
            return None
        self.begin(heavy=True)
        page = self.page(key)
        quads = [r.quad for r in rects]
        add = {"resaltar": page.add_highlight_annot, "comentar": page.add_highlight_annot,
               "subrayar": page.add_underline_annot, "tachar": page.add_strikeout_annot}[kind]
        a = add(quads)
        a.set_colors(stroke=MARK_COLORS[kind])
        if note:
            a.set_info(content=note, title=core.APP)
        a.update()
        self.version += 1
        self.changed.emit("contenido")
        return a.xref

    def marks(self, key):
        """Marcas de texto que hay en la página: dict(xref, rect, note)."""
        out = []
        for a in self.page(key).annots(types=MARK_TYPES):
            v = a.vertices or []
            if not v:
                continue
            r = pymupdf.Rect(v[0], v[0])
            for pt in v[1:]:
                r |= pymupdf.Point(pt)
            out.append(dict(xref=a.xref, rect=list(r), note=a.info.get("content", "")))
        return out

    def unmark(self, key, xrefs):
        """Quita esas marcas (resaltados, subrayados, tachados y comentarios). Se deshace con Ctrl+Z."""
        xrefs = set(xrefs)
        if not xrefs:
            return 0
        self.begin(heavy=True)
        page = self.page(key)
        n = 0
        for a in list(page.annots(types=MARK_TYPES)):
            if a.xref in xrefs:
                page.delete_annot(a)
                n += 1
        self.version += 1
        self.changed.emit("contenido")
        return n

    # ---------- comentarios: notas, dibujos y formas ----------
    def _annot_done(self, a, color, note=""):
        a.set_colors(stroke=rgb(color))
        if note:
            a.set_info(content=note)
        a.set_info(title=core.APP)
        a.update()
        self.version += 1
        self.changed.emit("contenido")
        return a.xref

    def add_note(self, key, point, text, color="#F2C14E"):
        """Nota adhesiva (el icono de bocadillo) en ese punto de la página sin girar. Se deshace con Ctrl+Z."""
        self.begin(heavy=True)
        a = self.page(key).add_text_annot(pymupdf.Point(point), text, icon="Comment")
        return self._annot_done(a, color, text)

    def add_ink(self, key, strokes, color="#D23C2D", width=2.0):
        """Dibujo a mano: varias líneas de puntos (página sin girar)."""
        strokes = [[tuple(p) for p in s] for s in strokes if len(s) > 1]
        if not strokes:
            return None
        self.begin(heavy=True)
        a = self.page(key).add_ink_annot(strokes)
        a.set_border(width=width)
        return self._annot_done(a, color)

    def add_shape(self, key, kind, a_pt, b_pt, color="#D23C2D", width=2.0):
        """Forma entre dos puntos (página sin girar): «rect», «ovalo», «linea» o «flecha»."""
        page = self.page(key)
        r = pymupdf.Rect(a_pt, b_pt)
        r.normalize()
        if kind in ("rect", "ovalo") and (r.width < 2 or r.height < 2) or abs(r.width) + abs(r.height) < 3:
            return None
        self.begin(heavy=True)
        if kind == "rect":
            a = page.add_rect_annot(r)
        elif kind == "ovalo":
            a = page.add_circle_annot(r)
        else:
            a = page.add_line_annot(pymupdf.Point(a_pt), pymupdf.Point(b_pt))
            if kind == "flecha":
                a.set_line_ends(pymupdf.PDF_ANNOT_LE_NONE, pymupdf.PDF_ANNOT_LE_OPEN_ARROW)
        a.set_border(width=width)
        return self._annot_done(a, color)

    def add_measure(self, key, kind, a_pt, b_pt, text, color="#D23C2D"):
        """Una medida en el PDF: la línea (con rayitas en los extremos) o el rectángulo, y la medida escrita al lado.
        Todo en un paso de deshacer."""
        self.begin(heavy=True)
        page = self.page(key)
        if kind == "area":
            r = pymupdf.Rect(a_pt, b_pt)
            r.normalize()
            shape = page.add_rect_annot(r)
            rs = r * page.rotation_matrix                   # tal como se ve: la etiqueta va encima del lado de arriba
            rs.normalize()
            seen = pymupdf.Point((rs.x0 + rs.x1) / 2, rs.y0)
        else:
            shape = page.add_line_annot(pymupdf.Point(a_pt), pymupdf.Point(b_pt))
            shape.set_line_ends(pymupdf.PDF_ANNOT_LE_BUTT, pymupdf.PDF_ANNOT_LE_BUTT)
            seen = pymupdf.Point((a_pt[0] + b_pt[0]) / 2, (a_pt[1] + b_pt[1]) / 2) * page.rotation_matrix
        shape.set_border(width=1.2)
        shape.set_colors(stroke=rgb(color))
        shape.set_info(content=text, title=core.APP)
        shape.update()
        # La etiqueta, derecha tal como se ve la página, un poco por encima de la medida.
        w = 5 * len(text) + 12
        box = pymupdf.Rect(seen.x - w / 2, seen.y - 22, seen.x + w / 2, seen.y - 6) * page.derotation_matrix
        box.normalize()
        label = page.add_freetext_annot(box, text, fontsize=9, text_color=rgb(color), fill_color=(1, 1, 1),
                                        rotate=page.rotation, align=pymupdf.TEXT_ALIGN_CENTER)
        label.set_info(title=core.APP)
        label.update()
        self.version += 1
        self.changed.emit("contenido")
        return shape.xref

    def comments(self):
        """Todos los comentarios del PDF, en el orden de las páginas: dict(key, page, xref, kind, text, rect)."""
        out = []
        for i, e in enumerate(self.pages):
            for c in self.page_comments(e["key"]):
                out.append(dict(c, key=e["key"], page=i))
        return out

    def page_comments(self, key):
        out = []
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")              # líneas y dibujos no tienen «Rect»: PyMuPDF avisa y usa sus bordes
            for a in self.page(key).annots(types=COMMENT_TYPES):
                kind = COMMENT_KINDS.get(a.type[0], "nota")
                if kind == "linea" and a.type[0] == pymupdf.PDF_ANNOT_LINE:
                    ends = set(a.line_ends or ())
                    if ends & ARROWS:
                        kind = "flecha"
                    elif pymupdf.PDF_ANNOT_LE_BUTT in ends:
                        kind = "medida"
                out.append(dict(xref=a.xref, kind=kind, text=a.info.get("content", ""), rect=list(a.rect)))
        return out

    def set_comment(self, key, xref, text):
        """Cambia el texto de un comentario. Se deshace con Ctrl+Z."""
        self.begin(heavy=True)
        for a in self.page(key).annots():
            if a.xref == xref:
                a.set_info(content=text)
                a.update()
                break
        self.version += 1
        self.changed.emit("contenido")

    def delete_comment(self, key, xref):
        self.begin(heavy=True)
        page = self.page(key)
        for a in list(page.annots()):
            if a.xref == xref:
                page.delete_annot(a)
                break
        self.version += 1
        self.changed.emit("contenido")

    # ---------- formularios ----------
    def fields(self, key):
        """Campos de formulario de la página: dict(xref, rect, kind, name, value, options, multiline, readonly).
        kind: "texto", "casilla", "opcion" (botón de radio), "lista" (desplegable o lista)."""
        kinds = {pymupdf.PDF_WIDGET_TYPE_TEXT: "texto", pymupdf.PDF_WIDGET_TYPE_CHECKBOX: "casilla",
                 pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON: "opcion", pymupdf.PDF_WIDGET_TYPE_COMBOBOX: "lista",
                 pymupdf.PDF_WIDGET_TYPE_LISTBOX: "lista"}
        out = []
        for wd in self.page(key).widgets() or ():
            kind = kinds.get(wd.field_type)
            if not kind or wd.rect.is_empty:
                continue
            flags = wd.field_flags or 0
            on = kind in ("casilla", "opcion") and is_on(wd)
            out.append(dict(xref=wd.xref, rect=list(wd.rect), kind=kind, name=wd.field_label or wd.field_name or "",
                            value=on if kind in ("casilla", "opcion") else (wd.field_value or ""),
                            options=[o if isinstance(o, str) else o[-1] for o in (wd.choice_values or [])],
                            multiline=bool(flags & pymupdf.PDF_TX_FIELD_IS_MULTILINE), readonly=bool(flags & 1)))
        return out

    def has_fields(self):
        return any(self.src[e["src"]].first_widget is not None for e in self.pages)

    def set_field(self, key, xref, value):
        """Rellena un campo: texto u opción elegida; True/False para casillas y botones de radio. Se deshace con Ctrl+Z."""
        page = self.page(key)
        wd = next((w for w in page.widgets() or () if w.xref == xref), None)
        if wd is None:
            return False
        self.begin(heavy=True)
        if wd.field_type == pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON:
            # Solo uno del grupo queda marcado: los demás con el mismo nombre se apagan.
            for other in page.widgets(types=[pymupdf.PDF_WIDGET_TYPE_RADIOBUTTON]) or ():
                if other.field_name == wd.field_name and other.xref != xref and value:
                    other.field_value = "Off"
                    other.update()
            wd = next(w for w in page.widgets() if w.xref == xref)
            wd.field_value = wd.on_state() if value else "Off"
        elif wd.field_type == pymupdf.PDF_WIDGET_TYPE_CHECKBOX:
            wd.field_value = bool(value)
        else:
            wd.field_value = value
        wd.update()
        self.version += 1
        self.changed.emit("contenido")
        return True

    # ---------- encabezado y pie de página ----------
    def add_header_footer(self, hf):
        """Escribe el encabezado y el pie en las páginas first..last (contadas como se ven ahora). Se deshace con Ctrl+Z.
        Devuelve cuántas páginas se han tocado."""
        if not any(t.strip() for t in hf["texts"].values()):
            return 0
        total = len(self.pages)
        first, last = max(1, hf.get("first", 1)), min(total, hf.get("last", total))
        if first > last:
            return 0
        self.begin(heavy=True)
        today = time.strftime("%d/%m/%Y")
        for i in range(first - 1, last):
            stamp(self.page(self.pages[i]["key"]), hf, i + 1, total, today)
        self.version += 1
        self.changed.emit("paginas")
        return last - first + 1

    def preview_header_footer(self, key, hf, scale):
        """Imagen de una página con el encabezado y el pie puestos, sin cambiar nada del documento."""
        return self._preview(key, scale, lambda page: stamp(page, hf, self.index(key) + 1, len(self.pages), time.strftime("%d/%m/%Y")))

    def _preview(self, key, scale, draw):
        e = self.entry(key)
        tmp = pymupdf.open()
        tmp.insert_pdf(self.src, from_page=e["src"], to_page=e["src"])
        page = tmp[0]
        page.set_rotation(e["rot"])
        draw(page)
        img = render_page(page, scale)
        tmp.close()
        return img

    # ---------- marca de agua ----------
    def add_watermark(self, wm):
        """Pone la marca de agua en las páginas first..last (contadas como se ven). Se deshace con Ctrl+Z.
        Devuelve cuántas páginas se han tocado."""
        if not wm["text"].strip():
            return 0
        total = len(self.pages)
        first, last = max(1, wm.get("first", 1)), min(total, wm.get("last", total))
        if first > last:
            return 0
        self.begin(heavy=True)
        pdf, w, h = watermark_pdf(wm)
        for i in range(first - 1, last):
            put_watermark(self.page(self.pages[i]["key"]), pdf, w, h, wm["angle"])
        pdf.close()
        self.version += 1
        self.changed.emit("paginas")
        return last - first + 1

    def preview_watermark(self, key, wm, scale):
        def draw(page):
            if wm["text"].strip():
                pdf, w, h = watermark_pdf(wm)
                put_watermark(page, pdf, w, h, wm["angle"])
        return self._preview(key, scale, draw)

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
            out.save(tmp, garbage=4, deflate=True)     # 3 tarda muchísimo en PDF largos (27 s con 1000 páginas); 4 limpia igual o más y es rápido
            out.close()
            os.replace(tmp, path)            # el original no se toca hasta que el nuevo está entero
        except BaseException:
            try:
                os.remove(tmp)
            except OSError:
                pass
            raise
        self.path, self.dirty, self.signed = path, False, False
        for st in self.undo_stack + self.redo_stack:
            st["dirty"] = True               # deshacer después de guardar ya no es lo que hay en el archivo
        self.changed.emit("estado")


def is_on(wd):
    """¿Está marcada esta casilla o botón de radio?"""
    v = wd.field_value
    if v is True:
        return True
    if v in (False, None, "", "Off"):
        return False
    return str(v) == str(wd.on_state())


# ---------- viñetas ----------
BULLETS = "•·◦▪■●○‣∙–-*"
# Las viñetas que vienen con fuentes de símbolos (Symbol, Wingdings) salen como letras privadas: se cambian por «•».
ODD_BULLETS = dict.fromkeys(map(ord, "\uf0b7\uf0a7\uf076\uf0d8\uf0fc\uf06c\uf06e\uf0a8"), "•")
LIST_ITEM = re.compile(r"^(\s*)([•·◦▪■●○‣∙–\-*]|\d{1,3}[.)]|[a-zA-Z][.)])(\s+)")


def clean_bullet(text):
    return text.translate(ODD_BULLETS)


def bullet_before(lines, line):
    """La viñeta suelta (otra «línea» con solo «•») que hay justo delante de esta línea, o None."""
    if line["rot"] != 0 or LIST_ITEM.match(clean_bullet(line["text"])):
        return None
    r = pymupdf.Rect(line["rect"])
    for ln in lines:
        b = pymupdf.Rect(ln["rect"])
        if (ln["rot"] == 0 and clean_bullet(ln["text"]).strip() in BULLETS and len(ln["text"].strip()) == 1
                and b.x1 <= r.x0 + 1 and r.x0 - b.x1 < r.height * 3 and abs((b.y0 + b.y1) - (r.y0 + r.y1)) < r.height * .8):
            return ln
    return None


def next_item(line):
    """Lo que va al principio de la línea siguiente de una lista: «• », «2. », «c) »… o None si no es una lista."""
    m = LIST_ITEM.match(line)
    if not m:
        return None
    indent, mark, gap = m.groups()
    if mark[:-1].isdigit():
        mark = f"{int(mark[:-1]) + 1}{mark[-1]}"
    elif len(mark) == 2 and mark[0].isalpha() and mark[0] not in "zZ":
        mark = chr(ord(mark[0]) + 1) + mark[1]
    return indent + mark + gap


def toggle_bullets(text):
    """Pone «• » delante de cada línea, o lo quita si ya todas lo tienen."""
    lines = text.split("\n")
    if all(LIST_ITEM.match(ln) for ln in lines if ln.strip()):
        return "\n".join(LIST_ITEM.sub(r"\1", ln, count=1) for ln in lines)
    return "\n".join("• " + ln if ln.strip() else ln for ln in lines)


def image_png(pdf, xref, transform):
    """La imagen `xref` en PNG, girada o volteada como se ve en la página (según su `transform`). None si no se puede."""
    try:
        pix = pymupdf.Pixmap(pdf, xref)
        smask = pdf.xref_get_key(xref, "SMask")
        if smask[0] == "xref":
            pix = pymupdf.Pixmap(pix, pymupdf.Pixmap(pdf, int(smask[1].split()[0])))
        if pix.colorspace and pix.colorspace.n not in (1, 3):           # CMYK y otros: a RGB
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        img = QImage.fromData(pix.tobytes("png"), "PNG")
    except (RuntimeError, ValueError):
        return None
    if img.isNull():
        return None
    sign = lambda v: 0 if abs(v) < 1e-6 else (1 if v > 0 else -1)
    a, b, c, d = (sign(v) for v in transform[:4])
    if (a, b, c, d) != (1, 0, 0, 1) and abs(a * d - b * c) == 1:
        img = img.transformed(QTransform(a, b, c, d, 0, 0))
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return bytes(buf.data())


# ---------- marcas de texto ----------
MARK_TYPES = (pymupdf.PDF_ANNOT_HIGHLIGHT, pymupdf.PDF_ANNOT_UNDERLINE, pymupdf.PDF_ANNOT_STRIKE_OUT, pymupdf.PDF_ANNOT_SQUIGGLY)
# Comentarios que se ven en la lista (todos los que se pueden poner con Modiffica y los habituales de otros programas).
COMMENT_KINDS = {pymupdf.PDF_ANNOT_TEXT: "nota", pymupdf.PDF_ANNOT_FREE_TEXT: "texto", pymupdf.PDF_ANNOT_HIGHLIGHT: "resaltar",
                 pymupdf.PDF_ANNOT_UNDERLINE: "subrayar", pymupdf.PDF_ANNOT_STRIKE_OUT: "tachar", pymupdf.PDF_ANNOT_SQUIGGLY: "subrayar",
                 pymupdf.PDF_ANNOT_INK: "dibujo", pymupdf.PDF_ANNOT_SQUARE: "rect", pymupdf.PDF_ANNOT_CIRCLE: "ovalo",
                 pymupdf.PDF_ANNOT_LINE: "linea", pymupdf.PDF_ANNOT_POLYGON: "rect", pymupdf.PDF_ANNOT_POLY_LINE: "linea",
                 pymupdf.PDF_ANNOT_STAMP: "sello"}
COMMENT_TYPES = tuple(COMMENT_KINDS)
ARROWS = {pymupdf.PDF_ANNOT_LE_OPEN_ARROW, pymupdf.PDF_ANNOT_LE_CLOSED_ARROW, pymupdf.PDF_ANNOT_LE_R_OPEN_ARROW, pymupdf.PDF_ANNOT_LE_R_CLOSED_ARROW}
MARK_COLORS = {"resaltar": (1, .87, .25), "comentar": (1, .87, .25), "subrayar": (.1, .45, .85), "tachar": (.85, .15, .15)}


# ---------- encabezado y pie de página ----------
# Huecos: h = encabezado, f = pie; l, c, r = izquierda, centro, derecha.
HF_SLOTS = ("hl", "hc", "hr", "fl", "fc", "fr")
# Marcas que se cambian por su valor en cada página (en español y en inglés, según el idioma con el que se escribieron).
HF_PAGE, HF_TOTAL, HF_DATE = ("[página]", "[page]"), ("[total]",), ("[fecha]", "[date]")


def hf_text(text, num, total, today):
    for marks, value in ((HF_PAGE, num), (HF_TOTAL, total), (HF_DATE, today)):
        for m in marks:
            text = text.replace(m, str(value))
    return text


def stamp(page, hf, num, total, today):
    """Escribe los textos de `hf` en una página, colocados según se ve la página (aunque esté girada)."""
    w, h = page.rect.width, page.rect.height           # tal como se ve
    line = hf["size"] * 1.5 + 2
    for slot in HF_SLOTS:
        text = hf["texts"].get(slot, "").strip()
        if not text:
            continue
        y0 = hf["top"] if slot[0] == "h" else h - hf["bottom"] - line
        box = pymupdf.Rect(hf["side"], y0, w - hf["side"], y0 + line)
        u = box * page.derotation_matrix                  # a medidas de la página sin girar
        u.normalize()
        o = dict(text=hf_text(text, num, total, today), font=hf["font"], size=hf["size"], color=hf["color"],
                 bold=hf.get("bold", False), italic=False, rot=page.rotation, align="lcr".index(slot[1]))
        if put_text(page, u, o) < 0:                     # no cabe: se deja más sitio para que no se pierda
            put_text(page, u + (0, -line, 0, line), o)


# ---------- marca de agua ----------
def watermark_pdf(wm):
    """Un PDF de una página con solo el texto de la marca de agua, ya transparente. Devuelve (pdf, ancho, alto)."""
    name, file = core.font_file(wm["font"], wm.get("bold", False), False)
    font = pymupdf.Font(fontfile=file) if file else pymupdf.Font(name)
    w = font.text_length(wm["text"], fontsize=wm["size"]) + 4
    h = wm["size"] * 1.25
    pdf = pymupdf.open()
    page = pdf.new_page(width=w, height=h)
    page.insert_text((2, wm["size"] * .95), wm["text"], fontsize=wm["size"], fontname=name, fontfile=file,
                     color=rgb(wm["color"]), fill_opacity=wm["opacity"])
    return pdf, w, h


def put_watermark(page, pdf, w, h, angle):
    """Pone la marca en el centro de la página tal como se ve (aunque esté girada), inclinada `angle` grados.
    Si no cabe, se encoge lo justo."""
    a = math.radians(angle)
    bw = abs(w * math.cos(a)) + abs(h * math.sin(a))      # caja que ocupa ya inclinada
    bh = abs(w * math.sin(a)) + abs(h * math.cos(a))
    pw, ph = page.rect.width, page.rect.height
    f = min(1, pw * .95 / bw, ph * .95 / bh)
    bw, bh = bw * f, bh * f
    box = pymupdf.Rect((pw - bw) / 2, (ph - bh) / 2, (pw + bw) / 2, (ph + bh) / 2) * page.derotation_matrix
    box.normalize()
    page.show_pdf_page(box, pdf, 0, rotate=angle + page.rotation, overlay=True)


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
    return out.tobytes(garbage=4, deflate=True)
