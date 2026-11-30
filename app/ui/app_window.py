"""Main application window: header + tab nav + content area + footer."""
import customtkinter as ctk

from app.core import calculator
from app.core.paths import THEME
from app.ui.components.tab_nav    import TabNav
from app.ui.components.result_bar import ResultBar
from app.ui.views.agricultural    import AgriculturalView
from app.ui.views.demand          import DemandView
from app.ui.views.infrastructure  import InfrastructureView
from app.ui.views.conservation    import ConservationView

C = THEME["colors"]
F = THEME["fonts"]
L = THEME["layout"]

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class AppWindow(ctk.CTk):
    """Ventana raíz: header + tabs + contenido + footer."""

    def __init__(self):
        super().__init__()
        self.title("Volumetric Water Benefit Accounting & TNC Freshwater Metrics Estimation")
        self.geometry("1280x760")
        self.minsize(960, 620)
        self.configure(fg_color=C["bg_main"])

        self._views: dict[str, ctk.CTkFrame] = {}
        self._active_view_key: str | None = None

        self._build()
        self.tab_nav.set_active("agricultural")
        self._show_view("agricultural")

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def _build(self):
        # row 0 = header, row 1 = tabs, row 2 = content (expand), row 3 = footer
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_tabs()
        self._build_content()
        self._build_footer()

    def _build_header(self):
        header = ctk.CTkFrame(
            self,
            height=L["header_height"],
            fg_color=C["bg_sidebar"],
            corner_radius=0,
        )
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(2, weight=1)   # espacio central flexible

        # — Etiqueta "Project:"
        ctk.CTkLabel(
            header,
            text="Project:",
            font=(F["family"], F["size_label"]),
            text_color=C["text_secondary"],
        ).grid(row=0, column=0, padx=(L["padding"], 6), pady=0, sticky="e")

        # — Campo de nombre de proyecto
        self._project_var = ctk.StringVar(value="")
        ctk.CTkEntry(
            header,
            textvariable=self._project_var,
            placeholder_text="Project name…",
            width=280,
            height=36,
            fg_color=C["bg_input"],
            border_color=C["border"],
            border_width=1,
            text_color=C["text_primary"],
            font=(F["family"], F["size_body"]),
            corner_radius=L["corner_radius_sm"],
        ).grid(row=0, column=1, padx=(0, L["padding"]), pady=0, sticky="w")

        # — Título de la app (derecha)
        ctk.CTkLabel(
            header,
            text="Volumetric Water Benefit Accounting  ·  TNC Freshwater Metrics",
            font=(F["family"], F["size_heading"], "bold"),
            text_color=C["accent"],
        ).grid(row=0, column=3, padx=L["padding"], pady=0, sticky="e")

        # — Línea divisoria inferior
        ctk.CTkFrame(
            self, height=1, fg_color=C["divider"], corner_radius=0
        ).grid(row=0, column=0, sticky="sew")

    def _build_tabs(self):
        self.tab_nav = TabNav(self, on_navigate=self._show_view)
        self.tab_nav.grid(row=1, column=0, sticky="ew")

    def _build_content(self):
        self._content_frame = ctk.CTkFrame(self, fg_color=C["bg_main"], corner_radius=0)
        self._content_frame.grid(row=2, column=0, sticky="nsew")
        self._content_frame.grid_rowconfigure(0, weight=1)
        self._content_frame.grid_columnconfigure(0, weight=1)

        view_classes = {
            "agricultural":   AgriculturalView,
            "demand":         DemandView,
            "infrastructure": InfrastructureView,
            "conservation":   ConservationView,
        }
        for key, cls in view_classes.items():
            view = cls(self._content_frame)
            view.grid(row=0, column=0, sticky="nsew")
            self._views[key] = view

    def _build_footer(self):
        # Línea separadora arriba del footer
        ctk.CTkFrame(
            self, height=1, fg_color=C["divider"], corner_radius=0
        ).grid(row=3, column=0, sticky="new")

        self._result_bar = ResultBar(self, on_calculate=self._on_calculate)
        self._result_bar.grid(row=3, column=0, sticky="ew")

    # ------------------------------------------------------------------
    # Navegación y cálculo
    # ------------------------------------------------------------------

    def _show_view(self, key: str):
        if self._active_view_key == key:
            return
        self._active_view_key = key
        self._views[key].tkraise()

    def _on_calculate(self, tnc_acres: float):
        if not self._active_view_key:
            return
        view = self._views[self._active_view_key]
        sa_key = view.get_active_subactivity()
        if not sa_key:
            return
        inputs = view.get_inputs()
        result = calculator.calculate(sa_key, inputs, tnc_acres)
        self._result_bar.set_result(result.volume_m3)
