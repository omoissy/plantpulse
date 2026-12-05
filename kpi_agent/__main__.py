"""Ask one KPI question, or run the offline demo set."""

from __future__ import annotations

import argparse
import sys

from kpi_agent.metricflow import query
from kpi_agent.parser import UnsupportedQuestion, parse_question

DEMO_QUESTIONS = (
    "What is uptime?",
    "What is MTBF by dataset?",
    "What is MTTR?",
    "What is utilization by dataset?",
    "What is MRR by month?",
    "What is ARR by month?",
    "What is gross revenue churn by month?",
    "What is logo churn by month?",
    "What is net revenue retention by month?",
    "What is the average of sensor 2?",
)


def answer(question: str) -> str:
    try:
        parsed = parse_question(question)
    except UnsupportedQuestion as exc:
        return str(exc)
    rows = query(parsed.metric.name, parsed.group_by)
    group = ", ".join(parsed.group_by) if parsed.group_by else "overall"
    lines = [
        f"{parsed.metric.label} ({group})",
        parsed.metric.definition,
        "Source: MetricFlow metric " + parsed.metric.name,
    ]
    if not rows:
        lines.append("MetricFlow returned no rows.")
        return "\n".join(lines)
    header = list(rows[0].keys())
    lines.append(" | ".join(header))
    for row in rows:
        lines.append(" | ".join(row[column] for column in header))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Answer a PlantPulse KPI question via MetricFlow.")
    parser.add_argument("question", nargs="*", help="Natural-language KPI question")
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Run the fixed question list against the local semantic layer. No network and no API key.",
    )
    args = parser.parse_args(argv)
    questions = DEMO_QUESTIONS if args.demo else (" ".join(args.question),)
    if not args.demo and not args.question:
        parser.error("Pass a question or --demo")
    exit_code = 0
    for question in questions:
        print(f"Q: {question}")
        try:
            print(answer(question))
        except RuntimeError as exc:
            print(exc)
            exit_code = 1
        print()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
