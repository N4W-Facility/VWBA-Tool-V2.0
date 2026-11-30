"""What the map needs to choose an outlet: countries, relief and rivers of a view.

Only to draw; nothing here changes the calculations.
"""
from osgeo import ogr

from .. import maps
from .database import BasinDatabase, BasinError

ogr.UseExceptions()
DETAIL_SPAN = 6.0              # degrees: wider views only show the countries
COUNTRY_TOLERANCE = 0.08       # degrees of simplification of the country borders
# (widest view in degrees, smallest upstream area in km2 of the rivers drawn)
RIVER_SIZES = ((0.7, 0), (1.5, 40), (3.0, 200), (DETAIL_SPAN, 1000))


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


def detail(database: BasinDatabase, bounds) -> dict:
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
    path = database.path("Rivers", region)
    if path.is_file():
        smallest = next(size for widest, size in RIVER_SIZES if span <= widest)
        source = ogr.Open(str(path))
        layer = source.GetLayer()
        layer.SetSpatialFilterRect(west, south, east, north)
        if smallest:
            layer.SetAttributeFilter(f"UPLAND_SKM >= {smallest}")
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
