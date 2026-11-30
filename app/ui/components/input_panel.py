"""Input fields generated from a list of InputField."""
from tkinter import filedialog

import customtkinter as ctk

from app.core.models import InputField
from app.ui import style
from app.ui.style import C, L


class InputPanel(ctk.CTkScrollableFrame):
    """Labelled fields with unit and, when it applies, "Database" and "Browse" buttons.

    Params:
        master      -- Parent widget.
        on_database -- Callback(field) of the "Database" button.
    """

    def __init__(self, master, on_database, **kwargs):
        super().__init__(master, fg_color=C["bg_card"], corner_radius=L["corner_radius"], **kwargs)
        self._on_database = on_database
        self._vars: dict[str, ctk.StringVar] = {}
        self._buttons: list = []
        self._busy = False
        self.grid_columnconfigure(0, weight=1)
        style.label(self, "Input parameters", "size_heading", True, "accent").grid(
            row=0, column=0, columnspan=4, padx=L["padding_sm"], pady=(L["padding_sm"], 8), sticky="ew")
        ctk.CTkFrame(self, height=1, fg_color=C["divider"], corner_radius=0).grid(
            row=1, column=0, columnspan=4, padx=L["padding_sm"], sticky="ew")

    def render(self, fields: list[InputField], values: dict[str, str]):
        """Show new fields filled with `values` (text per key)."""
        for widget in self.winfo_children():
            info = widget.grid_info()
            if info and int(info.get("row", 0)) >= 2:
                widget.destroy()
        self._vars.clear()
        self._buttons.clear()

        for i, field in enumerate(fields):
            row = 2 + i * 2
            var = ctk.StringVar(value=values.get(field.key, style.format_value(field.default)))
            self._vars[field.key] = var
            style.label(self, field.label, "size_label").grid(
                row=row, column=0, columnspan=4, padx=L["padding_sm"], pady=(10, 2), sticky="ew")
            style.entry(self, var).grid(row=row + 1, column=0, padx=(L["padding_sm"], 4), sticky="ew")
            if field.unit:
                style.label(self, field.unit, "size_small", color="unit_badge_text",
                            fg_color=C["unit_badge_bg"], corner_radius=4, padx=6, anchor="center").grid(
                    row=row + 1, column=1, padx=(0, 4), sticky="w")
            if field.type == "series":
                self._add_button(row + 1, 2, "Browse…", lambda v=var: self._browse(v), 80)
            if field.source:
                self._add_button(row + 1, 3, "Database", lambda f=field: self._on_database(f), 80)
        self.set_busy(self._busy)

    def _add_button(self, row, column, text, command, width):
        button = style.secondary_button(self, text, command, width=width)
        button.grid(row=row, column=column, padx=(0, L["padding_sm"] if column == 3 else 4), sticky="e")
        self._buttons.append(button)

    @staticmethod
    def _browse(var):
        path = filedialog.askopenfilename(title="Select the series", filetypes=[("CSV", "*.csv")])
        if path:
            var.set(path)

    def get_raw(self) -> dict[str, str]:
        return {key: var.get() for key, var in self._vars.items()}

    def set_value(self, key: str, text: str):
        if key in self._vars:
            self._vars[key].set(text)

    def set_busy(self, busy: bool):
        self._busy = busy
        for button in self._buttons:
            button.configure(state="disabled" if busy else "normal")
