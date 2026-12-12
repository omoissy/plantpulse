"""Shape MetricFlow outputs and a few mart aggregates for the dashboard."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from plantpulse_data.warehouse import connect_readonly, warehouse_label  # noqa: E402

MF = ROOT / "target" / "metricflow"
OUT = ROOT / "dashboard" / "published"


def _rows(name: str) -> list[dict[str, str]]:
    path = MF / name
    if not path.exists():
        raise RuntimeError(f"Missing MetricFlow output {path}. Run make metrics.")
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _column(row: dict[str, str], suffix: str) -> str:
    for key in row:
        if key.lower() == suffix.lower() or key.lower().endswith("__" + suffix.lower()):
            return key
    raise RuntimeError(f"Column {suffix} not in {list(row)}")


def _value(row: dict[str, str], metric: str) -> str:
    return row[_column(row, metric)]


def _write(name: str, rows: list[dict[str, object]]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    if not rows:
        raise RuntimeError(f"Refusing to write empty extract {name}")
    with (OUT / name).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _group_value(row: dict[str, str], suffix: str) -> str:
    return row[_column(row, suffix)]


def _reliability() -> None:
    uptime = {_group_value(row, "dataset"): _value(row, "uptime_pct") for row in _rows("uptime_pct__dataset.csv")}
    util = {_group_value(row, "dataset"): _value(row, "utilization") for row in _rows("utilization__dataset.csv")}
    mtbf = {_group_value(row, "dataset"): _value(row, "mtbf") for row in _rows("mtbf__dataset.csv")}
    mttr = {_group_value(row, "dataset"): _value(row, "mttr") for row in _rows("mttr__dataset.csv")}
    # MTTR is null on test-only groups that have no repairs. Keep the dataset key when present.
    datasets = sorted(set(uptime) | set(util) | set(mtbf) | set(mttr))
    _write(
        "reliability_by_dataset.csv",
        [
            {
                "dataset": dataset,
                "uptime_pct": uptime.get(dataset, ""),
                "utilization": util.get(dataset, ""),
                "mtbf_hours": mtbf.get(dataset, ""),
                "mttr_hours": mttr.get(dataset, ""),
            }
            for dataset in datasets
            if dataset
        ],
    )


def _revenue() -> None:
    frames = {
        "mrr": _rows("mrr__metric_time__month.csv"),
        "arr": _rows("arr__metric_time__month.csv"),
        "gross_revenue_churn": _rows("gross_revenue_churn__metric_time__month.csv"),
        "logo_churn": _rows("logo_churn__metric_time__month.csv"),
        "net_revenue_retention": _rows("net_revenue_retention__metric_time__month.csv"),
    }
    months: dict[str, dict[str, str]] = {}
    for metric, rows in frames.items():
        for row in rows:
            month = row.get("metric_time__month") or row.get("month_start__month")
            if not month:
                raise RuntimeError(f"No month column in {metric} row {row}")
            months.setdefault(month, {"month": month})
            months[month][metric] = _value(row, metric)
    _write("revenue_by_month.csv", [months[key] for key in sorted(months)])


def _mart_extracts() -> None:
    connection = connect_readonly()
    try:
        fleet = connection.execute(
            """
            select dataset, split, count(*) as assets
            from marts.dim_asset
            group by 1, 2
            order by 1, 2
            """
        ).fetchall()
        health = connection.execute(
            """
            with latest as (
                select asset_id, arg_max(health_index, date_day) as health_index
                from marts.fact_asset_day
                where health_index is not null
                group by asset_id
            )
            select
                floor(health_index * 10) / 10.0 as bin_left,
                floor(health_index * 10) / 10.0 + 0.1 as bin_right,
                count(*) as assets
            from latest
            group by 1, 2
            order by 1
            """
        ).fetchall()
    finally:
        connection.close()
    _write(
        "fleet.csv",
        [{"dataset": row[0], "split": row[1], "assets": row[2]} for row in fleet],
    )
    _write(
        "health_hist.csv",
        [
            {"bin_left": f"{row[0]:.1f}", "bin_right": f"{row[1]:.1f}", "assets": row[2]}
            for row in health
        ],
    )


def _copy_overall() -> None:
    for name in ("uptime_pct.csv", "mtbf.csv", "mttr.csv", "utilization.csv"):
        rows = _rows(name)
        _write(name, rows)


def main() -> None:
    _reliability()
    _revenue()
    _mart_extracts()
    _copy_overall()
    print(f"Published extracts in {OUT} (mart aggregates from {warehouse_label()})")


if __name__ == "__main__":
    main()
