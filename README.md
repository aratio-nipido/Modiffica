# Modiffica

Editor de PDF gratuito para Windows 10/11, de la familia **TallerAdam** (como [Atrapa](https://github.com/aratio-nipido/Atrapa)).

**Versión 1.5: editar, rellenar y firmar.** Abre un PDF y:

- añade texto donde quieras (fuente, tamaño, color, negrita, cursiva, alineación);
- cambia los textos que ya trae el PDF, también las listas con viñetas (Intro añade otra línea a la lista);
- elige texto del PDF con el ratón para resaltarlo, subrayarlo, tacharlo, comentarlo, ponerlo en negrita o cursiva, copiarlo o editarlo;
- inserta imágenes, muévelas y cámbiales el tamaño, y reemplaza o mueve las que ya trae el PDF;
- rellena formularios y firma, añade comentarios, dibujos y sellos, y mide distancias y áreas;
- exporta a Word, texto o imágenes;
- gira, borra y reordena páginas;
- pon encabezado y pie de página (con número de página, total y fecha) y marcas de agua;
- deshaz/rehaz, guarda e imprime;
- se actualiza solo (se puede quitar en Preferencias).

Antes de abrir nada, la pantalla de inicio (al estilo de Acrobat) muestra los PDF recientes, los destacados
y los de Mis documentos, Escritorio, Descargas o las carpetas que añadas. Desde ahí, el **Menú** y **+ Crear**
permiten crear un PDF a partir de imágenes o en blanco y combinar varios PDF en uno.

En **Menú → Preferencias** (Ctrl+K) puedes personalizarlo: idioma, qué hacer al abrir, carpeta para abrir y guardar,
tema (claro, oscuro o como Windows), color, tamaño de la letra, zoom al abrir, miniaturas y panel Editar, cómo empieza
el texto nuevo, guardar una copia del original y, en **Actualizar**, buscar e instalar la versión nueva.

Más adelante: combinar, firmar y escanear.

## Instalar

Descarga `Instalar-Modiffica.exe` de la última versión en [Releases](https://github.com/aratio-nipido/Modiffica/releases).
Se instala solo para tu usuario (no pide permisos de administrador) y se actualiza sola.

## Privacidad

Modiffica no envía tus PDF ni nada sobre ti. Solo se conecta a GitHub para buscar versiones nuevas (se puede quitar en
Preferencias) y, **solo si aceptas**, para contar este equipo de forma anónima.
Si algo falla, propone enviarle el error a Adam: **solo se envía si pulsas «Enviar a Adam»**.

La primera vez que se abre, pregunta si quieres contarlo. Si dices que sí, descarga un
[archivo mínimo](https://github.com/aratio-nipido/Modiffica/releases/tag/recuento) una vez al empezar y otro una vez al mes; GitHub suma esas descargas y
Adam solo ve el total. No hay ningún identificador. Como en cualquier conexión, GitHub recibe tu dirección IP y la trata según
[su política](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement); Adam no la recibe.
Puedes cambiarlo cuando quieras en **Preferencias → Actualizar**.

El informe de un error enseña antes el texto exacto: la versión de Modiffica y de Windows, el mensaje del error, en qué parte del programa
ha pasado y lo que tú quieras escribir. No lleva tu nombre, tus PDF ni los nombres de tus archivos. Llega a un buzón privado de Adam en Google
Apps Script ([política de Google](https://policies.google.com/privacy)), donde Adam lo borra al arreglar el fallo. También se quita en Preferencias.
Si das tu opinión en **Preferencias → Actualizar**, llega al mismo buzón solo lo que elijas y escribas, con la versión de Modiffica.

## Para desarrolladores

```
pip install PySide6-Essentials==6.12.1
pip install --no-deps pymupdf==2.3
python Modiffica.pyw
```

- `modiffica/` es el código (Python + PySide6). `documento.py` guarda el PDF y sus cambios; `lienzo.py` es la zona de las páginas; `ui.py` la ventana; `inicio.py` la pantalla de inicio, el Menú y Combinar; `panel.py` el panel «Editar» de la derecha; `preferencias.py` la ventana de Preferencias; `encabezado.py` y `marca.py` sus ventanas.
- `instalador/` y `.github/workflows/compilar.yml` crean el instalador en GitHub Actions (Windows).
- `herramientas/probar.py` prueba lo esencial (abrir, editar, guardar) sin abrir ventanas; GitHub Actions lo pasa antes de crear el instalador.
- `herramientas/hacer_paquete.py` crea `Modiffica-actualizacion.zip` (actualización pequeña, solo código).

## Licencia

[AGPL-3.0](LICENSE). Modiffica usa [PyMuPDF](https://github.com/pymupdf/PyMuPDF) (AGPL-3.0) y Qt/PySide6 (LGPL-3.0).
