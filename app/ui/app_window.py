"""Main window: header, tabs, content and footer.

It only connects the widgets with app/core/actions.py. Slow work runs in a
worker thread; widgets are updated from the Tk thread.
"""
import gc
import os
import threading
import traceback
import webbrowser
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app.core import actions
from app.core.project import Project, ProjectError
from app.core.settings import Settings, is_database
from app.ui import style
from app.ui.components.result_bar import ResultBar
from app.ui.components.tab_nav import TabNav
from app.ui.style import C, L
from app.ui.views.agricultural import AgriculturalView
from app.ui.views.conservation import ConservationView
from app.ui.views.demand import DemandView
from app.ui.views.infrastructure import InfrastructureView
from app.ui.views.report import ReportView
from app.ui.views.wash import WashView

ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")

VIEWS = {
    "agricultural": AgriculturalView,
    "demand": DemandView,
    "infrastructure": InfrastructureView,
    "conservation": ConservationView,
    "wash": WashView,
    "report": ReportView,
}


class AppWindow(ctk.CTk):
    """Params:
        settings -- User settings (tests pass their own).
    """

    def __init__(self, settings: Settings | None = None):
        super().__init__()
        self.title("Volumetric Water Benefit Accounting & TNC Freshwater Metrics Estimation")
        self.geometry("1280x780")
        self.minsize(1000, 640)
        self.configure(fg_color=C["bg_main"])

        self.settings = settings or Settings.load()
        self.project: Project | None = None
        self.busy = False
        self._views: dict = {}
        self._active = "agricultural"
        self._charts: dict[str, Path] = {}

        self._build()
        self.tab_nav.set_active(self._active)
        self._show_view(self._active)
        self._update_indicators()
        last = self.settings.last_project
        if last and Path(last).is_dir():
            self.open_project(Path(last), quiet=True)

    # -- layout --------------------------------------------------------------

    def _build(self):
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build_header()
        self.tab_nav = TabNav(self, on_navigate=self._show_view)
        self.tab_nav.grid(row=1, column=0, sticky="ew")

        content = ctk.CTkFrame(self, fg_color=C["bg_main"], corner_radius=0)
        content.grid(row=2, column=0, sticky="nsew")
        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)
        for key, cls in VIEWS.items():
            view = cls(content, self)
            view.grid(row=0, column=0, sticky="nsew")
            self._views[key] = view

        ctk.CTkFrame(self, height=1, fg_color=C["divider"], corner_radius=0).grid(
            row=3, column=0, sticky="new")
        self.result_bar = ResultBar(self, on_calculate=self.calculate, on_open=self._open_file)
        self.result_bar.grid(row=4, column=0, sticky="ew")

    def _build_header(self):
        header = ctk.CTkFrame(self, height=L["header_height"], fg_color=C["bg_sidebar"], corner_radius=0)
        header.grid(row=0, column=0, sticky="ew")
        header.grid_propagate(False)
        header.grid_columnconfigure(2, weight=1)
        header.grid_rowconfigure(0, weight=1)
        self._open_button = style.primary_button(header, "Open project…", self._ask_project, width=140)
        self._open_button.grid(row=0, column=0, padx=L["padding"])
        self._project_label = style.label(header, "", "size_label")
        self._project_label.grid(row=0, column=1, sticky="w")
        style.label(header, "Volumetric Water Benefit Accounting  ·  TNC Freshwater Metrics",
                    "size_heading", True, "accent").grid(row=0, column=3, padx=L["padding"], sticky="e")
        self._database_button = style.secondary_button(header, "", self._ask_database, width=130, height=36)
        self._database_button.grid(row=0, column=4, padx=(0, L["padding"]))

    def _update_indicators(self):
        if self.project:
            self._project_label.configure(text=f"●  {self.project.name}", text_color=C["status_ok"])
        else:
            self._project_label.configure(text="●  No project open", text_color=C["text_secondary"])
        found = self.settings.database() is not None
        self._database_button.configure(
            text="●  Database" if found else "●  Database not found",
            text_color=C["status_ok" if found else "status_error"])

    # -- navigation ----------------------------------------------------------

    def _show_view(self, key: str):
        self._active = key
        view = self._views[key]
        view.tkraise()
        self.result_bar.set_mode(key != "report")
        if key == "report":
            view.refresh()
        else:
            self.show_results()

    def show_results(self):
        """Show the stored results of the activity on screen."""
        if self._active == "report":
            return
        activity = self._views[self._active].activity
        results = self.project.results if self.project else {}
        self.result_bar.set_results(
            [(text, results.get(key), activity.unit) for key, text in activity.indicators.items()])
        self.result_bar.set_file(self._charts.get(activity.key))

    # -- background work -----------------------------------------------------

    def _run(self, message: str, work, done):
        """Run work() in a thread and then done(result) in the Tk thread."""
        if self.busy:
            return
        self._set_busy(True)
        self.result_bar.set_status("busy", message)
        box = {}

        def target():
            try:
                box["result"] = work()
            except actions.ActionError as exc:
                box["error"] = str(exc)
            except Exception as exc:                      # unexpected: show it, never hide it
                traceback.print_exc()
                box["error"] = f"Unexpected error: {type(exc).__name__}: {exc}"

        # Destroyed widgets leave Tk variables in reference cycles. If the garbage
        # collector ran in the worker thread it would call Tk from there, so it
        # collects now and stays off until the work ends.
        gc.collect()
        gc.disable()
        thread = threading.Thread(target=target, daemon=True)
        thread.start()

        def poll():
            if thread.is_alive():
                self.after(50, poll)
                return
            gc.enable()
            self._set_busy(False)
            if "error" in box:
                self.fail(box["error"])
            else:
                try:
                    done(box["result"])
                except (actions.ActionError, OSError) as exc:
                    self.fail(str(exc))

        self.after(50, poll)

    def _set_busy(self, busy: bool):
        self.busy = busy
        self.result_bar.set_busy(busy)
        self._open_button.configure(state="disabled" if busy else "normal")
        for view in self._views.values():
            view.set_busy(busy)

    def fail(self, message: str):
        self.result_bar.set_status("error", message)
        messagebox.showerror("Water Benefit Accounting", message, parent=self)

    # -- project and database -------------------------------------------------

    def _ask_project(self):
        folder = filedialog.askdirectory(title="Select the project folder", parent=self)
        if folder:
            self.open_project(Path(folder))

    def open_project(self, folder: Path, quiet: bool = False):
        try:
            project = Project.open(folder)
            for view in self._views.values():
                if hasattr(view, "load_project"):
                    view.load_project(project)
        except (ProjectError, OSError, KeyError, TypeError, ValueError) as exc:
            if quiet:
                self.result_bar.set_status("error", f"The last project could not be opened: {exc}")
            else:
                self.fail(str(exc))
            return
        self.project = project
        self._charts = {}
        chart = project.folder / "SPI.png"
        if chart.is_file() and "cr_recharge" in project.results:
            self._charts["cr_seasonal"] = chart
        self._views["report"].reset()
        self.settings.last_project = str(project.folder)
        self._save_settings()
        self._update_indicators()
        self._show_view(self._active)
        self.result_bar.set_status("ok", f"Project open: {project.folder}")

    def _ask_database(self):
        folder = filedialog.askdirectory(title="Select the global database folder", parent=self)
        if not folder:
            return
        if not is_database(folder):
            self.fail("That folder is not the database: CN.csv and FactorCO2Eq.csv are required")
            return
        self.settings.database_path = folder
        self._save_settings()
        self._update_indicators()
        self.result_bar.set_status("ok", f"Database: {folder}")

    def _save_settings(self):
        try:
            self.settings.save()
        except OSError as exc:
            self.result_bar.set_status("error", f"Settings could not be saved: {exc}")

    def _commit_portfolios(self):
        """Copy the typed areas into the project."""
        if not self.project:
            return
        values = {}
        for view in self._views.values():
            if getattr(view, "portfolio_bar", None):
                try:
                    values.update(view.portfolio_bar.read())
                except ValueError as exc:
                    raise actions.ActionError(str(exc)) from exc
        if values != {k: self.project.portfolio.get(k) for k in values}:
            self.project.portfolio.update(values)
            self.project.save()

    # -- actions ---------------------------------------------------------------

    def database_value(self, view, field):
        activity, project = view.active, self.project
        database, raw = self.settings.database(), view.raw_values()

        def done(value):
            view.set_value(activity, field.key, style.format_value(value))
            self.result_bar.set_status("ok", f"{field.label}: value taken from the database")

        self._run(f"Reading: {field.label}…",
                  lambda: actions.database_value(field.source, project, database, raw), done)

    def create_portfolio(self, view):
        project = self.project
        kind = view.portfolio_bar.kind
        try:
            self._commit_portfolios()
            area = next(iter(view.portfolio_bar.read().values()))
        except (actions.ActionError, ValueError, OSError) as exc:
            self.fail(str(exc))
            return

        def done(output):
            result, path = output
            view.portfolio_bar.load(project.portfolio)
            if result.area_limited:
                message = (f"Portfolio created, but the basin only reaches {result.area_ha:,.0f} ha "
                           "for this activity. Consider a smaller area.")
                self.result_bar.set_status("busy", message)
                messagebox.showwarning("Portfolio", message, parent=self)
            else:
                self.result_bar.set_status("ok", f"Portfolio created: {path.name}")

        self._run("Creating the portfolio…",
                  lambda: actions.create_portfolio(kind, project, area), done)

    def calculate(self):
        if self._active == "report":
            return
        view = self._views[self._active]
        activity, project, raw = view.activity, self.project, view.raw_values()
        try:
            self._commit_portfolios()
            values = actions.parse_inputs(activity.inputs, raw, project)
        except (actions.ActionError, OSError) as exc:
            self.fail(str(exc))
            return

        def done(outcome):
            charts = [f for f in outcome.files if f.suffix == ".png"]
            if charts:
                self._charts[activity.key] = charts[0]
            if project:
                actions.store(project, activity.key, self._portable(activity, raw, project), outcome)
                self.show_results()
            else:
                self.result_bar.set_results([
                    (text, outcome.values[key], activity.unit)
                    for key, text in activity.indicators.items()])
            if outcome.warnings:
                self.result_bar.set_status("busy", " ".join(dict.fromkeys(outcome.warnings)))
            else:
                saved = " and saved in the project" if project else " (no project open: not saved)"
                self.result_bar.set_status("ok", f"Calculated{saved}")

        self._run(f"Calculating {activity.label}…",
                  lambda: actions.calculate(activity.key, values, project), done)

    @staticmethod
    def _portable(activity, raw, project) -> dict:
        """Series inside the project are stored with relative paths."""
        saved = dict(raw)
        for field in activity.inputs:
            if field.type == "series" and saved.get(field.key):
                saved[field.key] = project.relative(project.absolute(saved[field.key]))
        return saved

    def create_report(self):
        view = self._views["report"]
        project, database = self.project, self.settings.database()
        try:
            self._commit_portfolios()
            options = view.options()
        except (actions.ActionError, ValueError, OSError) as exc:
            self.fail(str(exc))
            return

        def done(path):
            self.result_bar.set_status("ok", f"Report created: {path}")
            self._open_file(path)

        self._run("Creating the report…",
                  lambda: actions.create_report(project, database, **options), done)

    def _open_file(self, path):
        if not path:
            return
        if os.name == "nt":
            try:
                os.startfile(path)                       # noqa: S606 (file created by the app)
            except OSError as exc:
                self.result_bar.set_status("error", f"Could not open the file: {exc}")
        else:
            webbrowser.open(Path(path).as_uri())
