"""User wiki (config/wiki): pages, links and worked examples."""
import unittest

import app  # noqa: F401  (Library\bin on PATH before numpy)
from app.core import wiki
from app.core.catalog import load_activities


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


if __name__ == "__main__":
    unittest.main()
