"""The README's metric numbers must match the published MetricFlow extracts.

`make metrics publish` rewrites dashboard/published/. If a model change moves a
number, this test names the README sentence to update.
"""

import csv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PUBLISHED = ROOT / "dashboard" / "published"
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _rows(name: str) -> list[dict[str, str]]:
    with (PUBLISHED / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _single(name: str) -> float:
    (row,) = _rows(f"{name}.csv")
    return float(row[name])


def _by_dataset(column: str) -> dict[str, float]:
    return {row["dataset"]: float(row[column]) for row in _rows("reliability_by_dataset.csv")}


def _month(month: str, column: str) -> float:
    for row in _rows("revenue_by_month.csv"):
        if row["month"].startswith(month):
            return float(row[column])
    raise AssertionError(f"{month} is not in revenue_by_month.csv")


def _pct(value: float, places: int = 1) -> str:
    return f"{value * 100:.{places}f}%"


def _expected() -> list[str]:
    utilization = _by_dataset("utilization")
    mtbf = _by_dataset("mtbf_hours")
    logo_churn = [float(r["logo_churn"]) for r in _rows("revenue_by_month.csv") if r["logo_churn"]]
    churned = [value for value in logo_churn if value > 0]
    return [
        f"{_pct(_single('uptime_pct'), 2)} overall",
        f"{_pct(_single('uptime_pct'), 2)} fleet uptime",
        f"{_pct(utilization['FD001'])} on FD001",
        f"{_pct(utilization['FD003'])} on FD003",
        f"{_pct(utilization['FD002'])} on FD002",
        f"{_pct(utilization['FD004'])} on FD004",
        *(f"{dataset} {hours:,.0f} h" for dataset, hours in sorted(mtbf.items())),
        f"MTBF from {mtbf['FD001']:,.0f} h (FD001) to {mtbf['FD004']:,.0f} h (FD004)",
        f"{_single('mttr'):,.0f} h overall",
        f"${_month('2025-12', 'mrr'):,.0f} in 2025-12",
        f"${_month('2025-12', 'arr'):,.0f} in 2025-12",
        f"${_month('2025-12', 'arr'):,.0f} ARR for 2025-12",
        f"{_pct(_month('2024-02', 'gross_revenue_churn'))} in 2024-02",
        f"About {min(churned) * 100:.0f}% to {max(churned) * 100:.0f}%",
        f"{_pct(_month('2023-10', 'net_revenue_retention'))} in 2023-10",
        f"{_pct(_month('2024-02', 'net_revenue_retention'))} in 2024-02",
    ]


@pytest.mark.parametrize("phrase", _expected())
def test_readme_states_the_published_number(phrase):
    assert phrase in README, f"README should say {phrase!r} to match dashboard/published/"
