"""Appendix A-2: withdrawal and consumption method (MATLAB: Method_A2.m).

The MATLAB app does not call this function: its WCN buttons repeat the formula
(see indicators/demand.py).
"""


def method_a2(DFR, DD, RFF):
    """Withdrawn and consumed volume.

    Params:
        DFR -- Daily flow reduced (volume per day).
        DD  -- Duration (days).
        RFF -- Return flow fraction (Ad, 0 to 1).

    Returns:
        (WV, CV) -- Withdrawn volume and consumed volume.
    """
    WV = DFR * DD
    CV = WV * (1 - RFF)
    return WV, CV
