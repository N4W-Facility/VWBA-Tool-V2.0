"""Application package."""
import os
import sys
from pathlib import Path


def _add_conda_dll_folder() -> None:
    """Let numpy find the conda libraries when the environment is not activated.

    Without it, running python.exe directly closes Python (exit code 127) on the
    first linear algebra call. Must run before numpy is imported.
    """
    folder = Path(sys.prefix) / "Library" / "bin"
    path = os.environ.get("PATH", "")
    if os.name == "nt" and folder.is_dir() and str(folder) not in path.split(os.pathsep):
        os.environ["PATH"] = str(folder) + os.pathsep + path


_add_conda_dll_folder()

# The same for the data folders of GDAL and PROJ (set when the environment is activated)
for _variable, _folder in (("GDAL_DATA", "gdal"), ("PROJ_DATA", "proj")):
    _data = os.path.join(sys.prefix, "Library", "share", _folder)
    if not os.environ.get(_variable) and os.path.isdir(_data):
        os.environ[_variable] = _data
