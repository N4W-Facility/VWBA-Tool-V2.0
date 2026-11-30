"""Grids in geographic coordinates and block-wise reading, to work with any basin size.

Nothing here loads a whole regional layer: only the window under each block.
"""
from typing import NamedTuple

import numpy as np
from osgeo import gdal, osr

gdal.UseExceptions()

BLOCK = 1024                     # pixels per side processed at a time
CREATE = ("TILED=YES", "BLOCKXSIZE=256", "BLOCKYSIZE=256", "COMPRESS=DEFLATE", "BIGTIFF=IF_SAFER")


class Grid(NamedTuple):
    west: float                  # left edge of the first column
    north: float                 # upper edge of the first row
    dx: float                    # pixel width (degrees)
    dy: float                    # pixel height (degrees, positive)
    cols: int
    rows: int

    @classmethod
    def of(cls, dataset) -> "Grid":
        x0, dx, rx, y0, ry, dy = dataset.GetGeoTransform()
        if rx or ry or dx <= 0 or dy >= 0:
            raise ValueError("Only north-up layers are supported")
        return cls(x0, y0, dx, -dy, dataset.RasterXSize, dataset.RasterYSize)

    @property
    def transform(self):
        return (self.west, self.dx, 0.0, self.north, 0.0, -self.dy)

    def window(self, col: int, row: int, cols: int, rows: int) -> "Grid":
        return Grid(self.west + col * self.dx, self.north - row * self.dy,
                    self.dx, self.dy, cols, rows)

    def covering(self, west, south, east, north) -> tuple[int, int, int, int]:
        """(col, row, cols, rows) of the pixels that touch a box, inside the grid."""
        col0 = max(0, int(np.floor((west - self.west) / self.dx)))
        row0 = max(0, int(np.floor((self.north - north) / self.dy)))
        col1 = min(self.cols, int(np.ceil((east - self.west) / self.dx)))
        row1 = min(self.rows, int(np.ceil((self.north - south) / self.dy)))
        return col0, row0, max(0, col1 - col0), max(0, row1 - row0)

    def x(self, col=0, count=None) -> np.ndarray:
        """Longitudes of the pixel centres."""
        return self.west + (np.arange(col, col + (self.cols if count is None else count)) + .5) * self.dx

    def y(self, row=0, count=None) -> np.ndarray:
        """Latitudes of the pixel centres."""
        return self.north - (np.arange(row, row + (self.rows if count is None else count)) + .5) * self.dy


def blocks(cols: int, rows: int, size: int = BLOCK):
    """(col, row, width, height) of the blocks that cover a grid."""
    for row in range(0, rows, size):
        for col in range(0, cols, size):
            yield col, row, min(size, cols - col), min(size, rows - row)


def wgs84() -> osr.SpatialReference:
    reference = osr.SpatialReference()
    reference.ImportFromEPSG(4326)
    reference.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    return reference


def create(path, grid: Grid, data_type=gdal.GDT_Float32):
    """New tiled GeoTIFF on a grid."""
    dataset = gdal.GetDriverByName("GTiff").Create(
        str(path), grid.cols, grid.rows, 1, data_type, list(CREATE))
    dataset.SetGeoTransform(grid.transform)
    dataset.SetSpatialRef(wgs84())
    return dataset


class Source:
    """A regional layer, read only where it is needed. No data becomes NaN."""

    def __init__(self, path):
        self.dataset = gdal.Open(str(path))
        reference = self.dataset.GetSpatialRef()
        if reference is not None and not reference.IsGeographic():
            raise ValueError(f"{path.name} is not in geographic coordinates")
        self.grid = Grid.of(self.dataset)
        self.nodata = self.dataset.GetRasterBand(1).GetNoDataValue()

    def read(self, col: int, row: int, cols: int, rows: int) -> np.ndarray:
        band = self.dataset.GetRasterBand(1)
        raw = band.ReadAsArray(col, row, cols, rows)
        data = raw.astype(np.float32)            # single precision, as MATLAB
        if self.nodata is not None:
            data[raw == np.array(self.nodata).astype(raw.dtype)] = np.nan
        return data

    def at(self, lons: np.ndarray, lats: np.ndarray, change=None) -> np.ndarray:
        """Nearest value at every pixel of a block given by its centre coordinates.

        change -- optional function applied to the source values before sampling.
        """
        cols = np.floor((lons - self.grid.west) / self.grid.dx).astype(np.int64)
        rows = np.floor((self.grid.north - lats) / self.grid.dy).astype(np.int64)
        in_cols = (cols >= 0) & (cols < self.grid.cols)
        in_rows = (rows >= 0) & (rows < self.grid.rows)
        out = np.full((rows.size, cols.size), np.nan, np.float32)
        if not (in_cols.any() and in_rows.any()):
            return out
        c0, c1 = cols[in_cols].min(), cols[in_cols].max() + 1
        r0, r1 = rows[in_rows].min(), rows[in_rows].max() + 1
        window = self.read(int(c0), int(r0), int(c1 - c0), int(r1 - r0))
        if change is not None:
            window = change(window)
        out[np.ix_(in_rows, in_cols)] = window[np.ix_(rows[in_rows] - r0, cols[in_cols] - c0)]
        return out
