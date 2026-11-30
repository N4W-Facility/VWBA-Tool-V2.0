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

from .raster import Raster, clipped_cellsize, read_raster, write_raster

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
DEFAULT_PORTFOLIO = {
    "area_agricultural_ha": 0.0, "area_conservation_ha": 0.0, "conservation_percent": 50.0,
}


class ProjectError(Exception):
    """The folder is not a valid project."""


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


class Project:
    def __init__(self, folder, data: dict):
        self.folder = Path(folder)
        self.data = data
        data.setdefault("portfolio", dict(DEFAULT_PORTFOLIO))
        data.setdefault("inputs", {})
        data.setdefault("results", {})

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
        elif (folder / MATLAB_FILE).is_file():
            project = cls(folder, read_matlab_project(folder / MATLAB_FILE))
            project._check()
            project.save()
        else:
            raise ProjectError(f"The folder has neither {PROJECT_FILE} nor {MATLAB_FILE}")
        return project

    def _check(self):
        if not self.basin.get("area_m2", 0) > 0:
            raise ProjectError("The project has no basin area: create the basin first")
        if not (self.folder / BASIC).is_dir():
            raise ProjectError(f"The folder {BASIC} is missing")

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
