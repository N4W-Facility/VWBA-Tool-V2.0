"""Panel de campos numéricos autogenerado desde una lista de InputField."""
import customtkinter as ctk
from app.core.models import InputField
from app.core.paths import THEME

C = THEME["colors"]
F = THEME["fonts"]
L = THEME["layout"]


class InputPanel(ctk.CTkScrollableFrame):
    """Renderiza campos numéricos etiquetados con badge de unidad.

    Params:
        master -- Widget padre.
    """

    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=C["bg_card"],
            corner_radius=L["corner_radius"],
            **kwargs,
        )
        self._vars:   dict[str, ctk.StringVar] = {}
        self._fields: list[InputField] = []
        self.grid_columnconfigure(0, weight=1)
        self._build_header()

    def _build_header(self):
        ctk.CTkLabel(
            self,
            text="\u2699\u2060  Input Parameters",
            font=(F["family"], F["size_heading"], "bold"),
            text_color=C["accent"],
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, padx=L["padding_sm"], pady=(L["padding_sm"], 8), sticky="ew")

        # Separador
        ctk.CTkFrame(
            self, height=1, fg_color=C["divider"], corner_radius=0
        ).grid(row=1, column=0, columnspan=2, padx=L["padding_sm"], pady=(0, 8), sticky="ew")

    def render(self, fields: list[InputField]):
        """Reemplaza los campos actuales con una nueva lista."""
        # Destruir solo los widgets de campos (mantener header: rows 0-1)
        for widget in self.winfo_children():
            info = widget.grid_info()
            if info and int(info.get("row", 0)) >= 2:
                widget.destroy()

        self._vars.clear()
        self._fields = fields
        self.grid_columnconfigure(1, weight=0)  # columna del badge

        for i, field in enumerate(fields):
            base_row = 2 + i * 3   # label, entry+badge, spacer

            var = ctk.StringVar(value=str(field.default))
            self._vars[field.key] = var

            # Label del campo
            ctk.CTkLabel(
                self,
                text=field.label,
                font=(F["family"], F["size_label"]),
                text_color=C["text_secondary"],
                anchor="w",
            ).grid(row=base_row, column=0, columnspan=2,
                   padx=L["padding_sm"], pady=(12, 3), sticky="ew")

            # Entry
            ctk.CTkEntry(
                self,
                textvariable=var,
                height=L["input_height"],
                fg_color=C["bg_input"],
                border_color=C["border"],
                border_width=1,
                text_color=C["text_primary"],
                font=(F["family"], F["size_body"]),
                corner_radius=L["corner_radius_sm"],
            ).grid(row=base_row + 1, column=0,
                   padx=(L["padding_sm"], 4), pady=0, sticky="ew")

            # Badge de unidad (a la derecha del entry)
            if field.unit:
                badge = ctk.CTkLabel(
                    self,
                    text=field.unit,
                    font=(F["family"], F["size_small"]),
                    text_color=C["unit_badge_text"],
                    fg_color=C["unit_badge_bg"],
                    corner_radius=4,
                    padx=6,
                    pady=2,
                )
                badge.grid(row=base_row + 1, column=1,
                           padx=(0, L["padding_sm"]), pady=0, sticky="w")

    def get_values(self) -> dict[str, float]:
        """Retorna {key: float}. Entradas inválidas retornan 0.0."""
        result = {}
        for key, var in self._vars.items():
            try:
                result[key] = float(var.get())
            except ValueError:
                result[key] = 0.0
        return result
