"""Panel de metodología: título, descripción y links de referencia."""
import webbrowser
import customtkinter as ctk
from app.core.models import MethodInfo
from app.core.paths import THEME

C = THEME["colors"]
F = THEME["fonts"]
L = THEME["layout"]


class MethodPanel(ctk.CTkScrollableFrame):
    """Muestra descripción metodológica y links como botones pill.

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
        self.grid_columnconfigure(0, weight=1)
        self._build_header()

    def _build_header(self):
        ctk.CTkLabel(
            self,
            text="\U0001f4d6\u2060  Methodology",
            font=(F["family"], F["size_heading"], "bold"),
            text_color=C["accent"],
            anchor="w",
        ).grid(row=0, column=0, padx=L["padding_sm"], pady=(L["padding_sm"], 8), sticky="ew")

        ctk.CTkFrame(
            self, height=1, fg_color=C["divider"], corner_radius=0
        ).grid(row=1, column=0, padx=L["padding_sm"], pady=(0, 8), sticky="ew")

    def render(self, method: MethodInfo):
        """Reemplaza el contenido con un nuevo MethodInfo."""
        for widget in self.winfo_children():
            info = widget.grid_info()
            if info and int(info.get("row", 0)) >= 2:
                widget.destroy()

        if not method.title and not method.body:
            return

        # Título del método
        ctk.CTkLabel(
            self,
            text=method.title,
            font=(F["family"], F["size_body"], "bold"),
            text_color=C["text_primary"],
            anchor="w",
            wraplength=480,
            justify="left",
        ).grid(row=2, column=0, padx=L["padding_sm"], pady=(0, 8), sticky="ew")

        # Cuerpo / descripción
        ctk.CTkLabel(
            self,
            text=method.body,
            font=(F["family"], F["size_body"]),
            text_color=C["text_secondary"],
            anchor="w",
            wraplength=480,
            justify="left",
        ).grid(row=3, column=0, padx=L["padding_sm"], pady=(0, L["padding_sm"]), sticky="ew")

        # Links como botones pill
        for j, link in enumerate(method.links):
            url = link.get("url", "")
            btn = ctk.CTkButton(
                self,
                text=f"\u2197  {link['label']}",
                font=(F["family"], F["size_label"]),
                fg_color=C["bg_nav_active"],
                text_color=C["accent"],
                hover_color=C["border"],
                height=28,
                corner_radius=14,
                anchor="w",
                command=(lambda u=url: webbrowser.open(u)) if url else None,
            )
            btn.grid(row=4 + j, column=0,
                     padx=L["padding_sm"], pady=(0, 6), sticky="w")
