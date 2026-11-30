# Proyectos

Un proyecto es una carpeta con las capas de una cuenca ya recortadas. La app **todavía no crea cuencas**: se usan proyectos creados con la herramienta MATLAB.

## Contenido

| Elemento | Contenido |
|---|---|
| `project.json` | Información del proyecto, áreas, valores escritos y resultados |
| `Project.mat` | Proyecto de MATLAB. La app solo lo lee |
| `01-Basins/` | Cuenca, punto de cierre y ríos |
| `02-Biophysic/` | Rasters recortados (`.tif`) y series `P.csv`, `ETP.csv`, `CS.csv` |
| `03-Porfolio/` | `Portfolio_AgriPrac.tif` y `Portfolio_CR.tif` |
| `04-Report/` | `Basin.png` y el reporte HTML |

Al abrir una carpeta sin `project.json`, la app lo crea a partir de `Project.mat`.

⚠️ La app **sobrescribe** los mismos archivos que MATLAB cuando se piden: portafolios, `CS.csv` (botón *Database* del dosel), `TS_SWY.csv`, `SPI.png`, el reporte HTML y `Report.csv`.

## Tamaño del píxel

Los proyectos recortados con MATLAB declaran un píxel más ancho que el real. La app recupera el real al leerlos (`raster.clipped_cellsize`) sin modificar los archivos. Los portafolios que cree la app conservan la misma georreferencia que las demás capas.

Los portafolios creados con MATLAB usaron el píxel ancho: **volver a crearlos en la app** antes de calcular.

## `project.json`

```json
{
  "schema_version": 1,
  "info": {"name": "", "author": "", "company": "", "description": ""},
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
  "results": {"ap1": 120182.33}
}
```

- `inputs` guarda por actividad el texto de cada campo al calcular. Las series dentro del proyecto se guardan con ruta relativa.
- `results` guarda el último valor de cada indicador (m³). Son los que usa el reporte.
- La ruta del proyecto no se guarda: es la carpeta donde está el archivo.
- Para cambiar nombre o descripción hay que editar `info` en el archivo (la app aún no tiene esa pantalla).

## Base de datos

Para el CN de conservación y el reporte se necesita la carpeta de la base de datos (`CN.csv`, `FactorCO2Eq.csv` y logos en `Report/`). La app la busca en `../datos/DATABASE`; si no está, se elige con el botón *Database*. La elección y el último proyecto se guardan en `%LOCALAPPDATA%\MetaVWBA\settings.json`.
