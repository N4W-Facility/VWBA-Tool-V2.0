"""Clase base para todas las vistas de sección.

Carga su JSON de config, renderiza el selector de sub-actividad y
delega el contenido a InputPanel + MethodPanel.
"""
import customtkinter as ctk

from app.core.models import InputField, MethodInfo, SubActivity
from app.core.paths import THEME, CONFIG_DIR, load_json
from app.ui.components.input_panel  import InputPanel
from app.ui.components.method_panel import MethodPanel

C = THEME["colors"]
F = THEME["fonts"]
L = THEME["layout"]


def _load_subactivities(config_key: str) -> dict[str, SubActivity]:
    data = load_json(CONFIG_DIR / f"{config_key}.json")
    result = {}
    for key, sa in data["subactivities"].items():
        inputs = [InputField(**f) for f in sa["inputs"]]
        method = MethodInfo(**sa["method"])
        result[key] = SubActivity(key=key, label=sa["label"], inputs=inputs, method=method)
    return result


class BaseView(ctk.CTkFrame):
    """Vista base. Las subclases solo necesitan definir `config_key`.

    Params:
        master     -- Widget padre.
        config_key -- Stem del JSON en config/texts/ (ej. 'agricultural').
    """

    config_key: str = ""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=C["bg_main"], corner_radius=0, **kwargs)
        self._subactivities = _load_subactivities(self.config_key)
        self._active_sa_key: str | None = None
        self._build()

    def _build(self):
        self.grid_rowconfigure(3, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # — Descripción de la vista
        config_data = load_json(CONFIG_DIR / f"{self.config_key}.json")
        ctk.CTkLabel(
            self,
            text=config_data["view_description"],
            font=(F["family"], F["size_body"]),
            text_color=C["text_secondary"],
            anchor="w",
            wraplength=1000,
            justify="left",
        ).grid(row=0, column=0, padx=L["padding"], pady=(L["padding"], L["padding_sm"]), sticky="ew")

        # — Label del selector
        ctk.CTkLabel(
            self,
            text="Select sub-activity",
            font=(F["family"], F["size_label"], "bold"),
            text_color=C["text_secondary"],
            anchor="w",
        ).grid(row=1, column=0, padx=L["padding"], pady=(0, 4), sticky="w")

        # — ComboBox de sub-actividades
        sa_labels = [sa.label for sa in self._subactivities.values()]
        self._dropdown_var = ctk.StringVar(value=sa_labels[0] if sa_labels else "")
        ctk.CTkComboBox(
            self,
            variable=self._dropdown_var,
            values=sa_labels,
            width=440,
            height=L["input_height"],
            font=(F["family"], F["size_body"]),
            fg_color=C["bg_card"],
            border_color=C["border"],
            border_width=1,
            button_color=C["accent"],
            button_hover_color=C["accent_hover"],
            text_color=C["text_primary"],
            dropdown_fg_color=C["bg_card"],
            dropdown_text_color=C["text_primary"],
            dropdown_hover_color=C["bg_nav_active"],
            corner_radius=L["corner_radius_sm"],
            state="readonly",
            command=self._on_subactivity_change,
        ).grid(row=2, column=0, padx=L["padding"], pady=(0, L["padding_sm"]), sticky="w")

        # — Paneles de contenido (inputs | metodología)
        content = ctk.CTkFrame(self, fg_color="transparent")
        content.grid(row=3, column=0, padx=L["padding"], pady=(0, L["padding"]), sticky="nsew")
        content.grid_columnconfigure(0, weight=1)
        content.grid_columnconfigure(1, weight=1)
        content.grid_rowconfigure(0, weight=1)

        self._input_panel = InputPanel(content)
        self._input_panel.grid(row=0, column=0, padx=(0, L["panel_gap"]), sticky="nsew")

        self._method_panel = MethodPanel(content)
        self._method_panel.grid(row=0, column=1, padx=(L["panel_gap"], 0), sticky="nsew")

        # Cargar primera sub-actividad
        if self._subactivities:
            self._load_subactivity(next(iter(self._subactivities)))

    def _on_subactivity_change(self, label: str):
        for sa in self._subactivities.values():
            if sa.label == label:
                self._load_subactivity(sa.key)
                break

    def _load_subactivity(self, key: str):
        self._active_sa_key = key
        sa = self._subactivities[key]
        self._input_panel.render(sa.inputs)
        self._method_panel.render(sa.method)

    def get_inputs(self) -> dict[str, float]:
        """Retorna los valores actuales de los campos numéricos."""
        return self._input_panel.get_values()

    def get_active_subactivity(self) -> str | None:
        return self._active_sa_key
