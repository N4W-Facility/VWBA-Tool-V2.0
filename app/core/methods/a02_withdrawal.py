"""Appendix A-2: withdrawal and consumption method (MATLAB: Method_A2.m).

The MATLAB app does not call this function: its WCN buttons repeat the formula
(see indicators/demand.py).

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# The Withdrawal and Consumption methods enable estimation of the volumetric
# benefit of activities that reduce water withdrawal, reduce non-revenue
# water or reduce consumption.
#
# -------------------------------------------------------------------------
#                                INPUTS
# -------------------------------------------------------------------------
#   DFR [volume/day] : Diversion flow rate
#   DD  [day]        : Duration of diversion
#   RFF [Ad]         : Return flow fraction (0 to 1)
#
# -------------------------------------------------------------------------
#                                OUTPUTS
# -------------------------------------------------------------------------
#   WV  [volume]     : Withdrawal volume
#   CV  [volume]     : Consumed volume
#
# MATLAB gives no units: the volume unit of WV and CV is the one used in DFR.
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
    # Withdrawal volume [volume]
    WV = DFR * DD
    # Consumed volume [volume]: the part of the withdrawal that does not return
    CV = WV * (1 - RFF)
    return WV, CV
