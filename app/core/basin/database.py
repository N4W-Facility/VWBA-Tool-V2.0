"""The regional layers of the global database and which region holds a point."""
import struct
import threading
from pathlib import Path

from osgeo import gdal, ogr

gdal.UseExceptions()
ogr.UseExceptions()

REGIONS_FILE = "Basin/Basin_WGS84.shp"      # polygons of the regions, field "Label"
REGION_FIELD = "Label"

# name -> path inside the database ({} is the region)
LAYERS = {
    "FlowDir": "FlowDir/FlowDir_{}.tif",
    "FlowAcc": "FlowAcc/FlowAccum_{}.tif",
    "Rivers": "Rivers/Rivers_{}.shp",
    "LULC": "LULC/Historic/LULC_{}.tif",
    "LULC_BaU": "LULC/Future/LULC_{}.tif",
    "DEM": "DEM/DEM_{}.tif",
    "Lakes": "Lakes/Lake_{}.tif",
    "MSA": "MSA/MSA_{}.tif",
    "ImpBio": "Bio/Bio_{}.tif",
    "People": "People/People_{}.tif",
    "P": "P/Year/P_{}.tif",
    "ETP": "ETP/Year/ETP_{}.tif",
    "CC": "CC/CC_{}.tif",
    "PMP": "PMP/PMP_{}.tif",
    "Smax": "Smax/Smax_{}.tif",
    "BD": "BD/BD_{}.tif",
    "SG": "SG/SoilGroup_{}.tif",
    "Soil_Depth": "Soil_Depth/Soil_Depth_{}.tif",
    "Ks": "Ks/Ks_{}.tif",
}
# Optional layers: the app uses them when the database has them
OPTIONAL = {
    # Percentage x 100 of each cell covered by wetlands, 15" (tools/build_wetlands.py)
    "Wetlands": "Wetlands/Wetland_{}.tif",
}
# Daily climate: yearly netCDF from tools/build_climate.py; the first year marks the series
COMMON = ("CN.csv", "Countries/Countries.shp", "P/Daily/P_2013.nc", "ETP/Daily/ETP_2013.nc")


class BasinError(Exception):
    """A message for the user."""


class _Regions:
    """Region polygons of one file version, read on demand and kept in memory.

    The polygons are large (0.3-0.5 s to read each one) but a point test takes ~1 ms, so each
    polygon is read once. The candidates come from the boxes in the .shx/.shp record headers,
    in file order: the same result and order as the spatial filter used before.
    """

    def __init__(self, file: Path):
        self.file = file
        source = ogr.Open(str(file))
        layer = source.GetLayer()
        layer.SetIgnoredFields(["OGR_GEOMETRY"])          # names only: fast
        self.names = {f.GetFID(): f.GetField(REGION_FIELD) for f in layer}
        self.boxes = _record_boxes(file)
        self.polygons: dict[int, ogr.Geometry] = {}

    def polygon(self, fid: int) -> ogr.Geometry:
        if fid not in self.polygons:
            source = ogr.Open(str(self.file))
            feature = source.GetLayer().GetFeature(fid)
            self.polygons[fid] = feature.GetGeometryRef().Clone()
        return self.polygons[fid]

    def at(self, lon: float, lat: float, point) -> str | None:
        for fid, (west, south, east, north) in enumerate(self.boxes):
            name = self.names.get(fid)
            if name and west <= lon <= east and south <= lat <= north and self.polygon(fid).Contains(point):
                return name
        return None


def _record_boxes(file: Path) -> list:
    """Box (west, south, east, north) of each shape, from the record headers (36 bytes each)."""
    index = file.with_suffix(".shx").read_bytes()[100:]
    boxes = []
    with open(file, "rb") as shp:
        for i in range(len(index) // 8):
            offset = struct.unpack(">i", index[i * 8:i * 8 + 4])[0] * 2
            shp.seek(offset + 8)
            kind, *box = struct.unpack("<i4d", shp.read(36))
            boxes.append(box if kind else (1, 1, -1, -1))  # null shape: never a candidate
    return boxes


_REGIONS_LOCK = threading.Lock()
_REGIONS: dict = {}


def _regions(file: Path) -> _Regions:
    key = (str(file), file.stat().st_mtime_ns)
    if key not in _REGIONS:
        _REGIONS.clear()
        _REGIONS[key] = _Regions(file)
    return _REGIONS[key]


class BasinDatabase:
    def __init__(self, root):
        self.root = Path(root)

    def path(self, name: str, region: str = "") -> Path:
        pattern = LAYERS.get(name) or OPTIONAL.get(name)
        return self.root / (pattern.format(region) if pattern else name)

    def region_at(self, lon: float, lat: float) -> str:
        """Name of the region that contains the point (the first one, as MATLAB)."""
        file = self.root / REGIONS_FILE
        if not file.is_file():
            raise BasinError(f"The database has no region polygons ({REGIONS_FILE})")
        point = ogr.Geometry(ogr.wkbPoint)
        point.AddPoint_2D(float(lon), float(lat))
        with _REGIONS_LOCK:                       # the page may ask from several threads
            name = _regions(file).at(float(lon), float(lat), point)
        if name:
            return name
        raise BasinError("The point is outside the regions of the database")

    def missing(self, region: str) -> list[str]:
        """Files of a region that are not in the database."""
        files = [self.path(name, region) for name in LAYERS] + [self.root / c for c in COMMON]
        return [str(f.relative_to(self.root)) for f in files if not f.is_file()]

    def check(self, region: str) -> None:
        missing = self.missing(region)
        if missing:
            raise BasinError(f"The database lacks files of the region {region}: "
                             + ", ".join(missing))
