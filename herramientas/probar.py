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
doc.update(o["id"], record=False, text="Cambiada con Modiffica €")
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
check("Cambiada con Modiffica €" in text, "el texto cambiado se guarda y se puede copiar",
      ascii(text) + " | fuentes: " + ascii([f for p in res for f in p.get_fonts()]))
check(len(res[0].get_images()) == 1, "la imagen se guarda")

w = ui.Window()
w.open_path(str(out), asked=True)
check(w.doc is not None and len(w.doc.pages) == 2, "abrir en la ventana")
print("Todo bien.")
