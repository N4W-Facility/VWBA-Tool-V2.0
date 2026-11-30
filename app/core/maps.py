"""Images and georeference of the layers, to draw them on the map (no calculations)."""
import base64
import io
import math

import numpy as np
from PIL import Image

from .raster import Raster
from .vector import read_shapes

_TIEPOINT, _PIXEL_SCALE, _GEO_KEYS = 33922, 33550, 34735

LAND_COVER = {
    0: ("Ice", "#e8f4f8"), 1: ("Water", "#4a90d9"), 2: ("Forest", "#2f6b3a"),
    3: ("Grassland", "#b7d77a"), 4: ("Agriculture", "#e8c45a"), 5: ("Urban", "#c0504d"),
    6: ("Bare areas", "#c9b8a6"), 7: ("Shrublands", "#7a9a55"), 8: ("Sparse vegetation", "#cfd8a8"),
}
# layer name -> (label, ramp colours); None = land cover classes
LAYERS = {
    "LULC": ("Land cover (today)", None),
    "LULC_BaU": ("Land cover (business as usual)", None),
    "CN": ("Curve number", ("#eef5fb", "#0d366b")),
    "P": ("Precipitation (mm/yr)", ("#eef7f5", "#0b5e6e")),
    "ETP": ("Potential evapotranspiration (mm/yr)", ("#fdf3e7", "#8a3c0e")),
    "DEM": ("Elevation (m)", ("#eef3e6", "#5a4630")),
}
PORTFOLIO_COLORS = {"agricultural": "#c2255c", "conservation": "#0891b2"}
MAX_HOVER_CELLS = 250_000      # larger grids do not send their values to the map
MAX_IMAGE_SIDE = 2048          # larger layers are drawn with one pixel of every few


def _thinned(data: np.ndarray) -> np.ndarray:
    step = max(1, math.ceil(max(data.shape) / MAX_IMAGE_SIDE))
    return data[::step, ::step]


def _rgb(color: str):
    return [int(color[i:i + 2], 16) for i in (1, 3, 5)]


def bounds(raster: Raster) -> list[float]:
    """[west, south, east, north] of a layer read with its real pixel size."""
    scale = raster.geotags[_PIXEL_SCALE][1]
    tie = raster.geotags[_TIEPOINT][1]
    west = tie[3] - tie[0] * raster.cellsize
    north = tie[4] + tie[1] * raster.cellsize
    keys = raster.geotags.get(_GEO_KEYS, (None, ()))[1]
    is_point = dict(zip(keys[4::4], keys[7::4])).get(1025) == 2
    # A layer stored as postings but not stretched has the tie point at a pixel centre
    if is_point and math.isclose(raster.cellsize, float(scale[0])):
        west -= raster.cellsize / 2
        north += raster.cellsize / 2
    rows, cols = raster.data.shape
    return [west, north - rows * raster.cellsize, west + cols * raster.cellsize, north]


def data_url(rgba: np.ndarray) -> str:
    stream = io.BytesIO()
    Image.fromarray(rgba, "RGBA").save(stream, "PNG", optimize=rgba.size < 1_000_000)
    return "data:image/png;base64," + base64.b64encode(stream.getvalue()).decode("ascii")


def layer_image(name: str, data) -> dict:
    """Image, legend and (for small grids) values of a layer."""
    label, ramp = LAYERS[name]
    full = np.asarray(data)
    data = np.asarray(_thinned(full), dtype=float)
    valid = np.isfinite(data)
    rgba = np.zeros((*data.shape, 4), np.uint8)
    if ramp is None:
        legend = []
        for code in np.unique(data[valid]):
            title, color = LAND_COVER.get(int(code), (f"Class {int(code)}", "#999999"))
            rgba[data == code] = [*_rgb(color), 255]
            legend.append({"value": int(code), "label": title, "color": color})
        result = {"classes": legend}
    else:
        low, high = (float(data[valid].min()), float(data[valid].max())) if valid.any() else (0.0, 0.0)
        t = np.nan_to_num((data - low) / ((high - low) or 1))[..., None]
        start, end = (np.array(_rgb(c), float) for c in ramp)
        rgba[..., :3] = np.clip(start + (end - start) * t, 0, 255).astype(np.uint8)
        rgba[..., 3] = np.where(valid, 255, 0)
        result = {"ramp": list(ramp), "min": low, "max": high}
    values = None
    if full.size <= MAX_HOVER_CELLS:
        values = [round(v, 2) if math.isfinite(v) else None for v in data.ravel().tolist()]
    return {"name": name, "label": label, "image": data_url(rgba), "legend": result,
            "values": values}


def portfolio_image(kind: str, chosen) -> str:
    """Pixels of a portfolio (values > 0) in the colour of its kind."""
    chosen = np.asarray(_thinned(np.asarray(chosen)), dtype=float)
    rgba = np.zeros((*chosen.shape, 4), np.uint8)
    rgba[np.nan_to_num(chosen) > 0] = [*_rgb(PORTFOLIO_COLORS[kind]), 255]
    return data_url(rgba)


MAX_RIVER_VERTICES = 40_000      # more than this cannot be told apart on screen
MAX_BASIN_VERTICES = 8_000


def project_vectors(folder) -> dict:
    """Basin polygon, rivers and outlet of 01-Basins (missing files give empty lists).

    Only to draw: large basins lose their smallest rivers and boundary detail.
    """
    basins = folder / "01-Basins"

    def parts(name):
        path = basins / f"{name}.shp"
        return [p for shape in read_shapes(path) for p in shape] if path.is_file() else []

    outlet = parts("Point")
    basin, rivers = parts("Basin"), parts("Rivers")
    step = math.ceil(sum(map(len, basin)) / MAX_BASIN_VERTICES) if basin else 1
    if step > 1:
        basin = [ring[::step] + [ring[-1]] for ring in basin if len(ring) > step]
    if sum(map(len, rivers)) > MAX_RIVER_VERTICES:
        rivers = _main_rivers(basins / "Rivers.shp", rivers)
    return {"basin": basin, "rivers": rivers, "outlet": outlet[0][0] if outlet else None}


def _main_rivers(path, rivers) -> list:
    """The reaches that drain the largest areas, up to MAX_RIVER_VERTICES."""
    size = [len(r) for r in rivers]
    order = range(len(rivers))
    try:
        from osgeo import ogr

        source = ogr.Open(str(path))
        upland = [feature.GetField("UPLAND_SKM") for feature in source.GetLayer()]
        if len(upland) == len(rivers):
            order = sorted(order, key=lambda i: -upland[i])
    except (ImportError, KeyError, RuntimeError):
        order = sorted(order, key=lambda i: -size[i])
    kept, total = [], 0
    for i in order:
        total += size[i]
        if total > MAX_RIVER_VERTICES:
            break
        kept.append(rivers[i])
    return kept


def shade(dem, cell_m: float) -> np.ndarray:
    """RGB shaded relief of an elevation array (m); pixel size in metres."""
    dem = np.asarray(dem, dtype=np.float32)
    dem = np.where(dem < -1000, np.nan, dem)
    dem = np.nan_to_num(dem, nan=float(np.nanmin(dem)) if np.isfinite(dem).any() else 0.0)
    if min(dem.shape) > 1:
        gy, gx = np.gradient(dem, cell_m)
    else:
        gy = gx = np.zeros(dem.shape)
    slope = np.arctan(np.hypot(gx, gy) * 2.2)
    aspect = np.arctan2(gy, -gx)
    azimuth, altitude = math.radians(135), math.radians(45)
    light = np.clip(math.sin(altitude) * np.cos(slope)
                    + math.cos(altitude) * np.sin(slope) * np.cos(azimuth - aspect), 0, 1)
    t = (dem - dem.min()) / (np.ptp(dem) or 1)
    stops = [0, .35, .65, 1]
    tint = np.array([[196, 214, 190], [226, 224, 196], [205, 186, 160], [236, 232, 226]])
    rgb = np.stack([np.interp(t, stops, tint[:, i]) for i in range(3)], axis=-1)
    return np.clip(rgb * (0.55 + 0.62 * light[..., None]), 0, 255).astype(np.uint8)


def relief(dem_path, bounds, pixels: int = 1200) -> dict | None:
    """Shaded relief of a box [west, south, east, north] from a regional DEM.

    Only the window is read, with at most `pixels` per side, so any size is fast.
    """
    if not dem_path.is_file():
        return None
    from osgeo import gdal

    gdal.UseExceptions()
    dataset = gdal.Open(str(dem_path))
    x0, dx, _, y0, _, dy = dataset.GetGeoTransform()
    col0 = max(0, int((bounds[0] - x0) / dx))
    row0 = max(0, int((bounds[3] - y0) / dy))
    cols = min(dataset.RasterXSize, math.ceil((bounds[2] - x0) / dx)) - col0
    rows = min(dataset.RasterYSize, math.ceil((bounds[1] - y0) / dy)) - row0
    if cols < 2 or rows < 2:
        return None
    # Large windows are reduced (GDAL uses the overviews); small ones are smoothed up
    factor = max(cols, rows) / pixels
    factor = factor if factor > 1 else max(factor, 1 / 8)
    width, height = max(2, round(cols / factor)), max(2, round(rows / factor))
    dem = dataset.GetRasterBand(1).ReadAsArray(
        col0, row0, cols, rows, buf_xsize=width, buf_ysize=height,
        buf_type=gdal.GDT_Float32,
        resample_alg=gdal.GRIORA_Cubic if factor < 1 else gdal.GRIORA_Average)
    dem[dem < -1000] = np.nan
    if not np.isfinite(dem).any():
        return None
    rgba = np.full((height, width, 4), 255, np.uint8)
    rgba[..., :3] = shade(dem, dx * cols / width * 110567)
    west, north = x0 + col0 * dx, y0 + row0 * dy
    return {"image": data_url(rgba),
            "bounds": [west, north + rows * dy, west + cols * dx, north]}
