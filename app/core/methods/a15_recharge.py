"""Appendix A-15: recharge and seasonal soil water storage (MATLAB: Method_A15.m).

Daily soil water balance of one soil layer, with the evapotranspiration and the
percolation of SWAT (Neitsch et al. 2011), the model the appendix refers to.

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# Estimates the seasonal water availability for a basin as described in
# Appendix A-15: Increased recharge and seasonal water availability method.
#
# Corrected (docs/estado.md, approved 2026-12-09). MATLAB took the whole
# potential ET every day, also from a dry soil, and set the soil to 0 when it
# went negative; subtracted the canopy storage on top of that ET; recharged all
# the water of the day when the soil was saturated; and only percolated on days
# with infiltration. The balance did not close (about 135 mm/yr were created
# in Project_Dummy). Each day now:
#   1. Pnet = P - CS enters the soil, less the runoff Q (computed from Pnet).
#   2. Actual ET = (PET - CS) x water stress, never below the wilting point:
#      the canopy storage evaporates first, from the same demand.
#   3. Water above saturation recharges.
#   4. Water above field capacity percolates: (Sw - FC) x (1 - exp(-1/TT)),
#      TT = (Smax - FC) / Ks days (SWAT).
# The soil starts at the state reached after running the first year (spin-up).
#
# -------------------------------------------------------------------------
#                                INPUTS
# -------------------------------------------------------------------------
#    P    [mm]   : Precipitation time series
#    ET   [mm]   : Potential evapotranspiration time series
#    CS   [mm]   : Canopy storage time series
#    Q    [mm]   : Runoff time series, from the net precipitation P - CS
#    Smax [mm]   : Soil water content at saturation
#    FC   [mm]   : Soil water content at field capacity
#    PWP  [mm]   : Soil water content at permanent wilting point
#    Ks   [mm/d] : Saturation hydraulic conductivity
#
# -------------------------------------------------------------------------
#                                OUTPUTS
# -------------------------------------------------------------------------
#    R    [mm]   : Recharge time series
#    Sw   [mm]   : Soil water content time series (end of each day)
#    AET  [mm]   : Actual evapotranspiration from the soil (without CS)
#
# -------------------------------------------------------------------------
#                               REFERENCES
# -------------------------------------------------------------------------
#    Neitsch, S.L., J.G. Arnold, J.R. Kiniry, and J.R. Williams. 2011. Soil
#    and Water Assessment Tool Theoretical Documentation Version 2009. Texas
#    Water Resources Institute. Sections 2:2.3 (evaporation) and 2:3.2
#    (percolation).
#    Allen, R.G., Pereira, L.S., Raes, D., & Smith, M. (1998). FAO Irrigation
#    and Drainage Paper 56, chapter 8 (water stress coefficient).
"""
import numpy as np

SPIN_UP_DAYS = 365


def _balance(P, ET, CS, Q, Smax, FC, PWP, Ks, Sw0):
    net = P - CS - Q                       # water that reaches the soil
    demand = np.maximum(ET - CS, 0.0)      # ET left after the canopy storage evaporates
    drain = 1.0 - np.exp(-Ks / (Smax - FC)) if Smax > FC else 1.0
    R, Sw, AET = np.zeros(P.size), np.zeros(P.size), np.zeros(P.size)
    s = Sw0
    for i in range(P.size):
        s = s + net[i]
        stress = min(max((s - PWP) / (FC - PWP), 0.0), 1.0) if FC > PWP else float(s > PWP)
        et = min(demand[i] * stress, max(s - PWP, 0.0))
        s -= et
        r = max(s - Smax, 0.0)
        s -= r
        if s > FC:
            d = (s - FC) * drain
            r += d
            s -= d
        R[i], Sw[i], AET[i] = r, s, et
    return R, Sw, AET


def method_a15(P, ET, CS, Q, Smax, FC, PWP, Ks, spin_up=True):
    """Run the daily soil water balance.

    Params:
        P, ET, CS, Q -- Daily series (mm): precipitation, potential evapotranspiration,
                        canopy storage and runoff (from P - CS). Same length.
        Smax         -- Soil water content at saturation (mm).
        FC           -- Field capacity (mm).
        PWP          -- Permanent wilting point (mm).
        Ks           -- Saturated hydraulic conductivity (mm/d).
        spin_up      -- Start from the soil water reached after the first year (True)
                        or from field capacity (False, for short worked examples).

    Returns:
        (R, Sw, AET) -- Recharge, soil water content and actual evapotranspiration
                        from the soil (mm). Each day P = CS + AET + Q + R + change of Sw.
    """
    P, ET, CS, Q = (np.nan_to_num(np.asarray(v, dtype=float).ravel()) for v in (P, ET, CS, Q))
    if not P.size == ET.size == CS.size == Q.size:
        raise ValueError("P, ET, CS and Q must have the same length")
    if not PWP <= FC <= Smax:
        raise ValueError("Invalid soil parameters: they must be wilting point <= field capacity "
                         "<= saturation")
    if not spin_up:
        return _balance(P, ET, CS, Q, Smax, FC, PWP, Ks, FC)
    # Spin-up: the first year from field capacity gives the initial soil water
    first = slice(0, min(SPIN_UP_DAYS, P.size))
    _, warm, _ = _balance(P[first], ET[first], CS[first], Q[first], Smax, FC, PWP, Ks, FC)
    start = warm[-1] if warm.size else FC
    return _balance(P, ET, CS, Q, Smax, FC, PWP, Ks, start)
