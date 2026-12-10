# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Proyecto

Homologación a Python (`pywebview`, `numpy`, `scipy`, `matplotlib`) de una app MATLAB AppDesigner: *Volumetric Water Benefit Accounting & TNC Freshwater Metrics Estimation* (The Nature Conservancy / Nature for Water Facility; autor MATLAB: Jonathan Nogales Pimentel).

**Objetivo:** traducir a Python la herramienta ya existente en `../01-Matlab/`.

- Los **métodos de cálculo no se cambian**: Python debe reproducir los de MATLAB. Si MATLAB parece tener un error, se documenta en `docs/estado.md` y se consulta antes de corregirlo.
- Lo **operativo** sí se puede mejorar (rendimiento, flujo de trabajo, manejo de datos, interfaz), siempre sin alterar los resultados.

Esta carpeta (`02-Python/`) es la aplicación y la raíz del repositorio git: todo lo de la app va aquí. Las carpetas vecinas son material del proyecto y no se versionan:

- `../01-Matlab/`: original, solo referencia. `FUNCTIONS/TopoToolbox/` es código de terceros: no leerlo.
- `../Screenshots/`: capturas de la app MATLAB.
- `../datos/DATABASE/`: base de datos de la herramienta MATLAB (~30 GB), descrita en `docs/datos.md`. No modificarla.

## Documentación

Escrita en español, clara y entendible. Al cambiar algo, actualizar en el mismo trabajo el documento que corresponda:

- `README.md`: instalación, uso, compilación y problemas frecuentes.
- `docs/metodos.md`: fórmulas y parámetros de cada sub-actividad.
- `docs/estado.md`: avance, pendientes y errores conocidos.
- `docs/datos.md`: base de datos, formatos y cómo la usa MATLAB.
- `docs/codigo.md`: módulos, equivalencia con MATLAB y alcance de las pruebas.
- `docs/proyecto.md`: carpeta de proyecto y `project.json`.
- `docs/cuencas.md`: delimitación, recorte, verificación contra MATLAB y rendimiento.
- `docs/interfaz.md`: diseño de la interfaz web nueva, asistente y maqueta (`docs/maqueta/`).

## Entorno

**La app es para Windows.** Claude Code se usa desde WSL: los comandos se escriben en bash, pero la app se ejecuta, valida y compila con los programas de Windows. El repositorio está en GitHub (`origin`: `N4W-Facility/VWBA-Tool-V2.0`, rama `main`); `.gitattributes` desactiva la conversión de finales de línea.

Desde esta carpeta:

```bash
MM=/mnt/c/Users/jonathan.nogales/AppData/Local/micromamba/micromamba.exe
PY=/mnt/c/Users/jonathan.nogales/micromamba/envs/meta/python.exe

"$MM" env create -y -f environment.yml    # una sola vez por PC
"$PY" -X utf8 main.py                     # abrir la app
```

Compilar (PyInstaller se instala aparte: `"$MM" install -y -n meta -c conda-forge pyinstaller`):

```bash
"$PY" -m PyInstaller --noconfirm meta.spec    # genera dist/MetaVWBA.exe
```

## Pruebas y lint

```bash
"$PY" -B -X utf8 -m unittest discover -s tests -t .                      # todas
"$PY" -B -X utf8 -m unittest tests.test_project.SampleProject            # un grupo
"$PY" -B -X utf8 -m unittest tests.test_web                              # interfaz web y asistente (sin ventana ni modelo)

# Regenerar las referencias ejecutando las funciones originales de MATLAB
M="/mnt/c/Program Files/MATLAB/R2024b/bin/matlab.exe"
"$M" -batch "run('tests/matlab/generate_reference.m')"            # datos sintéticos
"$M" -batch "run('tests/matlab/generate_project_reference.m')"    # copia de ../Project_Dummy

ruff check app tests main.py    # ruff de WSL
```

- `app/__init__.py` añade `Library\bin` del entorno al `PATH`: sin eso, `python.exe` sin activar se cierra (código 127) al hacer álgebra lineal. Todo script debe importar `app` antes que `numpy`.
- Las pruebas de proyecto trabajan sobre una copia temporal; no abrir `../Project_Dummy` desde pruebas (la app escribe en el proyecto).

## Arquitectura

Flujo: página (`app/web/static/`) → `app/web/api.py` → `app/core/actions.py` → módulos de cálculo y `project.py`. El asistente (`app/assistant/`) usa Ollama y pide a `api.py` los datos y cálculos. Detalle en `docs/codigo.md`.

- **La página no calcula** y no inserta HTML; solo los métodos públicos de `Api` son accesibles desde ella (lo privado empieza por `_`).
- **UI dirigida por datos:** `config/blocks.json` (bloques y pestañas de MATLAB) + `config/texts/*.json` (campos y método), leídos por `core/catalog.py`.
- `app/core/` no depende de la UI. Resultados en m³, como en MATLAB.
- `methods/`, `indicators/`, `parameters/`, `portfolio.py`, `spi.py` y `report/` reproducen MATLAB. Los posibles errores de MATLAB se reproducen y se listan en `docs/estado.md`; no corregirlos sin confirmación. Las correcciones aprobadas se listan allí y se replican en `tests/matlab/use_corrections.m`, para que las referencias de MATLAB las incluyan.
- Las capas del proyecto se leen con Pillow; `Project.raster()` recupera el píxel real de los recortes de MATLAB.
- Los estilos de la interfaz están en `static/estilos.css`. La interfaz clásica (customtkinter) se retiró; queda en el historial de git.
- El asistente describe los métodos con `assistant/knowledge.py`: actualizarlo si cambia un cálculo.
- `core/basin/` crea proyectos desde la base (GDAL, pygeoprocessing). Trabaja por bloques: no cargar capas regionales completas. Mantener vivo el *dataset* de GDAL mientras se usan sus bandas. `tests/test_basin.py` compara con `Project_Dummy`.

### Contratos entre archivos

- **Nueva actividad:** entrada en el JSON de su vista y en `config/blocks.json` + registro en `_ACTIVITIES` de `actions.py`. La `key` de cada campo es el nombre del parámetro de la función; `indicators` debe usar claves de `indicators.INDICATORS`. `tests/test_project.py` y `tests/test_web.py` verifican estas correspondencias.
- **Nuevo valor de la base:** `source` en el JSON + función en `_SOURCES` de `actions.py`.
- Errores para el usuario: lanzar `actions.ActionError` con un mensaje claro.

### Rutas y empaquetado

La entrega es el código con `install.bat` + `installer/` (lanzador con micromamba, Ollama y `qwen3:4b`; sin actualizaciones automáticas). Los `.bat` llevan CRLF. Ver README, *Instalar*.

Los recursos de la app se resuelven con `app/core/paths.py` (`BASE`, `CONFIG_DIR`, `load_json`), que contempla `sys._MEIPASS` y fuerza UTF-8. Una carpeta nueva de recursos debe añadirse a `datas` en `meta.spec` (`config` y `app/web/static` ya están).

## Referencia MATLAB

Las fórmulas están en `../01-Matlab/FUNCTIONS/Method_A*.m` y en los callbacks de `CODES/App_1_VWBA_Tools.mlapp`. El `.mlapp` es un ZIP con el código en `matlab/document.xml`:

```bash
python3 -m zipfile -e ../01-Matlab/CODES/App_1_VWBA_Tools.mlapp /tmp/App_1    # código en /tmp/App_1/matlab/document.xml
```

Antes de dar por equivalente un método, compararlo con su callback: no todos coinciden (ver `docs/estado.md`).
