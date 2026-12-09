"""Facts about the app that the model receives in every conversation.

Built from the catalog (config/) so that it describes what the app really does.
The text does not change between messages: Ollama reuses it from its cache.
If a calculation changes, update the notes below (see docs/metodos.md).
"""
import unicodedata

from ..core.catalog import load_activities, load_blocks
from . import library

NOTES = """HOW THE APP WORKS
- Screens: Basin (map and basin figures), five thematic blocks with one tab per \
activity, Summary (table of the 20 indicators) and Report (choose indicators and \
sections, export HTML or PDF).
- New basin project (from the Home screen): project data and an empty folder; on \
the map zoom until the rivers appear and click where the basin ends; the point moves \
to the closest river cell (HydroSHEDS flow directions); check the area and confirm.
- Agriculture and conservation need a portfolio: the area chosen in the bar at the \
top of the block. It is not the current land use of the basin.
- Pixels of a portfolio: candidates are ranked by high precipitation, low potential \
evapotranspiration and high curve number (equal weights) and taken in that order \
until the area is covered. Agriculture only uses pixels that are agriculture both \
today and in the business-as-usual scenario. Conservation works in stages: forest \
of today that is lost in the business-as-usual scenario, then sparse vegetation to shrubland, shrubland \
to forest, bare areas to sparse vegetation and grassland to shrubland.
- Values marked "From database" are filled by the app; the others are written by \
the user. A result is "outdated" when the portfolio area changed after it.
- Maintained recharge tab: daily runoff (from rain minus canopy storage) and a soil \
water balance for both scenarios with SWAT equations: actual ET limited by soil water \
(never below wilting point), canopy storage evaporates first, water above field \
capacity percolates every day, the series starts after a one-year spin-up and the \
balance closes. Then a monthly SPI. Only dry months (SPI < 0) count. Recharge adds the daily extra \
water that percolates with the project on those days, per year. Seasonal storage \
is the mean extra water available in the soil (above wilting point) on the dry \
days plus that recharge. Differences are net (with minus without).
- Indicators measure different benefits and must not be added. The only total of \
the app is the report metric "Estimated total volumetric water benefit": volume \
captured of agriculture plus seasonal storage of conservation, or a volume typed \
by the user.
- Names users may use: "reducción de escorrentía" is Reduced runoff (ap1, \
agriculture); "escorrentía evitada" is Avoided runoff (cr_runoff, conservation); \
"recarga" in conservation is cr_seasonal and in infrastructure is ggi7."""


# Phrases (without accents) that name one activity without doubt
_PHRASES = {
    "ap1": ("reduccion de escorrentia", "reducir la escorrentia", "escorrentia reducida",
            "reduced runoff", "reducao de escoamento"),
    "cr_runoff": ("escorrentia evitada", "evitar la escorrentia", "avoided runoff",
                  "escoamento evitado"),
    "ap2": ("carbono del suelo", "soil carbon", "carbono do solo"),
    "cr_seasonal": ("almacenamiento estacional", "seasonal storage", "armazenamento sazonal"),
    "wcn4": ("eficiencia de riego", "irrigation efficiency"),
    "wcn3": ("agua no facturada", "non-revenue water"),
}


def named_activity(text: str) -> str | None:
    """The activity the message names, if exactly one is recognised."""
    plain = "".join(c for c in unicodedata.normalize("NFD", text.lower())
                    if not unicodedata.combining(c))
    found = [key for key, phrases in _PHRASES.items() if any(p in plain for p in phrases)]
    return found[0] if len(found) == 1 else None


def method_in_words(body: str) -> str:
    """The method without its formula lines: a small model copies them badly."""
    return " ".join(" ".join(
        line for line in body.splitlines() if not set("=→") & set(line)).split())


def knowledge() -> str:
    activities = load_activities()
    lines = [NOTES, "", "ACTIVITIES (tab: method; data it needs)"]
    for block in load_blocks().values():
        lines.append(f"[{block['title']}]")
        for tab in block["tabs"]:
            a = activities[tab["key"]]
            method = method_in_words(a.method.body)
            typed = [f"{f.label} ({' / '.join(o['label'] for o in f.options)})" if f.type == "choice"
                     else f"{f.label} ({f.unit})" for f in a.inputs if not f.source]
            filled = [f.label for f in a.inputs if f.source]
            needs = f"user writes: {', '.join(typed)}" if typed else "nothing to write"
            if filled:
                needs += f"; filled from database: {', '.join(filled)}"
            outputs = ", ".join(a.indicators.values())
            lines.append(f"- {tab['key']} | {tab['name']} | result: {outputs} ({a.unit}) | "
                         f"objective: {tab['objective']} | {a.method.title}: {method} | {needs}")
    lines += ["", "REFERENCE DOCUMENTS (read them with read_guide)", library.index()]
    return "\n".join(lines)
