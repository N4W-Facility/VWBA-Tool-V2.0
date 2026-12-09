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
from app.core.methods import method_a13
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
                self.assertIn(field.type, ("number", "series", "fractions", "choice"))
                choices = {f.key: {o["value"] for o in f.options} for f in activity.inputs
                           if f.type == "choice"}
                self.assertEqual(field.type == "choice", bool(field.options), field.key)
                if field.type == "choice":
                    self.assertIn(field.default, choices[field.key], field.key)
                for key, values in field.when.items():      # "when" names a choice and its options
                    self.assertLessEqual(set(values), choices[key], field.key)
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
                   for f in activity.inputs if f.type != "choice"}
            methods = [{}] + [{f.key: o["value"]} for f in activity.inputs if f.type == "choice"
                              for o in f.options]
            for method in methods:                         # every estimation method
                values = actions.parse_inputs(activity.inputs, {**raw, **method}, rules=activity.rules)
                outcome = actions.calculate(activity.key, values)
                self.assertEqual(set(outcome.values), set(activity.indicators), (activity.key, method))

    def test_input_errors(self):
        wcn4 = next(a for a in activities() if a.key == "wcn4")
        good = {"flow_without_ls": "5", "flow_with_ls": "2", "duration_days": "10",
                "return_flow_fraction": "0.2"}
        actions.parse_inputs(wcn4.inputs, good)
        for key, bad in (("flow_with_ls", ""), ("flow_with_ls", "2,5"), ("duration_days", "0"),
                         ("return_flow_fraction", "20"), ("flow_without_ls", "nan")):
            with self.assertRaises(actions.ActionError, msg=(key, bad)):
                actions.parse_inputs(wcn4.inputs, {**good, key: bad})

    def test_ggi5_saved_before_the_correction(self):
        """Old GGI5 values go to both conditions and the old result changes sign."""
        data = {"inputs": {"ggi5": {"area_ha": "2", "depth_without_m": "0.5",
                                    "depth_with_m": "1.5", "inundations": "3"}},
                "results": {"ggi5": -60000.0}}
        project = Project(Path("unused"), data)
        ggi5 = next(a for a in activities() if a.key == "ggi5")
        values = actions.parse_inputs(ggi5.inputs, project.data["inputs"]["ggi5"])
        self.assertAlmostEqual(actions.calculate("ggi5", values).values["ggi5"], 60000)
        self.assertEqual(project.results["ggi5"], 60000)
        Project(Path("unused"), data)                     # opened again: no second change
        self.assertEqual(data["results"]["ggi5"], 60000)

    def test_ggi7_saved_before_the_correction(self):
        """Without evaporation the old result stays; with it, it must be calculated again."""
        for evaporation, kept in (("0", True), ("50", False)):
            data = {"inputs": {"ggi7": {"evaporation_mm": evaporation}}, "results": {"ggi7": 1.0}}
            project = Project(Path("unused"), data)
            self.assertEqual("ggi7" in project.results, kept, evaporation)
            self.assertEqual("water_surface_ha" in project.data["inputs"]["ggi7"], kept)

    def test_estimation_methods(self):
        """WASH: choice, fields of the chosen method only, and optional fields."""
        provided = next(a for a in activities() if a.key == "wash_provided")
        saved = {"beneficiaries": "100", "per_capita_l_day": "20", "duration_days": "365"}
        # A project saved before the choice existed keeps the MATLAB method
        values = actions.parse_inputs(provided.inputs, saved)
        self.assertEqual(values["method"], "beneficiaries")
        self.assertIsNone(values["supply_capacity_m3"])
        self.assertNotIn("metered_volume_m3", values)
        self.assertAlmostEqual(actions.calculate("wash_provided", values).values["wash_provided"], 730)
        # Another method does not need the beneficiaries fields
        values = actions.parse_inputs(provided.inputs, {"method": "metered", "metered_volume_m3": "50"})
        self.assertEqual(set(values), {"method", "metered_volume_m3"})
        for raw in ({**saved, "duration_days": "400"},                    # more than a year
                    {"method": "metered"},                                 # missing volume
                    {"method": "other"},                                   # unknown option
                    {"method": "capacity", "flow_ls": "1", "hours_per_day": "25", "duration_days": "1"}):
            with self.assertRaises(actions.ActionError, msg=raw):
                actions.parse_inputs(provided.inputs, raw)

    def test_bounded_inputs(self):
        """Limits, whole numbers and rules of the fields (Appendix A-13, CN > 0)."""
        screen = {a.key: a for a in activities()}
        for activity in screen.values():                  # rules name fields of the activity
            keys = {f.key for f in activity.inputs}
            for left, operator, right, *_ in activity.rules:
                self.assertEqual((operator, left in keys, right in keys), ("<=", True, True), activity.key)
        for key in ("ap3", "ggi6"):
            a = screen[key]
            self.assertFalse(next(f for f in a.inputs if f.key == "post_project_runoff_m3").source)
            good = {"post_project_runoff_m3": "1000", "iia": "0.02", "tin": "0.05", "na": "1", "nl": "4"}
            self.assertAlmostEqual(method_a13(**{k.upper() if k != "post_project_runoff_m3" else "Q": v
                                                 for k, v in actions.parse_inputs(a.inputs, good, rules=a.rules).items()}),
                                   1000 * 0.4 * 0.25)
            for change, message in (({"nl": "5"}, "maximum is 4"), ({"nl": "2.5"}, "whole number"),
                                    ({"na": "3", "nl": "2"}, "cannot be greater"), ({"tin": "0"}, "greater than 0"),
                                    ({"iia": "0.06"}, "IIA = TIN")):
                with self.subTest(key=key, change=change), self.assertRaisesRegex(actions.ActionError, message):
                    actions.parse_inputs(a.inputs, {**good, **change}, rules=a.rules)
        ap1 = screen["ap1"]
        cn = {"cn_without": "80", "cn_with": "75", "precipitation": "x"}
        fields = [f for f in ap1.inputs if f.type == "number"]
        actions.parse_inputs(fields, {**cn, "cn_with": "0.5"})
        for bad in ("0", "-1", "100.5"):
            with self.subTest(cn=bad), self.assertRaises(actions.ActionError):
                actions.parse_inputs(fields, {**cn, "cn_with": bad})
        seasonal = screen["cr_seasonal"]
        soil = [f for f in seasonal.inputs if f.key in ("wilting_point", "field_capacity", "max_storage")]
        rules = [r for r in seasonal.rules if r[0] in {f.key for f in soil}]
        actions.parse_inputs(soil, {"wilting_point": "100", "field_capacity": "140", "max_storage": "330"}, rules=rules)
        with self.assertRaisesRegex(actions.ActionError, "cannot be greater"):
            actions.parse_inputs(soil, {"wilting_point": "150", "field_capacity": "140", "max_storage": "330"},
                                 rules=rules)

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
        # Real area of each pixel (the MATLAB project stored 77 256 944 m2, +12.8 %)
        self.assertAlmostEqual(self.project.basin["area_m2"], self.ref["basin_area"], delta=1)
        self.assertEqual(self.project.basin["area_basis"], "wgs84")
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
        # The saved CR comes from the original app, without the CR correction (24 pixels).
        # With it, only forest lost in BaU is kept: a subset of 16 of those pixels, same values.
        saved = np.nan_to_num(np.array(self.ref["saved_portfolio_cr"], float))
        chosen = cr.portfolio > 0
        self.assertEqual((int(chosen.sum()), int((saved > 0).sum())), (16, 24))
        np.testing.assert_array_equal(cr.portfolio[chosen], saved[chosen])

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
                       "conductivity", "annual_rain", "et_without"):
            with self.subTest(source):
                self.close(self.value(source), expected[source], rtol=3e-5)
        self.close(self.value("et_with", area_ha="120"), expected["et_with"], rtol=1e-9)
        self.close(self.value("basin_area_ha"), self.ref["basin_area"] / 1e4, rtol=1e-7)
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
        # Only 16 pixels are forest lost in BaU (MATLAB with the CR correction): 249 ha are
        # limited to their real area, 133 ha (150 ha with the MATLAB pixel area)
        self.assertEqual(reopened.portfolio["area_conservation_ha"], 133)
        for text in ("75.00", "522.56", "6846.16", "17.64", "4783.50", "9868"):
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
