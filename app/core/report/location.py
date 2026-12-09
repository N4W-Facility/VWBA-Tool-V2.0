"""Location map of the report on a street map (Esri World Street Map).

A road map like the ones of web maps (roads, towns, rivers and names). Google
Maps is not used: its terms do not allow its tiles inside a document without a
paid key.

The tiles that cover the basin are downloaded when the report is exported and
joined into one image; the basin, its rivers and its outlet are drawn on top,
with a scale bar, a north arrow and the attribution that Esri asks for. Without
internet, save_location_figure returns False and the report keeps the shaded
relief made when the basin was created (basin/figure.py).

Web Mercator: the tile (x, y) of zoom z covers 256 x 256 pixels of a world of
256 * 2**z pixels (https://developers.arcgis.com/documentation/mapping-apis-and-services/reference/zoom-levels-and-scale/).
"""
import io
import math
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from matplotlib import patheffects
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.patches import PathPatch
from matplotlib.path import Path as MplPath
from PIL import Image

from ..maps import project_vectors

TILE_URL = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}"
ATTRIBUTION = "Map © Esri, HERE, Garmin, USGS, NGA, OpenStreetMap contributors"
TILE = 256
TARGET_WIDTH = 650           # pixels of map across the box: the names of the map stay readable
OUT_WIDTH_PX = 1000          # width of the saved image
FIG_WIDTH_IN = 6.4           # sets the size of the text drawn on the map
MAX_TILES = 64               # never more tiles than this (zoom goes down instead)
MAX_ZOOM = 17
TIMEOUT_S = 8


def _pixel(lon, lat, zoom):
    """Web Mercator pixel of a point at a zoom level."""
    size = TILE * 2 ** zoom
    lat = max(min(lat, 85.0511), -85.0511)
    s = math.sin(math.radians(lat))
    return ((lon + 180) / 360 * size,
            (0.5 - math.log((1 + s) / (1 - s)) / (4 * math.pi)) * size)


def _lonlat(x, y, zoom):
    size = TILE * 2 ** zoom
    lon = x / size * 360 - 180
    lat = math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * y / size))))
    return lon, lat


def _zoom(box) -> int:
    """Zoom that gives about TARGET_WIDTH pixels across the box, within MAX_TILES."""
    west, south, east, north = box
    zoom = MAX_ZOOM
    while zoom > 1:
        x0, y0 = _pixel(west, north, zoom)
        x1, y1 = _pixel(east, south, zoom)
        tiles = (int(x1 // TILE) - int(x0 // TILE) + 1) * (int(y1 // TILE) - int(y0 // TILE) + 1)
        if x1 - x0 <= TARGET_WIDTH * 1.4 and tiles <= MAX_TILES:
            break
        zoom -= 1
    return zoom


def _download(z, x, y) -> Image.Image:
    request = urllib.request.Request(TILE_URL.format(z=z, x=x, y=y), headers={"User-Agent": "VWBA-report"})
    with urllib.request.urlopen(request, timeout=TIMEOUT_S) as answer:
        return Image.open(io.BytesIO(answer.read())).convert("RGB")


def _mosaic(box, zoom, fetch):
    """Image of the box and its pixel window (x0, y0) in the world of the zoom."""
    west, south, east, north = box
    x0, y0 = _pixel(west, north, zoom)
    x1, y1 = _pixel(east, south, zoom)
    tx = range(int(x0 // TILE), int(x1 // TILE) + 1)
    ty = range(int(y0 // TILE), int(y1 // TILE) + 1)
    keys = [(x, y) for y in ty for x in tx]
    with ThreadPoolExecutor(8) as pool:
        tiles = list(pool.map(lambda k: fetch(zoom, *k), keys))
    image = Image.new("RGB", (len(tx) * TILE, len(ty) * TILE))
    for (x, y), tile in zip(keys, tiles):
        image.paste(tile, ((x - tx[0]) * TILE, (y - ty[0]) * TILE))
    left, top = tx[0] * TILE, ty[0] * TILE
    crop = (round(x0 - left), round(y0 - top), round(x1 - left), round(y1 - top))
    return image.crop(crop), (crop[0] + left, crop[1] + top)


def _box(vectors):
    """Box of the basin and outlet, with a margin, a little wider than tall."""
    points = [p for ring in vectors["basin"] for p in ring]
    if vectors["outlet"]:
        points.append(vectors["outlet"])
    lons, lats = [p[0] for p in points], [p[1] for p in points]
    west, east, south, north = min(lons), max(lons), min(lats), max(lats)
    mid = (south + north) / 2
    width, height = (east - west) * math.cos(math.radians(mid)), north - south
    side = max(width, height * 1.25, 1e-3) * 1.2          # ground degrees, landscape 5:4
    half_x = side / 2 / math.cos(math.radians(mid))
    half_y = side / 1.25 / 2
    cx, cy = (west + east) / 2, mid
    return cx - half_x, cy - half_y, cx + half_x, cy + half_y


def _nice(value):
    """1, 2 or 5 times a power of ten, not above value."""
    power = 10 ** math.floor(math.log10(value))
    return max(m for m in (1, 2, 5) if m * power <= value) * power


def save_location_figure(path, project_folder, fetch=None) -> bool:
    """Write the location map. False (nothing written) if the map is not available."""
    fetch = fetch or _download
    vectors = project_vectors(Path(project_folder))
    if not vectors["basin"]:
        return False
    box = _box(vectors)
    zoom = _zoom(box)
    try:
        image, (left, top) = _mosaic(box, zoom, fetch)
    except OSError:                       # no internet, timeout or server error
        return False
    width, height = image.size

    def xy(points):
        return [(_pixel(lon, lat, zoom)[0] - left, _pixel(lon, lat, zoom)[1] - top) for lon, lat in points]

    figure = Figure(figsize=(FIG_WIDTH_IN, FIG_WIDTH_IN * height / width), dpi=OUT_WIDTH_PX / FIG_WIDTH_IN)
    axes = figure.add_axes((0, 0, 1, 1))
    axes.imshow(np.asarray(image), extent=(0, width, height, 0), interpolation="lanczos")
    basin = [xy(ring) for ring in vectors["basin"]]
    # Outside of the basin washed out, so the basin stands out
    outer = [(0, 0), (width, 0), (width, height), (0, height), (0, 0)]
    codes, verts = [], []
    def turn(ring):                       # signed area: rings opposite to the frame are holes
        return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]))
    for ring in [outer] + [r if turn(r) * turn(outer) < 0 else r[::-1] for r in basin]:
        verts += ring
        codes += [MplPath.MOVETO] + [MplPath.LINETO] * (len(ring) - 1)
    axes.add_patch(PathPatch(MplPath(verts, codes), facecolor=(1, 1, 1, 0.45), edgecolor="none"))
    axes.add_collection(LineCollection([xy(r) for r in vectors["rivers"]], colors="#1f78d1", linewidths=1.0))
    halo = [patheffects.Stroke(linewidth=4, foreground="white"), patheffects.Normal()]
    axes.add_collection(LineCollection(basin, colors="#00646e", linewidths=2.2, path_effects=halo))
    if vectors["outlet"]:
        (ox, oy), = xy([vectors["outlet"]])
        axes.plot(ox, oy, "o", color="#e8262f", markeredgecolor="white", markeredgewidth=1.5, markersize=8)
    axes.set_xlim(0, width)
    axes.set_ylim(height, 0)
    axes.set_axis_off()
    text = {"color": "#222222", "fontsize": 8, "path_effects": [patheffects.withStroke(linewidth=2.5, foreground="white")]}
    # Scale bar: a round length about a fifth of the width
    lat = _lonlat(left + width / 2, top + height / 2, zoom)[1]
    metres_per_pixel = 2 * math.pi * 6378137 * math.cos(math.radians(lat)) / (TILE * 2 ** zoom)
    length_m = _nice(width * metres_per_pixel / 5)
    bar = length_m / metres_per_pixel
    x, y = width * 0.04, height * 0.95
    axes.plot([x, x + bar], [y, y], color="#222222", linewidth=2.5, solid_capstyle="butt",
              path_effects=[patheffects.withStroke(linewidth=4.5, foreground="white")])
    label = f"{length_m / 1000:g} km" if length_m >= 1000 else f"{length_m:g} m"
    axes.text(x + bar / 2, y - height * 0.015, label, ha="center", va="bottom", **text)
    # North arrow
    nx, ny = width * 0.95, height * 0.06
    axes.annotate("N", xy=(nx, ny), xytext=(nx, ny + height * 0.08), ha="center", va="top",
                  arrowprops={"arrowstyle": "-|>", "color": "#222222", "lw": 1.8}, fontweight="bold", **text)
    # Coordinates of two corners and the attribution
    nw, se = _lonlat(left, top, zoom), _lonlat(left + width, top + height, zoom)
    axes.text(width * 0.01, height * 0.01, f"{abs(nw[1]):.3f}°{'N' if nw[1] >= 0 else 'S'}, "
              f"{abs(nw[0]):.3f}°{'E' if nw[0] >= 0 else 'W'}", ha="left", va="top", **{**text, "fontsize": 6.5})
    axes.text(width * 0.99, height * 0.99, f"{abs(se[1]):.3f}°{'N' if se[1] >= 0 else 'S'}, "
              f"{abs(se[0]):.3f}°{'E' if se[0] >= 0 else 'W'}   ·   {ATTRIBUTION}",
              ha="right", va="bottom", **{**text, "fontsize": 6})
    figure.savefig(path, pil_kwargs={"quality": 90, "optimize": True})   # JPEG: ~10 times smaller than PNG
    return True
