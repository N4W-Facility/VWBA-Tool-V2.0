"""Appendix A-14: soil carbon and water holding capacity (MATLAB: Method_A14.m).

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# Volume captured by the increase in the soil water holding capacity that
# comes with a gain in soil organic carbon (SOC).
#
# -------------------------------------------------------------------------
#                                INPUTS
# -------------------------------------------------------------------------
#   CO2e_P     [kg]            : CO2e with project
#   CO2e_B     [kg]            : CO2e baseline
#   RZDW       [kg]            : Root zone dry weight
#   PWA        [(m/m)/(kg/kg)] : Plant available water holding capacity
#                                coefficient
#   root_depth [m]             : Root zone depth
#   root_area  [m2]            : Root zone area
#   NTR        [-]             : Number of times recharged per year
#                                (the MATLAB header says "(day)", but the
#                                formula multiplies a volume by it: it is a
#                                count)
#
# -------------------------------------------------------------------------
#                                OUTPUTS
# -------------------------------------------------------------------------
#   VC         [m3]            : Volume captured
"""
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
    # Ratio of absolute SOC to CO2e [-]: 1 / 3.67 (molar mass CO2 / C = 44/12)
    F_CO2e = 1.0 / 3.67
    # Change in carbon storage [kg CO2e]
    C_CO2 = np.float64(CO2e_P) - np.float64(CO2e_B)
    # Change in absolute SOC content [kg]
    CA_SOC = C_CO2 * F_CO2e
    # RZDW = 0 gives Inf/NaN as in MATLAB; numpy must not warn about it
    with np.errstate(divide="ignore", invalid="ignore"):
        # Change in relative SOC content [kg/kg]
        CR_SOC = CA_SOC / np.float64(RZDW)
    # Change in water holding capacity [m/m]
    CWHC = CR_SOC * PWA
    # Change in soil storage capacity [m3]
    CSSC = CWHC * root_depth * root_area
    # Volume captured [m3]
    return float(NTR * CSSC)
