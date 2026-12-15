"""Modules that only parse questions or describe metrics must not need the DuckDB driver."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
LIGHT_MODULES = (
    "kpi_agent.parser",
    "kpi_agent.metricflow",
    "kpi_agent.__main__",
    "plantpulse_metrics.catalog",
    "plantpulse_data.warehouse",
    "plantpulse_data.pins",
    "plantpulse_synth.saas",
)


@pytest.mark.parametrize("module", LIGHT_MODULES)
def test_module_imports_without_duckdb(module):
    code = f"import sys, {module}; print('duckdb' in sys.modules)"
    result = subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True
    )
    assert result.stdout.strip() == "False", f"{module} imports duckdb"
