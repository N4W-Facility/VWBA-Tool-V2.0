"""Green and grey infrastructure: GGI1 to GGI7."""
import numpy as np

from ..methods import method_a13
from .common import HA_TO_M2, LITRE_TO_M3, MM_TO_M, SECONDS_PER_DAY


def ggi1_volume_captured(annual_rain_mm, area_ha, runoff_coefficient,
                         runoff_reduction_factor) -> float:
    """GGI1: volume captured."""
    return ((annual_rain_mm * MM_TO_M) * (area_ha * HA_TO_M2)
            * runoff_coefficient * runoff_reduction_factor)


def ggi2_volume_treated(annual_volume_m3, fractions_improved) -> float:
    """GGI2: volume treated, using the mean fraction improved of each challenge."""
    fractions = np.asarray(fractions_improved, dtype=float).ravel()
    if fractions.size == 0:
        raise ValueError("At least one fraction is required")
    if (fractions > 1).any() or (fractions < 0).any():
        raise ValueError("The fraction improved must be between 0 and 1")
    if np.isnan(fractions).any():     # corrected: MATLAB accepts a single NaN
        raise ValueError("The fraction improved must have values different from NaN")
    return float(annual_volume_m3 * fractions.mean())


def ggi3_volume_provided(beneficiaries, per_capita_l_day, duration_days) -> float:
    """GGI3: volume provided to the beneficiaries."""
    return (beneficiaries * per_capita_l_day * duration_days) * LITRE_TO_M3


def ggi4_habitat_flow(flow_without_ls, flow_with_ls, duration_days) -> float:
    """GGI4: volume of minimum flow gained for the habitat (with - without)."""
    return ((flow_with_ls - flow_without_ls) * duration_days
            * LITRE_TO_M3 * SECONDS_PER_DAY)


def ggi5_inundation(area_ha, depth_without_m, depth_with_m, inundations) -> float:
    """GGI5: inundation volume.

    Same sign as MATLAB: without project minus with project.
    """
    without = (area_ha * HA_TO_M2) * depth_without_m * inundations
    with_project = (area_ha * HA_TO_M2) * depth_with_m * inundations
    return without - with_project


def ggi6_volume_improved(post_project_runoff_m3, iia, tin, na, nl) -> float:
    """GGI6 (A-13): volume improved by nonpoint source reduction."""
    return method_a13(post_project_runoff_m3, iia, tin, na, nl)


def ggi7_recharge(annual_rain_mm, catchment_area_ha, runoff_coefficient, evaporation_mm,
                  withdrawal_m3, storage_capacity_m3, times_filled) -> float:
    """GGI7: recharge volume.

    Same as MATLAB: the evaporation is converted to metres and subtracted from a
    volume without multiplying by an area.
    """
    supply = (annual_rain_mm * MM_TO_M) * (catchment_area_ha * HA_TO_M2) * runoff_coefficient
    potential = storage_capacity_m3 * times_filled
    captured = float(np.fmin(supply, potential))
    return captured - (evaporation_mm * MM_TO_M) - withdrawal_m3
