"""Daily series of a basin from P.mat and ETP.mat (MATLAB: Processing_TS_P.m, _ETP.m).

The files are MATLAB 7.3 (HDF5) with the whole world; only the cells around the
basin are read.
"""
import h5py
import numpy as np

from ..timeseries import basin_mean_series, cells_around
from .database import BasinError

_DAY_MS = 86_400_000


def _dates(file: h5py.File, count: int) -> np.ndarray:
    """The Date variable is a MATLAB datetime: milliseconds kept in "#refs#"."""
    for item in file["#refs#"].values():
        if isinstance(item, h5py.Dataset) and item.dtype == np.float64 \
                and item.size == count and count > 1:
            values = item[()].ravel()
            if np.all(np.diff(values) == _DAY_MS):
                return values.astype("datetime64[ms]").astype("datetime64[D]")
    raise BasinError(f"The daily dates of {file.filename} could not be read")


def basin_series(path, bbox) -> tuple[np.ndarray, np.ndarray]:
    """(dates, mean daily values) of the grid cells inside bbox.

    bbox -- (min_lon, min_lat, max_lon, max_lat) of the basin.
    """
    with h5py.File(path, "r") as file:
        lon = file["Lon"][()].ravel()
        lat = file["Lat"][()].ravel()[::-1]        # MATLAB flips it
        data = file["Data"]                        # stored as [time, lon, lat]
        ix = cells_around(lon, bbox[0], bbox[2])
        iy = cells_around(lat, bbox[1], bbox[3])
        block = data[:, ix[0]:ix[-1] + 1, iy[0]:iy[-1] + 1].transpose(2, 1, 0)
        values = basin_mean_series(lon[ix[0]:ix[-1] + 1], lat[iy[0]:iy[-1] + 1], block, bbox)
        return _dates(file, data.shape[0]), values
