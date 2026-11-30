"""Methodology panel: title, description and reference links."""
import webbrowser

import customtkinter as ctk

from app.core.models import MethodInfo
from app.ui import style
from app.ui.style import C, L


class MethodPanel(ctk.CTkScrollableFrame):
    """Shows the method description and its reference documents."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=C["bg_card"], corner_radius=L["corner_radius"], **kwargs)
        self.grid_columnconfigure(0, weight=1)
        style.label(self, "Methodology", "size_heading", True, "accent").grid(
            row=0, column=0, padx=L["padding_sm"], pady=(L["padding_sm"], 8), sticky="ew")
        ctk.CTkFrame(self, height=1, fg_color=C["divider"], corner_radius=0).grid(
            row=1, column=0, padx=L["padding_sm"], pady=(0, 8), sticky="ew")

    def render(self, method: MethodInfo, links: list[tuple[str, str]]):
        """links -- [(label, url)]."""
        for widget in self.winfo_children():
            info = widget.grid_info()
            if info and int(info.get("row", 0)) >= 2:
                widget.destroy()
        style.label(self, method.title, bold=True, color="text_primary", wraplength=460).grid(
            row=2, column=0, padx=L["padding_sm"], pady=(0, 8), sticky="ew")
        style.label(self, method.body, wraplength=460).grid(
            row=3, column=0, padx=L["padding_sm"], pady=(0, L["padding_sm"]), sticky="ew")
        for i, (text, url) in enumerate(links):
            style.secondary_button(
                self, f"↗  {text}", lambda u=url: webbrowser.open(u), width=120, height=28,
            ).grid(row=4 + i, column=0, padx=L["padding_sm"], pady=(0, 6), sticky="w")
