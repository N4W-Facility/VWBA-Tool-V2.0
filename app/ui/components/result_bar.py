"""Footer: status line, Calculate button and results."""
import customtkinter as ctk

from app.ui import style
from app.ui.style import C, L

_STATUS_COLORS = {"ok": "status_ok", "busy": "status_busy", "error": "status_error",
                  "idle": "text_secondary"}


class ResultBar(ctk.CTkFrame):
    """Params:
        master       -- Parent widget.
        on_calculate -- Callback of the Calculate button.
        on_open      -- Callback(path) of the "Open chart" button.
    """

    def __init__(self, master, on_calculate, on_open, **kwargs):
        super().__init__(master, fg_color=C["bg_sidebar"], corner_radius=0, **kwargs)
        self._on_open = on_open
        self._file = None
        self.grid_columnconfigure(0, weight=1)

        self._status = style.label(self, "●  Ready", "size_label", wraplength=420)
        self._status.grid(row=0, column=0, padx=L["padding"], pady=10, sticky="w")

        self._open_button = style.secondary_button(
            self, "Open chart", lambda: self._on_open(self._file), width=100, height=36)
        self._open_button.grid(row=0, column=1, padx=(0, 8))
        self._open_button.grid_remove()

        self.button = style.primary_button(self, "▶  Calculate", on_calculate, height=40)
        self.button.grid(row=0, column=2, padx=(0, L["padding"]))

        self._results = ctk.CTkFrame(self, fg_color=C["result_bg"], corner_radius=L["corner_radius_sm"],
                                     width=360, height=52)
        self._results.grid(row=0, column=3, padx=(0, L["padding"]), pady=8, sticky="e")

    def set_status(self, kind: str, text: str):
        self._status.configure(text=f"●  {text}", text_color=C[_STATUS_COLORS[kind]])

    def set_results(self, results: list[tuple[str, float | None, str]]):
        """results -- [(label, value or None, unit)]."""
        for widget in self._results.winfo_children():
            widget.destroy()
        for column, (text, value, unit) in enumerate(results):
            block = ctk.CTkFrame(self._results, fg_color="transparent")
            block.grid(row=0, column=column, padx=14, pady=4)
            style.label(block, text, "size_small").pack(anchor="w")
            shown = "—" if value is None else f"{value:,.2f} {unit}"
            style.label(block, shown, "size_title", True, "result_text").pack(anchor="w")

    def set_file(self, path):
        """Show (or hide, with None) the button that opens a generated chart."""
        self._file = path
        if path:
            self._open_button.grid()
        else:
            self._open_button.grid_remove()

    def set_mode(self, calculating: bool):
        """The report tab has no Calculate button nor results."""
        for widget in (self.button, self._results):
            if calculating:
                widget.grid()
            else:
                widget.grid_remove()
        if not calculating:
            self._open_button.grid_remove()

    def set_busy(self, busy: bool):
        self.button.configure(state="disabled" if busy else "normal")
