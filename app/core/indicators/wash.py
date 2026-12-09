"""Water, sanitation and hygiene (WASH).

The same appendices and formulas as GGI3 (Appendix A-3, volume provided) and
GGI2 (Appendix A-6, volume treated), with all their estimation methods (see
indicators/infrastructure.py). The default methods are the MATLAB ones:
beneficiaries for the volume provided and a typed annual volume for the volume
treated.
"""
from .infrastructure import ggi2_volume_treated, ggi3_volume_provided

# WASH – Volume provided: same parameters and methods as GGI3
wash_volume_provided = ggi3_volume_provided

# WASH – Volume treated: same parameters and methods as GGI2
wash_volume_treated = ggi2_volume_treated
