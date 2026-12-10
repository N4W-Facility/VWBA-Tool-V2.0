"""What the page can ask Python to do (window.pywebview.api.*). No calculations here.

Every public method of Api answers {"ok": True, "data": ...} or
{"ok": False, "error": message}. Everything else is private (underscore), because
pywebview exposes all public attributes to the page.
"""
import csv
import filecmp
import functools
import json
import logging
import math
import os
import shutil
import threading
import time
import webbrowser
from dataclasses import asdict
from pathlib import Path

import numpy as np

from ..assistant import DEFAULT_MODEL, Assistant, Ollama, OllamaError
from ..assistant.knowledge import method_in_words
from ..assistant.ollama import START_WAIT
from ..core import actions, maps, wiki, wqb
from ..core.basin_profile import profile as build_profile
from ..core.catalog import load_activities, load_blocks, reference_links
from ..core.indicators import INDICATORS
from ..core.project import BASIC, Project, ProjectError, check_frameworks
from ..core.raster import bounds, cell_areas
from ..core.report import METRIC_LABELS, indicator_info
from ..core.report.pdf import html_to_pdf
from ..core.settings import Settings, database_missing, is_database
from ..core.timeseries import check_series_file, read_time_series

log = logging.getLogger("vwba")

PORTFOLIO_RULE = ("Pixels are ranked by high precipitation, low evapotranspiration and high "
                  "curve number, and taken in that order until the area is covered. "
                  "Agriculture only uses pixels that are agricultural in both scenarios.")


def _plain(value):
    """JSON types: no numpy scalars, paths or NaN."""
    if isinstance(value, dict):
        return {str(k): _plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_plain(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    if isinstance(value, Path):
        return str(value)
    return value


def _basin_steps():
    from ..core.basin.build import STEPS

    return STEPS


def endpoint(function):
    @functools.wraps(function)
    def wrapper(*args):
        try:
            return {"ok": True, "data": _plain(function(*args))}
        except (actions.ActionError, ProjectError, OllamaError, wqb.WqbError) as exc:
            return {"ok": False, "error": str(exc)}
        except Exception as exc:
            log.exception("%s failed", function.__name__)
            return {"ok": False, "error": f"Unexpected error: {exc}"}
    return wrapper


class Api:
    def __init__(self, settings: Settings | None = None, client=None, open_file=None):
        self._settings = settings or Settings.load()
        self._client = client or Ollama()
        self._ollama_launch = None       # None: not tried; False: not installed; else time launched
        self._open_file = open_file or getattr(os, "startfile", webbrowser.open)
        self._window = None                      # set by app.web.run()
        self._lock = threading.RLock()           # one change of the project at a time
        self._project: Project | None = None
        self._revision = 0                       # +1 each time a project is (re)opened
        self._cache: dict = {}
        self._blocks = load_blocks()
        self._activities = load_activities()
        self._assistant = Assistant(_AssistantHost(self), self._client)
        self._delineation = None                 # last basin delineated on screen
        self._job: dict | None = None            # creation of a basin in progress
        self._cache_folder = None                # None = %LOCALAPPDATA%/MetaVWBA/cache

    # ------------------------------------------------------------------ start

    @endpoint
    def boot(self):
        """Everything the page needs to draw itself."""
        info = indicator_info()
        activities = {}
        for view, block in self._blocks.items():
            for tab in block["tabs"]:
                a = self._activities[tab["key"]]
                activities[a.key] = {
                    **tab, "view": view, "label": a.label, "unit": a.unit,
                    "indicators": a.indicators, "method": asdict(a.method),
                    "inputs": [asdict(f) for f in a.inputs], "rules": a.rules,
                    "portfolio": actions.PORTFOLIO_ACTIVITIES.get(a.key),
                    "links": [{"text": t, "url": u} for t, u in reference_links(a)]}
        blocks = {view: {**block, "portfolio": "agricultural" if view == "agricultural"
                         else "conservation" if view == "conservation" else None}
                  for view, block in self._blocks.items()}
        return {
            "blocks": blocks, "activities": activities,
            "indicators": [{"key": k, "activity": row["Activity"].replace("<br>", " "),
                            "name": row["Index"], "appendix": row["Anexo"]}
                           for k, row in zip(INDICATORS, info)],
            "metrics": list(METRIC_LABELS),
            "layers": {name: label for name, (label, _) in maps.LAYERS.items()},
            "colors": maps.PORTFOLIO_COLORS,
            "basin_steps": list(_basin_steps()),
            "portfolio_sources": list(actions.PORTFOLIO_SOURCES),
            "wiki": wiki.index(),
            "wqba": wqb.catalog(),
            "state": self._state(),
        }

    @endpoint
    def state(self):
        return self._state()

    def _start_assistant(self):
        """At the opening of the app: launch Ollama if it is not running."""
        start = getattr(self._client, "start", None)
        if start is None:
            return
        # Set first: the page may ask for the status while this is checked
        self._ollama_launch = time.monotonic()
        if not self._client.running() and not start():
            self._ollama_launch = False

    @endpoint
    def status(self):
        """Database and assistant, for the indicators of the side bar."""
        database = self._settings.database()
        assistant = {"ok": False, "models": [], "model": self._model(), "message": ""}
        try:
            assistant["models"] = self._client.models()
            assistant["ok"] = assistant["model"] in assistant["models"]
            if not assistant["ok"]:
                assistant["message"] = f"The model {assistant['model']} is not installed"
        except OllamaError as exc:
            assistant["message"] = str(exc)
            if self._ollama_launch is False:
                assistant["message"] = "Ollama is not installed on this computer"
            elif self._ollama_launch is not None:
                if time.monotonic() - self._ollama_launch < START_WAIT:
                    assistant["starting"] = True
                    assistant["message"] = "Starting Ollama…"
                else:
                    assistant["message"] = "Ollama was launched but did not answer"
        ok = database is not None and not database_missing(database)
        return {"database": {"ok": ok, "path": str(database or "")},
                "assistant": assistant}

    @endpoint
    def save_settings(self, values):
        if "model" in values:
            self._settings.model = str(values["model"])
        if values.get("theme") in ("", "light", "dark"):
            self._settings.theme = values["theme"]
        self._save_settings()
        return self._state()

    @endpoint
    def choose_database(self):
        folder = self._ask_folder()
        if folder:
            missing = database_missing(folder)
            if missing:
                listed = ", ".join(missing[:6]) + (f" and {len(missing) - 6} more" if len(missing) > 6 else "")
                raise actions.ActionError(
                    ("That folder is not the global database" if not is_database(folder)
                     else "The global database is incomplete") + f". Missing: {listed}")
            self._settings.database_path = folder
            self._save_settings()
            self._cache.clear()
        return self._state()

    # ---------------------------------------------------------------- project

    @endpoint
    def choose_project(self):
        folder = self._ask_folder(self._settings.last_project)
        return self._open(folder) if folder else None

    @endpoint
    def open_project(self, folder):
        return self._open(folder)

    @endpoint
    def update_info(self, info):
        project = self._require()
        if not str(info.get("name", "")).strip():
            raise actions.ActionError("Write a project name")
        with self._lock:
            for key in ("name", "author", "company", "description", "year"):
                if key in info:
                    project.info[key] = str(info[key]).strip()
            project.save()
        return self._state()

    @endpoint
    def create_project(self, info, folder, frameworks):
        """A project without a basin (water quality benefits only); it is opened."""
        if not str(folder).strip() or not Path(folder).is_absolute():
            raise actions.ActionError("Choose the folder of the project")
        if "vwba" in (frameworks or ()):
            raise actions.ActionError("Volumetric benefits need a basin: delineate it to create the project")
        Project.create(folder, info, frameworks)
        return self._open(folder)

    @endpoint
    def set_frameworks(self, frameworks):
        """Benefits the open project accounts for. Values already entered are kept."""
        project = self._require()
        chosen = check_frameworks(frameworks)
        with self._lock:
            project.data["frameworks"] = chosen
            project.save()
        return self._state()

    # -------------------------------------------------- water quality benefits

    @endpoint
    def wqb_choices(self, choice):
        """Options left for each choice of a water quality benefit, and its form when complete.

        A choice that no longer fits is cleared; when only one option is left it is taken.
        "choice" of the answer is the choice so corrected.
        """
        def keep(value, options):
            return value if value in options else options[0] if len(options) == 1 else ""

        c = wqb.catalog()
        activity = str(choice.get("activity", ""))
        allowed = c["activities"].get(activity, {}).get("pollutants", [])
        pollutant = keep(str(choice.get("pollutant", "")), allowed)
        indicators = wqb.indicators_for(activity, pollutant)
        indicator = keep(str(choice.get("indicator", "")), indicators)
        methods = wqb.methods_for(activity, pollutant, indicator) if indicator else []
        method = keep(str(choice.get("method", "")), methods)
        variants = wqb.variants_for(method, indicator) if method else []
        variant = str(choice.get("variant", ""))
        variant = variant if variant in variants else variants[0] if variants else ""
        fixed = {**choice, "activity": activity, "pollutant": pollutant, "indicator": indicator,
                 "method": method, "variant": variant}
        return {"choice": fixed, "pollutants": allowed, "indicators": indicators, "methods": methods,
                "variants": [{"key": v, "label": c["variants"][v]["label"]} for v in variants],
                "form": wqb.form(activity, pollutant, indicator, method, variant) if variant else None}

    @endpoint
    def wqb_preview(self, choice):
        """Result of a water quality benefit (nothing is saved)."""
        self._require()
        return wqb.calculate(choice)

    @endpoint
    def wqb_save(self, choice):
        """Calculate a water quality benefit and save it (new, or replacing the same id)."""
        project = self._require()
        result = wqb.calculate(choice)
        record = {k: str(choice.get(k, "")).strip() for k in
                  ("activity", "pollutant", "constituent", "indicator", "method", "variant")}
        record.update(inputs=result["inputs"], value=result["value"], unit=result["unit"])
        with self._lock:
            records = project.wqb
            wanted = str(choice.get("id") or "")
            index = next((i for i, r in enumerate(records) if r.get("id") == wanted), None)
            if index is None:
                used = {r.get("id") for r in records}
                record["id"] = next(f"wqb{n}" for n in range(1, len(records) + 2) if f"wqb{n}" not in used)
                records.append(record)
            else:
                record["id"] = wanted
                records[index] = record
            project.save()
        return {"state": self._state(), "id": record["id"], "warnings": result["warnings"]}

    @endpoint
    def wqb_delete(self, record_id):
        project = self._require()
        with self._lock:
            project.data["wqb"] = [r for r in project.wqb if r.get("id") != str(record_id)]
            project.save()
        return self._state()

    # ------------------------------------------------------------- new basin

    @endpoint
    def picker_countries(self):
        from ..core.basin import picker

        database = self._basin_database()
        return self._cached(("countries",), lambda: picker.countries(database))

    @endpoint
    def picker_detail(self, bounds):
        """Relief and rivers of the view where the outlet is being chosen."""
        from ..core.basin import picker

        if not isinstance(bounds, list) or len(bounds) != 4:
            raise actions.ActionError("The map view is not valid")
        return picker.detail(self._basin_database(), [float(v) for v in bounds], self._cache_path())

    @endpoint
    def delineate_basin(self, lat, lon):
        from ..core import basin
        from ..core.basin import picker

        database = self._basin_database()
        try:
            lat, lon = float(lat), float(lon)
        except (TypeError, ValueError) as exc:
            raise actions.ActionError("Write the latitude and longitude as numbers") from exc
        with self._lock:
            try:
                result = basin.delineate(database, lon, lat, self._cache_path())
            except basin.BasinError as exc:
                raise actions.ActionError(str(exc)) from exc
            self._delineation = result
        geometry = result.geometry
        west, east, south, north = geometry.GetEnvelope()
        return {"region": result.region, "area_km2": result.area_km2,
                "cells": result.upstream_cells, "moved_m": result.moved_m,
                "point": list(result.point), "outlet": list(result.outlet),
                "basin": picker.outline(geometry), "bounds": [west, south, east, north]}

    @endpoint
    def choose_new_folder(self, name):
        """Folder for a new project: a subfolder with the project name."""
        parent = self._ask_folder()
        if not parent:
            return ""
        clean = "".join(c if c.isalnum() or c in " -_" else "_" for c in str(name)).strip()
        chosen = Path(parent)
        if any(chosen.iterdir()):
            chosen = chosen / (clean or "VWBA_project")
        return str(chosen)

    @endpoint
    def create_basin(self, info, folder):
        """Start creating the project of the delineated basin (see basin_progress)."""
        from ..core import basin

        if not str(folder).strip() or not Path(folder).is_absolute():
            raise actions.ActionError("Choose the folder of the project")
        return self._start_basin_job(basin.create_basin, info, folder)

    @endpoint
    def saved_basin(self):
        """Basin saved in the open project (01-Basins), to show it while editing."""
        from ..core import basin
        from ..core.basin import picker

        project = self._require()
        geometry, point = basin.saved_basin(project.folder)
        point = project.data.get("delineation", {}).get("point") or point
        if geometry is None:
            return {"basin": [], "bounds": None, "point": list(point) if point else None}
        west, east, south, north = geometry.GetEnvelope()
        return {"basin": picker.outline(geometry), "bounds": [west, south, east, north],
                "point": list(point) if point else None,
                "area_km2": project.basin.get("area_m2", 0) / 1e6}

    @endpoint
    def replace_basin(self):
        """Overwrite the basin of the open project with the delineated one (see basin_progress)."""
        from ..core import basin

        project = self._require()
        return self._start_basin_job(basin.replace_basin, dict(project.info, name=project.name),
                                     str(project.folder))

    def _start_basin_job(self, make, info, folder):
        from ..core import basin

        database, result = self._basin_database(), self._delineation
        if result is None:
            raise actions.ActionError("Delineate the basin first")
        if self._job and not self._job["done"]:
            raise actions.ActionError("A basin is already being created")
        if not str(info.get("name", "")).strip():
            raise actions.ActionError("Write a project name")
        job = {"step": 0, "total": len(basin.STEPS), "label": basin.STEPS[0], "done": False,
               "error": "", "warnings": [], "folder": str(folder), "cancel": threading.Event()}

        def progress(step, total, label):
            job.update(step=step, total=total, label=label)

        def work():
            try:
                project = make(database, result.region, result.geometry, result.point, folder,
                               info, progress, job["cancel"], result.outlet)
                job["warnings"] = [text for name in ("P", "ETP") for text in
                                   read_time_series(project.series_path(name)).warnings]
            except basin.BasinError as exc:
                job["error"] = str(exc)
            except Exception as exc:
                log.exception("The basin could not be created")
                job["error"] = f"The basin could not be created: {exc}"
            job["done"] = True

        self._job = job
        threading.Thread(target=work, daemon=True).start()
        return True

    @endpoint
    def basin_progress(self):
        """State of the creation; when it ends well the project is opened."""
        job = self._job
        if job is None:
            raise actions.ActionError("No basin is being created")
        answer = {k: job[k] for k in ("step", "total", "label", "done", "error",
                                       "warnings", "folder")}
        if job["done"] and not job["error"]:
            answer["state"] = self._open(job["folder"])
            self._delineation = None
        return answer

    @endpoint
    def cancel_basin(self):
        if self._job:
            self._job["cancel"].set()

    # ------------------------------------------------------------------- map

    @endpoint
    def map_data(self):
        project = self._require_basin()
        base = project.raster("LULC")
        return {"bounds": bounds(base), "rows": base.data.shape[0], "cols": base.data.shape[1],
                **maps.project_vectors(project.folder),
                "layers": [n for n in maps.LAYERS
                           if (project.folder / "02-Biophysic" / f"{n}.tif").is_file()]}

    @endpoint
    def layer(self, name):
        project = self._require_basin()
        if name not in maps.LAYERS:
            raise actions.ActionError(f"Unknown layer: {name}")
        return self._cached(("layer", name),
                            lambda: maps.layer_image(name, project.layer(name)))

    @endpoint
    def basin_profile(self):
        """Location, land cover (today and business as usual) and climate of the basin."""
        project = self._require_basin()
        return self._cached(("basin_profile",),
                            lambda: build_profile(project, self._settings.database()))

    @endpoint
    def relief(self):
        """Shaded relief around the basin from the database, or None."""
        project = self._require()
        database, region = self._settings.database(), project.basin.get("region")
        if database is None or not region:
            return None

        def build():
            west, south, east, north = bounds(project.raster("LULC"))
            margin = max(0.25, 0.5 * max(east - west, north - south))
            return maps.relief(database / "DEM" / f"DEM_{region}.tif",
                               (west - margin, south - margin, east + margin, north + margin))
        return self._cached(("relief",), build)

    # ------------------------------------------------------------ portfolios

    @endpoint
    def portfolio(self, kind, area=None):
        """Pixels of a portfolio for an area (preview: nothing is written).

        area None -> the saved portfolio of the project.
        """
        project = self._require_basin()
        with self._lock:
            return self._portfolio(project, kind, area)

    @endpoint
    def set_conservation_percent(self, value):
        project = self._require()
        try:
            number = float(value)
        except (TypeError, ValueError) as exc:
            raise actions.ActionError("Conservation (%) must be a number") from exc
        if not 0 <= number <= 100:
            raise actions.ActionError("Conservation (%) must be between 0 and 100")
        with self._lock:
            project.portfolio["conservation_percent"] = number
            project.save()
        return self._state()

    # ------------------------------------------------------------ indicators

    @endpoint
    def activity(self, key):
        """Values of the fields and results of a tab."""
        with self._lock:
            return self._activity(self._require_basin(), key)

    @endpoint
    def field_value(self, key, field_key, raw, area=None):
        """The "Database" button of one field.

        area: the area of the portfolio on the map (ha). The values that depend
        on the portfolio (actions.PORTFOLIO_SOURCES) use the portfolio of that
        area, even if it is not saved yet; nothing is written.
        """
        project = self._require()
        field = next((f for f in self._activities[key].inputs
                      if f.key == field_key and f.source), None)
        if field is None:
            raise actions.ActionError("This field has no value in the database")
        with self._lock:
            if field.source in actions.PORTFOLIO_SOURCES:
                project = self._with_portfolio(project, key, area)
            return str(actions.database_value(
                field.source, project, self._settings.database(), raw))

    @endpoint
    def choose_series(self, key, field_key):
        """*Choose CSV…* of a series field: a file with the format of the project series.

        It is copied to 02-Biophysic/User (unless it is already in the project) so
        that the project keeps working when it is moved. None if cancelled.
        """
        project = self._require()
        if not any(f.key == field_key and f.type == "series" for f in self._activities[key].inputs):
            raise actions.ActionError("This field is not a time series")
        chosen = self._ask_file(str(project.folder / BASIC))
        if not chosen:
            return None
        source = Path(chosen)
        try:
            series = check_series_file(source)
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            raise actions.ActionError(
                f"{source.name} was not loaded: {exc}. The series must have the format of "
                f"{project.relative(project.series_path('P'))} of the project.") from exc
        return {"value": project.relative(self._copy_series(project, source)),
                "summary": f"{series.dates[0].astype(object).year}–{series.dates[-1].astype(object).year}"
                           f" · {series.dates.size:,} days"}

    @staticmethod
    def _copy_series(project, source: Path) -> Path:
        if source.resolve().is_relative_to(project.folder.resolve()):
            return source
        folder = project.folder / BASIC / "User"
        folder.mkdir(parents=True, exist_ok=True)
        target, n = folder / source.name, 1
        while target.exists() and not filecmp.cmp(target, source, shallow=False):
            n += 1
            target = folder / f"{source.stem}_{n}{source.suffix}"
        if not target.exists():
            shutil.copyfile(source, target)
        return target

    @endpoint
    def calculate(self, key, raw, edited, area=None):
        with self._lock:
            project = self._require_basin()
            warnings = self._calculate(project, key, raw, edited, area)
            return {"activity": self._activity(project, key), "state": self._state(),
                    "warnings": warnings}

    # ---------------------------------------------------------------- report

    @endpoint
    def report(self, options, fmt):
        """Create the report and open it. fmt: "html" or "pdf".

        options -- those of the Report screen; "wqb" is {benefit id: include}.
        The volumetric sections need the basin; a water quality report does not.
        """
        project = self._require()
        include = options.get("include", {})
        quality = [key for key, on in (options.get("wqb") or {}).items() if on]
        try:
            endowment = float(options.get("endowment") or 0)
            total = float(options["total"]) if options.get("own_total") else None
        except (TypeError, ValueError) as exc:
            raise actions.ActionError(
                "Write the per capita consumption and your own volume as numbers") from exc
        metrics = bool(options.get("metrics"))
        with self._lock:
            project.data["report"] = options
            project.save()
            path = actions.create_report(
                project, self._settings.database(),
                included=[bool(include.get(k)) for k in INDICATORS],
                include_metrics=metrics,
                selected_metrics=tuple(map(bool, options.get("metric", [False] * 4))),
                user_total_vwb_m3=total if metrics else None,
                endowment_l_day=endowment if metrics else 150.0,
                include_biodiversity=bool(options.get("bio")),
                include_carbon=bool(options.get("carbon")),
                quality_ids=quality)
            if fmt == "pdf":
                try:
                    path = html_to_pdf(path, path.with_suffix(".pdf"))
                except OSError as exc:
                    raise actions.ActionError(str(exc)) from exc
        self._open_file(str(path))
        return str(path)

    @endpoint
    def export_csv(self):
        """Table of the indicators (VWBA) and water quality benefits (WQBA), saved where the user chooses."""
        project = self._require()
        target = self._ask_save(str(project.folder), "Indicators.csv")
        if not target:
            return None
        state = self._state()["project"]["indicators"]
        try:
            with open(target, "w", newline="", encoding="utf-8-sig") as stream:
                writer = csv.writer(stream)
                writer.writerow(["Framework", "Activity", "Indicator", "Method", "Result", "Unit",
                                 "Status", "Pollutant"])
                if "vwba" in project.frameworks:
                    for key, row in zip(INDICATORS, indicator_info()):
                        item = state[key]
                        status = ("Not calculated" if item["value"] is None
                                  else "Outdated" if item["stale"] else "Calculated")
                        writer.writerow(["VWBA", row["Activity"].replace("<br>", " "), row["Index"],
                                         f"Appendix {row['Anexo']}", item["value"], self._unit(key),
                                         status, ""])
                if "wqba" in project.frameworks:
                    for r in project.wqb:
                        n = wqb.describe(r)
                        pollutant = n["pollutant"] + (f" ({r['constituent']})" if r.get("constituent") else "")
                        writer.writerow(["WQBA", n["activity"], n["indicator"], f"{n['method']} · {n['variant']}",
                                         r["value"], r["unit"], "Calculated", pollutant])
        except OSError as exc:
            raise actions.ActionError(f"The file could not be saved: {exc}") from exc
        return target

    @endpoint
    def method_card(self, page_id):
        """Intro, equations and steps of a tab, from its wiki page (core/wiki.py)."""
        try:
            return wiki.method_card(str(page_id))
        except (OSError, wiki.WikiError) as exc:
            raise actions.ActionError(f"The method could not be shown: {exc}") from exc

    @endpoint
    def wiki_page(self, page_id):
        """A page of the user wiki as blocks (core/wiki.py)."""
        try:
            return wiki.page(str(page_id))
        except (OSError, wiki.WikiError) as exc:
            raise actions.ActionError(f"The wiki page could not be opened: {exc}") from exc

    @endpoint
    def open_link(self, url):
        if str(url).startswith(("https://", "http://")):
            webbrowser.open(str(url))

    # ------------------------------------------------------------- assistant

    @endpoint
    def chat_ask(self, text, screen):
        return self._assistant.ask(str(text)[:2000], str(screen))

    @endpoint
    def chat_events(self):
        return self._assistant.events()

    # ------------------------------------------------------------- internals

    def _require(self) -> Project:
        if self._project is None:
            raise actions.ActionError("Open a project first")
        return self._project

    def _require_basin(self) -> Project:
        project = self._require()
        if not project.has_basin:
            raise actions.ActionError("The project has no basin yet: delineate it in the Basin step")
        return project

    def _basin_database(self):
        from ..core.basin import BasinDatabase

        database = self._settings.database()
        if database is None:
            raise actions.ActionError("Connect the global database first (Home or Settings)")
        missing = database_missing(database)
        if missing:
            raise actions.ActionError("The global database is incomplete. Missing: " + ", ".join(missing))
        return BasinDatabase(database)

    def _cache_path(self) -> Path:
        if self._cache_folder is None:
            from . import data_folder

            return data_folder() / "cache"
        return Path(self._cache_folder)

    def _model(self) -> str:
        return self._settings.model or DEFAULT_MODEL

    def _save_settings(self):
        try:
            self._settings.save()
        except OSError:
            log.exception("The settings could not be saved")

    def _ask_folder(self, start=""):
        """Folder chosen by the user, or "" if cancelled."""
        import webview

        chosen = self._window.create_file_dialog(webview.FileDialog.FOLDER, directory=start or "")
        return str(chosen[0]) if chosen else ""

    def _ask_file(self, folder):
        """CSV file chosen by the user, or "" if cancelled."""
        import webview

        chosen = self._window.create_file_dialog(
            webview.FileDialog.OPEN, directory=folder, file_types=("CSV (*.csv)",))
        return str(chosen[0]) if chosen else ""

    def _ask_save(self, folder, name):
        import webview

        chosen = self._window.create_file_dialog(
            webview.FileDialog.SAVE, directory=folder, save_filename=name,
            file_types=("CSV (*.csv)",))
        if not chosen:
            return ""
        return str(chosen if isinstance(chosen, str) else chosen[0])

    def _update_wetlands(self, project):
        """Wetland area from the density layer for projects made before it (docs/estado.md)."""
        from ..core.basin.wetlands import update_saved_project

        try:
            if update_saved_project(project, self._settings.database()):
                project.save()
        except (OSError, RuntimeError, ValueError) as exc:     # keep the stored value
            log.warning("Wetland area not updated: %s", exc)

    def _cached(self, key, build):
        if key not in self._cache:
            self._cache[key] = build()
        return self._cache[key]

    def _open(self, folder):
        try:
            project = Project.open(folder)
            if project.has_basin:
                project.raster("LULC")              # fail now if the layers are missing
        except (OSError, ValueError) as exc:
            raise actions.ActionError(f"The project could not be opened: {exc}") from exc
        if project.has_basin:
            self._update_wetlands(project)
        # The conversation lasts while the same project stays open
        same = self._project is not None and Path(self._project.folder).resolve() == Path(project.folder).resolve()
        with self._lock:
            self._project = project
            self._revision += 1                  # the page drops its maps and layers
            self._cache.clear()
        if not same:
            self._assistant.reset()
        self._settings.add_recent(project.folder)
        self._save_settings()
        return self._state()

    def _unit(self, indicator: str) -> str:
        return next(a.unit for a in self._activities.values() if indicator in a.indicators)

    def _state(self):
        database = self._settings.database()
        state = {"database": str(database or ""),
                 "database_missing": database_missing(database) if database else [],
                 "theme": self._settings.theme,
                 "model": self._model(), "project": None,
                 "recent": [_recent(p) for p in self._settings.recent_projects if Path(p).is_dir()]}
        project = self._project
        if project is None:
            return state
        areas = project.data.get("result_areas", {})
        indicators = {}
        for key in INDICATORS:
            activity = next(a.key for a in self._activities.values() if key in a.indicators)
            kind = actions.PORTFOLIO_ACTIVITIES.get(activity)
            stale = bool(
                kind and key in project.results and activity in areas
                and abs(areas[activity] - project.portfolio[actions.PORTFOLIOS[kind][1]]) > 0.01)
            indicators[key] = {"value": project.results.get(key), "stale": stale}
        state["project"] = {
            "folder": str(project.folder), "name": project.name, "revision": self._revision,
            "info": {**{k: "" for k in ("author", "company", "description", "year")},
                     **project.info, "name": project.name},
            "basin": project.basin, "portfolio": project.portfolio,
            "indicators": indicators, "result_areas": areas,
            "report": project.data.get("report"),
            "frameworks": project.frameworks, "has_basin": project.has_basin,
            "wqb": [{**r, "names": wqb.describe(r)} for r in project.wqb],
            "wqb_totals": wqb.totals(project.wqb),
        }
        return state

    def _limits(self, project, kind):
        """(largest area that can be reached, area of one pixel), in ha."""
        def build():
            result, base = actions.build_portfolio(kind, project, 1e9)
            areas = np.broadcast_to(cell_areas(base), base.data.shape)
            return result.area_ha, float(areas[np.isfinite(base.data)].mean()) / 1e4
        return self._cached(("limits", kind), build)

    def _requested(self, project, kind, area):
        """The maximum shown is rounded down: asking for it must take every pixel."""
        maximum = self._limits(project, kind)[0]
        return 1e9 if area >= maximum > 0 else area

    def _is_saved(self, project, kind, area) -> bool:
        """The area is the one of the saved portfolio, which is then kept as it is.

        The saved area of a limited portfolio is rounded down, so creating it
        again from that number could lose a pixel. An area of 0 has no
        portfolio, even if a file is left (projects converted from the earlier
        format keep their file but not its area): the map shows no pixels.
        """
        name, area_key = actions.PORTFOLIOS[kind]
        return (area > 0 and abs(area - project.portfolio[area_key]) < 0.01
                and project.portfolio_path(name).is_file())

    def _portfolio(self, project, kind, area):
        if kind not in actions.PORTFOLIOS:
            raise actions.ActionError(f"Unknown portfolio: {kind}")
        name, area_key = actions.PORTFOLIOS[kind]
        saved = project.portfolio[area_key]
        maximum, pixel_ha = self._limits(project, kind)
        area = saved if area is None else float(area)
        chosen = None
        if self._is_saved(project, kind, area):
            chosen = project.portfolio_layer(name)
        elif area > 0:
            chosen = self._preview(project, kind, area)
        pixels = 0 if chosen is None else int((np.nan_to_num(chosen.astype(float)) > 0).sum())
        return {"kind": kind, "area": area, "saved_area": saved, "max_area": maximum,
                "pixel_ha": pixel_ha, "pixels": pixels,
                "image": None if chosen is None else maps.portfolio_image(kind, chosen)}

    def _preview(self, project, kind, area):
        """Portfolio of an area not saved yet, as shown on the map (kept for its values)."""
        kept = self._cache.get(("preview", kind))
        if kept is None or abs(kept[0] - area) >= 0.01:
            chosen = actions.build_portfolio(kind, project, self._requested(project, kind, area))[0].portfolio
            kept = self._cache[("preview", kind)] = (area, chosen)
        return kept[1]

    def _with_portfolio(self, project, key, area):
        """The project, or a PreviewProject with the portfolio of the area on the map."""
        kind = actions.PORTFOLIO_ACTIVITIES.get(key)
        if kind is None or area is None or self._is_saved(project, kind, float(area)) or not float(area) > 0:
            return project
        name = actions.PORTFOLIOS[kind][0]
        return actions.PreviewProject(project, {name: self._preview(project, kind, float(area))})

    def _database_text(self, project, field, raw):
        """Value of a field with a source. Existing series files are not rewritten."""
        if field.source.startswith("series_"):
            path = (actions.canopy_series_path(project, raw) if field.source == "series_cs"
                    else project.series_path(field.source.removeprefix("series_").upper()))
            if path.is_file():
                return project.relative(path)
        return str(actions.database_value(
            field.source, project, self._settings.database(), raw))

    def _activity(self, project, key):
        activity = self._activities[key]
        stored = project.data["inputs"].get(key, {})
        edited = set(project.data.get("edited", {}).get(key, []))
        raw, fields = {}, []
        for field in activity.inputs:
            # Never saved: the initial value of config/texts (field.default; "" = the user fills it)
            value, origin, message = str(stored.get(field.key, field.default)), "user", ""
            if field.key in edited:
                origin = "edited"
            elif field.source:
                try:
                    value, origin = self._database_text(project, field, {**stored, **raw}), "database"
                except actions.ActionError as exc:
                    origin, message = "pending", str(exc)
            raw[field.key] = value
            fields.append({"key": field.key, "value": value, "origin": origin, "message": message})
        result = {"key": key, "fields": fields}
        if key == "cr_seasonal":
            result["series"] = _monthly_series(project.series_path("TS_SWY"))
            result["balance"] = _balance(project)
        return result

    def _calculate(self, project, key, raw, edited, area):
        activity = self._activities[key]
        kind = actions.PORTFOLIO_ACTIVITIES.get(key)
        raw = {f.key: str(raw.get(f.key, "")) for f in activity.inputs}
        edited = {k for k in edited if k in raw}
        if kind:
            saved = project.portfolio[actions.PORTFOLIOS[kind][1]]
            area = saved if area is None else float(area)
            if not area > 0:
                raise actions.ActionError("Set the area of the portfolio first")
            if not self._is_saved(project, kind, area):
                actions.create_portfolio(kind, project, self._requested(project, kind, area))
        for field in actions.applicable_inputs(activity.inputs, raw):   # only the chosen method
            if field.source and field.key not in edited:
                raw[field.key] = self._database_text(project, field, raw)
        values = actions.parse_inputs(activity.inputs, raw, project, activity.rules)
        outcome = actions.calculate(key, values, project)
        actions.store(project, key, raw, outcome, edited)
        return outcome.warnings


def _balance(project):
    """Water balance of both scenarios from Balance.csv of the last calculation (None if absent)."""
    from ..core.indicators.conservation import balance_summary
    path = project.series_path("Balance")
    if not path.is_file() or "cr_recharge" not in project.results:
        return None
    stored = project.data["inputs"].get("cr_seasonal", {})
    try:
        fc, pwp = float(stored["field_capacity"]), float(stored["wilting_point"])
    except (KeyError, TypeError, ValueError):
        fc = pwp = None
    try:
        return balance_summary(path, project.basin["area_m2"], fc, pwp)
    except (OSError, ValueError, IndexError):
        return None


def _monthly_series(path) -> list:
    """[year, month, SPI, recharge without, recharge with] from TS_SWY.csv."""
    if not path.is_file():
        return []
    data = np.atleast_2d(np.genfromtxt(path, delimiter=",", skip_header=1))
    months: dict = {}
    for year, month, _, spi, without, with_project, *_ in data:
        item = months.setdefault((int(year), int(month)), [spi, 0.0, 0.0])
        item[1] += np.nan_to_num(without)
        item[2] += np.nan_to_num(with_project)
    return [[y, m, round(float(v[0]), 3), round(v[1]), round(v[2])]
            for (y, m), v in sorted(months.items())]


# Inputs of an activity that hold the same quantity without and with the project
_SCENARIO_PAIRS = (("cn_without", "cn_with"), ("co2e_baseline", "co2e_with"),
                   ("flow_without_ls", "flow_with_ls"), ("et_without_mm", "et_with_mm"),
                   ("depth_without_m", "depth_with_m"), ("area_without_ha", "area_with_ha"),
                   ("inundations_without", "inundations_with"))


def _quality_lines(project) -> list:
    """Water quality benefits of the project, for the assistant (never added across pollutants)."""
    lines = [f"WATER QUALITY BENEFITS ({len(project.wqb)}) as activity | pollutant | indicator | method | result:"]
    for r in project.wqb:
        n = wqb.describe(r)
        pollutant = n["pollutant"] + (f" ({r['constituent']})" if r.get("constituent") else "")
        lines.append(f"- {n['activity']} | {pollutant} | {n['indicator']} | {n['method']} | "
                     f"{_fmt(r['value'])} {r['unit']}")
    for t in wqb.totals(project.wqb):
        if t["count"] > 1:
            name = wqb.catalog()["pollutants"][t["pollutant"]] + (f" ({t['constituent']})" if t["constituent"] else "")
            lines.append(f"Total {name}, {wqb.catalog()['indicators'][t['indicator']].lower()}: "
                         f"{_fmt(t['value'])} {t['unit']}")
    return lines


def _input_info(field, value):
    """One input of a tab for the assistant: a choice gives the name of the option."""
    text = _fmt_text(value["value"])
    if field.type == "choice":
        text = next((o["label"] for o in field.options if o["value"] == text), text)
        return {"name": field.label, "value": text, "options": [o["label"] for o in field.options]}
    if not text:
        text = "empty (optional)" if field.optional else "missing"
    return {"name": field.label, "unit": field.unit, "value": text, "from": value["origin"]}


def _number(text):
    try:
        value = float(str(text).replace(",", ""))
    except ValueError:
        return None
    return value if math.isfinite(value) else None


def _fmt(value):
    """Figures as the model must copy them: rounded, with thousands separators."""
    if isinstance(value, dict):
        return {k: _fmt(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_fmt(v) for v in value]
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return value
    if isinstance(value, int):
        return f"{value:,}"
    if 0 < abs(value) < 1:
        return f"{value:.3g}"
    digits = 0 if abs(value) >= 100 else 2
    return f"{value:,.{digits}f}"


def _fmt_text(text):
    """A typed or database value as the model must copy it; series paths as they are."""
    value = _number(text)
    return text if value is None else _fmt(value)


class _AssistantHost:
    """What the assistant can read (see app/assistant/agent.py). It never calculates."""

    def __init__(self, api: Api):
        self._api = api

    def model(self):
        return self._api._model()

    def activity_names(self):
        return {tab["key"]: f"{tab['name']} ({block['title']})"
                for block in self._api._blocks.values() for tab in block["tabs"]}

    def context(self, screen):
        """screen -- name of the screen, with "/<tab key>" in a thematic block."""
        api = self._api
        screen, _, tab_key = screen.partition("/")
        title = api._blocks.get(screen, {}).get("title", screen or "Home")
        project = api._project
        if project is None:
            return f"Screen: {title}\nNo project is open. Projects are opened from the Home screen."
        state = api._state()["project"]
        basin, portfolio = project.basin, project.portfolio
        header = (f"Project: {project.name} | organization: {state['info']['company'] or '-'} | "
                  f"accounting year: {state['info']['year'] or '-'} | benefits accounted: "
                  + " and ".join({"vwba": "volumetric (VWBA)", "wqba": "water quality (WQBA)"}[f]
                                 for f in project.frameworks))
        quality = _quality_lines(project) if "wqba" in project.frameworks else []
        if not project.has_basin:
            return "\n".join([f"Screen: {title}", header,
                              "The project has no basin: volumetric indicators cannot be calculated yet.",
                              *quality])
        basin_line = (f"Basin area: {basin['area_m2'] / 1e4:,.0f} ha; forest area: "
                      f"{basin['forest_area_m2'] / 1e4:,.0f} ha; river length: "
                      f"{basin['river_length_km']:,.1f} km; lakes and wetlands area: "
                      f"{basin['lakes_area_m2'] / 1e4:,.0f} ha; population: {basin['people']:,.0f}")
        portfolio_line = (
            "Area selected for the project (portfolios, not land use): agricultural "
            f"{portfolio['area_agricultural_ha']:,.0f} ha; conservation "
            f"{portfolio['area_conservation_ha']:,.0f} ha")
        done, missing = [], []
        for block in api._blocks.values():
            for tab in block["tabs"]:
                activity = api._activities[tab["key"]]
                for key, name in activity.indicators.items():
                    item = state["indicators"][key]
                    row = f"- {tab['key']} | {block['title']} | {tab['name']} | {name}"
                    if item["value"] is None:
                        missing.append(row)
                    else:
                        note = " (outdated: recalculate)" if item["stale"] else ""
                        done.append(f"{row} | {item['value']:,.0f} {activity.unit}{note}")
        # The only total of the app (report metric, as in MATLAB): computed here
        parts = [state["indicators"][k]["value"] for k in ("ap2", "cr_soil_water")]
        total = []
        if None not in parts:
            total.append("Report metric “Estimated total volumetric water benefit” "
                         f"(ap2 + seasonal storage): {sum(parts):,.0f} m³/yr")
        screen_line = f"Screen: {title}"
        current = next((t for t in api._blocks.get(screen, {}).get("tabs", [])
                        if t["key"] == tab_key), None)
        if current:
            screen_line += (f". The user is looking at the tab {tab_key} = {current['name']}: "
                            "if the request fits it, it refers to this activity")
        return "\n".join([
            screen_line, header, basin_line, portfolio_line, *total,
            f"CALCULATED INDICATORS ({len(done)}) as activity | block | tab | indicator | result:",
            *done, f"NOT CALCULATED INDICATORS ({len(missing)}):", *missing, *quality])

    def indicator(self, key):
        api = self._api
        with api._lock:
            project = api._require()
            data = api._activity(project, key)
            state = api._state()["project"]["indicators"]
        activity = api._activities[key]
        view, tab = next((v, t) for v, b in api._blocks.items() for t in b["tabs"] if t["key"] == key)
        values = {f["key"]: f for f in data["fields"]}
        result = {
            "block": api._blocks[view]["title"], "tab": tab["name"],
            "objective": tab["objective"], "sub_activities": tab["sub_activities"],
            "method": {"title": activity.method.title,
                       "text": method_in_words(activity.method.body),
                       "formula": "shown in the tab"},
            "inputs": [_input_info(f, values[f.key]) for f in actions.applicable_inputs(
                activity.inputs, {k: v["value"] for k, v in values.items()})],
            "results": [{"indicator": name, "unit": activity.unit,
                         "value": "not calculated" if state[k]["value"] is None
                         else f"{state[k]['value']:,.0f}"} for k, name in activity.indicators.items()],
        }
        if key in actions.PORTFOLIO_ACTIVITIES:
            result["portfolio_rule"] = PORTFOLIO_RULE
        info = indicator_info()
        result["guide_document"] = ", ".join(sorted(
            {info[INDICATORS.index(k)]["Anexo"] for k in activity.indicators}))
        return result

    def analysis(self):
        """Figures the model may compare, computed here so that it never does arithmetic."""
        api = self._api
        with api._lock:
            project = api._require()
            state = api._state()["project"]
            if not project.has_basin:
                return {"rule": "The project has no basin: there are no volumetric indicators to compare.",
                        "calculated": [], "not_calculated": []}
            fields = {key: {f["key"]: f["value"] for f in api._activity(project, key)["fields"]}
                      for key in api._activities}
        names = self.activity_names()
        rows = []
        for key, activity in api._activities.items():
            kind = actions.PORTFOLIO_ACTIVITIES.get(key)
            area = state["portfolio"][actions.PORTFOLIOS[kind][1]] if kind else None
            for indicator, name in activity.indicators.items():
                item = state["indicators"][indicator]
                if item["value"] is None:
                    continue
                row = {"activity": names[key], "indicator": name, "value": item["value"],
                       "unit": activity.unit}
                if area:
                    row["portfolio_area_ha"] = area
                    row["per_hectare"] = item["value"] / area
                if item["stale"]:
                    row["outdated"] = "the portfolio area changed after this result"
                changes = []
                for old, new in _SCENARIO_PAIRS:
                    before, after = _number(fields[key].get(old)), _number(fields[key].get(new))
                    if before is None or after is None:
                        continue
                    labels = {f.key: f.label for f in activity.inputs}
                    change = {"inputs": f"{labels[old]} / {labels[new]}",
                              "without_project": before, "with_project": after,
                              "difference": after - before}
                    if before:
                        change["change_percent"] = 100 * (after - before) / abs(before)
                    changes.append(change)
                if changes:
                    row["scenario_inputs"] = changes
                rows.append(row)
        rows.sort(key=lambda r: -r["value"])
        largest = rows[0]["value"] if rows else 0
        for rank, row in enumerate(rows, 1):
            row["rank"] = rank
            if largest > 0:
                row["percent_of_largest"] = 100 * row["value"] / largest
        basin_ha = project.basin.get("area_m2", 0) / 1e4
        return {"rule": "Each indicator measures a different benefit: compare them, never add them.",
                "basin_area_ha": _fmt(basin_ha),
                "calculated": [{k: _fmt(v) for k, v in row.items()} for row in rows],
                "not_calculated": [f"{names[k]}: {n}" for k, a in api._activities.items()
                                   for i, n in a.indicators.items()
                                   if state["indicators"][i]["value"] is None]}


def _recent(folder: str) -> dict:
    """A recent project for Home: its folder, name and frameworks, read from project.json.

    Without project.json (a project of the earlier version) or if it cannot be
    read: the folder name and both frameworks, as the project opens.
    """
    name, frameworks = Path(folder).name, list(wqb.FRAMEWORKS)
    try:
        data = json.loads((Path(folder) / "project.json").read_text(encoding="utf-8"))
        name = str(data.get("info", {}).get("name") or name)
        frameworks = [f for f in data.get("frameworks", frameworks) if f in wqb.FRAMEWORKS] or frameworks
    except (OSError, ValueError, AttributeError):
        pass
    return {"folder": str(folder), "name": name, "frameworks": frameworks}
