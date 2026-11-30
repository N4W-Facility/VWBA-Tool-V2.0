"""Appendix A-1: Curve Number method (MATLAB: Method_A1.m)."""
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
    with np.errstate(divide="ignore", invalid="ignore"):
        S = (25400.0 / CN) - 254.0
        Q = ((P - 0.2 * S) ** 2) / (P + 0.8 * S)
    return np.where(P <= 0.2 * S, 0.0, Q)
