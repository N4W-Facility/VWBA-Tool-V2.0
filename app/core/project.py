"""A basin project: its folder, project.json and layers.

Folder layout (the same as the MATLAB tool):
    01-Basins/  02-Biophysic/  03-Porfolio/  04-Report/  project.json

A MATLAB project (Project.mat) is converted to project.json the first time it
is opened. The MATLAB file is not modified.
"""
import json
import os
from pathlib import Path

import numpy as np

from .raster import Raster, cell_areas, clipped_cellsize, read_raster, write_raster

PROJECT_FILE = "project.json"
MATLAB_FILE = "Project.mat"
SCHEMA_VERSION = 1

BASIC = "02-Biophysic"
PORTFOLIO_DIR = "03-Porfolio"          # spelled as in the MATLAB tool
REPORT_DIR = "04-Report"

# project.json key -> (field of the MATLAB UserData struct, default)
_INFO = {
    "name": ("ProjectName", ""), "author": ("Author", ""),
    "company": ("Company", ""), "description": ("Description", ""),
    "year": ("AccountingYear", ""),       # only shown in the report; not in MATLAB projects
}
_BASIN = {
    "region": ("NameRegion", ""), "area_m2": ("BasinArea", 0.0),
    "forest_area_m2": ("ForestArea", 0.0), "river_length_km": ("LengthRivers", 0.0),
    "lakes_area_m2": ("LakesArea", 0.0), "biodiversity_areas_m2": ("AreaBio", []),
    "people": ("People", 0.0),
}
AREA_BASIS = "wgs84"
"""basin["area_basis"] of projects whose areas come from the real pixel areas."""

# Indicators calculated with values taken from the basin layers (areas and
# area-weighted means). They are calculated again after a change of area.
AREA_DEPENDENT = ("ap1", "ap2", "wcn5", "cr_runoff", "cr_recharge", "cr_soil_water")

FRAMEWORKS = ("vwba", "wqba")
"""vwba: volumetric benefits (needs a basin); wqba: water quality benefits (user values only)."""

DEFAULT_PORTFOLIO = {
    "area_agricultural_ha": 0.0, "area_conservation_ha": 0.0, "conservation_percent": 50.0,
}


class ProjectError(Exception):
    """The folder is not a valid project."""


def check_frameworks(frameworks) -> list:
    """The frameworks chosen by the user, in the order of FRAMEWORKS."""
    chosen = [f for f in FRAMEWORKS if f in (frameworks or ())]
    if not chosen:
        raise ProjectError("Choose at least one kind of benefit: volumetric or water quality")
    return chosen


def _plain(value):
    """MATLAB values (numpy scalars and arrays) as JSON types."""
    if isinstance(value, np.ndarray):
        return [_plain(v) for v in value.ravel()]
    if isinstance(value, np.generic):
        return value.item()
    return str(value) if isinstance(value, str) else value


def read_matlab_project(path) -> dict:
    """Content of project.json built from a MATLAB Project.mat."""
    from scipy.io import loadmat

    try:
        user = loadmat(path, squeeze_me=True, struct_as_record=False)["UserData"]
    except (OSError, ValueError, KeyError, NotImplementedError) as exc:
        raise ProjectError(f"{Path(path).name} could not be read as a project: {exc}") from exc

    def section(spec):
        out = {}
        for key, (field, default) in spec.items():
            value = _plain(getattr(user, field, default))
            if isinstance(default, str) and not isinstance(value, str):
                value = default          # MATLAB stores empty text as an empty array
            if isinstance(default, list) and not isinstance(value, list):
                value = [value]
            out[key] = value
        return out

    return {"schema_version": SCHEMA_VERSION, "info": section(_INFO), "basin": section(_BASIN),
            "portfolio": dict(DEFAULT_PORTFOLIO), "inputs": {}, "results": {}}


def _upgrade_ggi5(data: dict) -> None:
    """GGI5 saved before the correction of 2026-12-09 (docs/estado.md).

    The old form had one area and one number of inundations for both
    conditions, and its result was "without - with". The values go to both
    conditions and the result changes sign: the same as calculating again.
    """
    old = data["inputs"].get("ggi5", {})
    if "area_ha" not in old:
        return
    area, times = old.pop("area_ha"), old.pop("inundations", "1")
    old.update({"area_without_ha": area, "area_with_ha": area,
                "inundations_without": times, "inundations_with": times})
    if data["results"].get("ggi5") is not None:
        data["results"]["ggi5"] = -data["results"]["ggi5"]


def _upgrade_ggi7(data: dict) -> None:
    """GGI7 saved before the correction of 2026-12-09 (docs/estado.md).

    The evaporation is now multiplied by the water surface of the intervention,
    a field the old form did not have. Without evaporation the result does not
    change (surface 0). With evaporation the old result was wrong and is
    removed, so that the tab asks to calculate again.
    """
    old = data["inputs"].get("ggi7")
    if not old or "water_surface_ha" in old:
        return
    try:
        evaporation = float(old.get("evaporation_mm") or 0)
    except ValueError:
        evaporation = 1.0
    if evaporation == 0:
        old["water_surface_ha"] = "0"
    else:
        data["results"].pop("ggi7", None)


# Version of the soil water balance of A-15 (docs/estado.md). Results of CR recharge and
# seasonal storage calculated with an older balance are removed when the project opens.
A15_BALANCE = "swat-2026-12-09"
A15_DEPENDENT = ("cr_recharge", "cr_soil_water")


def _upgrade_a15(data: dict) -> None:
    """CR recharge and seasonal storage saved before the correction of the A-15 balance.

    The old balance took the whole potential ET also from a dry soil and did not
    close; its results are removed so that the tabs ask to calculate again.
    """
    methods = data.setdefault("methods", {})
    if methods.get("a15") == A15_BALANCE:
        return
    for key in A15_DEPENDENT:
        data["results"].pop(key, None)
    methods["a15"] = A15_BALANCE


class Project:
    def __init__(self, folder, data: dict):
        self.folder = Path(folder)
        self.data = data
        data.setdefault("portfolio", dict(DEFAULT_PORTFOLIO))
        data.setdefault("inputs", {})
        data.setdefault("results", {})
        data.setdefault("wqb", [])
        _upgrade_ggi5(data)
        _upgrade_ggi7(data)
        _upgrade_a15(data)

    # -- opening and saving ------------------------------------------------

    @classmethod
    def open(cls, folder) -> "Project":
        folder = Path(folder)
        json_path = folder / PROJECT_FILE
        if json_path.is_file():
            try:
                data = json.loads(json_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                raise ProjectError(f"{PROJECT_FILE} could not be read: {exc}") from exc
            if not isinstance(data, dict) or "info" not in data or "basin" not in data:
                raise ProjectError(f"{PROJECT_FILE} lacks the 'info' and 'basin' sections")
            project = cls(folder, data)
            project._check()
            if project._upgrade_area():
                project.save()
        elif (folder / MATLAB_FILE).is_file():
            project = cls(folder, read_matlab_project(folder / MATLAB_FILE))
            project._check()
            project._upgrade_area()
            project.save()
        else:
            raise ProjectError(f"The folder has neither {PROJECT_FILE} nor {MATLAB_FILE}")
        return project

    @classmethod
    def create(cls, folder, info: dict, frameworks) -> "Project":
        """A project without a basin (water quality benefits only, for now).

        folder -- new or empty folder. A basin can be added later (Edit basin).
        """
        folder = Path(folder)
        if not str(info.get("name", "")).strip():
            raise ProjectError("Write a project name")
        if folder.exists() and (not folder.is_dir() or any(folder.iterdir())):
            raise ProjectError("Choose a new or empty folder for the project")
        data = {"schema_version": SCHEMA_VERSION,
                "info": {k: str(info.get(k, "")).strip() for k in _INFO},
                "frameworks": check_frameworks(frameworks), "basin": {},
                "portfolio": dict(DEFAULT_PORTFOLIO), "inputs": {}, "results": {}, "wqb": []}
        folder.mkdir(parents=True, exist_ok=True)
        project = cls(folder, data)
        project.save()
        return project

    def _check(self):
        if "frameworks" in self.data:
            # Projects of this app can be opened without a basin (it is added later)
            if not isinstance(self.data["frameworks"], list) or not self.frameworks:
                raise ProjectError(f"{PROJECT_FILE} has no valid 'frameworks'")
            return
        if not self.basin.get("area_m2", 0) > 0:
            raise ProjectError("The project has no basin area: create the basin first")
        if not (self.folder / BASIC).is_dir():
            raise ProjectError(f"The folder {BASIC} is missing")

    def _upgrade_area(self) -> bool:
        """Basin area from the real area of each pixel (correction of docs/estado.md).

        Projects made before took (pixel size x 110 567 m)^2 for every pixel,
        which overstates the area away from the equator (+13 % at 28 degrees).
        The area is calculated again from the basin pixels of LULC.tif and the
        results that depend on it are removed, so that their tabs ask to
        calculate again. Returns True if the project changed.
        """
        if self.basin.get("area_basis") == AREA_BASIS or not self.has_basin:
            return False
        try:
            land = self.raster("LULC")
        except (OSError, ValueError, KeyError):
            return False               # without the layer the stored area is kept
        inside = np.isfinite(land.data.astype(float))
        area = float((inside * cell_areas(land)).sum())
        if not area > 0:
            return False
        self.basin["area_m2"] = area
        self.basin["area_basis"] = AREA_BASIS
        for key in AREA_DEPENDENT:
            self.results.pop(key, None)
        return True

    def cell_areas(self, name: str) -> np.ndarray:
        """Real area (m2) of the pixels of each row of a layer, shape (rows, 1)."""
        return cell_areas(self.raster(name))

    def save(self) -> None:
        target = self.folder / PROJECT_FILE
        temporary = target.with_suffix(".json.tmp")
        temporary.write_text(json.dumps(self.data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(temporary, target)

    # -- content ------------------------------------------------------------

    @property
    def info(self) -> dict:
        return self.data["info"]

    @property
    def basin(self) -> dict:
        return self.data["basin"]

    @property
    def frameworks(self) -> list:
        """Benefits the project accounts for (FRAMEWORKS). Projects saved before: both."""
        return [f for f in self.data.get("frameworks", FRAMEWORKS) if f in FRAMEWORKS]

    @property
    def has_basin(self) -> bool:
        return self.basin.get("area_m2", 0) > 0 and (self.folder / BASIC).is_dir()

    @property
    def wqb(self) -> list:
        """Water quality benefits: one record per activity × pollutant × indicator (core/wqb.py)."""
        return self.data["wqb"]

    @property
    def portfolio(self) -> dict:
        return self.data["portfolio"]

    @property
    def name(self) -> str:
        return self.info.get("name") or self.folder.name

    @property
    def results(self) -> dict:
        """{indicator key: value} of the calculated indicators."""
        return self.data["results"]

    # -- files --------------------------------------------------------------

    def series_path(self, name: str) -> Path:
        """02-Biophysic/<name>.csv, e.g. P, ETP or CS."""
        return self.folder / BASIC / f"{name}.csv"

    def raster(self, name: str) -> Raster:
        """A layer of 02-Biophysic, with its real pixel size."""
        layer = read_raster(self.folder / BASIC / f"{name}.tif")
        return layer._replace(cellsize=clipped_cellsize(layer))

    def layer(self, name: str) -> np.ndarray:
        return self.raster(name).data

    def portfolio_path(self, name: str) -> Path:
        return self.folder / PORTFOLIO_DIR / f"{name}.tif"

    def portfolio_layer(self, name: str) -> np.ndarray:
        path = self.portfolio_path(name)
        if not path.is_file():
            raise ProjectError("Create the portfolio of this activity first")
        return read_raster(path).data

    def write_portfolio(self, name: str, data, geotags: dict) -> Path:
        path = self.portfolio_path(name)
        write_raster(path, data, geotags)
        return path

    def relative(self, path) -> str:
        """Path to store in project.json: relative when inside the project."""
        path = Path(path)
        try:
            return path.relative_to(self.folder).as_posix()
        except ValueError:
            return str(path)

    def absolute(self, text: str) -> Path:
        path = Path(text)
        return path if path.is_absolute() else self.folder / path
