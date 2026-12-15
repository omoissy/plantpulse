"""Pick the warehouse a reader connects to: local DuckDB, or MotherDuck when a token is set."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import duckdb

ROOT = Path(__file__).resolve().parents[1]
LOCAL_WAREHOUSE = ROOT / "data" / "warehouse" / "plantpulse.duckdb"
MOTHERDUCK_DATABASE = "plantpulse"


def motherduck_token() -> str:
    """The MotherDuck token from the environment, or an empty string."""
    for name in ("MOTHERDUCK_TOKEN", "motherduck_token"):
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return ""


def use_motherduck() -> bool:
    """Readers use MotherDuck only when a token is present and PLANTPULSE_WAREHOUSE is not 'local'."""
    if os.environ.get("PLANTPULSE_WAREHOUSE", "").strip().lower() == "local":
        return False
    return bool(motherduck_token())


def dbt_target() -> str:
    """The dbt/MetricFlow target that matches the reader's warehouse."""
    return "motherduck" if use_motherduck() else "dev"


def warehouse_label() -> str:
    return f"MotherDuck md:{MOTHERDUCK_DATABASE}" if use_motherduck() else "local DuckDB"


def connect_readonly() -> duckdb.DuckDBPyConnection:
    """Open the selected warehouse. Callers only run SELECT statements."""
    # Imported here so the KPI parser, the metric catalog and MetricFlow queries
    # run without the DuckDB driver (tests/python/test_import_boundaries.py).
    import duckdb

    if use_motherduck():
        # The token is read from the environment by the MotherDuck extension.
        return duckdb.connect(f"md:{MOTHERDUCK_DATABASE}")
    return duckdb.connect(str(LOCAL_WAREHOUSE), read_only=True)
