"""Run a MetricFlow query. This module does not open the warehouse itself."""

from __future__ import annotations

import csv
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from plantpulse_data.warehouse import dbt_target

ROOT = Path(__file__).resolve().parents[1]


def mf_binary(root: Path | None = None) -> Path | None:
    """The project venv's mf (make install), else mf on PATH (CI installs into the runner's Python)."""
    local = (root or ROOT) / ".venv" / "bin" / "mf"
    if local.exists():
        return local
    found = shutil.which("mf")
    return Path(found) if found else None


def query(metric: str, group_by: tuple[str, ...]) -> list[dict[str, str]]:
    binary = mf_binary()
    if binary is None:
        raise RuntimeError("MetricFlow is not installed. Run make install and make build first.")
    with tempfile.TemporaryDirectory() as tmp:
        destination = Path(tmp) / "result.csv"
        command = [
            str(binary),
            "query",
            "--metrics",
            metric,
            "--csv",
            str(destination),
            "--decimals",
            "6",
        ]
        if group_by:
            command.extend(["--group-by", ",".join(group_by), "--order", group_by[0]])
        env = os.environ.copy()
        env["DBT_PROFILES_DIR"] = str(ROOT)
        env["DBT_TARGET"] = dbt_target()
        env["DBT_SEND_ANONYMOUS_USAGE_STATS"] = "false"
        completed = subprocess.run(
            command,
            cwd=ROOT,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        if completed.returncode != 0:
            detail = (completed.stderr or completed.stdout).strip()
            raise RuntimeError(f"MetricFlow rejected the query for {metric}: {detail}")
        with destination.open(newline="", encoding="utf-8") as handle:
            return list(csv.DictReader(handle))
