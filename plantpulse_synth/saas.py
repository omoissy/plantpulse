"""Seeded subscription, customer-history, and asset-assignment generator.

The random stream is consumed in a fixed order: customer commercial events
first, then asset transfers. Re-running with seed 42 reproduces the frames.
Every row is synthetic.
"""

from __future__ import annotations

import random
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date

from plantpulse_synth import SYNTHETIC_SEED

PLAN_PRICES = {
    "monitor": 45,
    "predict": 140,
    "autopilot": 320,
}
PLAN_LADDER = ("monitor", "predict", "autopilot")
HORIZON_END = date(2025, 12, 1)
OPEN_ENDED = date(9999, 12, 31)

CUSTOMERS = (
    ("C01", "Northline Air Cargo", "cargo", "NA"),
    ("C02", "Harborlight Aviation", "regional", "NA"),
    ("C03", "Cinder Range Airways", "major", "NA"),
    ("C04", "Meridian Shuttle", "regional", "EU"),
    ("C05", "Glasswater Jets", "major", "EU"),
    ("C06", "Redcedar Regional", "regional", "NA"),
    ("C07", "Lowveld Cargo", "cargo", "MEA"),
    ("C08", "Paperkite Air", "regional", "EU"),
    ("C09", "Sable Coast Aviation", "major", "APAC"),
    ("C10", "Copperline MRO", "mro", "NA"),
    ("C11", "Lantern Bay Airlines", "major", "APAC"),
    ("C12", "Foothill Express", "regional", "NA"),
    ("C13", "Brine and Altitude MRO", "mro", "EU"),
    ("C14", "Kestrel Municipal", "regional", "LATAM"),
    ("C15", "Orchard City Air", "regional", "NA"),
    ("C16", "Nightshift Cargo", "cargo", "EU"),
    ("C17", "Pebble Ridge Airways", "major", "MEA"),
    ("C18", "Marlowe Engine Works", "mro", "NA"),
    ("C19", "Southpier Regional", "regional", "APAC"),
    ("C20", "Vellum Air", "major", "EU"),
    ("C21", "Halden Field Services", "mro", "EU"),
    ("C22", "Quiet Harbor MRO", "mro", "APAC"),
    ("C23", "Tinderbox Logistics Air", "cargo", "LATAM"),
    ("C24", "Yellowdock Aviation", "regional", "LATAM"),
)


def add_months(value: date, months: int) -> date:
    month_index = value.month - 1 + months
    year = value.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, 1)


def month_range(start: date, end: date) -> list[date]:
    cursor = start
    months: list[date] = []
    while cursor <= end:
        months.append(cursor)
        cursor = add_months(cursor, 1)
    return months


def upgrade_plan(plan_code: str) -> str:
    index = PLAN_LADDER.index(plan_code)
    if index == len(PLAN_LADDER) - 1:
        return plan_code
    return PLAN_LADDER[index + 1]


@dataclass(frozen=True)
class AssetRef:
    asset_id: str
    max_cycle: int


def generate(assets: Iterable[AssetRef], seed: int = SYNTHETIC_SEED) -> dict[str, list[dict]]:
    rng = random.Random(seed)
    roster = []
    for index, (customer_id, name, segment, region) in enumerate(CUSTOMERS):
        start_month = add_months(date(2023, 1, 1), index % 10)
        roster.append(
            {
                "customer_id": customer_id,
                "customer_name": name,
                "segment": segment,
                "region": region,
                "start_month": start_month,
                "plan_code": PLAN_LADDER[index % len(PLAN_LADDER)],
                "seats": rng.randint(10, 36),
            }
        )

    ids = [row["customer_id"] for row in roster]
    churned = set(rng.sample(ids, 6))
    remaining = [customer_id for customer_id in ids if customer_id not in churned]
    expanded = set(rng.sample(remaining, 8))
    remaining = [customer_id for customer_id in remaining if customer_id not in expanded]
    contracted = set(rng.sample(remaining, 4))
    plan_upgrades = set(rng.sample(sorted(expanded), len(expanded) // 2))

    for row in roster:
        customer_id = row["customer_id"]
        change_month = add_months(row["start_month"], rng.randint(8, 16))
        row["change_month"] = change_month
        row["event"] = "stable"
        row["next_plan"] = row["plan_code"]
        row["next_seats"] = row["seats"]
        row["churn_month"] = None
        if customer_id in churned:
            row["event"] = "churn"
            row["churn_month"] = change_month
        elif customer_id in expanded and customer_id in plan_upgrades:
            upgraded = upgrade_plan(row["plan_code"])
            if upgraded == row["plan_code"]:
                row["event"] = "expand_seats"
                row["next_seats"] = row["seats"] + rng.randint(3, 8)
            else:
                row["event"] = "upgrade"
                row["next_plan"] = upgraded
        elif customer_id in expanded:
            row["event"] = "expand_seats"
            row["next_seats"] = row["seats"] + rng.randint(3, 8)
        elif customer_id in contracted:
            row["event"] = "contract_seats"
            row["next_seats"] = max(4, row["seats"] - rng.randint(2, 5))

    plans = [
        {
            "plan_code": code,
            "plan_name": code.title(),
            "price_usd_per_asset_month": price,
            "is_synthetic": True,
        }
        for code, price in PLAN_PRICES.items()
    ]

    history: list[dict] = []
    current: list[dict] = []
    months: list[dict] = []
    for row in roster:
        versions = _history_rows(row)
        history.extend(versions)
        current.append(_current_row(row, versions[-1]))
        months.extend(_month_rows(row))

    assignments = _assignments(list(assets), roster, rng)
    return {
        "plans": plans,
        "customers": current,
        "customer_history": history,
        "subscription_months": months,
        "asset_assignments": assignments,
    }


def _history_rows(row: dict) -> list[dict]:
    first = {
        "customer_id": row["customer_id"],
        "valid_from": date(2022, 1, 1),
        "valid_to": None if row["event"] == "stable" else row["change_month"],
        "plan_code": row["plan_code"],
        "customer_status": "active",
        "segment": row["segment"],
        "region": row["region"],
        "is_synthetic": True,
    }
    if row["event"] == "stable":
        return [first]
    second = {
        "customer_id": row["customer_id"],
        "valid_from": row["change_month"],
        "valid_to": None,
        "plan_code": row["next_plan"],
        "customer_status": "ended" if row["event"] == "churn" else "active",
        "segment": row["segment"],
        "region": row["region"],
        "is_synthetic": True,
    }
    return [first, second]


def _current_row(row: dict, latest: dict) -> dict:
    return {
        "customer_id": row["customer_id"],
        "customer_name": row["customer_name"],
        "segment": row["segment"],
        "region": row["region"],
        "plan_code": latest["plan_code"],
        "customer_status": latest["customer_status"],
        "is_synthetic": True,
    }


def _state_on(row: dict, month: date) -> tuple[str, int, str]:
    if row["event"] != "stable" and month >= row["change_month"]:
        if row["event"] == "churn":
            return row["plan_code"], 0, "ended"
        return row["next_plan"], row["next_seats"], "active"
    return row["plan_code"], row["seats"], "active"


def _month_rows(row: dict) -> list[dict]:
    last = row["churn_month"] if row["churn_month"] is not None else HORIZON_END
    rows = []
    for month in month_range(row["start_month"], last):
        plan_code, seats, status = _state_on(row, month)
        rows.append(
            {
                "customer_id": row["customer_id"],
                "month_start": month,
                "plan_code": plan_code,
                "seats": seats,
                "subscription_status": status,
                "is_synthetic": True,
            }
        )
    return rows


def _assignments(assets: list[AssetRef], roster: list[dict], rng: random.Random) -> list[dict]:
    customer_ids = [row["customer_id"] for row in roster]
    rows: list[dict] = []
    for index, asset in enumerate(sorted(assets, key=lambda item: item.asset_id)):
        owner = customer_ids[index % len(customer_ids)]
        transfer = asset.max_cycle >= 4 and rng.random() < 0.12
        midpoint = asset.max_cycle // 2
        if not transfer or midpoint < 1 or midpoint >= asset.max_cycle:
            rows.append(_assignment(asset.asset_id, owner, 1, None))
            continue
        nxt = customer_ids[(index + 1) % len(customer_ids)]
        rows.append(_assignment(asset.asset_id, owner, 1, midpoint))
        rows.append(_assignment(asset.asset_id, nxt, midpoint + 1, None))
    return rows


def _assignment(asset_id: str, customer_id: str, start_cycle: int, end_cycle: int | None) -> dict:
    return {
        "asset_id": asset_id,
        "customer_id": customer_id,
        "start_cycle": start_cycle,
        "end_cycle": end_cycle,
        "allocation_weight": 1.0,
        "is_synthetic": True,
    }


def mrr_components(months: list[dict], plans: list[dict]) -> list[dict]:
    """Same identity the dbt intermediate model enforces. Used by the unit test."""
    price = {row["plan_code"]: row["price_usd_per_asset_month"] for row in plans}
    ordered = sorted(months, key=lambda row: (row["customer_id"], row["month_start"]))
    previous: dict[str, float] = {}
    components = []
    for row in ordered:
        ending = 0.0 if row["subscription_status"] != "active" else float(row["seats"] * price[row["plan_code"]])
        starting = previous.get(row["customer_id"], 0.0)
        new = ending if starting == 0 and ending > 0 else 0.0
        churned = starting if starting > 0 and ending == 0 else 0.0
        expansion = ending - starting if starting > 0 and ending > starting else 0.0
        contraction = starting - ending if starting > 0 and ending > 0 and ending < starting else 0.0
        components.append(
            {
                "customer_id": row["customer_id"],
                "month_start": row["month_start"],
                "ending_mrr": ending,
                "starting_mrr": starting,
                "new_mrr": new,
                "expansion_mrr": expansion,
                "contraction_mrr": contraction,
                "churned_mrr": churned,
            }
        )
        previous[row["customer_id"]] = ending
    return components
