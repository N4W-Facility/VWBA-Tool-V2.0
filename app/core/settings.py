"""User settings, stored outside the code in %LOCALAPPDATA%\\MetaVWBA\\settings.json."""
import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .paths import BASE

DATABASE_FILES = ("CN.csv", "FactorCO2Eq.csv")    # needed to work with a project
# Needed to create basin projects (the files of each region are checked when the basin is made).
# Kept in step with LAYERS, COMMON and REGIONS_FILE of core/basin/database.py (tests/test_basin.py).
BASIN_FILES = ("Basin/Basin_WGS84.shp", "Countries/Countries.shp", "P/Daily/P_2013.nc",
               "ETP/Daily/ETP_2013.nc")
BASIN_FOLDERS = ("BD", "Bio", "CC", "DEM", "ETP", "FlowAcc", "FlowDir", "Ks", "Lakes", "LULC",
                 "MSA", "P", "People", "PMP", "Rivers", "SG", "Smax", "Soil_Depth")
RECENT_MAX = 10      # projects listed under "Recent" on the home page


def settings_path() -> Path:
    root = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(root) / "MetaVWBA" / "settings.json"


@dataclass
class Settings:
    database_path: str = ""      # empty = detect
    model: str = ""              # Ollama model of the assistant; empty = default
    theme: str = ""              # "light", "dark" or empty = as Windows
    recent_projects: list[str] = field(default_factory=list)    # newest first, at most RECENT_MAX

    @classmethod
    def load(cls) -> "Settings":
        """A missing or broken file gives the defaults."""
        try:
            data = json.loads(settings_path().read_text(encoding="utf-8"))
            values = {k: str(v) for k, v in data.items()
                      if k in cls.__annotations__ and k != "recent_projects"}
            recent = data.get("recent_projects")
            recent = [str(p) for p in recent if p] if isinstance(recent, list) else []
            if not recent and data.get("last_project"):      # settings of earlier versions
                recent = [str(data["last_project"])]
            return cls(**values, recent_projects=recent[:RECENT_MAX])
        except (OSError, ValueError, AttributeError, TypeError):
            return cls()

    @property
    def last_project(self) -> str:
        return self.recent_projects[0] if self.recent_projects else ""

    def add_recent(self, folder) -> None:
        """Put the folder first in the recent projects, without repeating it (same folder in other case)."""
        folder = str(folder)
        key = _same_folder(folder)
        self.recent_projects = [folder] + [p for p in self.recent_projects if _same_folder(p) != key]
        del self.recent_projects[RECENT_MAX:]

    def save(self) -> None:
        path = settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    def database(self) -> Path | None:
        """Folder of the global database, or None if it is not found."""
        candidates = [Path(self.database_path)] if self.database_path else []
        candidates.append(BASE.parent / "datos" / "DATABASE")
        return next((c for c in candidates if is_database(c)), None)


def _same_folder(folder: str) -> str:
    """Key to compare folders: Windows paths ignore case and the final separator."""
    return os.path.normcase(os.path.normpath(folder))


def is_database(folder) -> bool:
    return all((Path(folder) / name).is_file() for name in DATABASE_FILES)


def database_missing(folder) -> list[str]:
    """What the folder lacks to work as the global database and create basins (empty = complete)."""
    root = Path(folder)
    files = [n for n in DATABASE_FILES + BASIN_FILES if not (root / n).is_file()]
    return files + [n + "/" for n in BASIN_FOLDERS if not (root / n).is_dir()]
