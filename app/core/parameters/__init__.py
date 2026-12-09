"""Basin parameters computed from the project layers ("Global Database" buttons)."""
from .carbon import bulk_density_mean, co2e_with_practices, co2e_without_practices
from .curve_number import cn_with_agricultural_practices, cn_with_conservation, cn_without_practices
from .soil import field_capacity_mean, max_soil_storage_mean, saturated_conductivity_mean, wilting_point_mean

# Default values offered by the MATLAB app. Sources: DataBase.xlsx, sheet
# Params_Methods (config/knowledge/tool/parameters.md)

# Plant available water holding capacity coefficient [(m/m)/(kg/kg)] (A-14).
# Bagnall et al. (2022): +10 g/kg (1 %) of SOC in noncalcareous soils gives
# on average +3.0 mm / 100 mm of soil (0.03 m3/m3) of available water
# holding capacity, across all soil texture classes
DEFAULT_PAW_COEFFICIENT = 3.0
# Root zone depth [m] (A-14). Haberle & Svoboda (2015) give 68 cm, but the
# largest carbon changes occur in the first 15 cm of the soil: 15 cm is used
# so as not to overestimate the benefit
DEFAULT_ROOT_DEPTH_M = 0.15
# Per capita water volume [L/person/day] (WASH, A-3): default of Appendix
# A-3 for full access to water (WHO and UNICEF, 2000)
DEFAULT_PER_CAPITA_L_DAY = 20.0

__all__ = [
    "bulk_density_mean", "co2e_with_practices", "co2e_without_practices",
    "cn_with_agricultural_practices", "cn_with_conservation", "cn_without_practices",
    "field_capacity_mean", "max_soil_storage_mean", "saturated_conductivity_mean",
    "wilting_point_mean", "DEFAULT_PAW_COEFFICIENT", "DEFAULT_ROOT_DEPTH_M",
    "DEFAULT_PER_CAPITA_L_DAY",
]
