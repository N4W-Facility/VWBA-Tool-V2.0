"""Water quality benefits (WQBA): methods D-1 to D-7 of the WRI guide (2025).

The user enters every value; nothing comes from the database or the basin.
config/wqba.json holds Tables C-1 and C-2 (which pollutants, indicators and
methods apply to each activity), the forms of each method and their fields.
Here: the choices allowed, the form of a choice, its checks and its formula.

Units (SI): areas in ha, flows in m³/yr, concentrations in mg/L (bacteria in
cfu/100 mL, temperature in °C). Loads in kg/yr (bacteria in cfu/yr);
concentration and temperature reductions in %.
"""
import math
from functools import lru_cache

from .paths import BASE, load_json

CATALOG_FILE = BASE / "config" / "wqba.json"

FRAMEWORKS = ("vwba", "wqba")
LOAD_INDICATORS = ("reduced", "avoided")

# Runoff coefficients of Table D2.1 (VDEQ 2024): forest, mixed open space, managed turf
RUNOFF_COEFFICIENTS = {"A": (0.02, 0.08, 0.15), "B": (0.03, 0.11, 0.20),
                       "C": (0.04, 0.13, 0.22), "D": (0.05, 0.15, 0.25)}
RV_IMPERVIOUS = 0.95

# Load from (flow m³) × (concentration): mg/L -> kg is 1e-3; cfu/100 mL -> cfu is 1e4
LOAD_FACTOR = {"mass": 1e-3, "bacteria": 1e4}
# Simple Method, (ha × mm) of runoff × concentration: mg/L -> kg is 0.01; cfu/100 mL -> cfu is 1e5
SIMPLE_FACTOR = {"mass": 0.01, "bacteria": 1e5}
COVER_TOLERANCE = 0.5          # % of difference allowed from 100 in a land cover composition


class WqbError(ValueError):
    """A choice or a value the user must correct (the message says how)."""


@lru_cache(maxsize=1)
def catalog() -> dict:
    return load_json(CATALOG_FILE)


# ------------------------------------------------------------------ choices

def methods_for(activity: str, pollutant: str, indicator: str) -> list[str]:
    """Methods of Tables C-1 and C-2 that fit the three choices, in the guide order."""
    c = catalog()
    a = c["activities"].get(activity)
    if a is None or pollutant not in a["pollutants"] or indicator not in a["indicators"]:
        return []
    if (pollutant == "temperature") != (indicator == "temperature"):
        return []
    return [m for m in a["methods"]
            if pollutant in c["methods"][m]["pollutants"]
            and any(indicator in c["variants"][v]["indicators"] for v in c["methods"][m]["variants"])]


def variants_for(method: str, indicator: str) -> list[str]:
    c = catalog()
    return [v for v in c["methods"][method]["variants"] if indicator in c["variants"][v]["indicators"]]


def indicators_for(activity: str, pollutant: str) -> list[str]:
    """Indicators of the activity for which at least one method fits the pollutant."""
    a = catalog()["activities"].get(activity)
    if a is None:
        return []
    return [i for i in a["indicators"] if methods_for(activity, pollutant, i)]


def result_unit(pollutant: str, indicator: str) -> str:
    if indicator not in LOAD_INDICATORS:
        return "%"
    return "cfu/yr" if pollutant == "bacteria" else "kg/yr"


def _units(pollutant: str) -> dict:
    bacteria = pollutant == "bacteria"
    return {"conc": "°C" if pollutant == "temperature" else "cfu/100 mL" if bacteria else "mg/L",
            "load": "cfu/yr" if bacteria else "kg/yr",
            "area_load": "cfu/ha/yr" if bacteria else "kg/ha/yr",
            "q": "Temperature" if pollutant == "temperature" else "Concentration"}


def _pair(variant: dict, indicator: str) -> dict:
    """Words of the two conditions ({a}, {b} in the labels of the fields)."""
    pair = catalog()["pairs"].get(variant.get("pair", ""), ["", ""])
    if isinstance(pair, dict):
        pair = pair[indicator]
    return dict(zip(("a", "b"), pair))


def _fill(text: str, words: dict) -> str:
    for key, value in words.items():
        text = text.replace("{" + key + "}", value)
    return "\n".join(" ".join(line.split()) for line in text.split("\n"))


def check_choice(activity: str, pollutant: str, indicator: str, method: str, variant: str) -> None:
    c = catalog()
    if activity not in c["activities"]:
        raise WqbError("Choose an activity")
    if pollutant not in c["activities"][activity]["pollutants"]:
        raise WqbError("The WQBA guide does not give that pollutant for the activity")
    if indicator not in indicators_for(activity, pollutant):
        raise WqbError("The WQBA guide does not give that indicator for the activity and pollutant")
    if method not in methods_for(activity, pollutant, indicator):
        raise WqbError("The WQBA guide does not use that method for these choices")
    if variant not in variants_for(method, indicator):
        raise WqbError("Choose how the method is applied")


def form(activity: str, pollutant: str, indicator: str, method: str, variant: str) -> dict:
    """Fields of a variant, label and unit already written for the choices.

    The equations are in the wiki page of the method (config/wiki/wqb_d*.md), under
    the "###" heading named by "wiki" in the variant: the editor shows them from there.
    """
    check_choice(activity, pollutant, indicator, method, variant)
    c, spec = catalog(), catalog()["variants"][variant]
    words = {**_units(pollutant), **_pair(spec, indicator)}
    fields = []
    for key in spec["fields"]:
        f = c["fields"][key]
        only = f.get("only", {}).get("pollutant")
        if only and pollutant not in only:
            continue
        fields.append({"key": key, "label": _fill(f["label"], words), "unit": _fill(f.get("unit", ""), words),
                       "type": f.get("type", "number"), "min": f.get("min"), "max": f.get("max"),
                       "min_exclusive": bool(f.get("min_exclusive")), "optional": bool(f.get("optional")),
                       "default": f.get("default", ""), "options": f.get("options", []),
                       "hint": f.get("hint", "")})
    return {"variant": variant, "label": spec["label"], "wiki": spec.get("wiki"),
            "fields": fields, "unit": result_unit(pollutant, indicator)}


# ------------------------------------------------------------------ values

def parse(fields: list, raw: dict) -> dict:
    """Values of a form as numbers (text and choices as they are). Raises WqbError."""
    values = {}
    for f in fields:
        text = str(raw.get(f["key"], "")).strip()
        if f["type"] == "choice":
            allowed = [o["value"] for o in f["options"]]
            text = text or f["default"]
            if text not in allowed:
                raise WqbError(f"{f['label']}: choose one of the options")
            values[f["key"]] = text
            continue
        if f["type"] == "text":
            if not text and not f["optional"]:
                raise WqbError(f"Write {f['label'].lower()}")
            values[f["key"]] = text
            continue
        if not text:
            if f["optional"]:
                values[f["key"]] = None
                continue
            raise WqbError(f"Enter {f['label']}")
        try:
            number = float(text.replace(",", ""))
        except ValueError as exc:
            raise WqbError(f"{f['label']} must be a number") from exc
        if not math.isfinite(number):
            raise WqbError(f"{f['label']} must be a number")
        low, high = f["min"], f["max"]
        if low is not None and (number <= low if f["min_exclusive"] else number < low):
            raise WqbError(f"{f['label']} must be {'greater than' if f['min_exclusive'] else 'at least'} {low:g}")
        if high is not None and number > high:
            raise WqbError(f"{f['label']} must be at most {high:g}")
        values[f["key"]] = number
    return values


# ------------------------------------------------------------------ formulas

def ual_factor(v, kind):
    """D-1: WQB = UAL × area × % reduction."""
    return v["ual"] * v["area_ha"] * v["reduction_pct"] / 100


def ual_difference(v, kind):
    """D-1 (and D-6 with unit area loads): WQB = area × (UAL without − UAL with)."""
    return v["area_ha"] * (v["ual_a"] - v["ual_b"])


def runoff_coefficient(soil_group: str, impervious, turf, open_space, forest) -> float:
    """Composite Rv of the Simple Method (Table D2.1); covers in % of the area."""
    total = impervious + turf + open_space + forest
    if abs(total - 100) > COVER_TOLERANCE:
        raise WqbError(f"The land cover shares must add up to 100 % (they add up to {total:g} %)")
    rv_forest, rv_open, rv_turf = RUNOFF_COEFFICIENTS[soil_group]
    return (RV_IMPERVIOUS * impervious + rv_turf * turf + rv_open * open_space + rv_forest * forest) / 100


def simple(v, kind):
    """D-2: L = C × A × P × Pj × Rv (SI), WQB = L without − L with."""
    rv_a = runoff_coefficient(v["soil_group"], v["impervious_a"], v["turf_a"], v["open_a"], v["forest_a"])
    rv_b = runoff_coefficient(v["soil_group"], v["impervious_b"], v["turf_b"], v["open_b"], v["forest_b"])
    common = SIMPLE_FACTOR[kind] * v["emc"] * v["area_ha"] * v["precipitation_mm"] * v["runoff_fraction"]
    return common * (rv_a - rv_b)


def usle(v, kind):
    """D-3: A = R·K·LS·C·P (t/ha/yr); WQB in kg/yr, times the potency factor if any."""
    k_b = v["k_factor"] if v.get("k_b") is None else v["k_b"]
    base = v["area_ha"] * v["r_factor"] * v["ls_factor"]
    sediment_kg = 1000 * base * (v["k_factor"] * v["cover_a"] * v["p_a"] - k_b * v["cover_b"] * v["p_b"])
    return sediment_kg * v["potency"] if "potency" in v else sediment_kg


def load(v, kind):
    """D-4, D-5, D-6: WQB = Q₁·C₁ − Q₂·C₂."""
    return LOAD_FACTOR[kind] * (v["q_a"] * v["c_a"] - v["q_b"] * v["c_b"])


def control_load(v, kind):
    """D-5, control site: [(Qc/Ac)·Cc − (Qp/Ap)·Cp] · Ap.

    The guide writes C control in both terms; the project site must use its own
    concentration (docs/estado.md).
    """
    per_area = (v["q_control"] / v["area_control_ha"] * v["c_control"]
                - v["q_project"] / v["area_project_ha"] * v["c_project"])
    return LOAD_FACTOR[kind] * per_area * v["area_project_ha"]


def percent(v, kind):
    """D-4, D-5, D-6: WQB = 100 × (C₁ − C₂) / C₁ (also for temperature)."""
    if not v["c_a"] > 0:
        raise WqbError("The first value must be greater than 0 to compute a percent reduction")
    return 100 * (v["c_a"] - v["c_b"]) / v["c_a"]


def regional(v, kind):
    """D-7: WQB = L without project × % reduction of the regional tool."""
    return v["load_a"] * v["reduction_pct"] / 100


KINDS = {"ual_factor": ual_factor, "ual_difference": ual_difference, "simple": simple, "usle": usle,
         "load": load, "control_load": control_load, "percent": percent, "regional": regional}


def calculate(choice: dict) -> dict:
    """{"value", "unit", "warnings", "inputs"} of a benefit.

    choice -- activity, pollutant, indicator, method, variant and inputs (raw text).
    """
    keys = ("activity", "pollutant", "indicator", "method", "variant")
    args = [str(choice.get(k, "")) for k in keys]
    spec = form(*args)
    raw = choice.get("inputs") or {}
    values = parse(spec["fields"], raw)
    kind = "bacteria" if args[1] == "bacteria" else "mass"
    value = float(KINDS[catalog()["variants"][args[4]]["kind"]](values, kind))
    if not math.isfinite(value):
        raise WqbError("The values give no result: check them")
    warnings = []
    if value <= 0:
        warnings.append("The benefit is not positive: the condition with the project is not better")
    elif spec["unit"] == "%" and value > 90:
        warnings.append("A reduction above 90 % is unusual: check that it is justified (WQBA Appendix F)")
    inputs = {f["key"]: str(raw.get(f["key"], "")).strip() or str(f["default"]) for f in spec["fields"]}
    return {"value": value, "unit": spec["unit"], "warnings": warnings, "inputs": inputs}


def describe(record: dict) -> dict:
    """Names of a saved benefit, for tables and the assistant."""
    c = catalog()
    activity = c["activities"].get(record.get("activity"), {})
    method = c["methods"].get(record.get("method"), {})
    return {"activity": activity.get("name", record.get("activity", "")),
            "category": activity.get("category", ""),
            "pollutant": c["pollutants"].get(record.get("pollutant"), record.get("pollutant", "")),
            "indicator": c["indicators"].get(record.get("indicator"), record.get("indicator", "")),
            "method": f"{method.get('section', '')} {method.get('name', '')}".strip(),
            "variant": c["variants"].get(record.get("variant"), {}).get("label", "")}


def totals(records: list) -> list:
    """Sum of the loads of each pollutant (and constituent) and indicator; percentages are not summed."""
    groups = {}
    for r in records:
        if r.get("indicator") not in LOAD_INDICATORS or r.get("value") is None:
            continue
        key = (r["pollutant"], (r.get("constituent") or "").strip().lower(), r["indicator"])
        item = groups.setdefault(key, {"pollutant": r["pollutant"], "constituent": (r.get("constituent") or "").strip(),
                                       "indicator": r["indicator"], "unit": r["unit"], "value": 0.0, "count": 0})
        item["value"] += r["value"]
        item["count"] += 1
    return list(groups.values())
