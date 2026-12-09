"""Build the wetland density layers of the database from GLWD v2.0.

Source: Global Lakes and Wetlands Database v2.0, product "area by class (ha)"
(Lehner et al., 2025; https://doi.org/10.6084/m9.figshare.28519994), one
GeoTIFF per class at 15 arc-seconds with the area of the class in each cell
in hectares x 10 (uint8, 255 = no data).

Output: <DATABASE>/Wetlands/Wetland_<REGION>.tif, one per Lakes/Lake_<REGION>.tif,
over the same extent but at the GLWD resolution (15"). Each cell holds the
percentage of its area covered by wetlands x 100 (uint16, 0-10000; 65535 = no
data). A density does not depend on the cell size: the app multiplies it by
the real area of each cell (docs/datos.md).

Classes: 1 and 4-33 (all wetland and water classes except 2 saline lake and
3 reservoir). It is the selection of the earlier Lakes layer, recovered by
comparing it with GLWD v2 (docs/estado.md).

Usage (Windows python of the environment, from 02-Python):
    python -X utf8 tools/build_wetlands.py <GLWD class folder> <DATABASE folder> [REGION ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app  # noqa: F401, I001  (PATH of the environment before numpy)
import numpy as np
from osgeo import gdal

from app.core.numeric import cell_areas_m2

gdal.UseExceptions()

WETLAND_CLASSES = (1, *range(4, 34))
NODATA = 65535
ROWS = 512                                  # rows of the output processed at a time
CREATE = ["TILED=YES", "BLOCKXSIZE=256", "BLOCKYSIZE=256", "COMPRESS=DEFLATE",
          "PREDICTOR=2", "BIGTIFF=IF_SAFER"]


def build(glwd: Path, lake: Path, target: Path) -> None:
    classes = [gdal.Open(str(glwd / f"GLWD_v2_0_class_{c:02d}_ha_x10.tif")) for c in (0, *WETLAND_CLASSES)]
    gx, gdx, _, gy, _, gdy = classes[0].GetGeoTransform()
    source = gdal.Open(str(lake))
    x0, dx, _, y0, _, _ = source.GetGeoTransform()
    step = round(dx / gdx)
    col0, row0 = round((x0 - gx) / gdx), round((gy - y0) / -gdy)
    if abs(col0 * gdx + gx - x0) > 1e-6 or abs(gy + row0 * gdy - y0) > 1e-6:
        raise ValueError(f"{lake.name} is not aligned with GLWD")
    cols, rows = source.RasterXSize * step, source.RasterYSize * step
    # Part of the region outside GLWD (its rows end at 56 S) stays as no data
    width = min(cols, classes[0].RasterXSize - col0)
    out = gdal.GetDriverByName("GTiff").Create(str(target), cols, rows, 1, gdal.GDT_UInt16, CREATE)
    out.SetGeoTransform((x0, gdx, 0.0, y0, 0.0, gdy))
    out.SetProjection(source.GetProjection())
    band = out.GetRasterBand(1)
    band.SetNoDataValue(NODATA)
    for r in range(0, rows, ROWS):
        height = min(ROWS, rows - r)
        block = np.full((height, cols), NODATA, np.uint16)
        # GLWD rows of this block (GLWD covers 84 N to 56 S)
        first = max(row0 + r, 0)
        last = min(row0 + r + height, classes[0].RasterYSize)
        if last > first and width > 0:
            n = last - first
            read = [d.GetRasterBand(1).ReadAsArray(col0, first, width, n) for d in classes]
            valid = read[0] != 255
            area_ha = np.zeros((n, width))
            for data in read[1:]:
                area_ha += np.where(data == 255, 0, data) / 10.0
            offset = first - row0                       # first output row of the GLWD rows
            edges = y0 + (offset + np.arange(n + 1)) * gdy
            cell_ha = cell_areas_m2(edges[:-1], edges[1:], gdx)[:, None] / 1e4
            percent = np.clip(np.rint(area_ha / cell_ha * 10000), 0, 10000).astype(np.uint16)
            block[offset - r:offset - r + n, :width] = np.where(valid, percent, NODATA)
        band.WriteArray(block, 0, r)
    out.FlushCache()
    out = None


def main(glwd, database, *regions):
    glwd, database = Path(glwd), Path(database)
    folder = database / "Wetlands"
    folder.mkdir(exist_ok=True)
    lakes = sorted((database / "Lakes").glob("Lake_*.tif"))
    for lake in lakes:
        region = lake.stem.removeprefix("Lake_")
        if regions and region not in regions:
            continue
        target = folder / f"Wetland_{region}.tif"
        build(glwd, lake, target)
        print(region, "ok", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
