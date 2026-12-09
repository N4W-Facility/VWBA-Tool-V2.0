"""Soil carbon and bulk density.

MATLAB: BD_Without_AgriPrac.m, CO2e_Without_AgriPrac.m, CO2e_With_AgriPrac.m.

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# Parameters of A-14 (soil water holding capacity) from the project layers
# ("Global Database" buttons):
#   - bulk_density_mean      : average bulk density (BD.tif)
#   - co2e_without_practices : CO2e stored in the soil of the basin (SOC.tif)
#   - co2e_with_practices    : the same after the practices raise the SOC of
#                              the agricultural portfolio by 2.7 %
# The MATLAB files of this module have no DESCRIPTION/INPUTS block: units
# and sources below come from the database description
# (config/knowledge/tool/) and from layers.soil_carbon_layer().
#
# -------------------------------------------------------------------------
#                               REFERENCES
# -------------------------------------------------------------------------
# Powlson, D. S., Stirling, C. M., Thierfelder, C., White, R. P., & Jat, M.
# L. (2016). Does conservation agriculture deliver climate change mitigation
# through soil carbon sequestration in tropical agro-ecosystems?
# Agriculture, Ecosystems & Environment, 220, 164-174.
"""
import numpy as np

from ..numeric import matlab_round, nanmean, nansum

# Ratio CO2e / C [-]: molar mass of CO2 / C (44/12)
CO2E_PER_CARBON = 3.67
# SOC with practices / SOC without [-]. Average annual SOC increase of the
# conservation agriculture studies compiled from Powlson et al. (2016):
# 2.7 % (DataBase.xlsx, sheet Params_Methods;
# config/knowledge/tool/parameters.md)
SOC_INCREASE_FACTOR = 1.027
# Bulk densities below this value are no data [kg/m3]
MIN_BULK_DENSITY = 1000


def bulk_density_mean(bulk_density, weights=None) -> float:
    """Mean bulk density (kg/m3), ignoring values below 1000.

    # INPUTS
    #   bulk_density [kg/m3] : Bulk density per pixel (project BD.tif)
    # OUTPUTS
    #   BD_avg       [kg/m3] : Average, rounded to an integer as in MATLAB
    """
    # Bulk density [kg/m3]
    bd = np.array(bulk_density, dtype=float)
    # Values below 1000 kg/m3 are no data
    bd[bd < MIN_BULK_DENSITY] = np.nan
    # Average bulk density [kg/m3], rounded to 0 decimals
    # weights: real pixel areas (docs/estado.md); None = simple mean of MATLAB
    return matlab_round(nanmean(bd, weights))


def co2e_without_practices(soil_carbon) -> float:
    """Total CO2e of the basin from the soil carbon layer (ton per pixel).

    # INPUTS
    #   soil_carbon [ton C/pixel] : Soil organic carbon (project SOC.tif,
    #                               built from the SOC column of CN.csv in
    #                               ton/ha times the pixel area)
    # OUTPUTS
    #   CO2e        [ton CO2e]    : CO2e stored in the soil of the basin.
    #                               The A-14 indicator converts it to kg
    """
    # Total SOC [ton C], rounded to an integer as in MATLAB, times
    # CO2e / C -> CO2e [ton CO2e]
    return matlab_round(nansum(soil_carbon)) * CO2E_PER_CARBON


def co2e_with_practices(soil_carbon, portfolio) -> float:
    """Total CO2e after raising the carbon of the portfolio pixels by 2.7 %.

    # INPUTS
    #   soil_carbon [ton C/pixel] : Soil organic carbon (project SOC.tif)
    #   portfolio   [-]           : 1 = pixel with practices
    #                               (Portfolio_AgriPrac.tif)
    # OUTPUTS
    #   CO2e        [ton CO2e]    : CO2e stored in the soil with practices
    """
    # Soil organic carbon [ton C/pixel]
    soc = np.array(soil_carbon)
    # Pixels of the agricultural portfolio
    selected = np.asarray(portfolio) == 1
    # SOC increase by the practices: +2.7 % [ton C/pixel]
    soc[selected] = soc[selected] * SOC_INCREASE_FACTOR
    # Total SOC [ton C], rounded to an integer, times CO2e / C [ton CO2e]
    return matlab_round(nansum(soc)) * CO2E_PER_CARBON
