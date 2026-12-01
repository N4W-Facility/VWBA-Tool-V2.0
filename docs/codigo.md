# Código de cálculo

Los cálculos están en `app/core/`, sin dependencias de la interfaz. Reciben números, series y matrices `numpy`. La app lee [proyectos](proyecto.md) ya recortados; **crear cuencas desde la base de datos global todavía no está programado**.

La "A" de los métodos significa **Anexo** de la guía VWBA.

## Módulos y equivalencia con MATLAB

| Python (`app/core/`) | MATLAB | Qué hace |
|---|---|---|
| `methods/a01_curve_number.py` | `Method_A1.m` | Escorrentía por número de curva |
| `methods/a02_withdrawal.py` | `Method_A2.m` | Extracción y consumo (la app no la llama) |
| `methods/a13_nonpoint_source.py` | `Method_A13.m` | Contaminación difusa |
| `methods/a14_soil_carbon.py` | `Method_A14.m` | Carbono del suelo y retención de agua |
| `methods/a15_recharge.py` | `Method_A15.m` | Balance diario: recarga y agua en el suelo |
| `methods/zhang_et.py` | `ETP_Zhang.m` | Evapotranspiración anual |
| `spi.py` | `Index_SPI.m` | Índice de precipitación estandarizado (12 distribuciones) |
| `indicators/agricultural.py` | botones AP1–AP3 | Prácticas agrícolas |
| `indicators/demand.py` | botones WCN1–WCN5 | Gestión de la demanda |
| `indicators/infrastructure.py` | botones GGI1–GGI7 | Infraestructura verde y gris |
| `indicators/conservation.py` | botones CR, `Plot_TS_SWY.m` | Escorrentía evitada, recarga, agua en el suelo, `TS_SWY.csv` |
| `indicators/wash.py` | botones WASH | Los 2 indicadores WASH |
| `indicators/common.py` | — | Cálculos compartidos y factores de conversión |
| `parameters/` | `CN_*`, `BD_*`, `CO2e_*`, `CC_Avg`, `PWP_Avg`, `Smax_Avg`, `Ks_Avg` | Parámetros promedio de la cuenca ("Global Database") |
| `layers.py` | `ClipInfo.m` | Capas de CN, carbono y almacenamiento en dosel |
| `portfolio.py` | `Porfolio_AgriPrac`, `Porfolio_CR`, `Porfolio_CR_V2` | Portafolios espaciales |
| `basin_metrics.py` | `ClipInfo.m`, `filterLinesByPolygonCoverage.m` | Área, bosque, humedales, biodiversidad, población, ríos |
| `timeseries.py` | `Read_TS`, `Processing_TS_*` | Lectura y escritura de series, promedio sobre la cuenca |
| `plots.py` | `Plot_TS_SWY.m` | Figura `SPI.png` |
| `report/` | `CreateReport.m`, `App_4_Report` | Métricas TNC, reporte HTML y `Report.csv` |
| `numeric.py` | — | Redondeo, promedios y áreas como en MATLAB |
| `actions.py` | callbacks de `App_1_VWBA_Tools` | Lo que hace cada botón: *Database*, calcular, portafolio y reporte |
| `project.py`, `raster.py` | — | Carpeta del proyecto, `project.json` y GeoTIFF (con Pillow) |
| `settings.py` | — | Carpeta de la base de datos y último proyecto. `database_missing()` dice qué le falta a la base para crear cuencas (sin GDAL, rápido); sus listas siguen a `basin/database.py` (lo verifica `tests/test_basin.py`) |

La plantilla del reporte está en `config/report/`.

## Interfaz web (`app/web/`)

```
página (static/*.js) ──window.pywebview.api──► api.py ──► core/actions.py ──► cálculos
                                                 └──► assistant/ ──► Ollama (local)
```

| Archivo | Qué hace |
|---|---|
| `__init__.py` | Abre la ventana (WebView2), sin abrir puertos de red |
| `api.py` | Todo lo que la página puede pedir. Cada método público responde `{ok, data}` o `{ok, error}`; lo demás empieza por `_` |
| `static/app.js` | Pantallas |
| `static/componentes.js` | Utilidades, mapa (Leaflet, con mapas base) y gráficas |
| `static/vendor/leaflet/` | Leaflet 1.9.4 (licencia BSD-2), guardado en la app: no depende de un CDN |
| `static/asistente.js` | Panel del chat |

La página no calcula nada. Todo texto se inserta como texto (nunca como HTML). Las imágenes del mapa las prepara `core/maps.py` y los shapefiles los lee `core/vector.py`.

Las actividades salen de `config/blocks.json` (bloques, pestañas y textos de MATLAB) y de `config/texts/*.json` (campos y método), a través de `core/catalog.py`.

| Clave de un campo | Significado |
|---|---|
| `key` | Nombre del parámetro de la función de cálculo |
| `type` | `number` (por defecto), `series` (CSV) o `fractions` |
| `min`, `max` | Límites, tomados de MATLAB |
| `source` | Valor que se toma de la base, definido en `actions.py` |

## Asistente (`app/assistant/`)

| Archivo | Qué hace |
|---|---|
| `knowledge.py` | Texto fijo con el funcionamiento y los métodos, y frases que nombran una actividad |
| `agent.py` | Conversación: contexto, dos herramientas (leer actividad, calcular con aprobación), idioma y revisión de cifras |
| `ollama.py` | Cliente de la API local (`qwen3:4b` por defecto, 8192 de contexto, sin pasar por el proxy) |

El modelo no calcula: las cifras salen de la app. Si la respuesta trae un número que no está en los datos, se muestra un aviso. Si cambia un cálculo, actualizar las notas de `knowledge.py`.

## Interfaz clásica (retirada)

La versión con customtkinter (`app/ui/`) se retiró el 2026-12-01, cuando se aceptó la interfaz web. Queda en el historial de git (commit `a80c1d0` y anteriores).

Las correcciones respecto a MATLAB están en [estado.md](estado.md#errores-de-matlab-corregidos-en-python).

## Creación de cuencas (`app/core/basin/`)

| Archivo | Qué hace | MATLAB |
|---|---|---|
| `database.py` | Capas de la base y región de un punto | `AllocateRegion` |
| `delineate.py` | Ajuste al río y delimitación con pygeoprocessing | `snap2stream`, `drainagebasins` |
| `grid.py` | Mallas y lectura por bloques | `resample`, `crop` |
| `utm.py` | Malla UTM de 300 m para áreas y personas | `reproject2utm` |
| `build.py` | Capas, cifras y archivos del proyecto | `ClipInfo.m` |
| `series.py` | Series desde `P.mat` y `ETP.mat` | `Processing_TS_*.m` |
| `figure.py` | `Basin.png` | `PlotBasin` |
| `picker.py` | Países, relieve y ríos del mapa para elegir el punto | — |

Detalle, diferencias y rendimiento en [cuencas.md](cuencas.md). GDAL en Python: mantener una referencia al *dataset* mientras se usa una banda o capa.

## Convenciones

- Una capa es una matriz 2D con `NaN` fuera de la cuenca, en `float32` (MATLAB trabaja en precisión simple).
- Las fechas son `numpy.datetime64[D]`.
- Áreas de cuenca en m²; áreas de intervención en ha; series en mm.

## Ejemplo

```python
from app.core.timeseries import read_time_series
from app.core.indicators import conservation
from app.core import plots

p, et, cs = (read_time_series(f) for f in ("P.csv", "ETP.csv", "CS.csv"))
result = conservation.cr_seasonal_analysis(
    cs.dates, p.values, et.values, cs.values,
    cn_without=78.3, cn_with=66.1,
    max_storage=150, field_capacity=100, wilting_point=50, conductivity=20,
    basin_area_m2=8.5e7)

print(result.recharge_m3, result.soil_water_m3)
conservation.write_seasonal_csv("TS_SWY.csv", result)
plots.save_seasonal_figure("SPI.png", result)
```

## Pruebas contra MATLAB

`tests/matlab/generate_reference.m` ejecuta las funciones **originales** de `01-Matlab` (los archivos con errores corren como copias temporales corregidas, ver `use_corrections.m`) con datos sintéticos y guarda los resultados en `tests/data/matlab_reference.json`. Las pruebas de Python comparan contra ese archivo. Comandos en el [README](../README.md#pruebas).

| Comparado ejecutando MATLAB | Coincidencia |
|---|---|
| Anexos 1, 2, 13, 14, 15 y Zhang | Tolerancia relativa 1e-9 |
| SPI | Diferencia menor que 2·10⁻⁶ con \|SPI\| < 4; en la cola extrema hasta 5 %, con el mismo signo y clase |
| Proyecto real: portafolios | Píxel por píxel |
| Proyecto real: AP1, AP2 y CR | Diferencias de 0.001 % o menos |
| Indicadores de recarga y agua en el suelo | Tolerancia relativa 1e-8 |
| Portafolios (agrícola, conservación y V2) | Píxel por píxel |
| Parámetros promedio de la cuenca | Tolerancia relativa 2e-5 (MATLAB promedia en precisión simple) |
| Serie promedio de la cuenca, filtro de ríos | Igual |
| Reporte | Celdas del HTML y `Report.csv` idénticos |

Los indicadores que en MATLAB están escritos dentro de los botones (AP, WCN, GGI, WASH, CR) **no se pueden ejecutar fuera de la app**: se tradujeron leyendo su código y se prueban con valores calculados a mano (`tests/test_indicators.py`).

La referencia del proyecto real la genera `tests/matlab/generate_project_reference.m` sobre una copia temporal de `../Project_Dummy`; sin esa carpeta, esas pruebas se omiten.

## Lo que no está programado

- `Method_A5.m`: en MATLAB usa variables que no define y nadie la llama.
- `Smax.m`, `CalBulkDensity.m`, `HydraulicConductibity.m`, `PWA_Avg.m`, `Object_BF.m`: la herramienta MATLAB no las llama.
