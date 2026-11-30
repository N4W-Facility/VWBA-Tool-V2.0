"""Calculation methods, one module per appendix ("A" = Anexo) of the VWBA guide."""
from .a01_curve_number import method_a1
from .a02_withdrawal import method_a2
from .a13_nonpoint_source import method_a13
from .a14_soil_carbon import method_a14
from .a15_recharge import method_a15
from .zhang_et import etp_zhang

__all__ = ["method_a1", "method_a2", "method_a13", "method_a14", "method_a15", "etp_zhang"]
