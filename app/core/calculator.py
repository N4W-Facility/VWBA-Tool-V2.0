"""Business logic for volumetric water benefit calculations.

All functions are pure (no UI dependencies) and return CalcResult.
Output units: m³/yr  (matching MATLAB app convention).
"""
import numpy as np
from .models import CalcResult


# ---------------------------------------------------------------------------
# Public dispatcher
# ---------------------------------------------------------------------------

def calculate(subactivity_key: str, inputs: dict[str, float], tnc_acres: float) -> CalcResult:
    """Dispatch calculation to the appropriate sub-activity function.

    Params:
        subactivity_key -- Key identifying the sub-activity.
        inputs          -- Dict mapping input field keys to their numeric values.
        tnc_acres       -- TNC project acres entered by the user.

    Returns:
        CalcResult with computed volume in m³/yr.
    """
    handlers = {
        # Agricultural practices
        "ap1_curve_number":    _ap1_curve_number,
        "ap2_soc":             _ap2_soc,
        "ap3_nonpoint":        _ap3_nonpoint,
        # Demand management
        "wcn1_withdrawal":     _wcn1_withdrawal,
        "wcn2_use_reduction":  _wcn2_use_reduction,
        "wcn3_nrw":            _wcn3_nrw,
        "wcn4_consumed":       _wcn4_consumed,
        "wcn5_et":             _wcn5_et,
        # Green & grey infrastructure
        "ggi1_volume_captured": _ggi1_volume_captured,
        "ggi2_nonpoint_table":  _ggi2_nonpoint_table,
        "ggi3_population":      _ggi3_population,
        "ggi4_flow_reduction":  _ggi4_flow_reduction,
        "ggi5_et_reduction":    _ggi5_et_reduction,
        "ggi6_nonpoint":        _ggi6_nonpoint,
        "ggi7_infiltration":    _ggi7_infiltration,
        # Land conservation & restoration
        "cr1_curve_number":     _cr1_curve_number,
    }
    handler = handlers.get(subactivity_key, _not_implemented)
    volume = handler(inputs)
    return CalcResult(volume_m3=volume, tnc_acres=tnc_acres, subactivity=subactivity_key)


# ---------------------------------------------------------------------------
# Appendix A-1: Curve Number Method
# ---------------------------------------------------------------------------

def method_a1(P: np.ndarray, CN: float) -> np.ndarray:
    """Compute runoff (mm) from precipitation (mm) using the Curve Number method.

    Params:
        P  -- Precipitation array (mm).
        CN -- Curve Number (dimensionless).

    Returns:
        Q -- Runoff array (mm).
    """
    S = (25400.0 / CN) - 254.0
    Q = ((P - 0.2 * S) ** 2) / (P + 0.8 * S)
    Q[P <= 0.2 * S] = 0.0
    return Q


def _ap1_curve_number(inputs: dict) -> float:
    """AP1 – Reduced runoff via change in Curve Number.

    Inputs: cn_historical, cn_future, mean_annual_precip_mm, basin_area_ha
    Returns: reduced runoff volume (m³/yr)
    """
    cn_h   = inputs.get("cn_historical", 0)
    cn_f   = inputs.get("cn_future", 0)
    P_ann  = inputs.get("mean_annual_precip_mm", 0)   # mm/yr scalar
    area   = inputs.get("basin_area_ha", 0) * 1e4      # ha → m²

    if cn_h <= 0 or cn_f <= 0 or P_ann <= 0:
        return 0.0

    # Scalar approximation when no time series is loaded
    P = np.array([P_ann])
    Q_h = method_a1(P, cn_h)[0]
    Q_f = method_a1(P, cn_f)[0]
    delta_Q_m = (Q_h - Q_f) / 1000.0   # mm → m
    return delta_Q_m * area             # m³/yr


# ---------------------------------------------------------------------------
# Appendix A-14: SOC / Carbon Storage → Water Holding Capacity Method
# ---------------------------------------------------------------------------

def method_a14(co2e_p, co2e_b, rzdw, pwa, root_depth, root_area, ntr):
    """Volume captured from increase in soil water holding capacity.

    Params:
        co2e_p     -- CO2e with-project (kg).
        co2e_b     -- CO2e baseline (kg).
        rzdw       -- Root zone dry weight (kg).
        pwa        -- Plant available water coefficient (m/m)/(kg/kg).
        root_depth -- Root zone depth (m).
        root_area  -- Root zone area (m²).
        ntr        -- Number of times recharged per year (d⁻¹).

    Returns:
        VC -- Volume captured (m³/yr).
    """
    F_co2e  = 1.0 / 3.67
    c_co2   = co2e_p - co2e_b
    ca_soc  = c_co2 * F_co2e
    if rzdw == 0:
        return 0.0
    cr_soc  = ca_soc / rzdw
    cwhc    = cr_soc * pwa
    cssc    = cwhc * root_depth * root_area
    return ntr * cssc


def _ap2_soc(inputs: dict) -> float:
    """AP2 – Volume captured via SOC-driven water holding capacity increase."""
    co2e_p     = inputs.get("co2e_with_project_mg_ha", 0) * 1000   # Mg/ha → kg/ha (×1000) then ×area
    co2e_b     = inputs.get("co2e_baseline_mg_ha", 0)    * 1000
    pwa        = inputs.get("paw_coefficient", 0)
    root_depth = inputs.get("root_depth_m", 0)
    ntr        = inputs.get("ntr_recharges_yr", 0)
    area_ha    = inputs.get("area_ha", 0)
    area_m2    = area_ha * 1e4

    # Bulk density estimated from standard loam: ~1.3 g/cm³ = 1300 kg/m³
    bd      = 1300.0
    rzdw    = area_m2 * root_depth * bd

    # Scale CO2e to total area
    co2e_p_total = co2e_p * area_ha
    co2e_b_total = co2e_b * area_ha

    return method_a14(co2e_p_total, co2e_b_total, rzdw, pwa, root_depth, area_m2, ntr)


# ---------------------------------------------------------------------------
# Appendix A-13: Nonpoint Source Pollutant Reduction Method
# ---------------------------------------------------------------------------

def method_a13(Q, iia, tin, na, nl):
    """Volume improved via nonpoint source pollutant reduction.

    Params:
        Q   -- Post-project runoff or recharge (m³).
        iia -- Incremental Improvement by Activity (%).
        tin -- Total Improvement Needed (%).
        na  -- Number of WQ challenges addressed by activity.
        nl  -- Number of WQ challenges caused by land use.

    Returns:
        VI -- Volume improved (m³).
    """
    if tin == 0 or nl == 0:
        return 0.0
    fi  = iia / tin
    fca = na  / nl
    return Q * fi * fca


def _ap3_nonpoint(inputs: dict) -> float:
    """AP3 – Volume improved via nonpoint source reduction (Method A-13)."""
    return method_a13(
        inputs.get("post_project_runoff_m3", 0),
        inputs.get("iia_pct", 0),
        inputs.get("tin_pct", 0),
        inputs.get("na_challenges", 0),
        inputs.get("nl_challenges", 0),
    )


# ---------------------------------------------------------------------------
# Demand Management – WCN methods  (Appendix A-2 variants)
# ---------------------------------------------------------------------------

def _wcn1_withdrawal(inputs: dict) -> float:
    """WCN1 – Total withdrawal volume reduced.
    VWB = flow_rate (L/s) × duration (d) × 86400 / 1000
    """
    return inputs.get("flow_rate_ls", 0) / 1000 * inputs.get("duration_days", 0) * 86400


def _wcn2_use_reduction(inputs: dict) -> float:
    """WCN2 – Water use reduction (without vs. with project).
    VWB = (Q_without - Q_with) L/s × duration (d) × 86400 / 1000
    """
    dq = inputs.get("q_without_ls", 0) - inputs.get("q_with_ls", 0)
    return (dq / 1000) * inputs.get("duration_days", 0) * 86400


def _wcn3_nrw(inputs: dict) -> float:
    """WCN3 – Non-revenue water reduction (same formula as WCN2)."""
    dq = inputs.get("q_without_ls", 0) - inputs.get("q_with_ls", 0)
    return (dq / 1000) * inputs.get("duration_days", 0) * 86400


def _wcn4_consumed(inputs: dict) -> float:
    """WCN4 – Consumed volume reduction (accounts for return flow fraction).
    VWB = (Q_without - Q_with) L/s × duration × 86400 / 1000 × (1 - RFF)
    """
    dq  = inputs.get("q_without_ls", 0) - inputs.get("q_with_ls", 0)
    rff = inputs.get("return_flow_fraction", 0)
    return (dq / 1000) * inputs.get("duration_days", 0) * 86400 * (1 - rff)


def _wcn5_et(inputs: dict) -> float:
    """WCN5 – ET-based irrigation reduction.
    VWB = (ET_without - ET_with) mm × area_ha × 10000 / 1000 [× scale_factor]
    """
    det    = inputs.get("et_without_mm", 0) - inputs.get("et_with_mm", 0)
    area   = inputs.get("area_ha", 0) * 1e4
    factor = inputs.get("scale_factor", 0)
    if factor == 0:
        return (det / 1000) * area
    return (det / 1000) * area * factor


# ---------------------------------------------------------------------------
# Green & Grey Infrastructure – GGI methods
# ---------------------------------------------------------------------------

def _ggi1_volume_captured(inputs: dict) -> float:
    """GGI1 – Volume captured by green/grey infrastructure.
    VWB = precip_mm/1000 × area_ha×10000 × runoff_coeff × capture_factor
    """
    p   = inputs.get("annual_precip_mm", 0) / 1000
    a   = inputs.get("area_ha", 0) * 1e4
    rc  = inputs.get("runoff_coefficient", 0)
    cf  = inputs.get("capture_factor", 0)
    return p * a * rc * cf


def _ggi2_nonpoint_table(inputs: dict) -> float:
    """GGI2 – Volume improved via nonpoint source (mean fraction improved from table).
    VWB = Q × mean_fraction_improved
    Fraction is entered as a scalar mean here (table entry handled in UI layer).
    """
    return inputs.get("post_project_volume_m3", 0) * inputs.get("mean_fraction_improved", 0)


def _ggi3_population(inputs: dict) -> float:
    """GGI3 – Population served × per-capita consumption × duration.
    VWB = population × consumption_lpd / 1000 × duration_days
    """
    return (inputs.get("population", 0) *
            inputs.get("consumption_lpd", 0) / 1000 *
            inputs.get("duration_days", 0))


def _ggi4_flow_reduction(inputs: dict) -> float:
    """GGI4 – Flow rate reduction (L/s) × duration.
    VWB = (Q_before - Q_after) L/s × duration_days × 86400 / 1000
    """
    dq = inputs.get("q_before_ls", 0) - inputs.get("q_after_ls", 0)
    return (dq / 1000) * inputs.get("duration_days", 0) * 86400


def _ggi5_et_reduction(inputs: dict) -> float:
    """GGI5 – ET reduction from land cover change.
    VWB = area_ha×10000 × (ET_before - ET_after)_m
    """
    area = inputs.get("area_ha", 0) * 1e4
    det  = inputs.get("et_before_m", 0) - inputs.get("et_after_m", 0)
    return area * det


def _ggi6_nonpoint(inputs: dict) -> float:
    """GGI6 – Nonpoint source reduction (Method A-13)."""
    return method_a13(
        inputs.get("post_project_volume_m3", 0),
        inputs.get("iia_pct", 0),
        inputs.get("tin_pct", 0),
        inputs.get("na_challenges", 0),
        inputs.get("nl_challenges", 0),
    )


def _ggi7_infiltration(inputs: dict) -> float:
    """GGI7 – Infiltration / recharge volume.
    Available supply = precip_mm/1000 × area_ha×10000 × runoff_coeff
    Storage potential = max_volume_m3 × porosity
    VC = min(AS, SP)
    VWB = VC - evap_losses_m/1000 - other_losses_m3
    """
    p   = inputs.get("annual_precip_mm", 0) / 1000
    a   = inputs.get("area_ha", 0) * 1e4
    rc  = inputs.get("runoff_coefficient", 0)
    AS  = p * a * rc

    max_vol  = inputs.get("max_storage_m3", 0)
    porosity = inputs.get("porosity", 0)
    SP       = max_vol * porosity

    VC  = min(AS, SP)
    ev  = inputs.get("evap_losses_mm", 0) / 1000
    ol  = inputs.get("other_losses_m3", 0)
    return VC - ev - ol


# ---------------------------------------------------------------------------
# Land Conservation & Restoration
# ---------------------------------------------------------------------------

def _cr1_curve_number(inputs: dict) -> float:
    """CR – Reduced runoff from land conservation (Curve Number, scalar mode).

    Identical formula to AP1 but applied to conservation/restoration context.
    """
    return _ap1_curve_number(inputs)


def _not_implemented(_: dict) -> float:
    return 0.0


# ---------------------------------------------------------------------------
# python app/core/calculator.py
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # WCN1 – Withdrawal reduction
    r1 = calculate("wcn1_withdrawal", {"flow_rate_ls": 10, "duration_days": 365}, 0)
    print(f"WCN1 withdrawal:  {r1.volume_m3:,.0f} m³/yr")

    # AP3 – Nonpoint source
    r2 = calculate("ap3_nonpoint", {"post_project_runoff_m3": 50000,
                                    "iia_pct": 30, "tin_pct": 100,
                                    "na_challenges": 2, "nl_challenges": 4}, 0)
    print(f"AP3 nonpoint:     {r2.volume_m3:,.0f} m³/yr")

    # GGI7 – Infiltration
    r3 = calculate("ggi7_infiltration", {"annual_precip_mm": 800, "area_ha": 5,
                                         "runoff_coefficient": 0.8,
                                         "max_storage_m3": 10000, "porosity": 0.3,
                                         "evap_losses_mm": 50, "other_losses_m3": 200}, 0)
    print(f"GGI7 infiltration: {r3.volume_m3:,.0f} m³/yr")
