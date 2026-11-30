"""Location map of the basin for the report (MATLAB: App_3, Basin.png)."""
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from osgeo import gdal

from ..maps import project_vectors, shade
from ..numeric import DEG_TO_M
from .grid import Source

gdal.UseExceptions()
MAX_PIXELS = 900


def save_basin_figure(path, dem_path, basins_folder, geometry, point) -> None:
    """Shaded relief around the basin with its boundary, rivers and outlet point.

    dem_path -- Regional elevation layer: only the window of the map is read.
    """
    west, east, south, north = geometry.GetEnvelope()
    margin = 0.08 * max(east - west, north - south)
    box = (min(west, point[0]) - margin, min(south, point[1]) - margin,
           max(east, point[0]) + margin, max(north, point[1]) + margin)
    source = Source(dem_path)
    col, row, cols, rows = source.grid.covering(*box)
    window = source.grid.window(col, row, cols, rows)
    scale = max(1.0, max(cols, rows) / MAX_PIXELS)
    dem = source.dataset.GetRasterBand(1).ReadAsArray(
        col, row, cols, rows, buf_xsize=max(1, round(cols / scale)),
        buf_ysize=max(1, round(rows / scale)), buf_type=gdal.GDT_Float32)
    figure = Figure(figsize=(8, 7), dpi=120)
    axes = figure.subplots()
    axes.imshow(shade(dem, window.dx * scale * DEG_TO_M),
                extent=(window.west, window.west + window.dx * cols,
                        window.north - window.dy * rows, window.north),
                interpolation="bilinear")
    vectors = project_vectors(basins_folder.parent)
    axes.add_collection(LineCollection(vectors["rivers"], colors="#2a78d6", linewidths=0.9))
    axes.add_collection(LineCollection(vectors["basin"], colors="#00a3a3", linewidths=1.8))
    axes.plot(*point, "o", color="#d11a2a", markeredgecolor="black", markersize=6)
    axes.set_xlim(box[0], box[2])
    axes.set_ylim(box[1], box[3])
    axes.set_aspect(1 / np.cos(np.radians((south + north) / 2)))
    axes.set_xlabel("Longitude")
    axes.set_ylabel("Latitude")
    axes.ticklabel_format(useOffset=False)
    figure.tight_layout()
    figure.savefig(path)
