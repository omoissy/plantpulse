"""Map a question onto a metric name and semantic-layer group-bys."""

from __future__ import annotations

from dataclasses import dataclass

from plantpulse_metrics.catalog import BY_NAME, PHRASES, MetricSpec


@dataclass(frozen=True)
class ParsedQuestion:
    metric: MetricSpec
    group_by: tuple[str, ...]


class UnsupportedQuestion(Exception):
    """The question is not one of the published KPI metrics."""


def parse_question(question: str) -> ParsedQuestion:
    text = " ".join(question.lower().replace("%", " percent ").split())
    metric_name = None
    for phrase, name in PHRASES:
        if phrase in text:
            metric_name = name
            break
    if metric_name is None:
        raise UnsupportedQuestion(
            "I only answer PlantPulse KPI questions through MetricFlow: "
            + ", ".join(spec.label for spec in BY_NAME.values())
            + "."
        )
    spec = BY_NAME[metric_name]
    requested_short: list[str] = []
    if any(token in text for token in ("by month", "monthly", "over time", "each month", "trend")):
        requested_short.append("metric_time__month")
    if any(token in text for token in ("by dataset", "by fleet", "by subset", "by fd")):
        requested_short.append("dataset")
    if "by segment" in text:
        requested_short.append("segment")
    if "by region" in text:
        requested_short.append("region")
    if "by plan" in text:
        requested_short.append("plan_code")
    if "by split" in text or "train vs test" in text:
        requested_short.append("split")
    if not requested_short:
        return ParsedQuestion(metric=spec, group_by=spec.default_group_by)
    resolved = []
    for short_name in requested_short:
        match = _match_group(spec, short_name)
        if match is None:
            allowed = ", ".join(sorted(spec.group_bys)) or "no dimension"
            raise UnsupportedQuestion(
                f"{spec.label} cannot be grouped by {short_name}. "
                f"The semantic layer allows: {allowed}."
            )
        resolved.append(match)
    return ParsedQuestion(metric=spec, group_by=tuple(resolved))


def _match_group(spec: MetricSpec, short_name: str) -> str | None:
    if short_name in spec.group_bys:
        return short_name
    matches = [name for name in spec.group_bys if name.endswith("__" + short_name)]
    if len(matches) == 1:
        return matches[0]
    return None
