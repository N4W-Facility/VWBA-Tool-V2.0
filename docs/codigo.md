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
| `indicators/infrastructure.py` | botones GGI1–GGI7 | Infraestructura verde y gris, con los métodos de los apéndices A-3, A-4, A-5, A-6 y A-12 y las correcciones de GGI5 y GGI7 |
| `indicators/conservation.py` | botones CR, `Plot_TS_SWY.m` | Escorrentía evitada, recarga, agua en el suelo, `TS_SWY.csv`; `Balance.csv` y su resumen (`balance_summary`) para el panel de balance hídrico |
| `indicators/wash.py` | botones WASH | Los 2 indicadores WASH: son las funciones de GGI3 y GGI2 (mismos apéndices y métodos) |
| `indicators/common.py` | — | Cálculos compartidos y factores de conversión |
| `parameters/` | `CN_*`, `BD_*`, `CO2e_*`, `CC_Avg`, `PWP_Avg`, `Smax_Avg`, `Ks_Avg` | Parámetros promedio de la cuenca ("Global Database") |
| `layers.py` | `ClipInfo.m` | Capas de CN, carbono y almacenamiento en dosel |
| `portfolio.py` | `Porfolio_AgriPrac`, `Porfolio_CR`, `Porfolio_CR_V2` | Portafolios espaciales |
| `basin_metrics.py` | `ClipInfo.m`, `filterLinesByPolygonCoverage.m` | Área, bosque, humedales, biodiversidad, población, ríos |
| `basin_profile.py` | — (nuevo, solo informativo) | Pantalla *Basin*: países y continente, coberturas hoy y *business as usual* (malla UTM de 300 m, como el área de bosque) y clima (medias de las capas `P` y `ETP`; gráfica mensual de las series) |
| `timeseries.py` | `Read_TS`, `Processing_TS_*` | Lectura y escritura de series, promedio sobre la cuenca. `check_series_file` revisa, más estricto que `Read_TS`, las series que elige el usuario |
| `plots.py` | `Plot_TS_SWY.m` | Figura `SPI.png` |
| `report/` | `CreateReport.m`, `App_4_Report` | Métricas TNC, reporte HTML y `Report.csv` |
| `numeric.py` | — | Redondeo y promedios como en MATLAB; área real de los píxeles (`cell_areas_m2`, elipsoide WGS84) y promedio ponderado (`nanmean(x, weights)`) |
| `actions.py` | callbacks de `App_1_VWBA_Tools` | Lo que hace cada botón: *Database*, calcular, portafolio y reporte |
| `project.py`, `raster.py` | — | Carpeta del proyecto, `project.json` y GeoTIFF (con Pillow). `raster.bounds` y `raster.cell_areas` (área real por fila); `Project.cell_areas(nombre)`; `Project._upgrade_area` recalcula el área de los proyectos guardados |
| `wqb.py` | — (nuevo: guía WQBA 2025) | Beneficios de calidad del agua, métodos D-1 a D-7: opciones según las tablas C-1/C-2 (`methods_for`, `indicators_for`), formulario de cada elección (`form`), validación (`parse`), fórmulas (`KINDS`) y totales por contaminante. Catálogo en `config/wqba.json` |
| `settings.py` | — | Carpeta de la base de datos y último proyecto. `database_missing()` dice qué le falta a la base para crear cuencas (sin GDAL, rápido); sus listas siguen a `basin/database.py` (lo verifica `tests/test_basin.py`) |

La plantilla del reporte está en `config/report/`.

`report/location.py` arma el mapa de ubicación del reporte (`04-Report/BasinMap.jpg`) con las teselas de *World Street Map* de Esri (estilo de mapa web; Google no se usa porque sus condiciones no permiten sus teselas en un documento sin clave de pago) que cubren la cuenca (como mucho 64, en paralelo), y dibuja encima la cuenca (el exterior oscurecido), los ríos, el punto de salida, la escala, el norte y la atribución. Se descarga al exportar el primer reporte y se reutiliza mientras `Basin.shp` no cambie. Sin internet devuelve `False` y el reporte usa el relieve sombreado `Basin.png` de `basin/figure.py`. La MATLAB no tenía mapa satelital. `create_report` además descarta los indicadores sin resultado aunque lleguen marcados. Las secciones siguen los marcos: sin VWBA o sin cuenca, `ReportData(include_vwba=False)` quita de la plantilla el bloque `<!VWBAStart>`…`<!VWBAEnd>`, no pide la base ni escribe `Report.csv`, y sin la carpeta `Report` de la base usa los logos de `static/img` y quita la imagen de encabezado (`<!HeaderStart>`…`<!HeaderEnd>`). Los beneficios de calidad elegidos (`quality_ids`) van en `<!WQBTable>`, con los totales de `wqb.totals`; el título (`00-TitleReport`) depende de lo incluido.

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
| `static/vendor/katex/` | KaTeX 0.19.1 (licencia MIT): dibuja las fórmulas LaTeX de la wiki sin internet. Solo `katex.min.js`, `katex.min.css` y las fuentes `.woff2` |
| `static/asistente.js` | Panel del chat |

La página no calcula nada. Todo texto se inserta como texto (nunca como HTML). Las imágenes del mapa las prepara `core/maps.py` y los shapefiles los lee `core/vector.py`.

Las actividades salen de `config/blocks.json` (bloques, pestañas y textos de MATLAB) y de `config/texts/*.json` (campos y método), a través de `core/catalog.py`.

| Clave de un campo | Significado |
|---|---|
| `key` | Nombre del parámetro de la función de cálculo |
| `type` | `number` (por defecto), `series` (CSV), `fractions` o `choice` (selector de método) |
| `options` | Opciones de un `choice`: `value` y `label`. Cada `label` es un título `###` de la sección *Equations* de la página de la wiki, cuyas ecuaciones muestra la tarjeta *Method* |
| `when` | `{clave del choice: [valores]}`: el campo solo se muestra, se revisa y se pasa con esas opciones (`actions.applicable_inputs`) |
| `optional` | Se puede dejar vacío; la función recibe `None` |
| `default` | Valor inicial; en un `choice`, la opción usada si el proyecto no la tiene guardada |
| `min`, `max` | Límites (incluidos), tomados de MATLAB o del apéndice |
| `min_exclusive` | El mínimo no se permite (por ejemplo, CN > 0) |
| `integer` | Solo números enteros (conteos) |
| `source` | Valor que se toma de la base, definido en `actions.py` |

Cada actividad puede tener `rules`: `[campo, "<=", otro campo, mensaje opcional]`. Por ejemplo, `["na", "<=", "nl"]` en AP3 y GGI6. Las aplican `actions.parse_inputs` y la página.

## Wiki (`core/wiki.py`, `config/wiki/`)

Páginas en inglés que explican cada método al usuario: flujo de cálculo, ecuaciones, de dónde sale cada parámetro, ejemplo resuelto, supuestos y referencias. Se abren desde el riel ("Wiki: methods and data") o desde la tarjeta del método de cada actividad.

**La wiki es la única fuente de la tarjeta *Method* de cada pestaña.** `wiki.method_card(página)` (API `method_card`) devuelve:

- la introducción (lo que va antes del primer `##`, sin el título);
- la sección `## Equations` hasta su primer `###`;
- un bloque por cada `###` de *Equations*, que es una opción del selector de método (el título debe ser igual a su `label` en `config/texts`);
- la sección `## Calculation flow`, que la tarjeta muestra plegada como *Calculation steps*.

Una página sin *Equations* (como `cr_seasonal`) nombra en `index.json` (`"card"`) las secciones que hacen de ecuaciones. `method.body` de `config/texts` queda solo para el asistente. `test_method_cards` verifica que cada actividad tenga introducción, ecuaciones y pasos, y que cada opción tenga su `###`; `test_layout.test_method_card` la dibuja en Edge y comprueba que siga al selector.

| Archivo | Qué hace |
|---|---|
| `config/wiki/index.json` | Lista de páginas: `id` (nombre del `.md`), `title`, `group` y, si explica una actividad, `activity`; si explica un método de calidad del agua, `method` (`D1`…`D7`) |
| `config/wiki/<id>.md` | Contenido en un markdown reducido |
| `core/wiki.py` | Lee el markdown y lo entrega como bloques; `api.wiki_page(id)` lo pasa a la página, que lo dibuja sin insertar HTML |

Bloques admitidos: títulos (`#`, `##`, `###`), párrafos, listas (`-` o `1.`), tablas, `> nota`, ` ```equation ` (fórmulas, ver abajo) y ` ```flow ` (pasos `Título :: texto` unidos con flechas). Dentro del texto: `**negrita**`, `` `código` ``, `$fórmula$` y enlaces `wiki:<id>`, `appendix:<actividad>` (el apéndice de la guía, URL tomada de `Info_html.csv`) o `http(s)`. Cualquier otra cosa lanza `WikiError`.

Las cifras de los ejemplos no se escriben a mano: `{{ap1.area_ha}}` se reemplaza con `wiki.examples()`, que las calcula con las mismas funciones de la app. Si cambia un cálculo, el ejemplo cambia solo; una cifra desconocida es un error. `tests/test_wiki.py` comprueba que todas las páginas se leen, que los enlaces existen y rehace a mano el ejemplo de AP1.

### Fórmulas

Se escriben en LaTeX y las dibuja KaTeX (`wikiMath` en `app.js`), con aspecto de libro:

- **Dentro del texto:** `$S = 25400/\mathrm{CN} - 254$`. Usar `/` y no `\frac`: una fracción apilada dentro de una línea de texto sale diminuta.
- **Bloque:** ` ```equation `, una ecuación por línea. Con varias líneas, o si hay `&`, se alinean (`aligned`): `&=` alinea los signos igual y `&& [\text{m}^3/\text{yr}]` pone las unidades en su columna. Las notas largas van en un párrafo debajo, no dentro del bloque.
- **Ejemplos resueltos:** cada cálculo en su propio bloque, con el resultado en `\mathbf{...}`. Las cifras `{{...}}` van con espacios dentro de llaves de LaTeX: `\frac{ {{ap1.cn_without}} }{2}`. La coma de miles (`1,000`) se dibuja sin espacio.
- **Convenciones:** nombres de varias letras en `\mathrm{VWB}`, palabras en `\text{...}`, subíndices descriptivos en `Q_{\text{with}}`, `\%` para el porcentaje. No usar los caracteres `× − · ² Σ ≤` dentro de una fórmula: escribir `\times`, `-`, `\cdot`, `^2`, `\sum`, `\le`.

Cada bloque de ecuación son dos cajas: `.wiki-equation` (fondo y borde, hijo de la grilla de la página) y `.wiki-equation-scroll` (desplazamiento horizontal si la fórmula no cabe). Si la caja de la grilla tuviera desplazamiento, la grilla le reservaría altura casi nula y el texto siguiente quedaría encima.

Pruebas: `test_formulas_are_latex` falla si queda una fórmula en texto plano, y `Rendering` abre todas las páginas en Edge sin ventana (`tests/web_bridge.py`) y falla si KaTeX no entiende una fórmula, si una ecuación queda más baja que su caja o si un bloque se monta sobre el siguiente. Si no hay Edge, se omite.

## Asistente (`app/assistant/`)

| Archivo | Qué hace |
|---|---|
| `knowledge.py` | Texto fijo (funcionamiento de la app y una línea por actividad), el método de cada actividad en palabras y las frases que nombran una actividad (ES/EN/PT) |
| `library.py` | Lee los documentos de `config/knowledge/`: uno entero si cabe, o las secciones que más se parecen a la pregunta |
| `agent.py` | Conversación: clasifica la pregunta, arma los datos, una llamada al modelo y revisión de cifras |
| `ollama.py` | Cliente de la API local (`qwen3:4b` por defecto, sin pasar por el proxy), parámetros del modelo y arranque del servidor (`start()`: busca `ollama.exe` en el `PATH` o en `%LOCALAPPDATA%\Programs\Ollama`; solo si el servidor es local) |

**El asistente solo responde: no calcula ni cambia el proyecto.** Para cada pregunta, la app (no el modelo) decide qué información lee el modelo, y el modelo redacta en una sola llamada, sin herramientas. Así se evita lo que peor hace un modelo pequeño: encadenar varias llamadas a herramientas.

| Paso | Qué hace | Dónde |
|---|---|---|
| 1. Clasificar | Actividades nombradas (hasta dos; si no hay, la pestaña abierta; si tampoco, las de la pregunta anterior) y tipo de pregunta: comparación, método o fuente, documentos de la base | `classify()` |
| 2. Reunir datos | Ficha del proyecto (siempre), método y datos de cada actividad, comparación de resultados ya calculada (si se compara o no hay actividad) y texto de referencia (apéndice de la actividad y documentos de la base, hasta ~10 000 caracteres) | `Assistant.gather()` |
| 3. Responder | Texto fijo primero (Ollama lo reutiliza de su caché) y los datos al final; responde en el idioma de la pregunta | `Assistant.answer_now()` |
| 4. Revisar cifras | Una cifra que no está en los datos, ni es la diferencia o el cociente de dos de ellas, provoca una reescritura; si sigue, se muestra un aviso | `unverified_figures()` |

El chat muestra qué leyó la app (*Read: project, ap1, A-1*). Las cifras derivadas que hagan falta (ranking, por hectárea, % del mayor, cambio sin/con proyecto) las calcula Python en `_AssistantHost.analysis`. Si cambia un cálculo, actualizar las notas de `knowledge.py`.

**Documentos de referencia** (`config/knowledge/`, en inglés, se pueden editar a mano):

| Carpeta | Contenido | Origen |
|---|---|---|
| `vwba/A-*.md` | Apéndices de la guía VWBA (un método cada uno) | `../References/Appendix A*.docx` |
| `tool/database.md` | Capas de la base, unidades y fuentes de datos | `../References/DataBase.xlsx`, hoja *DataBase* |
| `tool/landcover.md` | CN y almacenamiento en el dosel por cobertura | hoja *Params_LULC* |
| `tool/soil.md` | Contenido de saturación, Ks, densidad aparente y SOC por textura | hoja *Params_Soil* |
| `tool/parameters.md` | Cómo se eligieron los valores por defecto de los métodos | hoja *Params_Methods* |

Las secciones se separan por encabezados `##`/`###`. Un documento que cabe en el presupuesto va entero (así no importa que la pregunta esté en español y el documento en inglés); uno mayor se recorta a las secciones más parecidas a la pregunta y a los nombres de los campos de la actividad. Las figuras de los Word y del Excel no se convirtieron.

**Arranque de Ollama**: al abrir la ventana, `web.run()` llama a `Api._start_assistant()` en un hilo; si Ollama no responde, lo lanza sin ventana. Mientras tanto `status()` devuelve `starting` y la página repite la consulta cada 2 s; pasados 60 s (`START_WAIT`) informa que no respondió. Las pruebas (`StartOllama` en `tests/test_web.py`) usan un servidor simulado y nunca lanzan Ollama.

**Parámetros del modelo** (`ollama.py`): modo *thinking* activado (`VWBA_OLLAMA_THINK=0` lo apaga), `temperature 0.6`, `top_p 0.95`, `top_k 20`, `min_p 0` (los que recomienda Qwen3 para ese modo; una temperatura cercana a 0 lo hace repetirse), 12 288 de contexto y hasta 2500 tokens por respuesta (incluye el razonamiento).

**Batería de preguntas**: `tests/eval_assistant.py` hace las preguntas de `tests/data/assistant_questions.json` (métodos, interpretación, análisis, datos y trampas) al modelo real sobre una copia de `Project_Dummy`, cancela todo cálculo y escribe un informe con respuestas, herramientas usadas, tiempo y comprobaciones. No forma parte de las pruebas unitarias: necesita Ollama y tarda minutos.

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
| `series.py` | Series desde `P/Daily` y `ETP/Daily` (netCDF por año; `tools/build_climate.py`) | `Processing_TS_*.m` |
| `figure.py` | `Basin.png` | `PlotBasin` |
| `picker.py` | Países, relieve y ríos del mapa para elegir el punto | — |
| `wetlands.py` | Área de humedales: densidad de `Wetlands/` × área real, en la malla de la capa; actualiza proyectos guardados | `ClipInfo.m` (con otra capa) |

`tools/build_wetlands.py` genera la capa `Wetlands/` de la base desde GLWD v2 ([datos.md](datos.md)).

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

## Calidad del agua (WQBA)

- `config/wqba.json`: contaminantes, indicadores, métodos (con sus contaminantes de la tabla C-1), actividades (tabla C-2), formas de cada método (`variants`: tipo de fórmula, indicadores, campos y `wiki`) y campos. En las etiquetas, `{a}`/`{b}` son las dos condiciones («without project», «at the inlet»…), y `{conc}`, `{load}`, `{area_load}` y `{q}` dependen del contaminante.
- Las ecuaciones no están en el JSON: están en la página de la wiki del método (`config/wiki/wqb_d1.md`…`wqb_d7.md`, con `"method"` en `index.json`). `wiki` de cada forma es el título `###` de *Equations* con sus ecuaciones; sin `wiki`, la página tiene una sola forma. El editor las muestra con `method_card`, como las pestañas VWBA. `test_wiki.test_water_quality_method_cards` verifica que cada método tenga página y cada forma sus ecuaciones; los ejemplos resueltos los calcula `wiki._wqb_examples` con `wqb.calculate` (`WQB_EXAMPLES`).
- Cada `variant` tiene un `kind` que es una función de `wqb.KINDS`. `tests/test_wqb.py` verifica que los campos que lee cada fórmula estén en la forma, y que todas las combinaciones den un formulario sin marcadores.
- `Api`: `create_project` (proyecto sin cuenca), `set_frameworks`, `wqb_choices` (opciones que quedan y formulario; si queda una sola opción la toma), `wqb_preview` (calcula sin guardar), `wqb_save` y `wqb_delete`. El estado lleva `frameworks`, `has_basin`, `wqb` y `wqb_totals`. Las pantallas volumétricas (`activity`, `calculate`, `map_data`, `report`…) piden la cuenca (`_require_basin`).
- Página: `static/calidad.js` (lista, editor en 5 pasos y tablas del resumen). La barra lateral numera los pasos según los marcos del proyecto (`app.js`, `railSteps`).

## Lo que no está programado

- `Method_A5.m`: en MATLAB usa variables que no define y nadie la llama.
- `Smax.m`, `CalBulkDensity.m`, `HydraulicConductibity.m`, `PWA_Avg.m`, `Object_BF.m`: la herramienta MATLAB no las llama.
