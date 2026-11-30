"""The regional layers of the global database and which region holds a point."""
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
COMMON = ("CN.csv", "Countries/Countries.shp", "P/P.mat", "ETP/ETP.mat")


class BasinError(Exception):
    """A message for the user."""


class BasinDatabase:
    def __init__(self, root):
        self.root = Path(root)

    def path(self, name: str, region: str = "") -> Path:
        return self.root / (LAYERS[name].format(region) if name in LAYERS else name)

    def region_at(self, lon: float, lat: float) -> str:
        """Name of the region that contains the point (the first one, as MATLAB)."""
        file = self.root / REGIONS_FILE
        if not file.is_file():
            raise BasinError(f"The database has no region polygons ({REGIONS_FILE})")
        point = ogr.Geometry(ogr.wkbPoint)
        point.AddPoint_2D(float(lon), float(lat))
        source = ogr.Open(str(file))
        layer = source.GetLayer()
        layer.SetSpatialFilter(point)             # only the polygons around the point
        for feature in layer:
            name = feature.GetField(REGION_FIELD)
            if name and feature.GetGeometryRef().Contains(point):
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
