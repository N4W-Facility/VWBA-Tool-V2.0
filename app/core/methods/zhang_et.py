"""Zhang et al. annual evapotranspiration (MATLAB: ETP_Zhang.m)."""
import numpy as np


def etp_zhang(P, f):
    """Mean annual evapotranspiration from precipitation and forest fraction.

    Params:
        P -- Mean annual precipitation (mm).
        f -- Fraction of the basin covered by forest (0 to 1).

    Returns:
        ET -- Evapotranspiration (mm). NaN if P is zero, as in MATLAB.
    """
    P = np.asarray(P, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        part1 = 1 + (2 * (1410.0 / P))
        part2 = 1 + (2 * (1410.0 / P)) + (P / 1410.0)
        part3 = 1 + (0.5 * (1100.0 / P))
        part4 = 1 + (0.5 * (1100.0 / P)) + (P / 1100.0)
        ET = ((f * (part1 / part2)) + ((1 - f) * (part3 / part4))) * P
    return float(ET) if ET.ndim == 0 else ET
