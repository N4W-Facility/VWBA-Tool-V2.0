"""Daily series of a basin from the yearly netCDF files of the database (MATLAB: Processing_TS_P.m, _ETP.m).

<DATABASE>/P/Daily/P_YYYY.nc and <DATABASE>/ETP/Daily/ETP_YYYY.nc are built by
tools/build_climate.py from the original sources (docs/datos.md): variable "value"
(time, lat, lon) in mm/day, chunked by whole year x 32 x 32 cells, so only the
chunks around the basin are read.
"""
from pathlib import Path

import h5py
import numpy as np

from ..timeseries import basin_mean_series, cells_around
from .database import BasinError

EPOCH = np.datetime64("1900-01-01")


def daily_files(folder) -> list[Path]:
    """Yearly files of a variable, in time order."""
    return sorted(Path(folder).glob("*_[0-9][0-9][0-9][0-9].nc"))


def basin_series(folder, bbox) -> tuple[np.ndarray, np.ndarray]:
    """(dates, mean daily values) of the grid cells inside bbox.

    folder -- P/Daily or ETP/Daily of the database.
    bbox   -- (min_lon, min_lat, max_lon, max_lat) of the basin.
    """
    files = daily_files(folder)
    if not files:
        raise BasinError(f"The database has no daily series in {folder}")
    dates, values = [], []
    for path in files:
        with h5py.File(path, "r") as file:
            lon, lat = file["lon"][()], file["lat"][()]
            ix = cells_around(lon, bbox[0], bbox[2])
            iy = cells_around(lat, bbox[1], bbox[3])
            rows, cols = slice(iy.min(), iy.max() + 1), slice(ix.min(), ix.max() + 1)
            block = file["value"][:, rows, cols].astype(float).transpose(1, 2, 0)   # [lat, lon, time]
            values.append(basin_mean_series(lon[cols], lat[rows], block, bbox))
            dates.append(EPOCH + file["time"][()].astype("timedelta64[D]"))
    dates = np.concatenate(dates)
    if np.any(np.diff(dates) != np.timedelta64(1, "D")):
        raise BasinError(f"The daily series in {folder} have missing or repeated days")
    return dates, np.concatenate(values)
