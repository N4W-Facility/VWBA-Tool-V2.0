"""Zhang et al. annual evapotranspiration (MATLAB: ETP_Zhang.m).

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# Mean annual evapotranspiration of a basin as the weighted mean of the
# forest curve and the non-forest (grass) curve of Zhang et al., weights
# being the forest fraction f and 1 - f.
#   ET/P = (1 + w*PET/P) / (1 + w*PET/P + P/PET)
#   forest     : w = 2.0, PET = 1410 mm
#   non-forest : w = 0.5, PET = 1100 mm
# Following the volumetric benefits guide (A-2), ET is estimated with the
# equation of Zhang et al. (2001). P comes from the daily precipitation and
# f from the canopy database (DataBase.xlsx, sheet Params_Methods;
# config/knowledge/tool/parameters.md). The MATLAB file has no header.
#
# -------------------------------------------------------------------------
#                               REFERENCES
# -------------------------------------------------------------------------
# Zhang, L., Dawes, W. R., & Walker, G. R. (2001). Response of mean annual
# evapotranspiration to vegetation changes at catchment scale. Water
# Resources Research, 37(3), 701-708.
#
# -------------------------------------------------------------------------
#                                INPUTS
# -------------------------------------------------------------------------
#   P   [mm] : Mean annual precipitation
#   f   [-]  : Forest fraction of the basin (0 to 1)
#
# -------------------------------------------------------------------------
#                                OUTPUTS
# -------------------------------------------------------------------------
#   ET  [mm] : Mean annual evapotranspiration
"""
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
    # P = 0 gives Inf/NaN as in MATLAB; numpy must not warn about it
    with np.errstate(divide="ignore", invalid="ignore"):
        # Forest curve: numerator and denominator of ET/P (w = 2, PET = 1410 mm)
        part1 = 1 + (2 * (1410.0 / P))
        part2 = 1 + (2 * (1410.0 / P)) + (P / 1410.0)
        # Non-forest curve: numerator and denominator of ET/P (w = 0.5, PET = 1100 mm)
        part3 = 1 + (0.5 * (1100.0 / P))
        part4 = 1 + (0.5 * (1100.0 / P)) + (P / 1100.0)
        # Evapotranspiration [mm]: forest and non-forest curves weighted by
        # f and 1 - f, times P
        ET = ((f * (part1 / part2)) + ((1 - f) * (part3 / part4))) * P
    return float(ET) if ET.ndim == 0 else ET
