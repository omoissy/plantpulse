"""Run every headline metric through MetricFlow. No warehouse SQL."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kpi_agent.metricflow import mf_binary  # noqa: E402
from plantpulse_data.warehouse import dbt_target  # noqa: E402
from plantpulse_metrics.catalog import HEADLINE  # noqa: E402

OUT = ROOT / "target" / "metricflow"


def _query(mf: Path, metric: str, group_by: tuple[str, ...], destination: Path) -> None:
    command = [
        str(mf),
        "query",
        "--metrics",
        metric,
        "--csv",
        str(destination),
        "--decimals",
        "6",
    ]
    if group_by:
        command.extend(["--group-by", ",".join(group_by)])
        command.extend(["--order", group_by[0]])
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
    if completed.returncode != 0 or not destination.exists() or destination.stat().st_size == 0:
        raise RuntimeError(
            f"MetricFlow failed for {metric} group_by={group_by or 'none'}\n"
            f"{completed.stdout}\n{completed.stderr}"
        )


def main() -> None:
    mf = mf_binary(ROOT)
    if mf is None:
        raise RuntimeError("MetricFlow CLI is not installed. Run make install.")
    OUT.mkdir(parents=True, exist_ok=True)
    for spec in HEADLINE:
        slug = spec.name if not spec.default_group_by else f"{spec.name}__{'__'.join(spec.default_group_by)}"
        _query(mf, spec.name, spec.default_group_by, OUT / f"{slug}.csv")
        dataset_group = next((name for name in spec.group_bys if name.endswith("dataset")), None)
        if dataset_group:
            _query(mf, spec.name, (dataset_group,), OUT / f"{spec.name}__dataset.csv")
    print(f"MetricFlow queries wrote {len(list(OUT.glob('*.csv')))} files to {OUT}")


if __name__ == "__main__":
    main()
