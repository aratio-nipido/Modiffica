"""Prueba rápida de lo esencial, sin ventanas: abrir, cambiar un texto, añadir texto e imagen,
girar/borrar/reordenar, deshacer/rehacer y guardar. La usa GitHub Actions antes de crear el instalador.

Uso:  python herramientas/probar.py
"""
import os, sys, tempfile
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # la consola de Windows (cp1252) no sabe escribir «✕»
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("MODIFFICA_DATA", tempfile.mkdtemp(prefix="modiffica-prueba-"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pymupdf
from PySide6.QtCore import QBuffer, QIODevice
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QApplication

app = QApplication([])
from modiffica import documento as D, style, ui  # noqa: E402  (después de crear la aplicación)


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

# Al prepararse, la ventana no debe sacar ninguna ventanita suelta (un widget sin padre que se muestra se ve un
# instante como ventana aparte en Windows, mientras se mueve el logo).
from PySide6.QtCore import QEvent, QObject  # noqa: E402


class Sueltas(QObject):
    def __init__(self):
        super().__init__()
        self.vistas = []

    def eventFilter(self, o, e):
        if e.type() == QEvent.Show and o.isWidgetType() and o.isWindow():
            self.vistas.append(f"{type(o).__name__}#{o.objectName()}")
        return False


sueltas = Sueltas()
app.installEventFilter(sueltas)
w = ui.Window()
app.removeEventFilter(sueltas)
check(not sueltas.vistas, "preparar la ventana no abre ventanitas sueltas", sueltas.vistas)
w.open_path(str(out))
check(w.doc is not None and len(w.doc.pages) == 2, "abrir en la ventana")

# Crear y combinar
check(pymupdf.open(stream=D.blank_pdf()).page_count == 1, "crear un PDF en blanco")
pdf = pymupdf.open(stream=D.images_pdf([(40, 20, bytes(buf.data())), (20, 40, bytes(buf.data()))]))
check(pdf.page_count == 2 and pdf[0].rect.width > pdf[0].rect.height and len(pdf[1].get_images()) == 1,
      "crear un PDF a partir de imágenes")
both = pymupdf.open(stream=D.combine_pdfs([str(out), str(out)]))
check(both.page_count == 4, "combinar archivos", both.page_count)

# Varias páginas elegidas en las miniaturas siguen elegidas tras girarlas; Ctrl+Y rehace
from PySide6.QtGui import QShortcut  # noqa: E402
w.thumbs.clearSelection()
w.thumbs.item(0).setSelected(True)
w.thumbs.item(1).setSelected(True)
w.rotate(90)
check(len(w.thumbs.selectedItems()) == 2, "girar varias páginas y siguen elegidas")
w.doc.undo()
teclas = [sc.key().toString() for sc in w.findChildren(QShortcut)]
check(len(teclas) == len(set(teclas)) and "Ctrl+Y" in teclas, "cada atajo de teclado una sola vez (Ctrl+Y rehace)")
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
check(w.doc is not None and w.doc.dirty and w.doc.path is None and w.tabs.tabText(0), "un PDF nuevo se abre sin guardar")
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

# Elegir texto del PDF con el ratón y su menú (resaltar, subrayar, tachar, comentar, negrita, copiar, editar)
from PySide6.QtCore import QPointF, Qt  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
tsrc = pymupdf.open()
for rot in (0, 90):
    p = tsrc.new_page()
    for j in range(4):
        p.insert_text((72, 100 + j * 16), f"Linea numero {j} del texto", fontsize=12)
    p.set_rotation(rot)
w.set_doc(D.Document(tsrc.tobytes()))
w.resize(1200, 900)
w.show()
cv = w.canvas


def at(i, x, y):
    """Punto de la ventana del PDF que corresponde a (x, y) de la página i sin girar."""
    key = w.doc.pages[i]["key"]
    pt = pymupdf.Point(x, y) * w.doc.page(key).rotation_matrix
    return cv.mapFromScene(cv.items[key].mapToScene(QPointF(pt.x, pt.y)))


def drag(i, a, b):
    pa, pb = at(i, *a), at(i, *b)
    QTest.mousePress(cv.viewport(), Qt.LeftButton, Qt.NoModifier, pa)
    for t in range(1, 6):
        QTest.mouseMove(cv.viewport(), pa + (pb - pa) * t / 5)
    QTest.mouseRelease(cv.viewport(), Qt.LeftButton, Qt.NoModifier, pb)
    if cv.text_menu:
        cv.text_menu.hide()


ok = True
for i in (0, 1):                                    # también en una página girada
    cv.go_to(i)
    app.processEvents()
    drag(i, (80, 96), (130, 112))
    ok = ok and cv.selected_text() == "Linea numero 0 del texto\nLinea numero" and cv.text_menu.isVisible() is False
check(ok, "elegir texto del PDF arrastrando (también en páginas giradas)", repr(cv.selected_text()))
cv.copy_selection()
check(QApplication.clipboard().text() == "Linea numero 0 del texto\nLinea numero", "copiar el texto elegido")
k1 = w.doc.pages[1]["key"]
cv.mark_selection("resaltar")
m = w.doc.marks(k1)
check(len(m) == 1 and m[0]["rect"][0] >= 70 and cv.tsel is None, "resaltar el texto elegido", m)
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(1, 80, 112))
check(cv.tsel is None, "un clic sin arrastrar no elige texto")
QTest.mouseDClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(1, 80, 128))
cv.text_menu.hide()
check(cv.selected_text() == "Linea", "doble clic elige una palabra")
cv.mark_selection("subrayar")
drag(1, (80, 144), (200, 144))
cv.mark_selection("tachar")
QTest.mouseDClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(1, 80, 96))
cv.text_menu.hide()
check(len(cv.selection_marks()) == 1, "el menú sabe que el texto está resaltado")
cv.unmark_selection()
types = sorted(a.type[1] for a in w.doc.build()[1].annots())
check(types == ["StrikeOut", "Underline"], "subrayar, tachar y quitar el resaltado", types)
w.doc.mark(k1, [[72, 87, 150, 104]], "comentar", "Revisar esto")
check(cv.note_at(cv.items[k1], cv.mapToScene(at(1, 80, 96))) == "Revisar esto", "comentario sobre el texto")
check(w.doc.undo() and len(w.doc.marks(k1)) == 2, "deshacer una marca")
cv.go_to(0)
app.processEvents()
k0 = w.doc.pages[0]["key"]
drag(0, (80, 112), (80, 128))
cv.style_selection("bold")
objs = w.doc.objects(k0)
check([(o["text"], o["bold"]) for o in objs] == [("Linea numero 1 del texto", True), ("Linea numero 2 del texto", True)]
      and "Linea numero 1" not in w.doc.page(k0).get_text(), "negrita en las líneas elegidas", objs)
check(w.doc.undo() and not w.doc.objects(k0), "deshacer la negrita en un paso")
QTest.mouseDClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 80, 144))
cv.text_menu.hide()
cv.edit_selection()
check(cv.editing and cv.editing["o"]["text"] == "Linea numero 3 del texto", "editar el texto elegido")
cv.editing["editor"].setPlainText("Linea cambiada")
cv.finish_edit()
check("Linea cambiada" in w.doc.build()[0].get_text(), "el texto editado se guarda")

# Sacar una imagen que trae el PDF para moverla o reemplazarla
pm = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 20), False)
pm.clear_with(255)
for x in range(10):
    for y in range(5):
        pm.set_pixel(x, y, (255, 0, 0))                  # esquina roja: así se ve si sale girada o volteada
isrc = pymupdf.open()
p = isrc.new_page()
p.insert_text((100, 215), "texto encima", fontsize=10)
for i, rot in enumerate((0, 90, 180, 270)):
    p.insert_image(pymupdf.Rect(100 + i * 110, 200, 180 + i * 110, 240), stream=pm.tobytes("png"), rotate=rot)
p.insert_text((72, 400), "\u2022", fontsize=12)
p.insert_text((90, 400), "Primer punto", fontsize=12)
p.insert_text((72, 500), "1. Uno", fontsize=12)
w.set_doc(D.Document(isrc.tobytes()))
ki = w.doc.pages[0]["key"]


def red_corner(pg, r):
    pm_ = pg.get_pixmap(clip=r, matrix=pymupdf.Matrix(2, 2))
    W, H = pm_.width, pm_.height
    return [i for i, (x, y) in enumerate(((2, 2), (W - 3, 2), (2, H - 3), (W - 3, H - 3))) if pm_.pixel(x, y)[1] < 100]


before = [red_corner(w.doc.page(ki), pymupdf.Rect(im["rect"])) for im in w.doc.images(ki)]
for im in w.doc.images(ki):
    w.doc.take_image(ki, im)
res = w.doc.build()[0]
after = [red_corner(res, pymupdf.Rect(o["rect"])) for o in w.doc.objects(ki)]
check(len(before) == 4 and before == after and not w.doc.page(ki).get_images() and "texto encima" in w.doc.page(ki).get_text(),
      "sacar imágenes del PDF sin girarlas ni borrar el texto de encima", (before, after))
check(w.doc.undo() and len(w.doc.page(ki).get_images()) == 1 and len(w.doc.objects(ki)) == 3, "deshacer al sacar una imagen")
for _ in range(3):
    w.doc.undo()
cv.go_to(0)
app.processEvents()
w.set_tool("cambiar")
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 140, 220))
QTest.qWait(20)
o = w.current_selection()
check(o and o["kind"] == "imagen" and w.p_replace.isVisible() and w.canvas.tool == "cursor", "clic en una imagen del PDF con «Cambiar»")
img = QImage(10, 40, QImage.Format_RGB32)
img.fill(QColor("red"))
buf = QBuffer()
buf.open(QIODevice.WriteOnly)
img.save(buf, "PNG")
w.doc.replace_image(o["id"], bytes(buf.data()), 10, 40)
r = pymupdf.Rect(w.doc.objects(ki)[0]["rect"])
check(abs(r.height - 40) < .1 and abs(r.width - 10) < .1 and abs(r.x0 - 135) < .1, "reemplazar una imagen sin deformarla", r)
w.set_tool("cursor")
w.canvas.scene().clearSelection()
w.replace_image()
check(w.canvas.tool == "cambiar" and w.canvas.replace_next, "«Reemplazar imagen» sin imagen elegida pide hacer clic en una")
w.set_tool("cursor")

# Listas con viñetas
check([D.next_item(t) for t in ("• algo", "2. dos", "b) be", "  - guion", "nada")] == ["• ", "3. ", "c) ", "  - ", None],
      "reconocer líneas de lista")
check(D.toggle_bullets("uno\ndos") == "• uno\n• dos" and D.toggle_bullets("• uno\n• dos") == "uno\ndos", "poner y quitar viñetas")
w.set_tool("cambiar")
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 100, 396))
ed = cv.editing["editor"]
check(ed.toPlainText() == "• Primer punto", "la viñeta suelta se lleva con su línea", repr(ed.toPlainText()))
QTest.keyClick(ed, Qt.Key_Return)
QTest.keyClicks(ed, "Segundo")
QTest.keyClick(ed, Qt.Key_Return)
QTest.keyClick(ed, Qt.Key_Return)
check(ed.toPlainText() == "• Primer punto\n• Segundo\n", "Intro añade otra línea a la lista (y en una vacía la acaba)", repr(ed.toPlainText()))
cv.finish_edit()
w.set_tool("cambiar")
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 80, 496))
ed = cv.editing["editor"]
QTest.keyClick(ed, Qt.Key_Return)
QTest.keyClicks(ed, "Dos")
check(ed.toPlainText() == "1. Uno\n2. Dos", "las listas numeradas siguen contando", repr(ed.toPlainText()))
cv.finish_edit()
text = w.doc.build()[0].get_text()
check("• Segundo" in text and "2. Dos" in text, "las líneas nuevas de la lista se guardan")
w.hide()

# Barra de bienvenida y «Todas las herramientas»
w.show()
w.activateWindow()
w.show_home()
from modiffica import core  # noqa: E402
check(w.s["bienvenida"] and not w.welcome.isHidden() and core.APP in w.welcome.hello.text() and core.BRAND not in w.welcome.hello.text(),
      "la barra de bienvenida sale en el inicio")
w.show_doc()
check(w.welcome.isHidden(), "con el PDF a la vista no sale la barra de bienvenida")
w.show_home()
w.welcome.close.click()
check(w.welcome.isHidden() and not w.s["bienvenida"], "la ✕ oculta la barra de bienvenida y se recuerda")
from modiffica import herramientas as H, preferencias  # noqa: E402
pd = preferencias.PrefsDialog(w)
pd.welcome.setChecked(True)
pd.close()
check(w.s["bienvenida"] and not w.welcome.isHidden(), "se puede volver a mostrar desde Preferencias")
QTest.keyClicks(w.welcome.search, "p")
tp = w.tools_page
app.processEvents()
check(QApplication.focusWidget() is tp.search, "y se sigue escribiendo en el buscador de herramientas", QApplication.focusWidget())
QTest.keyClicks(tp.search, "ag")
shown = [t.tool.key for t in tp.tiles if not t.isHidden()]
check(w.stack.currentIndex() == 2 and tp.search.text() == "pag" and "organizar" in shown and "combinar" not in shown and w.welcome.isHidden(),
      "escribir en el buscador de la barra abre «Todas las herramientas» ya filtrada", shown)
tp.search.setText("xyzzy")
check(not any(not t.isHidden() for t in tp.tiles) and tp.none.isVisible() is not None and "xyzzy" in tp.none.text(),
      "si ninguna herramienta coincide, se dice")
tp.search.setText("FUSIONAR")
check([t.tool.key for t in tp.tiles if not t.isHidden()] == ["combinar"], "se busca sin mayúsculas ni tildes y por palabras parecidas")
tp.search.clear()
check(all(not t.isHidden() for t in tp.tiles) and len(tp.tiles) == len(H.tools()), "sin buscar se ven todas")
check(all(t.go.text() == H.tr("Usar en este PDF" if t.tool.needs_doc else "Abrir") for t in tp.tiles), "con un PDF abierto, las herramientas se usan en él")
w.hide_tools()
check(w.stack.currentIndex() == 0, "«Cerrar» vuelve a donde estabas")
w.show_doc()
w.show_tools()
w.run_tool(next(t for t in H.tools() if t.key == "organizar"))
check(w.stack.currentIndex() == 1 and w.thumbs.isVisible() is not None and w.tabs.property("here") and not w.b_tools.isChecked(),
      "usar una herramienta en el PDF abierto")
w.run_tool(next(t for t in H.tools() if t.key == "editar"))
check(w.canvas.tool == "cambiar" and w.s["panel"], "«Editar un PDF» abre el panel Editar")
w.set_tool("cursor")
import ast  # noqa: E402
from modiffica import ingles  # noqa: E402
sin = []
for f_ in sorted((Path(__file__).resolve().parent.parent / "modiffica").glob("*.py")):
    for n_ in ast.walk(ast.parse(f_.read_text("utf-8"))):
        if (isinstance(n_, ast.Call) and getattr(n_.func, "id", None) in ("tr", "trf", "kw") and n_.args
                and isinstance(n_.args[0], ast.Constant) and n_.args[0].value not in ingles.TEXTOS):
            sin.append(f"{f_.name}: {n_.args[0].value}")
check(not sin, "todos los textos tienen su traducción al inglés", "\n     ".join(sin))
w.hide()

# Rellenar y firmar
from modiffica import relleno  # noqa: E402
from PySide6.QtCore import QPoint  # noqa: E402
from PySide6.QtGui import QPen  # noqa: E402
fsrc = pymupdf.open()
fp = fsrc.new_page()
for i_, (t_, n_) in enumerate(((pymupdf.PDF_WIDGET_TYPE_TEXT, "Nombre"), (pymupdf.PDF_WIDGET_TYPE_CHECKBOX, "Acepto"),
                               (pymupdf.PDF_WIDGET_TYPE_COMBOBOX, "País"))):
    wd = pymupdf.Widget()
    wd.field_type, wd.field_name, wd.rect = t_, n_, pymupdf.Rect(72, 72 + i_ * 40, 272, 92 + i_ * 40)
    if t_ == pymupdf.PDF_WIDGET_TYPE_COMBOBOX:
        wd.choice_values, wd.field_value = ["España", "México"], "España"
    fp.add_widget(wd)
fsrc.new_page()
w.show()
w.set_doc(D.Document(fsrc.tobytes()))
w.show_doc()
cv.go_to(0)
app.processEvents()
kf = w.doc.pages[0]["key"]
w.open_fill()
check(w.canvas.tool == "campos" and w.panel.isVisible() and w.rail["rellenar"].isChecked() and not w.rail["editar"].isChecked()
      and len(cv.field_boxes) == 3, "«Rellenar y firmar» abre su panel y marca los campos del formulario", len(cv.field_boxes))
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 150, 82))
check(cv.field_edit is not None, "clic en un campo de texto para escribir en él")
QTest.keyClicks(cv.field_edit["editor"], "Adam Prueba")
QTest.keyClick(cv.field_edit["editor"], Qt.Key_Return)
app.processEvents()
vals = {f_["name"]: f_["value"] for f_ in w.doc.fields(kf)}
check(vals["Nombre"] == "Adam Prueba" and w.doc.dirty, "el texto queda en el campo", vals)
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 150, 122))
vals = {f_["name"]: f_["value"] for f_ in w.doc.fields(kf)}
check(vals["Acepto"] is True and len(cv.field_boxes) == 3, "clic en una casilla la marca", vals)
w.doc.set_field(kf, next(f_["xref"] for f_ in w.doc.fields(kf) if f_["name"] == "País"), "México")
saved_ = {x.field_name: x.field_value for x in w.doc.build()[0].widgets()}
check(saved_["Nombre"] == "Adam Prueba" and saved_["País"] == "México" and saved_["Acepto"] not in ("Off", False, ""),
      "los campos rellenados se guardan en el PDF", saved_)
w.doc.undo()
check(w.doc.fields(kf)[2]["value"] == "España", "deshacer al rellenar un campo")
w.set_doc(D.Document(src.tobytes()))
w.fill_fields()
check(w.canvas.tool == "texto", "un PDF sin campos se rellena escribiendo donde se quiera")
w.set_tool("fecha")
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 300, 300))
kd = w.doc.pages[0]["key"]
check([o["text"] for o in w.doc.objects(kd)] == [relleno.today()] and w.canvas.tool == "cursor", "poner la fecha de hoy")
w.put_mark("si")
check(w.canvas.tool == "colocar" and cv.placing, "elegir una marca ✓ para ponerla")
QTest.mouseMove(cv.viewport(), at(0, 200, 400))
check(cv.ghost is not None and cv.ghost.isVisible(), "la marca sigue al ratón antes de ponerla")
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 200, 400))
objs = w.doc.objects(kd)
r_ = pymupdf.Rect(objs[-1]["rect"])
check(objs[-1]["kind"] == "imagen" and abs(r_.x0 + r_.width / 2 - 200) < 1 and abs(r_.y0 + r_.height / 2 - 400) < 1 and w.canvas.tool == "cursor",
      "la marca se pone donde se hace clic", r_)
mi = relleno.mark_image("no")
check(mi.pixelColor(mi.width() // 2, mi.height() // 2).alpha() > 200 and mi.pixelColor(2, mi.height() // 2).alpha() == 0,
      "la marca ✗ tiene el fondo transparente")
# La firma
dlg = relleno.SignatureDialog(w)
check(not dlg.ok.isEnabled(), "sin firma no se puede aceptar")
dlg.name.setText("Adam")
check(dlg.ok.isEnabled() and not dlg.typed.pixmap().isNull(), "firma escrita con letra de mano")
dlg.show_tab(1)
check(not dlg.ok.isEnabled(), "firma dibujada: vacía al empezar")
dlg.show()
QTest.mousePress(dlg.pad, Qt.LeftButton, Qt.NoModifier, QPoint(40, 120))
for x_ in range(50, 400, 25):
    QTest.mouseMove(dlg.pad, QPoint(x_, 120 + (x_ % 50) - 25))
QTest.mouseRelease(dlg.pad, Qt.LeftButton, Qt.NoModifier, QPoint(400, 110))
img_ = dlg.image()
check(dlg.ok.isEnabled() and img_.width() > img_.height() > 10, "dibujar la firma con el ratón", (img_.width(), img_.height()))
paper = QImage(300, 120, QImage.Format_RGB32)
paper.fill(QColor("#F4F2EC"))
from PySide6.QtGui import QPainter  # noqa: E402
pp = QPainter(paper)
pp.setPen(QPen(QColor("#202020"), 6))
pp.drawLine(30, 60, 270, 70)
pp.end()
dlg.raw = paper
dlg.show_tab(2)
im2 = dlg.image()
check(im2.pixelColor(2, 2).alpha() == 0 and im2.pixelColor(im2.width() // 2, im2.height() // 2).alpha() > 200,
      "firma de una foto: se quita el fondo del papel")
dlg.show_tab(0)
data_, fw, fh = dlg.result()
dlg.close()
check(relleno.saved("firma") == data_, "la firma se guarda para la próxima vez")
n0 = len(w.doc.objects(kd))
w.sign("firma")
check(w.canvas.tool == "colocar" and cv.placing and abs(cv.placing["w"] - 150) < .1, "«Añadir firma» usa la firma guardada")
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 300, 600))
check(len(w.doc.objects(kd)) == n0 + 1 and w.doc.objects(kd)[-1]["data"] == data_ and w.current_selection() is not None,
      "la firma se pone donde se hace clic y queda elegida para moverla")
check(len(w.doc.build()[0].get_images()) == 2, "la firma y la marca se guardan en el PDF")
w.put_mark("punto")
QTest.keyClick(cv.viewport(), Qt.Key_Escape)
check(not cv.placing and w.canvas.tool == "cursor", "Esc cancela poner una marca")
relleno.forget("firma")
check(relleno.saved("firma") is None, "borrar la firma guardada")
w.show_panel(True, "editar")
w.hide()

# Agregar comentarios
w.show()
csrc = pymupdf.open()
for rot in (0, 90):
    p = csrc.new_page()
    for j in range(4):
        p.insert_text((72, 100 + j * 16), f"Comentar la linea {j} de prueba", fontsize=12)
    p.set_rotation(rot)
w.set_doc(D.Document(csrc.tobytes()))
w.show_doc()
w.open_comments()
check(w.panel.isVisible() and w.rail["comentar"].isChecked() and w.c_list.count() == 1 and not w.c_list.item(0).data(Qt.UserRole),
      "«Agregar comentarios» abre su panel con la lista vacía")
kc = [e["key"] for e in w.doc.pages]
ok = True
for i in (0, 1):
    cv.go_to(i)
    app.processEvents()
    w.set_tool("resaltar")
    drag(i, (80, 96), (150, 96))
    ok = ok and len(w.doc.marks(kc[i])) == 1 and w.canvas.tool == "resaltar"
check(ok, "con «Resaltar», arrastrar sobre el texto lo resalta al soltar (también en páginas giradas)")
for i in (0, 1):
    cv.go_to(i)
    app.processEvents()
    w.set_tool("dibujar")
    pa = at(i, 100, 200)
    QTest.mousePress(cv.viewport(), Qt.LeftButton, Qt.NoModifier, pa)
    for t_ in range(1, 8):
        QTest.mouseMove(cv.viewport(), at(i, 100 + t_ * 10, 200 + (t_ % 2) * 15))
    QTest.mouseRelease(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(i, 170, 215))
    w.set_tool("flecha")
    drag(i, (100, 300), (250, 380))
    w.set_tool("rect")
    drag(i, (300, 300), (400, 360))
kinds = [c["kind"] for c in w.doc.comments()]
check(kinds.count("dibujo") == 2 and kinds.count("flecha") == 2 and kinds.count("rect") == 2, "dibujar a mano, flechas y rectángulos", kinds)
rc = next(c for c in w.doc.comments() if c["kind"] == "rect" and c["page"] == 1)
check(abs(rc["rect"][0] - 300) < 4 and abs(rc["rect"][3] - 360) < 4, "la forma queda donde se dibuja en una página girada", rc["rect"])
check(w.c_list.count() == len(w.doc.comments()) == 8, "la lista muestra todos los comentarios", w.c_list.count())
w.set_tool("nota")
from unittest import mock  # noqa: E402
with mock.patch("modiffica.lienzo.QInputDialog.getMultiLineText", return_value=("Revisar la cifra", True)):
    QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(1, 400, 120))
nota = [c for c in w.doc.comments() if c["kind"] == "nota"]
check(len(nota) == 1 and nota[0]["text"] == "Revisar la cifra" and w.canvas.tool == "cursor", "poner una nota")
w.set_tool("cursor")
check(cv.note_at(cv.items[kc[1]], cv.mapToScene(at(1, 400, 120))) == "Revisar la cifra", "la nota se ve al pasar el ratón")
with mock.patch("modiffica.ui.QInputDialog.getMultiLineText", return_value=("Cifra revisada", True)):
    w.edit_comment(kc[1], nota[0])
check([c["text"] for c in w.doc.comments() if c["kind"] == "nota"] == ["Cifra revisada"], "editar el texto de una nota")
w.doc.delete_comment(kc[1], nota[0]["xref"])
check(not [c for c in w.doc.comments() if c["kind"] == "nota"] and w.c_list.count() == 8, "borrar un comentario")
check(w.doc.undo() and len(w.doc.comments()) == 9, "deshacer el borrado")
saved_c = w.doc.build()
check(sum(len(list(p.annots())) for p in saved_c) == 9, "los comentarios se guardan en el PDF")
w.s.put("c_color", "#2F6FDB")
w.set_tool("ovalo")
drag(0, (100, 500), (200, 560))
QTest.keyClick(cv.viewport(), Qt.Key_Escape)
ov = w.doc.page(kc[0]).load_annot(w.doc.comments()[-1]["xref"]) if False else [a for a in w.doc.page(kc[0]).annots() if a.type[1] == "Circle"][0]
check(abs(ov.colors["stroke"][2] - 0x6F / 0xFF * 0 - 0xDB / 255) < .01 and w.canvas.tool == "cursor", "el color elegido se usa y Esc termina", ov.colors)
w.show_panel(True, "editar")
w.hide()

# Exportar
import zipfile  # noqa: E402
from modiffica import exportar  # noqa: E402
esrc = pymupdf.open()
ep = esrc.new_page()
ep.insert_text((72, 80), "Titulo del informe", fontsize=22, fontname="hebo")
ep.insert_textbox(pymupdf.Rect(72, 100, 520, 200), "Un párrafo largo que ocupa varias líneas y que en Word tiene que salir "
                  "como un solo párrafo, con acentos (ñ, á) y signos <raros> & cosas.", fontsize=11)
ep.insert_text((72, 230), "Rojo en cursiva", fontsize=12, fontname="heit", color=(.8, 0, 0))
ep.insert_image(pymupdf.Rect(72, 260, 252, 380), stream=bytes(buf.data()))
esrc.new_page().insert_text((72, 80), "Segunda pagina", fontsize=12)
w.set_doc(D.Document(esrc.tobytes()))
k_e = w.doc.pages[0]["key"]
w.doc.add(k_e, dict(kind="texto", text="Añadido con Modiffica", rect=[300, 500, 500, 520], rot=0, font="Arial", size=12.0,
                    color="#000000", bold=False, italic=False, align=0))
dlg = exportar.ExportDialog(w)
check(dlg.first.maximum() == 2 and dlg.last.value() == 2 and dlg.fmt() == "docx" and dlg.dpi.isHidden() is not None, "ventana de exportar")
dlg.group.button(0).setChecked(True)
check(dlg.value()["fmt"] == "png" and not dlg.dpi.isHidden() and dlg.note.isHidden(), "elegir imágenes muestra la calidad")
dlg.close()
ed_ = Path(os.environ["MODIFFICA_DATA"]) / "exportar"
ed_.mkdir()
done = w.export_to(dict(fmt="png", first=1, last=2, dpi=96), str(ed_ / "Informe.png"))
check([Path(p_).name for p_ in done] == ["Informe-1.png", "Informe-2.png"] and abs(QImage(done[0]).width() - 595 * 96 / 72) <= 1,
      "exportar cada página como imagen PNG", done)
done = w.export_to(dict(fmt="jpg", first=2, last=2, dpi=150), str(ed_ / "Informe.jpg"))
check([Path(p_).name for p_ in done] == ["Informe-2.jpg"] and not QImage(done[0]).isNull(), "exportar solo algunas páginas a JPG")
done = w.export_to(dict(fmt="txt", first=1, last=2, dpi=96), str(ed_ / "Informe.txt"))
txt = Path(done[0]).read_text("utf-8")
check("Titulo del informe" in txt and "Segunda pagina" in txt and "Añadido con Modiffica" in txt, "exportar a texto (con lo añadido)")
done = w.export_to(dict(fmt="docx", first=1, last=2, dpi=96), str(ed_ / "Informe.docx"))
with zipfile.ZipFile(done[0]) as z_:
    names_ = z_.namelist()
    xml_ = z_.read("word/document.xml").decode("utf-8")
import xml.dom.minidom  # noqa: E402
xml.dom.minidom.parseString(xml_)
check("word/document.xml" in names_ and any(n_.startswith("word/media/") for n_ in names_) and "[Content_Types].xml" in names_,
      "exportar a Word: un .docx con sus partes e imágenes", names_)
check("Titulo del informe" in xml_ and "<w:b/>" in xml_ and "<w:i/>" in xml_ and 'w:val="CC0000"' in xml_ and 'w:val="44"' in xml_
      and "&lt;raros&gt; &amp; cosas" in xml_ and 'w:type="page"' in xml_, "en Word se conservan negrita, cursiva, color, tamaño y saltos de página")
check(xml_.count("Un párrafo largo") == 1 and "<w:p>" in xml_ and xml_.count("<w:p>") < 12, "las líneas de un párrafo se juntan en un solo párrafo")
w.doc.dirty = False
w.hide()

# Agregar un sello
from modiffica import sellos  # noqa: E402
from PySide6.QtWidgets import QDialog as QDialog_  # noqa: E402
w.show()
w.set_doc(D.Document(src.tobytes()))
w.show_doc()
k_s = w.doc.pages[0]["key"]
sd = sellos.StampDialog(w)
check(sd.choice[0] == "texto" and sd.ok.isEnabled() and len([b for b in sd.buttons if b.choice[0] == "texto"]) == len(sellos.stock()),
      "ventana de sellos con los de siempre")
sd.name.setText("Ana López")
sd.date.setChecked(True)
check(sd.lines() == [relleno.today(), "Ana López"], "el sello lleva la fecha y el nombre")
sd.custom.setText("Entregado")
check(sd.choice == ("texto", "Entregado", sd.color.currentData()) and not any(b.isChecked() for b in sd.buttons), "sello con tu propio texto")
img_s = sellos.stamp_image("Entregado", sellos.RED, sd.lines())
check(img_s.width() > img_s.height() > 0 and img_s.pixelColor(1, 1).alpha() == 0, "el sello se dibuja con fondo transparente")
seal = QImage(80, 80, QImage.Format_ARGB32)
seal.fill(QColor("#2259C4"))
sellos.keep_stamp(relleno.png(seal))
sd.fill_mine()
mine = [b for b in sd.buttons if b.choice[0] == "imagen"]
check(len(mine) == 1, "tus sellos de imagen se guardan para la próxima vez")
mine[0].click()
data_s, ws_, hs_ = sd.result()
check(sd.choice[0] == "imagen" and abs(ws_ - 120) < .1 and abs(hs_ - 120) < .1 and w.s["sello_nombre"] == "Ana López", "elegir un sello de imagen")
sd.close()
with mock.patch("modiffica.sellos.StampDialog.exec", return_value=QDialog_.Accepted):
    w.stamp()
check(w.canvas.tool == "colocar" and cv.placing, "«Agregar un sello» se pone con un clic")
QTest.mouseClick(cv.viewport(), Qt.LeftButton, Qt.NoModifier, at(0, 300, 300))
check(len(w.doc.objects(k_s)) == 1 and w.doc.objects(k_s)[0]["kind"] == "imagen" and w.canvas.tool == "cursor", "el sello queda en la página")
w.doc.dirty = False
w.hide()

# Medir objetos
from modiffica import medir  # noqa: E402
check(medir.distance_text((0, 0), (72, 0), "cm", 1) == "2,54 cm" and medir.distance_text((0, 0), (72 * 10 / 2.54, 0), "cm", 100) == "10 m"
      and medir.area_text((0, 0), (72, 36), "in", 1) == "1 × 0,5 in · 0,5 in²", "calcular medidas con unidades y escala")
w.show()
msrc = pymupdf.open()
msrc.new_page()
msrc.new_page().set_rotation(90)
w.set_doc(D.Document(msrc.tobytes()))
w.show_doc()
w.open_measure()
check(w.canvas.tool == "medir" and w.rail["medir"].isChecked() and w.measure_tools["distancia"].isChecked() and not w.m_keep.isEnabled(),
      "«Medir objetos» abre su panel")
w.m_unit.setCurrentIndex(w.m_unit.findData("cm"))
w.m_scale.setCurrentIndex(w.m_scale.findData(1))
ok = True
for i in (0, 1):
    cv.go_to(i)
    app.processEvents()
    drag(i, (100, 100), (100 + 72 * 4 / 2.54, 100))           # 4 cm
    t_ = w.m_result.text()
    ok = ok and t_.endswith(" cm") and abs(float(t_[:-3].replace(",", ".")) - 4) < .1 and bool(cv.measure) and cv.measure["tag"].text == t_
check(ok and w.m_keep.isEnabled(), "medir una distancia (también en páginas giradas)", (ok, w.m_result.text(), w.m_keep.isEnabled()))
w.copy_measure()
check(QApplication.clipboard().text() == w.m_result.text(), "copiar la medida")
w.m_scale.setCurrentIndex(w.m_scale.findData(50))
w.set_measure("area")
cv.go_to(0)
app.processEvents()
drag(0, (100, 100), (100 + 72 * 2 / 2.54, 100 + 72 * 1 / 2.54))   # 2 × 1 cm en el papel, a 1:50
check(" × " in w.m_result.text() and w.m_result.text().endswith("²") and float(w.m_result.text().split(" ")[0].replace(",", ".")) > 50, "medir un área en un plano a escala", w.m_result.text())
km = w.doc.pages[0]["key"]
check(cv.keep_measure() and [c["kind"] for c in w.doc.page_comments(km)] == ["rect", "texto"] and cv.measure is None,
      "añadir la medida al PDF", w.doc.page_comments(km))
w.set_measure("distancia")
drag(0, (100, 300), (200, 300))
QTest.keyClick(cv.viewport(), Qt.Key_Escape)
check(cv.measure is None and w.canvas.tool == "cursor", "Esc quita la medida")
w.m_scale.setCurrentIndex(0)
w.doc.dirty = False
w.show_panel(True, "editar")
w.hide()

# Preferencias
from modiffica import core, preferencias, ingles  # noqa: E402
check(core.clean({"tema": "rosa", "zoom": "33", "letra": "grande", "al_abrir": "ultimo", "copia_antes": "si"}) == {"letra": "grande", "al_abrir": "ultimo"},
      "las preferencias guardadas con valores raros se ignoran")
w.set_doc(None)
pd = preferencias.PrefsDialog(w)
for key, _n in preferencias.PAGES:
    pd.show_page(key)
check(pd.stack.count() == len(preferencias.PAGES) and pd.current == "acerca", "la ventana de Preferencias abre todas sus secciones")
check(all(n in ingles.TEXTOS for _k, n in preferencias.PAGES), "las secciones de Preferencias están traducidas")
pd.theme.setCurrentIndex(pd.theme.findData("claro"))
check(w.s["tema"] == "claro" and w.colors["bg"] == "#F1F3F3", "cambiar el tema")
pd.theme.setCurrentIndex(pd.theme.findData("sistema"))
check(w.s["tema"] == "sistema" and w.theme() in ("claro", "oscuro"), "tema como el de Windows")
pd.accents.buttons()[2].click()
check(w.s["accent"] == list(style.ACCENTS)[2] and w.colors["accent"] == style.ACCENTS[w.s["accent"]][1], "cambiar el color de acento")
pd.size.setCurrentIndex(pd.size.findData("grande"))
check("font-size: 16px" in app.styleSheet(), "letra más grande en la interfaz")
pd.size.setCurrentIndex(pd.size.findData("normal"))
check("font-size: 14px" in app.styleSheet(), "letra normal en la interfaz")
pd.zoom.setCurrentIndex(pd.zoom.findData("100"))
w.open_path(str(out))
check(w.canvas.fit is False and abs(w.canvas.zoom - 1) < .001, "abrir con zoom al 100 %")
pd.zoom.setCurrentIndex(pd.zoom.findData("pagina"))
w.set_doc(None)
w.open_path(str(out))
check(w.canvas.fit == "pagina", "abrir con la página entera a la vista")
pd.thumbs.setChecked(False)
check(w.thumbs.isHidden() and not w.s["miniaturas"], "ocultar las miniaturas")
pd.thumbs.setChecked(True)
check(not w.thumbs.isHidden(), "mostrar las miniaturas")
pd.panel.setChecked(False)
check(not w.s["panel"] and w.panel.isHidden(), "ocultar el panel Editar desde Preferencias")
pd.panel.setChecked(True)
fixed = Path(os.environ["MODIFFICA_DATA"]) / "fija"
fixed.mkdir()
pd.set_folder(str(fixed))
check(w.s.folder() == str(fixed), "carpeta fija para abrir y guardar")
pd.set_folder("")
check(w.s.folder() == w.s["carpeta"], "volver a usar la última carpeta")
pd.font.setCurrentIndex(pd.font.findData("Georgia"))
pd.tsize.setValue(22)
pd.bold.setChecked(True)
pd.align.setCurrentIndex(2)
st = w.current_style()
check(st["font"] == "Georgia" and st["size"] == 22 and st["bold"] and st["align"] == 2 and w.p_font.currentData() == "Georgia",
      "elegir cómo empieza el texto nuevo")
pd.remember.setChecked(False)
w.s.add_recent("/no/existe.pdf")
check("/no/existe.pdf" not in w.s["recientes"], "no recordar los PDF abiertos")
pd.remember.setChecked(True)
pd.clear_recent()
check(w.s["recientes"] == [], "borrar la lista de recientes")
# copia del original al guardar encima
check(core.DEFAULTS["copia_antes"] and pd.copy.isChecked() and core.clean({"copia": False}) == {},
      "guardar una copia del original viene activado, también para quien ya tenía Modiffica")
orig = Path(os.environ["MODIFFICA_DATA"]) / "copia.pdf"
orig.write_bytes(out.read_bytes())
w.open_path(str(orig))
w.doc.rotate({w.doc.pages[0]["key"]}, 90)
w.save()
w.doc.rotate({w.doc.pages[0]["key"]}, 90)
w.save()
kept = orig.with_name("copia (original).pdf")
check(kept.read_bytes() == out.read_bytes() and not orig.with_name("copia (original 2).pdf").exists(),
      "guardar una copia del original (solo la primera vez)")
check(w.doc.undo() and w.doc.dirty, "deshacer después de guardar deja cambios sin guardar")
w.doc.redo()
w.save()
pd.copy.setChecked(False)
# PDF con firma digital: avisa antes de guardar cambios; sin cambios, el archivo no se toca
def firmado(path):  # noqa: E302
    d = pymupdf.open(stream=src.tobytes(), filetype="pdf")
    sig, field = d.get_new_xref(), d.get_new_xref()
    d.update_object(sig, "<</Type/Sig/Filter/Adobe.PPKLite/ByteRange[0 1111111111 1111111111 1111111111]/Contents<" + "0" * 64 + ">>>")
    d.update_object(field, f"<</FT/Sig/T(Firma)/V {sig} 0 R>>")
    d.xref_set_key(d.pdf_catalog(), "AcroForm", f"<</SigFlags 3/Fields[{field} 0 R]>>")
    data = d.tobytes()
    a = data.index(b"0" * 64) - 1
    b = a + 66
    old = re.search(rb"/ByteRange\s*\[[^\]]*\]", data)[0]
    new = b"/ByteRange[0 %d %d %d" % (a, b, len(data) - b)
    path.write_bytes(data.replace(old, new + b" " * (len(old) - len(new) - 1) + b"]"))
    return path.read_bytes()


import re  # noqa: E402
fpath = Path(os.environ["MODIFFICA_DATA"]) / "firmado.pdf"
fdata = firmado(fpath)
preguntas = []
respuesta = ""
ask_signed, w.ask_signed = w.ask_signed, lambda copy: preguntas.append(copy) or respuesta
w.open_path(str(fpath))
check(w.doc.signed and not D.is_signed(src.tobytes()), "reconocer un PDF con firma digital")
check(w.save() and not preguntas and fpath.read_bytes() == fdata, "guardar sin cambios no toca el PDF firmado")
w.doc.rotate({w.doc.pages[0]["key"]}, 90)
check(not w.save() and preguntas == [True] and w.doc.dirty and fpath.read_bytes() == fdata, "al guardar cambios avisa, y cancelar no guarda")
respuesta = "guardar"
check(w.save() and len(preguntas) == 2 and not D.is_signed(fpath.read_bytes()), "guardar de todos modos")
w.doc.rotate({w.doc.pages[0]["key"]}, 90)
check(w.save() and len(preguntas) == 2, "y ya no vuelve a avisar")
w.open_path(str(fpath))
check(not w.doc.signed, "una firma que ya no valía no avisa")
w.ask_signed = ask_signed
# La letra al cambiar un texto
from modiffica.core import guess_family as gf  # noqa: E402
letras = {("Carlito", 4): "Calibri", ("DejaVuSans", 4): "Verdana", ("Inter-Regular", 4): "Arial", ("ArialMT", 0): "Arial", ("TimesNewRomanPSMT", 4): "Times New Roman",
          ("CMR10", 4): "Times New Roman", ("DejaVuSerif", 4): "Times New Roman", ("Helvetica-Roman", 4): "Arial", ("DejaVuSansMono", 12): "Courier New",
          ("MonotypeCorsiva", 4): "Arial", ("LiberationMono", 8): "Courier New"}
check({k: gf(*k) for k in letras} == letras, "elegir la letra más parecida", {k: gf(*k) for k in letras})
check(gf("Rara", 4, lambda: True) == "Times New Roman" and gf("Rara", 4, lambda: None) == "Arial", "con un nombre desconocido decide la propia fuente")
# Actualizar
class FakeUp:  # noqa: E301
    new = {"version": "9.9"}

    def waiting(self):
        return False
w.updater = FakeUp()  # noqa: E305
pd.up_refresh()
check(not pd.b_update.isHidden() and "9.9" in pd.up_msg.text(), "Preferencias ofrece «Actualizar ahora» si hay versión nueva")
check(core.DEFAULTS["updates"] and pd.auto.isChecked(), "actualizar solo viene activado de forma predeterminada")
# Actualizar solo: se descarga sin molestar y se instala al cerrar (o al abrir, si no se llegó a instalar)
import hashlib, json, shutil, zipfile  # noqa: E402
from modiffica import updater as U  # noqa: E402
raiz = Path(tempfile.mkdtemp(prefix="modiffica-raiz-"))
shutil.copytree(core.ROOT / "modiffica", raiz / "modiffica", ignore=shutil.ignore_patterns("__pycache__"))
codigo = {f"modiffica/{n}": (core.ROOT / "modiffica" / n).read_bytes() for n in ("ui.py", "core.py")}
codigo["modiffica/core.py"] = codigo["modiffica/core.py"].replace(f'VERSION = "{core.VERSION}"'.encode(), b'VERSION = "9.9"')
paq = Path(tempfile.mkdtemp()) / U.SMALL
with zipfile.ZipFile(paq, "w") as z:
    z.writestr("manifiesto.json", json.dumps({"version": "9.9", "runtime": core.RUNTIME,
                                              "files": {n: hashlib.sha256(b).hexdigest() for n, b in codigo.items()}}))
    for n, b in codigo.items():
        z.writestr(n, b)
datos = paq.read_bytes()
sha = hashlib.sha256(datos).hexdigest()
nueva = {"version": "9.9", "notes": "", "files": {U.SMALL: {"url": U.FILES + "9.9/" + U.SMALL, "sha": sha, "size": len(datos)}}}


class Resp:  # noqa: E301
    def __init__(self, data, err=U.QNetworkReply.NoError):
        self.data, self.err = data, err

    def error(self):
        return self.err

    def readAll(self):
        return self.data

    def deleteLater(self):
        pass


up = U.Updater(w, wait=10 ** 8)  # noqa: E305
up.new = nueva
check(not up.waiting() and U.pending() is None, "al principio no hay nada descargado")
up.dl = Resp(datos[:-1] + b"x")
up.fetched(nueva)
check(U.pending() is None and not up.waiting(), "una descarga dañada no se guarda")
up.dl = Resp(b"", U.QNetworkReply.HostNotFoundError)
up.fetched(nueva)
check(U.pending() is None, "sin internet no pasa nada")
listo = []
up.ready.connect(lambda: listo.append(1))
up.dl = Resp(datos)
up.fetched(nueva)
check(up.waiting() and listo and U.pending()["version"] == "9.9", "la versión nueva se descarga en segundo plano y espera")
w.updater = up
pd.up_refresh()
check(pd.up_msg.text() == ui.trf('La versión {0} ya está descargada: se instalará al cerrar Modiffica. '
                                 'Pulsa «Actualizar ahora» para reiniciar ya.', "9.9") and not pd.b_update.isHidden(), "Preferencias dice que ya está descargada y ofrece reiniciar ya", pd.up_msg.text())
w.updater = None
w.left = True
ui.update_on_close(w)
check(U.pending() is not None, "si se reinicia para actualizar, al cerrar no instala nada más")
del w.left
w.s.put("updates", False)
ui.update_on_close(w)
check(U.pending() is not None, "con la opción quitada no instala nada al cerrar")
w.s.put("updates", True)
check(U.apply_pending(raiz) and b'VERSION = "9.9"' in (raiz / "modiffica" / "core.py").read_bytes()
      and (raiz / "modiffica.anterior" / "ui.py").exists() and U.pending() is None and not U.PENDING.exists(),
      "la versión descargada se instala (guardando la anterior) y no se vuelve a instalar")
check(any((raiz / "modiffica" / "__pycache__").glob("core.*.pyc")), "y queda ya compilada para arrancar antes")
check(not U.apply_pending(raiz), "si no hay nada descargado, no hace nada")
U.keep_pending("9.9", sha, datos[:100])
check(U.pending() is None and not U.apply_pending(raiz) and not U.PENDING.exists(), "un archivo pendiente dañado se descarta")
U.keep_pending(core.VERSION, hashlib.sha256(datos).hexdigest(), datos)
check(not U.apply_pending(raiz) and not U.PENDING.exists(), "una versión que no es más nueva no se instala")
sys.argv.append("--actualizado")
U.keep_pending("9.9", sha, datos)
check(not ui.update_on_start() and U.PENDING.exists(), "recién actualizado, no vuelve a instalar al abrir")
sys.argv.remove("--actualizado")
shutil.rmtree(U.PENDING)
check(not ui.update_on_start(), "al abrir sin nada descargado, abre normal")
up.timer.stop()
up.deleteLater()
w.updater = None
w.s.put("skip_version", "9.9")
pd.up_refresh()
check(not pd.b_unskip.isHidden() and pd.b_update.isHidden(), "se ve la versión saltada")
pd.unskip()
check(w.s["skip_version"] == "", "volver a avisar de la versión saltada")
# restablecer
w.s.put("recientes", [str(out)])
w.s.reset()
check(w.s["tema"] == core.DEFAULTS["tema"] and w.s["fuente"] == "Arial" and w.s["recientes"] == [str(out)] and w.s["zoom"] == "ancho",
      "restablecer preferencias sin perder los recientes")
check(core.clean(__import__("json").loads((Path(os.environ["MODIFFICA_DATA"]) / "ajustes.json").read_text("utf-8")))["recientes"] == [str(out)],
      "lo restablecido queda guardado")
pd.close()
# Animación del logo al arrancar
from PySide6.QtCore import QEventLoop, QTimer  # noqa: E402
from modiffica import arranque  # noqa: E402
w.hide()
t0 = __import__("time").monotonic()
sp = arranque.play()
check(sp is not None and sp.isVisible() and not w.isVisible() and arranque.OUT / 1000 - .2 < __import__("time").monotonic() - t0 < 4,
      "la animación del logo sale antes que la ventana y espera a terminar")
mid = sp.frame()
check(mid.pixelColor(140, 140).alpha() == 255 and mid.pixelColor(140, 140) != mid.pixelColor(140, 20), "la animación se ve",
      f"t={sp.t} centro={mid.pixelColor(140, 140).name(QColor.HexArgb)} arriba={mid.pixelColor(140, 20).name(QColor.HexArgb)}")
gone = QEventLoop()
sp.destroyed.connect(gone.quit)
QTimer.singleShot(3000, gone.quit)
t0 = __import__("time").monotonic()
w.show()
sp.finish()
gone.exec()
check(__import__("time").monotonic() - t0 < 2, "al abrirse la ventana, la animación se desvanece y se cierra")
t0 = __import__("time").monotonic()
sp = arranque.start()
pronto = __import__("time").monotonic() - t0
otra = ui.Window()                                   # se prepara mientras el logo se mueve
check(sp is not None and sp.isVisible() and pronto < 1 and not sp.held, "el logo sale sin esperar y la ventana se prepara a la vez", pronto)
sp = arranque.wait(sp)
check(sp.held and arranque.OUT / 1000 - .3 < __import__("time").monotonic() - t0 < 4, "y la ventana sale al acabar la animación")
otra.show()
sp.finish()
otra.close()
check(arranque.toca({"version_vista": ""}) and not arranque.toca({"version_vista": "1.0"}),
      "la animación toca solo si nunca se ha abierto Modiffica")
# El programa entero: el idioma y el logo salen solo la primera vez. Imprime lo que ha salido, el idioma, un texto de la ventana y el ajuste.
import subprocess  # noqa: E402
abrir = [sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv.pop(1)); from PySide6.QtCore import QTimer; "
         "pulsa = sys.argv.pop(1); from modiffica import arranque, core, elegir_idioma, idioma, ui; antes, salidas, ventana = arranque.start, [], []; "
         "arranque.start = lambda: salidas.append('logo') or antes(); Win = ui.Window; "
         "ui.Window = lambda: (lambda w: ventana.append(w.home.go.text().replace(' ', '_')) or QTimer.singleShot(0, lambda: QTimer.singleShot(3000, w.close)) or w)(Win()); "
         "D = elegir_idioma.Pregunta; elegir_idioma.Pregunta = lambda: (lambda d: QTimer.singleShot(300, lambda: (salidas.append('idioma'), "
         "d.picks[pulsa].click() if pulsa else d.reject())) or d)(D()); "
         "ui.main(); print(*salidas, idioma.LANG, ventana[0], core.Settings()['idioma'])", str(Path(__file__).resolve().parent.parent)]
aparte = dict(os.environ, MODIFFICA_DATA=tempfile.mkdtemp(prefix="modiffica-arranque-"))
def arrancar(datos, pulsa=""):
    v = subprocess.run([*abrir, pulsa], env=datos, capture_output=True, text=True, timeout=60, encoding="utf-8")
    return v.stdout.strip() or v.stderr


veces = [arrancar(aparte, "en"), arrancar(aparte)]
check(veces == ["idioma logo en Open_a_PDF en", "en Open_a_PDF en"],
      "la primera vez pregunta el idioma y luego sale el logo, todo ya en ese idioma; después, ni una cosa ni la otra", veces)
veces = [arrancar(dict(os.environ, MODIFFICA_DATA=tempfile.mkdtemp(prefix="modiffica-arranque-")), "es")]
check(veces == ["idioma logo es Abrir_un_PDF es"], "también en español", veces)
aparte = dict(os.environ, MODIFFICA_DATA=tempfile.mkdtemp(prefix="modiffica-arranque-"))
veces = [arrancar(aparte), arrancar(aparte)]
check(veces[0].startswith("idioma logo ") and veces[0].endswith(" auto") and veces[1] == veces[0][len("idioma logo "):],
      "si se cierra sin elegir, Modiffica se abre igual en el idioma de Windows y no vuelve a preguntar", veces)
from modiffica import elegir_idioma  # noqa: E402
check(not elegir_idioma.toca({"version_vista": "1.5", "idioma": "auto"}) and not elegir_idioma.toca({"version_vista": "", "idioma": "es"}),
      "a quien ya usaba Modiffica no se le pregunta")
check(all(n_ in ingles.TEXTOS for n_ in [a_[0] for a_ in style.ACCENTS.values()] + [n_ for n_, _c in relleno.INK]), "los nombres de los colores están traducidos")
w.show_home()
check(not w.home.gear.isHidden() and w.b_settings.isHidden(), "en el inicio, el engranaje está abajo a la izquierda y no se repite arriba")
w.show_tools()
check(not w.b_settings.isHidden(), "fuera del inicio, el engranaje sigue arriba a la derecha")
w.show_home()
# Aviso «Más programas de Adam»
from modiffica import familia  # noqa: E402
w.show()
for d in w.findChildren(__import__("PySide6.QtWidgets", fromlist=["QDialog"]).QDialog):
    d.close()
check(all(tr_ in ingles.TEXTOS for tr_ in [p_["texto"] for p_ in familia.PROGRAMAS] + ['No volver a mostrar', 'Ver {0}']),
      "el aviso de otros programas está traducido")
w.s.put("familia_visto", False)
av = familia.mostrar(w)
check(av is not None and av.isVisible() and w.s["familia_visto"] and av.findChildren(__import__("PySide6.QtWidgets", fromlist=["QFrame"]).QFrame),
      "el aviso de otros programas sale la primera vez")
av.close()
check(familia.mostrar(w) is None, "después no vuelve a salir enseguida")
import time  # noqa: E402
w.s.put("familia_fecha", int(time.time()) - (familia.DIAS - 1) * 86400)
check(familia.mostrar(w) is None, f"no sale antes de {familia.DIAS} días")
w.s.put("familia_fecha", int(time.time()) - familia.DIAS * 86400 - 60)
av = familia.mostrar(w)
check(av is not None and time.time() - w.s["familia_fecha"] < 60, f"vuelve a salir tras {familia.DIAS} días")
av.nunca.setChecked(True)
av.accept()
w.s.put("familia_fecha", 1)
check(not w.s["familia"] and familia.mostrar(w) is None, "«No volver a mostrar» lo quita")
pd = preferencias.PrefsDialog(w, "acerca")
pd.family.setChecked(True)
check(w.s["familia"] and familia.toca(w.s), "se puede volver a activar en Preferencias")
pd.close()
check(core.clean({"familia_fecha": -5, "familia_visto": True}) == {"familia_visto": True}, "la fecha del último aviso se comprueba")
w.s.put("familia_fecha", 0)
check(not familia.toca(w.s) and w.s["familia_fecha"] > 0, "quien ya lo vio con la versión anterior no lo vuelve a ver enseguida")
# Versión de Microsoft Store: ni actualizador propio ni «Más programas» (la Store no los admite)
core.TIENDA = True
w.s.put("familia_visto", False)
pd = preferencias.PrefsDialog(w, "actualizar")
pd.show_page("acerca")
pd.up_refresh()
check(not hasattr(pd, "auto") and not hasattr(pd, "family") and "Microsoft Store" in pd.up_msg.text(),
      "en la versión de la Store, Preferencias dice que la actualiza Windows", pd.up_msg.text())
U.keep_pending("9.9", sha, datos)
ui.update_on_close(w)
check(not familia.toca(w.s) and not ui.update_on_start() and U.PENDING.exists(), "y no se actualiza por su cuenta ni ofrece otros programas")
shutil.rmtree(U.PENDING)
pd.close()
core.TIENDA = False
# Ofrecer Modiffica como programa predeterminado de los PDF (aquí se simula Windows; con Windows de verdad: probar_abrir_con.py)
from modiffica import predeterminado  # noqa: E402
real_ = predeterminado.posible, predeterminado.es_predeterminado, predeterminado.abrir_windows
estado, abiertas = {"si": False}, []
predeterminado.posible = lambda: True
predeterminado.es_predeterminado = lambda: estado["si"]
predeterminado.abrir_windows = lambda: abiertas.append(1)
pa = predeterminado.mostrar(w)
check(pa is not None and predeterminado.mostrar(w) is None, "ofrece abrir siempre los PDF con Modiffica, una sola ventana")
pa.yes.click()
check(abiertas == [1] and pa.isVisible() and pa.timer.isActive(), "lleva a Windows y deja los pasos a la vista")
estado["si"] = True
pa.mirar()
check(not pa.isVisible() and not predeterminado.toca(w.s), "se cierra sola cuando Windows ya abre los PDF con Modiffica")
estado["si"] = False
check(predeterminado.mostrar(w) is None, "con «Ahora no» no insiste enseguida")
w.s.put("predeterminado_fecha", 1)
pa = predeterminado.mostrar(w)
pa.nunca.setChecked(True)
pa.no.click()
w.s.put("predeterminado_fecha", 1)
check(not w.s["predeterminado"] and predeterminado.mostrar(w) is None, "«No volver a mostrar» lo quita")
pd = preferencias.PrefsDialog(w, "general")
check(pd.b_default.isVisibleTo(pd), "en Preferencias se puede elegir igualmente")
estado["si"] = True
pd.default_refresh()
check(not pd.b_default.isVisibleTo(pd), "y si ya lo es, lo dice")
pd.close()
predeterminado.posible, predeterminado.es_predeterminado, predeterminado.abrir_windows = real_
w.s.put("predeterminado", True)
# Modiffica abierto una sola vez
from modiffica import unica  # noqa: E402
otro = [sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); from PySide6.QtCore import QCoreApplication; "
        "app = QCoreApplication([]); from modiffica import unica; print(unica.avisar(['Modiffica', sys.argv[2]]))",
        str(Path(__file__).resolve().parent.parent), str(out)]


def segundo():
    """Ejecuta «otro Modiffica» aparte, mientras este atiende, y devuelve si se ha encontrado al abierto."""
    p_ = subprocess.Popen(otro, stdout=subprocess.PIPE, text=True)
    while p_.poll() is None:
        app.processEvents()
    return p_.stdout.read().strip() == "True"


check(not segundo(), "si no hay ninguno abierto, se abre normalmente")
w.set_doc(None)
w.unica = unica.Servidor(app)
pedidos = []
w.unica.pedido.connect(pedidos.append)
w.unica.pedido.connect(w.bring_front)
r_ = segundo()
check(w.unica.escuchando() and r_ and pedidos == [[str(out)]], "el segundo Modiffica pasa el PDF al que ya está abierto", (w.unica.escuchando(), r_, pedidos))
while w.to_open:
    app.processEvents()
check(w.doc is not None and w.doc.path == str(out), "y el PDF se abre en la ventana que ya estaba abierta")
with unica.turno():
    cerrojo = unica.QLockFile(str(core.DATA / "arranque.lock"))
    check(not cerrojo.tryLock(0), "dos Modiffica no arrancan a la vez")
check(cerrojo.tryLock(0), "y al terminar uno, pasa el siguiente")
cerrojo.unlock()
w.unica.cerrar()
check(not segundo(), "al reiniciar tras actualizar, la versión nueva sí abre su ventana")
# Miniaturas: solo las de alrededor de lo que se ve; las lejanas se sueltan
import time  # noqa: E402
largo = pymupdf.open()
for i in range(150):
    largo.new_page(width=595 if i % 7 else 842, height=842 if i % 7 else 595).insert_text((72, 72), f"Página {i + 1}")
w.set_doc(D.Document(largo.tobytes()))
w.thumbs.show()


def esperar(seg):
    fin = time.time() + seg
    while time.time() < fin:
        app.processEvents()


hecha = lambda i: w.thumbs.item(i).data(Qt.UserRole + 1) is not None   # noqa: E731
esperar(1.5)
alto_antes = w.thumbs.visualItemRect(w.thumbs.item(7)).height()
check(hecha(0) and not hecha(149), "solo se hacen las miniaturas que se ven")
check(alto_antes < w.thumbs.visualItemRect(w.thumbs.item(8)).height(), "las páginas apaisadas tienen su tamaño antes de hacerse")
w.thumbs.scrollToItem(w.thumbs.item(149))
esperar(1.5)
check(hecha(149) and not hecha(0), "al bajar se hacen las de abajo y se sueltan las de arriba")
# Zoom alto: la página entera en menos resolución y nítido solo el trozo que se ve
from modiffica import lienzo  # noqa: E402
w.canvas.set_zoom(6)
esperar(1.5)
vistas = [it for it in w.canvas.items.values() if it.detail is not None]
grande = max(it.img.width() * it.img.height() for it in w.canvas.items.values() if it.img is not None)
check(vistas and grande <= lienzo.BIG * 1.01 and all(it.detail.width() * it.detail.height() <= lienzo.BIG * 2.5 for it in vistas),
      "con zoom alto no se dibuja la página entera a tamaño completo", (len(vistas), grande))
w.canvas.set_zoom(1)
esperar(0.5)
check(all(it.detail is None for it in w.canvas.items.values()), "al volver al 100 % se suelta el trozo nítido")
w.set_doc(None)
# Pestañas: varios PDF a la vez, cada uno con sus cambios y por donde se quedó
from PySide6.QtCore import QPoint, QPointF, QEvent  # noqa: E402
from PySide6.QtGui import QMouseEvent  # noqa: E402
from PySide6.QtWidgets import QFileDialog, QMessageBox  # noqa: E402
w.resize(1280, 860)
w.show()
carpeta = Path(tempfile.mkdtemp(prefix="modiffica-pestanas-"))
rutas = []
for nombre_ in ("uno.pdf", "dos & tres.pdf", "cuatro.pdf"):
    rutas.append(str(carpeta / nombre_))
    largo.save(rutas[-1])


def nombres():
    return [w.doc_name(d) for d in w.docs]


w.open_files(rutas)
while w.to_open:
    app.processEvents()
esperar(.2)
check(nombres() == ["uno.pdf", "dos & tres.pdf", "cuatro.pdf"] and w.tabs.count() == 3 and w.doc is w.docs[2] and w.tabs.currentIndex() == 2,
      "cada PDF se abre en su pestaña", nombres())
check(w.tabs.tabText(1) == "dos && tres.pdf", "un & en el nombre no se come la letra siguiente")
w.open_path(rutas[0])
check(len(w.docs) == 3 and w.doc is w.docs[0], "abrir uno que ya está abierto pasa a su pestaña")
esperar(.2)
w.canvas.set_zoom(1.5)
w.canvas.go_to(40)
w.canvas.verticalScrollBar().setValue(w.canvas.verticalScrollBar().value() + 200)
sitio = w.canvas.mapToScene(0, 0)
w.next_tab(1)
esperar(.2)
check(w.doc is w.docs[1] and w.canvas.current_index() == 0 and w.canvas.fit == w.s["zoom"], "Ctrl+Tab pasa a la siguiente, que está a su manera")
w.next_tab(-1)
w.next_tab(-1)
w.next_tab(1)                                    # pasar deprisa no pierde por dónde iba
esperar(.2)
check((w.canvas.mapToScene(0, 0) - sitio).manhattanLength() < 3 and abs(w.canvas.zoom - 1.5) < .001 and w.page_box.text() == "41",
      "al volver, sigue en la misma página y con el mismo zoom", (w.canvas.mapToScene(0, 0), sitio, w.page_box.text()))
w.rotate(90)
w.next_tab(1)
check(w.docs[0].dirty and not w.doc.dirty and not w.b_undo.isEnabled() and w.tabs.tabText(0).endswith("●") and not w.tabs.tabText(1).endswith("●"),
      "los cambios y el deshacer son de cada PDF")
# texto a medio escribir al cambiar de pestaña: se queda en su PDF
w.set_tool("texto")
pag = w.canvas.items[w.doc.pages[0]["key"]]
w.canvas.new_text(pag, QPointF(100, 100))
w.canvas.editing["editor"].setPlainText("a medias")
w.set_doc(w.docs[2])
check([o_["text"] for o_ in w.docs[1].objects(w.docs[1].pages[0]["key"])] == ["a medias"] and not w.doc.dirty and w.docs[1].dirty,
      "lo que se estaba escribiendo se queda en su PDF")
# ratón
def raton(tipo, boton, i):  # noqa: E302
    p_ = QPointF(w.tabs.tabRect(i).center() - QPoint(20, 0))
    app.sendEvent(w.tabs, QMouseEvent(tipo, p_, w.tabs.mapToGlobal(p_), boton, boton, Qt.NoModifier))


w.show_home()
check(not w.tabs.property("here") and w.tabs.currentIndex() == 2, "en el inicio ninguna pestaña sale elegida")
raton(QEvent.MouseButtonPress, Qt.LeftButton, 2)
raton(QEvent.MouseButtonRelease, Qt.LeftButton, 2)
check(w.stack.currentIndex() == 1 and w.doc is w.docs[2], "un clic en la pestaña vuelve al PDF desde el inicio")
raton(QEvent.MouseButtonPress, Qt.LeftButton, 0)
raton(QEvent.MouseButtonRelease, Qt.LeftButton, 0)
check(w.doc is w.docs[0] and w.tabs.currentIndex() == 0, "un clic en otra pestaña cambia de PDF")
w.tabs.moveTab(0, 2)
check(nombres() == ["dos & tres.pdf", "cuatro.pdf", "uno.pdf"] and w.tabs.currentIndex() == 2 and w.doc is w.docs[2], "arrastrar una pestaña cambia el orden", nombres())
raton(QEvent.MouseButtonPress, Qt.MiddleButton, 1)
raton(QEvent.MouseButtonRelease, Qt.MiddleButton, 1)
check(nombres() == ["dos & tres.pdf", "uno.pdf"] and w.doc is w.docs[1] and w.tabs.count() == 2, "el botón central cierra esa pestaña y sigue la que se veía", nombres())
# no se guarda encima de un PDF abierto en otra pestaña
avisos, elegir, avisar_ = [], QFileDialog.getSaveFileName, QMessageBox.warning
QFileDialog.getSaveFileName = lambda *a, **k: (rutas[1], "")
QMessageBox.warning = lambda *a, **k: avisos.append(a[2])
antes_ = Path(rutas[1]).read_bytes()
check(not w.save_as() and avisos and Path(rutas[1]).read_bytes() == antes_, "no deja guardar encima de un PDF abierto en otra pestaña")
QFileDialog.getSaveFileName, QMessageBox.warning = elegir, avisar_
# con algo a medias, los PDF que llegan de fuera esperan
app.setOverrideCursor(Qt.WaitCursor)
w.open_files([rutas[2]])
esperar(.4)
check(len(w.docs) == 2 and w.to_open, "mientras se guarda o se exporta, un PDF nuevo espera")
app.restoreOverrideCursor()
esperar(.5)
check(len(w.docs) == 3 and w.doc_name(w.doc) == "cuatro.pdf", "y se abre al terminar")
# cerrar preguntando: se contesta pulsando el botón que toque
from PySide6.QtCore import QTimer  # noqa: E402
preguntas = []


def contestar(*textos):
    textos = list(textos)

    def pulsa():
        box = app.activeModalWidget()
        if box is None:
            return QTimer.singleShot(20, pulsa)
        preguntas.append(box.text())
        t_ = textos.pop(0)
        if textos:
            QTimer.singleShot(20, pulsa)
        next(b_ for b_ in box.buttons() if b_.text() == t_).click()
    QTimer.singleShot(0, pulsa)


from modiffica.idioma import tr  # noqa: E402
contestar(tr("No guardar"), tr("Cancelar"))
check(not w.close() and len(w.docs) == 3 and "dos & tres.pdf" in preguntas[0] and "uno.pdf" in preguntas[1] and w.doc_name(w.doc) == "uno.pdf",
      "al salir pregunta por cada PDF con cambios, y «Cancelar» no cierra nada", preguntas)
contestar(tr("Guardar"))
w.close_docs([w.docs[0]])
check(nombres() == ["uno.pdf", "cuatro.pdf"] and "a medias" in pymupdf.open(rutas[1])[0].get_text() and w.doc_name(w.doc) == "uno.pdf",
      "guardar al cerrar una pestaña que no se ve guarda ese PDF y no otro", nombres())
contestar(tr("No guardar"))
w.close_doc()
check(nombres() == ["cuatro.pdf"] and w.doc is w.docs[0] and w.stack.currentIndex() == 1, "al cerrar la que se ve se pasa a la de al lado")
w.close_doc()
check(w.doc is None and not w.docs and w.tabs.isHidden() and w.stack.currentIndex() == 0, "al cerrar la última se vuelve al inicio")
# Exportar con barra de progreso: se puede cancelar y no deja archivos a medias
from modiffica import exportar  # noqa: E402
carpeta = Path(tempfile.mkdtemp(prefix="modiffica-exportar-"))
parar = lambda k, n: k < 2   # noqa: E731
try:
    exportar.export_images(largo, str(carpeta), "Largo", "png", 30, list(range(5)), parar)
    cancelado = False
except exportar.Cancelado:
    cancelado = True
check(cancelado and not list(carpeta.iterdir()), "cancelar la exportación de imágenes borra las que ya había hecho")
vistos = []
exportar.export_text(largo, str(carpeta / "t.txt"), list(range(5)), lambda k, n: vistos.append((k, n)) or True)
check(vistos == [(k, 5) for k in range(5)] and (carpeta / "t.txt").is_file(), "la exportación avisa de por dónde va", vistos)
bar = ui.Progress(w, "…", 5)
check(bar(1, 5) and bar.dlg.value() == 1, "la barra de progreso avanza")
bar.dlg.cancel()
check(not bar(2, 5), "y «Cancelar» la para")
bar.close()
# Recuento anónimo: sin un sí no se pide nada; con él, una vez la instalación y una vez cada mes
from modiffica import recuento  # noqa: E402
w.s.update(recuento="", recuento_alta=False, recuento_mes="")
check(recuento.pendiente(w.s) is None, "sin contestar no se cuenta el equipo")
for d in w.findChildren(__import__("PySide6.QtWidgets", fromlist=["QDialog"]).QDialog):
    d.close()
pr = recuento.preguntar(w)
check(pr is not None and recuento.preguntar(w) is None, "la pregunta del recuento sale una sola vez")
pr.close()
check(w.s["recuento"] == "no" and recuento.pendiente(w.s) is None and recuento.preguntar(w) is None, "cerrar la pregunta es decir que no")
w.s.put("recuento", "")
pr = recuento.preguntar(w)
pr.yes.click()
check(w.s["recuento"] == "si" and recuento.pendiente(w.s) == "instalaciones.txt", "al aceptar se cuenta primero la instalación")
recuento.apuntar(w.s, "instalaciones.txt")
check(recuento.pendiente(w.s) == f"activos-{recuento.mes()}.txt", "después, el mes")
recuento.apuntar(w.s, recuento.pendiente(w.s))
check(recuento.pendiente(w.s) is None, "y no se repite en el mismo mes")
w.s.put("recuento_mes", "2020-01")
check(recuento.pendiente(w.s) == f"activos-{recuento.mes()}.txt", "al cambiar de mes se vuelve a contar")
w.s.put("recuento", "no")
check(recuento.pendiente(w.s) is None, "al quitarlo en Preferencias se deja de contar")
# Deshacer: las copias del PDF van a un archivo temporal, no a la memoria, y se borran cuando ya no hacen falta
sdoc = D.Document(src.tobytes())
sk = sdoc.pages[0]["key"]
sdoc.mark(sk, [[72, 90, 200, 104]], "resaltar")
snap = sdoc.undo_stack[-1]["src"]
snap_path = snap.path
check(snap.data is None and os.path.isfile(snap_path), "deshacer guarda la copia del PDF en un archivo temporal")
del snap
check(sdoc.undo() and not sdoc.marks(sk), "deshacer un resaltado")
check(not os.path.exists(snap_path), "la copia ya usada se borra")
check(sdoc.redo() and len(sdoc.marks(sk)) == 1, "rehacer un resaltado")
# Convertir a solo texto
import zipfile  # noqa: E402
from email.message import EmailMessage  # noqa: E402
from modiffica import leer, solotexto  # noqa: E402
largo_ = "Esta frase es larga a propósito para que el renglón llegue hasta el margen derecho de la hoja"
tpdf = pymupdf.open()
for i in range(4):
    p = tpdf.new_page()
    p.insert_text((72, 40), "Informe de la empresa", fontsize=9)
    p.insert_text((290, 815), f"Página {i + 1} de 4", fontsize=9)
    p.insert_text((72, 100), f"Factura {123 + i}", fontsize=11)
    for j, t in enumerate((largo_, "y sigue en el renglón de abajo sin cor-", "tarse.")):
        p.insert_text((72, 140 + j * 14), t, fontsize=11)
    p.insert_text((72, 240), "Papel", fontsize=11)
    p.insert_text((300, 240), "12,50", fontsize=11)
    p.insert_text((150, 600), "BORRADOR", fontsize=50, morph=(pymupdf.Point(150, 600), pymupdf.Matrix(45)))
tpdf[2].set_rotation(90)
t, fotos = leer.extract(tpdf.tobytes(), "pdf")
check(t.count("Informe de la empresa") == 1 and "Página" not in t and "BORRADOR" not in t and fotos == 0,
      "solo texto: el encabezado sale una vez y no salen los números de página ni la marca de agua", t)
check(all(f"Factura {123 + i}" in t for i in range(4)) and t.count("Papel | 12,50") == 4, "solo texto: no se pierde nada de cada página", t)
check(t.count(largo_ + " y sigue en el renglón de abajo sin cortarse.") == 4, "solo texto: los renglones cortados se vuelven a unir", t)
check(leer.extract(tpdf.tobytes(), "pdf", clean=False)[0].count("Página") == 4, "solo texto: sin quitar relleno sale todo")
cpdf = pymupdf.open()
p = cpdf.new_page()
for c_, x_ in (("izquierda", 50), ("derecha", 310)):
    for j in range(8):
        p.insert_text((x_, 100 + j * 14), f"Columna {c_} con su renglón número {j},", fontsize=11)
t = leer.extract(cpdf.tobytes(), "pdf")[0]
check(t.rindex("izquierda") < t.index("derecha"), "solo texto: las columnas se leen una detrás de otra", t)


def motivo(data, ext, **k):
    try:
        leer.extract(data, ext, **k)
    except leer.NoSePuede as e_:
        return e_.why


foto = pymupdf.open()
foto.new_page().insert_image(pymupdf.Rect(0, 0, 300, 300), pixmap=tpdf[0].get_pixmap(dpi=40))
clave = tpdf.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="abc", owner_pw="def")
png_ = tpdf[0].get_pixmap(dpi=20).tobytes("png")
check([motivo(foto.tobytes(), "pdf"), motivo(png_, "png"), motivo(clave, "pdf"), motivo(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1xx", "doc"),
       motivo(b"PK\x03\x04roto", "docx"), motivo(bytes(range(256)) * 9, "exe"), motivo(b" \n", "txt"), motivo(clave, "pdf", password="abc")]
      == ["escaneado", "imagen", "clave", "antiguo", "formato", "formato", "vacio", None], "solo texto: se explica por qué un archivo no se puede leer")


def zip_de(**partes):
    b_ = tempfile.SpooledTemporaryFile()
    with zipfile.ZipFile(b_, "w") as z_:
        for n_, d_ in partes.items():
            z_.writestr(n_.replace("__", "/").replace("_xml", ".xml"), d_)
    b_.seek(0)
    return b_.read()


W_ = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
par = lambda t_, pr="": f"<w:p><w:pPr>{pr}</w:pPr><w:r><w:t>{t_}</w:t></w:r></w:p>"   # noqa: E731
num = '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="5"/></w:numPr>'
docx_ = zip_de(
    word__document_xml=f"<w:document {W_}><w:body>{par('Título')}{par('uno', num)}{par('dos', num)}<w:p><w:del><w:r><w:delText>borrado</w:delText></w:r></w:del>"
                       f"<w:r><w:drawing/><w:t>Ho</w:t></w:r><w:r><w:t>la</w:t></w:r></w:p><w:tbl><w:tr><w:tc>{par('a')}</w:tc><w:tc>{par('b')}</w:tc></w:tr></w:tbl></w:body></w:document>",
    word__header1_xml=f"<w:hdr {W_}>{par('encabezado')}</w:hdr>",
    word__numbering_xml=f'<w:numbering {W_}><w:abstractNum w:abstractNumId="1"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="lowerLetter"/>'
                        '<w:lvlText w:val="%1)"/></w:lvl></w:abstractNum><w:num w:numId="5"><w:abstractNumId w:val="1"/></w:num></w:numbering>')
t = leer.extract(docx_, "docx")[0]
check(t == "Título\na) uno\nb) dos\nHola\n\na | b", "solo texto de un Word: listas con su letra y tablas, sin encabezado ni lo tachado", repr(t))
t = leer.extract(b"<html><head><title>x</title></head><nav>Menu</nav><h1>Hola</h1><p>uno <b>dos</b></p><ul><li><p>tres</p></ul><script>no()</script></html>", "html")[0]
check(t == "Hola\n\nuno dos\n\n- tres", "solo texto de una página web, sin menú ni programas", repr(t))
t = leer.extract(rb"{\rtf1\ansi\ansicpg1252{\fonttbl{\f0 Arial;}}{\pict 00ff}Ma\'f1ana \u8364?\par fin}", "rtf")[0]
check(t == "Mañana €\nfin", "solo texto de un RTF", repr(t))
correo = EmailMessage()
correo["From"], correo["To"], correo["Subject"] = "ana@example.com", "eva@example.com", "Reunión"
correo.set_content("Nos vemos mañana.")
correo.add_attachment(png_, maintype="image", subtype="png")
t = leer.extract(bytes(correo), "eml")[0]
check("Reunión" in t and t.endswith("Nos vemos mañana."), "solo texto de un correo", repr(t))
t = leer.extract("Año   nuevo\r\n\r\n\r\n--------\r\n• uno".encode("cp1252"), "txt")[0]
check(t == "Año nuevo\n\n- uno", "solo texto: sin espacios, huecos ni adornos de más", repr(t))
check(leer.extract(b"a:\n    b:   1\n---\n", "yaml")[0] == "a:\n    b:   1\n---", "solo texto: los archivos de datos conservan su sangría")

cp = Path(tempfile.mkdtemp(prefix="modiffica-texto-"))
(cp / "Contrato.docx").write_bytes(docx_)
(cp / "Informe.pdf").write_bytes(tpdf.tobytes())
(cp / "Foto.png").write_bytes(png_)
td = solotexto.TextDialog(w)
check(not td.ok.isEnabled() and not td.b_copy.isEnabled(), "la ventana de solo texto empieza vacía")
td.add([solotexto.Entry(f_.name, str(f_)) for f_ in sorted(cp.iterdir())])
check(len(td.entries()) == 3 and len(td.ready()) == 2 and td.text.toPlainText().startswith("Título") and not td.merge.isHidden(), "ver el texto de varios archivos")
td.list.setCurrentRow(1)
check(td.text.isReadOnly() and td.info.text() == solotexto.why_text("imagen"), "una foto dice por qué no tiene texto", td.info.text())
td.list.setCurrentRow(0)
td.text.setPlainText("Retocado a mano")
td.copy()
check("Retocado a mano" in QApplication.clipboard().text() and "Factura 126" in QApplication.clipboard().text(), "copiar todo, con lo retocado")
td.clean.setChecked(False)
check(td.text.toPlainText().startswith("Título") and "Página 1 de 4" in td.ready()[1].texts[False], "dejar el relleno")
td.clean.setChecked(True)
check(td.text.toPlainText() == "Retocado a mano", "volver a quitarlo conserva lo retocado")
done = td.save_to(str(cp / "Todo.txt"))
t = (cp / "Todo.txt").read_text("utf-8")
check(done == [str(cp / "Todo.txt")] and "===== Contrato.docx =====" in t and "===== Informe.pdf =====" in t, "guardar todo en un solo archivo")
(cp / "Contrato.txt").write_text("mío", "utf-8")
done = td.save_to(str(cp))
check([Path(d_).name for d_ in done] == ["Contrato (2).txt", "Informe.txt"] and (cp / "Contrato.txt").read_text("utf-8") == "mío", "guardar cada uno aparte sin pisar otros", done)
td.close()
print("Todo bien.")
