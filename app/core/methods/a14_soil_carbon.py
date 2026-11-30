"""Appendix A-14: soil carbon and water holding capacity (MATLAB: Method_A14.m)."""
import numpy as np


def method_a14(CO2e_P, CO2e_B, RZDW, PWA, root_depth, root_area, NTR) -> float:
    """Volume captured by the increase in soil water holding capacity.

    Params:
        CO2e_P     -- CO2e with project (kg).
        CO2e_B     -- CO2e baseline (kg).
        RZDW       -- Root zone dry weight (kg).
        PWA        -- Plant available water coefficient ((m/m)/(kg/kg)).
        root_depth -- Root zone depth (m).
        root_area  -- Root zone area (m2).
        NTR        -- Number of times recharged per year.

    Returns:
        VC -- Volume captured (m3).
    """
    F_CO2e = 1.0 / 3.67
    C_CO2 = np.float64(CO2e_P) - np.float64(CO2e_B)
    CA_SOC = C_CO2 * F_CO2e
    with np.errstate(divide="ignore", invalid="ignore"):
        CR_SOC = CA_SOC / np.float64(RZDW)
    CWHC = CR_SOC * PWA
    CSSC = CWHC * root_depth * root_area
    return float(NTR * CSSC)
