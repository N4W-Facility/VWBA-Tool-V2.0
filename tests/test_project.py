"""Project files, activity configuration and the buttons of the app.

The tests on a real project work on a temporary copy of ../Project_Dummy and are
skipped if it is not there. Their expected values come from
tests/matlab/generate_project_reference.m (MATLAB functions with the approved
corrections).
"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

import numpy as np

from app.core import actions, portfolio, raster
from app.core.catalog import load_view, reference_links
from app.core.indicators import INDICATORS
from app.core.paths import BASE, CONFIG_DIR
from app.core.project import Project, ProjectError

DATA = Path(__file__).parent / "data"
SAMPLE = BASE.parent / "Project_Dummy"
DATABASE = BASE.parent / "datos" / "DATABASE"
VIEWS = sorted(p.stem for p in CONFIG_DIR.glob("*.json"))


def activities():
    for view in VIEWS:
        yield from load_view(view)[1].values()


class Configuration(unittest.TestCase):
    def test_every_activity_and_indicator_is_on_screen(self):
        self.assertEqual({a.key for a in activities()}, set(actions.ACTIVITY_KEYS))
        shown = [key for a in activities() for key in a.indicators]
        self.assertEqual(sorted(shown), sorted(INDICATORS))

    def test_database_sources_exist(self):
        for activity in activities():
            for field in activity.inputs:
                self.assertIn(field.type, ("number", "series", "fractions"))
                if field.source:
                    self.assertIn(field.source, actions.SOURCE_NAMES, field.key)
            self.assertTrue(reference_links(activity), activity.key)

    def test_activities_without_project_run_with_their_fields(self):
        """The field keys of the JSON match the parameters of each function."""
        for activity in activities():
            if activity.key in ("ap1", "ap2", "cr_runoff", "cr_seasonal"):
                continue
            raw = {f.key: "0.5;0.4" if f.type == "fractions" else
                   str(max(f.min or 0, min(2, f.max if f.max is not None else 2)))
                   for f in activity.inputs}
            outcome = actions.calculate(activity.key, actions.parse_inputs(activity.inputs, raw))
            self.assertEqual(set(outcome.values), set(activity.indicators), activity.key)

    def test_input_errors(self):
        wcn4 = next(a for a in activities() if a.key == "wcn4")
        good = {"flow_without_ls": "5", "flow_with_ls": "2", "duration_days": "10",
                "return_flow_fraction": "0.2"}
        actions.parse_inputs(wcn4.inputs, good)
        for key, bad in (("flow_with_ls", ""), ("flow_with_ls", "2,5"), ("duration_days", "0"),
                         ("return_flow_fraction", "20"), ("flow_without_ls", "nan")):
            with self.assertRaises(actions.ActionError, msg=(key, bad)):
                actions.parse_inputs(wcn4.inputs, {**good, key: bad})

    def test_project_is_required(self):
        with self.assertRaises(actions.ActionError):
            actions.database_value("cn_without", None)
        self.assertEqual(actions.database_value("paw_default", None), 3.0)
        with self.assertRaises(ProjectError), tempfile.TemporaryDirectory() as tmp:
            Project.open(tmp)


@unittest.skipUnless((SAMPLE / "Project.mat").is_file() and DATABASE.is_dir(),
                     "sample project or database not available")
class SampleProject(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls._tmp.name) / "project"
        shutil.copytree(SAMPLE, cls.folder, ignore=shutil.ignore_patterns("project.json"))
        cls.ref = json.loads((DATA / "matlab_project_reference.json").read_text(encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    def setUp(self):
        self.project = Project.open(self.folder)

    def close(self, actual, expected, rtol, atol=0.0):
        np.testing.assert_allclose(actual, expected, rtol=rtol, atol=atol, equal_nan=True)

    def value(self, source, **raw):
        return actions.database_value(source, self.project, DATABASE, raw)

    def portfolios(self, agricultural=579, conservation=249):
        a, _ = actions.create_portfolio("agricultural", self.project, agricultural)
        c, _ = actions.create_portfolio("conservation", self.project, conservation)
        return a, c

    def test_1_conversion_from_matlab(self):
        self.assertTrue((self.folder / "project.json").is_file())
        self.assertEqual(self.project.name, "Chishui River Basin")
        self.assertEqual(self.project.basin["area_m2"], 77256944)
        self.assertEqual(self.project.basin["biodiversity_areas_m2"][2], 55800000)
        self.assertNotIn("ProjectPath", json.dumps(self.project.data))

    def test_2_saved_portfolios_with_the_stretched_pixel(self):
        """With the pixel size of the file, the original app output is reproduced."""
        base = self.project.raster("LULC")
        literal = raster.read_raster(self.folder / "02-Biophysic" / "LULC.tif").cellsize
        self.assertAlmostEqual(literal / base.cellsize, 36 / 35, places=12)
        self.assertAlmostEqual(base.cellsize, 0.002777802042923228, places=12)
        layers_ = [base.data] + [self.project.layer(n) for n in ("LULC_BaU", "P", "ETP", "CN")]
        mask = np.where(np.isnan(base.data), np.nan, 1)
        ap = portfolio.agricultural_portfolio(*layers_, mask, 579, literal)
        cr = portfolio.conservation_portfolio(
            *layers_, 249, literal, self.project.basin["area_m2"])
        np.testing.assert_array_equal(
            ap.portfolio == 1, np.array(self.ref["saved_portfolio_ap"], float) == 1)
        np.testing.assert_array_equal(
            cr.portfolio, np.nan_to_num(np.array(self.ref["saved_portfolio_cr"], float)))

    def test_2_portfolios(self):
        """Pixel by pixel against MATLAB with the corrections applied."""
        for ap, cr in zip(self.ref["portfolio_ap"], self.ref["portfolio_cr"]):
            a, c = self.portfolios(ap["area"], cr["area"])
            np.testing.assert_array_equal(a.portfolio == 1, np.array(ap["Z"], float) == 1)
            np.testing.assert_array_equal(c.portfolio, np.nan_to_num(np.array(cr["Z"], float)))
            self.assertEqual(c.area_limited, bool(cr["Check"]))

    def test_3_database_values(self):
        self.portfolios()
        expected = self.ref["values"]
        for source in ("cn_without", "cn_agricultural", "cn_conservation", "co2e_baseline",
                       "co2e_practices", "field_capacity", "wilting_point", "max_storage",
                       "conductivity", "annual_rain", "runoff_volume", "et_without"):
            with self.subTest(source):
                self.close(self.value(source), expected[source], rtol=3e-5)
        self.close(self.value("et_with", area_ha="120"), expected["et_with"], rtol=1e-9)
        self.close(self.value("basin_area_ha"), 7725.6944, rtol=1e-9)
        path = self.project.absolute(self.value("series_cs"))
        values = np.loadtxt(path, delimiter=",", skiprows=1)[:, 3]
        self.close(values, expected["canopy"], rtol=1e-6, atol=1e-5)

    def test_4_indicators_and_report(self):
        self.portfolios()
        screen = {a.key: a for a in activities()}
        typed = {"ap2": {"recharges_per_year": "2"}}
        for key in ("ap1", "ap2", "cr_runoff", "cr_seasonal"):
            raw = dict(typed.get(key, {}))
            for field in screen[key].inputs:
                if field.source:
                    raw[field.key] = str(self.value(field.source))
            values = actions.parse_inputs(screen[key].inputs, raw, self.project)
            outcome = actions.calculate(key, values, self.project)
            actions.store(self.project, key, raw, outcome)
        # CN and soil values differ in the 5th figure (MATLAB averages in single precision)
        for key, expected in self.ref["results"].items():
            with self.subTest(key):
                self.close(self.project.results[key], expected, rtol=1e-3)
        self.assertTrue((self.folder / "SPI.png").is_file())
        self.assertTrue((self.folder / "02-Biophysic" / "TS_SWY.csv").is_file())

        reopened = Project.open(self.folder)
        self.assertEqual(reopened.results, self.project.results)
        self.assertEqual(reopened.portfolio["area_agricultural_ha"], 579)
        html = actions.create_report(
            reopened, DATABASE, included=[k in reopened.results for k in INDICATORS],
            include_metrics=True, selected_metrics=(True,) * 4,
            include_biodiversity=True, include_carbon=True).read_text(encoding="utf-8")
        # The basin only has 25 pixels for conservation: 249 ha are limited to 235 ha
        self.assertEqual(reopened.portfolio["area_conservation_ha"], 235)
        for text in ("117.50", "522.56", "7725.69", "17.64", "4783.50", "9868"):
            self.assertIn(text, html)

    def test_5_portfolio_without_pixels(self):
        for kind in actions.PORTFOLIOS:
            with self.subTest(kind), self.assertRaisesRegex(actions.ActionError, "No pixel"):
                actions.create_portfolio(kind, self.project, 0.001)

    def test_5_portfolio_keeps_georeference(self):
        self.portfolios()
        base = raster.read_raster(self.folder / "02-Biophysic" / "LULC.tif")
        written = raster.read_raster(self.project.portfolio_path(actions.CONSERVATION_PORTFOLIO))
        self.assertEqual(raster.clipped_cellsize(written), self.project.raster("LULC").cellsize)
        self.assertEqual(written.geotags, base.geotags)


if __name__ == "__main__":
    unittest.main()
