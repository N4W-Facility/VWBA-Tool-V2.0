"""User wiki (config/wiki): pages, links, worked examples and formulas.

Rendering opens every page in Edge without a window (tests/web_bridge.py) and is
skipped if Edge is not installed.
"""
import re
import subprocess
import tempfile
import unittest

import app  # noqa: F401  (Library\bin on PATH before numpy)
from app.core import wiki
from app.core.catalog import load_activities
from app.core.report.pdf import find_edge


def _links(blocks):
    """Targets of every link of a page."""
    def walk(value):
        if isinstance(value, list):
            if len(value) == 3 and value[0] == "link":
                yield value[2]
            else:
                for item in value:
                    yield from walk(item)
        elif isinstance(value, dict):
            for item in value.values():
                yield from walk(item)
    return list(walk(blocks))


def _number(text: str) -> float:
    return float(text.replace(",", ""))


class Wiki(unittest.TestCase):
    def test_pages_parse_and_link(self):
        pages = wiki.index()
        ids = {p["id"] for p in pages}
        self.assertEqual(len(ids), len(pages))
        files = {f.stem for f in wiki.WIKI_DIR.glob("*.md")}
        self.assertEqual(files, ids)                          # every page is listed, and only those
        activities = load_activities()
        for entry in pages:
            with self.subTest(page=entry["id"]):
                page = wiki.page(entry["id"])                 # unknown figures or blocks raise
                self.assertEqual(page["blocks"][0]["type"], "heading")
                if "activity" in entry:
                    self.assertIn(entry["activity"], activities)
                for target in _links(page["blocks"]):
                    if target.startswith("wiki:"):
                        self.assertIn(target[5:], ids)
                    else:
                        self.assertTrue(target.startswith(("https://", "http://")), target)

    def test_method_cards(self):
        """Every tab shows intro, equations and steps of its page; each option has its equations."""
        activities = load_activities()
        for entry in wiki.index():
            if not entry.get("activity"):
                continue
            with self.subTest(page=entry["id"]):
                card = wiki.method_card(entry["id"])
                self.assertTrue(card["intro"])
                self.assertEqual([b["type"] for b in card["flow"]], ["flow"])
                labels = [o["label"] for f in activities[entry["activity"]].inputs
                          if f.type == "choice" for o in f.options]
                self.assertEqual(sorted(card["options"]), sorted(labels))
                shown = [card["equations"] + card["options"][label] for label in labels] or [card["equations"]]
                for blocks in shown:                     # an equation whatever the option
                    self.assertIn("equation", [b["type"] for b in blocks])

    def test_water_quality_method_cards(self):
        """Each WQBA method has its page; each form of the method finds its equations there."""
        from app.core import wqb
        methods = wqb.catalog()["methods"]
        pages = {p["method"]: p["id"] for p in wiki.index() if "method" in p}
        self.assertEqual(sorted(pages), sorted(methods))
        for method, page_id in pages.items():
            with self.subTest(page=page_id):
                card = wiki.method_card(page_id)
                self.assertTrue(card["intro"])
                self.assertEqual([b["type"] for b in card["flow"]], ["flow"])
                variants = [wqb.catalog()["variants"][v] for v in methods[method]["variants"]]
                self.assertEqual(sorted(card["options"]), sorted(v["wiki"] for v in variants if v.get("wiki")))
                for v in variants:
                    shown = card["equations"] + card["options"].get(v.get("wiki"), [])
                    self.assertIn("equation", [b["type"] for b in shown], v["label"])

    def test_water_quality_examples(self):
        """The worked examples of the WQBA pages are those of the guide (see tests/test_wqb.py)."""
        f = wiki.examples()
        self.assertEqual(f["wqb.d1_ual.result"], "20,088")
        self.assertEqual(f["wqb.d2.rv_a"], "0.3435")
        self.assertEqual(f["wqb.d4_percent.result"], "98")
        self.assertEqual(f["wqb.d5_percent.result"], "16")
        self.assertEqual(f["wqb.d7.result"], "46.72")
        self.assertAlmostEqual(_number(f["wqb.d6.result"]) / 907.18474, 1800, delta=2)   # short tons

    def test_unknown_things_are_rejected(self):
        with self.assertRaises(wiki.WikiError):
            wiki.fill("{{no.such.figure}}")
        with self.assertRaises(wiki.WikiError):
            wiki.spans("[x](ftp://example)")
        with self.assertRaises(wiki.WikiError):
            wiki.page("no-such-page")

    def test_markdown_blocks(self):
        blocks = wiki.parse("# T\n\nText **b** `c` [w](wiki:ap1)\n\n- one\n- two\n\n"
                            "| A | B |\n|---|---|\n| 1 | 2 |\n\n```flow\nStep :: what\n```\n\n"
                            "```equation\nQ = P\n```\n\n> note")
        self.assertEqual([b["type"] for b in blocks],
                         ["heading", "paragraph", "list", "table", "flow", "equation", "note"])
        self.assertEqual(blocks[1]["text"], [["text", "Text "], ["b", "b"], ["text", " "], ["code", "c"],
                                             ["text", " "], ["link", "w", "wiki:ap1"]])
        self.assertEqual(blocks[3]["rows"], [[[["text", "1"]], [["text", "2"]]]])   # separator row dropped
        self.assertEqual(blocks[5]["tex"], "Q = P")
        self.assertEqual(wiki.spans(r"with $S = \frac{a}{b}$."),
                         [["text", "with "], ["math", r"S = \frac{a}{b}"], ["text", "."]])
        two = wiki.parse("```equation\nS &= 1\nQ &= 2\n```")[0]["tex"]   # several lines: aligned
        self.assertEqual(two, r"\begin{aligned}S &= 1 \\[6pt] Q &= 2\end{aligned}")

    def test_ap1_example_by_hand(self):
        f = wiki.examples()
        # S = 25400 / 80 - 254 = 63.5 mm; Q(60) = (60 - 12.7)^2 / (60 + 50.8)
        self.assertEqual(f["ap1.s_without"], "63.5")
        self.assertAlmostEqual(_number(f["ap1.q60_without"]), (60 - 12.7) ** 2 / (60 + 50.8), places=2)
        self.assertEqual(f["ap1.y2021_1_q_without"], "0.00")          # 12 mm < 0.2 S
        depth = (_number(f["ap1.y2021_sum_without"]) + _number(f["ap1.y2022_sum_without"])) / 2
        self.assertAlmostEqual(depth, _number(f["ap1.mean_depth_without"]), places=2)
        # depths are shown with 2 decimals: 0.005 mm over 1,000 ha is 50 m3
        self.assertAlmostEqual(_number(f["ap1.volume_without"]), depth / 1000 * 1000 * 1e4, delta=60)
        self.assertAlmostEqual(_number(f["ap1.result"]),
                               _number(f["ap1.volume_without"]) - _number(f["ap1.volume_with"]), delta=1)
        self.assertLess(_number(f["ap1.cn_pixel_after"]), 85)

    def test_formulas_are_latex(self):
        """No formula left in plain text: symbols are LaTeX commands (\\times, -, ^2...)."""
        plain = re.compile("[×−·²³ΣΔ≤≥⁺→]")
        for entry in wiki.index():
            for block in wiki.page(entry["id"])["blocks"]:
                texts = [block["tex"]] if block["type"] == "equation" else []
                texts += [s[1] for s in _spans(block) if s[0] == "math"]
                for tex in texts:
                    with self.subTest(page=entry["id"], tex=tex[:60]):
                        self.assertIsNone(plain.search(tex))


def _spans(value):
    """Every span of a block."""
    if isinstance(value, list):
        if value and isinstance(value[0], str):
            yield value
        else:
            for item in value:
                yield from _spans(item)
    elif isinstance(value, dict):
        for item in value.values():
            yield from _spans(item)


# Opens every page of the wiki and measures it; posts [{id, katex, errors, squashed, overlaps}].
_RENDER = r"""
(async () => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  while (!C?.wiki) await sleep(100);
  const out = [];
  for (const p of C.wiki) {
    document.querySelector(".wiki-body")?.setAttribute("data-old", "");
    openWiki(p.id);
    let body = null;
    for (let i = 0; i < 200 && !body; i++) { await sleep(50); body = document.querySelector(".wiki-body:not([data-old])"); }
    if (!body) { out.push({ id: p.id, missing: true }); continue; }
    await document.fonts.ready;
    const boxes = [...body.children].map(e => e.getBoundingClientRect());
    out.push({ id: p.id, katex: body.querySelectorAll(".katex").length,
      errors: [...body.querySelectorAll(".katex-error")].map(e => e.title || e.textContent),
      squashed: [...body.querySelectorAll(".wiki-equation")].filter(e =>
        e.querySelector(".katex").getBoundingClientRect().height > e.getBoundingClientRect().height + .5).length,
      overlaps: boxes.slice(1).filter((b, i) => boxes[i].bottom > b.top + .5).length });
  }
  fetch("/result", { method: "POST", body: JSON.stringify(out) });
})();
"""


@unittest.skipUnless(find_edge(), "Microsoft Edge not available")
class Rendering(unittest.TestCase):
    """Every page drawn as in the app: formulas without errors, nothing on top of anything."""

    def test_every_page(self):
        from app.core.settings import Settings
        from app.web.api import Api
        from tests.web_bridge import serve
        settings = Settings()
        settings.save = lambda: None                     # never touch the real settings
        server, url = serve(Api(settings), _RENDER)
        with tempfile.TemporaryDirectory() as profile:   # own profile: never the user's Edge
            edge = subprocess.Popen([str(find_edge()), "--headless", "--disable-gpu", f"--user-data-dir={profile}",
                                     "--window-size=1400,900", url])
            try:
                self.assertTrue(server.done.wait(180), "the page did not answer")
            finally:
                edge.kill()
                edge.wait()
                server.shutdown()
        pages = server.result
        self.assertEqual(len(pages), len(wiki.index()))
        for page in pages:
            with self.subTest(page=page["id"]):
                self.assertNotIn("missing", page)
                self.assertEqual(page["errors"], [])
                self.assertEqual(page["squashed"], 0)
                self.assertEqual(page["overlaps"], 0)


if __name__ == "__main__":
    unittest.main()
