"""Copy the local raw schema into the MotherDuck database plantpulse.

Reads MOTHERDUCK_TOKEN from the environment. Run `make data` first so the
local warehouse holds the pinned NASA extract and the synthetic SaaS rows.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb  # noqa: E402

from plantpulse_data.warehouse import LOCAL_WAREHOUSE, MOTHERDUCK_DATABASE, motherduck_token  # noqa: E402

RAW_TABLES = (
    "cycles",
    "rul",
    "cmapss_files",
    "saas_plans",
    "saas_customers",
    "saas_customer_history",
    "saas_subscription_months",
    "saas_asset_assignments",
    "pipeline_run",
)


def main() -> None:
    if not motherduck_token():
        raise SystemExit("Set MOTHERDUCK_TOKEN before loading MotherDuck.")
    if not LOCAL_WAREHOUSE.exists():
        raise SystemExit(f"{LOCAL_WAREHOUSE} is missing. Run make data first.")

    # Connect without a database name, create plantpulse if needed, then attach it.
    con = duckdb.connect("md:")
    try:
        con.execute(f"CREATE DATABASE IF NOT EXISTS {MOTHERDUCK_DATABASE}")
        con.execute(f"ATTACH '{LOCAL_WAREHOUSE}' AS local_source (READ_ONLY)")
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {MOTHERDUCK_DATABASE}.raw")
        counts = {}
        for table in RAW_TABLES:
            target = f"{MOTHERDUCK_DATABASE}.raw.{table}"
            con.execute(
                f"CREATE OR REPLACE TABLE {target} AS SELECT * FROM local_source.raw.{table}"
            )
            counts[table] = con.execute(f"SELECT count(*) FROM {target}").fetchone()[0]
            local = con.execute(f"SELECT count(*) FROM local_source.raw.{table}").fetchone()[0]
            if counts[table] != local:
                raise SystemExit(f"raw.{table}: MotherDuck has {counts[table]} rows, local has {local}")
    finally:
        con.close()
    print(f"Loaded raw schema into MotherDuck database {MOTHERDUCK_DATABASE}: {counts}")


if __name__ == "__main__":
    main()
