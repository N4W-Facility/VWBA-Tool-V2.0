"""Area of lakes and wetlands of a basin from the wetland density layer.

The database layer Wetlands/Wetland_<REGION>.tif (built by tools/build_wetlands.py
from GLWD v2.0) holds, at 15", the percentage x 100 of each cell covered by
wetlands (uint16, 0-10000; 65535 = no data). The area of the basin is

    area [m2] = sum over the cells whose centre is in the basin of
                (percentage x 100 / 10 000) x real area of the cell [m2]

It is read block by block on the grid of the layer itself, without resampling.
"""
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr

from ..numeric import cell_areas_m2
from .grid import BLOCK, Grid, blocks, wgs84

gdal.UseExceptions()

WETLAND_BASIS = "glwd2"
"""basin["lakes_basis"] of projects whose wetland area comes from the density layer."""
FULL = 10000                     # stored value of a cell fully covered
NODATA = 65535


def wetland_area_m2(path, geometry) -> float:
    """Area (m2) of lakes and wetlands inside a basin polygon (WGS 84)."""
    dataset = gdal.Open(str(path))
    band = dataset.GetRasterBand(1)
    region = Grid.of(dataset)
    west, east, south, north = geometry.GetEnvelope()
    col, row, cols, rows = region.covering(west, south, east, north)
    if not cols or not rows:
        return 0.0
    grid = region.window(col, row, cols, rows)
    mask = _mask(grid, geometry)
    total = 0.0
    for c, r, w, h in blocks(grid.cols, grid.rows, BLOCK):
        inside = mask.GetRasterBand(1).ReadAsArray(c, r, w, h) == 1
        if not inside.any():
            continue
        values = band.ReadAsArray(col + c, row + r, w, h)
        use = inside & (values != NODATA)
        edges = grid.north - (r + np.arange(h + 1)) * grid.dy
        areas = cell_areas_m2(edges[:-1], edges[1:], grid.dx)[:, None]
        total += float((np.where(use, values, 0) / FULL * areas).sum())
    return total


def _mask(grid: Grid, geometry):
    """In-memory raster with 1 in the cells whose centre is inside the polygon."""
    mask = gdal.GetDriverByName("MEM").Create("", grid.cols, grid.rows, 1, gdal.GDT_Byte)
    mask.SetGeoTransform(grid.transform)
    mask.SetSpatialRef(wgs84())
    source = ogr.GetDriverByName("MEM").CreateDataSource("")
    layer = source.CreateLayer("basin", wgs84(), geometry.GetGeometryType())
    feature = ogr.Feature(layer.GetLayerDefn())
    feature.SetGeometry(geometry)
    layer.CreateFeature(feature)
    gdal.RasterizeLayer(mask, [1], layer, burn_values=[1])
    return mask


def update_saved_project(project, database_root) -> bool:
    """Wetland area of a project made before the density layer. True if it changed.

    Needs the database (with Wetlands/) and the basin polygon of the project.
    """
    from .build import saved_basin
    from .database import BasinDatabase

    if project.basin.get("lakes_basis") == WETLAND_BASIS or database_root is None:
        return False
    path = BasinDatabase(database_root).path("Wetlands", project.basin.get("region", ""))
    if not Path(path).is_file():
        return False
    geometry, _ = saved_basin(project.folder)
    if geometry is None:
        return False
    project.basin["lakes_area_m2"] = wetland_area_m2(path, geometry)
    project.basin["lakes_basis"] = WETLAND_BASIS
    return True
