"""Mean soil properties of the basin.

MATLAB: CC_Avg.m, PWP_Avg.m, Smax_Avg.m, Ks_Avg.m.
Water layers are stored as percentage; soil depth in mm, capped at 500.

# -------------------------------------------------------------------------
#                              DESCRIPTION
# -------------------------------------------------------------------------
# Average soil water contents of the basin for A-15 ("Global Database"
# buttons): field capacity, permanent wilting point and saturation, as a
# depth of water [mm] over the whole basin, and the average saturated
# hydraulic conductivity [mm/d].
#
# Water content per pixel [m3] = theta [m3/m3] * soil depth [m] * pixel area [m2]
# Basin average [mm]          = sum of the pixels [m3] / basin area [m2] * 1000
"""
import numpy as np

from ..numeric import nanmean, nansum, pixel_area_deg

# Soil depth is limited to 0.5 meters (500 mm) [mm]
MAX_SOIL_DEPTH_MM = 500


def _mean_water_depth(percent_layer, soil_depth, cellsize_deg, basin_area_m2,
                      pixel_areas=None) -> float:
    """Water stored in the root zone, expressed as mean depth (mm) over the basin.

    # INPUTS
    #   percent_layer [%]   : Water content (CC.tif, PMP.tif or Smax.tif)
    #   soil_depth    [mm]  : Soil depth (Soil_Depth.tif)
    #   cellsize_deg  [deg] : Pixel size. MATLAB takes it from Smax.tif for
    #                         Smax and from Soil_Depth.tif for CC and PMP
    #                         (see _soil() in actions.py)
    #   basin_area_m2 [m2]  : Basin area
    #   pixel_areas   [m2]  : Optional real area of each pixel (raster.cell_areas).
    #                         Corrected (docs/estado.md): MATLAB uses
    #                         (cellsize x 110 567 m)^2 for every pixel
    # OUTPUTS
    #   avg           [mm]  : Average water content over the basin
    """
    # Water content [m3/m3]: raster scale factor 1/100 (stored as %)
    water = np.array(percent_layer, dtype=np.float32) * np.float32(1 / 100)
    # Zero is no data
    water[water == 0] = np.nan
    # Soil depth [mm]
    depth = np.array(soil_depth, dtype=np.float32)
    # Soil depth is limited to 0.5 meters (500 mm)
    depth[depth > MAX_SOIL_DEPTH_MM] = MAX_SOIL_DEPTH_MM
    # Water content per pixel [m3] = theta * depth [mm -> m] * pixel area [m2].
    # float32 as in MATLAB (GRIDobj single), so the sums match
    area = pixel_area_deg(cellsize_deg) if pixel_areas is None else np.asarray(pixel_areas)
    volume = water * (depth * np.float32(1 / 1000)) * np.asarray(area, dtype=np.float32)
    # Average water content [mm]: total volume / basin area [m -> mm]
    return (nansum(volume) / basin_area_m2) * 1000


def field_capacity_mean(field_capacity, soil_depth, cellsize_deg, basin_area_m2, pixel_areas=None) -> float:
    """Field capacity (mm). MATLAB: CC_Avg.m, project CC.tif [%]."""
    return _mean_water_depth(field_capacity, soil_depth, cellsize_deg, basin_area_m2, pixel_areas)


def wilting_point_mean(wilting_point, soil_depth, cellsize_deg, basin_area_m2, pixel_areas=None) -> float:
    """Permanent wilting point (mm). MATLAB: PWP_Avg.m, project PMP.tif [%]."""
    return _mean_water_depth(wilting_point, soil_depth, cellsize_deg, basin_area_m2, pixel_areas)


def max_soil_storage_mean(max_storage, soil_depth, cellsize_deg, basin_area_m2, pixel_areas=None) -> float:
    """Maximum soil water storage (mm). MATLAB: Smax_Avg.m, project Smax.tif [%]."""
    return _mean_water_depth(max_storage, soil_depth, cellsize_deg, basin_area_m2, pixel_areas)


def saturated_conductivity_mean(conductivity, weights=None) -> float:
    """Mean saturated hydraulic conductivity, ignoring zeros.

    # MATLAB: Ks_Avg.m
    # INPUTS
    #   conductivity [mm/d] : Saturation hydraulic conductivity (Ks.tif)
    # OUTPUTS
    #   Ks_avg       [mm/d] : Average. MATLAB takes the simple mean of the
    #                         pixels; with weights (real pixel areas) it is
    #                         weighted by area (docs/estado.md)
    """
    # Saturation hydraulic conductivity [mm/d]
    ks = np.array(conductivity, dtype=float)
    # Zero is no data
    ks[ks == 0] = np.nan
    # Average saturation hydraulic conductivity [mm/d]
    return nanmean(ks, weights)
