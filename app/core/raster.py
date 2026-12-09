"""Reading and writing the single-band GeoTIFF layers of a project (with Pillow).

The project layers are already clipped to the basin, so no reprojection or
resampling is needed here.
"""
import math
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image, TiffImagePlugin

_PIXEL_SCALE = 33550
_TIEPOINT = 33922
_GEO_TAGS = (33550, 33922, 34264, 34735, 34736, 34737, 42113)
_NODATA = 42113
_GEO_KEYS = 34735
_RASTER_TYPE_KEY, _PIXEL_IS_POINT = 1025, 2


class Raster(NamedTuple):
    data: np.ndarray      # 2-D; float layers use NaN for missing data
    cellsize: float       # pixel width in the units of the file (degrees)
    geotags: dict         # {tag: (type, value)} to write layers on the same grid


def read_raster(path) -> Raster:
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"The file {path.name} is not in the folder {path.parent}")
    Image.MAX_IMAGE_PIXELS = None        # layers of large basins are legitimate
    with Image.open(path) as image:
        tags = image.tag_v2
        if _PIXEL_SCALE not in tags:
            raise ValueError(f"{path.name} has no georeference")
        geotags = {t: (tags.tagtype[t], tags[t]) for t in _GEO_TAGS if t in tags}
        cellsize = float(tags[_PIXEL_SCALE][0])
        data = np.array(image)
    if data.ndim != 2:
        raise ValueError(f"{path.name} must have a single band")
    if data.dtype.kind == "f" and _NODATA in geotags:
        nodata = float(str(geotags[_NODATA][1]).strip("\x00 "))
        data[data == nodata] = np.nan
    return Raster(data, cellsize, geotags)


def clipped_cellsize(raster: Raster) -> float:
    """Real pixel width of a layer clipped by the MATLAB tool.

    ClipInfo.m saves the layers as "postings": the width of n pixels is divided
    into n - 1 intervals, so the file declares pixels n / (n - 1) times too wide.
    Other layers keep the value of the file.
    """
    keys = raster.geotags.get(_GEO_KEYS, (None, ()))[1]
    if dict(zip(keys[4::4], keys[7::4])).get(_RASTER_TYPE_KEY) != _PIXEL_IS_POINT:
        return raster.cellsize
    rows, cols = raster.data.shape
    width = raster.cellsize * (cols - 1) / cols
    height = float(raster.geotags[_PIXEL_SCALE][1][1]) * (rows - 1) / rows
    # The source pixels are square: otherwise this is not a MATLAB clip
    return width if width > 0 and abs(width - height) <= 1e-3 * width else raster.cellsize


def bounds(raster: Raster) -> list[float]:
    """[west, south, east, north] of a layer read with its real pixel size."""
    scale = raster.geotags[_PIXEL_SCALE][1]
    tie = raster.geotags[_TIEPOINT][1]
    west = tie[3] - tie[0] * raster.cellsize
    north = tie[4] + tie[1] * raster.cellsize
    keys = raster.geotags.get(_GEO_KEYS, (None, ()))[1]
    is_point = dict(zip(keys[4::4], keys[7::4])).get(_RASTER_TYPE_KEY) == _PIXEL_IS_POINT
    # A layer stored as postings but not stretched has the tie point at a pixel centre
    if is_point and math.isclose(raster.cellsize, float(scale[0])):
        west -= raster.cellsize / 2
        north += raster.cellsize / 2
    rows, cols = raster.data.shape
    return [west, north - rows * raster.cellsize, west + cols * raster.cellsize, north]


def cell_areas(raster: Raster) -> np.ndarray:
    """Real area (m2) of the pixels of each row, as a column (rows, 1).

    The layers are in degrees: a pixel near the poles covers less ground than
    one at the equator. The column broadcasts over the layer (data * areas).
    """
    from .numeric import cell_areas_m2
    north = bounds(raster)[3]
    edges = north - np.arange(raster.data.shape[0] + 1) * raster.cellsize
    return cell_areas_m2(edges[:-1], edges[1:], raster.cellsize)[:, None]


def write_raster(path, data, geotags: dict) -> None:
    """Write a layer (float32 or uint8) with the georeference of another one."""
    data = np.asarray(data)
    if data.dtype.kind == "f":
        data = data.astype(np.float32)
    elif data.min() >= 0 and data.max() <= 255:
        data = data.astype(np.uint8)
    else:
        raise ValueError("Integer layers must have values between 0 and 255")
    ifd = TiffImagePlugin.ImageFileDirectory_v2()
    for tag, (tag_type, value) in geotags.items():
        if tag == _NODATA:
            continue
        ifd[tag] = value
        ifd.tagtype[tag] = tag_type
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(data).save(path, compression="packbits", tiffinfo=ifd)
