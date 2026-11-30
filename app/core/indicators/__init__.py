"""The 20 volumetric water benefit indicators, one module per activity.

All results are in m3. INDICATORS gives the order used by the report.
"""
from . import agricultural, conservation, demand, infrastructure, wash

# Position in this tuple + 1 = row of config/report/Info_html.csv (MATLAB ReadVWB.m)
INDICATORS = (
    "ap1", "ap2", "ap3",
    "wcn1", "wcn2", "wcn3", "wcn4", "wcn5",
    "ggi1", "ggi2", "ggi3", "ggi4", "ggi5", "ggi7", "ggi6",
    "cr_runoff", "cr_recharge", "cr_soil_water",
    "wash_provided", "wash_treated",
)

__all__ = ["agricultural", "conservation", "demand", "infrastructure", "wash", "INDICATORS"]
