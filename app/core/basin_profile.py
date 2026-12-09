"""Profile of the basin for the Basin screen: location, land cover and climate.

Only to show; no indicator uses it and it has no MATLAB counterpart.

- Land cover: hectares of each class today (LULC) and in the business as usual
  scenario (LULC_BaU), counted on the same 300 m UTM grid as the forest area of
  the project (MATLAB: reproject2utm), so that both figures agree.
- Climate: the mean annual precipitation and PET are the mean of the P and ETP
  layers in the basin [mm/yr]; the monthly chart uses the daily series of the
  project (P.csv, ETP.csv), full years only.
- Location: countries of the Countries layer; their names come from
  Countries.shp of the database. Its "Code" is shared by disputed areas (e.g.
  China, Jammu-Kashmir and Macao), so each code takes the name of its largest
  polygon.
"""
from pathlib import Path

import numpy as np

from .layers import LULC_CLASSES, class_counts
from .maps import LAND_COVER
from .project import Project
from .raster import bounds, cell_areas

CONTINENTS = {"AF": "Africa", "AS": "Asia", "AU": "Australasia", "EU": "Europe",
              "GR": "Greenland", "NA": "North America", "OC": "Oceania",
              "SI": "Siberia", "SA": "South America"}     # prefixes of the database regions


class _Layer:
    """A project layer as a source for basin.utm.sample (grid + read)."""

    def __init__(self, raster):
        from .basin.grid import Grid
        west, south, east, north = bounds(raster)
        rows, cols = raster.data.shape
        self.grid = Grid(west, north, (east - west) / cols, (north - south) / rows, cols, rows)
        self.data = raster.data.astype(np.float32)

    def read(self, col, row, width, height):
        return self.data[row:row + height, col:col + width]


def land_cover(project: Project) -> list[dict]:
    """[{code, label, color, today_ha, bau_ha}] of the classes present in either scenario."""
    from .basin.utm import UtmGrid, sample
    today, bau = _Layer(project.raster("LULC")), _Layer(project.raster("LULC_BaU"))
    grid = UtmGrid(today.grid)
    counts = {"today": np.zeros(len(LULC_CLASSES), np.int64), "bau": np.zeros(len(LULC_CLASSES), np.int64)}
    for lons, lats in grid.blocks():
        counts["today"] += class_counts(sample(today, lons, lats))
        counts["bau"] += class_counts(sample(bau, lons, lats))
    hectares = grid.pixel_area_m2 / 1e4
    result = []
    for code in LULC_CLASSES:
        if counts["today"][code] or counts["bau"][code]:
            label, color = LAND_COVER.get(code, (f"Class {code}", "#999999"))
            result.append({"code": code, "label": label, "color": color,
                           "today_ha": float(counts["today"][code] * hectares),
                           "bau_ha": float(counts["bau"][code] * hectares)})
    return result


def _layer_mean(project: Project, name: str) -> float | None:
    """Mean over the basin weighted by the real area of each pixel."""
    layer = project.raster(name)
    data = layer.data.astype(float)
    valid = np.isfinite(data)
    if not valid.any():
        return None
    weights = np.broadcast_to(cell_areas(layer), data.shape)[valid]
    return float(np.sum(data[valid] * weights) / np.sum(weights))


def _monthly(path: Path):
    """Mean total of each month [mm] and first and last full years of a daily series."""
    table = np.loadtxt(path, delimiter=",", skiprows=1, ndmin=2)
    years, values = table[:, 0].astype(int), table[:, 3]
    full = [y for y in np.unique(years) if (years == y).sum() >= 365]
    if not full:
        return None, None, None
    months = table[:, 1].astype(int)
    totals = [[values[(years == y) & (months == m)].sum() for m in range(1, 13)] for y in full]
    return [float(v) for v in np.mean(totals, axis=0)], int(full[0]), int(full[-1])


def climate(project: Project) -> dict:
    """Means of the P and ETP layers [mm/yr] and monthly means of the series [mm]."""
    result = {"p_mm": _layer_mean(project, "P"), "pet_mm": _layer_mean(project, "ETP"),
              "monthly_p": None, "monthly_pet": None, "start": None, "end": None}
    for name, key in (("P", "monthly_p"), ("ETP", "monthly_pet")):
        path = project.series_path(name)
        if path.is_file():
            months, start, end = _monthly(path)
            result[key] = months
            if name == "P":
                result["start"], result["end"] = start, end
    return result


def _country_names(database: Path, codes) -> dict:
    from osgeo import ogr
    path = database / "Countries" / "Countries.shp"
    names, largest = {}, {}
    source = ogr.Open(str(path)) if path.is_file() else None
    if source is None:
        return names
    layer = source.GetLayer()
    layer.SetAttributeFilter(f"Code IN ({','.join(str(c) for c in codes)})")
    for feature in layer:
        code, geometry = int(feature.GetField("Code")), feature.GetGeometryRef()
        area = geometry.GetArea() if geometry else 0.0
        if area > largest.get(code, -1.0):
            largest[code], names[code] = area, feature.GetField("name")
    return names


def location(project: Project, database: Path | None) -> dict:
    """{countries, continent, region}: countries ordered by their share of the basin."""
    region = str(project.basin.get("region", ""))
    continent = CONTINENTS.get(region.split("_")[0], "")
    countries = []
    if database is not None:
        try:
            codes = project.layer("Countries")
        except (OSError, ValueError):
            codes = None
        if codes is not None:
            values, counts = np.unique(codes[np.isfinite(codes) & (codes > 0)].astype(int), return_counts=True)
            order = [int(v) for v in values[np.argsort(-counts)]]
            names = _country_names(database, order) if order else {}
            countries = [names[c] for c in order if names.get(c)]
    return {"countries": countries, "continent": continent, "region": region}


def profile(project: Project, database: Path | None) -> dict:
    return {"location": location(project, database), "land_cover": land_cover(project),
            "climate": climate(project)}
