"""The interface at several window sizes, drawn by Edge without a window (docs/interfaz.md).

Opens a copy of the sample project with the indicators calculated and checks, at a large,
a medium and a small window: no screen scrolls sideways, the wiki page uses all the width
next to its index, the text of the charts keeps its size, and the font follows the window.
"""
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from app.core.paths import BASE
from app.core.report.pdf import find_edge

SAMPLE = BASE.parent / "Project_Dummy"
DATABASE = BASE.parent / "datos" / "DATABASE"
SIZES = ((2560, 1400), (1440, 860), (900, 560))

_MEASURE = r"""
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const settle = async () => { await sleep(400); for (let i = 0; i < 100 && document.querySelector(".loading"); i++) await sleep(100); await sleep(300); };
  while (typeof C === "undefined" || !C?.blocks) await sleep(100);
  const out = { width: innerWidth, views: {} };
  for (const [name, show] of [["basin", () => go("basin")], ["cr_seasonal", () => openTab("cr_seasonal")],
                              ["ggi7", () => openTab("ggi7")], ["summary", () => go("summary")], ["wiki", () => openWiki("cr_seasonal")]]) {
    show(); await settle();
    const main = document.querySelector("#main"), v = { sideways: main.scrollWidth - main.clientWidth };
    v.body = parseFloat(getComputedStyle(document.body).fontSize);
    const texts = [...main.querySelectorAll(".chart svg text")].map(t => parseFloat(getComputedStyle(t).fontSize) * t.getScreenCTM().a);
    if (texts.length) v.chartText = [Math.min(...texts), Math.max(...texts)];
    const page = main.querySelector(".wiki-page"), wiki = main.querySelector(".split.wiki");
    if (page) v.wiki = [page.getBoundingClientRect().width,
                        wiki.getBoundingClientRect().width - main.querySelector(".wiki-index").getBoundingClientRect().width - parseFloat(getComputedStyle(wiki).columnGap)];
    if (page) v.wikiSideways = page.scrollWidth - page.clientWidth;
    const card = main.querySelector(".method-card");
    if (card) {   // Method card: equations of the wiki; with a selector, they follow the option
      const eq = () => card.querySelector(".method-equations").textContent;
      v.method = { katex: card.querySelectorAll(".katex").length, errors: card.querySelectorAll(".katex-error").length,
                   steps: card.querySelectorAll(".method-steps .wiki-flow li").length };
      const select = main.querySelector("select[name]");
      if (select && select.options.length > 1) {
        const before = eq();
        select.value = select.options[1].value; select.dispatchEvent(new Event("change"));
        v.method.followsOption = eq() !== before && card.querySelectorAll(".katex").length > 0;
      }
    }
    out.views[name] = v;
  }
  fetch("/result", { method: "POST", body: JSON.stringify(out) });
})();
"""


@unittest.skipUnless(find_edge() and (SAMPLE / "Project.mat").is_file() and DATABASE.is_dir(),
                     "Microsoft Edge, sample project or database not available")
class WindowSizes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from app.core.settings import Settings
        from app.web.api import Api
        cls._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        folder = Path(cls._tmp.name) / "project"
        shutil.copytree(SAMPLE, folder, ignore=shutil.ignore_patterns("project.json"))
        settings = Settings(database_path=str(DATABASE))
        settings.save = lambda: None                     # never touch the real settings
        cls.api = Api(settings, None, lambda *_: None)
        assert cls.api.open_project(str(folder))["ok"]
        assert cls.api.calculate("cr_seasonal", {}, [], 235)["ok"]
        cls.results = {size: cls.measure(*size) for size in SIZES}

    @classmethod
    def tearDownClass(cls):
        cls._tmp.cleanup()

    @classmethod
    def measure(cls, width, height):
        from tests.web_bridge import serve
        server, url = serve(cls.api, _MEASURE)
        with tempfile.TemporaryDirectory() as profile:   # own profile: never the user's Edge
            edge = subprocess.Popen([str(find_edge()), "--headless", "--disable-gpu",
                                     f"--user-data-dir={profile}", f"--window-size={width},{height}", url])
            try:
                assert server.done.wait(180), "the page did not answer"
            finally:
                edge.kill()
                edge.wait()
                server.shutdown()
        return server.result

    def test_nothing_scrolls_sideways(self):
        for size, result in self.results.items():
            for name, view in result["views"].items():
                with self.subTest(size=size, view=name):
                    self.assertLessEqual(view["sideways"], 1, json.dumps(view))
                    self.assertLessEqual(view.get("wikiSideways", 0), 1)

    def test_method_card(self):
        """The Method card draws the equations and steps of the wiki, and follows the selector."""
        for size, result in self.results.items():
            for view in ("cr_seasonal", "ggi7"):
                with self.subTest(size=size, view=view):
                    card = result["views"][view]["method"]
                    self.assertGreater(card["katex"], 0)
                    self.assertEqual(card["errors"], 0)
                    self.assertGreater(card["steps"], 0)
            self.assertTrue(result["views"]["ggi7"]["method"]["followsOption"])

    def test_wiki_uses_the_width(self):
        for size, result in self.results.items():
            with self.subTest(size=size):
                page, available = result["views"]["wiki"]["wiki"]
                self.assertGreater(page, available - 2)

    def test_chart_text_keeps_its_size(self):
        sizes = [v for r in self.results.values() for v in r["views"]["cr_seasonal"]["chartText"]]
        self.assertGreaterEqual(min(sizes), 10.5)
        self.assertLessEqual(max(sizes), 13.5)

    def test_font_follows_the_window(self):
        body = {size: r["views"]["basin"]["body"] for size, r in self.results.items()}
        self.assertEqual(body[(900, 560)], 14)
        self.assertEqual(body[(1440, 860)], 14)
        self.assertEqual(body[(2560, 1400)], 16)


if __name__ == "__main__":
    unittest.main()
