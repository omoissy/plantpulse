"""Dashboard inputs: the published CSV extracts, or live reads from MotherDuck.

With MOTHERDUCK_TOKEN set (and PLANTPULSE_WAREHOUSE not 'local'), the metric
charts come from MetricFlow queries on the motherduck target and the fleet and
health charts from SELECT statements on the MotherDuck marts. Otherwise the
committed extracts in dashboard/published/ are used.
"""

from __future__ import annotations

import csv
import subprocess
from pathlib import Path

import duckdb

from kpi_agent.metricflow import query
from plantpulse_data.warehouse import connect_readonly, use_motherduck, warehouse_label

ROOT = Path(__file__).resolve().parents[1]

PUBLISHED = ROOT / "dashboard" / "published"

# What load_all raises when data is missing or a MotherDuck or MetricFlow call fails.
# The app shows these on the page; any other error is a bug and keeps its traceback.
LOAD_ERRORS = (RuntimeError, OSError, duckdb.Error, subprocess.SubprocessError)


def _published(name: str) -> list[dict[str, str]]:
    path = PUBLISHED / name
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _column(row: dict[str, str], suffix: str) -> str:
    for key in row:
        if key.lower() == suffix.lower() or key.lower().endswith("__" + suffix.lower()):
            return key
    raise RuntimeError(f"Column {suffix} not in {list(row)}")


def _reliability() -> list[dict[str, str]]:
    by_dataset = {
        metric: {
            row[_column(row, "dataset")]: row[_column(row, metric)]
            for row in query(metric, ("asset_day__dataset",))
        }
        for metric in ("uptime_pct", "utilization", "mtbf", "mttr")
    }
    datasets = sorted(set().union(*by_dataset.values()) - {""})
    return [
        {
            "dataset": dataset,
            "uptime_pct": by_dataset["uptime_pct"].get(dataset, ""),
            "utilization": by_dataset["utilization"].get(dataset, ""),
            "mtbf_hours": by_dataset["mtbf"].get(dataset, ""),
            "mttr_hours": by_dataset["mttr"].get(dataset, ""),
        }
        for dataset in datasets
    ]


def _revenue() -> list[dict[str, str]]:
    months: dict[str, dict[str, str]] = {}
    for metric in ("mrr", "arr", "gross_revenue_churn", "logo_churn", "net_revenue_retention"):
        for row in query(metric, ("metric_time__month",)):
            month = row.get("metric_time__month") or row.get("month_start__month")
            if not month:
                raise RuntimeError(f"No month column in {metric} row {row}")
            months.setdefault(month, {"month": month})
            months[month][metric] = row[_column(row, metric)]
    return [months[key] for key in sorted(months)]


def _marts() -> tuple[list[dict[str, str]], list[dict[str, str]]]:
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
    return (
        [{"dataset": row[0], "split": row[1], "assets": str(row[2])} for row in fleet],
        [
            {"bin_left": f"{row[0]:.1f}", "bin_right": f"{row[1]:.1f}", "assets": str(row[2])}
            for row in health
        ],
    )


def load_all() -> tuple[dict[str, list[dict[str, str]]], str]:
    """Return the dashboard tables and a label for where they came from."""
    if not use_motherduck():
        names = (
            "reliability_by_dataset",
            "revenue_by_month",
            "fleet",
            "health_hist",
            "uptime_pct",
            "mtbf",
            "mttr",
        )
        return {name: _published(f"{name}.csv") for name in names}, "published extracts"
    fleet, health = _marts()
    tables = {
        "reliability_by_dataset": _reliability(),
        "revenue_by_month": _revenue(),
        "fleet": fleet,
        "health_hist": health,
        "uptime_pct": query("uptime_pct", ()),
        "mtbf": query("mtbf", ()),
        "mttr": query("mttr", ()),
    }
    return tables, warehouse_label()
