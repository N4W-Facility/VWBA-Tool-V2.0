"""Basin metrics computed from clipped layers (MATLAB: ClipInfo.m).

Reprojection to UTM is done beforehand by the data layer; these functions
receive arrays and pixel areas.
"""
import numpy as np

from .numeric import matlab_round, nansum, pixel_area_deg

RESTORATION_CLASSES = (2, 3, 6, 7, 8)
BIODIVERSITY_LIMITS = (0, 20, 40, 60, 80, 100)
RIVER_COVERAGE_PERCENT = 51


def basin_area_m2(basin_mask, cellsize_deg) -> float:
    """Basin area from the mask in geographic coordinates (1 inside, NaN outside)."""
    return nansum(basin_mask) * pixel_area_deg(cellsize_deg)


def lakes_area_m2(lakes) -> float:
    """Wetland area: each pixel value divided by 10 is hectares."""
    return nansum(np.nan_to_num(np.asarray(lakes, dtype=float))) / 10 * 1e4


def land_cover_area_m2(lulc_utm, classes, utm_pixel_area_m2) -> float:
    """Area covered by the given classes. Forest is class 2, agriculture 4."""
    return float(np.isin(np.asarray(lulc_utm), classes).sum() * utm_pixel_area_m2)


def biodiversity_areas_m2(biodiversity_utm, utm_pixel_area_m2) -> np.ndarray:
    """Area per importance interval (0-20, ... 80-100]; the sixth element is 0."""
    values = np.asarray(biodiversity_utm, dtype=float)
    values = np.where(values == -999, np.nan, values)
    areas = np.zeros(len(BIODIVERSITY_LIMITS))
    for i, (low, high) in enumerate(zip(BIODIVERSITY_LIMITS, BIODIVERSITY_LIMITS[1:])):
        areas[i] = ((values > low) & (values <= high)).sum() * utm_pixel_area_m2
    return areas


def population(people_utm_per_km2, utm_pixel_area_m2) -> float:
    """People in the basin from a density layer expressed per km2."""
    density = np.asarray(people_utm_per_km2, dtype=float) / 1000 ** 2
    return matlab_round(nansum(density) * utm_pixel_area_m2)


def points_in_polygon(x, y, polygon_x, polygon_y) -> np.ndarray:
    """Even-odd test. The polygon may have several rings separated by NaN."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    px = np.asarray(polygon_x, dtype=float)
    py = np.asarray(polygon_y, dtype=float)
    inside = np.zeros(x.shape, dtype=bool)
    breaks = np.flatnonzero(np.isnan(px))
    for start, end in zip(np.r_[0, breaks + 1], np.r_[breaks, px.size]):
        rx, ry = px[start:end], py[start:end]
        if rx.size < 3:
            continue
        for x1, y1, x2, y2 in zip(rx, ry, np.roll(rx, -1), np.roll(ry, -1)):
            if y1 == y2:
                continue
            crosses = (y1 > y) != (y2 > y)
            inside ^= crosses & (x < x1 + (y - y1) * (x2 - x1) / (y2 - y1))
    return inside


def filter_rivers_by_coverage(lines, polygon_x, polygon_y,
                              threshold_percent: float = RIVER_COVERAGE_PERCENT) -> list[int]:
    """Indices of the river reaches with enough vertices inside the basin.

    Params:
        lines -- Sequence of (x, y) vertex arrays, one per reach.

    If none reaches the threshold, the best covered reach is returned
    (MATLAB: filterLinesByPolygonCoverage.m).
    """
    px = np.asarray(polygon_x, dtype=float)
    py = np.asarray(polygon_y, dtype=float)
    box = (np.nanmin(px), np.nanmin(py), np.nanmax(px), np.nanmax(py))
    selected, best, best_percent = [], None, -1.0
    for i, (lx, ly) in enumerate(lines):
        lx = np.asarray(lx, dtype=float)
        ly = np.asarray(ly, dtype=float)
        keep = ~np.isnan(lx)
        lx, ly = lx[keep], ly[keep]
        if lx.size == 0 or (lx.max() < box[0] or lx.min() > box[2]
                            or ly.max() < box[1] or ly.min() > box[3]):
            continue
        percent = points_in_polygon(lx, ly, px, py).mean() * 100
        if percent >= threshold_percent:
            selected.append(i)
        if percent > best_percent:
            best, best_percent = i, percent
    if not selected and best is not None:
        selected = [best]
    return selected
