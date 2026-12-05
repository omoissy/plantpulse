"""Headline metrics. Questions resolve to these names and never to SQL."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MetricSpec:
    name: str
    label: str
    definition: str
    # Group-bys the semantic model can answer for this metric.
    group_bys: frozenset[str]
    # None means a single aggregate is a valid query.
    default_group_by: tuple[str, ...]
    unit: str


HEADLINE: tuple[MetricSpec, ...] = (
    MetricSpec(
        name="uptime_pct",
        label="Uptime %",
        definition="Uptime hours / available hours. Repair days count as available and not up.",
        group_bys=frozenset({"asset_day__dataset", "asset_day__split", "asset_day__segment", "metric_time__month"}),
        default_group_by=(),
        unit="ratio",
    ),
    MetricSpec(
        name="mtbf",
        label="MTBF",
        definition="Train-engine operating hours / observed failures. Test engines are censored and excluded.",
        group_bys=frozenset({"asset_day__dataset", "asset_day__segment", "metric_time__month"}),
        default_group_by=(),
        unit="hours",
    ),
    MetricSpec(
        name="mttr",
        label="MTTR",
        definition="Synthetic repair hours / repair count. One repair per train failure.",
        group_bys=frozenset({"asset_day__dataset", "asset_day__segment", "metric_time__month"}),
        default_group_by=(),
        unit="hours",
    ),
    MetricSpec(
        name="utilization",
        label="Utilization",
        definition="Modeled flight hours / available hours. Flight hours are mapped from operational setting 1.",
        group_bys=frozenset({"asset_day__dataset", "asset_day__split", "asset_day__segment", "metric_time__month"}),
        default_group_by=(),
        unit="ratio",
    ),
    MetricSpec(
        name="mrr",
        label="MRR",
        definition="Sum of synthetic ending MRR. Read it at month grain. Do not sum it across months.",
        group_bys=frozenset({
            "metric_time__month",
            "subscription_month__segment",
            "subscription_month__region",
            "subscription_month__plan_code",
        }),
        default_group_by=("metric_time__month",),
        unit="usd",
    ),
    MetricSpec(
        name="arr",
        label="ARR",
        definition="MRR times 12. Same month-grain rule as MRR. Not booked ARR.",
        group_bys=frozenset({
            "metric_time__month",
            "subscription_month__segment",
            "subscription_month__region",
            "subscription_month__plan_code",
        }),
        default_group_by=("metric_time__month",),
        unit="usd",
    ),
    MetricSpec(
        name="gross_revenue_churn",
        label="Gross revenue churn",
        definition="Churned MRR / starting MRR. Expansion does not offset it. Month grain.",
        group_bys=frozenset({
            "metric_time__month",
            "subscription_month__segment",
            "subscription_month__region",
            "subscription_month__plan_code",
        }),
        default_group_by=("metric_time__month",),
        unit="ratio",
    ),
    MetricSpec(
        name="logo_churn",
        label="Logo churn",
        definition="Churned customers / customers with positive starting MRR. Month grain.",
        group_bys=frozenset({
            "metric_time__month",
            "subscription_month__segment",
            "subscription_month__region",
            "subscription_month__plan_code",
        }),
        default_group_by=("metric_time__month",),
        unit="ratio",
    ),
    MetricSpec(
        name="net_revenue_retention",
        label="Net revenue retention",
        definition="(Ending MRR - new MRR) / starting MRR. New logos are excluded. Month grain.",
        group_bys=frozenset({
            "metric_time__month",
            "subscription_month__segment",
            "subscription_month__region",
            "subscription_month__plan_code",
        }),
        default_group_by=("metric_time__month",),
        unit="ratio",
    ),
)

BY_NAME = {spec.name: spec for spec in HEADLINE}

# Longer phrases first so "logo churn" wins over "churn".
PHRASES: tuple[tuple[str, str], ...] = (
    ("net revenue retention", "net_revenue_retention"),
    ("nrr", "net_revenue_retention"),
    ("retention", "net_revenue_retention"),
    ("logo churn", "logo_churn"),
    ("gross revenue churn", "gross_revenue_churn"),
    ("revenue churn", "gross_revenue_churn"),
    ("churn", "gross_revenue_churn"),
    ("utilization", "utilization"),
    ("uptime", "uptime_pct"),
    ("mtbf", "mtbf"),
    ("mean time between", "mtbf"),
    ("mttr", "mttr"),
    ("mean time to repair", "mttr"),
    ("arr", "arr"),
    ("annual recurring", "arr"),
    ("mrr", "mrr"),
    ("recurring revenue", "mrr"),
)
