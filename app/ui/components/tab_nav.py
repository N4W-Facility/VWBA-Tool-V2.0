"""Horizontal tab navigation bar (reemplaza al sidebar vertical)."""
import customtkinter as ctk

from app.core.paths import THEME

C = THEME["colors"]
F = THEME["fonts"]
L = THEME["layout"]

NAV_ITEMS = [
    {"key": "agricultural",   "label": "Agricultural Practices"},
    {"key": "demand",         "label": "Demand Management"},
    {"key": "infrastructure", "label": "Green & Grey Infrastructure"},
    {"key": "conservation",   "label": "Land Conservation & Restoration"},
    {"key": "wash",           "label": "WASH"},
    {"key": "report",         "label": "Report"},
]


class TabNav(ctk.CTkFrame):
    """Barra de tabs horizontales para cambiar de vista.

    Params:
        master      -- Widget padre.
        on_navigate -- Callback(view_key: str) al hacer clic en un tab.
    """

    def __init__(self, master, on_navigate: callable, **kwargs):
        super().__init__(
            master,
            height=L["tab_height"],
            fg_color=C["bg_sidebar"],
            corner_radius=0,
            **kwargs,
        )
        self.on_navigate = on_navigate
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._active_key: str | None = None

        self.grid_propagate(False)
        self._build()

    def _build(self):
        # Línea divisoria inferior
        divider = ctk.CTkFrame(self, height=1, fg_color=C["divider"], corner_radius=0)
        divider.place(relx=0, rely=1.0, anchor="sw", relwidth=1.0)

        for i, item in enumerate(NAV_ITEMS):
            btn = ctk.CTkButton(
                self,
                text=item["label"],
                font=(F["family"], F["size_body"]),
                fg_color="transparent",
                text_color=C["tab_idle_text"],
                hover_color=C["bg_nav_active"],
                corner_radius=0,
                height=L["tab_height"],
                border_width=0,
                command=lambda k=item["key"]: self._on_click(k),
            )
            btn.grid(row=0, column=i, padx=0, pady=0, sticky="ns")
            self._buttons[item["key"]] = btn

        self.grid_rowconfigure(0, weight=1)

    def _on_click(self, key: str):
        self.set_active(key)
        self.on_navigate(key)

    def set_active(self, key: str):
        """Resalta el tab activo, resetea el anterior."""
        if self._active_key and self._active_key in self._buttons:
            self._buttons[self._active_key].configure(
                fg_color="transparent",
                text_color=C["tab_idle_text"],
                font=(F["family"], F["size_body"]),
            )
        self._active_key = key
        if key in self._buttons:
            self._buttons[key].configure(
                fg_color=C["tab_active_bg"],
                text_color=C["tab_active_text"],
                font=(F["family"], F["size_body"], "bold"),
            )
