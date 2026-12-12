"""PlantPulse dashboard. Metric charts read the MetricFlow extracts."""

from __future__ import annotations

import sys
from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "dashboard"))

from sources import load_all  # noqa: E402
BLUE = "#0072B2"
ORANGE = "#E69F00"
GREEN = "#009E73"
VERMILLION = "#D55E00"
SKY = "#56B4E9"

st.set_page_config(page_title="PlantPulse", layout="wide")


def _load(name: str) -> list[dict[str, str]]:
    return TABLES.get(name, [])


def _number(value: str) -> float | None:
    if value is None or value == "":
        return None
    return float(value)


def _missing() -> None:
    st.error(
        "The published extracts are not here yet. From the repository root run `make run`, "
        "then refresh this page."
    )


def _bar(title: str, labels: list[str], series: list[tuple[str, list[float | None], str]], y_title: str, y_max: float | None) -> go.Figure:
    figure = go.Figure()
    for name, values, color in series:
        figure.add_bar(name=name, x=labels, y=values, marker_color=color)
    figure.update_layout(
        title=title,
        barmode="group",
        yaxis_title=y_title,
        yaxis_rangemode="tozero",
        legend_orientation="h",
        margin={"l": 40, "r": 16, "t": 48, "b": 40},
        height=380,
        plot_bgcolor="white",
    )
    if y_max is not None:
        figure.update_yaxes(range=[0, y_max])
    return figure



@st.cache_data(ttl=600, show_spinner="Loading dashboard data")
def _tables() -> tuple[dict[str, list[dict[str, str]]], str]:
    return load_all()


try:
    TABLES, SOURCE = _tables()
except Exception as exc:  # surfaced in the app instead of a traceback
    st.error(f"Could not load the dashboard data: {exc}")
    st.stop()

reliability = _load("reliability_by_dataset")
revenue = _load("revenue_by_month")
fleet = _load("fleet")
health = _load("health_hist")

st.title("PlantPulse")
st.markdown(
    "Reliability from NASA C-MAPSS turbofan cycles, and a **synthetic** predictive-maintenance "
    "subscription book. Metric tiles and the revenue and uptime charts are MetricFlow results. "
    "The fleet and health charts are mart aggregates, not metrics."
)

if not reliability or not revenue:
    _missing()
    st.stop()

latest = next((row for row in reversed(revenue) if row.get("mrr")), revenue[-1])
overall_uptime = _load("uptime_pct")
uptime_value = _number(overall_uptime[0]["uptime_pct"]) if overall_uptime else None
mtbf_rows = _load("mtbf")
mttr_rows = _load("mttr")

left, middle, right = st.columns(3)
left.metric(
    "Uptime",
    "n/a" if uptime_value is None else f"{uptime_value * 100:.1f}%",
    help="MetricFlow uptime_pct. Uptime hours / available hours, all in-service days.",
)
middle.metric(
    "MTBF",
    "n/a" if not mtbf_rows else f"{float(mtbf_rows[0]['mtbf']):,.0f} h",
    help="MetricFlow mtbf. Train operating hours / observed failures. Test engines are excluded.",
)
right.metric(
    "MRR, latest month",
    f"${float(latest['mrr']):,.0f}",
    help=f"MetricFlow mrr for {latest['month'][:7]}. Synthetic. Not summed across months.",
)

st.caption(
    f"Latest revenue month in the extract: {latest['month'][:7]}. "
    f"NRR that month: {float(latest['net_revenue_retention']) * 100:.1f}% of starting MRR. "
    "Customers, prices, repairs, and the calendar are modeled. Cycles and RUL labels are NASA."
)

st.subheader("Reliability by C-MAPSS subset")
st.caption("Source: MetricFlow uptime_pct, utilization, mtbf, and mttr grouped by dataset. Percent axes start at 0.")
labels = [row["dataset"] for row in reliability]
st.plotly_chart(
    _bar(
        "Uptime and utilization",
        labels,
        [
            ("Uptime %", [float(row["uptime_pct"]) * 100 for row in reliability], BLUE),
            ("Utilization %", [float(row["utilization"]) * 100 for row in reliability], ORANGE),
        ],
        "Percent of available hours",
        100,
    ),
    width="stretch",
)
mtbf_values = [float(row["mtbf_hours"]) if row["mtbf_hours"] else None for row in reliability]
mttr_values = [float(row["mttr_hours"]) if row["mttr_hours"] else None for row in reliability]
hours = st.columns(2)
hours[0].plotly_chart(
    _bar("MTBF", labels, [("Hours", mtbf_values, BLUE)], "Hours", None),
    width="stretch",
)
hours[1].plotly_chart(
    _bar("MTTR (synthetic repairs)", labels, [("Hours", mttr_values, VERMILLION)], "Hours", None),
    width="stretch",
)
st.caption(
    "FD001 and FD003 are one operating condition, so modeled flight hours stay near 1.5 and utilization is low. "
    "FD002 and FD004 use six conditions, including higher altitude, so utilization is higher. "
    "MTTR is empty for a dataset only when that dataset has no train failures in the group. "
    "Every train subset has failures, so MTTR should be populated."
)

st.subheader("Synthetic subscription book")
st.caption(
    "Source: MetricFlow, grouped by month. MRR is the month-end level and its axis starts at 0. "
    "NRR excludes new logos. The NRR axis is 80% to 120% so the move around 100% is visible."
)
months = [row["month"][:7] for row in revenue]
mrr = [float(row["mrr"]) for row in revenue]
nrr = [float(row["net_revenue_retention"]) * 100 if row["net_revenue_retention"] else None for row in revenue]
churn = [float(row["gross_revenue_churn"]) * 100 if row["gross_revenue_churn"] else None for row in revenue]
revenue_cols = st.columns(2)
mrr_figure = go.Figure()
mrr_figure.add_scatter(x=months, y=mrr, mode="lines+markers", name="MRR", line={"color": BLUE})
mrr_figure.update_layout(
    title="Month-end MRR",
    yaxis_title="USD",
    yaxis_rangemode="tozero",
    height=380,
    margin={"l": 40, "r": 16, "t": 48, "b": 40},
    plot_bgcolor="white",
)
revenue_cols[0].plotly_chart(mrr_figure, width="stretch")
nrr_figure = go.Figure()
nrr_figure.add_scatter(x=months, y=nrr, mode="lines+markers", name="NRR", line={"color": GREEN})
nrr_figure.add_hline(y=100, line_dash="dash", line_color=VERMILLION)
nrr_figure.update_layout(
    title="Net revenue retention (axis 80% to 120%)",
    yaxis_title="Percent of starting MRR",
    yaxis_range=[80, 120],
    height=380,
    margin={"l": 40, "r": 16, "t": 48, "b": 40},
    plot_bgcolor="white",
)
revenue_cols[1].plotly_chart(nrr_figure, width="stretch")
churn_figure = go.Figure()
churn_figure.add_bar(x=months, y=churn, marker_color=SKY, name="Gross revenue churn")
churn_figure.update_layout(
    title="Gross revenue churn",
    yaxis_title="Percent of starting MRR",
    yaxis_rangemode="tozero",
    height=340,
    margin={"l": 40, "r": 16, "t": 48, "b": 40},
    plot_bgcolor="white",
)
st.plotly_chart(churn_figure, width="stretch")

st.subheader("Fleet and health index")
st.caption(
    "Source: marts.dim_asset and the latest health_index on marts.fact_asset_day. "
    "Not a MetricFlow metric. The index is an engineered feature, not a remaining-life prediction."
)
fleet_labels = [f"{row['dataset']} {row['split']}" for row in fleet]
fleet_figure = go.Figure()
fleet_figure.add_bar(x=fleet_labels, y=[int(row["assets"]) for row in fleet], marker_color=BLUE)
fleet_figure.update_layout(
    title="Assets by subset and split",
    yaxis_title="Engines",
    yaxis_rangemode="tozero",
    height=360,
    margin={"l": 40, "r": 16, "t": 48, "b": 80},
    plot_bgcolor="white",
)
health_figure = go.Figure()
health_figure.add_bar(
    x=[row["bin_left"] for row in health],
    y=[int(row["assets"]) for row in health],
    marker_color=ORANGE,
)
health_figure.update_layout(
    title="Engines by latest health index",
    xaxis_title="Health index bin (1 is the early-life baseline)",
    yaxis_title="Engines",
    yaxis_rangemode="tozero",
    height=360,
    margin={"l": 40, "r": 16, "t": 48, "b": 40},
    plot_bgcolor="white",
)
lower = st.columns(2)
lower[0].plotly_chart(fleet_figure, width="stretch")
lower[1].plotly_chart(health_figure, width="stretch")

st.caption(f"Data source: {SOURCE}.")

with st.expander("Metric definitions"):
    st.markdown(
        """
- **Uptime %** = uptime hours / available hours. A repair day is 0 uptime and 24 available hours.
- **Utilization** = modeled flight hours / available hours. Flight hours = 1.5 + 6.5 × clip(setting 1 / 42, 0, 1).
- **MTBF** = train operating hours / observed failures. Test hours are excluded because those engines are censored.
- **MTTR** = synthetic repair hours / repairs. Repair length is a deterministic function of the asset id, 2 to 10 days.
- **MRR** = sum of ending MRR that month. Synthetic seats × plan price.
- **ARR** = MRR × 12 for that same month.
- **Gross revenue churn** = churned MRR / starting MRR.
- **Logo churn** = churned customers / customers with positive starting MRR.
- **Net revenue retention** = (ending MRR − new MRR) / starting MRR.
        """
    )
