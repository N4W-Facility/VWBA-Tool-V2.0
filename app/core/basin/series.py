"""Daily series of a basin from the yearly netCDF files of the database (MATLAB: Processing_TS_P.m, _ETP.m).

<DATABASE>/P/Daily/P_YYYY.nc and <DATABASE>/ETP/Daily/ETP_YYYY.nc are built by
tools/build_climate.py from the original sources (docs/datos.md): variable "value"
(time, lat, lon) in mm/day, chunked by whole year x 32 x 32 cells, so only the
chunks around the basin are read.

Each cell weighs the real area of the basin inside it (docs/estado.md); MATLAB
averaged the cells whose centre falls in the bounding box of the basin, all alike
(timeseries.basin_mean_series, kept for the comparison with MATLAB).
"""
from pathlib import Path

import h5py
import numpy as np
from osgeo import ogr

from ..numeric import cell_areas_m2
from .database import BasinError

EPOCH = np.datetime64("1900-01-01")


def daily_files(folder) -> list[Path]:
    """Yearly files of a variable, in time order."""
    return sorted(Path(folder).glob("*_[0-9][0-9][0-9][0-9].nc"))


def _box(west, south, east, north):
    ring = ogr.Geometry(ogr.wkbLinearRing)
    for x, y in ((west, south), (east, south), (east, north), (west, north), (west, south)):
        ring.AddPoint_2D(x, y)
    box = ogr.Geometry(ogr.wkbPolygon)
    box.AddGeometry(ring)
    return box


def _spans(centres, low, high):
    """First and last index of the cells (given by their centres) that overlap [low, high]."""
    half = abs(float(centres[1] - centres[0])) / 2
    idx = np.flatnonzero((centres + half > low) & (centres - half < high))
    if not idx.size:
        raise BasinError("The basin is outside the grid of the daily series")
    return slice(idx.min(), idx.max() + 1)


def basin_weights(lon, lat, step, geometry) -> np.ndarray:
    """Real area (m2) of the basin inside each cell, shape (len(lat), len(lon)).

    lon, lat -- Cell centres.
    step     -- (dx, dy) cell size in degrees. The share of each cell covered by the basin is measured in
    degrees, which is exact enough within one cell, and multiplied by its real area.
    """
    dx, dy = step
    weights = np.zeros((len(lat), len(lon)))
    for i, y in enumerate(lat):
        real = float(cell_areas_m2(y + dy / 2, y - dy / 2, dx))
        for j, x in enumerate(lon):
            cell = _box(x - dx / 2, y - dy / 2, x + dx / 2, y + dy / 2)
            if geometry.Intersects(cell):
                weights[i, j] = geometry.Intersection(cell).GetArea() / (dx * dy) * real
    return weights


def weighted_series(block, weights) -> np.ndarray:
    """Daily mean of block [time, lat, lon] weighted by area; cells without data that day are left out."""
    valid = ~np.isnan(block)
    total = (np.where(valid, block, 0) * weights).sum(axis=(1, 2))
    covered = (valid * weights).sum(axis=(1, 2))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(covered > 0, total / covered, np.nan)


def basin_series(folder, geometry) -> tuple[np.ndarray, np.ndarray]:
    """(dates, daily values) of the basin: mean of the cells weighted by the basin area in each.

    folder   -- P/Daily or ETP/Daily of the database.
    geometry -- OGR polygon of the basin, in longitude and latitude.
    """
    files = daily_files(folder)
    if not files:
        raise BasinError(f"The database has no daily series in {folder}")
    west, east, south, north = geometry.GetEnvelope()
    dates, values, weights = [], [], None
    for path in files:
        with h5py.File(path, "r") as file:
            lon, lat = file["lon"][()], file["lat"][()]
            cols, rows = _spans(lon, west, east), _spans(lat, south, north)
            if weights is None:
                step = abs(float(lon[1] - lon[0])), abs(float(lat[1] - lat[0]))
                weights = basin_weights(lon[cols], lat[rows], step, geometry)
                if not weights.any():
                    raise BasinError("The basin does not overlap the grid of the daily series")
            block = file["value"][:, rows, cols].astype(float)                # [time, lat, lon]
            values.append(weighted_series(block, weights))
            dates.append(EPOCH + file["time"][()].astype("timedelta64[D]"))
    dates = np.concatenate(dates)
    if np.any(np.diff(dates) != np.timedelta64(1, "D")):
        raise BasinError(f"The daily series in {folder} have missing or repeated days")
    return dates, np.concatenate(values)
