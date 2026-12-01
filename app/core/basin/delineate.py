"""Delineation of a basin from an outlet point (MATLAB: App_3_CreateBasins).

MATLAB snaps the point to the nearest stream cell (snap2stream) and takes every
cell that drains to it (drainagebasins). Here the same steps use the original
D8 flow directions of HydroSHEDS and pygeoprocessing, which reads them by
blocks, so the size of the region and of the basin do not limit the memory.
"""
import logging
import math
import tempfile
from pathlib import Path
from typing import NamedTuple

import numpy as np
from osgeo import gdal, ogr

from ..numeric import DEG_TO_M
from .database import BasinDatabase, BasinError
from .grid import Grid, wgs84

gdal.UseExceptions()
ogr.UseExceptions()

# Flow accumulation (cells) from which a cell is a stream. It reproduces the
# Stream layer of the database, which is on another grid (World Mercator).
STREAM_THRESHOLD = 20
NODATA = 255
# D8 code of HydroSHEDS / ArcGIS -> pygeoprocessing (0 = east, counterclockwise)
PYGEO_CODE = {1: 0, 128: 1, 64: 2, 32: 3, 16: 4, 8: 5, 4: 6, 2: 7}


class Delineation(NamedTuple):
    region: str
    point: tuple             # (lon, lat) given by the user
    outlet: tuple            # (lon, lat) centre of the stream cell used
    moved_m: float           # distance between both
    upstream_cells: int      # flow direction cells of the basin
    area_km2: float          # with the pixel area formula of the app
    wkt: str                 # basin polygon (WGS 84)

    @property
    def geometry(self):
        return ogr.CreateGeometryFromWkt(self.wkt)


def pygeo_flow_direction(source: Path, cache: Path) -> Path:
    """The flow directions of a region with pygeoprocessing codes (made once)."""
    stamp = source.stat()
    target = cache / f"{source.stem}_{stamp.st_size}_{int(stamp.st_mtime)}_pygeo.tif"
    if target.is_file():
        return target
    import pygeoprocessing

    lookup = np.full(256, NODATA, np.uint8)
    for code, value in PYGEO_CODE.items():
        lookup[code] = value
    cache.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.stem + "_partial.tif")
    pygeoprocessing.raster_calculator(
        [(str(source), 1)], lambda block: lookup[block], str(temporary), gdal.GDT_Byte, NODATA,
        calc_raster_stats=False,
        raster_driver_creation_tuple=(
            "GTIFF", ("TILED=YES", "BLOCKXSIZE=256", "BLOCKYSIZE=256", "COMPRESS=LZW")))
    temporary.replace(target)
    return target


def read_on_grid(path: Path, grid: Grid, window) -> np.ndarray:
    """A window of the flow direction grid, read from a layer of the same cells.

    The layer may cover another extent (in some regions FlowAcc has a row or a
    column more or less). Cells it does not cover are 0.
    """
    dataset = gdal.Open(str(path))
    west, dx, _, north, _, dy = dataset.GetGeoTransform()
    shift_col, shift_row = (grid.west - west) / dx, (north - grid.north) / -dy
    if not (np.isclose(dx, grid.dx, rtol=1e-6) and np.isclose(-dy, grid.dy, rtol=1e-6)
            and abs(shift_col - round(shift_col)) < 0.01
            and abs(shift_row - round(shift_row)) < 0.01):
        raise BasinError(f"{path.name} is not on the grid of the flow directions")
    col, row, cols, rows = window
    col, row = col + round(shift_col), row + round(shift_row)
    c0, r0 = max(0, col), max(0, row)
    c1 = min(dataset.RasterXSize, col + cols)
    r1 = min(dataset.RasterYSize, row + rows)
    out = np.zeros((rows, cols), np.int64)
    if c1 > c0 and r1 > r0:
        out[r0 - row:r1 - row, c0 - col:c1 - col] = \
            dataset.GetRasterBand(1).ReadAsArray(c0, r0, c1 - c0, r1 - r0)
    return out


def stream_cells(database: BasinDatabase, region: str, grid: Grid, window) -> np.ndarray:
    """True where a window of the flow direction grid is a stream.

    The Stream layer of the database is used when it is on the same grid;
    otherwise the flow accumulation with STREAM_THRESHOLD. Cells without a flow
    direction (river mouths, no data) cannot be an outlet.
    """
    directions = gdal.Open(str(database.path("FlowDir", region)))
    flows = directions.GetRasterBand(1).ReadAsArray(*window) != NODATA
    stream = database.root / "Stream" / f"Stream_{region}.tif"
    if stream.is_file():
        dataset = gdal.Open(str(stream))
        if (dataset.RasterXSize, dataset.RasterYSize) == (grid.cols, grid.rows) \
                and np.allclose(dataset.GetGeoTransform(), grid.transform, atol=grid.dx / 100):
            return flows & (dataset.GetRasterBand(1).ReadAsArray(*window) == 1)
    accumulation = read_on_grid(database.path("FlowAcc", region), grid, window)
    return flows & (accumulation >= STREAM_THRESHOLD)


def snap_to_stream(database, region: str, grid: Grid, lon: float, lat: float):
    """(col, row) of the stream cell closest to the cell that holds the point.

    Distances are measured between cell centres in map units, as MATLAB
    snap2stream; ties are broken by column and then row.
    """
    col = math.floor((lon - grid.west) / grid.dx)
    row = math.floor((grid.north - lat) / grid.dy)
    if not (0 <= col < grid.cols and 0 <= row < grid.rows):
        raise BasinError("The point is outside the flow direction layer of its region")
    radius = 32
    while True:
        c0, r0 = max(0, col - radius), max(0, row - radius)
        width = min(grid.cols, col + radius + 1) - c0
        height = min(grid.rows, row + radius + 1) - r0
        rows, cols = np.nonzero(stream_cells(database, region, grid, (c0, r0, width, height)))
        if rows.size:
            distance = np.hypot((cols + c0 - col) * grid.dx, (rows + r0 - row) * grid.dy)
            best = np.lexsort((rows, cols, distance))[0]
            # A closer cell could exist beyond the window only if this is farther than it
            if distance[best] <= radius * min(grid.dx, grid.dy) \
                    or (width == grid.cols and height == grid.rows):
                return int(cols[best] + c0), int(rows[best] + r0)
        elif width == grid.cols and height == grid.rows:
            raise BasinError("The region has no stream cells")
        radius *= 4


def delineate(database: BasinDatabase, lon: float, lat: float, cache) -> Delineation:
    """Basin that drains to the stream cell closest to the point."""
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        raise BasinError("Write the coordinates in degrees (WGS 84)")
    region = database.region_at(lon, lat)
    database.check(region)
    flow = database.path("FlowDir", region)
    grid = Grid.of(gdal.Open(str(flow)))
    col, row = snap_to_stream(database, region, grid, lon, lat)
    outlet = (grid.west + (col + .5) * grid.dx, grid.north - (row + .5) * grid.dy)

    import pygeoprocessing.routing

    converted = pygeo_flow_direction(flow, Path(cache))
    for name in ("pygeoprocessing", "pygeoprocessing.routing", "pygeoprocessing.geoprocessing"):
        logging.getLogger(name).setLevel(logging.WARNING)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as work:
        points = str(Path(work) / "outlet.gpkg")
        source = ogr.GetDriverByName("GPKG").CreateDataSource(points)
        layer = source.CreateLayer("outlet", wgs84(), ogr.wkbPoint)
        feature = ogr.Feature(layer.GetLayerDefn())
        point = ogr.Geometry(ogr.wkbPoint)
        point.AddPoint_2D(*outlet)
        feature.SetGeometry(point)
        layer.CreateFeature(feature)
        feature = layer = source = None                    # write to disk
        target = str(Path(work) / "watershed.gpkg")
        pygeoprocessing.routing.delineate_watersheds_d8(
            (str(converted), 1), points, target, working_dir=work, remove_temp_files=False)
        result = ogr.Open(target)
        parts = ogr.Geometry(ogr.wkbMultiPolygon)
        for item in result.GetLayer():
            geometry = item.GetGeometryRef().Clone()
            if geometry.GetGeometryType() == ogr.wkbPolygon:
                parts.AddGeometry(geometry)
            else:
                for i in range(geometry.GetGeometryCount()):
                    parts.AddGeometry(geometry.GetGeometryRef(i))
        result = item = None
    if parts.GetGeometryCount() == 0:
        raise BasinError("No basin drains to this point")
    basin = parts.UnionCascaded() if parts.GetGeometryCount() > 1 else parts.GetGeometryRef(0).Clone()
    cells = round(basin.GetArea() / (grid.dx * grid.dy))
    moved = math.hypot((outlet[0] - lon) * math.cos(math.radians(lat)), outlet[1] - lat) * DEG_TO_M
    return Delineation(region, (lon, lat), outlet, moved, cells,
                       cells * (grid.dx * DEG_TO_M) ** 2 / 1e6, basin.ExportToWkt())
