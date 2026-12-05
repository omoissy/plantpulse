"""Download C-MAPSS, verify pins, generate synthetic SaaS rows, load DuckDB."""

from __future__ import annotations

import json
import platform
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import duckdb  # noqa: E402
import pandas as pd  # noqa: E402

from plantpulse_data.download import ensure_zip, extract_and_verify  # noqa: E402
from plantpulse_data.pins import seed_file_rows, seed_source_pin  # noqa: E402
from plantpulse_synth import SYNTHETIC_SEED  # noqa: E402
from plantpulse_synth.saas import AssetRef, generate  # noqa: E402

RAW_DIR = ROOT / "data" / "raw" / "cmapss"
ZIP_PATH = RAW_DIR / "CMAPSSData.zip"
EXTRACT_DIR = RAW_DIR / "extracted"
WAREHOUSE = ROOT / "data" / "warehouse" / "plantpulse.duckdb"
MANIFEST_PATH = ROOT / "data" / "provenance" / "latest_run_manifest.json"

SENSOR_COLUMNS = [f"s_{index:02d}" for index in range(1, 22)]
CYCLE_COLUMNS = [
    "source_file",
    "dataset",
    "split",
    "unit_number",
    "cycle",
    "setting_1",
    "setting_2",
    "setting_3",
    *SENSOR_COLUMNS,
]


def _git_commit() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def _parse_cycle_file(path: Path) -> list[tuple]:
    dataset = path.name.split("_")[1].split(".")[0]
    split = "train" if path.name.startswith("train_") else "test"
    rows: list[tuple] = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            parts = line.split()
            if len(parts) != 26:
                raise RuntimeError(f"{path.name} has {len(parts)} columns, expected 26")
            values = [int(parts[0]), int(parts[1]), *[float(value) for value in parts[2:]]]
            rows.append((path.name, dataset, split, *values))
    return rows


def _parse_rul_file(path: Path) -> list[tuple]:
    dataset = path.name.split("_")[1].split(".")[0]
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            rows.append((path.name, dataset, line_number, int(float(line.strip()))))
    return rows


def _check_seed_counts(file_records: list[dict[str, object]]) -> None:
    expected = {row["source_file"]: row for row in seed_file_rows()}
    for record in file_records:
        pin = expected[record["source_file"]]
        if pin["sha256"] != record["sha256"] or int(pin["byte_count"]) != record["byte_count"]:
            raise RuntimeError(f"Seed pin drifted for {record['source_file']}")
        if pin["row_count"] and int(pin["row_count"]) != record["row_count"]:
            raise RuntimeError(
                f"{record['source_file']} row count {record['row_count']} != seed {pin['row_count']}"
            )


def _register(con: duckdb.DuckDBPyConnection, name: str, rows: list[tuple], columns: str) -> None:
    con.execute(f"create or replace temp table {name}_load ({columns})")
    if not rows:
        return
    placeholders = ", ".join(["?"] * len(rows[0]))
    con.executemany(f"insert into {name}_load values ({placeholders})", rows)


def main() -> None:
    started = datetime.now(timezone.utc)
    pin = seed_source_pin()
    if int(pin["synthetic_seed"]) != SYNTHETIC_SEED:
        raise RuntimeError("Synthetic seed in the pin seed does not match the generator")

    zip_meta = ensure_zip(ZIP_PATH)
    if zip_meta["sha256"] != pin["zip_sha256"]:
        raise RuntimeError("Zip digest does not match seeds/expected_source_pin.csv")
    file_records = extract_and_verify(ZIP_PATH, EXTRACT_DIR)
    _check_seed_counts(file_records)

    cycle_rows: list[tuple] = []
    rul_rows: list[tuple] = []
    for record in file_records:
        path = EXTRACT_DIR / str(record["source_file"])
        name = path.name
        if name.startswith(("train_", "test_")):
            cycle_rows.extend(_parse_cycle_file(path))
        elif name.startswith("RUL_"):
            rul_rows.extend(_parse_rul_file(path))

    WAREHOUSE.parent.mkdir(parents=True, exist_ok=True)
    if WAREHOUSE.exists():
        WAREHOUSE.unlink()
    con = duckdb.connect(str(WAREHOUSE))
    con.execute("create schema if not exists raw")
    ingested_at = datetime.now(timezone.utc).replace(tzinfo=None)

    cycle_sql = ", ".join(
        ["source_file varchar", "dataset varchar", "split varchar", "unit_number integer", "cycle integer"]
        + [f"{column} double" for column in ["setting_1", "setting_2", "setting_3", *SENSOR_COLUMNS]]
    )
    _register(con, "cycles", cycle_rows, cycle_sql)
    con.execute(
        """
        create or replace table raw.cycles as
        select *, ?::timestamp as ingested_at
        from cycles_load
        """,
        [ingested_at],
    )
    _register(
        con,
        "rul",
        rul_rows,
        "source_file varchar, dataset varchar, unit_number integer, rul integer",
    )
    con.execute(
        """
        create or replace table raw.rul as
        select *, ?::timestamp as ingested_at
        from rul_load
        """,
        [ingested_at],
    )
    con.execute(
        """
        create or replace table raw.cmapss_files (
            source_file varchar,
            sha256 varchar,
            byte_count bigint,
            row_count bigint,
            ingested_at timestamp
        )
        """
    )
    con.executemany(
        "insert into raw.cmapss_files values (?, ?, ?, ?, ?)",
        [
            (row["source_file"], row["sha256"], row["byte_count"], row["row_count"], ingested_at)
            for row in file_records
        ],
    )

    asset_rows = con.execute(
        """
        select
            dataset || '_' || split || '_' || cast(unit_number as varchar) as asset_id,
            max(cycle) as max_cycle
        from raw.cycles
        group by 1
        """
    ).fetchall()
    assets = [AssetRef(asset_id=row[0], max_cycle=int(row[1])) for row in asset_rows]
    synthetic = generate(assets, SYNTHETIC_SEED)

    _load_frame(con, "raw.saas_plans", synthetic["plans"], ingested_at)
    _load_frame(con, "raw.saas_customers", synthetic["customers"], ingested_at)
    _load_frame(con, "raw.saas_customer_history", synthetic["customer_history"], ingested_at)
    _load_frame(con, "raw.saas_subscription_months", synthetic["subscription_months"], ingested_at)
    _load_frame(con, "raw.saas_asset_assignments", synthetic["asset_assignments"], ingested_at)

    run_id = str(uuid.uuid4())
    con.execute(
        """
        create or replace table raw.pipeline_run (
            run_id varchar,
            ingested_at timestamp,
            zip_sha256 varchar,
            zip_md5 varchar,
            source_url varchar,
            synthetic_seed integer,
            git_commit varchar,
            is_synthetic_saas boolean
        )
        """
    )
    con.execute(
        "insert into raw.pipeline_run values (?, ?, ?, ?, ?, ?, ?, true)",
        [
            run_id,
            ingested_at,
            zip_meta["sha256"],
            zip_meta["md5"],
            zip_meta["url"],
            SYNTHETIC_SEED,
            _git_commit(),
        ],
    )

    row_counts = {
        name: con.execute(f"select count(*) from raw.{name}").fetchone()[0]
        for name in [
            "cycles",
            "rul",
            "cmapss_files",
            "saas_plans",
            "saas_customers",
            "saas_customer_history",
            "saas_subscription_months",
            "saas_asset_assignments",
            "pipeline_run",
        ]
    }
    finished = datetime.now(timezone.utc)
    manifest = {
        "run_id": run_id,
        "started_at": started.isoformat(),
        "finished_at": finished.isoformat(),
        "git_commit": _git_commit(),
        "python_version": platform.python_version(),
        "duckdb_version": duckdb.__version__,
        "zip_sha256": zip_meta["sha256"],
        "zip_md5": zip_meta["md5"],
        "source_url": zip_meta["url"],
        "synthetic_seed": SYNTHETIC_SEED,
        "files": file_records,
        "row_counts": row_counts,
        "lineage": {
            "nasa_zip": "raw.cycles, raw.rul, raw.cmapss_files",
            "synthetic_saas_seed_42": (
                "raw.saas_plans, raw.saas_customers, raw.saas_customer_history, "
                "raw.saas_subscription_months, raw.saas_asset_assignments"
            ),
            "note": "Subscription, customer, revenue, repair duration, and calendar dates are synthetic or modeled.",
        },
    }
    MANIFEST_PATH.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, default=str) + "\n", encoding="utf-8")
    con.close()
    print(json.dumps({"warehouse": str(WAREHOUSE), "row_counts": row_counts, "run_id": run_id}, indent=2))


def _load_frame(con: duckdb.DuckDBPyConnection, table: str, rows: list[dict], ingested_at: datetime) -> None:
    if not rows:
        raise RuntimeError(f"Refusing to load empty synthetic table {table}")
    columns = list(rows[0].keys())
    con.register("frame_rows", pd.DataFrame(rows))
    select_list = ", ".join(columns)
    con.execute(
        f"""
        create or replace table {table} as
        select {select_list}, ?::timestamp as ingested_at
        from frame_rows
        """,
        [ingested_at],
    )
    con.unregister("frame_rows")


if __name__ == "__main__":
    main()
