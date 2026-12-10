"""Facts about the app that the model receives in every conversation.

Built from the catalog (config/) so that it describes what the app really does.
The text does not change between messages: Ollama reuses it from its cache.
If a calculation changes, update the notes below (see docs/metodos.md).
"""
import functools
import re
import unicodedata

from ..core.catalog import load_activities, load_blocks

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
            "reducao de escoamento"),
    "cr_runoff": ("escorrentia evitada", "evitar la escorrentia", "escoamento evitado"),
    "ap2": ("carbono del suelo", "soil carbon", "carbono do solo"),
    "cr_seasonal": ("almacenamiento estacional", "seasonal storage", "armazenamento sazonal",
                    "recarga mantenida", "recarga mantida"),
    "wcn1": ("transacciones legales", "transacoes legais"),
    "wcn2": ("eficiencia en el uso del agua", "eficiencia del uso del agua",
             "eficiencia no uso da agua"),
    "wcn3": ("agua no facturada", "agua nao faturada"),
    "wcn4": ("eficiencia de riego", "irrigation efficiency", "eficiencia de irrigacao"),
    "wcn5": ("restauracion de la cobertura", "restauracao da cobertura"),
    "ggi5": ("inundacion", "inundacao", "inundation"),
    "ggi7": ("recarga aumentada", "aumento de la recarga", "recarga de infraestructura"),
}
# Tab names shared by several blocks (English, Spanish, Portuguese) and the words of each block
_SHARED = {
    ("volume captured", "volumen capturado", "volume capturado"): {"ap2": "agri", "ggi1": "infra"},
    ("volume improved", "volumen mejorado", "volume melhorado"): {"ap3": "agri", "ggi6": "infra"},
    ("volume treated", "volumen tratado", "volume tratado"): {"ggi2": "infra",
                                                               "wash_treated": "wash"},
    ("volume provided", "volumen provisto", "volumen suministrado", "volume fornecido"):
        {"ggi3": "suppl", "ggi4": "habitat", "wash_provided": "wash"},
}


def _plain(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower())
                   if not unicodedata.combining(c))


@functools.cache
def _names() -> dict[str, tuple[str, ...]]:
    """{activity: phrases}: the key, the tab name when no other tab has it, and _PHRASES."""
    tabs = [(t["key"], t["name"].lower()) for b in load_blocks().values() for t in b["tabs"]]
    count = {}
    for _, name in tabs:
        count[name] = count.get(name, 0) + 1
    names = {key: (key.replace("_", " "), key) for key, _ in tabs}
    for key, name in tabs:
        if count[name] == 1:
            names[key] += (name,)
        names[key] += _PHRASES.get(key, ())
    return names


def named_activities(text: str) -> list[str]:
    """Activities the message names, in the order they appear."""
    plain = _plain(text)
    found = {}
    for key, phrases in _names().items():
        places = [m.start() for p in phrases for m in re.finditer(rf"\b{re.escape(p)}\b", plain)]
        if places:
            found[key] = min(places)
    for phrases, owners in _SHARED.items():
        places = [plain.find(p) for p in phrases if p in plain]
        if places:
            for key, word in owners.items():
                if word in plain and key not in found:
                    found[key] = min(places)
    return sorted(found, key=found.get)


def named_activity(text: str) -> str | None:
    """The activity the message names, if exactly one is recognised."""
    found = named_activities(text)
    return found[0] if len(found) == 1 else None


def method_in_words(body: str) -> str:
    """The method without its formula lines: a small model copies them badly."""
    return " ".join(" ".join(
        line for line in body.splitlines() if not set("=→") & set(line)).split())


def _tabs():
    activities = load_activities()
    for block in load_blocks().values():
        for tab in block["tabs"]:
            yield block, tab, activities[tab["key"]]


def activity_method(key: str) -> str:
    """Method in words and the data an activity needs (for the activity in question)."""
    block, tab, a = next(row for row in _tabs() if row[1]["key"] == key)
    typed = [f"{f.label} ({' / '.join(o['label'] for o in f.options)})" if f.type == "choice"
             else f"{f.label} ({f.unit})" for f in a.inputs if not f.source]
    filled = [f.label for f in a.inputs if f.source]
    needs = f"user writes: {', '.join(typed)}" if typed else "nothing to write"
    if filled:
        needs += f"; filled from database: {', '.join(filled)}"
    return (f"{key} | {tab['name']} ({block['title']}) | objective: {tab['objective']} | "
            f"{a.method.title}: {method_in_words(a.method.body)} | {needs}")


QUALITY_NOTES = """WATER QUALITY BENEFITS (WQBA)
- A project accounts for volumetric benefits (VWBA), water quality benefits (WQBA) \
or both (chosen when it is created or in Info...). Water quality needs no basin and \
no database: the user enters every value, with its source.
- Each benefit is one activity x one pollutant (sediment, nutrients, bacteria, metals, \
temperature) x one indicator (reduced load, avoided load only for land conservation, \
concentration reduction %, temperature reduction %), calculated with one method D-1 \
to D-7. The choices allowed come from Tables C-1 and C-2 of the guide.
- Loads in kg/yr (bacteria in cfu/yr). Loads are added only within the same \
pollutant, constituent and indicator; percentages are never added.
- A benefit of zero or less, or a reduction above 90 %, is saved with a warning."""


def quality_methods() -> list[str]:
    """One line per water quality method: summary and the forms it offers."""
    from ..core import wqb
    c = wqb.catalog()
    return [f"- {m['section']} {m['name']}: {m['summary']} Forms: "
            f"{'; '.join(dict.fromkeys(c['variants'][v]['label'] for v in m['variants']))}."
            for m in c["methods"].values()]


def knowledge() -> str:
    """Fixed text of every conversation: how the app works and one line per activity."""
    lines = [NOTES, "", "ACTIVITIES (key | tab | block | result)"]
    for block, tab, a in _tabs():
        lines.append(f"- {tab['key']} | {tab['name']} | {block['title']} | "
                     f"{', '.join(a.indicators.values())} ({a.unit})")
    lines += ["", QUALITY_NOTES, "WATER QUALITY METHODS", *quality_methods()]
    return "\n".join(lines)
