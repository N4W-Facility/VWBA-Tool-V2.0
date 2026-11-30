"""Left navigation sidebar with view switcher."""
import customtkinter as ctk

from app.core.paths import THEME
C = THEME["colors"]
F = THEME["fonts"]
L = THEME["layout"]

NAV_ITEMS = [
    {"key": "agricultural",   "label": "Agricultural\nPractices"},
    {"key": "demand",         "label": "Demand\nManagement"},
    {"key": "infrastructure", "label": "Green & Grey\nInfrastructure"},
    {"key": "conservation",   "label": "Land Conservation\n& Restoration"},
]


class Sidebar(ctk.CTkFrame):
    """Vertical navigation panel.

    Params:
        master      -- Parent widget.
        on_navigate -- Callback(view_key: str) triggered on item click.
    """

    def __init__(self, master, on_navigate: callable, **kwargs):
        super().__init__(
            master,
            width=L["sidebar_width"],
            corner_radius=0,
            fg_color=C["bg_sidebar"],
            **kwargs,
        )
        self.on_navigate = on_navigate
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._active_key: str | None = None

        self.grid_propagate(False)
        self._build()

    def _build(self):
        self.grid_rowconfigure(len(NAV_ITEMS), weight=1)

        label = ctk.CTkLabel(
            self,
            text="SECTIONS",
            font=(F["family"], F["size_small"], "bold"),
            text_color=C["text_secondary"],
        )
        label.grid(row=0, column=0, padx=L["padding"], pady=(20, 8), sticky="w")

        for i, item in enumerate(NAV_ITEMS, start=1):
            btn = ctk.CTkButton(
                self,
                text=item["label"],
                anchor="w",
                font=(F["family"], F["size_body"]),
                fg_color="transparent",
                text_color=C["text_primary"],
                hover_color=C["bg_nav_active"],
                corner_radius=L["corner_radius"],
                command=lambda k=item["key"]: self._on_click(k),
            )
            btn.grid(row=i, column=0, padx=8, pady=2, sticky="ew")
            self._buttons[item["key"]] = btn

        self.grid_columnconfigure(0, weight=1)

    def _on_click(self, key: str):
        self.set_active(key)
        self.on_navigate(key)

    def set_active(self, key: str):
        """Highlight the active navigation item."""
        if self._active_key and self._active_key in self._buttons:
            self._buttons[self._active_key].configure(
                fg_color="transparent",
                text_color=C["text_primary"],
                font=(F["family"], F["size_body"]),
            )
        self._active_key = key
        if key in self._buttons:
            self._buttons[key].configure(
                fg_color=C["bg_nav_active"],
                text_color=C["accent"],
                font=(F["family"], F["size_body"], "bold"),
            )
