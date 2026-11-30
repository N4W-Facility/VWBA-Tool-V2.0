# Volumetric Water Benefit Accounting & TNC Freshwater Metrics Estimation

Aplicación de escritorio para Windows que calcula **beneficios volumétricos de agua** (en m³/año) de actividades de conservación y gestión del agua. Es la versión en Python de una herramienta hecha en MATLAB para The Nature Conservancy / Nature for Water Facility.

## Qué hace

Se abre el proyecto de una cuenca, se elige una pestaña y una actividad, se llenan los parámetros (a mano o desde los datos del proyecto) y se pulsa **Calculate**.

| Pestaña | Actividades |
|---|---|
| Agricultural Practices | AP1 a AP3, con portafolio agrícola |
| Demand Management | WCN1 a WCN5 |
| Green & Grey Infrastructure | GGI1 a GGI7 |
| Land Conservation & Restoration | Escorrentía evitada; recarga y almacenamiento estacional, con portafolio de conservación |
| WASH | Volumen provisto y tratado |
| Report | Reporte HTML y `Report.csv` con métricas de agua dulce, biodiversidad y carbono |

Las fórmulas están en [docs/metodos.md](docs/metodos.md). Las cuencas **todavía se crean con la herramienta MATLAB**.

> **Antes de usar resultados reales:** la app calcula igual que MATLAB, incluidos posibles errores aún sin corregir (el más importante, en el SPI). Revisar [docs/estado.md](docs/estado.md).

## Carpetas

Esta carpeta (`02-Python/`) contiene la aplicación y es la única con git.

| Carpeta | Contenido |
|---|---|
| `app/` | Código: cálculos (`core/`) e interfaz (`ui/`) |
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

## Uso diario

```bash
cd /mnt/c/WSL/Meta_VWBA/02-Python
PY=/mnt/c/Users/jonathan.nogales/micromamba/envs/meta/python.exe

"$PY" -X utf8 main.py                    # abrir la aplicación
```

En la aplicación:

1. **Open project…**: elegir la carpeta de un proyecto creado con la herramienta MATLAB ([detalle](docs/proyecto.md)).
2. En *Agricultural Practices* y *Land Conservation*, escribir el área y pulsar **Create portfolio**.
3. En cada actividad, llenar los campos a mano o con el botón **Database**, y pulsar **Calculate**. El resultado queda guardado en el proyecto.
4. En **Report**, elegir qué incluir y pulsar **Create report**.

Las actividades de demanda, infraestructura y WASH se pueden calcular sin proyecto escribiendo los valores; así no se guardan.

> Para probar sin modificar un proyecto, trabajar sobre una copia de su carpeta.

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
| Textos, campos, límites, botones *Database* | `config/texts/*.json` |
| Colores, fuentes, tamaños | `config/theme.json` |
| Una fórmula | `app/core/` ([mapa](docs/codigo.md)) |
| Qué hace un botón | `app/core/actions.py` |
| La disposición de la pantalla | `app/ui/` |

Para añadir una actividad: añadirla en el JSON de su pestaña, registrarla en `_ACTIVITIES` de `actions.py` (la `key` de cada campo es el nombre del parámetro de la función), documentarla en `docs/metodos.md` y ejecutar las pruebas.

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
| `ModuleNotFoundError: customtkinter` | Se está usando el Python de WSL. Usar `"$PY"`. |
| `No module named scipy` o `matplotlib` | Actualizar el entorno: `"$MM" install -n meta -c conda-forge scipy matplotlib-base`. |
| *Database not found* en rojo | Pulsar ese botón y elegir la carpeta que contiene `CN.csv` y `FactorCO2Eq.csv`. |
| `"$PY": command not found` o ruta vacía | Volver a definir `PY=...` en esa terminal. |
