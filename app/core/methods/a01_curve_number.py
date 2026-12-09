"""Appendix A-1: Curve Number method (MATLAB: Method_A1.m).

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# The Curve Number method enables estimation of the volumetric benefit of
# the following activities using the referenced output indicators below:
#   - Land conservation
#   - Land cover restoration
#   - Agricultural best management practices (BMPs)
#
# -------------------------------------------------------------------------
#                                INPUTS
# -------------------------------------------------------------------------
#   P   [mm]  : Precipitation
#   CN  [Ad]  : Curve Number
#
# -------------------------------------------------------------------------
#                                OUTPUTS
# -------------------------------------------------------------------------
#   Q   [mm]  : Runoff
"""
import numpy as np


def method_a1(P, CN) -> np.ndarray:
    """Runoff (mm) from precipitation (mm) with the SCS Curve Number method.

    Params:
        P  -- Precipitation (mm), scalar or array.
        CN -- Curve Number (Ad), scalar or array.

    Returns:
        Q -- Runoff (mm), with the broadcast shape of P and CN.
    """
    P = np.asarray(P)
    CN = np.asarray(CN)
    # CN = 0 or P + 0.8*S = 0 give Inf/NaN in MATLAB; numpy must not warn about it
    with np.errstate(divide="ignore", invalid="ignore"):
        # Potential maximum retention after runoff begins [mm]
        S = (25400.0 / CN) - 254.0
        # Runoff [mm]
        Q = ((P - 0.2 * S) ** 2) / (P + 0.8 * S)
    # Check zero values: no runoff while P does not exceed the initial
    # abstraction (0.2*S) [mm]
    return np.where(P <= 0.2 * S, 0.0, Q)
