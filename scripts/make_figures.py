"""Draw the README figures from the published extracts. Same numbers as the dashboard."""

from __future__ import annotations

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
PUBLISHED = ROOT / "dashboard" / "published"
FIGURES = ROOT / "docs" / "figures"
BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
VERMILLION = "#D55E00"
SKY = "#56B4E9"


def _read(name: str) -> list[dict[str, str]]:
    with (PUBLISHED / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _style(ax, title: str) -> None:
    ax.set_title(title, loc="left", fontsize=13, pad=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.tick_params(labelsize=9)


def _save(fig, name: str, subtitle: str) -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.text(0.01, 0.01, subtitle, fontsize=8, color="#34495e")
    fig.savefig(FIGURES / name, dpi=140)
    plt.close(fig)


def reliability() -> None:
    rows = _read("reliability_by_dataset.csv")
    labels = [row["dataset"] for row in rows]
    uptime = [float(row["uptime_pct"]) * 100 for row in rows]
    util = [float(row["utilization"]) * 100 for row in rows]
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    positions = range(len(labels))
    width = 0.38
    ax.bar([p - width / 2 for p in positions], uptime, width=width, color=BLUE, label="Uptime")
    ax.bar([p + width / 2 for p in positions], util, width=width, color=ORANGE, label="Utilization")
    ax.set_xticks(list(positions), labels)
    ax.set_ylim(0, 100)
    ax.set_ylabel("Percent of available hours")
    ax.legend(frameon=False)
    _style(ax, "Uptime stays high. Utilization follows the altitude mix.")
    _save(
        fig,
        "uptime_utilization.png",
        "Source: MetricFlow uptime_pct and utilization by dataset. Bars start at 0.",
    )


def mrr() -> None:
    rows = _read("revenue_by_month.csv")
    months = [row["month"][:7] for row in rows]
    values = [float(row["mrr"]) for row in rows]
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    ax.plot(months, values, color=BLUE, marker="o", markersize=3)
    ax.set_ylim(0, max(values) * 1.15)
    ax.set_ylabel("USD")
    step = max(1, len(months) // 8)
    ax.set_xticks(range(0, len(months), step), [months[i] for i in range(0, len(months), step)])
    _style(ax, "Synthetic MRR, month end")
    _save(
        fig,
        "mrr.png",
        "Source: MetricFlow mrr by month. Each point is that month only. Customers are synthetic.",
    )


def nrr() -> None:
    rows = _read("revenue_by_month.csv")
    # The first month of the series has no starting cohort, so NRR is blank.
    points = [
        (row["month"][:7], float(row["net_revenue_retention"]) * 100)
        for row in rows
        if row["net_revenue_retention"]
    ]
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    ax.plot([item[0] for item in points], [item[1] for item in points], color=GREEN, marker="o", markersize=3)
    ax.axhline(100, color=VERMILLION, linewidth=1, linestyle="--", label="100% retained")
    ax.set_ylim(80, 120)
    ax.set_ylabel("Percent of starting MRR")
    step = max(1, len(points) // 8)
    ax.set_xticks(range(0, len(points), step), [points[i][0] for i in range(0, len(points), step)])
    ax.legend(frameon=False)
    _style(ax, "Net revenue retention of the synthetic book")
    _save(
        fig,
        "nrr.png",
        "Source: MetricFlow net_revenue_retention by month. New logos excluded. Axis is 80% to 120%, not zero.",
    )


def main() -> None:
    reliability()
    mrr()
    nrr()
    print(f"Wrote figures to {FIGURES}")


if __name__ == "__main__":
    main()
