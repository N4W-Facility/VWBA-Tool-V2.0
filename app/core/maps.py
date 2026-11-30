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
    Image.fromarray(rgba, "RGBA").save(stream, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(stream.getvalue()).decode("ascii")


def layer_image(name: str, data) -> dict:
    """Image, legend and (for small grids) values of a layer."""
    label, ramp = LAYERS[name]
    data = np.asarray(data, dtype=float)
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
    if data.size <= MAX_HOVER_CELLS:
        values = [round(v, 2) if math.isfinite(v) else None for v in data.ravel().tolist()]
    return {"name": name, "label": label, "image": data_url(rgba), "legend": result,
            "values": values}


def portfolio_image(kind: str, chosen) -> str:
    """Pixels of a portfolio (values > 0) in the colour of its kind."""
    chosen = np.asarray(chosen, dtype=float)
    rgba = np.zeros((*chosen.shape, 4), np.uint8)
    rgba[np.nan_to_num(chosen) > 0] = [*_rgb(PORTFOLIO_COLORS[kind]), 255]
    return data_url(rgba)


def project_vectors(folder) -> dict:
    """Basin polygon, rivers and outlet of 01-Basins (missing files give empty lists)."""
    basins = folder / "01-Basins"

    def parts(name):
        path = basins / f"{name}.shp"
        return [p for shape in read_shapes(path) for p in shape] if path.is_file() else []

    outlet = parts("Point")
    return {"basin": parts("Basin"), "rivers": parts("Rivers"),
            "outlet": outlet[0][0] if outlet else None}


def relief(dem_path, center, half: float = 0.3, scale: int = 8) -> dict | None:
    """Shaded relief around a point, from a regional DEM of the database."""
    if not dem_path.is_file():
        return None
    limit = Image.MAX_IMAGE_PIXELS
    Image.MAX_IMAGE_PIXELS = None          # regional layers of the app's own database
    try:
        with Image.open(dem_path) as image:
            res = float(image.tag_v2[_PIXEL_SCALE][0])
            tie = image.tag_v2[_TIEPOINT]
            left, top = tie[3] - tie[0] * res, tie[4] + tie[1] * res
            col = int((center[0] - half - left) / res)
            row = int((top - (center[1] + half)) / res)
            size = max(2, round(2 * half / res))
            dem = np.array(image.crop((col, row, col + size, row + size)), dtype=np.float32)
    finally:
        Image.MAX_IMAGE_PIXELS = limit
    dem[dem < -1000] = np.nan
    if not np.isfinite(dem).any():
        return None
    dem = np.nan_to_num(dem, nan=float(np.nanmin(dem)))
    big = np.array(Image.fromarray(dem).resize((size * scale,) * 2, Image.BICUBIC))
    gy, gx = np.gradient(big, res / scale * 110567)
    slope = np.arctan(np.hypot(gx, gy) * 2.2)
    aspect = np.arctan2(gy, -gx)
    azimuth, altitude = math.radians(135), math.radians(45)
    shade = np.clip(math.sin(altitude) * np.cos(slope)
                    + math.cos(altitude) * np.sin(slope) * np.cos(azimuth - aspect), 0, 1)
    t = (big - big.min()) / (np.ptp(big) or 1)
    stops = [0, .35, .65, 1]
    tint = np.array([[196, 214, 190], [226, 224, 196], [205, 186, 160], [236, 232, 226]])
    rgb = np.stack([np.interp(t, stops, tint[:, i]) for i in range(3)], axis=-1)
    rgba = np.full((*big.shape, 4), 255, np.uint8)
    rgba[..., :3] = np.clip(rgb * (0.55 + 0.62 * shade[..., None]), 0, 255).astype(np.uint8)
    west, north = left + col * res, top - row * res
    return {"image": data_url(rgba),
            "bounds": [west, north - size * res, west + size * res, north]}
