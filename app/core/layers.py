"""Layers derived from land cover and lookup tables (MATLAB: ClipInfo.m)."""
import csv

import numpy as np

from .timeseries import to_float

LULC_CLASSES = range(9)        # 0 ice ... 8 sparse vegetation
SOIL_GROUPS = range(1, 5)      # hydrologic groups A, B, C, D
SOC_COLUMN, CANOPY_COLUMN = 4, 5


def read_cn_table(path) -> np.ndarray:
    """Read CN.csv into a [class, column] array with columns A, B, C, D, SOC, CS."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.reader(f))[1:]
    return np.array([[to_float(c) for c in row[2:]] for row in rows if row])


def curve_number_layer(lulc, soil_group, table) -> np.ndarray:
    """Curve Number per pixel from land cover and hydrologic soil group.

    Pixels without a valid combination keep the soil group value, as in MATLAB.
    """
    lulc = np.asarray(lulc)
    soil_group = np.asarray(soil_group)
    cn = np.array(soil_group, dtype=np.float32)
    for i in LULC_CLASSES:
        for j in SOIL_GROUPS:
            cn[(lulc == i) & (soil_group == j)] = table[i, j - 1]
    return cn


def soil_carbon_layer(lulc, lulc_utm, soil_group, table, utm_pixel_area_m2) -> np.ndarray:
    """Soil organic carbon (ton per pixel).

    The table gives ton/ha; each pixel gets the area per pixel of its class
    measured on the UTM grid.

    Params:
        lulc              -- Land cover in geographic coordinates.
        lulc_utm          -- The same land cover reprojected to UTM.
        soil_group        -- Layer used as the base grid.
        table             -- Output of read_cn_table().
        utm_pixel_area_m2 -- Area of one UTM pixel (m2).
    """
    lulc = np.asarray(lulc)
    values = soil_carbon_values(class_counts(lulc), class_counts(lulc_utm), table, utm_pixel_area_m2)
    soc = np.array(soil_group, dtype=np.float32)
    for i, value in values.items():
        soc[lulc == i] = value
    return soc


def class_counts(lulc) -> np.ndarray:
    """Pixels of each land cover class (the counts of several blocks can be added)."""
    lulc = np.asarray(lulc)
    return np.array([(lulc == i).sum() for i in LULC_CLASSES], dtype=np.int64)


def soil_carbon_values(counts, utm_counts, table, utm_pixel_area_m2) -> dict:
    """{class: ton per pixel} of the classes present, from the pixel counts."""
    return {i: table[i, SOC_COLUMN] * (((utm_counts[i] * utm_pixel_area_m2) / counts[i]) / 10000)
            for i in LULC_CLASSES if counts[i]}


def canopy_storage_layer(lulc, soil_group, table) -> np.ndarray:
    """Canopy interception (%) per pixel from land cover."""
    lulc = np.asarray(lulc)
    canopy = np.array(soil_group, dtype=np.float32)
    for i in LULC_CLASSES:
        canopy[lulc == i] = table[i, CANOPY_COLUMN]
    return canopy
