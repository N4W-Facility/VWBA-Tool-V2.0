"""Appendix A-13: nonpoint source pollutant reduction (MATLAB: Method_A13.m).

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# Volume improved by an activity that reduces nonpoint source pollution: the
# post-project runoff (or recharge) is weighted by the fraction of the needed
# improvement the activity achieves and by the fraction of the water quality
# challenges it addresses.
#
# -------------------------------------------------------------------------
#                                INPUTS
# -------------------------------------------------------------------------
#   Q   [m3] : Post-project runoff or post-project recharge
#   IIA      : Incremental improvement by activity
#   TIN      : Total improvement needed (same unit as IIA)
#   NA  [-]  : Number of WQ challenges addressed by the activity
#   NL  [-]  : Number of WQ challenges caused by the land use
#
# -------------------------------------------------------------------------
#                                OUTPUTS
# -------------------------------------------------------------------------
#   VI  [m3] : Volume improved
"""
import numpy as np


def method_a13(Q, IIA, TIN, NA, NL) -> float:
    """Volume improved by reducing nonpoint source pollution.

    Params:
        Q   -- Post-project runoff or recharge (m3).
        IIA -- Incremental Improvement by Activity.
        TIN -- Total Improvement Needed.
        NA  -- Number of water quality challenges addressed by the activity.
        NL  -- Number of water quality challenges caused by the land use.

    Returns:
        VI -- Volume improved (m3). As in MATLAB, a zero TIN or NL gives Inf or NaN.
    """
    # A zero TIN or NL gives Inf/NaN as in MATLAB; numpy must not warn about it
    with np.errstate(divide="ignore", invalid="ignore"):
        # Fraction improved [Ad]
        FI = np.float64(IIA) / np.float64(TIN)
        # Fraction of challenges addressed [Ad]
        FCA = np.float64(NA) / np.float64(NL)
        # Volume improved [m3]
        return float(np.float64(Q) * FI * FCA)
