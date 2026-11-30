"""Footer: campo TNC acres + botón Calculate + display del resultado."""
import customtkinter as ctk

from app.core.paths import THEME

C = THEME["colors"]
F = THEME["fonts"]
L = THEME["layout"]


class ResultBar(ctk.CTkFrame):
    """Barra fija de pie con entrada de TNC acres, botón y resultado en m³/yr.

    Params:
        master       -- Widget padre.
        on_calculate -- Callback(tnc_acres: float) al presionar Calculate.
    """

    def __init__(self, master, on_calculate: callable, **kwargs):
        super().__init__(
            master,
            height=L["footer_height"],
            fg_color=C["bg_sidebar"],
            corner_radius=0,
            **kwargs,
        )
        self.on_calculate = on_calculate
        self._tnc_var    = ctk.StringVar(value="0")
        self._result_var = ctk.StringVar(value="—")
        self.grid_propagate(False)
        self._build()

    def _build(self):
        # Columna 3 (result) se expande
        self.grid_columnconfigure(3, weight=1)

        # — Label "TNC acres:"
        ctk.CTkLabel(
            self,
            text="TNC acres:",
            font=(F["family"], F["size_body"]),
            text_color=C["text_secondary"],
        ).grid(row=0, column=0, padx=(L["padding"], 8), pady=0, sticky="e")

        # — Entry TNC acres
        ctk.CTkEntry(
            self,
            textvariable=self._tnc_var,
            width=110,
            height=L["input_height"],
            fg_color=C["bg_input"],
            border_color=C["border"],
            border_width=1,
            text_color=C["text_primary"],
            font=(F["family"], F["size_body"]),
            corner_radius=L["corner_radius_sm"],
        ).grid(row=0, column=1, padx=(0, L["padding"]), pady=0)

        # — Botón Calculate
        ctk.CTkButton(
            self,
            text="\u25b6\u2002 Calculate",
            font=(F["family"], F["size_heading"], "bold"),
            fg_color=C["accent"],
            hover_color=C["accent_hover"],
            text_color="#FFFFFF",
            corner_radius=L["corner_radius_sm"],
            width=160,
            height=40,
            command=self._on_click,
        ).grid(row=0, column=2, padx=(0, L["padding"]), pady=0)

        # — Display del resultado
        result_frame = ctk.CTkFrame(
            self,
            fg_color=C["result_bg"],
            corner_radius=L["corner_radius_sm"],
        )
        result_frame.grid(row=0, column=3, padx=(0, L["padding"]), pady=10, sticky="ew")
        result_frame.grid_columnconfigure(0, weight=1)

        inner = ctk.CTkFrame(result_frame, fg_color="transparent")
        inner.pack(expand=True, fill="both", padx=16, pady=6)

        ctk.CTkLabel(
            inner,
            textvariable=self._result_var,
            font=(F["family"], F["size_display"], "bold"),
            text_color=C["result_text"],
        ).pack(side="left")

        ctk.CTkLabel(
            inner,
            text=" m³/yr",
            font=(F["family"], F["size_label"]),
            text_color=C["text_secondary"],
        ).pack(side="left", pady=(6, 0))

    def _on_click(self):
        try:
            tnc = float(self._tnc_var.get())
        except ValueError:
            tnc = 0.0
        self.on_calculate(tnc)

    def set_result(self, volume_m3: float):
        """Actualiza el valor mostrado."""
        self._result_var.set(f"{volume_m3:,.2f}")

    def get_tnc_acres(self) -> float:
        try:
            return float(self._tnc_var.get())
        except ValueError:
            return 0.0
