"""Demand management: WCN1 to WCN5."""
from ..methods import etp_zhang
from ..timeseries import mean_annual_total
from .common import HA_TO_M2, LITRE_TO_M3, MM_TO_M, SECONDS_PER_DAY


def wcn1_reduced_withdrawal(flow_reduced_ls, duration_days) -> float:
    """WCN1: legal transactions."""
    return (flow_reduced_ls * LITRE_TO_M3) * (duration_days * SECONDS_PER_DAY)


def wcn2_use_efficiency(flow_without_ls, flow_with_ls, duration_days) -> float:
    """WCN2: water use efficiency."""
    return ((flow_without_ls - flow_with_ls) * LITRE_TO_M3) * (duration_days * SECONDS_PER_DAY)


def wcn3_non_revenue_water(flow_without_ls, flow_with_ls, duration_days) -> float:
    """WCN3: non-revenue water (same formula as WCN2)."""
    return wcn2_use_efficiency(flow_without_ls, flow_with_ls, duration_days)


def wcn4_irrigation_efficiency(flow_without_ls, flow_with_ls, duration_days,
                               return_flow_fraction) -> float:
    """WCN4: agricultural irrigation efficiency (consumed volume)."""
    return (wcn2_use_efficiency(flow_without_ls, flow_with_ls, duration_days)
            * (1 - return_flow_fraction))


def wcn5_land_cover_restoration(et_without_mm, et_with_mm, area_ha,
                                invasive_cover=0.0) -> float:
    """WCN5: evapotranspiration avoided.

    invasive_cover multiplies the result as entered (MATLAB does not divide it
    by 100); zero means "not used".
    """
    volume = ((et_without_mm - et_with_mm) * MM_TO_M) * (area_ha * HA_TO_M2)
    return volume if invasive_cover == 0 else volume * invasive_cover


def wcn5_et_without(dates, precipitation, forest_area_m2, basin_area_m2) -> float:
    """Annual evapotranspiration (mm) with the current forest cover."""
    annual = mean_annual_total(dates, precipitation)
    return etp_zhang(annual, forest_area_m2 / basin_area_m2)


def wcn5_et_with(dates, precipitation, affected_area_ha, forest_area_m2, basin_area_m2) -> float:
    """Annual evapotranspiration (mm) after removing the affected area from the forest.

    The affected area is limited to the forest area.
    """
    annual = mean_annual_total(dates, precipitation)
    affected = min(affected_area_ha * HA_TO_M2, forest_area_m2)
    return etp_zhang(annual, (forest_area_m2 - affected) / basin_area_m2)
