"""Find a command-line tool such as dbt or mf.

`make install` puts the tools in the project venv; CI installs them into the runner's
Python, so they are on PATH. Scripts call tool_path instead of naming `.venv` paths
(tests/python/test_tools.py fails if any other module does).
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def tool_path(name: str, root: Path | None = None) -> Path | None:
    """The project venv's copy of `name`, else the one on PATH, else None."""
    local = (root or ROOT) / ".venv" / "bin" / name
    if local.exists():
        return local
    found = shutil.which(name)
    return Path(found) if found else None
