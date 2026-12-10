"""Water quality benefits (WQBA): catalog, formulas, projects without a basin and the Api.

The formulas are checked with the worked examples of the WRI guide (2025),
Appendix D. No database, basin or language model is needed.
"""
import inspect
import json
import tempfile
import unittest
from pathlib import Path

import app  # noqa: F401  (PATH of the environment before numpy)
from app.core import wqb
from app.core.project import Project, ProjectError, check_frameworks
from app.core.settings import Settings
from app.web.api import Api

ACRE_HA = 0.40468564224
INCH_MM = 25.4
POUND_KG = 0.45359237
SHORT_TON_KG = 907.18474


def benefit(activity, pollutant, indicator, method, variant, **inputs):
    return wqb.calculate({"activity": activity, "pollutant": pollutant, "indicator": indicator,
                          "method": method, "variant": variant, "inputs": inputs})


class Catalog(unittest.TestCase):
    """config/wqba.json agrees with itself and with the formulas."""

    def setUp(self):
        self.c = wqb.catalog()

    def test_tables_refer_to_known_entries(self):
        c = self.c
        for key, a in c["activities"].items():
            self.assertIn(a["category"], c["categories"], key)
            self.assertLessEqual(set(a["pollutants"]), set(c["pollutants"]), key)
            self.assertLessEqual(set(a["indicators"]), set(c["indicators"]), key)
            self.assertLessEqual(set(a["methods"]), set(c["methods"]), key)
        for key, m in c["methods"].items():
            self.assertLessEqual(set(m["pollutants"]), set(c["pollutants"]), key)
            for v in m["variants"]:
                self.assertIn(v, c["variants"], key)

    def test_every_variant_has_its_formula_and_fields(self):
        c = self.c
        for key, v in c["variants"].items():
            self.assertIn(v["kind"], wqb.KINDS, key)
            self.assertLessEqual(set(v["indicators"]), set(c["indicators"]), key)
            for f in v["fields"]:
                self.assertIn(f, c["fields"], key)
            if any("{a}" in c["fields"][f]["label"] for f in v["fields"]):
                self.assertIn(v.get("pair"), c["pairs"], key)
            # The keys the formula reads are fields of the variant
            source = inspect.getsource(wqb.KINDS[v["kind"]])
            for name in c["fields"]:
                if f'v["{name}"]' in source:
                    self.assertIn(name, v["fields"], f"{key}: {name}")

    def test_every_form_is_written_for_its_choices(self):
        """Every activity, pollutant, indicator, method and variant gives a form without placeholders."""
        count = 0
        for activity, a in self.c["activities"].items():
            for pollutant in a["pollutants"]:
                for indicator in wqb.indicators_for(activity, pollutant):
                    for method in wqb.methods_for(activity, pollutant, indicator):
                        for variant in wqb.variants_for(method, indicator):
                            f = wqb.form(activity, pollutant, indicator, method, variant)
                            text = json.dumps(f, ensure_ascii=False)
                            self.assertNotIn("{", text.replace("{\"", "").replace("\": {", ""), variant)
                            count += 1
        self.assertGreater(count, 300)

    def test_each_indicator_of_table_c2_has_a_method(self):
        for activity, a in self.c["activities"].items():
            for indicator in a["indicators"]:
                self.assertTrue(any(wqb.methods_for(activity, p, indicator) for p in a["pollutants"]),
                                f"{activity}: {indicator}")

    def test_choices_follow_tables_c1_and_c2(self):
        # USLE only for sediment and nutrients (C-1); avoided loads only for land conservation (C-2)
        self.assertNotIn("D3", wqb.methods_for("native_vegetation", "metals", "reduced"))
        self.assertEqual(wqb.indicators_for("land_conservation", "sediment"), ["avoided"])
        self.assertEqual(wqb.methods_for("land_conservation", "sediment", "avoided"), ["D1", "D2", "D3", "D6"])
        # Temperature only with its own indicator
        self.assertEqual(wqb.indicators_for("agroforestry", "temperature"), ["temperature"])
        self.assertEqual(wqb.methods_for("agroforestry", "temperature", "temperature"), ["D6"])
        self.assertEqual(wqb.methods_for("cover_crops", "metals", "reduced"), [])
        with self.assertRaises(wqb.WqbError):
            wqb.form("cover_crops", "sediment", "reduced", "D4", "d4_load")


class GuideExamples(unittest.TestCase):
    """Worked examples of Appendix D, in SI units."""

    def test_d1_forest_restoration(self):
        # Table D1.1: 32.4 ha × (0.82 − 0.2) t/ha/yr = 20.1 t/yr
        r = benefit("native_vegetation", "sediment", "reduced", "D1", "d1_ual", area_ha="32.4", ual_a="820", ual_b="200")
        self.assertAlmostEqual(r["value"], 20088.0)
        self.assertEqual(r["unit"], "kg/yr")
        r = benefit("cover_crops", "nutrients", "reduced", "D1", "d1_factor", area_ha="100", ual="12", reduction_pct="35")
        self.assertAlmostEqual(r["value"], 420.0)

    def test_d2_copper(self):
        # Hypothetical example of D-2: 1.35 lb Cu/yr with Rv rounded to 0.34; exact Rv 0.3435 gives 1.389
        r = benefit("stormwater_undefined", "metals", "reduced", "D2", "d2_simple",
                    emc="0.015", area_ha=str(100 * ACRE_HA), precipitation_mm=str(40 * INCH_MM), runoff_fraction="0.9",
                    soil_group="C", impervious_a="20", turf_a="60", open_a="15", forest_a="5",
                    impervious_b="10", turf_b="30", open_b="50", forest_b="10")
        pounds = r["value"] / POUND_KG
        expected = 2.2662e-4 * 15 * 100 * 40 * 0.9 * (0.3435 - 0.23)
        self.assertAlmostEqual(pounds, expected, delta=expected * 1e-3)
        self.assertAlmostEqual(pounds, 1.35, delta=0.05)

    def test_d2_covers_must_add_up(self):
        with self.assertRaisesRegex(wqb.WqbError, "add up to 100"):
            benefit("stormwater_undefined", "metals", "reduced", "D2", "d2_simple",
                    emc="0.015", area_ha="40", precipitation_mm="1000", runoff_fraction="0.9", soil_group="C",
                    impervious_a="20", turf_a="60", open_a="15", forest_a="0",
                    impervious_b="10", turf_b="30", open_b="50", forest_b="10")

    def test_d3_usle_and_potency(self):
        v = {"area_ha": "25", "r_factor": "5000", "k_factor": "0.03", "ls_factor": "2",
             "cover_a": "0.003", "p_a": "1", "cover_b": "0.001", "p_b": "0.45"}
        sediment = benefit("agroforestry", "sediment", "reduced", "D3", "d3_usle", **v)["value"]
        self.assertAlmostEqual(sediment, 1000 * 25 * 5000 * 0.03 * 2 * (0.003 - 0.00045))
        # Table D3.1: phosphorus = sediment × 0.0011 kg-P/kg
        phosphorus = benefit("agroforestry", "nutrients", "reduced", "D3", "d3_usle", potency="0.0011", **v)["value"]
        self.assertAlmostEqual(phosphorus, sediment * 0.0011)
        # K changed by the activity
        changed = benefit("agroforestry", "sediment", "reduced", "D3", "d3_usle", k_b="0.02", **v)["value"]
        self.assertAlmostEqual(changed, 1000 * 25 * 5000 * 2 * (0.03 * 0.003 - 0.02 * 0.00045))

    def test_d4_ultraviolet_disinfection(self):
        # Hypothetical example of D-4: (2500 − 50) / 2500 = 98 %
        r = benefit("wastewater_treatment", "bacteria", "concentration", "D4", "d4_percent", c_a="2500", c_b="50")
        self.assertAlmostEqual(r["value"], 98.0)
        self.assertEqual(r["unit"], "%")
        self.assertTrue(r["warnings"])                       # above 90 % (Appendix F)

    def test_d4_load_units(self):
        r = benefit("wetland", "nutrients", "reduced", "D4", "d4_load", q_a="50000", c_a="2", q_b="40000", c_b="0.5")
        self.assertAlmostEqual(r["value"], (50000 * 2 - 40000 * 0.5) / 1000)
        r = benefit("wetland", "bacteria", "reduced", "D4", "d4_load", q_a="1", c_a="100", q_b="1", c_b="0")
        self.assertEqual(r["unit"], "cfu/yr")
        self.assertAlmostEqual(r["value"], 100 * 1e4)        # 1 m³ = 10 000 × 100 mL

    def test_d5_stream_temperature(self):
        # Hypothetical example of D-5: (25 − 21) / 25 = 16 %
        r = benefit("stormwater_defined", "temperature", "temperature", "D5", "d5_percent_before",
                    c_a="25", c_b="21", statistic="peak")
        self.assertAlmostEqual(r["value"], 16.0)

    def test_d5_control_site_uses_the_project_concentration(self):
        r = benefit("wetland", "nutrients", "reduced", "D5", "d5_load_control",
                    q_control="1000", area_control_ha="10", c_control="2",
                    q_project="800", area_project_ha="20", c_project="1")
        self.assertAlmostEqual(r["value"], (1000 / 10 * 2 - 800 / 20 * 1) * 20 / 1000)

    def test_d6_grassland_conservation(self):
        # Hypothetical example of D-6: 1000 acres × 1.8 short tons/acre/yr avoided
        ual = 1.8 * SHORT_TON_KG / ACRE_HA
        r = benefit("land_conservation", "sediment", "avoided", "D6", "d6_ual",
                    model="SWAT, Flynn et al. 2017", area_ha=str(1000 * ACRE_HA), ual_a=str(ual), ual_b="0")
        self.assertAlmostEqual(r["value"] / SHORT_TON_KG, 1800, places=6)

    def test_d7_clean_water_roadmap(self):
        # Hypothetical example of D-7: 64 kg-P/yr × 73 % = 47 kg-P/yr
        r = benefit("buffers", "nutrients", "reduced", "D7", "d7_regional", tool="Clean Water Roadmap", load_a="64", reduction_pct="73")
        self.assertAlmostEqual(r["value"], 46.72)

    def test_values_are_checked(self):
        base = ("native_vegetation", "sediment", "reduced", "D1", "d1_ual")
        with self.assertRaisesRegex(wqb.WqbError, "Enter"):
            benefit(*base, area_ha="10", ual_a="5")
        with self.assertRaisesRegex(wqb.WqbError, "greater than 0"):
            benefit(*base, area_ha="0", ual_a="5", ual_b="1")
        with self.assertRaisesRegex(wqb.WqbError, "number"):
            benefit(*base, area_ha="ten", ual_a="5", ual_b="1")
        with self.assertRaisesRegex(wqb.WqbError, "at most 100"):
            benefit("cover_crops", "nutrients", "reduced", "D1", "d1_factor", area_ha="1", ual="1", reduction_pct="120")
        self.assertTrue(benefit(*base, area_ha="10", ual_a="1", ual_b="5")["warnings"])   # not positive

    def test_totals_only_within_pollutant_and_indicator(self):
        records = [{"pollutant": "nutrients", "constituent": "Total P", "indicator": "reduced", "value": 10.0, "unit": "kg/yr"},
                   {"pollutant": "nutrients", "constituent": "total p", "indicator": "reduced", "value": 5.0, "unit": "kg/yr"},
                   {"pollutant": "nutrients", "constituent": "Total N", "indicator": "reduced", "value": 7.0, "unit": "kg/yr"},
                   {"pollutant": "sediment", "constituent": "", "indicator": "reduced", "value": 100.0, "unit": "kg/yr"},
                   {"pollutant": "bacteria", "constituent": "", "indicator": "concentration", "value": 98.0, "unit": "%"}]
        totals = {(t["pollutant"], t["constituent"].lower()): t["value"] for t in wqb.totals(records)}
        self.assertEqual(totals, {("nutrients", "total p"): 15.0, ("nutrients", "total n"): 7.0, ("sediment", ""): 100.0})


class Client:
    """No language model: the assistant is not used here."""

    def models(self):
        return []


class ProjectWithoutBasin(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name) / "quality"
        settings = Settings()
        settings.save = lambda: None
        self.api = Api(settings, Client(), lambda *_: None)

    def tearDown(self):
        self._tmp.cleanup()

    def call(self, function, *args):
        answer = function(*args)
        json.dumps(answer, allow_nan=False)
        if not answer["ok"]:
            raise AssertionError(answer["error"])
        return answer["data"]

    def test_frameworks(self):
        self.assertEqual(check_frameworks(["wqba", "vwba", "other"]), ["vwba", "wqba"])
        with self.assertRaises(ProjectError):
            check_frameworks([])

    def test_create_open_and_older_projects(self):
        project = Project.create(self.folder, {"name": "Quality"}, ["wqba"])
        again = Project.open(self.folder)
        self.assertEqual(again.frameworks, ["wqba"])
        self.assertFalse(again.has_basin)
        self.assertEqual(again.wqb, [])
        with self.assertRaises(ProjectError):
            Project.create(self.folder, {"name": "Other"}, ["wqba"])        # folder not empty
        # A project.json without frameworks (older projects) still needs its basin
        data = json.loads((project.folder / "project.json").read_text(encoding="utf-8"))
        del data["frameworks"]
        (project.folder / "project.json").write_text(json.dumps(data), encoding="utf-8")
        with self.assertRaisesRegex(ProjectError, "basin"):
            Project.open(self.folder)
        self.assertEqual(Project(self.folder, data).frameworks, ["vwba", "wqba"])     # both are shown

    def test_api_flow(self):
        state = self.call(self.api.create_project, {"name": "Quality", "year": "2026"}, str(self.folder), ["wqba"])
        self.assertEqual(state["project"]["frameworks"], ["wqba"])
        self.assertFalse(state["project"]["has_basin"])
        self.assertIn("wqba", self.call(self.api.boot))
        # The volumetric screens need a basin
        self.assertFalse(self.api.activity("ap1")["ok"])
        self.assertFalse(self.api.map_data()["ok"])
        self.assertFalse(self.api.create_project({"name": "x"}, str(self.folder / "x"), ["vwba"])["ok"])

        # Choices: the only option left is taken, the ones that no longer fit are cleared
        answer = self.call(self.api.wqb_choices, {"activity": "land_conservation", "pollutant": "sediment"})
        self.assertEqual(answer["choice"]["indicator"], "avoided")
        self.assertEqual(answer["methods"], ["D1", "D2", "D3", "D6"])
        self.assertIsNone(answer["form"])
        answer = self.call(self.api.wqb_choices, {**answer["choice"], "method": "D1"})
        self.assertEqual(answer["choice"]["variant"], "d1_ual")
        self.assertIn("degraded", answer["form"]["fields"][1]["label"])
        answer = self.call(self.api.wqb_choices, {**answer["choice"], "activity": "sanitation"})
        self.assertEqual(answer["choice"]["pollutant"], "")
        self.assertEqual(answer["choice"]["method"], "")

        choice = {"activity": "native_vegetation", "pollutant": "sediment", "indicator": "reduced", "method": "D1",
                  "variant": "d1_ual", "inputs": {"area_ha": "32.4", "ual_a": "820", "ual_b": "200"}}
        self.assertAlmostEqual(self.call(self.api.wqb_preview, choice)["value"], 20088.0)
        self.assertEqual(Project.open(self.folder).wqb, [])                   # the preview saves nothing
        saved = self.call(self.api.wqb_save, choice)
        self.assertEqual(saved["id"], "wqb1")
        second = self.call(self.api.wqb_save, {**choice, "inputs": {"area_ha": "10", "ual_a": "820", "ual_b": "200"}})
        self.assertEqual(second["id"], "wqb2")
        edited = self.call(self.api.wqb_save, {**choice, "id": "wqb1", "inputs": {"area_ha": "1", "ual_a": "3", "ual_b": "1"}})
        records = edited["state"]["project"]["wqb"]
        self.assertEqual([r["id"] for r in records], ["wqb1", "wqb2"])
        self.assertAlmostEqual(records[0]["value"], 2.0)
        self.assertEqual(records[0]["names"]["method"], "D-1 Pollutant Reduction Efficiency")
        self.assertAlmostEqual(edited["state"]["project"]["wqb_totals"][0]["value"], 2.0 + 6200.0)
        self.assertFalse(self.api.wqb_save({**choice, "inputs": {}})["ok"])
        # The assistant reads the benefits; a project without a basin does not break it
        context = self.api._assistant.host.context("wqb")
        self.assertIn("WATER QUALITY BENEFITS (2)", context)
        self.assertIn("6,200", context)
        self.assertEqual(self.api._assistant.host.analysis()["calculated"], [])

        state = self.call(self.api.wqb_delete, "wqb2")
        self.assertEqual([r["id"] for r in state["project"]["wqb"]], ["wqb1"])
        state = self.call(self.api.set_frameworks, ["vwba", "wqba"])
        self.assertEqual(Project.open(self.folder).frameworks, ["vwba", "wqba"])
        self.assertFalse(self.api.set_frameworks([])["ok"])

    def test_report_without_basin(self):
        self.call(self.api.create_project, {"name": "Río <Claro>", "company": "TNC"}, str(self.folder), ["wqba"])
        self.api._settings.database = lambda: None                       # a water quality report needs no database
        options = {"include": {}, "endowment": "150", "own_total": False, "wqb": {}}
        self.assertFalse(self.api.report(options, "html")["ok"])             # nothing to report yet
        base = {"activity": "native_vegetation", "pollutant": "sediment", "indicator": "reduced", "method": "D1",
                "variant": "d1_ual"}
        for area in ("32.4", "10"):
            self.call(self.api.wqb_save, {**base, "inputs": {"area_ha": area, "ual_a": "820", "ual_b": "200"}})
        self.call(self.api.wqb_save, {"activity": "wastewater_treatment", "pollutant": "bacteria", "indicator": "concentration",
                                      "method": "D4", "variant": "d4_percent", "constituent": "E. coli",
                                      "inputs": {"c_a": "2500", "c_b": "50"}})
        self.assertFalse(self.api.report(options, "html")["ok"])             # none chosen
        options["wqb"] = {"wqb1": True, "wqb2": True, "wqb3": True}
        html = Path(self.call(self.api.report, options, "html")).read_text(encoding="utf-8")
        self.assertIn("Water Quality Benefit Accounting", html)
        self.assertIn("Río &lt;Claro&gt;", html)
        self.assertIn("Bacteria (E. coli)", html)
        self.assertIn("26288.00", html)                                    # total of the two sediment loads
        self.assertIn("98.00", html)
        for volumetric in ("Volumetric Water Benefit", "Portfolio areas", "03-FigBasin", "Fig_Header", "N4W_Header"):
            self.assertNotIn(volumetric, html)
        self.assertIn("logo_tnc.png", html)                                # the logos of the app
        self.assertFalse((self.folder / "Report.csv").exists())
        # Only the benefits chosen
        options["wqb"] = {"wqb1": True, "wqb2": False, "wqb3": False}
        html = Path(self.call(self.api.report, options, "html")).read_text(encoding="utf-8")
        self.assertIn("20088.00", html)
        self.assertNotIn("Bacteria", html)
        self.assertEqual(self.call(self.api.state)["project"]["report"]["wqb"], options["wqb"])

    def test_a_new_basin_keeps_the_quality_benefits(self):
        from app.core.basin.build import _kept

        project = Project.create(self.folder, {"name": "Quality"}, ["wqba"])
        project.wqb.append({"id": "wqb1", "value": 1.0})
        project.save()
        self.assertEqual(_kept(self.folder), {"wqb": [{"id": "wqb1", "value": 1.0}], "frameworks": ["vwba", "wqba"]})
        # A project saved before the frameworks keeps both after a new basin
        data = json.loads((self.folder / "project.json").read_text(encoding="utf-8"))
        del data["frameworks"]
        (self.folder / "project.json").write_text(json.dumps(data), encoding="utf-8")
        self.assertEqual(_kept(self.folder)["frameworks"], ["vwba", "wqba"])


if __name__ == "__main__":
    unittest.main()
