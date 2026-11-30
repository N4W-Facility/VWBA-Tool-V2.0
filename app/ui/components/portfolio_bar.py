"""Area of the activity and creation of its spatial portfolio."""
import customtkinter as ctk

from app.ui import style
from app.ui.style import L

_AREA_KEYS = {"agricultural": "area_agricultural_ha", "conservation": "area_conservation_ha"}


class PortfolioBar(ctk.CTkFrame):
    """Params:
        master    -- Parent widget.
        kind      -- 'agricultural' or 'conservation'.
        on_create -- Callback() of the "Create portfolio" button.
    """

    def __init__(self, master, kind: str, on_create, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.kind = kind
        self.area = ctk.StringVar(value="0")
        self.percent = ctk.StringVar(value="50")

        style.label(self, "Intervention area (ha)", "size_label").pack(side="left", padx=(0, 6))
        style.entry(self, self.area, width=110).pack(side="left")
        self.button = style.secondary_button(self, "Create portfolio", on_create, width=130, height=36)
        self.button.pack(side="left", padx=L["padding_sm"])
        if kind == "conservation":
            style.label(self, "Conservation (%)", "size_label").pack(side="left", padx=(L["padding"], 6))
            style.entry(self, self.percent, width=70).pack(side="left")

    def load(self, values: dict):
        """values -- the "portfolio" section of the project."""
        self.area.set(style.format_value(float(values[_AREA_KEYS[self.kind]])))
        self.percent.set(style.format_value(float(values["conservation_percent"])))

    def read(self) -> dict:
        """{key: number} to store in the project. Raises ValueError with a message."""
        def number(text, name, high=None):
            try:
                value = float(text.strip() or 0)
            except ValueError:
                raise ValueError(f"{name}: '{text}' is not a number") from None
            if not 0 <= value < float("inf") or (high is not None and value > high):
                raise ValueError(f"{name}: value out of range")
            return value

        values = {_AREA_KEYS[self.kind]: number(self.area.get(), "Intervention area")}
        if self.kind == "conservation":
            values["conservation_percent"] = number(self.percent.get(), "Conservation (%)", 100)
        return values

    def set_busy(self, busy: bool):
        self.button.configure(state="disabled" if busy else "normal")
