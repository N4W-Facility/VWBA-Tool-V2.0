"""Basin Curve Numbers.

MATLAB: CN_Without_AgriPrac.m, CN_With_AgriPrac.m, CN_With_CR.m.
"""
import numpy as np

from ..layers import curve_number_layer
from ..methods import method_a1
from ..numeric import matlab_round, nanmean

AGRICULTURAL_RUNOFF_REDUCTION = 0.245


def cn_without_practices(cn_layer) -> float:
    """Mean CN of the basin."""
    return nanmean(cn_layer)


def cn_with_agricultural_practices(precipitation, cn_layer, portfolio) -> float:
    """Mean CN after reducing the runoff of the portfolio pixels by 24.5 %.

    The CN equivalent to the reduced runoff is found for the 95th percentile of
    the rainy days.

    Params:
        precipitation -- Daily precipitation series (mm).
        cn_layer      -- CN per pixel.
        portfolio     -- Layer with 1 where the practices are applied.
    """
    p = np.asarray(precipitation, dtype=float)
    # MATLAB quantile() uses the "hazen" plotting positions
    Pm = np.quantile(p[p > 0], 0.95, method="hazen")

    cn_curve = np.arange(1_000_001) / 10000.0
    q_curve = method_a1(Pm, cn_curve)
    positive = q_curve > 0

    cn = np.array(cn_layer, dtype=float)
    selected = np.asarray(portfolio) == 1
    q = method_a1(Pm, cn[selected]) * (1 - AGRICULTURAL_RUNOFF_REDUCTION)
    # Out of range gives NaN, like MATLAB interp1
    cn[selected] = np.interp(q, q_curve[positive], cn_curve[positive], left=np.nan, right=np.nan)
    return matlab_round(nanmean(cn), 4)


def cn_with_conservation(lulc_bau, soil_group, portfolio, table) -> float:
    """Mean CN when the portfolio land covers replace those of the BaU scenario."""
    lulc = np.array(lulc_bau, dtype=float)
    portfolio = np.asarray(portfolio)
    selected = portfolio > 0
    lulc[selected] = portfolio[selected]
    return nanmean(curve_number_layer(lulc, soil_group, table))
