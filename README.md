# Volumetric Water Benefit Accounting & TNC Freshwater Metrics Estimation

Aplicación de escritorio para Windows que calcula **beneficios volumétricos de agua** (en m³/año) de actividades de conservación y gestión del agua. Es la versión en Python de una herramienta hecha en MATLAB para The Nature Conservancy / Nature for Water Facility.

## Qué hace

Se abre el proyecto de una cuenca, se entra a un bloque temático, se elige una pestaña, se revisan los datos y se pulsa **Calculate**. Un asistente con un modelo local responde sobre el proyecto.

| Pantalla | Contenido |
|---|---|
| Basin | Mapa con capas, datos de la cuenca y del proyecto |
| Agricultural practices | AP1 a AP3, con portafolio agrícola en el mapa |
| Demand management | WCN1 a WCN5 |
| Green and gray infrastructure | GGI1 a GGI7 |
| Land conservation and restoration | Escorrentía evitada; recarga y almacenamiento estacional, con portafolio de conservación |
| WASH | Volumen provisto y tratado |
| Summary | Los 20 indicadores y su estado; exportar CSV |
| Report | Indicadores y secciones a incluir; exportar HTML o PDF |
| Assistant | Chat con Ollama: explica, resume y, con aprobación, calcula |

Las fórmulas están en [docs/metodos.md](docs/metodos.md). La app también **delimita cuencas y crea proyectos** desde la base de datos ([docs/cuencas.md](docs/cuencas.md)).

> **Antes de usar resultados reales:** la app corrige varios errores de MATLAB, así que sus resultados difieren; quedan otros por decidir. Revisar [docs/estado.md](docs/estado.md).

## Carpetas

Esta carpeta (`02-Python/`) contiene la aplicación y es la única con git.

| Carpeta | Contenido |
|---|---|
| `app/` | Código: cálculos (`core/`), interfaz web (`web/`), asistente (`assistant/`) e interfaz clásica (`ui/`) |
| `config/` | Textos, parámetros y estilo |
| `docs/` | Estado del proyecto y métodos de cálculo |

Material del proyecto, junto a la aplicación y **sin versionar**:

| Carpeta | Contenido |
|---|---|
| `../01-Matlab/` | Herramienta original, referencia para la traducción |
| `../Screenshots/` | Capturas de la aplicación MATLAB |
| `../datos/` | Base de datos de la herramienta MATLAB ([descripción](docs/datos.md)) |

## Preparar un PC nuevo

La aplicación corre en Windows. Los comandos se escriben en una terminal **WSL (bash)** y usan los programas de Windows. Si el usuario de Windows no es `jonathan.nogales`, cambiarlo en las rutas.

Requisito: micromamba instalado en Windows.

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
MM=/mnt/c/Users/jonathan.nogales/AppData/Local/micromamba/micromamba.exe

# Crea el entorno "meta" con Python y las librerías (una sola vez)
"$MM" env create -y -f environment.yml
```

La ventana usa **Microsoft Edge WebView2** (incluido en Windows 11). El asistente necesita **Ollama** instalado y el modelo:

```bash
/mnt/c/Users/jonathan.nogales/AppData/Local/Programs/Ollama/ollama.exe pull qwen3:8b
```

Sin Ollama la app funciona igual; solo el asistente queda no disponible.

## Uso diario

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
PY=/mnt/c/Users/jonathan.nogales/micromamba/envs/meta/python.exe

"$PY" -X utf8 main.py                    # abrir la aplicación
```

En la aplicación:

1. **New basin project**: datos del proyecto y carpeta vacía; en el mapa, acercarse hasta ver los ríos, hacer clic donde termina la cuenca, **Delineate basin**, revisar el área y confirmar. O **Open project folder…** para abrir uno existente, también de MATLAB ([detalle](docs/proyecto.md)).
2. En *Agricultural practices* y *Land conservation*, elegir el área con el control o escribirla. El mapa muestra los píxeles sin guardar nada.
3. En cada pestaña, revisar los datos (los de la base llegan llenos; se pueden editar o recuperar con *⟳ Database*) y pulsar **Calculate**. Se guarda el portafolio y el resultado.
4. En **Report**, elegir qué incluir y pulsar **Export HTML** o **Export PDF**.

La carpeta de la base de datos, el modelo del asistente y el tema se cambian en **Settings**.

La interfaz anterior (customtkinter) se abre con `VWBA_UI=classic`, o sola si la ventana web no puede iniciar:

```bash
VWBA_UI=classic WSLENV=VWBA_UI "$PY" -X utf8 main.py
```

> La app **escribe en la carpeta del proyecto**. Para probar, trabajar sobre una copia:
> `cp -r ../Project_Dummy /mnt/c/Users/jonathan.nogales/Documents/Proyecto_prueba`

## Pruebas

Comparan los cálculos con los resultados de las funciones originales de MATLAB ([alcance](docs/codigo.md)).

```bash
"$PY" -B -X utf8 -m unittest discover -s tests -t .
```

Los resultados de referencia ya están en `tests/data/`. Para regenerarlos (requiere MATLAB):

```bash
M="/mnt/c/Program Files/MATLAB/R2024b/bin/matlab.exe"
"$M" -batch "run('tests/matlab/generate_reference.m')"
"$M" -batch "run('tests/matlab/generate_project_reference.m')"
```

### PyCharm

Abrir `C:\WSL\Meta_VWBA\02-Python` y, en *Settings → Python → Interpreter → Add Interpreter → Select existing*, elegir:

`C:\Users\jonathan.nogales\micromamba\envs\meta\python.exe`

## Generar el ejecutable

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
"$PY" -m PyInstaller --noconfirm meta.spec
```

El resultado queda en `dist/MetaVWBA.exe` (unos 216 MB).

**Limitación en este PC (2026-11-30):** el `.exe` se genera, pero Windows respondió *Acceso denegado* al intentar abrirlo. La causa probable es una política de seguridad del equipo (no confirmada). Consultarlo con el área de TI antes de distribuirlo.

## Cambiar la aplicación

| Quiero cambiar… | Archivo |
|---|---|
| Nombres de bloques y pestañas, subactividades, objetivos | `config/blocks.json` |
| Campos, límites, método, valores de la base | `config/texts/*.json` |
| Colores y estilo de la interfaz web | `app/web/static/estilos.css` (la clásica: `config/theme.json`) |
| Una fórmula | `app/core/` ([mapa](docs/codigo.md)) |
| Qué hace un botón | `app/core/actions.py` |
| La disposición de la pantalla | `app/web/static/` |
| Lo que sabe e instruye el asistente | `app/assistant/knowledge.py` y `agent.py` |

Para añadir una actividad: añadirla en el JSON de su vista y en `config/blocks.json`, registrarla en `_ACTIVITIES` de `actions.py` (la `key` de cada campo es el nombre del parámetro de la función), documentarla en `docs/metodos.md` y ejecutar las pruebas.

## Guardar cambios con git

El repositorio es local (todavía no hay copia en GitHub, así que **no sirve como respaldo** si falla el disco).

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
git status                      # ver qué cambió
git diff                        # ver el detalle
git add -A                      # preparar todos los cambios
git commit -m "Describe el cambio"
git log --oneline               # ver el historial
```

## Problemas frecuentes

| Síntoma | Solución |
|---|---|
| La app abre con la interfaz antigua | La ventana web no pudo iniciar: revisar `%LOCALAPPDATA%\\MetaVWBA\\app.log` y que `pywebview` esté instalado. |
| *Assistant unavailable* | Abrir Ollama y comprobar que el modelo elegido en *Settings* está instalado. |
| `ModuleNotFoundError: customtkinter` | Se está usando el Python de WSL. Usar `"$PY"`. |
| `No module named scipy`, `webview`, `osgeo`, `pygeoprocessing` o `h5py` | Actualizar el entorno: `"$MM" install -n meta -c conda-forge scipy matplotlib-base pywebview pygeoprocessing h5py`. |
| *Database not found* en rojo | En **Settings**, elegir la carpeta que contiene `CN.csv` y `FactorCO2Eq.csv`. |
| `"$PY": command not found` o ruta vacía | Volver a definir `PY=...` en esa terminal. |
