# Proyectos

Un proyecto es una carpeta con las capas de una cuenca ya recortadas. La app los crea (**New basin project**, [cuencas.md](cuencas.md)) y también abre los de la herramienta MATLAB.

## Contenido

| Elemento | Contenido |
|---|---|
| `project.json` | Información del proyecto, áreas, valores escritos y resultados |
| `Project.mat` | Proyecto de MATLAB. La app solo lo lee |
| `01-Basins/` | Cuenca, punto de cierre y ríos |
| `02-Biophysic/` | Rasters recortados (`.tif`) y series `P.csv`, `ETP.csv`, `CS.csv`. Al calcular CR recarga: `TS_SWY.csv` y `Balance.csv` (balance diario de ambos escenarios, solo la app nueva) |
| `02-Biophysic/User/` | Series elegidas por el usuario con *Choose CSV…* (copiadas al proyecto) y `CS_<nombre>.csv`, el almacenamiento en dosel calculado con esa precipitación. Solo la crea la app nueva |
| `03-Porfolio/` | `Portfolio_AgriPrac.tif` y `Portfolio_CR.tif` |
| `04-Report/` | `Basin.png` y el reporte HTML y PDF |

Al abrir una carpeta sin `project.json`, la app lo crea a partir de `Project.mat`.

⚠️ La app **sobrescribe** los mismos archivos que MATLAB cuando se piden: portafolios (al calcular con un área nueva), `CS.csv` (si falta o con *⟳ Database*, cuando la precipitación del formulario es `P.csv`), `TS_SWY.csv`, `SPI.png`, el reporte y `Report.csv`.

## Tamaño del píxel

Los proyectos recortados con MATLAB declaran un píxel más ancho que el real. La app recupera el real al leerlos (`raster.clipped_cellsize`) sin modificar los archivos. Los portafolios que cree la app conservan la misma georreferencia que las demás capas.

Los portafolios creados con MATLAB usaron el píxel ancho: **volver a crearlos en la app** antes de calcular.

## `project.json`

```json
{
  "schema_version": 1,
  "info": {"name": "", "author": "", "company": "", "description": "", "year": ""},
  "basin": {
    "region": "AS_2",
    "area_m2": 77256944,
    "forest_area_m2": 9090000,
    "river_length_km": 17.64,
    "lakes_area_m2": 47835000,
    "biodiversity_areas_m2": [0, 0, 55800000, 6840000, 6750000, 0],
    "people": 9868
  },
  "portfolio": {"area_agricultural_ha": 579, "area_conservation_ha": 249, "conservation_percent": 50},
  "inputs": {"ap1": {"cn_without": "83.62", "precipitation": "02-Biophysic/P.csv"}},
  "delineation": {"point": [105.78, 28.74], "outlet": [105.779, 28.746], "stream_threshold_cells": 20},
  "edited": {"ap1": []},
  "result_areas": {"ap1": 579},
  "results": {"ap1": 126363.33},
  "report": {"include": {"ap1": true}, "metrics": false, "bio": false, "carbon": false}
}
```

- `inputs` guarda por actividad el texto de cada campo al calcular. Las series dentro del proyecto se guardan con ruta relativa.
- `results` guarda el último valor de cada indicador (m³). Son los que usa el reporte.
- `edited` lista los campos que escribió el usuario; los demás se vuelven a tomar de la base al calcular.
- `result_areas` es el área del portafolio con la que se calculó cada actividad: si cambia, el resultado aparece como desactualizado.
- `report` guarda las opciones elegidas en la pantalla *Report*; `report.wqb` es `{id del beneficio: incluido}`.
- `info.year` (año contable) y `info.company` (organización) solo salen en el reporte.
- La ruta del proyecto no se guarda: es la carpeta donde está el archivo.
- Nombre, autor, organización, año y descripción se cambian con **Edit project info** en la pantalla *Basin*. **Edit basin** vuelve a delimitar la cuenca: reemplaza `01-Basins` … `04-Report` y `project.json` (conserva `info`; borra portafolios, valores y resultados). Se construye primero en `_creating/` y, durante el cambio, lo anterior pasa por `_replacing/`: si algo falla, el proyecto queda como estaba.

## Marcos y beneficios de calidad (2026-12-10)

Claves de `project.json` añadidas con los beneficios de calidad del agua:

- `frameworks`: `["vwba"]`, `["wqba"]` o `["vwba", "wqba"]`. Es lo que contabiliza el proyecto (una o ambas cosas). Los proyectos anteriores no tienen la clave y se abren con los dos marcos (`["vwba", "wqba"]`), así que siempre muestran *Water quality*. Quitar un marco en *Info…* solo lo oculta: sus valores quedan guardados.
- `wqb`: lista de beneficios de calidad. Cada uno tiene `id` (`wqb1`, `wqb2`…), `activity`, `pollutant`, `constituent` (opcional), `indicator`, `method` (`D1`…`D7`), `variant` (forma del método), `inputs` (texto escrito por el usuario), `value` y `unit`. Los proyectos guardados antes pueden traer `source`; se ignora.

**Proyecto sin cuenca.** Un proyecto solo WQBA es una carpeta con `project.json` y `basin: {}` (`Project.create`), sin `01-Basins`/`02-Biophysic`. Si después se activa VWBA, el paso *Basin* ofrece delinear la cuenca. `replace_basin` conserva `wqb` y agrega `vwba` a `frameworks` (los proyectos sin la clave quedan con los dos) (`basin/build.py`, `_kept`). Los proyectos con `frameworks` se abren aunque no tengan cuenca; los anteriores (sin la clave) la siguen exigiendo.

## Base de datos

Para el CN de conservación y el reporte se necesita la carpeta de la base de datos (`CN.csv`, `FactorCO2Eq.csv` y logos en `Report/`). La app la busca en `../datos/DATABASE`; si no está, se elige en *Settings*. La elección, el modelo, el tema y el último proyecto se guardan en `%LOCALAPPDATA%\MetaVWBA\settings.json`.
