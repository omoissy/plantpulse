"""Re-run the merge models and require the grain counts to stay put."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from plantpulse_data.tools import tool_path

ROOT = Path(__file__).resolve().parents[1]
WAREHOUSE = ROOT / "data" / "warehouse" / "plantpulse.duckdb"


def _counts() -> dict[str, int]:
    import duckdb

    connection = duckdb.connect(str(WAREHOUSE), read_only=True)
    try:
        return {
            name: connection.execute(f"select count(*) from marts.{name}").fetchone()[0]
            for name in ("fact_cycle", "fact_asset_day")
        }
    finally:
        connection.close()


def main() -> None:
    before = _counts()
    env = os.environ.copy()
    env["DBT_PROFILES_DIR"] = str(ROOT)
    env["DBT_SEND_ANONYMOUS_USAGE_STATS"] = "false"
    dbt = tool_path("dbt")
    if dbt is None:
        raise SystemExit("dbt is not installed. Run make install first.")
    subprocess.run(
        [str(dbt), "run", "--select", "fact_cycle", "fact_asset_day"],
        cwd=ROOT,
        env=env,
        check=True,
    )
    after = _counts()
    if before != after:
        raise SystemExit(f"Incremental merge changed grain counts: before={before} after={after}")
    print(f"Incremental merge kept grain counts {after}")


if __name__ == "__main__":
    main()
