"""The 300 m UTM grid used for areas and population (MATLAB: reproject2utm).

The grid starts at the south-west corner of the projected pixel centres of the
four corners of the layer. Verified pixel by pixel against MATLAB.
"""
import math

import numpy as np
from osgeo import osr

from .grid import Grid, Source, blocks, wgs84

osr.UseExceptions()
RESOLUTION = 300.0
BLOCK = 512


class UtmGrid:
    def __init__(self, grid: Grid, resolution: float = RESOLUTION):
        lons = [grid.x()[0], grid.x()[-1]]
        lats = [grid.y()[0], grid.y()[-1]]
        center_lon, center_lat = sum(lons) / 2, sum(lats) / 2
        zone = min(60, max(1, math.floor((center_lon + 180) / 6) + 1))
        utm = osr.SpatialReference()
        utm.ImportFromEPSG((32600 if center_lat >= 0 else 32700) + zone)
        utm.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
        forward = osr.CoordinateTransformation(wgs84(), utm)
        self._inverse = osr.CoordinateTransformation(utm, wgs84())
        corners = np.array(forward.TransformPoints([(x, y) for x in lons for y in lats]))
        (x_min, y_min), (x_max, y_max) = corners[:, :2].min(0), corners[:, :2].max(0)
        self.resolution = resolution
        self.cols = math.ceil((x_max - x_min) / resolution) + 1
        self.rows = math.ceil((y_max - y_min) / resolution) + 1
        self.x0 = x_min
        self.y0 = y_min + (self.rows - 1) * resolution          # centre of the first row

    @property
    def pixel_area_m2(self) -> float:
        return self.resolution ** 2

    def blocks(self):
        """(lon, lat) arrays of the pixel centres, block by block."""
        for col, row, width, height in blocks(self.cols, self.rows, BLOCK):
            x = self.x0 + np.arange(col, col + width) * self.resolution
            y = self.y0 - np.arange(row, row + height) * self.resolution
            xx, yy = np.meshgrid(x, y)
            points = np.array(self._inverse.TransformPoints(
                np.column_stack([xx.ravel(), yy.ravel()]).tolist()))
            yield points[:, 0].reshape(xx.shape), points[:, 1].reshape(xx.shape)


def sample(source: Source, lons, lats, bilinear: bool = False) -> np.ndarray:
    """Values of a geographic layer at points (NaN outside).

    Nearest: the pixel that holds the point. Bilinear: between the four pixel
    centres around it, NaN beyond the outer centres (as MATLAB).
    """
    grid = source.grid
    fc = (lons - grid.west) / grid.dx - 0.5
    fr = (grid.north - lats) / grid.dy - 0.5
    if bilinear:
        valid = (fc >= 0) & (fc <= grid.cols - 1) & (fr >= 0) & (fr <= grid.rows - 1)
        c0, r0 = np.floor(fc).astype(np.int64), np.floor(fr).astype(np.int64)
    else:
        c0, r0 = np.floor(fc + 0.5).astype(np.int64), np.floor(fr + 0.5).astype(np.int64)
        valid = (c0 >= 0) & (c0 < grid.cols) & (r0 >= 0) & (r0 < grid.rows)
    out = np.full(lons.shape, np.nan, np.float32)
    if not valid.any():
        return out
    c0, r0, fc, fr = c0[valid], r0[valid], fc[valid], fr[valid]
    first_col, first_row = int(c0.min()), int(r0.min())
    window = source.read(first_col, first_row,
                         int(min(grid.cols, c0.max() + 2) - first_col),
                         int(min(grid.rows, r0.max() + 2) - first_row))
    col, row = c0 - first_col, r0 - first_row
    if not bilinear:
        out[valid] = window[row, col]
        return out
    col1 = np.minimum(col + 1, window.shape[1] - 1)
    row1 = np.minimum(row + 1, window.shape[0] - 1)
    wc, wr = (fc - c0).astype(np.float32), (fr - r0).astype(np.float32)
    out[valid] = (window[row, col] * (1 - wr) * (1 - wc) + window[row, col1] * (1 - wr) * wc
                  + window[row1, col] * wr * (1 - wc) + window[row1, col1] * wr * wc)
    return out
