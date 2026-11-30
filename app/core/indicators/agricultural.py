"""Agricultural practices: AP1, AP2 and AP3."""
from ..methods import method_a13, method_a14
from .common import HA_TO_M2, annual_runoff_volume


def ap1_reduced_runoff(dates, precipitation, cn_without, cn_with, basin_area_m2) -> float:
    """AP1 (A-1): mean annual runoff avoided (m3/yr)."""
    return (annual_runoff_volume(dates, precipitation, cn_without, basin_area_m2)
            - annual_runoff_volume(dates, precipitation, cn_with, basin_area_m2))


def ap2_volume_captured(co2e_with, co2e_baseline, paw_coefficient, root_depth_m,
                        area_ha, recharges_per_year, bulk_density) -> float:
    """AP2 (A-14): volume captured by soil carbon increase (m3).

    Params:
        co2e_with, co2e_baseline -- Total CO2e (ton); see parameters.carbon.
        area_ha                  -- Area of the agricultural portfolio (ha).
        bulk_density             -- Mean bulk density (kg/m3).
    """
    root_area = area_ha * HA_TO_M2
    root_zone_dry_weight = (root_area * root_depth_m) * bulk_density
    return method_a14(co2e_with * 1000, co2e_baseline * 1000, root_zone_dry_weight,
                      paw_coefficient, root_depth_m, root_area, recharges_per_year)


def ap3_volume_improved(post_project_runoff_m3, iia, tin, na, nl) -> float:
    """AP3 (A-13): volume improved by nonpoint source reduction (m3).

    The "Global Database" value of post_project_runoff_m3 is
    common.annual_runoff_volume() with the CN without practices.
    """
    return method_a13(post_project_runoff_m3, iia, tin, na, nl)
