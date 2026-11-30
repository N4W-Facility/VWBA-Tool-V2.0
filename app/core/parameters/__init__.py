"""Basin parameters computed from the project layers ("Global Database" buttons)."""
from .carbon import bulk_density_mean, co2e_with_practices, co2e_without_practices
from .curve_number import cn_with_agricultural_practices, cn_with_conservation, cn_without_practices
from .soil import field_capacity_mean, max_soil_storage_mean, saturated_conductivity_mean, wilting_point_mean

# Default values offered by the MATLAB app
DEFAULT_PAW_COEFFICIENT = 3.0        # (m/m)/(kg/kg), Bagnall et al. (2022)
DEFAULT_ROOT_DEPTH_M = 0.15          # m
DEFAULT_PER_CAPITA_L_DAY = 20.0      # L/person/day, WHO and UNICEF (2000)

__all__ = [
    "bulk_density_mean", "co2e_with_practices", "co2e_without_practices",
    "cn_with_agricultural_practices", "cn_with_conservation", "cn_without_practices",
    "field_capacity_mean", "max_soil_storage_mean", "saturated_conductivity_mean",
    "wilting_point_mean", "DEFAULT_PAW_COEFFICIENT", "DEFAULT_ROOT_DEPTH_M",
    "DEFAULT_PER_CAPITA_L_DAY",
]
