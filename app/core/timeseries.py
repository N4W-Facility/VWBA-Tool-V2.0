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
    for wrong, what in ((np.isnan(values), "no value"), (values < 0, "a negative value")):
        if wrong.any():
            warnings.append(f"{Path(path).stem}: {wrong.sum()} of {values.size} days have {what}; "
                            "they are counted as zero.")
            values[wrong] = 0
    return TimeSeries(dates, values, warnings)


def check_series_file(path) -> TimeSeries:
    """Check a series chosen by the user; it must have the format of the project series.

    That format (02-Biophysic/P.csv): a header row, then one row per day with
    year, month, day and a value >= 0, days consecutive and in order. Stricter
    than read_time_series (MATLAB: Read_TS), which is still the one used to calculate.

    Raises ValueError saying what is wrong.
    """
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.reader(f) if any(c.strip() for c in r)]
    if not rows or not np.isnan(to_float(rows[0][0])):
        raise ValueError("the first row must be the header (Year, Month, day, value)")
    rows = rows[1:]
    if not rows:
        raise ValueError("it has no data rows")
    for number, row in enumerate(rows, start=2):
        if len(row) != 4:
            raise ValueError(f"row {number} has {len(row)} columns; 4 are required")
        numbers = [to_float(c) for c in row]
        if any(np.isnan(numbers)):
            raise ValueError(f"row {number} has an empty or non-numeric value")
        if numbers[3] < 0:
            raise ValueError(f"row {number} has a negative value")
        if any(v != int(v) for v in numbers[:3]):
            raise ValueError(f"row {number}: year, month and day must be whole numbers")
    dates = []
    for number, row in enumerate(rows, start=2):
        year, month, day = (int(float(c)) for c in row[:3])
        try:
            dates.append(np.datetime64(f"{year:04d}-{month:02d}-{day:02d}", "D"))
        except ValueError:
            raise ValueError(f"row {number} has an invalid date ({year}, {month}, {day})") from None
    dates = np.array(dates, dtype="datetime64[D]")
    steps = np.diff(dates).astype(int)
    if (steps != 1).any():
        i = int(np.flatnonzero(steps != 1)[0])
        what = "is repeated or out of order" if steps[i] < 1 else f"is followed by {dates[i + 1]}: missing days"
        raise ValueError(f"the date {dates[i]} {what}")
    return TimeSeries(dates, np.array([float(r[3]) for r in rows]), [])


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
        lon, lat -- Cell coordinates in the order of the data columns and rows.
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


def canopy_storage_series(precipitation, canopy_layer, weights=None) -> np.ndarray:
    """Daily canopy storage (mm): P times the mean interception (%) of the basin.

    weights -- Optional real pixel areas: mean weighted by area (docs/estado.md).
    """
    layer = np.array(canopy_layer, dtype=float)
    layer[layer == 0] = np.nan
    return np.asarray(precipitation, dtype=float) * (nanmean(layer, weights) / 100)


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
