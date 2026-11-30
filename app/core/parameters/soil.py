"""Mean soil properties of the basin.

MATLAB: CC_Avg.m, PWP_Avg.m, Smax_Avg.m, Ks_Avg.m.
Water layers are stored as percentage; soil depth in mm, capped at 500.
"""
import numpy as np

from ..numeric import nanmean, nansum, pixel_area_deg

MAX_SOIL_DEPTH_MM = 500


def _mean_water_depth(percent_layer, soil_depth, cellsize_deg, basin_area_m2) -> float:
    """Water stored in the root zone, expressed as mean depth (mm) over the basin."""
    water = np.array(percent_layer, dtype=np.float32) * np.float32(1 / 100)
    water[water == 0] = np.nan
    depth = np.array(soil_depth, dtype=np.float32)
    depth[depth > MAX_SOIL_DEPTH_MM] = MAX_SOIL_DEPTH_MM
    volume = water * (depth * np.float32(1 / 1000)) * np.float32(pixel_area_deg(cellsize_deg))
    return (nansum(volume) / basin_area_m2) * 1000


def field_capacity_mean(field_capacity, soil_depth, cellsize_deg, basin_area_m2) -> float:
    """Field capacity (mm)."""
    return _mean_water_depth(field_capacity, soil_depth, cellsize_deg, basin_area_m2)


def wilting_point_mean(wilting_point, soil_depth, cellsize_deg, basin_area_m2) -> float:
    """Permanent wilting point (mm)."""
    return _mean_water_depth(wilting_point, soil_depth, cellsize_deg, basin_area_m2)


def max_soil_storage_mean(max_storage, soil_depth, cellsize_deg, basin_area_m2) -> float:
    """Maximum soil water storage (mm)."""
    return _mean_water_depth(max_storage, soil_depth, cellsize_deg, basin_area_m2)


def saturated_conductivity_mean(conductivity) -> float:
    """Mean saturated hydraulic conductivity, ignoring zeros."""
    ks = np.array(conductivity, dtype=float)
    ks[ks == 0] = np.nan
    return nanmean(ks)
