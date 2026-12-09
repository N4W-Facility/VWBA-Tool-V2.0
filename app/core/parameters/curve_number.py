"""Basin Curve Numbers.

MATLAB: CN_Without_AgriPrac.m, CN_With_AgriPrac.m, CN_With_CR.m.

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# Average Curve Number of the basin ("Global Database" buttons of A-1):
#   - cn_without_practices           : current condition (CN.tif)
#   - cn_with_agricultural_practices : no-tillage on the agricultural
#                                      portfolio (-24.5 % of runoff)
#   - cn_with_conservation           : land cover of the conservation and
#                                      restoration portfolio (CN.csv table)
#
# -------------------------------------------------------------------------
#                               REFERENCES
# -------------------------------------------------------------------------
# Sun, Y., Zeng, Y., Shi, Q., Pan, X., & Huang, S. (2015). No-tillage
# controls on runoff: A meta-analysis. Soil and Tillage Research, 153, 1-6.
# https://www.sciencedirect.com/science/article/pii/S0167198715000884
"""
import numpy as np

from ..layers import curve_number_layer
from ..methods import method_a1
from ..numeric import matlab_round, nanmean

# Runoff reduction by no-tillage [Ad]. Sun et al. (2015) report an
# effectiveness of 21.9 % to 27.2 %: the tool takes the average, 24.5 %
# (DataBase.xlsx, sheet Params_Methods; config/knowledge/tool/parameters.md)
AGRICULTURAL_RUNOFF_REDUCTION = 0.245


def cn_without_practices(cn_layer, weights=None) -> float:
    """Mean CN of the basin.

    # INPUTS
    #   cn_layer [Ad] : Curve Number per pixel (project CN.tif)
    # OUTPUTS
    #   CN_avg   [Ad] : Average curve number, NaN pixels ignored
    """
    # Average curve number [Ad]. Not rounded: MATLAB has the round(...,4)
    # commented out in CN_Without_AgriPrac.m
    # weights: real pixel areas, see numeric.nanmean
    return nanmean(cn_layer, weights)


def cn_with_agricultural_practices(precipitation, cn_layer, portfolio, weights=None) -> float:
    """Mean CN after reducing the runoff of the portfolio pixels by 24.5 %.

    The CN equivalent to the reduced runoff is found for the 95th percentile of
    the rainy days.

    Params:
        precipitation -- Daily precipitation series (mm).
        cn_layer      -- CN per pixel.
        portfolio     -- Layer with 1 where the practices are applied.

    # According to Sun et al. (2015), the effectiveness of no-tillage (NT) in
    # reducing surface runoff is between 21.9 % and 27.2 %. For the purposes
    # of the tool, an average value of 24.5 % is considered. The CN with
    # activities is estimated as the value that generates a 24.5 % reduction
    # in runoff with a precipitation equal to the 95 % percentile of the
    # global precipitation time series.
    #
    # INPUTS
    #   precipitation [mm] : Daily precipitation series (project P.csv)
    #   cn_layer      [Ad] : Curve Number per pixel (project CN.tif)
    #   portfolio     [-]  : 1 = pixel with practices (Portfolio_AgriPrac.tif)
    # OUTPUTS
    #   CN_avg        [Ad] : Average curve number, rounded to 4 decimals
    """
    # Precipitation [mm]
    p = np.asarray(precipitation, dtype=float)
    # Design precipitation [mm]: 95 % percentile of the rainy days (P > 0).
    # MATLAB quantile() uses the "hazen" plotting positions
    Pm = np.quantile(p[p > 0], 0.95, method="hazen")

    # Lookup table CN -> runoff for Pm: CN from 0 to 100 every 0.0001 [Ad]
    cn_curve = np.arange(1_000_001) / 10000.0
    # Runoff of each CN of the table [mm]
    q_curve = method_a1(Pm, cn_curve)
    # Only the part of the curve with runoff can be inverted (Q = 0 repeats)
    positive = q_curve > 0

    # Curve Number per pixel [Ad]
    cn = np.array(cn_layer, dtype=float)
    # Pixels of the agricultural portfolio
    selected = np.asarray(portfolio) == 1
    # Runoff without activities with the design precipitation [mm]
    q_without = method_a1(Pm, cn[selected])
    # Runoff with practices [mm]: runoff without activities minus 24.5 %
    q = q_without * (1 - AGRICULTURAL_RUNOFF_REDUCTION)
    # Reduced CN [Ad]: inverse of the table, the CN that gives the reduced
    # runoff. A reduced runoff below the first positive value of the table
    # takes the lowest CN with runoff
    reduced = np.interp(q, q_curve[positive], cn_curve[positive],
                        left=cn_curve[positive][0], right=np.nan)
    # Corrected (approved on 2026-12-09, docs/estado.md): a pixel without
    # runoff for the design precipitation keeps its CN (there is no runoff to
    # reduce). MATLAB interp1 left it NaN, out of the mean: the pixels with the
    # lowest CN disappeared, the mean CN went up and AP1 could be negative.
    no_runoff = q_without <= 0
    reduced[no_runoff] = cn[selected][no_runoff]
    cn[selected] = reduced
    # Average CN [Ad], rounded to 4 decimals as in MATLAB
    return matlab_round(nanmean(cn, weights), 4)


def cn_with_conservation(lulc_bau, soil_group, portfolio, table, weights=None) -> float:
    """Mean CN when the portfolio land covers replace those of the BaU scenario.

    # Depending on the hydrologic soil group, a cover can have four curve
    # numbers. The curve number for conservation and restoration activities
    # is the one of the portfolio land cover on the same soil group.
    # (The MATLAB header says "the lowest curve number following the current
    # curve number", but the code takes the table value of the portfolio
    # cover, as done here.)
    #
    # INPUTS
    #   lulc_bau   [class] : Land cover, business as usual (LULC_BaU.tif)
    #   soil_group [1-4]   : Hydrologic soil group A-D (SG.tif)
    #   portfolio  [class] : Land cover of the portfolio, 0 = no activity
    #                        (Portfolio_CR.tif)
    #   table      [Ad]    : CN by class (rows 0-8) and soil group (columns
    #                        1-4), from the database CN.csv
    # OUTPUTS
    #   CN_avg     [Ad]    : Average curve number (not rounded, as in MATLAB)
    """
    # Land cover [class]
    lulc = np.array(lulc_bau, dtype=float)
    portfolio = np.asarray(portfolio)
    # Pixels with a conservation or restoration activity
    selected = portfolio > 0
    # Replace the BaU land cover with the portfolio land cover
    lulc[selected] = portfolio[selected]
    # Curve Number per pixel from cover and soil group [Ad], then average
    return nanmean(curve_number_layer(lulc, soil_group, table), weights)
