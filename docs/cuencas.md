# Creación de cuencas

Módulo `app/core/basin/`. Reemplaza a `App_3_CreateBasins` y `ClipInfo.m` de MATLAB.

## Proceso

| Paso | Qué hace |
|---|---|
| 1. Región | Busca en `Basin/Basin_WGS84.shp` el polígono que contiene el punto (campo `Label`) y comprueba que estén todas sus capas |
| 2. Ajuste al río | Lleva el punto a la celda de río más cercana, como `snap2stream` |
| 3. Delimitación | `pygeoprocessing` toma las celdas que drenan a esa celda, con las direcciones de flujo originales de HydroSHEDS |
| 4. Recorte | Pone cada capa en la malla de la cobertura (celda que cae debajo si la capa es más gruesa; si es más fina, como `SG` y `Soil_Depth`, clase de mayor área o promedio ponderado por área), la recorta a la cuenca y la escribe por bloques |
| 5. Cifras | Área, bosque, ríos, humedales, biodiversidad y personas |
| 6. Series | `P.csv` y `ETP.csv` desde `P/Daily` y `ETP/Daily` (solo los bloques de la cuenca; cada celda pesa el área de la cuenca dentro de ella), y `CS.csv` |
| 7. Archivos | `01-Basins/`, `02-Biophysic/`, `04-Report/Basin.png` y `project.json` |

El proyecto se arma en una subcarpeta temporal: si algo falla o se cancela, la carpeta elegida queda como estaba. Solo se aceptan carpetas nuevas o vacías.

Los pasos 1–3 son un **borrador** (*Delineate basin*): no escriben nada y se pueden repetir. Los pasos 4–7 corren al pulsar **Save and clip database**. Con *Edit basin* se usan los mismos pasos sobre un proyecto existente (`replace_basin`): se construye en `_creating/`, se confirma la sobrescritura y se reemplazan las carpetas; si el cambio falla, se restauran las anteriores.

## Verificación contra MATLAB

Se recortó la base con **la misma cuenca** de `Project_Dummy` y se comparó con lo que generó MATLAB (`tests/test_basin.py`):

| Elemento | Resultado |
|---|---|
| 19 de las 21 capas | Iguales píxel por píxel |
| `Countries` | Igual salvo 9 píxeles del borde de la malla, que MATLAB deja vacíos |
| `Slope` | Distinta a propósito (ver abajo) |
| Área, bosque, ríos, humedales, biodiversidad y personas | Iguales |
| Tramos de río | Los mismos tres |
| Series `P`, `ETP` y `CS` | Iguales (CS: diferencia de 0.000001) |

La malla UTM de 300 m reproduce la de TopoToolbox `reproject2utm` píxel por píxel.

La delimitación se comprobó con un recorrido aguas arriba independiente: mismas celdas.

## Diferencias con MATLAB

| Tema | MATLAB | App |
|---|---|---|
| Direcciones de flujo | Calculadas por TopoToolbox a partir del DEM | Originales de HydroSHEDS (decisión del usuario) |
| Ríos para ajustar el punto | `Stream.mat` | Acumulación ≥ 20 celdas (ver abajo) |
| `Slope.tif` | Mezcla grados y metros (promedio cercano a 88°) | Calculada en metros. Ningún cálculo la usa |
| Malla de las capas | Cada una se recortaba por separado | Todas comparten la malla de la cuenca |
| Tamaño del píxel | Declarado más ancho que el real | Real |
| Mapa `Basin.png` | Mapa base en línea | Relieve del DEM, sin internet |

### La cuenca puede cambiar respecto a MATLAB

Las redes de drenaje son distintas. En el punto de `Project_Dummy` (105.782259, 28.745236):

| | Área | Referencia |
|---|---|---|
| MATLAB | 77 km² | — |
| App (HydroSHEDS) | 17 km² | El tramo de HydroRIVERS en ese punto drena 17.1 km² |

En HydroSHEDS la parte sur de la cuenca antigua drena hacia el oeste. Marcando el punto en (105.7708, 28.6875) la app delimita 59 km² (HydroRIVERS: 60.3 km²).

Siempre revisar el área y la forma antes de confirmar.

### Ríos para ajustar el punto

`Stream/Stream_<región>.tif` está en **World Mercator**, en otra malla que las direcciones de flujo; usarlo tal cual dejaría el punto una celda fuera del río. Se usa `FlowAcc ≥ 20` celdas, que coincide con ese raster en más del 90 %. Si se reemplaza `Stream` por uno en la misma malla que `FlowDir`, la app lo usa automáticamente. El umbral está en `delineate.py` (`STREAM_THRESHOLD`).

## Rendimiento (región AS_2, este PC)

| Cuenca | Delimitar | Crear el proyecto | Memoria máxima |
|---|---|---|---|
| 17 km² | 3 s (la primera vez de cada región) | 3 s | 0.2 GB |
| 18 760 km² | 3 s | 5 s | 0.3 GB |
| 2.2 millones de km² | 4 s | 2.5 min | 0.9 GB |

- La primera delimitación de una región convierte sus direcciones de flujo y las guarda en `%LOCALAPPDATA%\MetaVWBA\cache`.
- En la cuenca más grande, **calcular portafolios** usa unos 3 GB, porque los cálculos leen las capas completas.
- El mapa dibuja imágenes reducidas y solo los ríos principales cuando la cuenca es grande.

### Mapa para elegir el punto (ríos y región)

Cada vista del mapa pide el relieve, la región y los ríos visibles. Medido en `AS_2`:

| Parte | Antes | Ahora | Cómo |
|---|---|---|---|
| Ríos | ~2.2 s por vista | ~0.02 s | Los shapefiles de la base no tienen índice espacial: cada vista recorría la región entera (313 000 tramos). La primera vez que se mira una región se copia a un **GeoPackage con índice** en `%LOCALAPPDATA%\MetaVWBA\cache\rivers\` (~4 s y ~70 MB por región, solo las regiones usadas). Su nombre lleva el tamaño y la fecha del shapefile: si la base cambia, se rehace sola. Si no se puede escribir, se usa el shapefile como antes. |
| Región | ~0.5 s por vista | ~1 ms | Los polígonos de las regiones son enormes (0.3–0.5 s cada uno). Ahora cada uno se lee una sola vez y queda en memoria; los candidatos salen de las cajas de los encabezados del `.shp`. Mismo resultado y mismo orden que antes (300 puntos al azar sin diferencias; lo verifica `tests/test_basin.py`). |
| Relieve | ~0.2 s | igual | — |

Total: de ~3 s a ~0.2–0.3 s por vista; la primera vista de cada región, ~4 s, con el aviso *Loading rivers…* en la página.

**Niveles de detalle** (`RIVER_SIZES` en `picker.py`): en vistas amplias solo se dibujan los ríos principales y al acercarse aparecen los menores, para no saturar el mapa:

| Ancho de la vista | Ríos dibujados |
|---|---|
| > 6° | Ninguno (solo países) |
| 3–6° | Área aguas arriba ≥ 1000 km² |
| 1.5–3° | ≥ 200 km² |
| 0.7–1.5° | ≥ 40 km² |
| < 0.7° | Todos |

## Datos de la base

- `SI_6` no tiene capa `MSA`: en esa región no se puede crear la cuenca.
- El polígono de regiones tiene un registro sin nombre, que se ignora.
- En 11 regiones (`AF_3`, `AF_4`, `AF_6`, `AF_8`, `AS_3`, `AU_5`, `EU_3`, `GR_1`, `NA_7`, `NA_9`, `SA_2`) `FlowAcc` cubre una extensión distinta a `FlowDir` (una fila o columna; más en `GR_1` y `NA_9`, en el Ártico). La app la lee por coordenadas: las celdas coinciden con las direcciones de flujo (comprobado en una ventana de cada región).
- Los humedales (`Lakes`) siguen en duda: ver [estado.md](estado.md#posibles-errores-en-matlab-pendientes-de-decisión).
- Ninguna región cruza el meridiano 180: la base las corta ahí (`NA_9` empieza en −180; `SI_5` y `AU_6` terminan en +180). Una cuenca no puede pasar de un lado al otro, y algunas tierras junto al meridiano quedan fuera de todas las regiones (por ejemplo, Taveuni en Fiyi, −179.95°).
- El punto se lleva al río más cercano **sin límite de distancia**, como `snap2stream` de MATLAB. En el mar puede saltar muy lejos: un punto en las Aleutianas (−177.6°, 51.85°) fue a dar a un río a 976 km. La pantalla muestra la distancia y ambos puntos en el mapa; si pasa de 5 km, muestra un aviso destacado para revisar la salida (no lo impide).

## Prueba en todas las regiones (2026-11-30)

Se creó una cuenca de prueba en cada región (carpetas temporales) y se calcularon AP1, AP2 y los dos de conservación. Crearon la cuenca 55 de 56: `SI_6` no tiene `MSA`. (`AU_5` se probó aparte, el 2026-12-01.)

| Resultado | Cuencas de prueba | Qué significa |
|---|---|---|
| Sin portafolio agrícola | 18 | Ningún píxel es agrícola hoy **y** en BaU (así lo exige MATLAB) |
| Sin portafolio de conservación | 2 (`AU_6`, `GR_1`) | No hay cobertura que el portafolio pueda cambiar |
| Evapotranspiración con días vacíos | 25; en `AU_1`, `AU_6`, `EU_7` y `EU_8` faltan los 10 años (no se contaron todas) | La ETP de la base no tiene datos ahí. Los cálculos los cuentan como cero (como MATLAB) y la app avisa |
| Precipitación con días vacíos | 3 (`AF_1`, `AU_4`, `AU_7`), pocos días | Igual que arriba |
| Sin `CN` o sin cobertura | `EU_7`, `GR_1` | La base no tiene datos: no se puede calcular conservación |

El resultado es de un punto por región: otra cuenca de la misma región puede tener datos completos.

## Prueba junto al meridiano 180 y en `AU_5` (2026-12-01)

Se delimitó la cuenca y se creó el proyecto (carpetas temporales) en 11 puntos. Todos funcionaron, en 1–16 s cada uno.

| Región | Puntos | Resultado |
|---|---|---|
| `NA_9` | Chukotka a −179.6° y −179.2° (cuencas de 19 y 1376 km², la segunda llega a −179.88°) | Correcto |
| `NA_9` | Aleutianas (−177.6°, 51.85°, en el mar) | Cuenca creada a 976 km del punto (ver arriba) |
| `AU_6` | Fiyi: río Rewa (3038 km²) y Vanua Levu a 179.3° | Correcto |
| `SI_5` | Anadyr (176°) y un punto a 179° | Correcto |
| `AU_5` | Guam, Palau, Pohnpei | Correcto |
| `AU_3` | Nueva Irlanda (151.5°, −3°): está en la extensión de `AU_5`, pero el polígono de regiones lo asigna a `AU_3` | Correcto |

