"""Numeric helpers that reproduce MATLAB behaviour where numpy differs.

Raster layers are 2-D arrays with NaN outside the basin. Keep them in their
original dtype (usually float32): MATLAB works in single precision with them.
"""
import numpy as np

DEG_TO_M = 110567.0
"""Metres per degree used by the MATLAB tool to get pixel areas."""


def matlab_round(x, decimals: int = 0):
    """MATLAB round(): halves go away from zero (numpy rounds them to even)."""
    factor = 10.0 ** decimals
    x = np.asarray(x, dtype=float)
    result = np.sign(x) * np.floor(np.abs(x) * factor + 0.5) / factor
    return float(result) if result.ndim == 0 else result


def nanmean(x) -> float:
    """mean(x(:),'omitnan'). Returns NaN, without warnings, if there is no data."""
    x = np.asarray(x, dtype=float)
    valid = x[~np.isnan(x)]
    return float(valid.mean()) if valid.size else float("nan")


def nansum(x) -> float:
    """sum(x(:),'omitnan')."""
    return float(np.nansum(np.asarray(x, dtype=float)))


def pixel_area_deg(cellsize_deg: float) -> float:
    """Area (m2) of a square pixel given its size in degrees."""
    return (cellsize_deg * DEG_TO_M) ** 2
