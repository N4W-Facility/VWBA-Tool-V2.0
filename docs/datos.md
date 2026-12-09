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
| `Lakes` | Lagos y humedales, ha × 10 por celda, **dañada** (ver abajo). La usa MATLAB; la app solo si falta `Wetlands` | GeoTIFF | 0.008333 | uint8 |
| `Wetlands` (nueva, 2026-12-09) | Lagos y humedales: % de la celda × 100 (0–10000; 65535 sin dato) | GeoTIFF | 0.004167 | uint16 |
| `MSA` | Biodiversidad | GeoTIFF | 0.002778 | uint16 |
| `Bio` | Impacto en biodiversidad | GeoTIFF | 0.098138 | int8 |
| `Rivers` | Ríos | Shapefile | — | — |
| `Countries` | Países | Shapefile | — | — |
| `FlowDir`, `FlowAcc`, `Stream` | Dirección y acumulación de flujo, red de drenaje | MATLAB 5.0 | — | objetos TopoToolbox |
| `P/P.mat`, `ETP/ETP.mat` | Series de tiempo en malla (unos 575 MB cada una), redondeadas a 0.01 mm. **La app ya no los usa** (ver *Series diarias de clima*) | MATLAB 7.3 (HDF5) | — | — |
| `P/Daily/P_AAAA.nc`, `ETP/Daily/ETP_AAAA.nc` | Series diarias por año, desde las fuentes originales (2026-12-09) | netCDF-4 | 0.5 / 0.5 × 0.625 | float32 |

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
3. `Processing_TS_P.m` y `Processing_TS_ETP.m`: extraen de los `.mat` la serie promedio de la cuenca y la guardan en CSV. La app hace lo mismo desde `P/Daily` y `ETP/Daily`.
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
| Series de clima | `P/Daily` y `ETP/Daily` en netCDF-4, leídos con `h5py` solo en los bloques de la cuenca. Los `.mat` ya no se usan. |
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

### 2026-12-09: capa nueva `Wetlands/` (densidad de humedales de GLWD v2)

No se modificó ningún archivo existente: es una carpeta nueva.

- **Problema de `Lakes`:**
  - **Cómo se armó:** el autor sumó clases de GLWD v2 (*area by class*, ha × 10, 15″).
  - **Clases sumadas:** comparando con GLWD v2 en 8 regiones, son la 1 y de la 4 a la 33. Quedan fuera la 0 (tierra firme), la 2 (lago salino) y la 3 (embalse). Coinciden en 9 383 267 de 9 383 276 celdas de `AS_2`.
  - **Al pasar a 30″:** se tomó una sola celda de cada 2 × 2 (la de arriba a la izquierda), no la suma, así que el área quedó unas 4 veces por debajo.
  - **Valores topados:** se guardó en 8 bits con signo, que topa en 127 (12.7 ha). En `AS_2`, 217 656 de 630 232 celdas con dato valen 127.
  - **Al recortar:** MATLAB la remuestrea a la malla de la cobertura, unas 9 copias de cada celda, y suma.
- **Capa nueva:** `Wetlands/Wetland_<REGIÓN>.tif`, una por cada `Lake_<REGIÓN>.tif`, sobre la misma extensión pero a 15″.
  - **Cálculo:** Σ de las clases 1 y 4–33 en ha ÷ área real de la celda (elipsoide WGS84) × 10 000, en `uint16` (0–10000).
  - **Sin dato:** 65535 donde GLWD no tiene dato (mar, o fuera de 84° N – 56° S).
- **Origen:** GLWD v2.0, *GLWD_v2_0_area_by_class_ha_tif.zip* (Lehner et al. 2025, doi 10.6084/m9.figshare.28519994). Se guardó en `../datos/GLWD_v2/` (zip en `raw/` y GeoTIFF por clase), fuera de la base.
- **Cómo regenerarla:**
  ```bash
  "$PY" -X utf8 tools/build_wetlands.py 'C:\WSL\Meta_VWBA\datos\GLWD_v2\GLWD_v2_0_area_by_class_ha' 'C:\WSL\Meta_VWBA\datos\DATABASE' [REGIÓN ...]
  ```
  Tarda unos 12 s por región.
- **Uso en la app:** área = Σ densidad × área real de cada celda cuyo centro cae en la cuenca, leída por bloques en la malla de la capa (`app/core/basin/wetlands.py`). Si la base no tiene la carpeta, se usa `Lakes` como MATLAB.
- **Efecto en `Project_Dummy`:** pasa de 4 783.5 ha (método de MATLAB) a 2 796.1 ha (41 % de la cuenca).
  - **Por qué baja:** la remuestra de MATLAB contaba cada celda unas 9 veces, y eso pesaba más que la pérdida de la capa vieja (1 de cada 4 celdas, tope de 12.7 ha).
  - **De dónde sale:** el 94 % es la clase 14, *Riverine, seasonally saturated, forested* (2 635 ha). Le siguen la 15 (87 ha), la 10 (53 ha) y los arrozales (9 ha). La suma de las 34 clases da el área de la cuenca (4 048 ha de tierra firme + 2 798 ha).

## Series diarias de clima (2026-12-09)

La app ya no usa `P.mat` ni `ETP.mat`: lee las series desde los archivos originales de cada producto, reorganizados por año.

| | Lluvia | ETP |
|---|---|---|
| Fuente | CPC Global Unified V1.0 (NOAA PSL), `precip.AAAA.nc` | ETos de Hobbins et al. (2023), MERRA-2 y Penman-Monteith; un zip por año con un `.nc` por día |
| Originales | `../datos/P/` (582 MB), fuera de la base | `../datos/ETP/` (1.9 GB), fuera de la base |
| En la base | `P/Daily/P_AAAA.nc` | `ETP/Daily/ETP_AAAA.nc` |
| Malla | 0.5°, 360 × 720 | 0.5° × 0.625°, 361 × 576 |

- **Formato común:** variable `value` (tiempo, lat, lon) en mm/día, float32, NaN sin dato; latitud de norte a sur y longitud de −180 a 180; tiempo en días desde 1900-01-01. Se escribe con `h5py` como netCDF-4 válido (abre en QGIS o xarray).
- **Bloques:** un año completo × 32 × 32 celdas, comprimidos (deflate + shuffle). La serie de una cuenca lee solo los bloques que la rodean; antes había que descomprimir el mundo entero por cada día.
- **Decisiones:**
  - **Precisión completa:** los `.mat` estaban redondeados a 0.01 mm. Las series de una cuenca cambian como máximo 0.005 mm/día.
  - **ETP negativa:** ETos trae valores de −1 a 0 mm/día (condensación en celdas polares). Quedan como vacío, igual que en `ETP.mat`.
- **Comprobación:** el año 2013 coincide celda por celda con los `.mat`: los mismos vacíos y diferencias de 0.005 mm como máximo.
- **Cómo regenerarla:**
  ```bash
  "$PY" -X utf8 tools/build_climate.py 'C:\WSL\Meta_VWBA\datos\P' 'C:\WSL\Meta_VWBA\datos\ETP' 'C:\WSL\Meta_VWBA\datos\DATABASE' [AÑO ...]
  ```
  Tarda unos 20 s por año. Para añadir un año, basta con poner el archivo original en la carpeta de origen y correrlo con ese año.

## Alcance de la revisión

Se comprobaron las regiones presentes por carpeta, la cabecera de los 1025 archivos `.tif` y el contenido de los ZIP. No se leyeron los valores de los datos.
