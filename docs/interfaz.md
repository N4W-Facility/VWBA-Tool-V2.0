# Interfaz nueva (web) y asistente

La app reemplazará por completo a la herramienta MATLAB: empieza en la delimitación de la cuenca y termina en el reporte.

## Decisiones

| Tema | Decisión |
|---|---|
| Interfaz | Web (HTML, CSS, JavaScript) en una ventana nativa con `pywebview`. Es la única interfaz (la clásica con `customtkinter` se retiró) |
| Cálculos | Volumétricos: los de MATLAB (anexos A, guía VWBA 2019). Calidad del agua: métodos D-1 a D-7 de la guía WQBA (WRI, 2025), con valores que escribe el usuario |
| Asistente | Obligatorio. Modelo local con Ollama. Las cifras siempre salen de la app |
| Equipos | Colegas con un PC igual (GPU NVIDIA de 8 GB, 64 GB de RAM) |
| Año contable | Solo es un dato del reporte |
| Reporte | Se reutiliza `config/report/Template_Report.html`. La plantilla no tiene organización ni año: hay que añadirlos |
| Logos | TNC y Nature for Water al pie de la barra lateral, sobre fondo blanco en ambos temas. Archivos en `app/web/static/img/` (originales en `../logos/`) |
| Idioma | Interfaz en inglés (por confirmar); el asistente responde en español, inglés o portugués según la pregunta |

## Flujo

```
Inicio  →  Nuevo proyecto (datos → punto de salida y cuenca → guardar y recortar la base)
        →  Cuenca
        →  Indicadores, por bloque temático (como en MATLAB)
        →  Resumen  →  Reporte (solo configuración y exportación)
           Asistente: panel plegable en todas las pantallas
```

- **Mapa (Leaflet):** selector *Base map* en cada mapa. Por defecto **Satellite (Esri)**; también satélite con etiquetas, topográfico, calles y gris claro (todos de Esri: gratis con atribución y sin clave) y **Relief (offline)**, el relieve de la base de datos. La elección se recuerda en el equipo.
  - Sin internet (o si el proxy bloquea a Esri), el mapa pasa solo a *Relief (offline)* y lo avisa.
  - No se usan: Google (sus términos exigen una clave de pago), los servidores de OpenStreetMap (rechazan páginas abiertas desde un archivo, sin *Referer*) ni CARTO (ahora pide clave; sus teselas salen con «API KEY REQUIRED»).
  - Las imágenes de la app (capas, portafolios, relieve) están en latitud/longitud; antes de dibujarlas se reproyectan fila por fila a Web Mercator (`warp` en `componentes.js`), para que los píxeles caigan exactos sobre el mapa base.
  - El mapa se reencuadra al cambiar de tamaño hasta que el usuario lo mueve; *⤢* vuelve a encuadrar la cuenca.
- **Proyectos recientes:** el inicio lista hasta 10, del más reciente al más antiguo (`recent_projects` en `settings.json`, `RECENT_MAX` en `core/settings.py`). Al abrir uno pasa primero y no se repite (las rutas se comparan sin distinguir mayúsculas ni la barra final). No se muestran las carpetas que ya no existen. La configuración de versiones anteriores, que solo guardaba `last_project`, se convierte sola en el primer elemento de la lista.
- **Base de datos obligatoria:** el inicio muestra la tarjeta *Global database* (conectada / incompleta / sin conectar). Sin una base completa, *New basin project* queda bloqueado; abrir un proyecto existente sí se puede. *Choose…* rechaza una carpeta incompleta y dice qué le falta. El aviso del panel lleva al inicio.
- **Tarjeta del proyecto** arriba del panel, separada de los pasos: el proyecto reúne cuenca, indicadores y resultados. Muestra nombre, región y año, con *Change…* (crear o abrir otro) e *Info…* (editar los datos del proyecto); sin proyecto, *Create or open…*.
- **Panel lateral en pasos** (desde el 2026-12-10 dependen de los marcos del proyecto: ver *Calidad del agua (WQBA)* al final). Con VWBA, en orden: ① *Basin* (mapa y datos de la cuenca), ② *Indicators* (los cinco bloques, con su avance) y ③ *Results* (*Summary* y *Report*). Cada paso muestra si está hecho (✓), en curso o bloqueado, y qué falta: los pasos necesitan un proyecto abierto y los resultados al menos un indicador calculado.
- **Cuenca:** mapa a la izquierda y, a la derecha, tres pestañas que cambian la capa del mapa (`core/basin_profile.py`, endpoint `basin_profile`, en caché hasta reabrir el proyecto):
  - *Overview* (capa: coberturas hoy): *Basin area*, *Forest area*, *River length*, *Lakes and wetlands area* (capa `Lakes`), *Population* y *Location*, más el avance de los indicadores.
    - *Location* muestra países y continente, por ejemplo «China · Asia». Al pasar el ratón aparece la zona de la base (`AS_2`).
    - En `Countries.shp`, el campo `Code` se repite en zonas disputadas (China, Jammu-Kashmir y Macao tienen el 34). Cada código toma el nombre de su polígono más grande.
  - *Land cover*: *Today* / *Business as usual* / *Change* (la capa del mapa sigue al escenario elegido). Las hectáreas se cuentan en la malla UTM de 300 m del área de bosque, así que el bosque coincide con *Forest area*. Los porcentajes se calculan sobre la suma de las coberturas, que puede ser menor que el área de la cuenca (esa área se calcula en grados, como en MATLAB).
  - *Climate* (capa: precipitación): la precipitación y la evapotranspiración potencial medias anuales son la media de las capas `P` y `ETP` en la cuenca. El índice de aridez es la precipitación dividida por la evapotranspiración potencial, con las clases de UNEP. La gráfica mensual (barras de precipitación, línea de evapotranspiración) sale de las series diarias `P.csv` y `ETP.csv`, solo años completos. La base no trae temperatura.
  - La tarjeta *Project* (autor, organización, carpeta) se quitó: repetía la tarjeta del proyecto de la barra lateral.
  - Maqueta de esta pantalla: `docs/maqueta/cuenca/index.html`.
- *Edit project info* cambia nombre, autor y descripción; *Edit basin* vuelve a delimitar la cuenca del mismo proyecto:
  - Si el punto se mueve más de 5 km para llegar a un río, aparece un aviso destacado (pasa en el mar o lejos de ríos de la base).
  - La delimitación es un **borrador**: se dibuja sobre la cuenca guardada (punteada), con las dos áreas, y se puede repetir con otros puntos. *Discard and close* vuelve sin cambiar nada.
  - **Save and clip database** pide confirmación ("Overwrite the basin?"), recorta la base y reemplaza `01-Basins` … `04-Report` y `project.json`. Se borran los indicadores calculados, los portafolios y los valores ingresados, porque dependen de la cuenca; se conserva la información del proyecto.
  - Al volver a *Edit basin* aparece la cuenca guardada (`01-Basins/Basin.shp`). Otra cuenca en otra carpeta es un proyecto nuevo (*Change project… → New basin project*).
- **Series de tiempo** (precipitación, evapotranspiración y almacenamiento en dosel): *Choose CSV…* abre el explorador, como el botón de MATLAB. El archivo debe tener el formato de las series del recorte (`02-Biophysic/P.csv`); si no, se rechaza con el motivo y no se carga (`timeseries.check_series_file`):
  - una fila de encabezado y luego 4 columnas: año, mes, día y valor;
  - valores numéricos y ≥ 0, sin celdas vacías;
  - fechas válidas, un día por fila, consecutivas y en orden (sin repetidos ni faltantes).
  - El archivo aceptado se copia a `02-Biophysic/User/` (si ya está dentro del proyecto, se usa tal cual), para que el proyecto siga funcionando si se mueve. Bajo el campo se ve el periodo y el número de días.
  - El almacenamiento en dosel *⟳ Database* se calcula con la precipitación del formulario (no siempre con `P.csv`), para que las tres series del análisis estacional tengan las mismas fechas. Al elegir otra precipitación se actualiza solo, salvo que el usuario haya cambiado ese campo.
- **Validación de los campos:** cada campo numérico muestra su error al escribir y al abrir el formulario (rango, mínimo exclusivo como CN > 0, enteros). Las reglas entre campos de la actividad (`rules`, por ejemplo `NA ≤ NL`) se muestran sobre el botón. *Calculate* queda desactivado mientras haya un error, y Python vuelve a revisar todo al calcular.
- **Balance hídrico de ambos escenarios (pestaña CR – Recharge and seasonal storage, 2026-12-09):** debajo de las gráficas de SPI y recarga. Tabla con las medias anuales (mm/año) de lluvia, intercepción, escorrentía, ET real, recarga, cambio de agua en el suelo y cierre, sin y con proyecto, su diferencia y la diferencia en m³/año; debajo, el estado del suelo (agua media, agua disponible, días sobre capacidad de campo y con estrés). Botones *Whole year / Dry days only* y gráfica mensual de la variable elegida con los meses secos sombreados. Sale de `Balance.csv` (`Api._balance` → `conservation.balance_summary`; componente `balancePanel` en `componentes.js`).
- **Bloques temáticos:** *Agricultural practices*, *Demand management*, *Green and gray infrastructure*, *Land conservation and restoration* y *WASH*. Cada uno tiene las pestañas, descripciones, subactividades y objetivos de la app MATLAB. Cada pestaña muestra datos, botón de cálculo, resultado y método.
  - En agricultura y conservación, el área del portafolio está arriba del bloque y los píxeles cambian en el mapa al moverla. Cada actividad se recalcula por separado y queda marcada como desactualizada si cambia el área. Conservación conserva el campo *Conservation (%)*.
    - Al mover el área se vuelve a armar el portafolio con su priorización completa (`actions.build_portfolio`). Ese portafolio se guarda en memoria y no se escribe en el proyecto hasta calcular.
    - Los valores de la base que dependen del portafolio (`actions.PORTFOLIO_SOURCES`: número de curva con prácticas, número de curva con conservación y CO2e con prácticas) usan el portafolio del mapa, por medio de `actions.PreviewProject`. Se actualizan solos al soltar la barra, salvo que el usuario los haya editado. *⟳ Database* también envía el área.
- **Resumen:** los 20 indicadores agrupados por bloque, con su estado; al elegir uno se abre su pestaña.
- **Reporte:** no se muestra dentro de la app. Tiene las mismas opciones que la ventana de MATLAB (`App_4_Report`): indicadores a incluir, métricas de TNC (consumo por persona, cuatro métricas y volumen propio), biodiversidad y carbono. Exporta a HTML o PDF.
  - Solo se pueden incluir indicadores con resultado: la casilla de uno sin calcular queda desactivada (MATLAB permitía marcarlo y mostraba "Not calculated"). Biodiversidad y carbono llevan una nota que explica qué agregan, y un enlace a la página *Report* de la wiki.
  - El mapa de ubicación del reporte usa el callejero de Esri (World Street Map), a 72 % del ancho del reporte (máx. 620 px), con el relieve como respaldo sin internet (2026-12-09).
  - El consumo por persona vale 150 L/persona/día por defecto. El proyecto guarda el valor que se escribió al exportar; si es otro, junto al campo aparece *Use 150* para volver al de defecto, y la nota enlaza a la justificación en la wiki (*Method parameters*) (2026-12-09).
- **Organización y año contable:** son datos del proyecto; hay que añadirlos a la plantilla.
- **Asistente:** solo responde preguntas sobre el proyecto, sus métodos y sus datos; no calcula ni cambia nada (para calcular indica la pestaña).
  - **Sin proyecto abierto** saluda y explica que puede responder sobre métodos, indicadores y parámetros, y que para los datos hay que abrir o crear un proyecto. **Con proyecto** saluda con su nombre. El saludo lo escribe la página (`greet()` en `asistente.js`), no el modelo.
  - **Una conversación por proyecto:** el chat y la memoria del modelo se conservan mientras siga abierto el mismo proyecto (volver a abrirlo no los borra); al abrir otro proyecto empiezan de nuevo.

## Maqueta (`docs/maqueta/`)

Fue el paso previo para acordar el diseño; la interfaz real está en `app/web/` y puede diferir.

Abrir `index.html` con el navegador. No instala nada, no usa internet y no guarda nada.

| Es real (calculado con `app/core`) | Es simulado |
|---|---|
| Cuenca, ríos, relieve y capas de `Project_Dummy` | La delimitación (siempre muestra la cuenca de prueba) |
| Portafolios y los 5 indicadores automáticos para cada área | La preparación de datos y las barras de progreso |
| Gráficas SPI y recarga (portafolio guardado) | Las respuestas del asistente |
| Reporte generado por la app actual, en HTML y en PDF (impreso con Edge) | El efecto de las opciones del reporte, el CSV y los indicadores con datos a mano |

Archivos: `index.html`, `estilos.css`, `app.js` (pantallas), `componentes.js` (mapa y gráficas), `asistente.js`. Los datos (`datos.js`, `img/`, `reporte.html`, `reporte.pdf`) se regeneran desde `02-Python/` en unos minutos:

```bash
"$PY" -B -X utf8 docs/maqueta/generar_datos.py
```

## Estado de los pasos

| Paso | Estado |
|---|---|
| 1. Maqueta aprobada | Hecho |
| 2. Prototipo (ventana, mapa, AP1 y asistente) | Hecho dentro de la app. Falta probar en el PC de un colega |
| 3. Pantallas con los cálculos reales | Hecho ([código](codigo.md)) |
| 4. Creación de cuencas | Hecho ([cuencas.md](cuencas.md)) |

## Prueba del asistente (2026-11-30, `qwen3:8b`, copia de `Project_Dummy`)

Diez preguntas en español e inglés: resumen, indicadores calculados y faltantes, métodos, píxeles, datos necesarios, total de beneficios, un cálculo con aprobación y un resumen ejecutivo.

- Al principio inventaba métodos, respondía en otro idioma y sumaba indicadores.
- Se corrigió dándole los métodos y la actividad en pantalla desde el inicio, calculando en Python el único total del reporte y fijando el idioma.
- En la última ronda las respuestas fueron correctas salvo detalles de redacción. Es un modelo pequeño: el resultado puede variar y los textos para entregar deben revisarse.

## Batería del asistente (2026-12-01, `qwen3:4b`, copia de `Project_Dummy`)

19 preguntas de `tests/data/assistant_questions.json` (métodos, interpretación, análisis, datos y trampas), con `tests/eval_assistant.py` sobre una copia con 7 actividades calculadas.

| Corrida | Aprobadas | Mediana | Cambio |
|---|---|---|---|
| 1 | 8/19 | 42 s | Prompt con alcance, documentos de referencia, `read_guide` y `analyze_results` |
| 2 | 15/19 | 50 s | Orden de usar la herramienta según la pregunta, reintento si el razonamiento agota los tokens, cifras con formato |
| 3 | 17/19 | 37 s | Solo la herramienta necesaria en el primer turno, CN con 2 decimales |

- Sin *thinking* aprobó 9/19, pero el razonamiento salía como respuesta: no es una opción con este modelo.
- Pasan las cinco trampas: tema ajeno, código, sumar indicadores, dato inexistente (caudal) y cálculo sin datos.
- Fallos pendientes en [estado.md](estado.md#limitaciones-del-asistente).

## Batería del asistente (2026-12-09): de agente con herramientas a una sola llamada

La batería pasó a 29 preguntas: se añadieron cifras esperadas (`figures_all`, `figures_any`, con 1 % de tolerancia), preguntas de datos y de razonamiento en español, inglés y portugués, y trampas de premisa falsa (ggi7 sin calcular) y de dato inexistente (nivel freático). "tools_any" se comprueba ahora sobre lo que la app le dio al modelo.

| Arquitectura | Aprobadas | Mediana | Máximo | Avisos de cifras |
|---|---|---|---|---|
| Agente con 4 herramientas (antes) | 22/29 | 58 s | 133 s | 3 |
| Una llamada, la app elige los datos (ahora) | 27/29 → 28/29 con `chosen` hacia `parameters.md` | 44 s | 98 s | 0 |

- Lo que arregló: el modelo ya no decide qué consultar. Antes explicó mal por qué la escorrentía evitada supera a la reducción agrícola (no leyó la comparación) e inventó una cifra por hectárea; ahora razona con el cambio del CN (−0.293 frente a −0.078) y el valor por hectárea.
- La revisión de cifras acepta la diferencia o el cociente de dos cifras de los datos (p. ej. "8.3 veces mayor"): es razonamiento, no invento.
- Falla aún: "¿cuánto beneficio por hectárea da cada práctica agrícola?" responde solo ap1 (la pregunta nombra el bloque, no las actividades).

## Wiki

Pantalla de ayuda en inglés, disponible aun sin proyecto: se abre desde la tarjeta "Wiki: methods and data" de la pantalla de inicio o desde el botón del pie de la barra lateral. Índice a la izquierda (por grupos) y página a la derecha, cada uno con su propia barra de desplazamiento (fina, con los colores del tema). Ambos ocupan el alto de la ventana y la tarjeta de la página tiene tamaño fijo: al cambiar de página solo se carga su contenido, la vista no salta y el índice conserva su posición. Cada actividad que tiene página muestra en su tarjeta de método el enlace "Open in wiki → how it is calculated". Esa tarjeta toma de la página de la wiki la introducción, las ecuaciones (con KaTeX, igual que en la wiki) y los pasos de cálculo (plegables, *Calculation steps*); en las pestañas con selector de método, las ecuaciones cambian con la opción elegida (2026-12-09). Las fórmulas se ven como en un libro (LaTeX, dibujadas con KaTeX dentro de la app, sin internet): ecuaciones en recuadros centrados con las unidades en su columna, y cada paso de los ejemplos resueltos en su propia ecuación (2026-12-04). Formato y reglas en [código](codigo.md#wiki-corewikipy-configwiki).

Regla de estilo: ningún bloque de la página (hijo directo de la grilla de `.wiki-page`) lleva `overflow`. Si lo lleva y la página tiene barra de desplazamiento, la grilla le da 0 de alto y el texto siguiente se le monta encima. El desplazamiento horizontal va en un hijo interno: `.wiki-equation-scroll` en las ecuaciones y `.wiki-table-scroll` en las tablas. Por este fallo, las tablas no se veían hasta el 2026-12-09.

Páginas: *How the tool works*; grupo *Global database* (Overview, Land cover, Curve Number, Soil, Climate, Method parameters), dividido por módulo para que cada parámetro de un método enlace a su página; y una página por pestaña de actividad (id = clave de la actividad), en los grupos y el orden de `config/blocks.json`: AP1–AP3, WCN1–WCN5, GGI1–GGI7, CR (escorrentía evitada; recarga y almacenamiento estacional) y WASH. Las actividades que comparten método tienen una página corta que enlaza a la completa (GGI6 → AP3, WASH provisto → GGI3, WASH tratado → GGI2). Los problemas conocidos de MATLAB (ver `estado.md`) aparecen como notas en cada página. Primer borrador (2026-12-03).

Criterio de contenido (pedido del usuario, 2026-12-03): explicativa pero técnica. De cada dato se dice de dónde sale, con la cita del artículo, y cada decisión metodológica queda escrita. El grupo *Global database* resume `References/DataBase.xlsx` (hojas DataBase, Params_LULC, Params_Soil y Params_Methods, incluidas las fórmulas de sus celdas) y lo cruza con cómo el código usa cada capa.

## Pantallas pequeñas y escala de Windows

pywebview mide la ventana en píxeles lógicos y los multiplica por la escala de Windows (125 %, 150 %...). Por eso una pantalla de 1920×1080 al 150 % solo tiene unos 1280×688 lógicos útiles.

- **Tamaño de la ventana** (`app/web/__init__.py`, `window_sizes`): 1440×900 si cabe; si no, el 92 % del área útil del monitor principal (sin barra de tareas). El mínimo es 900×560, o menos si la pantalla no lo permite.
- **Alto de la app:** la interfaz ocupa justo la ventana (`#app > * { min-height: 0 }`). La barra lateral, el contenido y el chat se desplazan cada uno por su cuenta. Antes, el contenido de la barra lateral (unos 940 px) fijaba el alto de todo; en pantallas bajas se desplazaba la página entera y se perdían el paso 3 y el pie de la barra.
- **Barras de desplazamiento:** finas y con los colores del tema en toda la app; `color-scheme` hace que los controles nativos sigan el tema oscuro.
- Revisado el 2026-12-04 con Edge sin ventana y escala forzada, de 1424×860 a 911×450 px de CSS (equivale a 1366×768 al 125 % con zoom de Ctrl+): sin cortes ni desplazamiento horizontal. El contenido deja 84 px libres abajo (la wiki termina a esa altura) para que el botón flotante *Assistant* no tape el final de ninguna pantalla.

### Tamaño de letra, wiki y gráficas (2026-12-09)

Revisado con Edge sin ventana en seis tamaños, de 2560×1400 a 876×468 px de CSS (`tests/test_layout.py` lo comprueba en tres).

- **Letra:** todos los tamaños de letra están en `rem`. La raíz mide `clamp(14px, 0.3vw + 9.6px, 16px)`: 14 px hasta unos 1450 px de ancho y hasta 16 px desde unos 2100 px. La barra lateral (15.5 rem) y el índice de la wiki (17 rem) crecen con la letra.
- **Wiki:** la página ocupa todo el ancho junto al índice (antes, fija en 900 px). Solo el texto corrido se limita a 120 caracteres por línea para que se pueda leer; tablas, ecuaciones y diagramas usan todo el ancho. La cuadrícula de la página es `minmax(0, 1fr)`: una tabla o ecuación ancha se desplaza en su recuadro en vez de ensanchar la página (antes, en ventanas angostas, el texto se salía por la derecha).
- **Gráficas:** se dibujan al ancho real de su recuadro y se redibujan al cambiar el tamaño (`fitted` en `componentes.js`). Antes eran SVG de 640 unidades escalados enteros: la letra medía 11 px en una ventana chica y 41 px en una grande, y cada gráfica unos 470 px de alto. Ahora la letra mide lo mismo en cualquier tamaño y el alto es fijo.

## Probar la interfaz sin ventana

`tests/web_bridge.py` publica la misma página en `127.0.0.1` y la conecta con un `Api` real, para recorrerla con un navegador. La app normal no abre puertos.

## Por definir

- ¿Varias intervenciones del mismo tipo o escenarios para comparar? Se mantiene lo de MATLAB: un portafolio por tipo y un resultado por indicador.
- Idioma de la interfaz.

## Calidad del agua (WQBA), 2026-12-10

Maqueta aprobada: `docs/maqueta/wqba.html`.

- **Nuevo proyecto:** dos casillas no excluyentes, *Volumetric (VWBA)* y *Water quality (WQBA)*. Con VWBA sigue el flujo de la cuenca (necesita la base). Solo con WQBA, *Create project* crea la carpeta sin cuenca y abre *Water quality*. *Info…* permite cambiar los marcos después.
- **Barra lateral:** los pasos dependen de los marcos y se numeran en orden: *Basin* y *Volumetric* (VWBA), *Water quality* (WQBA) y *Results*. Un proyecto con VWBA y sin cuenca muestra *Delineate the basin*.
- **Water quality:** tabla de beneficios (actividad, contaminante, indicador, método y resultado) y totales por contaminante e indicador; clic en una fila para editarla.
- **Añadir beneficio:** 1 actividad (agrupada por categoría), 2 contaminante (y constituyente opcional), 3 indicador, 4 método (los que no aplican salen desactivados con su motivo; al elegir uno aparece su tarjeta: introducción, *Calculation steps* y enlace a la wiki), 5 valores (forma del método si hay varias, sus ecuaciones dibujadas con KaTeX, campos con unidad; la fuente de los valores es responsabilidad del usuario y no se pide). Como en las pestañas VWBA, los límites se revisan mientras se escribe: el error sale bajo el campo y *Calculate* queda desactivado; en D-2 también avisa si las coberturas de una condición no suman 100 %. *Calculate* muestra el resultado y los avisos; *Save benefit* lo guarda.
- **Summary:** VWBA y WQBA por separado; el CSV lleva la columna *Framework*.
- **Report** (un solo reporte; decisión del 2026-12-10): las secciones siguen los marcos. Las volumétricas (indicadores, métricas TNC, biodiversidad, carbono, mapa) solo con VWBA y cuenca; con WQBA, una tabla de beneficios con su casilla *Include in report* (los nuevos entran marcados). El documento lleva cada beneficio con su resultado y los totales de carga por contaminante e indicador; los valores escritos no van (decisión del usuario). Título: *Volumetric*, *Water Quality* o *Water Benefit Accounting* según lo incluido. *Report* está disponible si hay un indicador calculado (con cuenca) o un beneficio de calidad.
- **Wiki:** grupo *Water quality* con la página general (`wqba`) y una página por método (`wqb_d1`…`wqb_d7`), con las mismas secciones que las de VWBA. Como en las pestañas VWBA, la tarjeta del método y las ecuaciones del editor salen de esas páginas; la lista de beneficios enlaza a la página general.

## Revisión de usabilidad, 2026-12-10

Autoevaluación con capturas de todas las pantallas; se corrigió:

- **Summary:** arriba, un recuadro por marco (indicadores calculados, beneficios de calidad y los dos primeros totales de carga). La tabla VWBA muestra solo los indicadores con resultado; *Show all 20 indicators* muestra el resto. Sin resultados, una nota en vez de 20 filas vacías.
- **Report:** la parte volumétrica aparece cuando hay al menos un indicador calculado (lo mismo exige `create_report`). La barra *Export* fija ya no deja ver filas por debajo.
- **Portafolio:** un área de 0 ha no muestra píxeles aunque quede el archivo del portafolio (proyectos convertidos del formato anterior; `api._is_saved`).
- **Home, Recent:** nombre del proyecto, sus marcos y la carpeta (de `project.json`, `api._recent`).
- **Panel lateral:** la tarjeta del proyecto muestra el año contable y los marcos, sin el código de zona de la base (sigue como ayuda en *Location* de *Basin*). «Change…» pasa a «Other project…»; «Create or open…» no aparece estando en *Home*. *Basin* ya no repite «Edit project info» (está en *Info…*). El panel es algo más ancho (17rem) para que los bloques con contador no se partan.
- **Siglas:** los campos adimensionales (antes «Ad») no muestran caja de unidad. Los mensajes WQBA dicen «the WQBA guide» en vez de nombrar tablas. UAL, EMC, Pj, eficiencia y factor de potencia llevan una explicación corta bajo el campo (`hint` en `config/wqba.json`).
- **Asistente:** sin modelo, el botón queda atenuado con el motivo como ayuda; hay sugerencias para las pantallas de calidad del agua.
- **Editor WQBA:** si se calculó un beneficio y no se guardó, salir pide confirmación.
- **Wiki:** los grupos del índice se pliegan; el de la página abierta queda abierto.
- **Bloques VWBA:** un enlace arriba del formulario lleva a la tarjeta del método, que está bajo el mapa.
