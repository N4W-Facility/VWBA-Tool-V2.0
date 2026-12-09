"""Calculations of the report metrics."""
import csv
from typing import NamedTuple

import numpy as np

from ..timeseries import to_float

DEFAULT_ENDOWMENT_L_DAY = 150.0
DEFAULT_CONSERVATION_PERCENT = 50.0
BIODIVERSITY_CATEGORIES = ("Very high", "High", "Medium", "Low", "Very Low")
INTERVENTIONS = ("Conservation", "Reforestation", "Best Management Practices (BMPs)")


class FreshwaterMetrics(NamedTuple):
    intervention_area_ha: float
    rivers_km: float
    wetlands_ha: float
    total_vwb_m3: float
    beneficiaries: float


def freshwater_metrics(area_agricultural_ha, area_conservation_ha, basin_area_m2,
                       river_length_km, lakes_area_m2, total_vwb_m3=None,
                       endowment_l_day: float = DEFAULT_ENDOWMENT_L_DAY) -> FreshwaterMetrics:
    """Rivers and wetlands benefited (proportional to the area) and beneficiaries.

    total_vwb_m3 is None when the volumetric benefit is not included; then the
    volume and the beneficiaries are zero. The app uses AP2 + CR soil water, or
    a value typed by the user.
    """
    area = area_agricultural_ha + area_conservation_ha
    volume, people = 0.0, 0.0
    if total_vwb_m3 is not None:
        volume = float(total_vwb_m3)
        people = float(np.floor(volume / ((endowment_l_day / 1000) * 365)))
    factor = area / (basin_area_m2 / 10000)
    return FreshwaterMetrics(area, river_length_km * factor,
                             (lakes_area_m2 / 10000) * factor, volume, people)


def biodiversity_table(biodiversity_areas_m2, basin_area_m2):
    """[(category, area_ha, percentage)], in the order used by the report."""
    return [(name, biodiversity_areas_m2[i] / 10000,
             (biodiversity_areas_m2[i] / basin_area_m2) * 100)
            for i, name in enumerate(BIODIVERSITY_CATEGORIES)]


def read_co2_factors(path) -> np.ndarray:
    """FactorCO2Eq.csv as [country row, (conservation, reforestation, BMPs)]."""
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        rows = list(csv.reader(f))[1:]
    return np.array([[to_float(c) for c in row[2:5]] for row in rows if row])


def carbon_mitigation(country_layer, factors, area_conservation_ha, area_agricultural_ha,
                      conservation_percent: float = DEFAULT_CONSERVATION_PERCENT, pixel_areas=None):
    """Mitigation potential (tCO2eq/yr) of each intervention.

    Factors are weighted by the fraction of the basin in each country; a zero
    factor is replaced by the global mean of the non-zero ones.

    Params:
        country_layer -- Country code per pixel (row of the table, from 1), NaN outside.
        factors       -- Output of read_co2_factors().
        pixel_areas   -- Real area of the pixels (raster.cell_areas, a column per row),
                         so each country weighs by its area. None counts pixels, as
                         MATLAB (only for the reference tests).

    Returns [(intervention, area_ha, tco2eq)].
    """
    layer = np.asarray(country_layer, dtype=float)
    weight = np.broadcast_to(1.0 if pixel_areas is None else np.asarray(pixel_areas, float), layer.shape)
    inside = ~np.isnan(layer)
    codes, index = np.unique(layer[inside], return_inverse=True)
    area = np.bincount(index, weights=weight[inside])
    fraction = area / area.sum()
    weighted = np.sum(factors[codes.astype(int) - 1] * fraction[:, None], axis=0)
    global_mean = np.array([np.nanmean(col[col != 0]) for col in factors.T])
    weighted = weighted + global_mean * (weighted == 0)

    share = conservation_percent / 100
    areas = np.array([area_conservation_ha * share,
                      area_conservation_ha * (1 - share),
                      area_agricultural_ha])
    return list(zip(INTERVENTIONS, areas.tolist(), (areas * weighted).tolist()))
