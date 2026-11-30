"""Water, sanitation and hygiene (WASH). Same formulas as GGI3 and GGI2."""
from .infrastructure import ggi2_volume_treated, ggi3_volume_provided


def wash_volume_provided(beneficiaries, per_capita_l_day, duration_days) -> float:
    """WASH: volume provided."""
    return ggi3_volume_provided(beneficiaries, per_capita_l_day, duration_days)


def wash_volume_treated(annual_volume_m3, fractions_improved) -> float:
    """WASH: volume treated."""
    return ggi2_volume_treated(annual_volume_m3, fractions_improved)
