"""What the map needs to choose an outlet: countries, relief and rivers of a view.

Only to draw; nothing here changes the calculations.
"""
import logging
import os
import threading
from pathlib import Path

from osgeo import gdal, ogr

from .. import maps
from .database import BasinDatabase, BasinError

gdal.UseExceptions()
ogr.UseExceptions()
log = logging.getLogger(__name__)
_BUILD_LOCK = threading.Lock()
DETAIL_SPAN = 6.0              # degrees: wider views only show the countries
COUNTRY_TOLERANCE = 0.08       # degrees of simplification of the country borders
# Levels of detail: (widest view in degrees, smallest upstream area in km2 of the rivers drawn).
# Wide views show only the main rivers; zooming in adds the smaller ones.
RIVER_SIZES = ((0.7, 0), (1.5, 40), (3.0, 200), (DETAIL_SPAN, 1000))
RIVER_FIELD = "UPLAND_SKM"


def river_index(database: BasinDatabase, region: str, cache: Path | None) -> Path:
    """Rivers of a region in a GeoPackage with a spatial index, kept in the local cache.

    The shapefiles of the database have no spatial index: each view read the whole region
    (~2 s). The GeoPackage is made once per region (~3 s) and answers in milliseconds. Its name
    carries the size and date of the shapefile, so a changed database makes a new one. Without a
    cache folder, or if it cannot be written, the shapefile is used as before.
    """
    source = database.path("Rivers", region)
    if cache is None or not source.is_file():
        return source
    info = source.stat()
    folder = Path(cache) / "rivers"
    target = folder / f"Rivers_{region}_{info.st_size}_{info.st_mtime_ns}.gpkg"
    if target.is_file():
        return target
    with _BUILD_LOCK:                             # one build at a time, never twice
        if target.is_file():
            return target
        try:
            folder.mkdir(parents=True, exist_ok=True)
            for old in folder.glob(f"Rivers_{region}_*"):
                old.unlink(missing_ok=True)       # older version of this region
            partial = target.with_name(target.stem + ".part.gpkg")
            gdal.VectorTranslate(str(partial), str(source), format="GPKG", layerName="rivers",
                                 selectFields=[RIVER_FIELD])
            os.replace(partial, target)
            return target
        except (OSError, RuntimeError) as exc:
            log.warning("River index of %s not built (%s); using the shapefile", region, exc)
            return source


def _lines(geometry) -> list:
    count = geometry.GetGeometryCount()
    if not count:
        points = geometry.GetPoints() or []
        return [[[round(x, 4), round(y, 4)] for x, y, *_ in points]] if points else []
    return [line for i in range(count) for line in _lines(geometry.GetGeometryRef(i))]


def countries(database: BasinDatabase) -> list:
    """Simplified country borders of the whole world."""
    path = database.root / "Countries" / "Countries.shp"
    if not path.is_file():
        return []
    source = ogr.Open(str(path))
    result = []
    for feature in source.GetLayer():
        geometry = feature.GetGeometryRef().SimplifyPreserveTopology(COUNTRY_TOLERANCE)
        result += [line for line in _lines(geometry) if len(line) > 5]
    return result


def detail(database: BasinDatabase, bounds, cache: Path | None = None) -> dict:
    """{region, relief, rivers} of a view [west, south, east, north].

    Empty when the view is too wide or outside the regions of the database.
    """
    west, south, east, north = bounds
    span = max(east - west, north - south)
    empty = {"region": "", "relief": None, "rivers": []}
    if span > DETAIL_SPAN:
        return empty
    try:
        region = database.region_at((west + east) / 2, (south + north) / 2)
    except BasinError:
        return empty
    relief = maps.relief(database.path("DEM", region), bounds, 900)
    rivers = []
    path = river_index(database, region, cache)
    if path.is_file():
        smallest = next(size for widest, size in RIVER_SIZES if span <= widest)
        source = ogr.Open(str(path))
        layer = source.GetLayer()
        layer.SetSpatialFilterRect(west, south, east, north)
        if smallest:
            layer.SetAttributeFilter(f"{RIVER_FIELD} >= {smallest}")
        for feature in layer:
            rivers += _lines(feature.GetGeometryRef())
    return {"region": region, "relief": relief, "rivers": rivers}


def outline(geometry, vertices: int = 4000) -> list:
    """Rings of a basin polygon, simplified for drawing."""
    rings = _lines(geometry)
    if sum(map(len, rings)) > vertices:
        west, east, south, north = geometry.GetEnvelope()
        rings = _lines(geometry.SimplifyPreserveTopology(max(east - west, north - south) / 1000))
    return rings
