# Base de datos de la herramienta

Ubicación: `C:\WSL\Meta_VWBA\datos\DATABASE\` (desde la app: `../datos/DATABASE/`). Pesa unos 30 GB y **no se versiona en git**. Revisada el 2026-11-30.

## Organización

Los datos globales están divididos en **57 regiones** (`AF_1`, `SA_3`, etc.). El nombre de cada archivo lleva la región, por ejemplo `DEM/DEM_AF_1.tif`. `Catalog_Regions.csv` da los límites de cada una. Coordenadas WGS 84 (grados).

## Capas

Resolución y tipo medidos en la región `AF_1`.

| Carpeta | Contenido (según el nombre y el código) | Formato | Píxel (°) | Tipo |
|---|---|---|---|---|
| `DEM` | Elevación | GeoTIFF | 0.008333 | int16 |
| `LULC/Historic`, `LULC/Future` | Cobertura y uso del suelo | GeoTIFF | 0.002778 | uint8 |
| `P/Year`, `ETP/Year` | Precipitación y evapotranspiración anual | GeoTIFF | 0.041666 | float64 |
| `CN` | Número de curva | GeoTIFF | 0.002083 | uint8 |
| `SG` | Grupo hidrológico del suelo | GeoTIFF | 0.002083 | uint4 |
| `Soil_Depth` | Profundidad del suelo | GeoTIFF | 0.002083 | int16 |
| `BD` | Densidad aparente | GeoTIFF | 0.008333 | int16 |
| `Ks` | Conductividad hidráulica saturada | GeoTIFF | 0.008333 | int16 |
| `Smax`, `PMP`, `CC` | Propiedades de agua en el suelo | GeoTIFF | 0.008333 | int8 |
| `People` | Población | GeoTIFF | 0.008333 | float32 |
| `Lakes` | Lagos | GeoTIFF | 0.008333 | uint8 |
| `MSA` | Biodiversidad | GeoTIFF | 0.002778 | uint16 |
| `Bio` | Impacto en biodiversidad | GeoTIFF | 0.098138 | int8 |
| `Rivers` | Ríos | Shapefile | — | — |
| `Countries` | Países | Shapefile | — | — |
| `FlowDir`, `FlowAcc`, `Stream` | Dirección y acumulación de flujo, red de drenaje | MATLAB 5.0 | — | objetos TopoToolbox |
| `P/P.mat`, `ETP/ETP.mat` | Series de tiempo en malla (unos 575 MB cada una) | MATLAB 7.3 (HDF5) | — | — |

Archivos sueltos: `Basin.mat`, `CN.csv`, `FactorCO2Eq.csv`, `SOC.csv`, `Inter.csv`, `Catalog_Regions.csv` y `FactorCO2Eq_Old_Bad.csv`. `Report/` tiene logos e imágenes. `Ks_Old/` es, por su nombre, una versión anterior.

## Fuentes y preparación

El origen de cada capa y tabla, sus citas y las decisiones con que se armó están en la wiki de la app (`config/wiki/data-*.md`), a partir de `References/DataBase.xlsx`. Datos que el xlsx no traía y que confirmó el usuario (2026-12-03):

- `LULC/Historic`: ESA CCI Land Cover, 300 m, año 2015. `LULC/Future`: Li et al. (2017), escenario A2, año 2100.
- `MSA`: GLOBIO 4, año 2015 (https://www.globio.info/globio-data-downloads).
- `ETP`: variable ETos (pasto) de Hobbins et al. (2023).
- `Ks`: función de Ottoni et al. (2019) a partir de las texturas de SoilGrids; `Ks_Old/` es la versión anterior por clase textural.
- `FactorCO2Eq.csv`: factores de mitigación por país (t CO₂e/ha·año) de Naturebase, plataforma de TNC con los factores de cada actividad a nivel mundial (https://www.naturebase.org).
- `Countries`: *World Administrative Boundaries – Countries and Territories* del Programa Mundial de Alimentos (WFP), publicado en OpenDataSoft (https://public.opendatasoft.com/explore/dataset/world-administrative-boundaries/). Se identificó por sus columnas (`iso3`, `status`, `color_code`, `name`, `continent`, `region`, `iso_3166_1`, `french_sho`; 256 registros), que no son las de geoBoundaries. El autor añadió `ISO` y `Code` (`Code` = fila del país en `FactorCO2Eq.csv`).

## Cómo la usa MATLAB

1. `App_3_CreateBasins`: elige la región, carga `DEM`, `FlowDir` y `Stream`, y delimita la cuenca (`drainagebasins`).
2. `ClipInfo.m`: recorta las capas con la cuenca, las lleva a la malla de `LULC` por **vecino más cercano** y las guarda en `02-Biophysic/` del proyecto. Calcula el CN a partir de `LULC_BaU`, `SG` y `CN.csv`.
3. `Processing_TS_P.m` y `Processing_TS_ETP.m`: extraen de los `.mat` la serie promedio de la cuenca y la guardan en CSV.
4. Los métodos de cálculo leen los archivos del proyecto.

## Capas para delimitar cuencas (2026-11-30)

| Carpeta | Uso en la app |
|---|---|
| `FlowDir/FlowDir_<región>.tif` | Direcciones D8 originales de HydroSHEDS (1, 2, 4 … 128; 255 sin dato) |
| `FlowAcc/FlowAccum_<región>.tif` | Acumulación en celdas; define los ríos para ajustar el punto |
| `Stream/Stream_<región>.tif` | En World Mercator, otra malla: hoy no se usa ([cuencas.md](cuencas.md)) |
| `Basin/Basin_WGS84.shp` | Polígonos de las regiones |

Los `.mat` de `FlowDir` y `Stream` ya no se necesitan.

## Consideraciones para Python

| Tema | Detalle |
|---|---|
| `FlowDir`, `FlowAcc`, `Stream` | Son objetos de clase de MATLAB; las librerías de Python no los reconstruyen. Propuesta: convertirlos una sola vez con MATLAB a un formato abierto, para conservar las mismas direcciones de flujo. |
| `P.mat`, `ETP.mat` | Legibles con `h5py`, por partes, sin cargar todo en memoria. |
| Rasters | Requieren una librería geoespacial (`rasterio`/GDAL), que aún no está en el entorno. |
| `MSA` | Falta la región `SI_6`. |
| `DATABASE/DATABASE/` | 23 ZIP (12 GB) que repiten las carpetas. 9 rasters descomprimidos difieren de su ZIP y tienen fecha más reciente (`DEM_EU_1`, `Ks_SA_1`, `Lake_AF_6`, `Lake_AU_3`, `Lake_EU_3`, `MSA_NA_1`, `People_NA_4`, `People_NA_5`, `Soil_Depth_SA_1`). La comparación fue por nombre y tamaño. |

## Cambios hechos a la base

### 2026-11-30: `LULC/Future/LULC_AS_2.tif` reproyectado a coordenadas geográficas

- **Problema:** el archivo estaba en World Mercator (metros, 10823 × 11169). `resample` de TopoToolbox no reproyecta, así que al llevarlo a la malla de `Historic` salía vacío.
- **Solución:** se reproyectó a WGS 84 sobre la malla exacta de `LULC/Historic/LULC_AS_2.tif` (10053 × 12026) por **vecino más cercano**, con `numpy` y `Pillow`. NoData = 255; queda sin dato una fila y una columna del borde (0.02 %).
- **Comprobación:** en los píxeles con dato coincide al 100 % (redondeado a 2 decimales) con la versión del ZIP, y en MATLAB `LULC_BaU.resample(LULC,'nearest')` devuelve los mismos datos.
- **Respaldo:** `LULC_AS_2.tif.mercator.bak`, en la misma carpeta.
- **Ojo:** la versión de `DATABASE/DATABASE/LULC.zip` tiene 83.93 % de NoData; no usarla para restaurar este archivo.

## Alcance de la revisión

Se comprobaron las regiones presentes por carpeta, la cabecera de los 1025 archivos `.tif` y el contenido de los ZIP. No se leyeron los valores de los datos.
