"""Report view (MATLAB: App_4_Report)."""
import customtkinter as ctk

from app.core.indicators import INDICATORS
from app.core.report import METRIC_LABELS, indicator_info
from app.ui import style
from app.ui.style import C, L


class ReportView(ctk.CTkFrame):
    """Choose what goes into the HTML report.

    Params:
        master -- Parent widget.
        app    -- AppWindow: provides project and create_report().
    """

    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=C["bg_main"], corner_radius=0, **kwargs)
        self.app = app
        self._info = indicator_info()
        self._included = [ctk.BooleanVar(value=False) for _ in INDICATORS]
        self._available: list[bool] = [False] * len(INDICATORS)
        self._value_labels = []
        self.include_metrics = ctk.BooleanVar(value=False)
        self.metrics = [ctk.BooleanVar(value=False) for _ in METRIC_LABELS]
        self.endowment = ctk.StringVar(value="150")
        self.use_user_total = ctk.BooleanVar(value=False)
        self.user_total = ctk.StringVar(value="0")
        self.include_biodiversity = ctk.BooleanVar(value=False)
        self.include_carbon = ctk.BooleanVar(value=False)
        self._build()

    def _build(self):
        self.grid_columnconfigure(0, weight=6, uniform="panels")
        self.grid_columnconfigure(1, weight=5, uniform="panels")
        self.grid_rowconfigure(0, weight=1)

        table = ctk.CTkScrollableFrame(self, fg_color=C["bg_card"], corner_radius=L["corner_radius"])
        table.grid(row=0, column=0, padx=(L["padding"], L["panel_gap"]), pady=L["padding_sm"], sticky="nsew")
        table.grid_columnconfigure(0, weight=1)
        style.label(table, "Indicators to include", "size_heading", True, "accent").grid(
            row=0, column=0, columnspan=2, padx=L["padding_sm"], pady=8, sticky="w")
        for i, item in enumerate(self._info):
            activity = item["Activity"].replace("<br>", " ").replace("  ", " ")
            style.checkbox(table, f"{activity} — {item['Index']}", self._included[i]).grid(
                row=i + 1, column=0, padx=L["padding_sm"], pady=3, sticky="w")
            value = style.label(table, "Not calculated", "size_label", anchor="e")
            value.grid(row=i + 1, column=1, padx=L["padding_sm"], sticky="e")
            self._value_labels.append(value)

        options = ctk.CTkScrollableFrame(self, fg_color=C["bg_card"], corner_radius=L["corner_radius"])
        options.grid(row=0, column=1, padx=(L["panel_gap"], L["padding"]), pady=L["padding_sm"], sticky="nsew")
        pad = {"padx": L["padding_sm"], "pady": 4, "anchor": "w"}
        style.label(options, "Project", "size_heading", True, "accent").pack(**pad)
        self._project_label = style.label(options, "Open a project", "size_label", wraplength=460)
        self._project_label.pack(**pad)

        style.label(options, "Freshwater metrics", "size_heading", True, "accent").pack(**pad)
        style.checkbox(options, "Include metrics", self.include_metrics).pack(**pad)
        for text, var in zip(METRIC_LABELS, self.metrics):
            style.checkbox(options, text, var).pack(padx=(36, 8), pady=3, anchor="w")
        row = ctk.CTkFrame(options, fg_color="transparent")
        row.pack(**pad)
        style.label(row, "Volume per person (L/day)", "size_label").pack(side="left", padx=(24, 6))
        style.entry(row, self.endowment, width=90).pack(side="left")
        style.checkbox(options, "Use my own total volume (m³/yr) instead of AP2 + CR storage",
                       self.use_user_total).pack(padx=(36, 8), pady=3, anchor="w")
        style.entry(options, self.user_total, width=160).pack(padx=(60, 8), pady=3, anchor="w")

        style.label(options, "Other sections", "size_heading", True, "accent").pack(**pad)
        style.checkbox(options, "Biodiversity importance areas", self.include_biodiversity).pack(**pad)
        style.checkbox(options, "Carbon storage", self.include_carbon).pack(**pad)

        self.button = style.primary_button(options, "Create report", self.app.create_report, width=180)
        self.button.pack(padx=L["padding_sm"], pady=L["padding"], anchor="w")

    def refresh(self):
        """Update values; a newly calculated indicator is selected by default."""
        project = self.app.project
        for i, key in enumerate(INDICATORS):
            value = project.results.get(key) if project else None
            available = value is not None
            if available != self._available[i]:
                self._included[i].set(available)
                self._available[i] = available
            self._value_labels[i].configure(
                text=f"{value:,.2f}" if available else "Not calculated")
        if project:
            basin = project.basin
            self._project_label.configure(text=(
                f"{project.name}\nBasin area: {basin['area_m2'] / 1e4:,.2f} ha   ·   "
                f"Rivers: {basin['river_length_km']:,.2f} km   ·   "
                f"Wetlands: {basin['lakes_area_m2'] / 1e4:,.2f} ha   ·   "
                f"People: {basin['people']:,.0f}"))

    def reset(self):
        """Forget the selection of the previous project."""
        self._available = [False] * len(INDICATORS)
        for var in self._included:
            var.set(False)

    def options(self) -> dict:
        """Arguments of actions.create_report(). Raises ValueError with a message."""
        def number(var, name):
            try:
                return float(var.get())
            except ValueError:
                raise ValueError(f"{name}: '{var.get()}' is not a number") from None

        return {
            "included": [v.get() for v in self._included],
            "include_metrics": self.include_metrics.get(),
            "selected_metrics": tuple(v.get() for v in self.metrics),
            "endowment_l_day": number(self.endowment, "Volume per person"),
            "user_total_vwb_m3": (number(self.user_total, "Total volume")
                                  if self.use_user_total.get() else None),
            "include_biodiversity": self.include_biodiversity.get(),
            "include_carbon": self.include_carbon.get(),
        }

    def set_busy(self, busy: bool):
        self.button.configure(state="disabled" if busy else "normal")
