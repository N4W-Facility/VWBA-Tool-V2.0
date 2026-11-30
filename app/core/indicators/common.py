"""Calculations shared by several activities."""
from ..methods import method_a1
from ..timeseries import mean_annual_total

SECONDS_PER_DAY = 24 * 3600
LITRE_TO_M3 = 1 / 1000
MM_TO_M = 1 / 1000
HA_TO_M2 = 1e4


def annual_runoff_volume(dates, precipitation, cn, basin_area_m2) -> float:
    """Mean annual runoff volume of the basin (m3) with the Curve Number method."""
    volume = (method_a1(precipitation, cn) / 1000) * basin_area_m2
    return mean_annual_total(dates, volume)
