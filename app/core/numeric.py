"""Numeric helpers that reproduce MATLAB behaviour where numpy differs.

Raster layers are 2-D arrays with NaN outside the basin. Keep them in their
original dtype (usually float32): MATLAB works in single precision with them.
"""
import numpy as np

DEG_TO_M = 110567.0
"""Metres per degree used by the MATLAB tool to get pixel areas (no longer used for areas)."""

_WGS84_A = 6378137.0                    # semi-major axis [m]
_WGS84_F = 1 / 298.257223563            # flattening [-]


def matlab_round(x, decimals: int = 0):
    """MATLAB round(): halves go away from zero (numpy rounds them to even)."""
    factor = 10.0 ** decimals
    x = np.asarray(x, dtype=float)
    result = np.sign(x) * np.floor(np.abs(x) * factor + 0.5) / factor
    return float(result) if result.ndim == 0 else result


def nanmean(x, weights=None) -> float:
    """mean(x(:),'omitnan'). Returns NaN, without warnings, if there is no data.

    weights -- Optional area of each pixel (same shape as x or broadcastable,
               e.g. one value per row from raster.cell_areas). Corrected
               (docs/estado.md): MATLAB averages pixels of different area as if
               they were equal; with weights the mean is weighted by area.
    """
    x = np.asarray(x, dtype=float)
    valid = ~np.isnan(x)
    if not valid.any():
        return float("nan")
    if weights is None:
        return float(x[valid].mean())
    w = np.broadcast_to(np.asarray(weights, dtype=float), x.shape)[valid]
    return float(np.sum(x[valid] * w) / np.sum(w))


def nansum(x) -> float:
    """sum(x(:),'omitnan')."""
    return float(np.nansum(np.asarray(x, dtype=float)))


def pixel_area_deg(cellsize_deg: float) -> float:
    """Area (m2) of a square pixel as the MATLAB tool computes it: (size * 110 567 m)^2.

    Kept to reproduce MATLAB in the tests. The app uses cell_areas_m2: this
    value ignores that a degree of longitude shrinks with the latitude.
    """
    return (cellsize_deg * DEG_TO_M) ** 2


def _authalic_q(lat_deg):
    """q(phi) of the WGS84 ellipsoid: the area from the equator to phi is pi * b^2 * q."""
    e2 = _WGS84_F * (2 - _WGS84_F)
    e = np.sqrt(e2)
    s = np.sin(np.radians(lat_deg))
    return s / (1 - e2 * s * s) + np.log((1 + e * s) / (1 - e * s)) / (2 * e)


def cell_areas_m2(lat_north, lat_south, width_deg: float) -> np.ndarray:
    """Real area (m2) on the WGS84 ellipsoid of cells between two latitudes.

    Params:
        lat_north, lat_south -- Edges of each cell (degrees), arrays of equal shape.
        width_deg            -- Width of the cells in longitude (degrees).
    A cell of 30" is about 0.86 km2 at the equator and half of it at 60 degrees.
    """
    b2 = (_WGS84_A * (1 - _WGS84_F)) ** 2
    dq = np.abs(_authalic_q(np.asarray(lat_north, float)) - _authalic_q(np.asarray(lat_south, float)))
    return b2 / 2 * np.radians(width_deg) * dq
