"""What the app offers: thematic blocks, activities and their fields (no UI code).

- config/blocks.json      blocks and tabs, with the texts of the MATLAB tool.
- config/texts/<view>.json fields, method and indicators of each activity.
"""
from .indicators import INDICATORS
from .models import Activity, InputField, MethodInfo
from .paths import BASE, CONFIG_DIR, load_json
from .report import indicator_info

BLOCKS_FILE = BASE / "config" / "blocks.json"


def load_view(config_key: str) -> tuple[dict, dict[str, Activity]]:
    """(view data, {key: Activity}) of config/texts/<config_key>.json."""
    data = load_json(CONFIG_DIR / f"{config_key}.json")
    activities = {
        key: Activity(
            key=key, label=item["label"],
            inputs=[InputField(**f) for f in item["inputs"]],
            method=MethodInfo(**item["method"]),
            indicators=item["indicators"], unit=item["unit"], rules=item.get("rules", []))
        for key, item in data["subactivities"].items()
    }
    return data, activities


def load_blocks() -> dict:
    """{view: block} in the order of the screen."""
    return load_json(BLOCKS_FILE)


def load_activities() -> dict[str, Activity]:
    """Every activity of every block."""
    return {key: a for view in load_blocks() for key, a in load_view(view)[1].items()}


def reference_links(activity: Activity) -> list[tuple[str, str]]:
    """Appendix documents of the indicators, from the report table."""
    info = indicator_info()
    links = {}
    for key in activity.indicators:
        row = info[INDICATORS.index(key)]
        links[row["Link"]] = f"Appendix {row['Anexo']}"
    return [(text, url) for url, text in links.items() if url]
