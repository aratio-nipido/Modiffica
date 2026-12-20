"""Prueba rápida de lo esencial, sin ventanas: abrir, cambiar un texto, añadir texto e imagen,
girar/borrar/reordenar, deshacer/rehacer y guardar. La usa GitHub Actions antes de crear el instalador.

Uso:  python herramientas/probar.py
"""
import os, sys, tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MODIFFICA_DATA", tempfile.mkdtemp(prefix="modiffica-prueba-"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pymupdf
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

app = QApplication([])
from modiffica import documento as D, ui  # noqa: E402  (después de crear la aplicación)


def check(ok, what, detail=""):
    print(("OK   " if ok else "FALLO") + " " + what)
    if not ok:
        if detail:
            print("     " + str(detail))
        sys.exit(1)


src = pymupdf.open()
for i in range(3):
    p = src.new_page()
    for j in range(5):
        p.insert_text((72, 100 + j * 14), f"Linea {j} pagina {i + 1}", fontsize=11)
src[1].set_rotation(90)
doc = D.Document(src.tobytes())
k0, k1, k2 = (e["key"] for e in doc.pages)

line = doc.lines(k0)[2]
o = doc.take_line(k0, line)
doc.update(o["id"], record=False, text="Cambiada con Modiffica € (ñ, á, ¿sí?)")
check([ln["text"] for ln in doc.lines(k0)].count(line["text"]) == 0, "cambiar un texto del PDF")

doc.add(k1, dict(kind="texto", text="Añadido en página girada", rect=[100, 100, 300, 120], rot=90, font="Arial",
                 size=12.0, color="#c00000", bold=True, italic=False, align=0))
img = QImage(40, 20, QImage.Format_RGB32)
img.fill(QColor("#2EC4B6"))
buf = QBuffer()
buf.open(QIODevice.WriteOnly)
img.save(buf, "PNG")
doc.add(k2, dict(kind="imagen", data=bytes(buf.data()), rect=[100, 300, 220, 360], rot=0))
doc.rotate({k2}, 90)
doc.reorder([k2, k0, k1])
check(doc.delete({k1}) and len(doc.pages) == 2, "girar, reordenar y borrar páginas")
check(doc.undo() and len(doc.pages) == 3 and doc.redo() and len(doc.pages) == 2, "deshacer y rehacer")

out = Path(os.environ["MODIFFICA_DATA"]) / "prueba.pdf"
doc.save(str(out))
res = pymupdf.open(str(out))
text = "".join(p.get_text() for p in res)
check(res.page_count == 2 and res[0].rotation == 90, "guardar el PDF", (res.page_count, res[0].rotation))
check("Cambiada con Modiffica € (ñ, á, ¿sí?)" in text, "el texto cambiado se guarda y se puede copiar",
      ascii(text) + " | fuentes: " + ascii([f for p in res for f in p.get_fonts()]))
check(len(res[0].get_images()) == 1, "la imagen se guarda")

w = ui.Window()
w.open_path(str(out), asked=True)
check(w.doc is not None and len(w.doc.pages) == 2, "abrir en la ventana")

# Crear y combinar
check(pymupdf.open(stream=D.blank_pdf()).page_count == 1, "crear un PDF en blanco")
pdf = pymupdf.open(stream=D.images_pdf([(40, 20, bytes(buf.data())), (20, 40, bytes(buf.data()))]))
check(pdf.page_count == 2 and pdf[0].rect.width > pdf[0].rect.height and len(pdf[1].get_images()) == 1,
      "crear un PDF a partir de imágenes")
both = pymupdf.open(stream=D.combine_pdfs([str(out), str(out)]))
check(both.page_count == 4, "combinar archivos", both.page_count)

# Pantalla de inicio
w.doc.dirty = False
w.close_doc()
check(w.doc is None and w.stack.currentIndex() == 0, "cerrar el PDF vuelve al inicio")
w.home.show_section("recientes")
check(w.home.list.topLevelItemCount() == 1, "el inicio muestra los recientes", w.home.list.topLevelItemCount())
w.home.toggle_star([str(out)])
w.home.show_section("destacados")
check(w.home.list.topLevelItemCount() == 1, "destacar un archivo")
w.s.put("carpetas", [str(out.parent)])
w.home.fill_extra()
w.home.show_section("carpeta:" + str(out.parent))
check(w.home.list.topLevelItemCount() >= 1, "ver los PDF de una carpeta añadida")
w.new_doc(D.blank_pdf(), "Documento.pdf")
check(w.doc is not None and w.doc.dirty and w.doc.path is None and w.b_tab.text(), "un PDF nuevo se abre sin guardar")
w.show_home()
check(w.stack.currentIndex() == 0 and w.doc is not None, "ir al inicio sin cerrar el PDF")
w.b_menu.menu().aboutToShow.emit()

# Panel Editar
w.show_doc()
w.set_tool("texto")
check(w.panel_tools["texto"].isChecked() and w.tools["texto"].isChecked() and not w.panel_tools["cambiar"].isChecked(),
      "el panel Editar marca la herramienta elegida")
w.set_tool("cursor")
w.show_panel(False)
check(not w.s["panel"] and not w.b_panel.isChecked(), "ocultar el panel Editar")
w.show_panel(True)
check(w.s["panel"] and w.pn_image.isEnabled(), "mostrar el panel Editar")
# Volver a editar un PDF ya guardado con Modiffica (su fuente viene recortada a las letras que usaba)
again = D.Document.open(str(out))
again.add(again.pages[1]["key"], dict(kind="texto", text="Otra vez: xyz QWERTY", rect=[72, 400, 400, 430], rot=0, font="Arial",
                                      size=12.0, color="#000000", bold=False, italic=False, align=0))
check("Otra vez: xyz QWERTY" in again.build()[1].get_text(), "añadir texto a un PDF ya guardado con Modiffica")

# Encabezado y pie de página
hdoc = D.Document(D.combine_pdfs([str(out), str(out)]))        # 4 páginas, alguna girada
hdoc.rotate({hdoc.pages[1]["key"]}, 90)
hf = dict(font="Arial", size=10.0, color="#000000", bold=False, top=30, bottom=30, side=50,
          texts={"hc": "Informe ñ", "fr": "Página [página] de [total]"}, first=2, last=4)
check(hdoc.add_header_footer(hf) == 3, "poner encabezado y pie de página")
res = hdoc.build()
ok = "Página" not in res[0].get_text()
for i in (1, 2, 3):
    pg = res[i]
    words = {w[4]: pymupdf.Rect(w[:4]) * pg.rotation_matrix for w in pg.get_text("words")}   # posición tal como se ve
    ok = ok and f"Página {i + 1} de 4" in pg.get_text() and "Informe ñ" in pg.get_text()
    ok = ok and words["Informe"].y1 < pg.rect.height * .1 and words["Página"].y0 > pg.rect.height * .9
check(ok, "el encabezado va arriba y el pie abajo, con su número (también en páginas giradas)")
check(hdoc.undo() and "Página" not in "".join(p.get_text() for p in hdoc.build()), "deshacer el encabezado")
from modiffica import encabezado  # noqa: E402
w.set_doc(hdoc)
dlg = encabezado.HeaderFooterDialog(w)
dlg.fields["fc"].setText("[página]")
dlg.update_preview()
check(dlg.value()["texts"]["fc"] == "[página]" and dlg.preview.pixmap() and not dlg.preview.pixmap().isNull(),
      "ventana de encabezado con vista previa")

# Marca de agua
wdoc = D.Document(D.combine_pdfs([str(out), str(out)]))        # 4 páginas, alguna girada
wm = dict(text="NO COPIAR ñ", font="Arial", size=60.0, color="#c00000", bold=True, opacity=.3, angle=45, first=1, last=3)
check(wdoc.add_watermark(wm) == 3, "poner una marca de agua")
res = wdoc.build()
ok = "NO COPIAR" not in res[3].get_text()
for i in range(3):
    pg = res[i]
    words = [pymupdf.Rect(w_[:4]) * pg.rotation_matrix for w_ in pg.get_text("words") if w_[4] in ("NO", "COPIAR", "ñ")]
    box = words[0]
    for r_ in words[1:]:
        box |= r_
    c = box.tl + (box.br - box.tl) * .5
    ok = ok and "NO COPIAR ñ" in pg.get_text() and abs(c.x - pg.rect.width / 2) < 20 and abs(c.y - pg.rect.height / 2) < 20
check(ok, "la marca de agua queda en el centro (también en páginas giradas)")
check(wdoc.undo() and "NO COPIAR" not in "".join(p.get_text() for p in wdoc.build()), "deshacer la marca de agua")
from modiffica import marca  # noqa: E402
w.set_doc(wdoc)
mdlg = marca.WatermarkDialog(w)
mdlg.update_preview()
check(mdlg.ok.isEnabled() and not mdlg.preview.pixmap().isNull(), "ventana de marca de agua con vista previa")
mdlg.text.setText("  ")
mdlg.update_preview()
check(not mdlg.ok.isEnabled(), "sin texto no se puede aplicar la marca")
print("Todo bien.")
