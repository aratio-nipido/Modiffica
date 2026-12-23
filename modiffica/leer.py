"""Sacar solo el texto de un archivo: PDF, Word, PowerPoint, Excel, OpenDocument, RTF, páginas web, correos, libros
electrónicos y cualquier archivo de texto. Sin imágenes, sin formato y, si se quiere, sin relleno: encabezados y
pies que se repiten en cada página, números de página, líneas de adorno, espacios y renglones vacíos de más.

Todo se hace aquí, sin internet y sin librerías aparte (un .docx, .xlsx, .odt… es un .zip con unos XML). No resume
ni cambia palabras: de lo que se repite en los bordes de las páginas, siempre se queda la primera vez.
"""
import html, posixpath, re, zipfile
from collections import Counter
from datetime import datetime, timedelta
from html.parser import HTMLParser
from urllib.parse import unquote
from xml.etree import ElementTree
import pymupdf
from .exportar import Cancelado, tick
from .idioma import tr

# Para la ventana de elegir archivos. Cualquier otro también se intenta: se mira lo que lleva dentro, no el nombre.
EXTENSIONS = ("pdf docx docm dotx pptx pptm ppsx xlsx xlsm odt ods odp rtf html htm xhtml mht mhtml eml epub mobi fb2 xps "
              "txt md csv tsv log json xml yaml yml ini srt vtt tex").split()
IMAGES = "png jpg jpeg gif bmp webp tif tiff heic".split()
RAW = "csv tsv json xml yaml yml ini tex py js css html".split()   # aquí una línea «----» o la sangría pueden querer decir algo
MAX_PART = 300 * 1024 * 1024       # un .zip pequeño puede esconder algo enorme: de aquí no se pasa


class NoSePuede(Exception):
    """No se puede sacar el texto. `why`: imagen, antiguo, clave, formato, vacio o escaneado."""

    def __init__(self, why):
        super().__init__(why)
        self.why = why


def extract(data, ext="", clean=True, progress=None, password=None):
    """(texto, páginas que son solo una foto) del contenido de un archivo. Lanza NoSePuede si no es legible."""
    photos = []
    if not data.strip():
        raise NoSePuede("vacio")
    try:
        text, raw = by_content(data, ext, clean, progress, password, photos)
    except (NoSePuede, Cancelado):
        raise
    except Exception as e:                                   # un archivo roto puede fallar de mil maneras: se dice y ya está
        raise NoSePuede("formato") from e
    text = tidy(text, clean, raw)
    if not text:
        raise NoSePuede("vacio")
    return text, len(photos)


def by_content(data, ext, clean, progress, password, photos):
    """(texto, si hay que respetar la sangría y los adornos), según lo que el archivo lleva dentro."""
    if b"%PDF-" in data[:1024]:
        pdf = pymupdf.open(stream=data, filetype="pdf")
        try:
            if pdf.needs_pass and not (password and pdf.authenticate(password)):
                raise NoSePuede("clave")
            return pdf_text(pdf, clean, progress, photos), False
        finally:
            pdf.close()
    if data[:4] == b"PK\x03\x04":
        with zipfile.ZipFile(_seekable(data)) as z:
            return zip_text(z, clean), False
    if data[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":     # Word, Excel y PowerPoint de antes de 2007, o uno nuevo con contraseña
        raise NoSePuede("antiguo")
    if data[:5] == b"{\\rtf":
        return rtf_text(data), False
    if ext in ("mobi", "fb2"):
        with pymupdf.open(stream=data, filetype=ext) as book:
            return pdf_text(book, clean, progress), False
    if ext in IMAGES:
        raise NoSePuede("imagen")
    if ext in ("eml", "mht", "mhtml"):
        return mail_text(data, clean), False
    text = decode(data)
    if ext in ("html", "htm", "xhtml") or re.match(r"\s*(<\?xml[^>]*>\s*)?(<!--.*?-->\s*)*<(!doctype\s+html|html)\b", text[:4000], re.I | re.S):
        return html_text(text, clean), False
    if ext in ("srt", "vtt"):
        return subtitles(text), False
    return text, ext in RAW


def _seekable(data):
    from io import BytesIO
    return BytesIO(data)


def decode(data):
    """Bytes de un archivo de texto → texto. Si parece un programa, una foto o un vídeo, no es legible."""
    for bom, enc in ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe\x00\x00", "utf-32"), (b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16")):
        if data.startswith(bom):
            return data.decode(enc, "replace")
    odd = sum(data.count(bytes([c])) for c in (*range(0, 9), *range(14, 27), 28, 29, 30, 31))
    if odd > len(data) * .002:
        raise NoSePuede("formato")
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace")       # los .txt antiguos de Windows


# ---------- quitar relleno ----------
_LIGATURES = {0xFB00: "ff", 0xFB01: "fi", 0xFB02: "fl", 0xFB03: "ffi", 0xFB04: "ffl"}
_INVISIBLE = {**_LIGATURES, 0xAD: None, 0x200B: None, 0x2060: None, 0xFEFF: None, 0xA0: " ", 0x202F: " ", 0x2007: " ",
              0xF0B7: "•", 0xF0A7: "•", 0x2028: "\n", 0x2029: "\n", 0x0C: "\n", 0x0B: "\n"}
_BAD = re.compile(r"[\x00-\x08\x0e-\x1f\x7f]")
_ORNAMENT = re.compile(r"[\s\-_=*.·•~#—–―─━═│┃|+¯]{3,}")
BULLET = re.compile(r"[•◦▪●‣⁃∙➢➤]\s*|·\s+")        # las casillas (□ ✓) se quedan: dicen algo
_LEADERS = re.compile(r"\s*(?:[.·_…]\s?){4,}\s*")


def tidy(text, clean=True, raw=False):
    """Deja el texto sin espacios ni renglones de más. `raw`: es un archivo de datos, su sangría se respeta."""
    text = _BAD.sub("", text.replace("\r\n", "\n").replace("\r", "\n").translate(_INVISIBLE))
    out = []
    for ln in text.split("\n"):
        ln = ln.rstrip()
        if clean and not raw:
            body = ln.lstrip()
            if _ORNAMENT.fullmatch(body):
                if "|" in body:
                    continue                                  # la raya entre el título y las filas de una tabla
                ln = ""                                       # «-----», «* * *», «· · ·»: un renglón vacío hace lo mismo
            else:
                indent = ln[:len(ln) - len(body)].replace("\t", "  ")
                body = BULLET.sub("- ", body, count=1) if BULLET.match(body) else body
                body = _LEADERS.sub(" … ", body)              # los puntos de un índice o la raya de un formulario
                ln = (indent + re.sub(r"[ \t]+", " ", body)).rstrip()
        if ln or (out and out[-1]) or not clean:
            out.append(ln)
    return "\n".join(out).strip("\n")


# ---------- PDF ----------
_FLAGS = pymupdf.TEXTFLAGS_DICT & ~pymupdf.TEXT_PRESERVE_IMAGES & ~pymupdf.TEXT_PRESERVE_LIGATURES
_PAGE_WORD = re.compile(r"(?:p[áa]g(?:ina|\.)?|page|p\.)\s*(\d+)(?:\s*(?:de|of|/)\s*\d+)?|(\d+)\s*(?:de|of|/)\s*\d+|[-–—\s]*(\d+)[-–—\s]*", re.I)
_ITEM = re.compile(r"(?:[•◦▪▫■□●○‣⁃∙➢➤✓✔·\uf0b7\uf0a7]|[-–—*]\s|\[\d+\]\s|\(?(?:\d{1,3}|[a-zA-Z]|[ivxIVX]{1,5})[.)]\s|\d+(?:\.\d+)+\.?\s)")
_MARK = re.compile(r"[•◦▪▫■□●○‣⁃∙➢➤✓✔·\uf0b7\uf0a7*–-]|\(?(?:\d{1,3}|[a-zA-Z]|[ivxIVX]{1,5})[.)]|\d+(?:\.\d+)+\.?")


class Line:
    __slots__ = ("x0", "y0", "x1", "y1", "size", "text")

    def __init__(self, box, size, text):
        self.x0, self.y0, self.x1, self.y1 = box
        self.size, self.text = size, text


def page_lines(page, clean):
    """Las líneas de una página tal como se leen (también si está girada) y el tamaño de la página."""
    lines, W, H = [], page.rect.width, page.rect.height
    found = []
    m = page.rotation_matrix
    for b in page.get_text("dict", flags=_FLAGS)["blocks"]:
        for ln in b.get("lines", ()):
            text = "".join(s["text"] for s in ln["spans"])
            if not text.strip():
                continue
            d = pymupdf.Point(ln["dir"]) * pymupdf.Matrix(m.a, m.b, m.c, m.d, 0, 0)
            if min(abs(d.x), abs(d.y)) > .05:                 # en diagonal: una marca de agua
                angle = None
            else:
                angle = (0 if d.x > 0 else 180) if abs(d.x) > abs(d.y) else (90 if d.y > 0 else 270)
            size = max(s["size"] for s in ln["spans"])
            found.append((angle, pymupdf.Rect(ln["bbox"]) * m, size, text.strip()))
    count = Counter()
    for angle, _r, _s, text in found:
        if angle is not None:
            count[angle] += len(text)
    main = count.most_common(1)[0][0] if count else 0         # hacia dónde se lee casi todo
    for angle, r, size, text in found:
        if angle is None and clean:
            continue
        box = {0: (r.x0, r.y0, r.x1, r.y1), 180: (W - r.x1, H - r.y1, W - r.x0, H - r.y0),
               90: (r.y0, W - r.x1, r.y1, W - r.x0), 270: (H - r.y1, r.x0, H - r.y0, r.x1)}[main]
        lines.append(Line(box, size, text))
    return lines, *((W, H) if main in (0, 180) else (H, W))


def to_rows(lines):
    """Junta las líneas que están a la misma altura: [[izquierda, …, derecha], …], de arriba abajo."""
    rows = []
    for ln in sorted(lines, key=lambda l: (l.y0 + l.y1, l.x0)):
        if rows:
            y0, y1 = rows[-1][0].y0, rows[-1][0].y1
            if min(y1, ln.y1) - max(y0, ln.y0) > .5 * min(y1 - y0, ln.y1 - ln.y0):
                rows[-1].append(ln)
                continue
        rows.append([ln])
    for r in rows:
        r.sort(key=lambda l: l.x0)
    return rows


def page_number(text):
    m = _PAGE_WORD.fullmatch(text.strip())
    return int(next(g for g in m.groups() if g)) if m else None


def drop_margins(pages):
    """Quita los encabezados y pies que se repiten (se queda la primera vez) y los números de página.
    Solo cuenta lo que está en el borde de la hoja y a la misma altura en, al menos, la mitad de las páginas."""
    n = len(pages)
    if n < 2:
        return
    edges, seen = [], Counter()
    for i, (lines, _W, H) in enumerate(pages):
        rows = to_rows(lines)
        top = [r for r in rows if r[0].y1 < H * .15]
        bottom = [r for r in reversed(rows) if r[0].y0 > H * .85]
        edges.append((top, bottom))
        keys = set()
        for r in top + bottom:
            keys.update(margin_key(ln, i, H) for ln in r)
        seen.update(keys)
    need = max(2, n * .4)                                     # .4: en los libros, las pares y las impares llevan textos distintos
    kept = set()
    for i, (lines, _W, H) in enumerate(pages):
        gone = set()
        for side in edges[i]:
            for r in side:                                    # de fuera hacia dentro: al llegar al texto de verdad, se para
                keys = [margin_key(ln, i, H) for ln in r]
                if any(seen[k] < need for k in keys):
                    break
                for ln, k in zip(r, keys):
                    if k[0] == "num" or k in kept:
                        gone.add(id(ln))
                    kept.add(k)
        lines[:] = [ln for ln in lines if id(ln) not in gone]


def margin_key(ln, i, H):
    num = page_number(ln.text)
    side = ln.y0 > H / 2
    return ("num", side, num - i) if num is not None else ("texto", side, round(ln.y0 / 8), " ".join(ln.text.split()).lower())


def wide(lines, W):
    n = sum(l.x1 - l.x0 > W * .2 for l in lines)
    return n >= 4 and n > len(lines) * .25


def columns(lines, W):
    """Separa el texto en columnas y devuelve los trozos en el orden en que se leen. Una tabla no son columnas:
    para serlo, a los dos lados tiene que haber varias líneas anchas."""
    lines = sorted(lines, key=lambda l: (l.y0, l.x0))
    left = min((l.x0 for l in lines), default=0)
    starts = Counter(round(l.x0 / 6) for l in lines if l.x0 > left + W * .18)
    best = None
    for bucket, times in starts.most_common(5):
        if times < 3:
            break
        x = min(l.x0 for l in lines if round(l.x0 / 6) == bucket) - 1
        start = 0
        for j in range(len(lines) + 1):
            if j == len(lines) or lines[j].x0 < x and lines[j].x1 > x - 5:     # una línea que cruza (un título) corta
                run = lines[start:j]
                a, b = [l for l in run if l.x0 < x], [l for l in run if l.x0 >= x]
                if wide(a, W) and wide(b, W) and (best is None or len(run) > best[0]):
                    best = len(run), start, j, a, b
                start = j + 1
    if best is None:
        return [lines] if lines else []
    _n, i, j, a, b = best
    return columns(lines[:i], W) + columns(a, W) + columns(b, W) + columns(lines[j:], W)


def to_cells(row):
    """Junta los trozos de una fila que van seguidos: quedan sus celdas (una sola si es un renglón normal).
    La viñeta suelta y «Nombre:» van con lo que les sigue."""
    cells = [row[0]]
    for b in row[1:]:
        a = cells[-1]
        if b.x0 - a.x1 < max(a.size, b.size) * 1.4 or a.text.endswith(":") or len(cells) == 1 and _MARK.fullmatch(a.text):
            cells[-1] = Line((a.x0, min(a.y0, b.y0), max(a.x1, b.x1), max(a.y1, b.y1)), max(a.size, b.size), a.text + " " + b.text)
        else:
            cells.append(b)
    return cells


def glue(a, b):
    """Une dos trozos de una frase; si la palabra estaba partida con un guion, la recompone."""
    if a.endswith("\u00ad"):
        return a[:-1] + b
    if re.search(r"[^\W\d_]-$", a) and b[:1].islower():
        return a[:-1] + b
    return a + ("" if re.search(r"[^\W\d_]-$", a) else " ") + b


def region_paragraphs(lines):
    """Párrafos de un trozo de página: vuelve a unir los renglones que el PDF cortó al llegar al margen.
    Devuelve ([(texto, si va separado del anterior)], si el último renglón llega al margen)."""
    right = max(l.x1 for l in lines)
    out, prev = [], None
    for r in map(to_cells, to_rows(lines)):
        first, size, join, apart = r[0], r[0].size, False, True
        if prev is not None:
            last, gap = prev[-1], first.y0 - prev[-1].y1
            if len(r) == 1 and abs(size - last.size) < size * .15 and gap < size * .9 and not _ITEM.match(first.text + " "):
                small = first.text[0].islower()
                word = (first.x1 - first.x0) * len(first.text.split()[0]) / len(first.text)
                full = (len(last.text) >= 25 or small) and last.x1 + word + size * .2 > right - size * .3     # la palabra no cabía
                item = _ITEM.match(prev[0].text + " ")
                if len(prev) > 1:
                    join = abs(first.x0 - last.x0) < 3           # sigue la última celda de la fila
                elif first.x0 < last.x0 + size * (4 if item else .8):
                    join = full or last.text.endswith("-") and small
            table = len(prev) > 1 and len(r) > 1 and gap < size * 2
            apart = not table and (gap > size * .6 or abs(size - prev[0].size) > 1)
        text = " | ".join(c.text for c in r)
        if join:
            out[-1] = glue(out[-1][0], text), out[-1][1]
        else:
            out.append((text, apart))
        prev = r
    return out, len(prev) == 1 and prev[0].x1 > right - prev[0].size * 2


def pdf_text(pdf, clean=True, progress=None, photos=None):
    """El texto de todas las páginas. En `photos` se apuntan las que no tienen texto y sí alguna imagen."""
    n, pages = pdf.page_count, []
    photos = [] if photos is None else photos
    for i in range(n):
        tick(progress, i, n)
        page = pdf[i]
        pages.append(page_lines(page, clean))
        if not pages[-1][0] and page.get_images():
            photos.append(i)
    if not any(lines for lines, _W, _H in pages):
        raise NoSePuede("escaneado" if photos else "vacio")
    if clean:
        drop_margins(pages)
    out, open_end = [], False                                # trozos sueltos: juntarlos al final es mucho más rápido en un libro
    for lines, W, _H in pages:
        for region in columns(lines, W):
            paragraphs, full = region_paragraphs(region)
            for k, (text, apart) in enumerate(paragraphs):
                if k == 0 and out and open_end and text[0].islower() and out[-1][-1] not in '.:;!?»”")':
                    out[-1] = glue(out[-1], text)             # la frase sigue en la columna o en la página siguiente
                else:
                    out += [text] if not out else ["\n\n" if apart else "\n", text]
            open_end = full
    return "".join(out)


# ---------- Word, PowerPoint, Excel, OpenDocument y libros (.zip con XML) ----------
def local(el):
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


def attr(el, name, default=None):
    """Un atributo sin mirar su espacio de nombres (w:val, r:id…)."""
    for k, v in el.attrib.items():
        if k.rsplit("}", 1)[-1] == name:
            return v
    return default


def find(el, *path):
    """Primer hijo de hijo… con esos nombres, sin mirar el espacio de nombres."""
    for name in path:
        el = next((c for c in el if local(c) == name), None) if el is not None else None
    return el


def each(el, name):
    return (e for e in el.iter() if local(e) == name)


def part(z, name):
    if z.getinfo(name).file_size > MAX_PART:
        raise NoSePuede("formato")
    return z.read(name)


def xml(z, name):
    return ElementTree.fromstring(part(z, name))


def zip_text(z, clean):
    names = set(z.namelist())
    if any(i.flag_bits & 1 for i in z.infolist()) or "META-INF/manifest.xml" in names and b"encryption-data" in part(z, "META-INF/manifest.xml"):
        raise NoSePuede("clave")
    if "word/document.xml" in names:
        return Word(z, names).text()
    if "ppt/presentation.xml" in names:
        return slides(z, names)
    if "xl/workbook.xml" in names:
        return sheets(z, names)
    if "META-INF/container.xml" in names:
        return epub(z, clean)
    if "content.xml" in names:
        root = xml(z, "content.xml")
        numbered = {}
        for tree in [root] + ([xml(z, "styles.xml")] if "styles.xml" in names else []):
            for st in each(tree, "list-style"):
                numbered.setdefault(attr(st, "name"), {int(attr(lv, "level", 1)): lv for lv in st if local(lv) == "list-level-style-number"})
        return "\n".join(Odf(numbered).read(find(root, "body")))
    if any(n.endswith(".fpage") for n in names):
        with pymupdf.open(stream=z.fp.getvalue(), filetype="xps") as doc:
            return pdf_text(doc, clean)
    raise NoSePuede("formato")


def targets(z, names, name):
    """{id: archivo} de las relaciones de una parte (qué hoja o diapositiva es cada una)."""
    folder, base = posixpath.split(name)
    rels = f"{folder}/_rels/{base}.rels"
    if rels not in names:
        return {}
    return {attr(r, "Id"): (posixpath.normpath(posixpath.join(folder, attr(r, "Target"))).lstrip("/"), attr(r, "Type", "").rsplit("/", 1)[-1])
            for r in xml(z, rels) if attr(r, "TargetMode") != "External"}


def cells_line(cells):
    """Una fila de tabla: celdas separadas por « | », sin las vacías del final."""
    cells = [" ".join(c.split()) for c in cells]
    while cells and not cells[-1]:
        cells.pop()
    return " | ".join(cells)


def number_as(n, fmt):
    if fmt in ("lowerLetter", "upperLetter"):
        s = chr(97 + (n - 1) % 26) * ((n - 1) // 26 + 1)
        return s if fmt == "lowerLetter" else s.upper()
    if fmt in ("lowerRoman", "upperRoman"):
        s = ""
        for v, r in ((1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")):
            s, n = s + r * (n // v), n % v
        return s if fmt == "lowerRoman" else s.upper()
    return str(n)


class Word:
    """El texto de un .docx: párrafos, listas con su número, tablas, cuadros de texto y notas al pie.
    No salen los encabezados y pies, los comentarios ni lo tachado con «Control de cambios»."""

    def __init__(self, z, names):
        self.z, self.names = z, names
        self.notes, self.levels, self.lists, self.styles, self.counts = [], {}, {}, {}, {}
        if "word/numbering.xml" in names:
            root = xml(z, "word/numbering.xml")
            abstract = {attr(a, "abstractNumId"): {attr(lv, "ilvl"): lv for lv in a if local(lv) == "lvl"} for a in root if local(a) == "abstractNum"}
            for num in root:
                ref = find(num, "abstractNumId") if local(num) == "num" else None
                if ref is not None:
                    self.lists[attr(num, "numId")] = attr(ref, "val")
                    self.levels[attr(num, "numId")] = abstract.get(attr(ref, "val"), {})
        if "word/styles.xml" in names:
            for s in xml(z, "word/styles.xml"):
                num = find(s, "pPr", "numPr")
                if num is not None:
                    self.styles[attr(s, "styleId")] = num

    def text(self):
        out = self.blocks(find(xml(self.z, "word/document.xml"), "body"))
        for kind in ("footnote", "endnote"):
            wanted = [i for k, i in self.notes if k == kind]
            if wanted and f"word/{kind}s.xml" in self.names:
                have = {attr(n, "id"): n for n in xml(self.z, f"word/{kind}s.xml")}
                for i in wanted:
                    if i in have:
                        out.append(f"[{self.notes.index((kind, i)) + 1}] " + " ".join(" ".join(self.blocks(have[i])).split()))
        return "\n".join(out)

    def blocks(self, el):
        out = []
        for c in el:
            name = local(c)
            if name == "p":
                out += self.paragraph(c)
            elif name == "tbl":
                out.append("")
                for tr_ in each_child(c, "tr"):
                    out.append(cells_line(" ".join(self.blocks(tc)) for tc in each_child(tr_, "tc")))
                out.append("")
            elif name not in ("del", "moveFrom", "sdtPr", "Fallback"):
                out += self.blocks(c)
        return out

    def paragraph(self, p):
        parts, boxes = [], []
        self.runs(p, parts, boxes)
        text = "".join(parts)
        if text.strip():
            text = self.item(p) + text
        return [text, *boxes]

    def runs(self, el, parts, boxes):
        for c in el:
            name = local(c)
            if name == "t":
                parts.append(c.text or "")
            elif name in ("tab", "ptab"):
                parts.append("\t")
            elif name in ("br", "cr"):
                parts.append("\n")
            elif name == "noBreakHyphen":
                parts.append("-")
            elif name in ("footnoteReference", "endnoteReference"):
                self.notes.append((name[:-9], attr(c, "id")))
                parts.append(f" [{len(self.notes)}]")
            elif name == "txbxContent":
                boxes += self.blocks(c)
            elif name not in ("pPr", "rPr", "del", "moveFrom", "Fallback", "instrText", "sdtPr"):
                self.runs(c, parts, boxes)

    def item(self, p):
        """«- », «3. », «b) »… si el párrafo es de una lista (Word no lo guarda como texto)."""
        pr = find(p, "pPr")
        if pr is None:
            return ""
        num = find(pr, "numPr")
        style = find(pr, "pStyle")
        base = self.styles.get(attr(style, "val")) if style is not None else None
        value = lambda tag: next((attr(e, "val") for e in (find(n, tag) for n in (num, base) if n is not None) if e is not None), None)   # noqa: E731
        nid, lvl = value("numId"), value("ilvl") or "0"
        lv = self.levels.get(nid, {}).get(lvl)
        if lv is None:
            return ""
        i, key = int(lvl), self.lists[nid]
        counts = self.counts.setdefault(key, {})
        fmt = lambda e: attr(find(e, "numFmt"), "val") if find(e, "numFmt") is not None else "decimal"   # noqa: E731
        start = lambda e: int(attr(find(e, "start"), "val", 1)) if find(e, "start") is not None else 1   # noqa: E731
        counts[i] = counts.get(i, start(lv) - 1) + 1
        for deeper in [k for k in counts if k > i]:
            del counts[deeper]
        pad = "  " * i
        if fmt(lv) == "bullet":
            return pad + "- "
        if fmt(lv) == "none" or find(lv, "lvlText") is None:
            return ""

        def put(m):
            other = self.levels[nid].get(str(int(m[1]) - 1))
            return number_as(counts.get(int(m[1]) - 1, start(other) if other is not None else 1), fmt(other) if other is not None else "decimal")
        return pad + re.sub(r"%(\d)", put, attr(find(lv, "lvlText"), "val", "")) + " "


def each_child(el, name):
    """Hijos con ese nombre, también si van dentro de un control de contenido."""
    for c in el:
        if local(c) == name:
            yield c
        elif local(c) in ("sdt", "sdtContent", "ins", "customXml"):
            yield from each_child(c, name)


def slides(z, names):
    """PowerPoint: el texto de cada diapositiva, en orden, y sus notas. Sin fecha, pie ni número."""
    rel = targets(z, names, "ppt/presentation.xml")
    out = []
    for k, sid in enumerate(each(xml(z, "ppt/presentation.xml"), "sldId"), 1):
        rid = next((v for a, v in sid.attrib.items() if a.startswith("{")), None)      # r:id (el otro «id» es un número)
        name = rel.get(rid, ("",))[0]
        if name not in names:
            continue
        lines = shapes(xml(z, name))
        for note, kind in targets(z, names, name).values():
            if kind == "notesSlide" and note in names:
                notes = [t for t in shapes(xml(z, note), notes=True) if t.strip()]
                if notes:
                    lines += ["", tr('Notas:'), *notes]
        if any(t.strip() for t in lines):
            out += [f"[{k}]", *lines, ""]
    return "\n".join(out)


def shapes(root, notes=False):
    out = []
    for c in root:
        name = local(c)
        if name == "Fallback":
            continue
        if name == "sp":
            ph = next(each(c, "ph"), None)
            kind = attr(ph, "type", "") if ph is not None else ""
            if kind in ("sldNum", "ftr", "dt", "hdr") or notes and kind != "body":
                continue
        if name == "tbl":
            out += [cells_line(" ".join(shapes(tc)) for tc in each_child(tr_, "tc")) for tr_ in each_child(c, "tr")]
        elif name == "p" and find(c, "r") is not None or name == "p" and find(c, "fld") is not None:
            out.append("".join("\n" if local(e) == "br" else e.text or "" for e in c.iter() if local(e) in ("t", "br")))
        else:
            out += shapes(c, notes)
    return out


_DATES = {*range(14, 23), 45, 46, 47}


def sheets(z, names):
    """Excel: cada hoja con su nombre y sus filas. Las fechas y los porcentajes, como se ven y no como se guardan."""
    book, rel = xml(z, "xl/workbook.xml"), targets(z, names, "xl/workbook.xml")
    base = datetime(1904, 1, 1) if attr(next(each(book, "workbookPr"), book), "date1904") in ("1", "true") else datetime(1899, 12, 30)
    shared, kinds = [], []
    if "xl/sharedStrings.xml" in names:
        shared = [rich(si) for si in xml(z, "xl/sharedStrings.xml") if local(si) == "si"]
    if "xl/styles.xml" in names:
        st = xml(z, "xl/styles.xml")
        custom = {int(attr(f, "numFmtId")): attr(f, "formatCode", "") for f in each(st, "numFmt")}
        for xf in find(st, "cellXfs") if find(st, "cellXfs") is not None else ():
            i = int(attr(xf, "numFmtId", 0))
            code = re.sub(r'"[^"]*"|\\.|\[[^\]]*\]', "", custom.get(i, "")).lower()
            kinds.append("fecha" if i in _DATES or re.search(r"[ymdhs]", code) and "general" not in code else "%" if i in (9, 10) or "%" in code else "")
    out = []
    for sh in each(book, "sheet"):
        name = rel.get(attr_ns(sh, "id"), ("",))[0]
        if name not in names or attr(sh, "state", "visible") != "visible":
            continue
        rows = []
        for r in each(xml(z, name), "row"):
            cells = []
            for c in r:
                if local(c) != "c":
                    continue
                ref = re.match(r"[A-Z]+", attr(c, "r", ""))
                if ref:
                    col = 0
                    for ch in ref[0]:
                        col = col * 26 + ord(ch) - 64
                    cells += [""] * min(col - 1 - len(cells), 16384)
                cells.append(cell_value(c, shared, kinds, base))
            line = cells_line(cells)
            if line:
                rows.append(line)
        if rows:
            out += [f"[{attr(sh, 'name', '')}]", *rows, ""]
    return "\n".join(out)


def attr_ns(el, name):
    """Un atributo que lleva espacio de nombres (r:id), sin confundirlo con otro del mismo nombre que no."""
    return next((v for k, v in el.attrib.items() if k.startswith("{") and k.endswith("}" + name)), None)


def rich(el):
    """Texto de una celda con trozos de distinto formato (sin la guía fonética del japonés)."""
    return "".join(t.text or "" for c in el if local(c) != "rPh" for t in ([c] if local(c) == "t" else each(c, "t")))


def cell_value(c, shared, kinds, base):
    kind = attr(c, "t", "n")
    if kind == "inlineStr":
        return rich(find(c, "is")) if find(c, "is") is not None else ""
    v = find(c, "v")
    if v is None or not v.text:
        return ""
    if kind == "s":
        return shared[int(v.text)]
    if kind == "b":
        return tr('VERDADERO') if v.text == "1" else tr('FALSO')
    if kind != "n":
        return v.text
    n = float(v.text)
    s = int(attr(c, "s", 0))
    how = kinds[s] if s < len(kinds) else ""
    if how == "fecha" and 0 <= n < 2958466:
        d = base + timedelta(seconds=round(n * 86400))
        return d.strftime("%H:%M") if n < 1 else d.strftime("%d/%m/%Y" if d.hour == d.minute == 0 else "%d/%m/%Y %H:%M")
    return f"{n * 100:.10g}%" if how == "%" else f"{n:.15g}" if abs(n) < 1e15 else v.text


class Odf:
    """OpenDocument (LibreOffice): textos, hojas de cálculo y presentaciones."""

    def __init__(self, numbered):
        self.numbered, self.counts = numbered, {}              # {estilo de lista: {nivel: cómo se numera}} y por dónde va

    def read(self, el, depth=0, style=None):
        out = []
        for c in el if el is not None else ():
            name = local(c)
            if name in ("p", "h"):
                boxes = []
                out.append(self.inline(c, boxes))
                out += boxes
            elif name == "list":
                st = attr(c, "style-name") or style
                if attr(c, "continue-numbering") != "true" and not attr(c, "continue-list"):
                    self.counts.pop((st, depth), None)
                out += self.read(c, depth + 1, st)
            elif name in ("list-item", "list-header"):
                own = any(local(x) in ("p", "h") for x in c)
                mark = self.mark(style, depth) if own and name == "list-item" else ""
                lines = [t for t in self.read(c, depth, style) if t.strip()]
                if lines:
                    out += ["  " * (depth - 1) + mark + lines[0], *lines[1:]] if mark else lines
            elif name == "table":
                if attr(c, "name") and local(el) == "spreadsheet":
                    out.append(f"[{attr(c, 'name')}]")
                out += [ln for ln in (cells_line(self.cells(r)) for r in odf_rows(c)) if ln] + [""]
            elif name == "page":
                out += [*self.read(c, depth), ""]
            elif name == "notes":
                notes = [t for t in self.read(c, depth) if t.strip()]
                out += [tr('Notas:'), *notes] if notes else []
            elif name not in ("annotation", "tracked-changes", "forms", "sequence-decls", "title", "desc"):
                out += self.read(c, depth, style)
        return out

    def mark(self, style, depth):
        lv = self.numbered.get(style, {}).get(depth)
        if lv is None:
            return "- "
        fmt = {"a": "lowerLetter", "A": "upperLetter", "i": "lowerRoman", "I": "upperRoman"}.get(attr(lv, "num-format"), "decimal")
        n = self.counts[style, depth - 1] = self.counts.get((style, depth - 1), int(attr(lv, "start-value", 1)) - 1) + 1
        return attr(lv, "num-prefix", "") + number_as(n, fmt) + attr(lv, "num-suffix", ".") + " "

    def cells(self, row_):
        cells = []
        for c in row_:
            if local(c) in ("table-cell", "covered-table-cell"):
                times = int(attr(c, "number-columns-repeated", 1))
                cells += [" ".join(self.read(c))] * min(times, 1024)       # las vacías del final vienen como «repetida 16000 veces»
        return cells

    def inline(self, el, boxes):
        parts = [el.text or ""]
        for c in el:
            name = local(c)
            if name == "s":
                parts.append(" " * int(attr(c, "c", 1)))
            elif name == "tab":
                parts.append("\t")
            elif name == "line-break":
                parts.append("\n")
            elif name == "note":
                boxes.append("(" + " ".join(self.read(find(c, "note-body"))) + ")")
            elif name == "frame":
                boxes += self.read(c)
            elif name not in ("annotation", "annotation-end", "page-number"):
                parts.append(self.inline(c, boxes))
            parts.append(c.tail or "")
        return "".join(parts)


def odf_rows(el):
    for c in el:
        if local(c) == "table-row":
            yield c
        elif local(c) in ("table-header-rows", "table-rows", "table-row-group"):
            yield from odf_rows(c)


def epub(z, clean):
    """Libro electrónico: los capítulos en su orden, sin el índice que solo sirve para saltar."""
    opf = next(each(xml(z, "META-INF/container.xml"), "rootfile")).attrib["full-path"]
    root = xml(z, opf)
    items = {attr(i, "id"): i for i in each(root, "item")}
    out = []
    for ref in each(root, "itemref"):
        item = items.get(attr(ref, "idref"))
        if item is None or clean and "nav" in attr(item, "properties", "").split():
            continue
        name = posixpath.normpath(posixpath.join(posixpath.dirname(opf), unquote(attr(item, "href", ""))))
        try:
            out.append(html_text(decode(part(z, name)), clean))
        except KeyError:
            pass
    return "\n\n".join(out)


# ---------- páginas web, correos, RTF y subtítulos ----------
class _Html(HTMLParser):
    BLOCK = set("p div section article header footer nav aside main h1 h2 h3 h4 h5 h6 ul ol dl dt dd table tr blockquote pre figure figcaption form fieldset address hr option".split())
    SPACED = set("p h1 h2 h3 h4 h5 h6 table blockquote pre ul ol article section".split())
    HIDE = set("script style template svg noscript head iframe object select textarea button".split())
    MENU = set("nav footer aside".split())
    VOID = set("br hr img input meta link area base col embed source track wbr".split())

    def __init__(self, hide):
        super().__init__(convert_charrefs=True)
        self.hide, self.out, self.cur, self.hidden, self.pre, self.lists = hide, [], "", [], 0, []
        self.mark = ""
        self.cells = []                                        # tablas abiertas: celdas de la fila en curso, o None

    def end(self, blank=False):
        if self.cells and self.cells[-1] is not None:
            self.cur = self.cur.rstrip() + " " if self.cur.strip() else self.cur     # dentro de una celda, todo en una línea
            return
        if self.cur.strip() and self.cur != self.mark:         # la viñeta sola espera a su texto
            self.out.append(self.cur.rstrip())
            self.cur = ""
        if blank and self.out and self.out[-1] and not self.cur:
            self.out.append("")

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            if not self.hidden:
                if tag == "br":
                    self.cur += " " if self.cells and self.cells[-1] is not None else ""
                    self.end()
                elif tag == "hr":
                    self.end(True)
            return
        if self.hidden or tag in self.hide or any(k == "hidden" for k, _v in attrs):
            if not self.hidden or tag == self.hidden[0]:
                self.hidden.append(tag)
            return
        if tag == "table":
            self.end(True)
            self.cells.append(None)
        elif tag == "tr" and self.cells:
            self.close_row()
            self.cells[-1] = []
        elif tag in ("td", "th") and self.cells:
            if self.cells[-1] is None:
                self.cells[-1] = []
            self.close_cell()
        elif tag in ("ul", "ol"):
            self.end(not self.lists)
            self.lists.append(0 if tag == "ol" else None)
        elif tag == "li":
            self.end()
            mark = "- "
            if self.lists and self.lists[-1] is not None:
                self.lists[-1] += 1
                mark = f"{self.lists[-1]}. "
            self.cur = self.mark = self.cur + "  " * max(0, len(self.lists) - 1) + mark
        elif tag in self.BLOCK:
            self.end(tag in self.SPACED and not self.lists)
        self.pre += tag == "pre"

    def close_cell(self):
        if self.cur.strip():
            self.cells[-1].append(self.cur)
        self.cur = ""

    def close_row(self):
        if self.cells[-1] is not None:
            self.close_cell()
            line = cells_line(self.cells[-1])
            self.cells[-1] = None
            if line and self.cells[:-1] and self.cells[-2] is not None:
                self.cur += line + " "                         # tabla dentro de una celda
            elif line:
                self.out.append(line)

    def handle_endtag(self, tag):
        if self.hidden:
            if tag == self.hidden[0]:
                self.hidden.pop()
            return
        if tag == "tr" and self.cells:
            self.close_row()
        elif tag == "table" and self.cells:
            self.close_row()
            self.cells.pop()
            self.end(True)
        elif tag in ("ul", "ol") and self.lists:
            self.end()
            self.lists.pop()
            self.end(not self.lists)
        elif tag in self.BLOCK or tag == "li":
            self.end(tag in self.SPACED and not self.lists)
        self.pre = max(0, self.pre - (tag == "pre"))

    def handle_data(self, data):
        if self.hidden:
            return
        if self.pre:
            *whole, self.cur = (self.cur + data).split("\n")
            self.out += whole
            return
        data = re.sub(r"\s+", " ", data)
        self.cur += data.lstrip() if not self.cur or self.cur.endswith(" ") else data


def html_text(text, clean=True):
    """Una página web sin menús, pies, botones ni programas. Si quitándolos no queda nada, se dejan."""
    out = ""
    for hide in ((_Html.HIDE | _Html.MENU, _Html.HIDE) if clean else (_Html.HIDE,)):
        p = _Html(hide)
        p.feed(text)
        p.close()
        while p.cells:
            p.close_row()
            p.cells.pop()
        p.end()
        out = "\n".join(p.out)
        if out.strip():
            break
    return out


def mail_text(data, clean):
    """Correo (.eml) o página guardada (.mht): de quién, para quién, asunto, fecha y el mensaje. Sin adjuntos."""
    from email import message_from_bytes, policy
    msg = message_from_bytes(data, policy=policy.default)
    body = msg.get_body(("plain", "html"))
    if body is None:
        raise NoSePuede("vacio")
    try:
        text = body.get_content()
    except LookupError:                                       # un juego de letras que Python no conoce
        text = decode(body.get_payload(decode=True))
    if body.get_content_subtype() == "html":
        text = html_text(text, clean)
    head = [f"{name}: {msg[key]}" for name, key in ((tr('De'), "From"), (tr('Para'), "To"), (tr('Asunto'), "Subject"), (tr('Fecha'), "Date")) if msg[key]]
    return "\n".join([*head, "", text]) if msg["From"] and msg["To"] else text


_RTF = re.compile(rb"\\([a-z]{1,32})(-?\d{1,10})? ?|\\'([0-9a-fA-F]{2})|\\([^a-z])|([{}])|[\r\n]+|([^\\{}\r\n]+)", re.I)
_RTF_SKIP = set(b"fonttbl colortbl stylesheet info pict object header headerl headerr headerf footer footerl footerr footerf themedata "
                b"colorschememapping datastore latentstyles listtable listoverridetable rsidtbl generator xmlnstbl fldinst filetbl "
                b"annotation atnid atnauthor pntext bkmkstart bkmkend nonshppict".split())
_RTF_CHAR = {b"par": "\n", b"line": "\n", b"sect": "\n", b"page": "\n", b"tab": "\t", b"cell": " | ", b"row": "\n", b"emdash": "—",
             b"endash": "–", b"lquote": "‘", b"rquote": "’", b"ldblquote": "“", b"rdblquote": "”", b"bullet": "•", b"nestcell": " | ", b"nestrow": "\n"}


def rtf_text(data):
    page = re.search(rb"\\ansicpg(\d+)", data[:2000])
    enc = "cp" + (page[1].decode() if page else "1252")
    try:
        b"a".decode(enc)
    except LookupError:
        enc = "cp1252"
    out, pending, stack, skip, uc, eat, pos = [], bytearray(), [], False, 1, 0, 0

    def flush():
        if pending:
            out.append(pending.decode(enc, "replace"))
            pending.clear()
    while pos < len(data):
        m = _RTF.match(data, pos)
        if not m:
            pos += 1
            continue
        pos = m.end()
        word, arg, hexa, sym, brace, plain = m.groups()
        if brace:
            eat = 0
            if brace == b"{":
                stack.append((skip, uc))
            elif stack:
                skip, uc = stack.pop()
        elif word:
            if word == b"bin":
                pos += max(0, int(arg or 0))
            elif word in _RTF_SKIP:
                skip = True
            elif word == b"uc":
                uc = int(arg or 1)
            elif skip:
                continue
            elif word == b"u" and arg:
                flush()
                out.append(chr(int(arg) % 65536))
                eat = uc                                      # detrás viene la misma letra para programas antiguos
            elif word in _RTF_CHAR:
                flush()
                out.append(_RTF_CHAR[word])
        elif sym == b"*":
            skip = True                                       # «si no lo conoces, sáltatelo»
        elif skip:
            continue
        elif hexa or sym in (b"\\", b"{", b"}", b"~", b"_"):
            if eat:
                eat -= 1
            else:
                pending.extend(bytes([int(hexa, 16)]) if hexa else {b"~": b" ", b"_": b"-"}.get(sym, sym))
        elif plain:
            pending.extend(plain[eat:])
            eat = max(0, eat - len(plain))
    flush()
    text = "".join(out).encode("utf-16", "surrogatepass").decode("utf-16", "replace")      # los emojis vienen en dos mitades
    return re.sub(r"(?: \| )+(?=\n)", "", text)


def subtitles(text):
    """Subtítulos: solo lo que se dice, sin números ni tiempos."""
    keep = []
    lines = text.replace("\r\n", "\n").split("\n")
    for i, ln in enumerate(lines):
        after = lines[i + 1] if i + 1 < len(lines) else ""
        if "-->" in ln or "-->" in after or ln.startswith("WEBVTT") or not ln.strip():
            continue
        ln = html.unescape(re.sub(r"</?[^>]+>|\{\\[^}]*\}", "", ln)).strip()
        if ln and (not keep or keep[-1] != ln):
            keep.append(ln)
    return "\n".join(keep)
