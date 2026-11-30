"""Soil carbon and bulk density.

MATLAB: BD_Without_AgriPrac.m, CO2e_Without_AgriPrac.m, CO2e_With_AgriPrac.m.
"""
import numpy as np

from ..numeric import matlab_round, nanmean, nansum

CO2E_PER_CARBON = 3.67
SOC_INCREASE_FACTOR = 1.027
MIN_BULK_DENSITY = 1000


def bulk_density_mean(bulk_density) -> float:
    """Mean bulk density (kg/m3), ignoring values below 1000."""
    bd = np.array(bulk_density, dtype=float)
    bd[bd < MIN_BULK_DENSITY] = np.nan
    return matlab_round(nanmean(bd))


def co2e_without_practices(soil_carbon) -> float:
    """Total CO2e of the basin from the soil carbon layer (ton per pixel)."""
    return matlab_round(nansum(soil_carbon)) * CO2E_PER_CARBON


def co2e_with_practices(soil_carbon, portfolio) -> float:
    """Total CO2e after raising the carbon of the portfolio pixels by 2.7 %."""
    soc = np.array(soil_carbon)
    selected = np.asarray(portfolio) == 1
    soc[selected] = soc[selected] * SOC_INCREASE_FACTOR
    return matlab_round(nansum(soc)) * CO2E_PER_CARBON
