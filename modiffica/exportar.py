"""Exportar un PDF: cada página como imagen (PNG o JPG), todo el texto (.txt) o un documento de Word (.docx).

El Word se escribe a mano (un .docx es un .zip con unos XML), sin programas ni librerías aparte:
párrafos con su tamaño de letra, negrita, cursiva y color, las imágenes de cada página y un salto de página
entre páginas. Sirve para reutilizar el texto; el diseño exacto (columnas, tablas) no se conserva.
"""
import os, re, zipfile
from pathlib import Path
from xml.sax.saxutils import escape
import pymupdf
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QButtonGroup, QComboBox, QDialog, QRadioButton, QSpinBox, QVBoxLayout
from .idioma import tr
from .piezas import button, label, row

FORMATS = ("png", "jpg", "txt", "docx")


class Cancelado(Exception):
    """Se ha pulsado «Cancelar» en la barra de progreso."""


def tick(progress, k, n):
    """Avisa de por dónde va (página k de n). `progress` devuelve False si se ha cancelado."""
    if progress is not None and not progress(k, n):
        raise Cancelado()


def page_range(pdf, first, last):
    n = pdf.page_count
    first, last = max(1, first), min(n, last)
    return list(range(first - 1, last)) if first <= last else []


def image_names(base, pages, ext):
    """«Contrato-1.png», «Contrato-2.png»… (con ceros delante si hay muchas: así se ordenan bien)."""
    width = len(str(max(pages) + 1)) if pages else 1
    return [f"{base}-{str(i + 1).zfill(width)}.{ext}" for i in pages]


def export_images(pdf, folder, base, ext, dpi, pages, progress=None):
    """Guarda cada página como imagen en `folder`. Devuelve las rutas. Si se cancela, borra las que ya había hecho."""
    out = []
    for k, (i, name) in enumerate(zip(pages, image_names(base, pages, ext))):
        try:
            tick(progress, k, len(pages))
        except Cancelado:
            for path in out:
                try:
                    os.remove(path)
                except OSError:
                    pass
            raise
        pix = pdf[i].get_pixmap(dpi=dpi, alpha=False)
        path = os.path.join(folder, name)
        if ext == "jpg":
            pix.save(path, jpg_quality=90)
        else:
            pix.save(path)
        out.append(path)
    return out


def export_text(pdf, path, pages, progress=None):
    """Todo el texto, página por página, con una línea de separación entre páginas."""
    parts = []
    for k, i in enumerate(pages):
        tick(progress, k, len(pages))
        parts.append(pdf[i].get_text("text", sort=True).strip())
    sep = "\n\n" + "—" * 20 + "\n\n"
    Path(path).write_text(sep.join(parts) + "\n", "utf-8")


# ---------- Word ----------
_BAD_XML = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def x(text):
    return escape(_BAD_XML.sub("", text), {'"': "&quot;"})


def run_xml(span):
    flags, font = span["flags"], span["font"].lower()
    bold = bool(flags & 16) or "bold" in font
    italic = bool(flags & 2) or "italic" in font or "oblique" in font
    size = max(2, round(span["size"] * 2))                      # medios puntos
    color = "%06X" % (span["color"] & 0xFFFFFF)
    family = x(span["font"].split("+")[-1].split("-")[0].split(",")[0]) or "Calibri"   # «ABCDEF+Arial-BoldMT» → Arial
    props = (f'<w:rFonts w:ascii="{family}" w:hAnsi="{family}" w:cs="{family}"/>'
             + ("<w:b/>" if bold else "") + ("<w:i/>" if italic else "")
             + (f'<w:color w:val="{color}"/>' if color != "000000" else "") + f'<w:sz w:val="{size}"/><w:szCs w:val="{size}"/>')
    return f'<w:r><w:rPr>{props}</w:rPr><w:t xml:space="preserve">{x(span["text"])}</w:t></w:r>'


def paragraph_xml(block):
    """Un bloque de texto del PDF = un párrafo. Las líneas se juntan con un espacio (o sin él tras un guion de corte)."""
    spans = []
    for line in block["lines"]:
        ls = [dict(s) for s in line["spans"] if s["text"]]
        if not ls:
            continue
        if spans:
            prev = spans[-1]["text"]
            if prev.endswith("-") and not prev.endswith(" -") and len(prev) > 1:
                spans[-1]["text"] = prev[:-1]                  # palabra partida al final de la línea
            elif not prev.endswith(" "):
                spans[-1]["text"] = prev + " "
        spans.extend(ls)
    if not any(s["text"].strip() for s in spans):
        return ""
    return f'<w:p><w:pPr><w:spacing w:after="120"/></w:pPr>{"".join(run_xml(s) for s in spans)}</w:p>'


def picture_xml(rid, n, w_pt, h_pt):
    cx, cy = int(w_pt * 12700), int(h_pt * 12700)          # EMU
    return (f'<w:p><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:docPr id="{n}" name="Imagen {n}"/><a:graphic xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">'
            f'<a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:nvPicPr><pic:cNvPr id="{n}" name="imagen{n}"/>'
            f'<pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'</pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')


def image_bytes(block):
    """La imagen de un bloque en PNG o JPG (los formatos que Word entiende seguro)."""
    ext = (block.get("ext") or "").lower()
    data = block.get("image")
    if not data:
        return None, None
    if ext in ("png", "jpeg", "jpg"):
        return data, "jpeg" if ext in ("jpeg", "jpg") else "png"
    try:
        pix = pymupdf.Pixmap(data)
        if pix.colorspace and pix.colorspace.n not in (1, 3):
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        return pix.tobytes("png"), "png"
    except (RuntimeError, ValueError):
        return None, None


def export_docx(pdf, path, pages, progress=None):
    """Escribe un .docx con el texto (y su estilo) y las imágenes de esas páginas."""
    body, media, n = [], [], 0
    first = pdf[pages[0]] if pages else None
    pw, ph = (first.rect.width, first.rect.height) if first else (595, 842)
    usable = pw - 2 * 54                                        # márgenes de 1,9 cm
    for k, i in enumerate(pages):
        tick(progress, k, len(pages))
        if k:
            body.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        blocks = pdf[i].get_text("dict", sort=True)["blocks"]
        for b in blocks:
            if b["type"] == 0:
                body.append(paragraph_xml(b))
            elif b["type"] == 1:
                data, ext = image_bytes(b)
                if not data:
                    continue
                n += 1
                name = f"imagen{n}.{'jpeg' if ext == 'jpeg' else 'png'}"
                media.append((name, data))
                bw, bh = b["bbox"][2] - b["bbox"][0], b["bbox"][3] - b["bbox"][1]
                if bw > usable:
                    bw, bh = usable, bh * usable / max(1, bw)
                body.append(picture_xml(f"rIdImg{n}", n, max(1, bw), max(1, bh)))
    if not any(body):
        body.append("<w:p/>")
    tw, th = round(pw * 20), round(ph * 20)                     # veinteavos de punto
    orient = ' w:orient="landscape"' if pw > ph else ""
    sect = (f'<w:sectPr><w:pgSz w:w="{tw}" w:h="{th}"{orient}/>'
            '<w:pgMar w:top="1080" w:right="1080" w:bottom="1080" w:left="1080" w:header="567" w:footer="567" w:gutter="0"/></w:sectPr>')
    document = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
                'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
                'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing">'
                f'<w:body>{"".join(body)}{sect}</w:body></w:document>')
    rels = ''.join(f'<Relationship Id="rIdImg{j}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
                   f'Target="media/{name}"/>' for j, (name, _d) in enumerate(media, 1))
    doc_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                '<Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                f'{rels}</Relationships>')
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:docDefaults><w:rPrDefault><w:rPr>'
              '<w:rFonts w:ascii="Calibri" w:hAnsi="Calibri" w:eastAsia="Calibri" w:cs="Calibri"/><w:sz w:val="22"/><w:lang w:val="es-ES"/>'
              '</w:rPr></w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="259" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
              '</w:docDefaults><w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style></w:styles>')
    types = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
             '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
             '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
             '<Default Extension="xml" ContentType="application/xml"/>'
             '<Default Extension="png" ContentType="image/png"/><Default Extension="jpeg" ContentType="image/jpeg"/>'
             '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
             '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
             '</Types>')
    root_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                 '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                 '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
                 '</Relationships>')
    tmp = str(path) + ".tmp"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", types)
        z.writestr("_rels/.rels", root_rels)
        z.writestr("word/document.xml", document)
        z.writestr("word/_rels/document.xml.rels", doc_rels)
        z.writestr("word/styles.xml", styles)
        for name, data in media:
            z.writestr(f"word/media/{name}", data)
    os.replace(tmp, path)


# ---------- ventana ----------
class ExportDialog(QDialog):
    """Elegir el formato, las páginas y (para imágenes) la calidad."""

    def __init__(self, win):
        super().__init__(win)
        self.win = win
        n = len(win.doc.pages)
        self.setWindowTitle(tr('Exportar un PDF'))
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 22, 24, 20)
        v.setSpacing(10)
        v.addWidget(label(tr('Exportar un PDF'), "h1"))
        v.addWidget(label(tr('Convierte este PDF a otro formato. El PDF no cambia.'), "dim", True))
        v.addSpacing(4)
        self.group = QButtonGroup(self)
        names = {"png": tr('Imágenes PNG (una por página, la mejor calidad)'),
                 "jpg": tr('Imágenes JPG (una por página, ocupan menos)'),
                 "txt": tr('Texto (.txt): solo las letras, sin formato'),
                 "docx": tr('Word (.docx): el texto con su estilo y las imágenes, para seguir editándolo')}
        last = getattr(win, "last_export", "docx")
        for i, f in enumerate(FORMATS):
            r = QRadioButton(names[f])
            r.setChecked(f == last)
            self.group.addButton(r, i)
            v.addWidget(r)
        self.group.idToggled.connect(self.update_fields)
        self.note = label(tr('En Word se conservan el texto, las negritas, los tamaños y las imágenes. Las columnas y las tablas pueden cambiar de sitio.'), "dim", True)
        v.addWidget(self.note)
        v.addSpacing(6)
        self.first = QSpinBox(minimum=1, maximum=n, value=1)
        self.last = QSpinBox(minimum=1, maximum=n, value=n)
        v.addLayout(row(label(tr('Páginas: de la')), self.first, label(tr('a la')), self.last, label(f"/ {n}", "dim"), None))
        self.dpi = QComboBox()
        for text, d in ((tr('Pantalla (96 ppp)'), 96), (tr('Buena (150 ppp)'), 150), (tr('Para imprimir (300 ppp)'), 300)):
            self.dpi.addItem(text, d)
        self.dpi.setCurrentIndex(1)
        self.dpi_row = row(label(tr('Calidad')), self.dpi, None)
        v.addLayout(self.dpi_row)
        v.addSpacing(8)
        self.ok = button(tr('Exportar…'), self.accept, True)
        v.addLayout(row(None, button(tr('Cancelar'), self.reject), self.ok))
        self.update_fields()

    def fmt(self):
        return FORMATS[max(0, self.group.checkedId())]

    def update_fields(self, *_):
        f = self.fmt()
        for i in range(self.dpi_row.count()):
            w = self.dpi_row.itemAt(i).widget()
            if w:
                w.setVisible(f in ("png", "jpg"))
        self.note.setVisible(f == "docx")

    def value(self):
        return dict(fmt=self.fmt(), first=self.first.value(), last=self.last.value(), dpi=self.dpi.currentData())
