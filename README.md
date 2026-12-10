# Volumetric Water Benefit Accounting & TNC Freshwater Metrics Estimation

Aplicación de escritorio para Windows que calcula **beneficios volumétricos de agua** (en m³/año) y **beneficios de calidad del agua** (cargas de contaminantes y reducciones de concentración o temperatura) de actividades de conservación y gestión del agua. La parte volumétrica es la versión en Python de una herramienta hecha en MATLAB para The Nature Conservancy / Nature for Water Facility; la de calidad sigue la guía *Water Quality Benefit Accounting* (WRI, 2025).

Cada proyecto elige qué contabiliza: VWBA, WQBA o ambos. Un proyecto solo de calidad no necesita la base de datos ni una cuenca.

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
| Water quality | Beneficios de calidad (métodos D-1 a D-7): el usuario elige actividad, contaminante, indicador y método, y escribe los valores |
| Summary | Los 20 indicadores y su estado, y los beneficios de calidad; exportar CSV |
| Report | Indicadores, beneficios de calidad y secciones a incluir; exportar HTML o PDF |
| Assistant | Chat con Ollama: explica, resume, compara e interpreta los métodos y resultados del proyecto; no calcula |

Las fórmulas están en [docs/metodos.md](docs/metodos.md). La app también **delimita cuencas y crea proyectos** desde la base de datos ([docs/cuencas.md](docs/cuencas.md)).

> **Antes de usar resultados reales:** la app corrige varios errores de MATLAB, así que sus resultados difieren; quedan otros por decidir. Revisar [docs/estado.md](docs/estado.md).

## Instalar (usuarios)

No hace falta Python ni permisos de administrador. Se necesita internet la primera vez (unos 4 GB).

1. Descargar el código: en GitHub, **Code → Download ZIP** (o la carpeta entregada).
2. Descomprimirlo (*clic derecho → Extraer todo*).
3. Doble clic en **`install.bat`**.

El instalador copia la app a `%LOCALAPPDATA%\MetaVWBA\app`, crea los accesos directos *Volumetric Water Benefit Accounting* (Escritorio y Menú Inicio) y la registra en *Aplicaciones instaladas*. Luego la abre. La primera apertura tarda varios minutos, porque:

| Paso | Qué hace | Dónde |
|---|---|---|
| 1 | Descarga micromamba (un `.exe` suelto) | `%LOCALAPPDATA%\MetaVWBA\micromamba.exe` |
| 2 | Crea el entorno de Python de `environment.yml` | `%LOCALAPPDATA%\MetaVWBA\mamba` |
| 3 | Instala Ollama si falta y descarga el modelo del asistente `qwen3:4b` (2.5 GB) | Ollama: `%LOCALAPPDATA%\Programs\Ollama` |
| 4 | Abre la app sin consola | |

Las siguientes aperturas solo comprueban cada paso. Si Ollama o el modelo no se pueden instalar, la app abre igual y solo el asistente queda no disponible.

- **No hay actualizaciones automáticas.** Para instalar una versión nueva del código, repetir los pasos 1–3: reemplaza la app y conserva los ajustes. Si cambió `environment.yml`, el entorno se recrea solo.
- **Desinstalar:** desde *Aplicaciones instaladas* (o `%LOCALAPPDATA%\MetaVWBA\app\uninstall.bat`). Pregunta si borrar también los ajustes; no toca las carpetas de proyecto ni Ollama.
- La base de datos global (~30 GB) no viene con la app. **Es obligatoria para crear proyectos**: al abrir la app, la pantalla de inicio pide su carpeta (*Choose database folder…*) y *New basin project* queda bloqueado hasta conectarla. También se cambia en **Settings**.
- Archivos del instalador: `install.bat` y `installer/` (lanzador, desinstalador e icono). Son `.bat` con finales de línea CRLF: editarlos sin cambiar eso.

## Carpetas

Esta carpeta (`02-Python/`) contiene la aplicación y es la única con git.

| Carpeta | Contenido |
|---|---|
| `app/` | Código: cálculos (`core/`), interfaz web (`web/`), y asistente (`assistant/`) |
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

Requisito: micromamba instalado en Windows. (Para solo usar la app, ver [Instalar](#instalar-usuarios).)

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
MM=/mnt/c/Users/jonathan.nogales/AppData/Local/micromamba/micromamba.exe

# Crea el entorno "meta" con Python y las librerías (una sola vez)
"$MM" env create -y -f environment.yml
```

La ventana usa **Microsoft Edge WebView2** (incluido en Windows 11). El asistente necesita **Ollama** instalado y el modelo:

```bash
/mnt/c/Users/jonathan.nogales/AppData/Local/Programs/Ollama/ollama.exe pull qwen3:4b
```

Al abrirse, la app comprueba si Ollama responde y, si no, lo arranca en segundo plano (`ollama app.exe` o `ollama serve`, sin ventana); el indicador muestra *Starting assistant…* hasta que responde (máximo 60 s). Ollama sigue abierto al cerrar la app. Sin Ollama la app funciona igual; solo el asistente queda no disponible. Los mapas base (satélite, topográfico, calles) se descargan de Esri y necesitan internet; sin conexión se usa el relieve de la base de datos.

## Uso diario

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
PY=/mnt/c/Users/jonathan.nogales/micromamba/envs/meta/python.exe

"$PY" -X utf8 main.py                    # abrir la aplicación
```

Desde Windows, doble clic en **`probar_app.bat`**: abre la app desde esta carpeta de código (sin instalar), con la consola visible para ver errores. Usa el entorno `meta` de desarrollo o, si no existe, el de la app instalada.

En la aplicación:

1. **New basin project**: datos del proyecto y carpeta vacía; en el mapa, acercarse hasta ver los ríos, hacer clic donde termina la cuenca, **Delineate basin**, revisar el área y confirmar. O **Open project folder…** para abrir uno existente, también de MATLAB ([detalle](docs/proyecto.md)).
2. En *Agricultural practices* y *Land conservation*, elegir el área con el control o escribirla. El mapa muestra los píxeles sin guardar nada.
3. En cada pestaña, revisar los datos (los de la base llegan llenos; se pueden editar o recuperar con *⟳ Database*) y pulsar **Calculate**. Se guarda el portafolio y el resultado.
4. En **Report**, elegir qué incluir y pulsar **Export HTML** o **Export PDF**.

La carpeta de la base de datos, el modelo del asistente y el tema se cambian en **Settings**.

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

PyInstaller no está en `environment.yml` (los usuarios no lo necesitan y sus rutas superan el límite de 260 caracteres de Windows al instalar). Instalarlo aparte, una vez:

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
"$MM" install -y -n meta -c conda-forge pyinstaller
"$PY" -m PyInstaller --noconfirm meta.spec
```

El resultado queda en `dist/MetaVWBA.exe` (unos 216 MB).

**Limitación en este PC (2026-11-30):** el `.exe` se genera, pero Windows respondió *Acceso denegado* al intentar abrirlo. La causa probable es una política de seguridad del equipo (no confirmada). Consultarlo con el área de TI antes de distribuirlo.

## Cambiar la aplicación

| Quiero cambiar… | Archivo |
|---|---|
| Nombres de bloques y pestañas, subactividades, objetivos | `config/blocks.json` |
| Campos, límites, método, valores de la base | `config/texts/*.json` |
| Colores y estilo de la interfaz web | `app/web/static/estilos.css` |
| Una fórmula | `app/core/` ([mapa](docs/codigo.md)) |
| Qué hace un botón | `app/core/actions.py` |
| La disposición de la pantalla | `app/web/static/` |
| Lo que sabe e instruye el asistente | `app/assistant/knowledge.py` y `agent.py` |
| Los documentos que consulta el asistente (apéndices, base, parámetros) | `config/knowledge/*/*.md` |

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
| Mensaje *The application window could not be opened* | La ventana no pudo iniciar: revisar `%LOCALAPPDATA%\\MetaVWBA\\app.log`, que `pywebview` esté instalado y que Windows tenga *Microsoft Edge WebView2 Runtime*. |
| *Assistant unavailable* | Pasar el ratón sobre el indicador para ver el motivo. *Not installed*: instalar Ollama (o abrir la app con su acceso directo, que lo instala). *Did not answer*: abrir Ollama a mano y reiniciar la app. *Model … not installed*: descargarlo (`ollama pull qwen3:4b`) o elegir otro en *Settings*. |
| `ModuleNotFoundError` (`webview`, `numpy`…) | Se está usando el Python de WSL. Usar `"$PY"`. |
| `No module named scipy`, `webview`, `osgeo`, `pygeoprocessing` o `h5py` | Actualizar el entorno: `"$MM" install -n meta -c conda-forge scipy matplotlib-base pywebview pygeoprocessing h5py`. |
| El mapa tarda unos segundos la primera vez en una región | Normal: prepara un índice de los ríos de esa región en `%LOCALAPPDATA%\MetaVWBA\cache\rivers` (una vez por PC). Se puede borrar esa carpeta sin riesgo; se rehace sola. |
| *Database not found* o *incomplete* en rojo | Pulsar el aviso (lleva al inicio) y elegir la carpeta `DATABASE`. Si falta algo, el mensaje dice qué (por ejemplo `DEM/`); la lista completa está en `BASIN_FILES` y `BASIN_FOLDERS` de `app/core/settings.py`. |
| `"$PY": command not found` o ruta vacía | Volver a definir `PY=...` en esa terminal. |
