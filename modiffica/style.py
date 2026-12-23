import re
from PySide6.QtCore import QByteArray, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

THEMES = {
    "oscuro": dict(bg="#101314", panel="#191E20", side="#0B0D0E", text="#ECF0F0", dim="#98A4A6", line="#2B3336",
                   field="#13181A", hover="#242B2E", bad="#FF8A7A", good="#5FD39A"),
    "claro": dict(bg="#F1F3F3", panel="#FFFFFF", side="#E5E9E9", text="#161B1C", dim="#586568", line="#CFD7D8",
                  field="#FFFFFF", hover="#E9EEEE", bad="#B3301F", good="#16794A"),
}
# nombre (se traduce al enseñarlo), color, al pasar el ratón, texto encima
ACCENTS = {
    "mango": ('Mango', "#F0A53A", "#FFBA57", "#231500"), "turquesa": ('Turquesa', "#2EC4B6", "#4FDACD", "#00211E"),
    "azul": ('Azul', "#4C8DFF", "#6FA4FF", "#00102E"), "violeta": ('Violeta', "#A884FF", "#BDA1FF", "#180040"),
    "coral": ('Coral', "#FF7A66", "#FF9685", "#300700"),
}


def colors(theme, accent):
    c = dict(THEMES[theme] if theme in THEMES else THEMES["oscuro"])
    _n, c["accent"], c["accenth"], c["onaccent"] = ACCENTS.get(accent, ACCENTS["mango"])
    a, p = QColor(c["accent"]), QColor(c["panel"])
    c["sel"] = QColor(*(int(p_ + (a_ - p_) * .2) for a_, p_ in zip(a.getRgb()[:3], p.getRgb()[:3]))).name()
    return c


ICONS = {
    "abrir": '<path d="M3 7V5a1 1 0 0 1 1-1h5l2 2h8a1 1 0 0 1 1 1v2M3 7l2 12h14l2-10H5"/>',
    "guardar": '<path d="M5 4h11l3 3v13H5z"/><path d="M8 4v5h7V4M8 20v-6h8v6"/>',
    "cursor": '<path d="m5 4 13 7-6 1.5L9 19z"/>',
    "texto": '<path d="M4 7V5h12v2M10 5v14M8 19h4M16 13h6M19 10v6"/>',
    "cambiar": '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13 7 4 4"/>',
    "imagen": '<rect x="3" y="4" width="18" height="16" rx="2"/><circle cx="9" cy="10" r="2"/><path d="m21 16-5-5-9 9"/>',
    "girar_izq": '<path d="M4 4v5h5"/><path d="M5 9a8 8 0 1 1-1 5"/>',
    "girar_der": '<path d="M20 4v5h-5"/><path d="M19 9a8 8 0 1 0 1 5"/>',
    "borrar": '<path d="M5 7h14M10 7V4h4v3M7 7l1 13h8l1-13"/>',
    "deshacer": '<path d="M9 14 4 9l5-5"/><path d="M4 9h10a6 6 0 0 1 0 12h-3"/>',
    "rehacer": '<path d="m15 14 5-5-5-5"/><path d="M20 9H10a6 6 0 0 0 0 12h3"/>',
    "menos": '<path d="M5 12h14"/>', "mas": '<path d="M12 5v14M5 12h14"/>',
    "ancho": '<path d="M3 12h18M7 8l-4 4 4 4M17 8l4 4-4 4"/>',
    "ajustes": '<path d="M10.1 5.1 10.4 2.8 13.6 2.8 13.9 5.1 15.6 5.7 17.4 4.4 19.6 6.6 18.3 8.4 18.9 10.1 21.2 10.4 21.2 13.6 18.9 13.9 18.3 15.6 19.6 17.4 17.4 19.6 15.6 18.3 13.9 18.9 13.6 21.2 10.4 21.2 10.1 18.9 8.4 18.3 6.6 19.6 4.4 17.4 5.7 15.6 5.1 13.9 2.8 13.6 2.8 10.4 5.1 10.1 5.7 8.4 4.4 6.6 6.6 4.4 8.4 5.7z"/><circle cx="12" cy="12" r="3"/>',   # engranaje
    "pagina": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4"/>',
    "color": '<path d="M12 3s6 7 6 11a6 6 0 0 1-12 0c0-4 6-11 6-11"/>',
    "pestanas_izq": '<path d="m15 6-6 6 6 6"/>', "pestanas_der": '<path d="m9 6 6 6-6 6"/>',
    "cerrar": '<path d="m6 6 12 12M18 6 6 18"/>', "info": '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5M12 8v.01"/>',
    "sol": '<circle cx="12" cy="12" r="4"/><path d="M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M19 5l-2 2M7 17l-2 2"/>',
    "luna": '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4 8.5 8.5 0 1 0 20 14.5"/>',
    "izquierda": '<path d="M4 6h16M4 10h10M4 14h16M4 18h10"/>', "centro": '<path d="M4 6h16M7 10h10M4 14h16M7 18h10"/>',
    "imprimir": '<path d="M7 9V4h10v5"/><rect x="3" y="9" width="18" height="8" rx="1.5"/><path d="M7 14h10v6H7z"/>',
    "encabezado": '<path d="M6 3h12v18H6z"/><path d="M9 6.5h6M9 17.5h6" stroke-width="2.4"/><path d="M9 10.5h6M9 13.5h4" opacity=".5"/>',
    "marca": '<path d="M6 3h12v18H6z"/><path d="m9 16 6-8" stroke-width="2.4" opacity=".6"/>',
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "inicio": '<path d="M4 11 12 4l8 7"/><path d="M6 9.5V20h4.5v-5.5h3V20H18V9.5"/>',
    "reloj": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "estrella": '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.8L12 16.8l-5.2 2.8 1-5.8-4.3-4.1 5.9-.8z"/>',
    "carpeta": '<path d="M3 6a1 1 0 0 1 1-1h5l2 2h9a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1z"/>',
    "equipo": '<rect x="3" y="4" width="18" height="12" rx="1.5"/><path d="M8 20h8M12 16v4"/>',
    "combinar": '<path d="M5 3h7l3 3v8H5z"/><path d="M9 14v4h10V10l-3-3h-1"/>',
    "organizar": '<rect x="4" y="4" width="6.5" height="7" rx="1"/><rect x="13.5" y="4" width="6.5" height="7" rx="1"/><rect x="4" y="14" width="6.5" height="7" rx="1"/><path d="M14 17.5h6M17 14.5v6"/>',
    "derecha": '<path d="M4 6h16M10 10h10M4 14h16M10 18h10"/>', "subir": '<path d="M12 15V4M7 9l5-5 5 5M5 20h14"/>',
    # Menú del texto seleccionado
    "nota": '<path d="M4 5h16v11H10l-5 4v-4H4z"/><path d="M8 9h8M8 12h5"/>',
    "resaltar": '<path d="m14 4 6 6-7 7H9v-4z"/><path d="m9 17-3 3H3" /><path d="M13 21h8" stroke-width="3" opacity=".55"/>',
    "subrayar": '<path d="M7 4v6a5 5 0 0 0 10 0V4"/><path d="M5 20h14"/>',
    "tachar": '<path d="M16.5 7C15.6 5.4 14 4.5 12 4.5c-2.5 0-4.3 1.4-4.3 3.3 0 1.4.8 2.4 2.6 3"/><path d="M4 12h16"/>'
              '<path d="M14.5 13.5c1.3.6 2 1.6 2 2.8 0 1.9-1.9 3.2-4.4 3.2-2.1 0-3.7-.9-4.4-2.4"/>',
    "negrita": '<path d="M7 4h6a4 4 0 0 1 0 8H7z"/><path d="M7 12h7a4 4 0 0 1 0 8H7z"/>',
    "cursiva": '<path d="M10 4h8M6 20h8M14 4l-4 16"/>',
    "copiar": '<rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>',
    "vinetas": '<path d="M10 6h10M10 12h10M10 18h10"/><circle cx="5" cy="6" r="1.3"/><circle cx="5" cy="12" r="1.3"/><circle cx="5" cy="18" r="1.3"/>',
    "reemplazar": '<rect x="3" y="3" width="13" height="11" rx="2"/><path d="m3 12 4-4 5 5"/><path d="M19 9v10H9"/><path d="m12 16-3 3 3 3"/>',
    "buscar": '<circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5 5"/>',
    "herramientas": '<rect x="4" y="4" width="6" height="6" rx="1"/><rect x="14" y="4" width="6" height="6" rx="1"/>'
                    '<rect x="4" y="14" width="6" height="6" rx="1"/><rect x="14" y="14" width="6" height="6" rx="1"/>',
    "firma": '<path d="m15 4 5 5-9 9H6v-5z"/><path d="M3 21c2-2 3.5-2 4.5-.8s2.3 1.2 3.5 0 2.6-1.2 3.4 0 2 .8 3.6-.4"/>',
    "iniciales": '<path d="M4 18 7.5 6 11 18M5.2 14h4.6"/><path d="M14 6v12h3.5a3 3 0 0 0 0-6H14h3a3 3 0 0 0 0-6z"/>',
    "fecha": '<rect x="4" y="5" width="16" height="15" rx="2"/><path d="M4 10h16M8 3v4M16 3v4"/><path d="M8 14h3v3H8z"/>',
    "campos": '<rect x="3" y="5" width="18" height="5" rx="1"/><rect x="3" y="14" width="5" height="5" rx="1"/><path d="m4.5 16.5 1 1 2-2.5M11 16.5h9"/>',
    "si": '<path d="m5 12.5 4.5 4.5L19 7"/>', "no": '<path d="m6 6 12 12M18 6 6 18"/>',
    "punto": '<circle cx="12" cy="12" r="2.6" stroke-width="5.2"/>',
    "lapiz": '<path d="M4 20c3-1 4-4 6-7s4-7 7-8 3 2 1 5-6 6-6 9 3 2 5 1"/>',
    "rectangulo": '<rect x="4" y="6" width="16" height="12" rx="1"/>', "ovalo": '<ellipse cx="12" cy="12" rx="8.5" ry="6.5"/>',
    "linea": '<path d="M5 19 19 5"/>', "flecha": '<path d="M5 19 19 5M10 5h9v9"/>',
    "sello": '<path d="M9.5 11V8a2.5 2.5 0 1 1 5 0v3"/><path d="M4 14h16v3H4zM6 11h12v3H6zM4 20h16"/>',
    "medir": '<path d="M3 16 16 3l5 5L8 21z"/><path d="m7 12 2 2M10 9l1.5 1.5M13 6l2 2"/>',
    "goma": '<path d="M8 20 3.5 15.5a1.5 1.5 0 0 1 0-2.1L13 4l7 7-9 9z"/><path d="M8 20h12M8.5 8.5l7 7"/>',
}
# Marca propia de la familia TallerAdam (mismo fondo que Atrapa): la hoja modificada delante de la original,
# con la esquina doblada y un cursor de texto en naranja.
LOGO = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="15" fill="#12352F"/>'
        '<path d="M14 14h18l10 10v28H14z" fill="#2B5A52" transform="rotate(-12 32 34)"/>'
        '<path d="M22 13h18l10 10v30H22z" fill="#EEF2F0"/><path d="M40 13v10h10z" fill="#E9A23B"/>'
        '<path d="M28 30h15M28 37h8" stroke="#9AA9A5" stroke-width="3" stroke-linecap="round"/>'
        '<path d="M40 33v9M37.5 33h5M37.5 42h5" stroke="#E9A23B" stroke-width="2.4" stroke-linecap="round"/></svg>')
# Versión para tamaños pequeños (barra de título, barra de tareas): fondo más claro, hoja más grande y sin la hoja de atrás,
# para que se distinga sobre barras oscuras.
LOGO_SMALL = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="14" fill="#1F6B5C"/>'
              '<path d="M14 6h26l12 12v40H14z" fill="#FFFFFF"/><path d="M40 6v12h12z" fill="#F0A53A"/>'
              '<path d="M21 30h20M21 41h9" stroke="#7F918D" stroke-width="5" stroke-linecap="round"/>'
              '<path d="M40 34h8M44 34v15M40 49h8" stroke="#E9A23B" stroke-width="4.5" stroke-linecap="round"/></svg>')


def pix(svg, size):
    p = QPixmap(size, size)
    p.fill(Qt.transparent)
    q = QPainter(p)
    QSvgRenderer(QByteArray(svg.encode())).render(q)
    q.end()
    return p


def _svg(name, color):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
            f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</svg>')


_cache = {}


def icon(name, color="#EEF2F0", on=None):
    key = name, color, on
    if key not in _cache:
        i = QIcon(pix(_svg(name, color), 64))
        if on:
            i.addPixmap(pix(_svg(name, on), 64), QIcon.Normal, QIcon.On)
        _cache[key] = i
    return _cache[key]


def logo():
    i = QIcon()
    for s in (16, 20, 24, 32, 48, 64, 128, 256):
        i.addPixmap(pix(LOGO_SMALL if s <= 32 else LOGO, s))
    return i


SIZES = {"pequena": .93, "normal": 1.0, "grande": 1.15}     # tamaño de la letra de la interfaz


def qss(theme, accent, folder, size="normal"):
    c = colors(theme, accent)
    # Qt solo admite flechas y marcas desde archivo.
    folder.mkdir(parents=True, exist_ok=True)
    for name, color, path in (("abajo", c["dim"], "m6 9 6 6 6-6"), ("arriba", c["dim"], "m6 15 6-6 6 6"), ("marca", c["onaccent"], "m5 12 5 5 9-10")):
        f = folder / f"{name}-{theme}-{accent}.svg"
        f.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="2.8" '
                     f'stroke-linecap="round" stroke-linejoin="round"><path d="{path}"/></svg>', "utf-8")
        c[name] = f.as_posix()
    out = """
* { font-family: "Segoe UI Variable Text","Segoe UI","Noto Sans","DejaVu Sans"; font-size: 14px; color: %(text)s; }
QMainWindow, QDialog, QStackedWidget > QWidget, QScrollArea, #scroll { background: %(bg)s; border: none; }
QLabel { background: transparent; }
#prefpage { background: %(bg)s; }
#side { background: %(side)s; }
#side QPushButton { color: %(dim)s; background: transparent; border: 1px solid transparent; text-align: left; padding: 11px 12px; border-radius: 9px; font-weight: 600; }
#side QPushButton:hover { background: %(hover)s; color: %(text)s; }
#side QPushButton:checked { background: %(sel)s; color: %(text)s; }
#side QPushButton:focus { border-color: %(accent)s; }
#side QPushButton#update { background: %(accent)s; color: %(onaccent)s; }
#side QPushButton#update:hover { background: %(accenth)s; }
#side QPushButton[compact="true"] { text-align: center; padding: 11px 0; }
#brand { font-size: 21px; font-weight: 700; }
#urlbox { background: %(field)s; border: 1px solid %(line)s; border-radius: 10px; }
#urlbox QLineEdit { border: none; background: transparent; font-size: 16px; padding: 0; }
#go { background: %(accent)s; color: %(onaccent)s; border: none; border-radius: 10px; font-size: 16px; font-weight: 700; }
#go:hover { background: %(accenth)s; } #go:focus { border: 2px solid %(text)s; }
QToolButton { background: %(panel)s; border: 1px solid %(line)s; border-radius: 10px; padding: 5px 10px; font-size: 12px; font-weight: 600; }
QToolButton:hover, QToolButton:checked { background: %(hover)s; } QToolButton:focus { border-color: %(accent)s; }
QToolButton::menu-indicator, QPushButton::menu-indicator { image: none; }
#flat { border: none; background: transparent; }
#tab { background: transparent; border: none; border-bottom: 2px solid transparent; border-radius: 0; color: %(dim)s; padding: 9px 2px; margin-right: 18px; font-weight: 600; }
#tab:hover { color: %(text)s; } #tab:checked { color: %(text)s; border-bottom-color: %(accent)s; } #tab:focus { color: %(accent)s; }
#popup { background: %(panel)s; border: 1px solid %(line)s; border-radius: 14px; }
#textmenu { background: %(panel)s; border: 1px solid %(line)s; border-radius: 10px; }
#textmenu QToolButton { background: transparent; border: 1px solid transparent; border-radius: 7px; padding: 6px; font-size: 13px; font-weight: 400; }
#textmenu QToolButton[label="true"] { padding: 6px 10px; text-align: left; }
#textmenu QToolButton:hover { background: %(hover)s; } #textmenu QToolButton:focus { border-color: %(accent)s; }
#textmenu #sep { background: %(line)s; }
#tag { background: %(sel)s; border-radius: 5px; padding: 2px 8px; font-size: 12px; font-weight: 600; }
#setnav { background: transparent; border: 1px solid transparent; text-align: left; padding: 9px 12px; border-radius: 9px; color: %(dim)s; font-weight: 600; }
#setnav:hover { background: %(hover)s; } #setnav:checked { background: %(sel)s; color: %(text)s; } #setnav:focus { border-color: %(accent)s; }
#danger { color: %(bad)s; border: none; background: transparent; font-weight: 600; } #danger:hover { background: %(hover)s; }
#notice { background: %(sel)s; border-radius: 8px; }
#picked { background: %(sel)s; border-radius: 8px; }
QListView { background: transparent; border: none; outline: 0; }
#h1 { font-size: 24px; font-weight: 700; }
#h3 { font-weight: 600; }
#h2 { font-size: 16px; font-weight: 600; }
#dim { color: %(dim)s; } #bad { color: %(bad)s; } #good { color: %(good)s; }
#card { background: %(panel)s; border: 1px solid %(line)s; border-radius: 10px; }
QPushButton { background: %(panel)s; border: 1px solid %(line)s; border-radius: 7px; padding: 7px 14px; }
QPushButton:hover { background: %(hover)s; }
QPushButton:focus { border-color: %(accent)s; }
QPushButton:disabled { color: %(dim)s; }
QPushButton#main { background: %(accent)s; color: %(onaccent)s; border-color: %(accent)s; font-weight: 600; }
QPushButton#main:hover { background: %(accenth)s; }
QPushButton#main:disabled { background: %(line)s; border-color: %(line)s; color: %(dim)s; }
QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QDateTimeEdit, QDoubleSpinBox { background: %(field)s; border: 1px solid %(line)s; border-radius: 7px;
  padding: 6px 9px; selection-background-color: %(accent)s; selection-color: %(onaccent)s; }
QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus { border-color: %(accent)s; }
QComboBox::drop-down { border: none; width: 24px; }
QComboBox::down-arrow { image: url("%(abajo)s"); width: 13px; height: 13px; }
QDateTimeEdit::drop-down { border: none; width: 24px; } QDateTimeEdit::down-arrow { image: url("%(abajo)s"); width: 13px; height: 13px; }
QSpinBox::up-button, QSpinBox::down-button { border: none; background: transparent; width: 20px; }
QSpinBox::up-arrow { image: url("%(arriba)s"); width: 11px; height: 11px; } QSpinBox::down-arrow { image: url("%(abajo)s"); width: 11px; height: 11px; }
QCheckBox::indicator, QTreeWidget::indicator { width: 15px; height: 15px; border: 1px solid %(dim)s; border-radius: 4px; background: %(field)s; }
QCheckBox::indicator:checked, QTreeWidget::indicator:checked { background: %(accent)s; border-color: %(accent)s; image: url("%(marca)s"); }
QCheckBox::indicator:focus { border-color: %(accent)s; } QCheckBox:disabled { color: %(dim)s; }
QComboBox:disabled, QSpinBox:disabled { color: %(dim)s; background: %(bg)s; }
#thumb { background: %(hover)s; border-radius: 4px; }
QComboBox QAbstractItemView, QMenu { background: %(panel)s; border: 1px solid %(line)s; selection-background-color: %(sel)s; selection-color: %(text)s; }
QMenu::item { padding: 7px 22px; } QMenu::item:selected { background: %(sel)s; }
QTreeWidget { background: %(panel)s; border: 1px solid %(line)s; border-radius: 10px; alternate-background-color: %(panel)s; outline: 0; }
QTreeWidget::item { padding: 7px 4px; border-bottom: 1px solid %(line)s; }
QTreeWidget::item:selected { background: %(sel)s; color: %(text)s; }
QHeaderView::section { background: %(panel)s; color: %(dim)s; border: none; border-bottom: 1px solid %(line)s; padding: 7px 6px; }
QProgressBar { background: %(line)s; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; }
QProgressBar::chunk { background: %(accent)s; border-radius: 3px; }
QScrollBar:vertical { background: transparent; width: 10px; } QScrollBar::handle:vertical { background: %(line)s; border-radius: 5px; min-height: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; } QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QScrollBar:horizontal { background: transparent; height: 10px; } QScrollBar::handle:horizontal { background: %(line)s; border-radius: 5px; }
QSlider::groove:horizontal { height: 4px; background: %(line)s; border-radius: 2px; }
QSlider::handle:horizontal { background: %(accent)s; width: 14px; margin: -5px 0; border-radius: 7px; }
QSlider::sub-page:horizontal { background: %(accent)s; border-radius: 2px; }
QCheckBox { background: transparent; spacing: 8px; }
QRadioButton { background: transparent; spacing: 8px; }
QRadioButton::indicator { width: 14px; height: 14px; border: 1px solid %(dim)s; border-radius: 8px; background: %(field)s; }
QRadioButton::indicator:checked { border: 4px solid %(accent)s; width: 8px; height: 8px; background: %(onaccent)s; }
QRadioButton::indicator:focus { border-color: %(accent)s; }
QToolTip { background: %(panel)s; color: %(text)s; border: 1px solid %(line)s; }
#bar { background: %(panel)s; border-bottom: 1px solid %(line)s; }
#props { background: %(bg)s; border-bottom: 1px solid %(line)s; }
#bar QToolButton, #props QToolButton { background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 6px; }
#bar QToolButton:hover, #props QToolButton:hover { background: %(hover)s; }
#bar QToolButton:checked, #props QToolButton:checked { background: %(sel)s; border-color: %(accent)s; }
#bar QToolButton:disabled { background: transparent; }
#bar QToolButton::menu-button { border: none; width: 16px; }
#bar QToolButton::menu-arrow { image: url("%(abajo)s"); width: 10px; height: 10px; }
#bar QToolButton[label="true"] { padding: 6px 10px; font-size: 13px; }
#sep { background: %(line)s; }
#desk { background: %(side)s; border: none; }
#thumbs { background: %(bg)s; border: none; border-right: 1px solid %(line)s; }
#thumbs::item { color: %(dim)s; border-radius: 8px; padding: 6px; }
#thumbs::item:selected { background: %(sel)s; color: %(text)s; }
#thumbs::item:hover { background: %(hover)s; }
#pagebox { max-width: 46px; padding: 4px 6px; }
#welcome { background: %(bg)s; }
#preview { background: %(side)s; border: 1px solid %(line)s; border-radius: 8px; }
#editpanel { background: %(panel)s; border-left: 1px solid %(line)s; }
#panelhead { color: %(dim)s; font-size: 11px; font-weight: 700; padding: 6px 0 4px 2px; }
#editpanel QToolButton { background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 6px 8px; font-size: 13px; font-weight: 400; }
#editpanel QToolButton:hover { background: %(hover)s; }
#editpanel QToolButton:checked { background: %(sel)s; border-color: %(accent)s; }
#editpanel QToolButton:focus { border-color: %(accent)s; }
#editpanel QToolButton:disabled { color: %(dim)s; }
#rail { background: %(side)s; border-left: 1px solid %(line)s; }
#rail QToolButton { background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 6px; }
#rail QToolButton:hover { background: %(hover)s; } #rail QToolButton:checked { background: %(sel)s; border-color: %(accent)s; }
#top { background: %(side)s; border-bottom: 1px solid %(line)s; }
#top QToolButton { background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 5px 8px; font-size: 13px; }
#top QToolButton:hover { background: %(hover)s; }
#top QToolButton:checked { background: %(sel)s; }
#top QToolButton:focus { border-color: %(accent)s; }
#top QToolButton[label="true"] { padding: 5px 10px; }
#top QToolButton#create { border: 1px solid %(line)s; }
#doctabs { background: transparent; font-size: 13px; }
#doctabs::tab { color: %(dim)s; border: 1px solid transparent; border-radius: 8px; padding: 6px 4px 6px 8px; margin-right: 2px; }
#doctabs::tab:hover { background: %(hover)s; }
#doctabs[here="true"]::tab:selected { background: %(sel)s; color: %(text)s; }
#doctabs::tear { width: 0; image: none; border: none; }
#doctabs::scroller { width: 44px; }
#top #doctabs QToolButton#ScrollLeftButton, #top #doctabs QToolButton#ScrollRightButton { background: %(side)s; padding: 0; border-radius: 6px; }
#top #doctabs QToolButton#ScrollLeftButton:hover, #top #doctabs QToolButton#ScrollRightButton:hover { background: %(hover)s; }
#top QToolButton#tabclose { padding: 2px; border-radius: 6px; margin-right: 4px; }
#top QToolButton#main { background: %(accent)s; color: %(onaccent)s; }
#top QToolButton#main:hover { background: %(accenth)s; }
#homeside { background: %(side)s; border-right: 1px solid %(line)s; }
#homenav { background: transparent; border: 1px solid transparent; text-align: left; padding: 8px 12px; border-radius: 8px; }
#homenav:hover { background: %(hover)s; } #homenav:checked { background: %(sel)s; font-weight: 600; }
#homenav:focus { border-color: %(accent)s; }
#homegear { background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 6px; }
#homegear:hover { background: %(hover)s; } #homegear:focus { border-color: %(accent)s; }
#langpick { font-size: 16px; font-weight: 600; padding: 14px 10px; border-radius: 10px; }
#sidehead { font-weight: 700; padding: 4px 12px; }
#sidelink { background: transparent; border: 1px solid transparent; text-align: left; padding: 8px 12px; border-radius: 8px; color: %(accent)s; }
#sidelink:hover { background: %(hover)s; } #sidelink:focus { border-color: %(accent)s; }
#pad { background: #FFFFFF; color: #586568; border: 1px solid %(line)s; border-radius: 8px; }
#cswatch { border: 2px solid %(line)s; border-radius: 11px; padding: 0; }
#cswatch:checked { border-color: %(text)s; } #cswatch:focus { border-color: %(accent)s; }
#comments { background: %(field)s; border: 1px solid %(line)s; border-radius: 8px; }
#comments::item { padding: 6px; border-bottom: 1px solid %(line)s; } #comments::item:selected { background: %(sel)s; color: %(text)s; }
#stamptile { background: #FFFFFF; border: 2px solid %(line)s; border-radius: 8px; padding: 4px; }
#stamptile:hover { border-color: %(dim)s; } #stamptile:checked { border: 3px solid %(accent)s; background: #FFFFFF; }
#stamptile:focus { border-color: %(accent)s; }
#measure { font-size: 20px; font-weight: 700; padding: 6px 2px; }
#welcomebar { background: %(panel)s; border-bottom: 1px solid %(line)s; }
#hello { font-size: 15px; }
#barsearch, #toolsearch { padding-left: 4px; }
#toolsearch { padding-top: 8px; padding-bottom: 8px; font-size: 15px; }
#barclose { background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 6px; }
#barclose:hover { background: %(hover)s; } #barclose:focus { border-color: %(accent)s; }
#toolshead { background: %(panel)s; border-bottom: 1px solid %(line)s; }
#tooltile { background: transparent; border: 1px solid transparent; border-radius: 14px; padding: 0; }
#tooltile:hover { background: %(panel)s; border-color: %(line)s; } #tooltile:focus { border-color: %(accent)s; }
#tilego { border: 1px solid %(line)s; border-radius: 7px; padding: 5px 14px; font-size: 13px; background: %(panel)s; }
#tiletitle { font-size: 15px; font-weight: 600; }
#toolcard { background: %(panel)s; border: 1px solid %(line)s; border-radius: 12px; text-align: left; padding: 0; }
#toolcard:hover { background: %(hover)s; border-color: %(accent)s; } #toolcard:focus { border-color: %(accent)s; }
#files { border-radius: 10px; }
#files::item { padding: 6px 4px; }
#emptylist { background: %(panel)s; border: 2px dashed %(line)s; border-radius: 12px; padding: 30px; }
#combine { background: %(panel)s; border: 1px solid %(line)s; border-radius: 10px; padding: 4px; }
#combine::item { padding: 7px; border-radius: 6px; } #combine::item:selected { background: %(sel)s; color: %(text)s; }
#drop { border: 2px dashed %(line)s; border-radius: 16px; background: %(panel)s; }
#recent { background: transparent; border: 1px solid transparent; text-align: left; padding: 8px 12px; border-radius: 8px; }
#recent:hover { background: %(hover)s; } #recent:focus { border-color: %(accent)s; }
#editor { background: rgba(255,255,255,235); color: black; border: 1.5px dashed %(accent)s; border-radius: 0; padding: 0; selection-background-color: %(accent)s; }
#swatch { border: 1px solid %(line)s; border-radius: 6px; min-width: 22px; max-width: 22px; min-height: 22px; max-height: 22px; padding: 0; }
""" % c
    k = SIZES.get(size, 1.0)
    return out if k == 1.0 else re.sub(r"font-size: (\d+)px", lambda m: f"font-size: {round(int(m[1]) * k)}px", out)
