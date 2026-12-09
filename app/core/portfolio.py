"""Spatial portfolios of activities (MATLAB: Porfolio_AgriPrac.m, Porfolio_CR.m, Porfolio_CR_V2.m).

Pixels are ranked by high precipitation, low evapotranspiration and high CN.
Linear indices follow MATLAB column order so that ties are broken the same way.
"""
from typing import NamedTuple

import numpy as np

from .numeric import pixel_area_deg

# Land cover classes
WATER, FOREST, GRASSLAND, AGRICULTURE = 1, 2, 3, 4
BARE, SHRUBLAND, SPARSE = 6, 7, 8


class PortfolioResult(NamedTuple):
    portfolio: np.ndarray     # class assigned to each pixel
    area_limited: bool        # True if the requested area could not be reached
    area_ha: float            # area to report in the app


def _column(layer) -> np.ndarray:
    return np.asarray(layer).ravel(order="F")


def _scale(x: np.ndarray) -> np.ndarray:
    """Min-max scaling in the precision of the input, ignoring NaN."""
    valid = x[~np.isnan(x)]
    if valid.size == 0:
        return np.full(x.shape, np.nan)
    low, high = valid.min(), valid.max()
    with np.errstate(divide="ignore", invalid="ignore"):
        k = x.dtype.type(1) / (high - low)
        return k * x - k * low


def _rank(candidates, p, etp, cn) -> np.ndarray:
    """Candidates sorted from highest to lowest priority (stable for ties)."""
    s1 = _scale(p[candidates]).astype(float)
    s2 = (1 - _scale(etp[candidates])).astype(float)
    s3 = _scale(cn[candidates]).astype(float)
    for s in (s1, s2, s3):
        s[np.isnan(s)] = 0
    priority = s1 * 1 / 3 + s2 * 1 / 3 + s3 * 1 / 3
    return candidates[np.argsort(-priority, kind="stable")]


def _float_layers(*layers):
    out = [_column(x) for x in layers]
    return [x if x.dtype.kind == "f" else x.astype(np.float32) for x in out]


def _pixel_areas(pixel_area, shape) -> np.ndarray:
    """Area (m2) of every pixel in column order.

    pixel_area -- A size in degrees (float, reproduces MATLAB: the same area
                  for every pixel) or the real areas from raster.cell_areas
                  (array that broadcasts over the layer).
    """
    if np.ndim(pixel_area) == 0:
        return np.full(int(np.prod(shape)), pixel_area_deg(float(pixel_area)))
    return _column(np.broadcast_to(np.asarray(pixel_area, float), shape))


def _take(ranked, areas, area_m2):
    """Number of ranked pixels whose areas fit in area_m2."""
    return int(np.searchsorted(np.cumsum(areas[ranked]), area_m2 * (1 + 1e-12), side="right"))


def agricultural_portfolio(lulc, lulc_bau, precipitation, etp, cn, basin_mask,
                           area_ha: float, pixel_area) -> PortfolioResult:
    """Choose agricultural pixels (in both scenarios) until the area is covered.

    Params:
        basin_mask -- Layer that is non-zero and not NaN inside the basin.
        area_ha    -- Area to intervene (ha).
        pixel_area -- Pixel size in degrees, or real pixel areas (see _pixel_areas).

    Returns a layer with 1 in the chosen pixels, 0 in the rest of the basin and
    NaN outside it.
    """
    shape = np.asarray(lulc).shape
    p, e, c = _float_layers(precipitation, etp, cn)
    candidates = np.flatnonzero((_column(lulc) == AGRICULTURE) & (_column(lulc_bau) == AGRICULTURE))
    ranked = _rank(candidates, p, e, c)

    areas = _pixel_areas(pixel_area, shape)
    n_pixels = _take(ranked, areas, area_ha * 1e4)
    limited = not ranked.size > n_pixels

    mask = _column(basin_mask).astype(float)
    portfolio = np.where(np.isnan(mask) | (mask == 0), np.nan, 0.0).astype(np.float32)
    portfolio[ranked if limited else ranked[:n_pixels]] = 1
    if limited:
        area_ha = float(np.floor(areas[ranked].sum() / 1e4))
    return PortfolioResult(portfolio.reshape(shape, order="F"), limited, area_ha)


def _conservation_stages(lulc, portfolio, p, e, c, bau, area_m2, areas, stages):
    """Fill the portfolio stage by stage. Returns (remaining area, area used in m2)."""
    total = 0.0
    budget = area_m2
    for source, target, keep_bau in stages:
        if source is None:      # conservation: forest today that is lost in the BaU scenario
            # Corrected: Porfolio_CR.m uses (LULC == 2) ~= (LULC_BaU == 2), which also takes
            # pixels that become forest anyway in BaU (no benefit, but they use area)
            candidates = np.flatnonzero((lulc == FOREST) & (bau != FOREST))
        else:
            if not area_m2 > 0:
                continue
            candidates = np.flatnonzero((lulc == source) & (portfolio == 0))
            if candidates.size == 0:
                continue
            # Corrected: Porfolio_CR.m reuses the previous count in the third stage
            budget = area_m2
        ranked = _rank(candidates, p, e, c)
        n_pixels = _take(ranked, areas, budget)
        if ranked.size > n_pixels:
            chosen = ranked[:n_pixels]
            area_m2 = 0
        else:
            chosen = ranked
            area_m2 = area_m2 - areas[ranked].sum()
        total += areas[chosen].sum()
        portfolio[chosen] = target
        for cover in keep_bau:
            portfolio[chosen[bau[chosen] == cover]] = cover
    return area_m2, total


# (source class, assigned class, classes of the BaU scenario that prevail)
_CR_STAGES = [
    (None, FOREST, ()),
    (SPARSE, SHRUBLAND, (FOREST,)),
    (SHRUBLAND, FOREST, ()),
    (BARE, SPARSE, (FOREST, SHRUBLAND)),
    (GRASSLAND, SHRUBLAND, (FOREST,)),
]


def conservation_portfolio(lulc, lulc_bau, precipitation, etp, cn, area_ha: float,
                           pixel_area, basin_area_m2: float) -> PortfolioResult:
    """Portfolio of conservation and restoration (the one used by the app).

    Returns an int8 layer with the new land cover class, 0 elsewhere.
    """
    shape = np.asarray(lulc).shape
    lulc_c, bau = _column(lulc), _column(lulc_bau)
    p, e, c = _float_layers(precipitation, etp, cn)
    areas = _pixel_areas(pixel_area, shape)
    portfolio = np.where(np.isnan(lulc_c.astype(float)), np.nan, 0.0)

    remaining, total = _conservation_stages(lulc_c, portfolio, p, e, c, bau, area_ha * 1e4,
                                            areas, _CR_STAGES)
    # Corrected: the area used cannot exceed the basin (MATLAB mixes units here)
    total = min(total, basin_area_m2)
    limited = remaining != 0
    if limited:
        area_ha = float(np.floor(total / 1e4))

    result = np.nan_to_num(portfolio).astype(np.int8).reshape(shape, order="F")
    return PortfolioResult(result, limited, area_ha)


def metrics_portfolio(lulc, lulc_bau, precipitation, etp, cn, area_ha: float,
                      pixel_area, basin_area_m2: float) -> PortfolioResult:
    """Variant of Porfolio_CR_V2.m: adds agriculture as a last stage.

    Not used by the current MATLAB app (its only caller is commented out).
    """
    shape = np.asarray(lulc).shape
    lulc_c, bau = _column(lulc), _column(lulc_bau)
    p, e, c = _float_layers(precipitation, etp, cn)
    areas = _pixel_areas(pixel_area, shape)
    portfolio = np.where(np.isnan(bau.astype(float)), np.nan, 0.0)
    stages = _CR_STAGES + [(AGRICULTURE, AGRICULTURE, ())]

    remaining, total = _conservation_stages(lulc_c, portfolio, p, e, c, bau, area_ha * 1e4,
                                            areas, stages)
    final_area = float(np.floor(total / 1e4))
    if final_area > basin_area_m2 / 1e4:
        final_area = basin_area_m2 / 1e4

    result = np.nan_to_num(portfolio).astype(np.int8).reshape(shape, order="F")
    return PortfolioResult(result, remaining != 0, final_area)
