"""Appendix A-13: nonpoint source pollutant reduction (MATLAB: Method_A13.m)."""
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
    with np.errstate(divide="ignore", invalid="ignore"):
        FI = np.float64(IIA) / np.float64(TIN)
        FCA = np.float64(NA) / np.float64(NL)
        return float(np.float64(Q) * FI * FCA)
