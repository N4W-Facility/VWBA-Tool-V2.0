"""Creation of a basin project from the database (MATLAB: ClipInfo.m).

Every layer is put on the grid of the land cover (nearest pixel), clipped to the
basin and processed block by block, so memory use does not grow with the basin.

Differences with MATLAB (docs/estado.md): all layers share the grid of the
basin; Slope is computed in metres (MATLAB mixes degrees and metres; no
calculation uses it) and the layers declare their real pixel size.
"""
import gc
import json
import shutil
import threading
import traceback
from pathlib import Path

import numpy as np
from osgeo import gdal, ogr

from .. import basin_metrics, layers
from ..numeric import DEG_TO_M, cell_areas_m2, matlab_round
from ..project import (
    AREA_BASIS,
    BASIC,
    DEFAULT_PORTFOLIO,
    FRAMEWORKS,
    PORTFOLIO_DIR,
    PROJECT_FILE,
    REPORT_DIR,
    SCHEMA_VERSION,
    Project,
    check_frameworks,
)
from ..timeseries import canopy_storage_series, write_time_series
from .database import BasinDatabase, BasinError
from .delineate import STREAM_THRESHOLD
from .figure import save_basin_figure
from .grid import Grid, Source, blocks, create, wgs84
from .series import basin_series
from .utm import UtmGrid, sample
from .wetlands import WETLAND_BASIS, wetland_area_m2

gdal.UseExceptions()
ogr.UseExceptions()

STEPS = (
    "Basin boundary and rivers",
    "Lakes and wetlands",
    "Elevation and slope",
    "Countries",
    "Land cover (today and business as usual)",
    "Biodiversity and population",
    "Climate and soil layers",
    "Forest, biodiversity areas and people",
    "Curve number, organic carbon and canopy storage",
    "Daily precipitation and evapotranspiration",
    "Basin map",
)
SOIL_DEPTH_LIMIT = 500            # mm, as MATLAB for the water balance
FOREST = 2


# Layers of classes: aggregated by the class with the largest area, never averaged
CATEGORICAL = {"LULC", "LULC_BaU", "SG", "ImpBio"}

class Builder:
    def __init__(self, database: BasinDatabase, region: str, geometry, folder: Path,
                 progress=None, cancel: threading.Event | None = None):
        self.db, self.region, self.geometry = database, region, geometry
        self.folder = folder
        self.progress = progress or (lambda *args: None)
        self.cancel = cancel or threading.Event()
        self.biophysic = folder / BASIC
        self.basins = folder / "01-Basins"
        self.grid: Grid | None = None
        self.basin: dict = {"region": region}

    # ---------------------------------------------------------------- helpers

    def step(self, index: int):
        self.check()
        self.progress(index, len(STEPS), STEPS[index])

    def check(self):
        if self.cancel.is_set():
            raise BasinError("The creation of the basin was cancelled")

    def source(self, name: str) -> Source:
        return Source(self.db.path(name, self.region))

    def path(self, name: str) -> Path:
        return self.biophysic / f"{name}.tif"

    def each_block(self):
        for window in blocks(self.grid.cols, self.grid.rows):
            self.check()
            yield window

    def row_areas(self, window) -> np.ndarray:
        """Real area (m2) of the pixels of each row of a block, shape (rows, 1)."""
        row, height = window[1], window[3]
        edges = self.grid.north - (row + np.arange(height + 1)) * self.grid.dy
        return cell_areas_m2(edges[:-1], edges[1:], self.grid.dx)[:, None]

    def mask(self, window) -> np.ndarray:
        return self._mask.GetRasterBand(1).ReadAsArray(*window) == 1

    def write(self, name: str, make, visit=None) -> None:
        """Write a layer block by block.

        make(window, lons, lats) -> float32 block; pixels outside the basin become NaN.
        visit(block, areas) -- optional, to accumulate statistics; areas is the
                               real area (m2) of the pixels of each row (rows, 1).
        """
        target = create(self.path(name), self.grid)
        band = target.GetRasterBand(1)
        for window in self.each_block():
            col, row, width, height = window
            data = make(window, self.grid.x(col, width), self.grid.y(row, height))
            data[~self.mask(window)] = np.nan
            band.WriteArray(data, col, row)
            if visit:
                visit(data, self.row_areas(window))
        target.FlushCache()

    def clip(self, name: str, change=None, visit=None) -> None:
        """Layer of the database on the land cover grid.

        A coarser (or equal) layer takes the source pixel under each pixel. A finer one
        (SG and Soil_Depth, 7.5" against 10") is aggregated over each pixel: the class with
        the largest area, or the mean weighted by area (corrected, docs/estado.md).
        """
        source = self.source(name)
        if source.finer_than(self.grid):
            dx, dy, kind = self.grid.dx, self.grid.dy, name in CATEGORICAL
            self.write(name, lambda window, x, y: source.aggregate(x, y, dx, dy, kind, change),
                       visit)
        else:
            self.write(name, lambda window, x, y: source.at(x, y, change), visit)

    def read(self, name: str, window) -> np.ndarray:
        dataset = gdal.Open(str(self.path(name)))     # GDAL needs the dataset kept alive
        return dataset.GetRasterBand(1).ReadAsArray(*window)

    # ----------------------------------------------------------------- steps

    def prepare_grid(self):
        """Grid of the land cover that holds the pixels whose centre is in the basin."""
        for folder in (self.basins, self.biophysic, self.folder / PORTFOLIO_DIR,
                       self.folder / REPORT_DIR):
            folder.mkdir(parents=True, exist_ok=True)
        region = self.source("LULC").grid
        west, east, south, north = self.geometry.GetEnvelope()
        window = region.covering(west, south, east, north)
        if not window[2] or not window[3]:
            raise BasinError("The basin is outside the land cover layer")
        self.grid = region.window(*window)
        self._rasterize_mask()
        rows_used = np.zeros(self.grid.rows, bool)
        cols_used = np.zeros(self.grid.cols, bool)
        for w in self.each_block():
            inside = self.mask(w)
            cols_used[w[0]:w[0] + w[2]] |= inside.any(0)
            rows_used[w[1]:w[1] + w[3]] |= inside.any(1)
        if not rows_used.any():
            raise BasinError("The basin is smaller than a pixel of the land cover")
        rows, cols = np.flatnonzero(rows_used), np.flatnonzero(cols_used)
        self.grid = self.grid.window(int(cols[0]), int(rows[0]),
                                     int(cols[-1] - cols[0] + 1), int(rows[-1] - rows[0] + 1))
        self._rasterize_mask()
        # Corrected (docs/estado.md): real area of each pixel on the WGS84
        # ellipsoid; MATLAB used (size x 110 567 m)^2 for every pixel
        self.basin["area_m2"] = float(sum((self.mask(w) * self.row_areas(w)).sum()
                                          for w in self.each_block()))
        self.basin["area_basis"] = AREA_BASIS

    def _vector(self, geometry):
        """In-memory layer with one geometry."""
        source = ogr.GetDriverByName("MEM").CreateDataSource("")
        layer = source.CreateLayer("basin", wgs84(), geometry.GetGeometryType())
        feature = ogr.Feature(layer.GetLayerDefn())
        feature.SetGeometry(geometry)
        layer.CreateFeature(feature)
        return source, layer

    def _rasterize_mask(self):
        self._mask = None
        self._mask = create(self.folder / "_mask.tif", self.grid, gdal.GDT_Byte)
        _keep, layer = self._vector(self.geometry)
        gdal.RasterizeLayer(self._mask, [1], layer, burn_values=[1])
        self._mask.FlushCache()

    def boundary_and_rivers(self, name: str, point):
        driver = ogr.GetDriverByName("ESRI Shapefile")

        def shapefile(file, kind, fields):
            source = driver.CreateDataSource(str(self.basins / file))
            layer = source.CreateLayer(Path(file).stem, wgs84(), kind)
            for field, field_type in fields:
                layer.CreateField(ogr.FieldDefn(field, field_type))
            return source, layer

        def add(layer, geometry, **values):
            feature = ogr.Feature(layer.GetLayerDefn())
            feature.SetGeometry(geometry)
            for key, value in values.items():
                feature.SetField(key, value)
            layer.CreateFeature(feature)

        source, layer = shapefile("Basin.shp", self.geometry.GetGeometryType(),
                                  [("ID", ogr.OFTInteger), ("Name", ogr.OFTString)])
        add(layer, self.geometry, ID=1, Name=name[:80])
        source = layer = None  # cierra los archivos
        source, layer = shapefile("Point.shp", ogr.wkbPoint, [("id", ogr.OFTInteger)])
        location = ogr.Geometry(ogr.wkbPoint)
        location.AddPoint_2D(*point)                  # the point the user gave, as MATLAB
        add(layer, location, id=0)
        source = layer = None  # noqa: F841  (cierra los archivos)

        regional = ogr.Open(str(self.db.path("Rivers", self.region)))
        reaches = regional.GetLayer()
        west, east, south, north = self.geometry.GetEnvelope()
        reaches.SetSpatialFilterRect(west, south, east, north)
        features, lines = [], []
        for feature in reaches:
            parts = _parts(feature.GetGeometryRef())
            separated = np.concatenate([np.vstack([p, [np.nan, np.nan]]) for p in parts])
            features.append(feature)
            lines.append((separated[:, 0], separated[:, 1]))
        px, py = _rings(self.geometry)
        kept = basin_metrics.filter_rivers_by_coverage(lines, px, py)
        definition = reaches.GetLayerDefn()
        target = driver.CreateDataSource(str(self.basins / "Rivers.shp"))
        out = target.CreateLayer("Rivers", wgs84(), ogr.wkbLineString)
        for i in range(definition.GetFieldCount()):
            original = definition.GetFieldDefn(i)
            field = ogr.FieldDefn(original.GetName(), original.GetType())
            if original.GetType() == ogr.OFTReal:      # the regional widths are too narrow
                field.SetWidth(24)
                field.SetPrecision(6)
            elif original.GetWidth():
                field.SetWidth(max(original.GetWidth(), 18))
            out.CreateField(field)
        for i in kept:
            out.CreateFeature(_copy(features[i], out))
        self.basin["river_length_km"] = float(sum(features[i].GetField("LENGTH_KM") for i in kept))
        target = out = None

    def lakes(self):
        total = [0.0]

        def add(data, _areas):
            total[0] += float(np.nansum(data.astype(float)))
        self.clip("Lakes", visit=add)
        wetlands = self.db.path("Wetlands", self.region)
        if wetlands.is_file():
            # Corrected (docs/estado.md): density layer of GLWD v2 at its own
            # resolution times the real area of each cell
            self.basin["lakes_area_m2"] = wetland_area_m2(wetlands, self.geometry)
            self.basin["lakes_basis"] = WETLAND_BASIS
        else:      # database without the layer: method of the MATLAB tool
            self.basin["lakes_area_m2"] = basin_metrics.lakes_area_m2(np.array([total[0]]))

    def elevation_and_slope(self):
        self.clip("DEM")
        source = self.source("DEM")

        def slope(window, lons, lats):
            return _sample_slope(source, lons, lats)
        self.write("Slope", slope)

    def countries(self):
        codes = create(self.folder / "_countries.tif", self.grid, gdal.GDT_Int32)
        vector = ogr.Open(str(self.db.root / "Countries" / "Countries.shp"))
        layer = vector.GetLayer()
        grid = self.grid
        layer.SetSpatialFilterRect(grid.west, grid.north - grid.rows * grid.dy,
                                   grid.west + grid.cols * grid.dx, grid.north)
        gdal.RasterizeLayer(codes, [1], layer, options=["ATTRIBUTE=Code"])
        codes.FlushCache()

        def make(window, lons, lats):
            data = codes.GetRasterBand(1).ReadAsArray(*window).astype(np.float32)
            data[np.isnan(self.read("DEM", window)) | (data == 0)] = np.nan
            return data
        self.write("Countries", make)

    def land_cover(self):
        self.counts = np.zeros(len(layers.LULC_CLASSES), np.int64)

        def add(data, _areas):
            self.counts += layers.class_counts(data)
        self.clip("LULC", visit=add)
        self.clip("LULC_BaU")

    def biodiversity_and_people(self):
        self.clip("MSA")
        self.clip("ImpBio")
        self.clip("People", change=lambda v: v / np.float32(1000 ** 2))     # people per m2

    def climate_and_soil(self):
        for name in ("P", "ETP", "CC", "PMP", "Smax", "BD", "SG"):
            self.clip(name)
        self.clip("Soil_Depth", change=lambda v: np.where(v > SOIL_DEPTH_LIMIT,
                                                          np.float32(SOIL_DEPTH_LIMIT), v))
        self.clip("Ks")

    def utm_figures(self):
        grid = UtmGrid(self.grid)
        lulc, biodiversity = Source(self.path("LULC")), Source(self.path("ImpBio"))
        people = Source(self.path("People"))
        self.utm_counts = np.zeros(len(layers.LULC_CLASSES), np.int64)
        areas = np.zeros(len(basin_metrics.BIODIVERSITY_LIMITS))
        inhabitants = 0.0
        for lons, lats in grid.blocks():
            self.check()
            self.utm_counts += layers.class_counts(sample(lulc, lons, lats))
            areas += basin_metrics.biodiversity_areas_m2(
                sample(biodiversity, lons, lats), grid.pixel_area_m2)
            inhabitants += float(np.nansum(sample(people, lons, lats, bilinear=True).astype(float)))
        self.utm_area = grid.pixel_area_m2
        self.basin["forest_area_m2"] = float(self.utm_counts[FOREST] * grid.pixel_area_m2)
        self.basin["biodiversity_areas_m2"] = [float(a) for a in areas]
        self.basin["people"] = float(matlab_round(inhabitants * grid.pixel_area_m2))

    def derived_layers(self):
        table = layers.read_cn_table(self.db.root / "CN.csv")
        carbon = layers.soil_carbon_values(self.counts, self.utm_counts, table, self.utm_area)

        self.write("CN", lambda w, x, y: layers.curve_number_layer(
            self.read("LULC_BaU", w), self.read("SG", w), table))

        def soc(window, x, y):
            lulc = self.read("LULC", window)
            data = self.read("SG", window).copy()
            for code, value in carbon.items():
                data[lulc == code] = value
            return data
        self.write("SOC", soc)
        total = [0.0, 0]

        def add(data, areas):               # mean of the interception, zeros excluded
            # Corrected (docs/estado.md): weighted by the real area of the pixels
            valid = ~np.isnan(data) & (data != 0)
            weights = np.broadcast_to(areas, data.shape)[valid]
            total[0] += float((data[valid].astype(float) * weights).sum())
            total[1] += float(weights.sum())
        self.write("CS", lambda w, x, y: layers.canopy_storage_layer(
            self.read("LULC", w), self.read("SG", w), table), visit=add)
        self.canopy_mean = total[0] / total[1] if total[1] else np.nan

    def series(self):
        dates, rain = basin_series(self.db.root / "P" / "Daily", self.geometry)
        write_time_series(self.biophysic / "P.csv", dates, rain, "Precipitation (mm)")
        self.check()
        et_dates, et = basin_series(self.db.root / "ETP" / "Daily", self.geometry)
        write_time_series(self.biophysic / "ETP.csv", et_dates, et, "Evapotranspiration (mm)")
        canopy = canopy_storage_series(rain, np.array([self.canopy_mean]))
        write_time_series(self.biophysic / "CS.csv", dates, canopy, "Canopy Storage (mm)")

    def run(self, info: dict, point) -> None:
        self.step(0)
        self.prepare_grid()
        self.boundary_and_rivers(info.get("name", ""), point)
        for index, action in enumerate(
                (self.lakes, self.elevation_and_slope, self.countries, self.land_cover,
                 self.biodiversity_and_people, self.climate_and_soil, self.utm_figures,
                 self.derived_layers, self.series), start=1):
            self.step(index)
            action()
        self.step(len(STEPS) - 1)
        save_basin_figure(self.folder / REPORT_DIR / "Basin.png",
                          self.db.path("DEM", self.region), self.basins, self.geometry, point)
        self._mask = None
        for temporary in ("_mask.tif", "_countries.tif"):
            (self.folder / temporary).unlink(missing_ok=True)


def create_basin(database: BasinDatabase, region: str, geometry, point, folder, info: dict,
                 progress=None, cancel: threading.Event | None = None,
                 outlet=None) -> Project:
    """Create the project folder of a basin.

    Params:
        geometry -- ogr polygon of the basin (WGS 84).
        point    -- (lon, lat) given by the user.
        folder   -- New or empty folder. Nothing is left in it if the process fails.
        info     -- name, author, company, year and description of the project.
        progress -- optional function(step index, steps, label).
    """
    folder = Path(folder)
    if not str(info.get("name", "")).strip():
        raise BasinError("Write a project name")
    if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
        raise BasinError("Choose a new or empty folder for the project")
    database.check(region)
    existed = folder.exists()
    folder.mkdir(parents=True, exist_ok=True)
    try:
        work = _build(database, region, geometry, point, folder, info, progress, cancel, outlet)
        for item in work.iterdir():
            item.replace(folder / item.name)
        work.rmdir()
    except BaseException:
        if not existed:
            shutil.rmtree(folder, ignore_errors=True)
        raise
    return Project.open(folder)


def replace_basin(database: BasinDatabase, region: str, geometry, point, folder, info: dict,
                  progress=None, cancel: threading.Event | None = None,
                  outlet=None) -> Project:
    """Delineate again the basin of an existing project and clip the database again.

    The new layers are built apart (folder/_creating); the project is only
    touched when they are complete. Then 01-Basins ... 04-Report and
    project.json are replaced: portfolios, entered values and results are
    cleared because they depend on the basin. The project information is kept.
    If the swap fails, the previous files are put back.
    """
    folder = Path(folder)
    if not (folder / PROJECT_FILE).is_file() and not (folder / "Project.mat").is_file():
        raise BasinError("The folder is not a project")
    if not str(info.get("name", "")).strip():
        raise BasinError("Write a project name")
    database.check(region)
    work = _build(database, region, geometry, point, folder, info, progress, cancel, outlet,
                  _kept(folder))
    previous = folder / "_replacing"
    shutil.rmtree(previous, ignore_errors=True)
    previous.mkdir()
    moved, placed = [], []
    try:
        for item in work.iterdir():
            target = folder / item.name
            if target.exists():
                target.replace(previous / item.name)
                moved.append(item.name)
        for item in list(work.iterdir()):
            item.replace(folder / item.name)
            placed.append(item.name)
    except OSError as exc:
        for name in placed:                      # undo: new files out, previous ones back
            (folder / name).replace(work / name)
        for name in moved:
            (previous / name).replace(folder / name)
        shutil.rmtree(work, ignore_errors=True)
        previous.rmdir()
        raise BasinError("The project files are in use (is a layer open in another program?). "
                         f"Nothing was changed: {exc}") from exc
    work.rmdir()
    shutil.rmtree(previous, ignore_errors=True)
    return Project.open(folder)


def _kept(folder: Path) -> dict:
    """What a new basin does not change: the water quality benefits (they do not use it)."""
    try:
        old = json.loads((folder / PROJECT_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    frameworks = set(old.get("frameworks", FRAMEWORKS)) | {"vwba"}      # projects saved before: both
    return {"wqb": old.get("wqb", []), "frameworks": sorted(frameworks & set(FRAMEWORKS), key=FRAMEWORKS.index)}


def _build(database, region, geometry, point, folder: Path, info: dict, progress, cancel,
           outlet, kept: dict | None = None) -> Path:
    """Build every layer and project.json in folder/_creating; return that folder.

    kept -- entries of the previous project.json that stay (replace_basin).
    Nothing is left behind if it fails or is cancelled.
    """
    work = folder / "_creating"
    shutil.rmtree(work, ignore_errors=True)
    builder = Builder(database, region, geometry, work, progress, cancel)
    try:
        builder.run(info, point)
        data = {
            "schema_version": SCHEMA_VERSION,
            "info": {k: str(info.get(k, "")).strip()
                     for k in ("name", "author", "company", "description", "year")},
            "basin": builder.basin,
            "delineation": {"point": list(point), "outlet": list(outlet or point),
                            "stream_threshold_cells": STREAM_THRESHOLD},
            "portfolio": dict(DEFAULT_PORTFOLIO), "inputs": {}, "results": {},
            "frameworks": check_frameworks(info.get("frameworks") or FRAMEWORKS), "wqb": [],
        }
        data.update(kept or {})
        Project(work, data).save()
    except BaseException as exc:
        # Close the files still held by GDAL, or Windows does not let them be deleted
        traceback.clear_frames(exc.__traceback__)
        builder._mask = None
        gc.collect()
        shutil.rmtree(work, ignore_errors=True)
        raise
    return work


def saved_basin(folder):
    """(polygon, (lon, lat) of the outlet point) saved in a project, or (None, None).

    The polygon is read from 01-Basins/Basin.shp (WGS 84), as MATLAB saves it.
    """
    folder = Path(folder)
    source = ogr.Open(str(folder / "01-Basins" / "Basin.shp"))
    if source is None:
        return None, None
    layer = source.GetLayer()
    parts = ogr.Geometry(ogr.wkbMultiPolygon)
    for feature in layer:
        geometry = feature.GetGeometryRef()
        if geometry is None:
            continue
        geometry = geometry.Clone()
        if geometry.GetGeometryType() in (ogr.wkbPolygon, ogr.wkbPolygon25D):
            parts.AddGeometry(geometry)
        else:
            for i in range(geometry.GetGeometryCount()):
                parts.AddGeometry(geometry.GetGeometryRef(i))
    point = None
    points = ogr.Open(str(folder / "01-Basins" / "Point.shp"))
    if points is not None:
        feature = points.GetLayer().GetNextFeature()
        if feature is not None and feature.GetGeometryRef() is not None:
            point = (feature.GetGeometryRef().GetX(), feature.GetGeometryRef().GetY())
        feature = None
    layer = source = points = None
    if parts.GetGeometryCount() == 0:
        return None, point
    return parts, point


# ---------------------------------------------------------------- geometry

def _parts(geometry) -> list[np.ndarray]:
    """Vertex arrays of a line, polygon or any collection of them."""
    count = geometry.GetGeometryCount()
    if not count:
        return [np.array(geometry.GetPoints(), float)[:, :2]]
    return [part for i in range(count) for part in _parts(geometry.GetGeometryRef(i))]


def _rings(geometry) -> tuple[np.ndarray, np.ndarray]:
    """Polygon rings as x and y separated by NaN."""
    joined = np.concatenate([np.vstack([ring, [np.nan, np.nan]]) for ring in _parts(geometry)])
    return joined[:, 0], joined[:, 1]


def _copy(feature, layer):
    out = ogr.Feature(layer.GetLayerDefn())
    out.SetFrom(feature)
    return out


def _sample_slope(source: Source, lons, lats) -> np.ndarray:
    """Steepest descent to the eight neighbours (degrees), at the nearest source pixel."""
    grid = source.grid
    cols = np.clip(np.floor((lons - grid.west) / grid.dx).astype(np.int64), 0, grid.cols - 1)
    rows = np.clip(np.floor((grid.north - lats) / grid.dy).astype(np.int64), 0, grid.rows - 1)
    c0, c1 = max(0, int(cols.min()) - 1), min(grid.cols, int(cols.max()) + 2)
    r0, r1 = max(0, int(rows.min()) - 1), min(grid.rows, int(rows.max()) + 2)
    z = source.read(c0, r0, c1 - c0, r1 - r0).astype(float)
    padded = np.pad(z, 1, constant_values=np.nan)
    row_lat = grid.north - (np.arange(r0, r1) + .5) * grid.dy
    width = (grid.dx * DEG_TO_M * np.cos(np.radians(row_lat)))[:, None]
    height = grid.dy * DEG_TO_M
    steepest = np.zeros(z.shape)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr or dc:
                neighbour = padded[1 + dr:1 + dr + z.shape[0], 1 + dc:1 + dc + z.shape[1]]
                distance = np.hypot(dc * width, dr * height)
                steepest = np.fmax(steepest, (z - neighbour) / distance)
    slope = np.degrees(np.arctan(steepest))
    slope[np.isnan(z)] = np.nan
    return slope[np.ix_(rows - r0, cols - c0)].astype(np.float32)
