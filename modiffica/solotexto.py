"""«Convertir a solo texto»: elegir uno o varios archivos, ver el texto que queda (y retocarlo) y copiarlo o guardarlo.
Lo que saca el texto de cada archivo está en leer.py; aquí solo está la ventana."""
import os
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QDialog, QFileDialog, QInputDialog, QLineEdit, QListWidget,
                               QListWidgetItem, QMessageBox, QPlainTextEdit, QSplitter, QVBoxLayout, QWidget)
from . import core, leer, style
from .exportar import Cancelado
from .idioma import tr, trf
from .piezas import button, fmt_size, label, row


def why_text(why):
    return {
        "imagen": tr('Es una imagen: no lleva letras que se puedan copiar, solo la foto de ellas.'),
        "escaneado": tr('Este PDF está hecho de fotos (escaneado): no lleva letras que se puedan copiar.'),
        "antiguo": tr('Es un archivo de Office antiguo (.doc, .xls, .ppt) o tiene contraseña. Ábrelo en su programa, guárdalo como .docx, .xlsx o .pptx sin contraseña y vuelve a añadirlo.'),
        "clave": tr('Tiene contraseña. Quítala y vuelve a añadirlo.'),
        "vacio": tr('No tiene texto.'),
        "abrir": tr('No se puede abrir: ya no existe, no tienes permiso o lo está usando otro programa.'),
    }.get(why, tr('No se puede leer: está dañado o no es un archivo con texto.'))


class Entry:
    """Un archivo de la lista. `texts` guarda lo sacado con y sin quitar relleno (y lo que se retoque a mano)."""

    def __init__(self, name, path=None, data=None):
        self.name, self.path, self.data = name, path, data          # `data`: el PDF abierto, con sus cambios sin guardar
        self.texts, self.photos, self.error, self.password = {}, 0, None, None
        try:
            self.size = len(data) if data is not None else os.path.getsize(path)
        except OSError:
            self.size = 0

    def read(self, clean, progress=None):
        if clean in self.texts:
            return
        self.error = None
        try:
            data = self.data if self.data is not None else Path(self.path).read_bytes()
            ext = Path(self.name).suffix.lower().lstrip(".")
            self.texts[clean], self.photos = leer.extract(data, ext, clean, progress, self.password)
        except leer.NoSePuede as e:
            self.error = e.why
        except OSError:
            self.error = "abrir"


def free_name(folder, stem):
    """«Contrato.txt», o «Contrato (2).txt» si ya hay uno: nunca se pisa un archivo sin preguntar."""
    k, path = 1, Path(folder) / f"{stem}.txt"
    while path.exists():
        k += 1
        path = Path(folder) / f"{stem} ({k}).txt"
    return str(path)


class TextDialog(QDialog):
    def __init__(self, win):
        super().__init__(win)
        self.win = win
        self.shown = None                                    # el archivo cuyo texto se ve
        self.setWindowTitle(tr('Convertir a solo texto'))
        self.setAcceptDrops(True)
        self.resize(860, 600)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 22, 24, 20)
        v.setSpacing(10)
        v.addWidget(label(tr('Convertir a solo texto'), "h1"))
        v.addWidget(label(tr('Saca solo el texto de un PDF, Word, PowerPoint, Excel, página web, correo o libro, sin imágenes ni formato. Tus archivos no cambian.'), "dim", True))
        side = QWidget()
        sv = QVBoxLayout(side)
        sv.setContentsMargins(0, 0, 0, 0)
        self.list = QListWidget()
        self.list.setObjectName("combine")
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.currentItemChanged.connect(lambda *_: self.show_text())
        sv.addWidget(self.list, 1)
        self.b_remove = button(tr('Quitar'), self.remove)
        sv.addLayout(row(button(tr('Añadir archivos…'), self.pick), self.b_remove, None))
        main = QWidget()
        mv = QVBoxLayout(main)
        mv.setContentsMargins(0, 0, 0, 0)
        self.text = QPlainTextEdit()
        self.text.setAccessibleName(tr('Texto'))
        self.text.textChanged.connect(self.edited)
        mv.addWidget(self.text, 1)
        self.info = label("", "dim", True)
        mv.addWidget(self.info)
        split = QSplitter(Qt.Horizontal)
        split.setChildrenCollapsible(False)
        split.setHandleWidth(14)
        split.addWidget(side)
        split.addWidget(main)
        split.setStretchFactor(1, 1)
        split.setSizes([270, 560])
        v.addWidget(split, 1)
        self.clean = QCheckBox(tr('Quitar el relleno: encabezados y pies repetidos, números de página, adornos y huecos'))
        self.clean.setChecked(True)
        self.clean.toggled.connect(self.convert)
        v.addWidget(self.clean)
        self.merge = QCheckBox(tr('Guardar todo junto en un solo archivo'))
        self.merge.setChecked(True)
        v.addWidget(self.merge)
        self.b_copy = button(tr('Copiar el texto'), self.copy)
        self.ok = button(tr('Guardar como texto…'), self.save, True)
        v.addLayout(row(self.b_copy, None, button(tr('Cerrar'), self.reject), self.ok))
        self.show_text()

    # ---------- lista ----------
    def entries(self):
        return [self.list.item(i).data(Qt.UserRole) for i in range(self.list.count())]

    def ready(self):
        """Los archivos de los que ha salido texto."""
        return [e for e in self.entries() if e.texts.get(self.clean.isChecked(), "").strip()]

    def pick(self):
        kinds = tr('Archivos con texto') + " (" + " ".join("*." + e for e in leer.EXTENSIONS) + ");;" + tr('Todos los archivos') + " (*)"
        paths, _f = QFileDialog.getOpenFileNames(self, tr('Añadir archivos'), self.win.s.folder(), kinds)
        if paths:
            self.win.s.put("carpeta", str(Path(paths[-1]).parent))
            self.add([Entry(Path(p).name, os.path.abspath(p)) for p in paths])

    def add(self, entries):
        have = {e.path for e in self.entries() if e.path}
        for e in entries:
            if e.path and e.path in have:
                continue
            it = QListWidgetItem(e.name)
            it.setData(Qt.UserRole, e)
            it.setToolTip(e.path or e.name)
            self.list.addItem(it)
        self.convert()
        if self.list.count() and self.list.currentRow() < 0:
            self.list.setCurrentRow(0)

    def remove(self):
        for it in self.list.selectedItems():
            self.list.takeItem(self.list.row(it))
        self.show_text()

    def convert(self, *_):
        """Saca el texto de los archivos que falten."""
        clean, items = self.clean.isChecked(), [self.list.item(i) for i in range(self.list.count())]
        for it in items:
            e = it.data(Qt.UserRole)
            if e.error:                                      # ya se intentó: no se vuelve a preguntar la contraseña cada vez
                continue
            while clean not in e.texts:
                bar = self.win.progress(trf('Sacando el texto de «{0}»…', e.name), self)
                QApplication.setOverrideCursor(Qt.WaitCursor)
                try:
                    e.read(clean, bar)
                except Cancelado:                            # los que faltan se quitan de la lista
                    for rest in items[items.index(it):]:
                        if clean not in rest.data(Qt.UserRole).texts:
                            self.list.takeItem(self.list.row(rest))
                    items = []
                finally:
                    QApplication.restoreOverrideCursor()
                    bar.close()
                if not items or e.error != "clave" or not self.ask_password(e):
                    break
            if not items:
                break
            it.setIcon(style.icon("cerrar" if e.error else "pagina", self.win.colors["bad" if e.error else "dim"]))
        self.show_text()

    def ask_password(self, e):
        """Solo los PDF se abren con contraseña. Al cancelar, el archivo se queda en la lista con su aviso."""
        if e.path is None or not e.name.lower().endswith(".pdf"):
            return False
        text = tr('Contraseña incorrecta. Inténtalo otra vez:') if e.password else trf('«{0}» está protegido. Escribe su contraseña:', e.name)
        e.password, ok = QInputDialog.getText(self, core.APP, text, QLineEdit.Password)
        return ok and bool(e.password)

    # ---------- texto ----------
    def show_text(self):
        it = self.list.currentItem()
        e = self.shown = it.data(Qt.UserRole) if it else None
        text = e.texts.get(self.clean.isChecked()) if e else None
        self.text.setPlaceholderText("" if e else tr('Aquí verás el texto. Añade archivos o arrástralos a esta ventana.'))
        self.text.blockSignals(True)
        self.text.setPlainText(text or "")
        self.text.blockSignals(False)
        self.text.setReadOnly(text is None)
        self.update_info()

    def edited(self):
        if self.shown and not self.text.isReadOnly():
            self.shown.texts[self.clean.isChecked()] = self.text.toPlainText()
            self.update_info()

    def update_info(self):
        e, info = self.shown, ""
        text = e.texts.get(self.clean.isChecked()) if e else None
        if text is not None:
            info = trf('De {0} a {1} · {2} palabras. Puedes retocar el texto antes de guardarlo.', fmt_size(e.size),
                       fmt_size(len(text.encode("utf-8", "replace"))), len(text.split()))
            if e.photos:
                info += "\n" + trf('Ojo: {0} páginas son solo una foto y lo que pone en ellas no sale.', e.photos)
        elif e and e.error:
            info = why_text(e.error)
        self.info.setText(info)
        self.update_buttons()

    def update_buttons(self):
        ready = len(self.ready())
        self.ok.setEnabled(ready > 0)
        self.b_copy.setEnabled(ready > 0)
        self.b_remove.setEnabled(self.list.count() > 0)
        self.merge.setVisible(ready > 1)

    def joined(self, entries):
        clean = self.clean.isChecked()
        if len(entries) == 1:
            return entries[0].texts[clean].strip("\n") + "\n"
        return "\n\n".join(f"===== {e.name} =====\n\n" + e.texts[clean].strip("\n") for e in entries) + "\n"

    def copy(self):
        """Copia todo (si hay varios archivos, uno detrás de otro)."""
        QApplication.clipboard().setText(self.joined(self.ready()))
        self.info.setText(tr('Texto copiado: ya puedes pegarlo donde quieras.'))

    # ---------- guardar ----------
    def save(self):
        entries = self.ready()
        first = entries[0]
        folder = str(Path(first.path).parent) if first.path else self.win.s.folder()
        if self.win.s["carpeta_fija"] and os.path.isdir(self.win.s["carpeta_fija"]):
            folder = self.win.s["carpeta_fija"]
        if len(entries) > 1 and not self.merge.isChecked():
            path = QFileDialog.getExistingDirectory(self, tr('Elige la carpeta donde guardar los textos'), folder)
        else:
            stem = Path(first.name).stem if len(entries) == 1 else tr('Textos')
            path, _f = QFileDialog.getSaveFileName(self, tr('Guardar como texto…'), free_name(folder, stem), tr('Texto') + " (*.txt)")
            if path and not path.lower().endswith(".txt"):
                path += ".txt"
        if not path:
            return
        try:
            done = self.save_to(path)
        except OSError as e:
            QMessageBox.warning(self, core.APP, tr('No se pudo guardar: el archivo está abierto en otro programa o no tienes permiso.') + f"\n\n{e}")
            return
        self.accept()
        self.win.exported(tr('Convertir a solo texto'), done,
                          trf('Guardado: {0}', Path(done[0]).name) if len(done) == 1 else trf('{0} textos guardados en {1}', len(done), path))

    def save_to(self, path):
        """Guarda sin preguntar nada: en el archivo `path`, o uno por documento si `path` es una carpeta."""
        entries, done = self.ready(), []
        if os.path.isdir(path):
            for e in entries:
                out = free_name(path, Path(e.name).stem)
                Path(out).write_text(self.joined([e]), "utf-8", "replace")
                done.append(out)
        else:
            Path(path).write_text(self.joined(entries), "utf-8", "replace")
            done.append(path)
        return done

    # ---------- arrastrar ----------
    def dragEnterEvent(self, e):
        if any(u.isLocalFile() for u in e.mimeData().urls()):
            e.acceptProposedAction()

    def dropEvent(self, e):
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        e.acceptProposedAction()
        self.add([Entry(Path(p).name, os.path.abspath(p)) for p in paths if os.path.isfile(p)])
