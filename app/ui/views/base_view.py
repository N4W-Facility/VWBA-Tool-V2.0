"""Base class of the activity views.

Reads its JSON from config/texts, shows the activity selector and delegates to
InputPanel and MethodPanel. Typed values are kept per activity.
"""
import customtkinter as ctk

from app.core.indicators import INDICATORS
from app.core.models import Activity, InputField, MethodInfo
from app.core.paths import CONFIG_DIR, load_json
from app.core.report import indicator_info
from app.ui import style
from app.ui.components.input_panel import InputPanel
from app.ui.components.method_panel import MethodPanel
from app.ui.components.portfolio_bar import PortfolioBar
from app.ui.style import C, L


def load_view(config_key: str) -> tuple[dict, dict[str, Activity]]:
    """(view data, {key: Activity}) of config/texts/<config_key>.json."""
    data = load_json(CONFIG_DIR / f"{config_key}.json")
    activities = {
        key: Activity(
            key=key, label=item["label"],
            inputs=[InputField(**f) for f in item["inputs"]],
            method=MethodInfo(**item["method"]),
            indicators=item["indicators"], unit=item["unit"])
        for key, item in data["subactivities"].items()
    }
    return data, activities


def reference_links(activity: Activity) -> list[tuple[str, str]]:
    """Appendix documents of the indicators, from the report table."""
    info = indicator_info()
    links = {}
    for key in activity.indicators:
        row = info[INDICATORS.index(key)]
        links[row["Link"]] = f"Appendix {row['Anexo']}"
    return [(text, url) for url, text in links.items() if url]


class BaseView(ctk.CTkFrame):
    """Subclasses only define `config_key`.

    Params:
        master -- Parent widget.
        app    -- AppWindow: provides project, database_value(), create_portfolio()
                  and show_results().
    """

    config_key: str = ""

    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=C["bg_main"], corner_radius=0, **kwargs)
        self.app = app
        data, self.activities = load_view(self.config_key)
        self.active = next(iter(self.activities))
        self._raw: dict[str, dict[str, str]] = {}
        self.portfolio_bar = None
        self._build(data)
        self._show_activity(self.active)

    def _build(self, data: dict):
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)
        style.label(self, data["view_description"], wraplength=1100).grid(
            row=0, column=0, padx=L["padding"], pady=(L["padding_sm"], 8), sticky="ew")

        controls = ctk.CTkFrame(self, fg_color="transparent")
        controls.grid(row=1, column=0, padx=L["padding"], pady=(0, L["padding_sm"]), sticky="w")
        labels = [a.label for a in self.activities.values()]
        self._selected = ctk.StringVar(value=labels[0])
        ctk.CTkComboBox(
            controls, variable=self._selected, values=labels, width=400, height=L["input_height"],
            font=style.font(), fg_color=C["bg_card"], border_color=C["border"], border_width=1,
            button_color=C["accent"], button_hover_color=C["accent_hover"],
            text_color=C["text_primary"], dropdown_fg_color=C["bg_card"],
            dropdown_text_color=C["text_primary"], dropdown_hover_color=C["bg_nav_active"],
            corner_radius=L["corner_radius_sm"], state="readonly", command=self._on_select,
        ).pack(side="left", padx=(0, L["padding"]))
        if "portfolio" in data:
            kind = data["portfolio"]
            self.portfolio_bar = PortfolioBar(
                controls, kind, on_create=lambda: self.app.create_portfolio(self))
            self.portfolio_bar.pack(side="left")

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=2, column=0, padx=L["padding"], pady=(0, L["padding_sm"]), sticky="nsew")
        content.grid_columnconfigure((0, 1), weight=1, uniform="panels")
        content.grid_rowconfigure(0, weight=1)
        self.input_panel = InputPanel(
            content, on_database=lambda field: self.app.database_value(self, field))
        self.input_panel.grid(row=0, column=0, padx=(0, L["panel_gap"]), sticky="nsew")
        self.method_panel = MethodPanel(content)
        self.method_panel.grid(row=0, column=1, padx=(L["panel_gap"], 0), sticky="nsew")

    def _on_select(self, label: str):
        key = next(k for k, a in self.activities.items() if a.label == label)
        self._raw[self.active] = self.input_panel.get_raw()
        self._show_activity(key)
        self.app.show_results()

    def _show_activity(self, key: str):
        self.active = key
        activity = self.activities[key]
        self.input_panel.render(activity.inputs, self._raw.get(key, {}))
        self.method_panel.render(activity.method, reference_links(activity))

    # -- used by the window --------------------------------------------------

    @property
    def activity(self) -> Activity:
        return self.activities[self.active]

    def raw_values(self) -> dict[str, str]:
        return self.input_panel.get_raw()

    def set_value(self, activity: str, key: str, text: str):
        """Fill a field, even if its activity is no longer on screen."""
        if activity == self.active:
            self.input_panel.set_value(key, text)
        else:
            self._raw.setdefault(activity, {})[key] = text

    def load_project(self, project):
        """Replace the typed values with those saved in the project."""
        self._raw = {k: dict(v) for k, v in project.data["inputs"].items() if k in self.activities}
        self._show_activity(self.active)
        if self.portfolio_bar:
            self.portfolio_bar.load(project.portfolio)

    def set_busy(self, busy: bool):
        self.input_panel.set_busy(busy)
        if self.portfolio_bar:
            self.portfolio_bar.set_busy(busy)
