"""Basin delineation and creation of projects from the database.

The reference is ../Project_Dummy, created with the MATLAB tool: clipping the
database to its basin must give the same layers and figures. The tests are
skipped without the sample project or the database.
"""
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path

import numpy as np

from app.core import basin_metrics
from app.core.paths import BASE
from app.core.project import Project
from app.core.raster import read_raster
from app.core.settings import Settings
from app.web.api import Api

SAMPLE = BASE.parent / "Project_Dummy"
DATABASE = BASE.parent / "datos" / "DATABASE"
OUTLET = (105.782259, 28.745236)          # the outlet point of the sample project
AVAILABLE = (SAMPLE / "Project.mat").is_file() and (DATABASE / "FlowDir").is_dir() \
    and (DATABASE / "FlowDir" / "FlowDir_AS_2.tif").is_file()


class DatabaseCheck(unittest.TestCase):
    """The global database is required to create basins; an incomplete folder says what it lacks."""

    def test_lists_follow_the_basin_layers(self):
        from app.core import settings
        from app.core.basin import database
        self.assertEqual({p.split("/")[0] for p in database.LAYERS.values()}, set(settings.BASIN_FOLDERS))
        self.assertEqual(set(database.COMMON) | {database.REGIONS_FILE},
                         set(settings.BASIN_FILES) | {"CN.csv"})

    def test_incomplete_folder_is_rejected(self):
        from app.core.settings import BASIN_FOLDERS, database_missing
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name in ("CN.csv", "FactorCO2Eq.csv"):
                (root / name).write_text("x")
            missing = database_missing(root)
            self.assertIn("DEM/", missing)
            self.assertIn("Basin/Basin_WGS84.shp", missing)
            settings = Settings(database_path=str(root))
            settings.save = lambda: None
            api = Api(settings, None, lambda *_: None)
            api._ask_folder = lambda *_: str(root)
            answer = api.choose_database()
            self.assertFalse(answer["ok"])
            self.assertIn("incomplete", answer["error"])
            state = api.state()["data"]
            self.assertTrue(state["database_missing"])
            self.assertFalse(api.picker_countries()["ok"])     # no basin without a full database
            for name in BASIN_FOLDERS:
                (root / name).mkdir()
            for name in ("Basin/Basin_WGS84.shp", "Countries/Countries.shp", "P/Daily/P_2013.nc",
                         "ETP/Daily/ETP_2013.nc"):
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_text("x")
            self.assertEqual(database_missing(root), [])
            self.assertTrue(api.choose_database()["ok"])


@unittest.skipUnless((DATABASE / "Rivers" / "Rivers_AS_2.shp").is_file(), "database not available")
class RiverIndex(unittest.TestCase):
    """The cached GeoPackage gives the same rivers as the shapefile, at every level of detail."""

    def test_same_rivers_and_faster(self):
        from app.core.basin import BasinDatabase, picker
        database = BasinDatabase(DATABASE)
        lon, lat = OUTLET
        with tempfile.TemporaryDirectory() as cache:
            for widest, _ in picker.RIVER_SIZES:
                span = widest * 0.9
                bounds = [lon - span / 2, lat - span / 3, lon + span / 2, lat + span / 3]
                plain = picker.detail(database, bounds)
                indexed = picker.detail(database, bounds, Path(cache))
                self.assertEqual(indexed["region"], "AS_2")
                self.assertTrue(plain["rivers"])
                self.assertEqual(sorted(map(str, indexed["rivers"])), sorted(map(str, plain["rivers"])))
            self.assertEqual(len(list(Path(cache, "rivers").glob("*.gpkg"))), 1)
            start = time.perf_counter()
            picker.detail(database, bounds, Path(cache))
            self.assertLess(time.perf_counter() - start, 1.0)


@unittest.skipUnless((DATABASE / "Basin" / "Basin_WGS84.shp").is_file(), "database not available")
class RegionLookup(unittest.TestCase):
    def test_same_region_as_the_spatial_filter(self):
        """The cached lookup gives the region the OGR spatial filter gives (first match, as MATLAB)."""
        import random

        from osgeo import ogr

        from app.core.basin import BasinDatabase, BasinError
        database = BasinDatabase(DATABASE)
        source = ogr.Open(str(DATABASE / "Basin" / "Basin_WGS84.shp"))
        layer = source.GetLayer()

        def by_filter(lon, lat):
            point = ogr.Geometry(ogr.wkbPoint)
            point.AddPoint_2D(lon, lat)
            layer.SetSpatialFilter(point)
            return next((f.GetField("Label") for f in layer
                         if f.GetField("Label") and f.GetGeometryRef().Contains(point)), None)

        def cached(lon, lat):
            try:
                return database.region_at(lon, lat)
            except BasinError:
                return None

        random.seed(7)
        points = [OUTLET] + [(random.uniform(-120, 150), random.uniform(-40, 60)) for _ in range(12)]
        for lon, lat in points:
            self.assertEqual(cached(lon, lat), by_filter(lon, lat), (lon, lat))


class PointsInPolygon(unittest.TestCase):
    def test_square_with_hole_and_horizontal_edges(self):
        outer = ([0, 4, 4, 0], [0, 0, 4, 4])
        hole = ([1, 3, 3, 1], [1, 1, 3, 3])
        px = np.array([*outer[0], np.nan, *hole[0]], float)
        py = np.array([*outer[1], np.nan, *hole[1]], float)
        x = np.array([[0.5, 2.0, 3.5], [5.0, 2.0, -1.0]])
        y = np.array([[0.5, 2.0, 3.5], [2.0, 0.5, 2.0]])
        np.testing.assert_array_equal(
            basin_metrics.points_in_polygon(x, y, px, py),
            [[True, False, True], [False, True, False]])


@unittest.skipUnless(AVAILABLE, "sample project or flow directions not available")
class ClimateSeries(unittest.TestCase):
    """Each cell of the daily series weighs the real area of the basin inside it."""

    def test_weights_follow_the_basin_area(self):
        from osgeo import ogr

        from app.core.basin.series import basin_weights, weighted_series
        from app.core.numeric import cell_areas_m2
        # Basin covering the whole of the first cell and a quarter of the second (0.5 deg cells)
        basin = ogr.CreateGeometryFromWkt("POLYGON ((0 0, 0.625 0, 0.625 0.5, 0 0.5, 0 0))")
        weights = basin_weights(np.array([0.25, 0.75]), np.array([0.25]), (0.5, 0.5), basin)
        full = float(cell_areas_m2(0.5, 0.0, 0.5))
        np.testing.assert_allclose(weights, [[full, full / 4]])
        block = np.array([[[10.0, 20.0]], [[10.0, np.nan]], [[np.nan, np.nan]]])   # [time, lat, lon]
        np.testing.assert_allclose(weighted_series(block, weights), [12.0, 10.0, np.nan])


class FinerLayers(unittest.TestCase):
    """A layer finer than the land cover is aggregated over each pixel, not sampled at its centre."""

    def test_mean_and_class_by_area(self):
        from osgeo import gdal

        from app.core.basin.grid import Source
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fine.tif"
            data = gdal.GetDriverByName("GTiff").Create(str(path), 3, 3, 1, gdal.GDT_Float32)
            data.SetGeoTransform((0.0, 1.0, 0.0, 3.0, 0.0, -1.0))         # 1 x 1 pixels
            data.GetRasterBand(1).WriteArray(np.arange(1, 10, dtype=np.float32).reshape(3, 3))
            data = None
            source = Source(path)
            # Target pixel of 1.5 x 1.5 at the top left: covers 1, 1/2, 1/2 and 1/4 of
            # the source pixels 1, 2, 4 and 5
            lons, lats = np.array([0.75]), np.array([2.25])
            mean = source.aggregate(lons, lats, 1.5, 1.5)
            self.assertAlmostEqual(float(mean[0, 0]), (1 + 2 / 2 + 4 / 2 + 5 / 4) / 2.25, places=5)
            self.assertEqual(float(source.aggregate(lons, lats, 1.5, 1.5, categorical=True)[0, 0]), 1)
            self.assertEqual(float(source.at(lons, lats)[0, 0]), 1)       # nearest: one pixel only
            source = None


class Basin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.core import basin

        cls.basin = basin
        cls.db = basin.BasinDatabase(DATABASE)
        cls._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.work = Path(cls._tmp.name)
        cls.cache = cls.work / "cache"

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def test_1_region(self):
        self.assertEqual(self.db.region_at(*OUTLET), "AS_2")
        self.assertEqual(self.db.missing("AS_2"), [])
        with self.assertRaises(self.basin.BasinError):
            self.db.region_at(-140.0, 0.0)                       # open ocean

    def test_2_same_layers_as_matlab(self):
        """The basin of the sample project, clipped again from the database."""
        from osgeo import ogr

        reference = self.work / "reference"
        shutil.copytree(SAMPLE, reference, ignore=shutil.ignore_patterns("project.json"))
        old = Project.open(reference)
        source = ogr.Open(str(reference / "01-Basins" / "Basin.shp"))
        layer = source.GetLayer()
        feature = layer.GetNextFeature()
        geometry = feature.GetGeometryRef().Clone()
        steps = []
        new = self.basin.create_basin(
            self.db, "AS_2", geometry, OUTLET, self.work / "copy", {"name": "Copy"},
            lambda i, n, label: steps.append(i))
        self.assertEqual(steps, list(range(len(self.basin.STEPS))))
        for path in sorted((reference / "02-Biophysic").glob("*.tif")):
            with self.subTest(path.stem):
                expected = read_raster(path).data
                result = read_raster(new.folder / "02-Biophysic" / path.name).data
                self.assertEqual(result.shape, expected.shape)
                if path.stem == "Slope":
                    continue        # corrected: MATLAB mixes degrees and metres
                if path.stem == "Countries":
                    # MATLAB leaves some pixels of the border of the grid empty
                    expected = np.where(np.isnan(expected), result, expected)
                np.testing.assert_allclose(result, expected, rtol=1e-6, equal_nan=True)
        wetlands = self.db.path("Wetlands", "AS_2")
        if wetlands.is_file():
            # Corrected: wetland density of GLWD v2 x real cell area (docs/estado.md)
            from app.core.basin.wetlands import WETLAND_BASIS, wetland_area_m2
            self.assertEqual(new.basin["lakes_basis"], WETLAND_BASIS)
            self.assertAlmostEqual(new.basin["lakes_area_m2"], wetland_area_m2(wetlands, geometry))
            self.assertLess(new.basin["lakes_area_m2"], new.basin["area_m2"])
            old.basin["lakes_area_m2"] = new.basin["lakes_area_m2"]
        for key in ("area_m2", "forest_area_m2", "river_length_km", "lakes_area_m2",
                    "biodiversity_areas_m2", "people"):
            # The area of the MATLAB project is recalculated from its clipped layers, whose
            # pixel size is recovered to 1e-5 (Project.raster); the rest are as built
            np.testing.assert_allclose(new.basin[key], old.basin[key], err_msg=key,
                                       rtol=1e-5 if key == "area_m2" else 1e-6)
        for name in ("P", "ETP", "CS"):
            expected = np.loadtxt(old.series_path(name), delimiter=",", skiprows=1)
            result = np.loadtxt(new.series_path(name), delimiter=",", skiprows=1)
            # P and ETP come from the original netCDF (full precision); P.mat and ETP.mat,
            # which MATLAB used, were rounded to 0.01 mm, so a day differs by up to 0.005 mm.
            # CS is P times the mean interception, now weighted by the real pixel area.
            np.testing.assert_allclose(result[:, :3], expected[:, :3], err_msg=name)
            np.testing.assert_allclose(result[:, 3], expected[:, 3], err_msg=name, rtol=1e-5, atol=5e-3)
        self.assertTrue((new.folder / "04-Report" / "Basin.png").is_file())
        self.assertLess(read_raster(new.folder / "02-Biophysic" / "Slope.tif").data[
            ~np.isnan(read_raster(reference / "02-Biophysic" / "Slope.tif").data)].max(), 70)
        self.assertFalse((new.folder / "_creating").exists())

    def test_3_delineation(self):
        """pygeoprocessing gives the cells that drain to the outlet, and no others."""
        from osgeo import gdal, ogr

        result = self.basin.delineate(self.db, *OUTLET, self.cache)
        self.assertEqual((result.region, result.upstream_cells), ("AS_2", 20))
        # HydroRIVERS gives 17.1 km2 for the reach at this point
        self.assertAlmostEqual(result.area_km2, 17.0, delta=0.2)
        dataset = gdal.Open(str(self.db.path("FlowDir", "AS_2")))
        transform = dataset.GetGeoTransform()
        col = int((result.outlet[0] - transform[0]) / transform[1])
        row = int((result.outlet[1] - transform[3]) / transform[5])
        c0, r0, size = col - 60, row - 60, 120
        flow = dataset.GetRasterBand(1).ReadAsArray(c0, r0, size, size)
        steps = {1: (0, 1), 2: (1, 1), 4: (1, 0), 8: (1, -1), 16: (0, -1), 32: (-1, -1),
                 64: (-1, 0), 128: (-1, 1)}
        cells, stack = {(row - r0, col - c0)}, [(row - r0, col - c0)]
        while stack:                              # independent trace upstream
            r, c = stack.pop()
            for code, (dr, dc) in steps.items():
                q = (r - dr, c - dc)
                if 0 <= q[0] < size and 0 <= q[1] < size and q not in cells and flow[q] == code:
                    cells.add(q)
                    stack.append(q)
        mask = gdal.GetDriverByName("MEM").Create("", size, size, 1, gdal.GDT_Byte)
        mask.SetGeoTransform((transform[0] + c0 * transform[1], transform[1], 0,
                              transform[3] + r0 * transform[5], 0, transform[5]))
        mask.SetSpatialRef(dataset.GetSpatialRef())
        source = ogr.GetDriverByName("MEM").CreateDataSource("")
        layer = source.CreateLayer("basin", dataset.GetSpatialRef(), ogr.wkbMultiPolygon)
        feature = ogr.Feature(layer.GetLayerDefn())
        feature.SetGeometry(result.geometry)
        layer.CreateFeature(feature)
        gdal.RasterizeLayer(mask, [1], layer, burn_values=[1])
        drawn = {tuple(map(int, p)) for p in np.argwhere(mask.GetRasterBand(1).ReadAsArray())}
        self.assertEqual(drawn, cells)

    def test_3_flow_accumulation_of_another_extent(self):
        """In EU_3 FlowAcc has one column more than FlowDir."""
        result = self.basin.delineate(self.db, -3.80, 40.75, self.cache)
        self.assertEqual(result.region, "EU_3")
        self.assertGreaterEqual(result.upstream_cells, 20)
        self.assertLess(result.moved_m, 10000)

    def test_4_errors_leave_nothing(self):
        result = self.basin.delineate(self.db, *OUTLET, self.cache)
        used = self.work / "used"
        used.mkdir()
        (used / "mine.txt").write_text("keep", encoding="utf-8")
        for folder, name in ((used, "x"), (self.work / "noname", " ")):
            with self.assertRaises(self.basin.BasinError):
                self.basin.create_basin(self.db, result.region, result.geometry, OUTLET,
                                        folder, {"name": name})
        self.assertEqual([p.name for p in used.iterdir()], ["mine.txt"])
        cancel = threading.Event()
        target = self.work / "cancelled"
        with self.assertRaises(self.basin.BasinError):
            self.basin.create_basin(self.db, result.region, result.geometry, OUTLET, target,
                                    {"name": "x"}, lambda i, n, label: i == 4 and cancel.set(),
                                    cancel)
        self.assertFalse(target.exists())
        with self.assertRaises(self.basin.BasinError):
            self.basin.delineate(self.db, 200, 0, self.cache)

    def test_5_from_the_interface(self):
        settings = Settings(database_path=str(DATABASE))
        settings.save = lambda: None
        api = Api(settings, open_file=lambda path: None)
        api._cache_folder = self.cache
        self.assertFalse(api.create_basin({"name": "x"}, str(self.work / "x"))["ok"])
        self.assertGreater(len(api.picker_countries()["data"]), 100)
        view = [OUTLET[0] - .2, OUTLET[1] - .2, OUTLET[0] + .2, OUTLET[1] + .2]
        detail = api.picker_detail(view)["data"]
        self.assertEqual(detail["region"], "AS_2")
        self.assertTrue(detail["rivers"] and detail["relief"])
        self.assertEqual(api.picker_detail([-170, -55, 180, 75])["data"]["rivers"], [])
        preview = api.delineate_basin(str(OUTLET[1]), str(OUTLET[0]))["data"]
        self.assertEqual(preview["cells"], 20)
        self.assertFalse(api.delineate_basin("a", "b")["ok"])
        folder = self.work / "from_interface"
        info = {"name": "New basin", "company": "TNC", "year": "2026"}
        self.assertTrue(api.create_basin(info, str(folder))["ok"])
        limit = time.time() + 120
        while not (job := api.basin_progress()["data"])["done"] and time.time() < limit:
            time.sleep(0.2)
        self.assertEqual(job["error"], "")
        self.assertEqual(job["state"]["project"]["name"], "New basin")
        for key, area, raw in (("ap1", 100, {}), ("cr_runoff", 50, {}),
                               ("cr_seasonal", 50, {})):
            answer = api.calculate(key, raw, [], area)
            self.assertTrue(answer["ok"], answer.get("error"))
        self.assertTrue(api.map_data()["ok"] and api.layer("DEM")["ok"] and api.relief()["ok"])
        options = {"include": {"ap1": True}, "metrics": True, "metric": [True] * 4,
                   "endowment": "150", "own_total": False, "bio": True, "carbon": True}
        self.assertTrue(api.report(options, "html")["ok"])

        # Edit basin: the delineation is a draft; replace_basin overwrites and clears results
        saved = api.saved_basin()["data"]
        self.assertTrue(saved["basin"] and saved["bounds"])
        np.testing.assert_allclose(saved["point"], OUTLET, atol=1e-6)
        calculated = lambda state: [k for k, v in state["indicators"].items() if v["value"] is not None]
        self.assertTrue(calculated(api.state()["data"]["project"]))
        before = api.state()["data"]["project"]["revision"], api.map_data()["data"], api.layer("LULC")["data"]
        self.assertFalse(api.replace_basin()["ok"])             # nothing delineated yet
        # 3 km upstream: another basin (56 km2); 1 km snaps back to the same outlet
        api.delineate_basin(str(OUTLET[1] - .03), str(OUTLET[0]))
        self.assertEqual(sorted(p.name for p in folder.iterdir())[:1], ["01-Basins"])
        self.assertTrue(api.replace_basin()["ok"])
        limit = time.time() + 120
        while not (job := api.basin_progress()["data"])["done"] and time.time() < limit:
            time.sleep(0.2)
        self.assertEqual(job["error"], "")
        state = job["state"]["project"]
        self.assertEqual(state["name"], "New basin")
        self.assertEqual(state["info"]["company"], "TNC")
        self.assertEqual(calculated(state), [])
        self.assertFalse((folder / "_creating").exists() or (folder / "_replacing").exists())
        self.assertNotEqual(api.saved_basin()["data"]["point"], saved["point"])
        # The page drops its cached map and layers when the revision changes (setState in app.js)
        self.assertGreater(state["revision"], before[0])
        self.assertNotEqual(api.map_data()["data"]["bounds"], before[1]["bounds"])
        self.assertNotEqual(api.layer("LULC")["data"]["image"], before[2]["image"])

    def test_6_replace_failure_keeps_the_basin(self):
        """If the new basin cannot be built, the saved one is not touched."""
        result = self.basin.delineate(self.db, *OUTLET, self.cache)
        folder = self.work / "keep"
        self.basin.create_basin(self.db, result.region, result.geometry, OUTLET, folder,
                                {"name": "Keep"})
        before = sorted((p.relative_to(folder), p.stat().st_size) for p in folder.rglob("*"))
        cancel = threading.Event()
        with self.assertRaises(self.basin.BasinError):
            self.basin.replace_basin(self.db, result.region, result.geometry, OUTLET, folder,
                                     {"name": "Keep"}, lambda i, n, label: i == 3 and cancel.set(),
                                     cancel)
        after = sorted((p.relative_to(folder), p.stat().st_size) for p in folder.rglob("*"))
        self.assertEqual(after, before)
        with self.assertRaises(self.basin.BasinError):
            self.basin.replace_basin(self.db, result.region, result.geometry, OUTLET,
                                     self.work / "not_a_project", {"name": "x"})


if __name__ == "__main__":
    unittest.main()
