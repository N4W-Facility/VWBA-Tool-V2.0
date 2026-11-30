"""Time series used by the methods.

CSV format (header + 4 columns): Year, Month, Day, Value.
MATLAB: Read_TS (App_1), Processing_TS_P.m, Processing_TS_ETP.m, Processing_TS_CS.m.
"""
import csv
from pathlib import Path
from typing import NamedTuple

import numpy as np

from .numeric import nanmean


class TimeSeries(NamedTuple):
    dates: np.ndarray       # datetime64[D]
    values: np.ndarray      # float64
    warnings: list[str]     # values that were replaced by zero


def to_float(text: str) -> float:
    try:
        return float(text)
    except ValueError:
        return float("nan")


def read_time_series(path) -> TimeSeries:
    """Read a series, replacing empty and negative values by zero.

    Raises ValueError if the file does not have the expected format.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    if rows and np.isnan(to_float(rows[0][0])):      # header
        rows = rows[1:]
    if not rows or any(len(r) != 4 for r in rows):
        raise ValueError("The format of the time series is incorrect: 4 columns are required")

    try:
        dates = np.array(
            [f"{int(float(r[0])):04d}-{int(float(r[1])):02d}-{int(float(r[2])):02d}" for r in rows],
            dtype="datetime64[D]",
        )
    except ValueError as exc:
        raise ValueError("The format of the time series is incorrect: invalid date") from exc

    values = np.array([to_float(r[3]) for r in rows])
    warnings = []
    if np.isnan(values).any():
        warnings.append("There are null values in the series. They were replaced by zero.")
        values[np.isnan(values)] = 0
    if (values < 0).any():
        warnings.append("There are negative values in the series. They were replaced by zero.")
        values[values < 0] = 0
    return TimeSeries(dates, values, warnings)


def date_parts(dates):
    """Return (year, month, day) integer arrays of a datetime64 array."""
    days = np.asarray(dates, dtype="datetime64[D]")
    months = days.astype("datetime64[M]")
    year = days.astype("datetime64[Y]").astype(int) + 1970
    month = months.astype(int) % 12 + 1
    day = (days - months).astype(int) + 1
    return year, month, day


def mean_annual_total(dates, values) -> float:
    """Mean of the yearly sums.

    MATLAB: mean(sum(x.*(year(Date)==unique(year(Date))'))). A single NaN makes
    the result NaN, and incomplete years count like complete ones.
    """
    year, _, _ = date_parts(dates)
    values = np.asarray(values, dtype=float).ravel()
    if np.isnan(values).any():
        return float("nan")
    totals = [values[year == y].sum() for y in np.unique(year)]
    return float(np.mean(totals))


def cells_around(coords, low, high, step: float = 0.05) -> np.ndarray:
    """Indices of the coordinates between low and high, widened until there is one."""
    coords = np.asarray(coords).ravel()
    margin = 0.0
    while True:
        idx = np.flatnonzero((coords > low - margin) & (coords < high + margin))
        if idx.size:
            return idx
        margin += step
        if margin > 360:
            raise ValueError("The basin does not overlap the data grid")


def basin_mean_series(lon, lat, data, bbox, step: float = 0.05) -> np.ndarray:
    """Mean series of the grid cells inside the basin bounding box.

    Params:
        lon, lat -- Cell coordinates in the order of the data columns and rows
                    (MATLAB flips the Lat vector stored in P.mat / ETP.mat).
        data     -- Array indexed as [lat, lon, time].
        bbox     -- (min_lon, min_lat, max_lon, max_lat) of the basin.
        step     -- Margin added until at least one cell falls inside.
    """
    ix = cells_around(lon, bbox[0], bbox[2], step)
    iy = cells_around(lat, bbox[1], bbox[3], step)
    cube = np.asarray(data)[np.ix_(iy, ix)]
    valid = ~np.isnan(cube)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(valid, cube, 0).sum(axis=(0, 1)) / valid.sum(axis=(0, 1))


def canopy_storage_series(precipitation, canopy_layer) -> np.ndarray:
    """Daily canopy storage (mm): P times the mean interception (%) of the basin."""
    layer = np.array(canopy_layer, dtype=float)
    layer[layer == 0] = np.nan
    return np.asarray(precipitation, dtype=float) * (nanmean(layer) / 100)


def format_number(x: float, spec: str = "%f") -> str:
    """printf-style formatting that writes NaN and Inf as MATLAB does."""
    if np.isnan(x):
        return "NaN"
    if np.isinf(x):
        return "Inf" if x > 0 else "-Inf"
    return spec % x


def write_time_series(path, dates, values, value_name: str) -> None:
    """Write a series CSV, e.g. value_name='Precipitation (mm)'."""
    year, month, day = date_parts(dates)
    lines = [f"Year,Month,day,{value_name}"]
    lines += [f"{y},{m},{d},{format_number(v)}" for y, m, d, v in zip(year, month, day, values)]
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")
