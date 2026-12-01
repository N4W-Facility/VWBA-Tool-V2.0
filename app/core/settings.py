"""User settings, stored outside the code in %LOCALAPPDATA%\\MetaVWBA\\settings.json."""
import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path

from .paths import BASE

DATABASE_FILES = ("CN.csv", "FactorCO2Eq.csv")    # needed to work with a project
# Needed to create basin projects (the files of each region are checked when the basin is made).
# Kept in step with LAYERS, COMMON and REGIONS_FILE of core/basin/database.py (tests/test_basin.py).
BASIN_FILES = ("Basin/Basin_WGS84.shp", "Countries/Countries.shp", "P/P.mat", "ETP/ETP.mat")
BASIN_FOLDERS = ("BD", "Bio", "CC", "DEM", "ETP", "FlowAcc", "FlowDir", "Ks", "Lakes", "LULC",
                 "MSA", "P", "People", "PMP", "Rivers", "SG", "Smax", "Soil_Depth")


def settings_path() -> Path:
    root = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(root) / "MetaVWBA" / "settings.json"


@dataclass
class Settings:
    database_path: str = ""      # empty = detect
    last_project: str = ""
    model: str = ""              # Ollama model of the assistant; empty = default
    theme: str = ""              # "light", "dark" or empty = as Windows

    @classmethod
    def load(cls) -> "Settings":
        """A missing or broken file gives the defaults."""
        try:
            data = json.loads(settings_path().read_text(encoding="utf-8"))
            return cls(**{k: str(v) for k, v in data.items() if k in cls.__annotations__})
        except (OSError, ValueError, AttributeError):
            return cls()

    def save(self) -> None:
        path = settings_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    def database(self) -> Path | None:
        """Folder of the global database, or None if it is not found."""
        candidates = [Path(self.database_path)] if self.database_path else []
        candidates.append(BASE.parent / "datos" / "DATABASE")
        return next((c for c in candidates if is_database(c)), None)


def is_database(folder) -> bool:
    return all((Path(folder) / name).is_file() for name in DATABASE_FILES)


def database_missing(folder) -> list[str]:
    """What the folder lacks to work as the global database and create basins (empty = complete)."""
    root = Path(folder)
    files = [n for n in DATABASE_FILES + BASIN_FILES if not (root / n).is_file()]
    return files + [n + "/" for n in BASIN_FOLDERS if not (root / n).is_dir()]
