"""User wiki: pages of config/wiki/*.md turned into blocks the page draws.

The page never inserts HTML: a small Markdown subset becomes a list of blocks
(heading, paragraph, list, table, equation, flow, note) whose text is a list
of spans (text, bold, code, link, math).

Formulas are LaTeX, drawn by KaTeX (static/vendor/katex): $...$ inside a
text, and a ```equation block with one equation per line (align them with &).

Worked examples are not typed by hand: {{name}} in a page is replaced by a
figure computed with the functions of the app (examples()), so the wiki
always matches the code. tests/test_wiki.py checks every page and placeholder.

Links: [text](wiki:page), [text](appendix:activity) -> link of its appendix
(config/report/Info_html.csv), or [text](https://...).
"""
import functools
import re

import numpy as np

from .indicators import INDICATORS
from .paths import BASE, load_json

WIKI_DIR = BASE / "config" / "wiki"
_PLACEHOLDER = re.compile(r"\{\{\s*([\w.]+)\s*\}\}")
_INLINE = re.compile(r"\*\*(.+?)\*\*|`(.+?)`|\[(.+?)\]\((.+?)\)|\$(.+?)\$")


class WikiError(Exception):
    """A page does not exist or uses something the wiki does not know."""


def index() -> list[dict]:
    """[{id, title, group, activity?}] in the order of config/wiki/index.json."""
    return load_json(WIKI_DIR / "index.json")["pages"]


def page(page_id: str) -> dict:
    """{id, title, blocks} of a page."""
    entry = next((p for p in index() if p["id"] == page_id), None)
    if entry is None:
        raise WikiError(f"Unknown wiki page: {page_id}")
    text = (WIKI_DIR / f"{page_id}.md").read_text(encoding="utf-8")
    return {**entry, "blocks": parse(fill(text))}


@functools.cache
def method_card(page_id: str) -> dict:
    """What the "Method" card of a tab shows, taken from its wiki page.

    {"intro": blocks before the first "##" (without the title),
     "flow": the "## Calculation flow" section,
     "equations": the "## Equations" section up to its first "###",
     "options": {"### title": its blocks}}. Each "###" of Equations is one
    estimation method; its title is the label of the option in the tab.
    A page without an Equations section names in index.json ("card") the
    sections that hold its equations.
    """
    entry = next((p for p in index() if p["id"] == page_id), None)
    if entry is None:
        raise WikiError(f"Unknown wiki page: {page_id}")
    sections, name = {"": []}, ""
    for block in page(page_id)["blocks"]:
        if block["type"] == "heading" and block["level"] <= 2:
            name = "".join(s[1] for s in block["text"]) if block["level"] == 2 else ""
            sections.setdefault(name, [])
        else:
            sections[name].append(block)
    names = entry.get("card") or ["Equations"]
    if any(n not in sections for n in names + ["Calculation flow"]):
        raise WikiError(f"The page {page_id} needs the sections Calculation flow and {', '.join(names)}")
    equations, options, option = [], {}, None
    for n in names:
        if len(names) > 1:
            equations.append({"type": "heading", "level": 3, "text": [["text", n]]})
        for block in sections[n]:
            if len(names) == 1 and block["type"] == "heading" and block["level"] == 3:
                option = "".join(s[1] for s in block["text"])
                options[option] = []
            elif option is None:
                equations.append(block)
            else:
                options[option].append(block)
    return {"intro": sections[""], "flow": sections["Calculation flow"],
            "equations": equations, "options": options}


def fill(text: str) -> str:
    """Replace {{name}} by the figures of examples()."""
    figures = examples()

    def value(match):
        name = match.group(1)
        if name not in figures:
            raise WikiError(f"Unknown wiki figure: {name}")
        return figures[name]
    return _PLACEHOLDER.sub(value, text)


# ------------------------------------------------------------------ parsing

def spans(text: str) -> list[list]:
    """Inline Markdown as [["text", s], ["b", s], ["code", s], ["link", s, target], ["math", tex]]."""
    out, last = [], 0
    for m in _INLINE.finditer(text):
        if m.start() > last:
            out.append(["text", text[last:m.start()]])
        if m.group(1) is not None:
            out.append(["b", m.group(1)])
        elif m.group(2) is not None:
            out.append(["code", m.group(2)])
        elif m.group(5) is not None:
            out.append(["math", m.group(5)])
        else:
            out.append(["link", m.group(3), _target(m.group(4))])
        last = m.end()
    if last < len(text):
        out.append(["text", text[last:]])
    return out


def _target(target: str) -> str:
    if target.startswith("appendix:"):
        return appendix_link(target.removeprefix("appendix:"))
    if target.startswith(("wiki:", "https://", "http://")):
        return target
    raise WikiError(f"Unknown link target: {target}")


def appendix_link(activity_indicator: str) -> str:
    """URL of the appendix of an indicator (e.g. "ap1")."""
    from .report import indicator_info
    if activity_indicator not in INDICATORS:
        raise WikiError(f"Unknown indicator for an appendix link: {activity_indicator}")
    return indicator_info()[INDICATORS.index(activity_indicator)]["Link"]


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(text: str) -> list[dict]:
    """Blocks of a page (see the module docstring)."""
    blocks, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):                           # ```equation or ```flow
            kind = line[3:].strip() or "equation"
            body = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            if kind == "flow":                                 # "Title :: text" per step
                steps = []
                for row in filter(str.strip, body):
                    title, _, detail = row.partition("::")
                    steps.append({"title": spans(title.strip()), "text": spans(detail.strip())})
                blocks.append({"type": "flow", "steps": steps})
            elif kind == "equation":
                rows = [r.strip() for r in body if r.strip()]       # one LaTeX equation per line
                single = len(rows) == 1 and "&" not in rows[0]       # & (columns) needs aligned
                tex = rows[0] if single else r"\begin{aligned}" + r" \\[6pt] ".join(rows) + r"\end{aligned}"
                blocks.append({"type": "equation", "tex": tex})
            else:
                raise WikiError(f"Unknown block: {kind}")
        elif line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            blocks.append({"type": "heading", "level": level, "text": spans(line[level:].strip())})
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(_cells(lines[i]))
                i += 1
            header, body = rows[0], [r for r in rows[1:] if not set("".join(r)) <= set("-: ")]
            blocks.append({"type": "table", "header": [spans(c) for c in header],
                           "rows": [[spans(c) for c in r] for r in body]})
        elif line.startswith("> "):
            text_lines = []
            while i < len(lines) and lines[i].startswith(">"):
                text_lines.append(lines[i][1:].strip())
                i += 1
            blocks.append({"type": "note", "text": spans(" ".join(text_lines))})
        elif re.match(r"(- |\d+\. )", line):
            ordered = not line.startswith("- ")
            items = []
            while i < len(lines) and re.match(r"(- |\d+\. )", lines[i]):
                items.append(spans(re.sub(r"^(- |\d+\. )", "", lines[i]).strip()))
                i += 1
            blocks.append({"type": "list", "ordered": ordered, "items": items})
        else:
            text_lines = []
            while i < len(lines) and lines[i].strip() and not re.match(r"(#|\||```|> |- |\d+\. )", lines[i]):
                text_lines.append(lines[i].strip())
                i += 1
            blocks.append({"type": "paragraph", "text": spans(" ".join(text_lines))})
    return blocks


# ----------------------------------------------------------------- examples

def _f(value, digits=0) -> str:
    return f"{value:,.{digits}f}"


@functools.cache
def examples() -> dict[str, str]:
    """Figures of the worked examples, computed with the functions of the app."""
    figures = {}
    for example in (_ap1_example, _ap2_example, _ap3_example, _demand_examples, _wcn5_example,
                    _infrastructure_examples, _wash_examples, _cr_runoff_example,
                    _cr_seasonal_example, _wqb_examples):
        figures.update(example())
    return figures


def _example_rain():
    """Daily series of the examples: two years with three rainy days each."""
    rain_days = {2021: (12.0, 35.0, 60.0), 2022: (8.0, 25.0, 80.0)}
    dates, rain = [], []
    for year, values in rain_days.items():
        days = np.arange(f"{year}-01-01", f"{year + 1}-01-01", dtype="datetime64[D]")
        series = np.zeros(days.size)
        series[[40, 150, 260]] = values
        dates.append(days)
        rain.append(series)
    return rain_days, np.concatenate(dates), np.concatenate(rain)


def _figures(prefix: str, values: dict, digits: dict | None = None) -> dict[str, str]:
    """{prefix.name: formatted value}; digits per name (0 by default)."""
    digits = digits or {}
    return {f"{prefix}.{k}": _f(v, digits.get(k, 0)) for k, v in values.items()}


def _ap1_example() -> dict[str, str]:
    from .indicators.agricultural import ap1_reduced_runoff
    from .indicators.common import annual_runoff_volume
    from .methods import method_a1
    from .parameters.curve_number import (
        AGRICULTURAL_RUNOFF_REDUCTION,
        cn_with_agricultural_practices,
    )

    out = {}
    # Two years with three rainy days each; the other days have no rain
    rain_days, dates, rain = _example_rain()
    area_ha, cn_without, cn_with = 1000.0, 80.0, 77.0
    area_m2 = area_ha * 1e4
    out["ap1.area_ha"] = _f(area_ha)
    out["ap1.cn_without"] = _f(cn_without)
    out["ap1.cn_with"] = _f(cn_with)
    for name, cn in (("without", cn_without), ("with", cn_with)):
        s = 25400 / cn - 254
        out[f"ap1.s_{name}"] = _f(s, 1)
        out[f"ap1.ia_{name}"] = _f(0.2 * s, 1)
    # One day in detail: the 60 mm storm
    for name, cn in (("without", cn_without), ("with", cn_with)):
        out[f"ap1.q60_{name}"] = _f(float(method_a1(np.array([60.0]), cn)[0]), 2)
    # Every rainy day of the example
    for year, values in rain_days.items():
        for n, p in enumerate(values, start=1):
            key = f"ap1.y{year}_{n}"
            out[f"{key}_p"] = _f(p)
            for name, cn in (("without", cn_without), ("with", cn_with)):
                out[f"{key}_q_{name}"] = _f(float(method_a1(np.array([p]), cn)[0]), 2)
        for name, cn in (("without", cn_without), ("with", cn_with)):
            depth = float(method_a1(np.array(values), cn).sum())
            out[f"ap1.y{year}_sum_{name}"] = _f(depth, 2)
    for name, cn in (("without", cn_without), ("with", cn_with)):
        volume = annual_runoff_volume(dates, rain, cn, area_m2)
        out[f"ap1.mean_depth_{name}"] = _f(volume / area_m2 * 1000, 2)
        out[f"ap1.volume_{name}"] = _f(volume)
    out["ap1.result"] = _f(ap1_reduced_runoff(dates, rain, cn_without, cn_with, area_m2))
    # CN with practices from the database: three pixels, the first in the portfolio
    pixels, portfolio = np.array([85.0, 85.0, 78.0]), np.array([1, 0, 0])
    p95 = float(np.quantile(rain[rain > 0], 0.95, method="hazen"))
    q_pixel = float(method_a1(np.array([p95]), pixels[0])[0])
    out["ap1.reduction_pct"] = _f(AGRICULTURAL_RUNOFF_REDUCTION * 100, 1)
    out["ap1.p95"] = _f(p95, 1)
    out["ap1.q95_before"] = _f(q_pixel, 2)
    out["ap1.q95_after"] = _f(q_pixel * (1 - AGRICULTURAL_RUNOFF_REDUCTION), 2)
    out["ap1.cn_mean_before"] = _f(float(np.mean(pixels)), 2)
    out["ap1.cn_mean_after"] = _f(cn_with_agricultural_practices(rain, pixels, portfolio), 2)
    # CN of the reduced pixel: the mean with practices times 3 minus the other two pixels
    out["ap1.cn_pixel_after"] = _f(cn_with_agricultural_practices(rain, pixels, portfolio) * 3 - 85 - 78, 2)
    return out


def _ap2_example() -> dict[str, str]:
    # Case study of Appendix A-14, computed with the right root zone dry weight
    from .indicators.agricultural import ap2_volume_captured
    v = {"co2e_baseline": 1_000_000.0, "co2e_with": 1_241_000.0, "area_ha": 28_086.18,
         "depth": 0.15, "coefficient": 3.0, "recharges": 20, "density": 1500.0}
    area_m2 = v["area_ha"] * 1e4
    carbon = (v["co2e_with"] - v["co2e_baseline"]) * 1000 / 3.67           # kg SOC
    dry_weight = area_m2 * v["depth"] * v["density"]                        # kg
    relative = carbon / dry_weight                                          # kg/kg
    whc = relative * v["coefficient"]                                       # m/m
    storage = whc * v["depth"] * area_m2                                    # m3
    result = ap2_volume_captured(v["co2e_with"], v["co2e_baseline"], v["coefficient"],
                                 v["depth"], v["area_ha"], v["recharges"], v["density"])
    out = _figures("ap2", {**v, "delta_co2e": v["co2e_with"] - v["co2e_baseline"],
                           "area_m2": area_m2, "carbon": carbon, "dry_weight": dry_weight,
                           "storage": storage, "result": result,
                           "appendix_dry_weight": dry_weight * 10},
                   {"area_ha": 2, "depth": 2, "coefficient": 0})
    out["ap2.relative"] = f"{relative:.6f}"
    out["ap2.whc"] = f"{whc:.5f}"
    out["ap2.shortcut"] = _f(v["recharges"] * carbon * v["coefficient"] / v["density"])
    return out


def _ap3_example() -> dict[str, str]:
    from .methods import method_a13
    v = {"runoff": 500_000.0, "iia": 10.0, "tin": 40.0, "na": 1, "nl": 2}
    result = method_a13(v["runoff"], v["iia"], v["tin"], v["na"], v["nl"])
    return _figures("ap3", {**v, "fraction_improved": v["iia"] / v["tin"],
                            "fraction_challenges": v["na"] / v["nl"], "result": result},
                    {"fraction_improved": 2, "fraction_challenges": 2})


def _demand_examples() -> dict[str, str]:
    from .indicators import demand
    out = _figures("wcn1", {"flow": 50.0, "days": 90,
                            "result": demand.wcn1_reduced_withdrawal(50.0, 90)})
    out |= _figures("wcn2", {"without": 120.0, "with": 80.0, "days": 365,
                             "result": demand.wcn2_use_efficiency(120.0, 80.0, 365)})
    out |= _figures("wcn3", {"without": 35.0, "with": 20.0, "days": 365,
                             "result": demand.wcn3_non_revenue_water(35.0, 20.0, 365)})
    withdrawal = demand.wcn2_use_efficiency(200.0, 150.0, 180)
    out |= _figures("wcn4", {"without": 200.0, "with": 150.0, "days": 180, "return": 0.3,
                             "withdrawal": withdrawal,
                             "result": demand.wcn4_irrigation_efficiency(200.0, 150.0, 180, 0.3)},
                    {"return": 1})
    return out


def _wcn5_example() -> dict[str, str]:
    from .indicators import demand
    from .methods import etp_zhang
    rain, basin_ha, forest_ha, affected_ha = 1200.0, 10_000.0, 4_000.0, 500.0
    f_without, f_with = forest_ha / basin_ha, (forest_ha - affected_ha) / basin_ha
    et_without, et_with = etp_zhang(rain, f_without), etp_zhang(rain, f_with)
    return _figures("wcn5", {
        "rain": rain, "basin": basin_ha, "forest": forest_ha, "affected": affected_ha,
        "f_without": f_without, "f_with": f_with,
        "et_forest": etp_zhang(rain, 1.0), "et_grass": etp_zhang(rain, 0.0),
        "et_without": et_without, "et_with": et_with,
        "result": demand.wcn5_land_cover_restoration(et_without, et_with, affected_ha)},
        {"f_without": 2, "f_with": 2, "et_forest": 1, "et_grass": 1,
         "et_without": 1, "et_with": 1})


def _infrastructure_examples() -> dict[str, str]:
    from .indicators import infrastructure as ggi
    out = _figures("ggi1", {"rain": 1200.0, "area": 5.0, "c": 0.9, "rrf": 0.6,
                            "supply": 1.2 * 5 * 1e4 * 0.9,
                            "result": ggi.ggi1_volume_captured(1200.0, 5.0, 0.9, 0.6)},
                   {"c": 1, "rrf": 1})
    out |= _figures("ggi2", {"volume": 200_000.0, "f1": 1.0, "f2": 0.5, "mean": 0.75,
                             "result": ggi.ggi2_volume_treated(200_000.0, [1.0, 0.5])},
                    {"f1": 1, "f2": 1, "mean": 2})
    out |= _figures("ggi3", {"people": 500, "litres": 20.0, "days": 365,
                             "result": ggi.ggi3_volume_provided(500, 20.0, 365)})
    out |= _figures("ggi4", {"without": 150.0, "with": 400.0, "days": 120,
                             "result": ggi.ggi4_habitat_flow(150.0, 400.0, 120)})
    out |= _figures("ggi5", {"area_without": 50.0, "without": 0.2, "times_without": 1,
                             "area": 200.0, "with": 0.5, "times": 3,
                             "v_without": ggi.inundation_volume(50.0, 0.2, 1),
                             "v_with": ggi.inundation_volume(200.0, 0.5, 3),
                             "result": ggi.ggi5_inundation(50.0, 0.2, 1, 200.0, 0.5, 3)},
                    {"without": 1, "with": 1})
    supply = 0.9 * 50 * 1e4 * 0.3
    out |= _figures("ggi7", {"rain": 900.0, "area": 50.0, "c": 0.3, "evaporation": 1200.0,
                             "withdrawal": 1000.0, "capacity": 20_000.0, "times": 3,
                             "supply": supply, "potential": 60_000.0,
                             "captured": min(supply, 60_000.0),
                             "pond_ha": 1.0, "evaporation_m3": 1.2 * 1.0 * 1e4,
                             "result": ggi.ggi7_recharge(
                                 annual_rain_mm=900.0, catchment_area_ha=50.0,
                                 runoff_coefficient=0.3, evaporation_mm=1200.0,
                                 withdrawal_m3=1000.0, storage_capacity_m3=20_000.0,
                                 times_filled=3, water_surface_ha=1.0)},
                    {"c": 1, "result": 1})
    return out


def _wash_examples() -> dict[str, str]:
    from .indicators import wash
    out = _figures("wash_provided", {"people": 1200, "litres": 20.0, "days": 365,
                                     "result": wash.wash_volume_provided(1200, 20.0, 365)})
    volume = 800 * 22 * 365 / 1000
    out |= _figures("wash_treated", {"people": 800, "litres": 22.0, "volume": volume,
                                     "f1": 1.0, "f2": 0.6,
                                     "result": wash.wash_volume_treated(volume, [1.0, 0.6])},
                    {"f1": 1, "f2": 1})
    return out


def _cr_runoff_example() -> dict[str, str]:
    from .indicators.common import annual_runoff_volume
    from .indicators.conservation import cr_avoided_runoff
    _, dates, rain = _example_rain()
    area_m2, cn_without, cn_with = 1000.0 * 1e4, 80.0, 74.0
    return _figures("cr_runoff", {
        "cn_without": cn_without, "cn_with": cn_with, "area_ha": 1000.0,
        "volume_without": annual_runoff_volume(dates, rain, cn_without, area_m2),
        "volume_with": annual_runoff_volume(dates, rain, cn_with, area_m2),
        "result": cr_avoided_runoff(dates, rain, cn_without, cn_with, area_m2)})


def _cr_seasonal_example() -> dict[str, str]:
    from .methods import method_a1, method_a15
    rain = np.array([30.0, 0.0, 60.0, 5.0, 0.0])
    et = np.full(rain.size, 3.0)
    canopy = rain * 0.10
    soil = {"smax": 200.0, "fc": 120.0, "pwp": 50.0, "ks": 100.0}
    out = _figures("cr_seasonal", soil)
    for name, cn in (("without", 80.0), ("with", 74.0)):
        out[f"cr_seasonal.cn_{name}"] = _f(cn)
        q = method_a1(rain - canopy, cn)
        r, sw, aet = method_a15(rain, et, canopy, q, soil["smax"], soil["fc"], soil["pwp"],
                                soil["ks"], spin_up=False)
        for i in range(rain.size):
            key = f"cr_seasonal.d{i + 1}"
            out[f"{key}_p"] = _f(rain[i])
            out[f"{key}_cs"] = _f(canopy[i], 1)
            out[f"{key}_q_{name}"] = _f(float(q[i]), 2)
            out[f"{key}_i_{name}"] = _f(float(rain[i] - canopy[i] - q[i]), 2)
            out[f"{key}_et_{name}"] = _f(float(aet[i]), 2)
            out[f"{key}_sw_{name}"] = _f(float(sw[i]), 1)
            out[f"{key}_r_{name}"] = _f(float(r[i]), 2)
        out[f"cr_seasonal.r_total_{name}"] = _f(float(r.sum()), 2)
    out["cr_seasonal.drain"] = _f(100 * (1 - np.exp(-soil["ks"] / (soil["smax"] - soil["fc"]))), 0)
    return out


# Water quality (WQBA): the examples of Appendix D of the guide, in SI units
WQB_EXAMPLES = {
    "d1_ual": ("native_vegetation", "sediment", "reduced", "D1", "d1_ual",
               {"area_ha": 32.4, "ual_a": 820, "ual_b": 200}),
    "d1_factor": ("cover_crops", "nutrients", "reduced", "D1", "d1_factor",
                  {"area_ha": 100, "ual": 12, "reduction_pct": 35}),
    "d2": ("stormwater_undefined", "metals", "reduced", "D2", "d2_simple",
           {"emc": 0.015, "area_ha": 40.5, "precipitation_mm": 1016, "runoff_fraction": 0.9, "soil_group": "C",
            "impervious_a": 20, "turf_a": 60, "open_a": 15, "forest_a": 5,
            "impervious_b": 10, "turf_b": 30, "open_b": 50, "forest_b": 10}),
    "d3": ("agroforestry", "sediment", "reduced", "D3", "d3_usle",
           {"area_ha": 25, "r_factor": 5000, "k_factor": 0.03, "ls_factor": 2,
            "cover_a": 0.003, "p_a": 1, "cover_b": 0.001, "p_b": 0.45}),
    "d3_p": ("agroforestry", "nutrients", "reduced", "D3", "d3_usle",
             {"area_ha": 25, "r_factor": 5000, "k_factor": 0.03, "ls_factor": 2,
              "cover_a": 0.003, "p_a": 1, "cover_b": 0.001, "p_b": 0.45, "potency": 0.0011}),
    "d4_load": ("wetland", "nutrients", "reduced", "D4", "d4_load",
                {"q_a": 50000, "c_a": 2, "q_b": 40000, "c_b": 0.5}),
    "d4_percent": ("wastewater_treatment", "bacteria", "concentration", "D4", "d4_percent",
                   {"c_a": 2500, "c_b": 50}),
    "d5_percent": ("stormwater_defined", "temperature", "temperature", "D5", "d5_percent_before",
                   {"c_a": 25, "c_b": 21, "statistic": "peak"}),
    "d5_control": ("wetland", "nutrients", "reduced", "D5", "d5_load_control",
                   {"q_control": 200000, "area_control_ha": 100, "c_control": 2,
                    "q_project": 150000, "area_project_ha": 120, "c_project": 1.2}),
    "d6": ("land_conservation", "sediment", "avoided", "D6", "d6_ual",
           {"model": "SWAT", "area_ha": 404.7, "ual_a": 4035, "ual_b": 0}),
    "d7": ("buffers", "nutrients", "reduced", "D7", "d7_regional",
           {"tool": "Clean Water Roadmap", "load_a": 64, "reduction_pct": 73}),
}


def _wqb_examples() -> dict[str, str]:
    from . import wqb
    out = {}
    for name, (activity, pollutant, indicator, method, variant, inputs) in WQB_EXAMPLES.items():
        r = wqb.calculate({"activity": activity, "pollutant": pollutant, "indicator": indicator,
                           "method": method, "variant": variant, "inputs": {k: str(v) for k, v in inputs.items()}})
        for key, value in inputs.items():
            if not isinstance(value, str):
                out[f"wqb.{name}.{key}"] = f"{value:,g}"
        exact = abs(r["value"]) >= 100 or r["value"] == round(r["value"])
        out[f"wqb.{name}.result"] = _f(r["value"], 0 if exact else 2)
    # Intermediate values, with the same functions
    v = WQB_EXAMPLES["d2"][5]
    rv = {c: wqb.runoff_coefficient("C", v[f"impervious_{c}"], v[f"turf_{c}"], v[f"open_{c}"], v[f"forest_{c}"])
          for c in "ab"}
    common = wqb.SIMPLE_FACTOR["mass"] * v["emc"] * v["area_ha"] * v["precipitation_mm"] * v["runoff_fraction"]
    out |= {"wqb.d2.rv_a": _f(rv["a"], 4), "wqb.d2.rv_b": _f(rv["b"], 4),
            "wqb.d2.l_a": _f(common * rv["a"], 3), "wqb.d2.l_b": _f(common * rv["b"], 3)}
    v = WQB_EXAMPLES["d3"][5]
    soil = {c: v["r_factor"] * v["k_factor"] * v["ls_factor"] * v[f"cover_{c}"] * v[f"p_{c}"] for c in "ab"}
    out |= {"wqb.d3.soil_a": _f(soil["a"], 3), "wqb.d3.soil_b": _f(soil["b"], 3)}
    v = WQB_EXAMPLES["d5_control"][5]
    out |= {"wqb.d5_control.control_per_ha": _f(v["q_control"] / v["area_control_ha"], 0),
            "wqb.d5_control.project_per_ha": _f(v["q_project"] / v["area_project_ha"], 0)}
    return out
