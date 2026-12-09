"""Green and grey infrastructure: GGI1 to GGI7.

The first method of each activity ("method" parameter) is the one of the
MATLAB tool. The other methods are estimation options of the appendices that
MATLAB did not have (approved on 2026-12-09, docs/estado.md). GGI5 and GGI7
include corrections of MATLAB errors approved on the same day.
"""
import numpy as np

from ..methods import method_a13
from .common import HA_TO_M2, LITRE_TO_M3, MM_TO_M, SECONDS_PER_DAY

SECONDS_PER_HOUR = 3600


def _lowest(volume, limit):
    # The appendices count the lower volume when a capacity is known, to avoid overclaiming
    return volume if limit is None else min(volume, limit)


def _unknown(method):
    return ValueError(f"Unknown estimation method: {method}")


def capacity_volume(flow_ls, hours_per_day, days_per_year) -> float:
    """Annual volume of a system working at a flow [m3/yr] (A-3 and A-6).

    Design capacity (or average flow) [L/s] x operating time at that flow
    [h/day x day/yr].
    """
    return flow_ls * LITRE_TO_M3 * (hours_per_day * SECONDS_PER_HOUR) * days_per_year


def beneficiaries_volume(beneficiaries, per_capita_l_day, days) -> float:
    """Beneficiaries x litres per person per day x days / 1000 [m3] (MATLAB: GGI3)."""
    return (beneficiaries * per_capita_l_day * days) * LITRE_TO_M3


# --------------------------------------------------------------------------
# GGI1: volume captured (Appendix A-5)
# --------------------------------------------------------------------------

def ggi1_volume_captured(annual_rain_mm=None, area_ha=None, runoff_coefficient=None,
                         runoff_reduction_factor=None, method="stormwater",
                         area_without_ha=None, depth_without_m=None,
                         area_with_ha=None, depth_with_m=None,
                         sediment_removed_m3=None) -> float:
    """GGI1: volume captured [m3/yr].

    method:
        "stormwater" (MATLAB) -- rain [mm] x area [ha] x runoff coefficient x
            runoff reduction factor of the BMP (baseline 0, as the appendix assumes).
        "waterbody" -- surface area x average depth with project minus baseline.
        "sediment" -- increased storage capacity = volume of sediment removed [m3].
    """
    if method == "stormwater":
        return ((annual_rain_mm * MM_TO_M) * (area_ha * HA_TO_M2)
                * runoff_coefficient * runoff_reduction_factor)
    if method == "waterbody":
        return ((area_with_ha * HA_TO_M2) * depth_with_m
                - (area_without_ha * HA_TO_M2) * depth_without_m)
    if method == "sediment":
        return sediment_removed_m3
    raise _unknown(method)


# --------------------------------------------------------------------------
# GGI2: volume treated (Appendix A-6) and GGI3: volume provided (Appendix A-3)
# --------------------------------------------------------------------------

def mean_fraction_volume(annual_volume_m3, fractions_improved) -> float:
    """Annual volume x mean fraction improved of the challenges (MATLAB: GGI2)."""
    fractions = np.asarray(fractions_improved, dtype=float).ravel()
    if fractions.size == 0:
        raise ValueError("At least one fraction is required")
    if (fractions > 1).any() or (fractions < 0).any():
        raise ValueError("The fraction improved must be between 0 and 1")
    if np.isnan(fractions).any():     # corrected: MATLAB accepts a single NaN
        raise ValueError("The fraction improved must have values different from NaN")
    return float(annual_volume_m3 * fractions.mean())


def ggi2_volume_treated(annual_volume_m3=None, fractions_improved=(), method="metered",
                        flow_ls=None, hours_per_day=None, duration_days=None,
                        beneficiaries=None, per_capita_l_day=None,
                        design_capacity_m3=None) -> float:
    """GGI2: volume treated [m3/yr] (Appendix A-6).

    VWB = annual volume treated x mean fraction improved. The annual volume:
        "metered" (MATLAB) -- annual_volume_m3 [m3/yr] as typed.
        "capacity" -- flow_ls [L/s] x hours_per_day [h] x duration_days [day/yr].
        "beneficiaries" -- beneficiaries x per_capita_l_day [L/person/day] x
            duration_days [day/yr]; design_capacity_m3 [m3/yr], optional, caps it.
    """
    if method == "metered":
        volume = annual_volume_m3
    elif method == "capacity":
        volume = capacity_volume(flow_ls, hours_per_day, duration_days)
    elif method == "beneficiaries":
        volume = _lowest(beneficiaries_volume(beneficiaries, per_capita_l_day, duration_days),
                         design_capacity_m3)
    else:
        raise _unknown(method)
    return mean_fraction_volume(volume, fractions_improved)


def ggi3_volume_provided(beneficiaries=None, per_capita_l_day=None, duration_days=None,
                         method="beneficiaries", supply_capacity_m3=None,
                         metered_volume_m3=None, flow_ls=None, hours_per_day=None,
                         storage_capacity_m3=None, fills_per_year=None,
                         available_supply_m3=None) -> float:
    """GGI3: average annual volume of water provided [m3/yr] (Appendix A-3).

    method:
        "beneficiaries" (MATLAB) -- beneficiaries x per_capita_l_day
            [L/person/day] x duration_days [day/yr] / 1000; supply_capacity_m3
            [m3/yr], optional, caps the result.
        "metered" -- metered_volume_m3 [m3/yr].
        "capacity" -- flow_ls [L/s] x hours_per_day [h] x duration_days [day/yr].
        "rainwater" -- storage_capacity_m3 [m3] x fills_per_year;
            available_supply_m3 [m3/yr], optional, caps the result.
    """
    if method == "beneficiaries":
        return _lowest(beneficiaries_volume(beneficiaries, per_capita_l_day, duration_days),
                       supply_capacity_m3)
    if method == "metered":
        return metered_volume_m3
    if method == "capacity":
        return capacity_volume(flow_ls, hours_per_day, duration_days)
    if method == "rainwater":
        return _lowest(storage_capacity_m3 * fills_per_year, available_supply_m3)
    raise _unknown(method)


# --------------------------------------------------------------------------
# GGI4: habitat volume (Appendix A-12)
# --------------------------------------------------------------------------

def ggi4_habitat_flow(flow_without_ls=None, flow_with_ls=None, duration_days=None,
                      method="flow", days_without=None, days_with=None) -> float:
    """GGI4: volume of minimum flow provided for the habitat [m3/yr].

    method:
        "flow" (MATLAB) -- (flow with - flow without) [L/s] x duration [days].
        "conditions" -- each condition with its own minimum flow and duration:
            flow with x days with - flow without x days without (A-12:
            volume provided with project - volume provided baseline).
    """
    if method == "flow":
        return ((flow_with_ls - flow_without_ls) * duration_days
                * LITRE_TO_M3 * SECONDS_PER_DAY)
    if method == "conditions":
        return ((flow_with_ls * days_with - flow_without_ls * days_without)
                * LITRE_TO_M3 * SECONDS_PER_DAY)
    raise _unknown(method)


# --------------------------------------------------------------------------
# GGI5: inundation (Appendix A-11)
# --------------------------------------------------------------------------

def inundation_volume(area_ha, depth_m, inundations) -> float:
    """Annual inundation volume of one condition [m3/yr] (Appendix A-11).

    Surface area inundated [ha] x average water depth [m] x average number
    of inundations per year.
    """
    return (area_ha * HA_TO_M2) * depth_m * inundations


def ggi5_inundation(area_without_ha, depth_without_m, inundations_without,
                    area_with_ha, depth_with_m, inundations_with) -> float:
    """GGI5: increased or maintained inundation [m3/yr] (Appendix A-11).

    VWB = inundation volume with project - inundation volume baseline, each
    condition with its own area, depth and number of inundations.

    Corrected (approved on 2026-12-09): MATLAB computes "without - with" with
    one area and one number of inundations for both conditions, so a project
    that increases the inundation gives a negative benefit.
    """
    return (inundation_volume(area_with_ha, depth_with_m, inundations_with)
            - inundation_volume(area_without_ha, depth_without_m, inundations_without))


# --------------------------------------------------------------------------
# GGI6: volume improved (Appendix A-13)
# --------------------------------------------------------------------------

def ggi6_volume_improved(post_project_runoff_m3, iia, tin, na, nl) -> float:
    """GGI6 (A-13): volume improved by nonpoint source reduction."""
    return method_a13(post_project_runoff_m3, iia, tin, na, nl)


# --------------------------------------------------------------------------
# GGI7: recharge (Appendix A-4)
# --------------------------------------------------------------------------

def ggi7_recharge(annual_rain_mm=None, catchment_area_ha=None, runoff_coefficient=None,
                  evaporation_mm=None, withdrawal_m3=None, storage_capacity_m3=None,
                  times_filled=None, method="infiltration", water_surface_ha=None,
                  baseline_recharge_m3=None, infiltration_mm_day=None,
                  ponded_area_without_ha=None, ponding_days_without=None,
                  ponded_area_with_ha=None, ponding_days_with=None,
                  aquifer_area_ha=None, specific_yield=None,
                  groundwater_without_m=None, groundwater_with_m=None) -> float:
    """GGI7: increased recharge [m3/yr] (Appendix A-4).

    method:
        "infiltration" (MATLAB, corrected) -- infiltration infrastructure:
            captured = min(available supply, storage potential), with
            supply = rain [mm] x catchment area [ha] x runoff coefficient and
            potential = design capacity [m3] x times filled per year. Without
            catchment area (empty), captured = potential, as the appendix allows.
            Recharge = captured - evaporation [mm] x water surface [ha] -
            withdrawal [m3] - baseline recharge [m3, optional, 0 if empty].
        "wetland" -- ponded area [ha] x infiltration rate [mm/day] x days of
            ponding per year, with project minus baseline.
        "groundwater" -- increased groundwater storage: aquifer area [ha] x
            (average groundwater depth with - without) [m] x specific yield.

    Corrected (approved on 2026-12-09): MATLAB subtracts the evaporation in
    metres from a volume, without multiplying by the water surface.
    """
    if method == "infiltration":
        potential = storage_capacity_m3 * times_filled
        if catchment_area_ha is None:
            captured = potential
        else:
            if runoff_coefficient is None:
                raise ValueError("Write the runoff coefficient of the catchment area")
            supply = ((annual_rain_mm * MM_TO_M) * (catchment_area_ha * HA_TO_M2)
                      * runoff_coefficient)
            captured = float(np.fmin(supply, potential))
        evaporation = (evaporation_mm * MM_TO_M) * (water_surface_ha * HA_TO_M2)
        return captured - evaporation - withdrawal_m3 - (baseline_recharge_m3 or 0.0)
    if method == "wetland":
        rate = infiltration_mm_day * MM_TO_M
        return ((ponded_area_with_ha * HA_TO_M2) * rate * ponding_days_with
                - (ponded_area_without_ha * HA_TO_M2) * rate * ponding_days_without)
    if method == "groundwater":
        return ((aquifer_area_ha * HA_TO_M2) * (groundwater_with_m - groundwater_without_m)
                * specific_yield)
    raise _unknown(method)
