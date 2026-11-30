"""PDF of the HTML report, printed by Microsoft Edge without a window."""
import os
import subprocess
import tempfile
from pathlib import Path


def find_edge() -> Path | None:
    for variable in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA"):
        root = os.environ.get(variable)
        if root:
            path = Path(root) / "Microsoft" / "Edge" / "Application" / "msedge.exe"
            if path.is_file():
                return path
    return None


def html_to_pdf(source, target, timeout: float = 120) -> Path:
    """Write target from the HTML file. Raises OSError if it cannot be done."""
    edge = find_edge()
    if edge is None:
        raise OSError("Microsoft Edge was not found, so the PDF cannot be created")
    source, target = Path(source).resolve(), Path(target).resolve()
    target.unlink(missing_ok=True)
    # A separate profile: it works even with Edge already open
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        try:
            subprocess.run(
                [str(edge), "--headless=new", "--disable-gpu", "--no-first-run",
                 f"--user-data-dir={profile}", "--no-pdf-header-footer",
                 f"--print-to-pdf={target}", source.as_uri()],
                check=True, timeout=timeout, capture_output=True,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except subprocess.SubprocessError as exc:
            raise OSError(f"The PDF could not be created: {exc}") from exc
    if not target.is_file():
        raise OSError("The PDF could not be created (is it open in another program?)")
    return target
