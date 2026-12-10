"""The web interface: what Python answers to the page, maps and assistant.

No window and no language model are needed. The project tests use a temporary
copy of ../Project_Dummy and are skipped if it is not there.
"""
import csv
import json
import os
import shutil
import tempfile
import time
import unittest
from pathlib import Path

import numpy as np

from app.assistant import Assistant, Ollama, OllamaError, library
from app.assistant.agent import classify, language_of, unverified_figures
from app.assistant.knowledge import (
    activity_method,
    knowledge,
    named_activities,
    named_activity,
)
from app.assistant.ollama import START_WAIT
from app.core import actions, maps, raster
from app.core.catalog import load_activities, load_blocks
from app.core.indicators import INDICATORS
from app.core.paths import BASE
from app.core.project import Project
from app.core.report import indicator_info
from app.core.report.pdf import find_edge
from app.core.settings import RECENT_MAX, Settings
from app.core.timeseries import check_series_file
from app.core.vector import read_shapes
from app.web.api import Api

SAMPLE = BASE.parent / "Project_Dummy"
DATABASE = BASE.parent / "datos" / "DATABASE"


class Catalog(unittest.TestCase):
    def test_every_activity_is_in_one_block(self):
        keys = [t["key"] for b in load_blocks().values() for t in b["tabs"]]
        self.assertEqual(sorted(keys), sorted(actions.ACTIVITY_KEYS))
        self.assertEqual(set(load_activities()), actions.ACTIVITY_KEYS)


@unittest.skipUnless((SAMPLE / "01-Basins" / "Basin.shp").is_file(), "sample project not available")
class LocationMap(unittest.TestCase):
    """Satellite map of the report, with tiles drawn here (no internet)."""

    def test_map_and_offline(self):
        from PIL import Image

        from app.core.report import location
        asked = []

        def tile(z, x, y):
            asked.append((z, x, y))
            return Image.new("RGB", (256, 256), (40, 90, 40))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "BasinMap.jpg"
            self.assertTrue(location.save_location_figure(path, SAMPLE, fetch=tile))
            width, height = Image.open(path).size
            self.assertGreater(width, 800)
            self.assertLess(height, width)                       # landscape
            self.assertLessEqual(len(asked), location.MAX_TILES)

            def offline(*_):
                raise OSError("no internet")
            self.assertFalse(location.save_location_figure(Path(folder) / "x.png", SAMPLE, fetch=offline))
            self.assertFalse((Path(folder) / "x.png").exists())

    def test_web_mercator(self):
        from app.core.report.location import _lonlat, _pixel
        self.assertEqual(_pixel(-180, 0, 0), (0, 128))
        lon, lat = _lonlat(*_pixel(-74.1, 4.6, 12), 12)
        self.assertAlmostEqual(lon, -74.1)
        self.assertAlmostEqual(lat, 4.6)


class CarbonByArea(unittest.TestCase):
    """Each country weighs by its area in the basin, not by its number of pixels."""

    def test_country_weights(self):
        from app.core.report import carbon_mitigation
        factors = np.array([[1.0, 2.0, 3.0], [3.0, 6.0, 9.0]])
        layer = np.array([[1.0, np.nan], [2.0, 2.0]])
        by_count = carbon_mitigation(layer, factors, 100, 0, 100)
        self.assertAlmostEqual(by_count[0][2], 100 * (1 / 3 * 1 + 2 / 3 * 3))
        areas = np.array([[3.0], [1.0]])                       # the row of country 1 covers more ground
        by_area = carbon_mitigation(layer, factors, 100, 0, 100, areas)
        self.assertAlmostEqual(by_area[0][2], 100 * (3 / 5 * 1 + 2 / 5 * 3))


class Figures(unittest.TestCase):
    SOURCES = "Basin area: 7,726 ha; result 126,363 m3/yr; SPI -0.99; CN 83.62"

    def test_known_figures_in_both_styles(self):
        for text in ("126,363 m³/yr", "126.363 m³ al año", "el área es 7726 ha", "CN 83.6",
                     "5 indicators in 2025 (A-15)"):
            self.assertEqual(unverified_figures(text, self.SOURCES), [], text)

    def test_invented_figures(self):
        self.assertEqual(unverified_figures("about 131,950 m³", self.SOURCES), ["131,950"])
        self.assertEqual(unverified_figures("CN is 84.15", self.SOURCES), ["84.15"])

    def test_negative_and_derived_figures(self):
        self.assertEqual(unverified_figures("SPI falls 0.99", self.SOURCES), [])
        # A difference or a ratio of two figures of the data is reasoning, not an invention
        for text in ("CN drops 0.29 (83.62 to 83.33)", "the result is 118,637 m³ larger",
                     "16.4 m³ per hectare"):
            self.assertEqual(unverified_figures(text, self.SOURCES + "; CN 83.33"), [], text)
        self.assertEqual(unverified_figures("CN drops 0.29", self.SOURCES, derived=False),
                         ["0.29"])


class Knowledge(unittest.TestCase):
    def test_every_activity_is_described(self):
        text = knowledge()
        for key in actions.ACTIVITY_KEYS:
            self.assertIn(f"- {key} |", text)
        self.assertLess(len(text), 20_000)          # it must fit in the context

    def test_reference_documents(self):
        for row in indicator_info():                 # every method has its appendix
            self.assertIn(library.topic_key(row["Anexo"]), library.documents(), row["Anexo"])
        for topic in library.TOOL_TOPICS:
            self.assertIn(topic, library.documents())
        for topic, about, title in (("", "root zone depth default value", "Root zone depth"),
                                    ("", "data source of precipitation", "Precipitation"),
                                    ("A-15", "recharge indicator", "Increased recharge indicator"),
                                    ("a1", "", "Objectives and indicators")):
            sections = library.read(topic, about)["sections"]
            self.assertIn(title, [s["title"] for s in sections], (topic, about))
            self.assertLessEqual(sum(len(s["text"]) for s in sections), library.MAX_CHARS)
        self.assertIn("error", library.read("A-99", "x"))

    def test_kind_of_question(self):
        kind = classify("¿Por qué se usa 15 cm por defecto?", "agricultural/ap2")
        self.assertEqual((kind["activities"], kind["guide"], kind["compare"]), (["ap2"], True, False))
        self.assertIn("parameters", kind["documents"])
        kind = classify("Which activity gives the largest benefit?", "summary")
        self.assertEqual((kind["activities"], kind["compare"]), ([], True))
        self.assertEqual(classify("¿Y su fórmula?", "summary", ("ggi1",))["activities"], ["ggi1"])
        kind = classify("¿De dónde vienen los datos de precipitación?", "basin")
        self.assertEqual(kind["documents"][0], "database")
        two = classify("¿Por qué la escorrentía evitada es mayor que la reducción de escorrentía?")
        self.assertEqual(two["activities"], ["cr_runoff", "ap1"])

    def test_named_activity(self):
        self.assertEqual(named_activity("Calcula la reducción de escorrentía con 300 ha"), "ap1")
        self.assertEqual(named_activity("Explain avoided runoff"), "cr_runoff")
        self.assertIsNone(named_activity("Compare avoided runoff and reduced runoff"))
        self.assertEqual(named_activities("Recarga de ggi7"), ["ggi7"])
        self.assertEqual(named_activities("Volume captured by agricultural practices"), ["ap2"])
        self.assertEqual(named_activities("volumen capturado de infraestructura"), ["ggi1"])
        self.assertEqual(named_activities("Volume captured"), [])        # two tabs have that name
        self.assertIn("Maintained recharge", activity_method("cr_seasonal"))
        self.assertNotIn(" = 25400", knowledge())

    def test_language(self):
        for text, language in (("¿Qué falta?", "Spanish"), ("Explica el método", "Spanish"),
                               ("What is still missing?", "English"),
                               ("Quais dados são necessários?", "Portuguese")):
            self.assertEqual(language_of(text), language, text)


class RecentProjects(unittest.TestCase):
    def test_order_repeats_and_limit(self):
        settings = Settings()
        for i in range(RECENT_MAX + 3):
            settings.add_recent(f"C:/Projects/p{i}")
        settings.add_recent("C:/Projects/p5/")                 # the same folder again goes first
        self.assertEqual(len(settings.recent_projects), RECENT_MAX)
        self.assertEqual(settings.recent_projects[:2], ["C:/Projects/p5/", f"C:/Projects/p{RECENT_MAX + 2}"])
        self.assertEqual(settings.last_project, "C:/Projects/p5/")

    def test_saved_and_older_settings(self):
        with tempfile.TemporaryDirectory() as root:
            before = os.environ.get("LOCALAPPDATA")
            os.environ["LOCALAPPDATA"] = root
            try:
                path = Path(root) / "MetaVWBA" / "settings.json"
                path.parent.mkdir()
                path.write_text(json.dumps({"last_project": "C:/old", "theme": "dark"}), encoding="utf-8")
                old = Settings.load()                           # file of an earlier version
                self.assertEqual((old.recent_projects, old.theme), (["C:/old"], "dark"))
                old.add_recent("C:/new")
                old.save()
                self.assertEqual(Settings.load().recent_projects, ["C:/new", "C:/old"])
            finally:
                if before is None:
                    del os.environ["LOCALAPPDATA"]
                else:
                    os.environ["LOCALAPPDATA"] = before


class SeriesFormat(unittest.TestCase):
    """Series chosen by the user: only the format of the project series is accepted."""

    def check(self, text):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "series.csv"
            path.write_text(text, encoding="utf-8")
            return check_series_file(path)

    def test_valid(self):
        series = self.check("Year,Month,day,Precipitation (mm)\n2020,2,28,1.5\n2020,2,29,0\n2020,3,1,2\n")
        self.assertEqual((str(series.dates[0]), series.dates.size, series.values[0]), ("2020-02-28", 3, 1.5))

    def test_rejected(self):
        header = "Year,Month,day,P (mm)\n"
        for text, message in (
                ("2020,1,1,1\n2020,1,2,1\n", "header"),
                (header, "no data"),
                (header + "2020,1,1,1,9\n", "5 columns"),
                (header + "2020,1,1,\n", "non-numeric"),
                (header + "2020,1,1,abc\n", "non-numeric"),
                (header + "2020,1,1,-1\n", "negative"),
                (header + "2020,1.5,1,1\n", "whole numbers"),
                (header + "2021,2,29,1\n", "invalid date"),
                (header + "2020,1,1,1\n2020,1,3,1\n", "missing days"),
                (header + "2020,1,2,1\n2020,1,1,1\n", "out of order"),
                (header + "2020,1,1,1\n2020,1,1,1\n", "repeated")):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, message):
                self.check(text)


class FakeModel:
    """Answers with prepared messages and keeps what it received."""

    def __init__(self, *answers):
        self.answers, self.seen = list(answers), []

    def chat(self, model, messages, tools=None, on_text=None, think=None):
        self.seen.append((list(messages), tools))
        content = self.answers.pop(0)
        if content:
            on_text(content)
        return {"content": content, "tool_calls": []}

    def models(self):
        return ["qwen3:8b"]


class FakeHost:
    def model(self):
        return "qwen3:8b"

    def activity_names(self):
        return {"ap1": "Reduced runoff (Agricultural practices)"}

    def context(self, screen):
        return "ap1 result 126,363"

    def indicator(self, key):
        return {"method": "Curve number", "inputs": [{"name": "Curve Number", "value": "83.62"}],
                "guide_document": "A-1"}

    def analysis(self):
        return {"calculated": [{"activity": "ap1", "per_hectare": "421"}]}


class Conversation(unittest.TestCase):
    def run_agent(self, question, screen, *answers):
        model = FakeModel(*answers)
        agent = Assistant(FakeHost(), model)
        agent.ask(question, screen)
        events, limit = [], time.time() + 10
        while time.time() < limit and not any(e["type"] == "done" for e in events):
            events += agent.events()
            time.sleep(0.01)
        return agent, model, events

    def test_one_call_with_the_facts_and_no_tools(self):
        _, model, events = self.run_agent("¿Cómo se calcula?", "agricultural/ap1",
                                          "Usa el Curve Number 83.62.")
        self.assertEqual(len(model.seen), 1)
        messages, tools = model.seen[0]
        self.assertIsNone(tools)
        facts = messages[-2]["content"]
        for part in ("ap1 result 126,363", "ACTIVITY IN QUESTION: ap1", "83.62", "[A-1:"):
            self.assertIn(part, facts)
        self.assertNotIn("COMPARISON", facts)
        self.assertIn("español", facts)
        self.assertEqual([e["type"] for e in events], ["tool", "text", "done"])
        self.assertEqual(events[0]["text"], "Read: project, ap1, A-1")

    def test_comparison_is_given_when_asked(self):
        _, model, _ = self.run_agent("Which activity gives the most per hectare?", "summary",
                                     "ap1 gives 421 m³/ha.")
        self.assertIn("COMPARISON OF RESULTS", model.seen[0][0][-2]["content"])

    def test_invented_figure_is_written_again_then_warned(self):
        _, model, events = self.run_agent("hello", "basin", "It is 555,000.", "It is 126,363.")
        self.assertEqual(len(model.seen), 2)
        self.assertIn("555,000", model.seen[1][0][-1]["content"])
        self.assertIn("restart", [e["type"] for e in events])
        self.assertNotIn("warning", [e["type"] for e in events])
        _, _, events = self.run_agent("hello", "basin", "It is 555,000.", "Still 555,000.")
        self.assertIn("555,000", next(e["text"] for e in events if e["type"] == "warning"))

    def test_follow_up_keeps_the_activity(self):
        agent, _, _ = self.run_agent("Explain reduced runoff", "summary", "Curve number.")
        self.assertEqual(agent.gather("And its limits?", "summary")[1][:2], ["project", "ap1"])
        agent.reset()
        self.assertEqual(agent.gather("And its limits?", "summary")[1][:2],
                         ["project", "comparison of results"])


@unittest.skipUnless((SAMPLE / "Project.mat").is_file() and DATABASE.is_dir(),
                     "sample project or database not available")
class Interface(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.TemporaryDirectory()
        cls.folder = Path(cls._tmp.name) / "project"
        shutil.copytree(SAMPLE, cls.folder, ignore=shutil.ignore_patterns("project.json"))
        cls.opened: list = []
        cls.settings = Settings(database_path=str(DATABASE))
        cls.settings.save = lambda: None             # never touch the real settings
        cls.api = Api(cls.settings, FakeModel(), cls.opened.append)
        cls.call(cls.api.open_project, str(cls.folder))

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @staticmethod
    def call(function, *args):
        answer = function(*args)
        json.dumps(answer, allow_nan=False)          # the page only receives JSON
        if not answer["ok"]:
            raise AssertionError(answer["error"])
        return answer["data"]

    def fields(self, key):
        data = self.call(self.api.activity, key)
        return {f["key"]: f for f in data["fields"]}

    def test_1_boot_and_map(self):
        boot = self.call(self.api.boot)
        self.assertEqual([r["folder"] for r in boot["state"]["recent"]], [str(self.folder)])
        self.assertEqual(len(boot["indicators"]), 20)
        self.assertEqual(len(boot["activities"]), 19)
        data = self.call(self.api.map_data)
        xs = [p[0] for part in data["basin"] for p in part]
        ys = [p[1] for part in data["basin"] for p in part]
        # The layers are on the land cover grid of the database; the polygon was
        # delineated on the coarser elevation grid: they differ by less than a pixel
        pixel = (data["bounds"][2] - data["bounds"][0]) / data["cols"]
        self.assertAlmostEqual(pixel, 0.002777802, places=8)
        np.testing.assert_allclose(
            data["bounds"], [min(xs), min(ys), max(xs), max(ys)], atol=pixel)
        grid = Path(DATABASE / "LULC" / "Historic" / "LULC_AS_2.tif")
        if grid.is_file():           # origin of the database grid (its tie point)
            column = (data["bounds"][0] - 90.04513923718544) / pixel
            self.assertAlmostEqual(column, round(column), delta=0.01)
        for name in data["layers"]:
            layer = self.call(self.api.layer, name)
            self.assertEqual(len(layer["values"]), data["rows"] * data["cols"])
        relief = self.call(self.api.relief)
        self.assertLess(relief["bounds"][0], data["bounds"][0])

    def test_1b_basin_profile(self):
        profile = self.call(self.api.basin_profile)
        cover = {row["label"]: row for row in profile["land_cover"]}
        self.assertGreater(cover["Forest"]["today_ha"], 0)
        for row in profile["land_cover"]:       # pixels of the 300 m UTM grid of the forest area (9 ha)
            for key in ("today_ha", "bau_ha"):
                self.assertAlmostEqual(row[key] / 9, round(row[key] / 9))
        climate = profile["climate"]
        self.assertEqual((len(climate["monthly_p"]), len(climate["monthly_pet"])), (12, 12))
        self.assertGreater(climate["p_mm"], 0)          # from the P layer, not the series
        self.assertLess(climate["start"], climate["end"])
        self.assertEqual(profile["location"]["continent"], "Asia")
        if (DATABASE / "Countries" / "Countries.shp").is_file():
            self.assertEqual(profile["location"]["countries"], ["China"])   # not Macao (same code)

    def test_1c_choose_series(self):
        outside = Path(self._tmp.name) / "rain.csv"
        shutil.copyfile(self.folder / "02-Biophysic" / "P.csv", outside)
        self.api._ask_file = lambda folder: str(outside)
        chosen = self.call(self.api.choose_series, "cr_seasonal", "precipitation")
        self.assertEqual(chosen["value"], "02-Biophysic/User/rain.csv")    # copied into the project
        self.assertRegex(chosen["summary"], r"^\d{4}–\d{4} · [\d,]+ days$")
        self.assertEqual(self.call(self.api.choose_series, "cr_seasonal", "precipitation")["value"],
                         chosen["value"])                                    # same file: not copied again
        # the canopy storage of the database follows the precipitation of the form
        canopy = self.call(self.api.field_value, "cr_seasonal", "canopy", {"precipitation": chosen["value"]})
        self.assertEqual(canopy, "02-Biophysic/User/CS_rain.csv")
        bad = Path(self._tmp.name) / "bad.csv"
        bad.write_text("Year,Month,day,P\n2020,1,1,1\n2020,1,3,1\n", encoding="utf-8")
        self.api._ask_file = lambda folder: str(bad)
        answer = self.api.choose_series("cr_seasonal", "evapotranspiration")
        self.assertFalse(answer["ok"])
        self.assertIn("missing days", answer["error"])
        self.assertFalse((self.folder / "02-Biophysic" / "User" / "bad.csv").exists())
        self.api._ask_file = lambda folder: ""
        self.assertIsNone(self.call(self.api.choose_series, "cr_seasonal", "precipitation"))
        self.assertFalse(self.api.choose_series("cr_seasonal", "cn_without")["ok"])   # not a series

    def test_1d_database_values_follow_the_map_portfolio(self):
        self.assertTrue(set(actions.PORTFOLIO_SOURCES) <= set(actions._SOURCES))
        portfolio = self.folder / "03-Porfolio" / "Portfolio_AgriPrac.tif"
        before = portfolio.read_bytes() if portfolio.exists() else None
        saved = self.call(self.api.state)["project"]["portfolio"]["area_agricultural_ha"]
        value = lambda area: float(self.call(self.api.field_value, "ap1", "cn_with", {}, area))
        small, large = (value(a) for a in (50, 400))
        self.assertNotAlmostEqual(small, large)              # the area on the map changes the value
        self.call(self.api.portfolio, "agricultural", 50)    # the map shows another area...
        self.assertEqual(value(50), small)                   # ...the value is the same
        expected = actions.database_value(
            "cn_agricultural", actions.PreviewProject(self.api._project, {
                "Portfolio_AgriPrac": actions.build_portfolio("agricultural", self.api._project, 400)[0].portfolio}))
        self.assertAlmostEqual(large, expected)
        self.assertNotEqual(float(self.call(self.api.field_value, "ap2", "co2e_with", {}, 400)),
                            float(self.call(self.api.field_value, "ap2", "co2e_with", {}, 50)))
        # nothing is written: the saved portfolio and its area stay
        self.assertEqual(portfolio.read_bytes() if portfolio.exists() else None, before)
        self.assertEqual(self.call(self.api.state)["project"]["portfolio"]["area_agricultural_ha"], saved)

    def test_2_preview_does_not_write(self):
        preview = self.call(self.api.portfolio, "agricultural", 579)
        self.assertEqual(preview["pixels"], 69)     # real pixel areas: 61 with the MATLAB area
        self.assertFalse((self.folder / "03-Porfolio" / "_preview.tif").exists())
        self.assertEqual(self.call(self.api.state)["project"]["portfolio"]["area_agricultural_ha"], 0)
        limited = self.call(self.api.portfolio, "conservation", 1000)
        self.assertEqual((round(limited["max_area"]), limited["pixels"]), (133, 16))
        answer = self.api.calculate("ap1", {}, [], 0)
        self.assertFalse(answer["ok"])
        self.assertIn("area", answer["error"])

    def test_3_calculate_like_the_core(self):
        for key, area, raw in (("ap1", 579, {}), ("ap2", 579, {"recharges_per_year": "2"}),
                               ("cr_runoff", 235, {}), ("cr_seasonal", 235, {})):
            self.call(self.api.calculate, key, raw, [], area)
        results = Project.open(self.folder).results
        expected = {"ap1": 126550, "ap2": 6323, "cr_runoff": 239149,
                    "cr_recharge": 43142, "cr_soil_water": 43449}
        for key, value in expected.items():
            self.assertAlmostEqual(results[key], value, delta=1, msg=key)
        saved = raster.read_raster(self.folder / "03-Porfolio" / "Portfolio_AgriPrac.tif")
        self.assertEqual(int(np.nansum(saved.data == 1)), 69)
        seasonal = self.call(self.api.activity, "cr_seasonal")
        self.assertTrue(seasonal["series"])
        # Water balance of both scenarios: it closes, and the project has less runoff and
        # more recharge than the baseline (the same values as the indicator, on dry days)
        balance = seasonal["balance"]
        self.assertTrue((self.folder / "02-Biophysic" / "Balance.csv").is_file())
        for name, period in balance["periods"].items():
            flows = {row[0].split(" (")[0]: row[1:] for row in period["flows"]}
            for k in (0, 1):
                self.assertAlmostEqual(flows["Balance closure"][k], 0, places=3, msg=name)
            self.assertLess(flows["Runoff"][1], flows["Runoff"][0])
        dry = {row[0].split(" (")[0]: row[1:] for row in balance["periods"]["dry"]["flows"]}
        self.assertAlmostEqual((dry["Recharge"][1] - dry["Recharge"][0]) * balance["area_m2"] / 1000,
                               results["cr_recharge"], delta=1)
        self.assertEqual(len(balance["monthly"]), 120)

    def test_4_outdated_and_edited_values(self):
        state = self.call(self.api.calculate, "ap1", {}, [], 300)["state"]["project"]
        self.assertFalse(state["indicators"]["ap1"]["stale"])
        self.assertTrue(state["indicators"]["ap2"]["stale"])      # same portfolio changed
        raw = {k: f["value"] for k, f in self.fields("ap1").items()}
        raw["cn_with"] = "70"
        answer = self.call(self.api.calculate, "ap1", raw, ["cn_with"], 300)
        self.assertGreater(answer["state"]["project"]["indicators"]["ap1"]["value"],
                           state["indicators"]["ap1"]["value"])
        self.assertEqual(self.fields("ap1")["cn_with"]["origin"], "edited")
        value = self.call(self.api.field_value, "ap1", "cn_with", raw)
        self.assertNotEqual(float(value), 70)
        self.call(self.api.calculate, "ap1", {}, [], 579)

    def test_4b_limited_portfolio_keeps_its_pixels(self):
        """249 ha are limited to 133 ha (16 pixels); recalculating keeps the 16."""
        for area in (100, 249, 133, 133):
            self.call(self.api.calculate, "cr_runoff", {}, [], area)
        preview = self.call(self.api.portfolio, "conservation", None)
        self.assertEqual((preview["area"], preview["pixels"]), (133, 16))
        self.call(self.api.calculate, "cr_runoff", {}, [], 100)
        self.assertEqual(self.call(self.api.portfolio, "conservation", 133)["pixels"], 16)
        self.call(self.api.calculate, "cr_runoff", {}, [], 133)
        self.assertEqual(self.call(self.api.portfolio, "conservation", None)["pixels"], 16)

    def test_5_typed_activity(self):
        raw = {"flow_reduced_ls": "10", "duration_days": "365"}
        answer = self.call(self.api.calculate, "wcn1", raw, [], None)
        self.assertAlmostEqual(answer["state"]["project"]["indicators"]["wcn1"]["value"], 315360)
        self.assertEqual(self.fields("wcn1")["duration_days"]["value"], "365")
        self.assertFalse(self.api.calculate("wcn1", {**raw, "duration_days": "x"}, [], None)["ok"])

    def test_5b_estimation_method(self):
        """WASH: the chosen method is saved and only its fields are needed."""
        raw = {"method": "rainwater", "storage_capacity_m3": "10", "fills_per_year": "3"}
        answer = self.call(self.api.calculate, "wash_provided", raw, [], None)
        self.assertAlmostEqual(answer["state"]["project"]["indicators"]["wash_provided"]["value"], 30)
        self.assertEqual(self.fields("wash_provided")["method"]["value"], "rainwater")
        # The assistant sees the fields of the chosen method and no other
        host = self.api._assistant.host
        names = [i["name"] for i in host.indicator("wash_provided")["inputs"]]
        self.assertIn("Storage capacity of the system", names)
        self.assertNotIn("Number of beneficiaries", names)

    def test_6_report_and_project_info(self):
        info = {"name": "Chishui River Basin", "company": "TNC <Asia>", "year": "2026"}
        self.call(self.api.update_info, info)
        options = {"include": {k: True for k in INDICATORS}, "metrics": True,
                   "metric": [True] * 4, "endowment": "150", "own_total": False, "total": "",
                   "bio": True, "carbon": True}
        from app.core.report import location
        def offline(*_):
            raise OSError("no internet")
        download, location._download = location._download, offline  # no internet: the shaded relief
        try:
            path = Path(self.call(self.api.report, options, "html"))
        finally:
            location._download = download
        html = path.read_text(encoding="utf-8")
        self.assertIn("Basin.png", html)
        self.assertNotIn("Not calculated", html)                  # only indicators with a result
        for text in ("126549.63", "TNC &lt;Asia&gt;", "Accounting year: 2026", "6846.16"):
            self.assertIn(text, html)
        self.assertEqual(self.opened[-1], str(path))
        self.assertEqual(self.call(self.api.state)["project"]["report"], options)
        self.assertIn("Volumetric Water Benefit Accounting", html)
        self.assertNotIn("Water Quality Benefit", html)                 # no water quality benefits yet
        # Both frameworks: the volumetric sections and the water quality benefits chosen
        self.call(self.api.wqb_save, {"activity": "wetland", "pollutant": "nutrients", "indicator": "reduced", "method": "D4",
                                      "variant": "d4_load", "inputs": {"q_a": "50000", "c_a": "2", "q_b": "40000", "c_b": "0.5"}})
        both = {**options, "metrics": False, "bio": False, "carbon": False, "wqb": {"wqb1": True}}
        download, location._download = location._download, offline
        try:
            html = Path(self.call(self.api.report, both, "html")).read_text(encoding="utf-8")
        finally:
            location._download = download
        for text in ("Water Benefit Accounting", "126549.63", "Water Quality Benefit", "Wetland creation or restoration", "80.00"):
            self.assertIn(text, html)
        self.call(self.api.wqb_delete, "wqb1")
        self.call(self.api.report, options, "html")                     # as before, for the PDF below
        if find_edge():
            pdf = Path(self.call(self.api.report, options, "pdf"))
            self.assertGreater(pdf.stat().st_size, 200_000)       # with the images
        target = self.folder / "table.csv"
        self.api._ask_save = lambda folder, name: str(target)
        self.call(self.api.export_csv)
        with open(target, encoding="utf-8-sig", newline="") as stream:
            self.assertEqual(len(list(csv.reader(stream))), 21)

    def test_7_assistant_reads(self):
        host = self.api._assistant.host
        context = host.context("agricultural")
        self.assertIn("ap1 | Agricultural practices | Reduced runoff", context)
        self.assertIn("126,550", context)
        results = Project.open(self.folder).results
        self.assertIn(f"{results['ap2'] + results['cr_soil_water']:,.0f} m³/yr", context)
        self.assertIn("method", host.indicator("cr_seasonal"))
        self.assertIn("calculated", host.analysis())
        self.assertFalse(hasattr(host, "calculate_for_assistant"))   # the chat never calculates

    def test_8_errors_are_messages(self):
        for answer in (self.api.open_project(self._tmp.name), self.api.layer("../x"),
                       self.api.portfolio("other", 10)):
            self.assertFalse(answer["ok"])
            self.assertTrue(answer["error"])
        self.assertEqual(self.api._project.folder, self.folder)

    def test_9_vectors(self):
        rivers = read_shapes(self.folder / "01-Basins" / "Rivers.shp")
        self.assertTrue(rivers)
        self.assertEqual(read_shapes(self.folder / "01-Basins" / "Rivers.shp", (0, 0, 1, 1)), [])
        self.assertTrue(maps.project_vectors(self.folder)["outlet"])



class ConversationPerProject(unittest.TestCase):
    """The conversation lasts while the same project is open and starts again with another."""

    def test_reset_only_when_the_project_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp) / "first", Path(tmp) / "second"
            for folder in (first, second):
                shutil.copytree(SAMPLE, folder, ignore=shutil.ignore_patterns("project.json"))
            settings = Settings(database_path=str(DATABASE))
            settings.save = lambda: None
            api = Api(settings, FakeModel(), lambda *_: None)
            Interface.call(api.open_project, str(first))
            api._assistant.history.append({"role": "user", "content": "hello"})
            Interface.call(api.open_project, str(first))
            self.assertEqual(len(api._assistant.history), 1)
            Interface.call(api.open_project, str(second))
            self.assertEqual(api._assistant.history, [])


class StartOllama(unittest.TestCase):
    """At the opening, the app launches Ollama if it is not running."""

    class Server:
        def __init__(self, running=False, installed=True):
            self.up, self.installed, self.launched = running, installed, 0

        def running(self):
            return self.up

        def start(self):
            self.launched += 1
            return self.installed

        def models(self):
            if not self.up:
                raise OllamaError("Ollama is not running on this computer")
            return ["qwen3:4b"]

    def status(self, server):
        settings = Settings(model="qwen3:4b")
        settings.save = lambda: None
        api = Api(settings, server, lambda *_: None)
        api._start_assistant()
        return api, api.status()["data"]["assistant"]

    def test_already_running(self):
        server = self.Server(running=True)
        _, assistant = self.status(server)
        self.assertEqual(server.launched, 0)
        self.assertTrue(assistant["ok"])

    def test_launched_then_ready(self):
        server = self.Server()
        api, assistant = self.status(server)
        self.assertEqual(server.launched, 1)
        self.assertTrue(assistant["starting"])
        self.assertFalse(assistant["ok"])
        server.up = True
        assistant = api.status()["data"]["assistant"]
        self.assertTrue(assistant["ok"])
        self.assertNotIn("starting", assistant)

    def test_gives_up(self):
        api, _ = self.status(self.Server())
        api._ollama_launch -= START_WAIT + 1
        assistant = api.status()["data"]["assistant"]
        self.assertNotIn("starting", assistant)
        self.assertIn("did not answer", assistant["message"])

    def test_not_installed(self):
        _, assistant = self.status(self.Server(installed=False))
        self.assertNotIn("starting", assistant)
        self.assertIn("not installed", assistant["message"])

    def test_remote_server_is_not_launched(self):
        self.assertFalse(Ollama("http://10.0.0.5:11434").start())


class WindowSize(unittest.TestCase):
    """The window fits screens with Windows scaling (logical pixels)."""

    def test_fits_the_screen(self):
        from app.web import MIN_WINDOW, WINDOW, window_sizes
        self.assertEqual(window_sizes(None), (WINDOW, MIN_WINDOW))
        self.assertEqual(window_sizes((1920, 1032)), ((1440, 900), (900, 560)))   # 1080p at 100 %
        for area in ((1536, 824), (1280, 688), (1366, 728), (1093, 582)):       # 125 %, 150 %, 1366x768
            (w, h), (mw, mh) = window_sizes(area)
            self.assertTrue(w <= area[0] and h <= area[1] and mw <= w and mh <= h, area)


if __name__ == "__main__":
    unittest.main()
