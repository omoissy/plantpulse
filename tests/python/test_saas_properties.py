"""Property tests for the synthetic SaaS generator: Hypothesis picks the seed and the assets."""

from datetime import date
from itertools import pairwise

from hypothesis import given, settings
from hypothesis import strategies as st

from plantpulse_synth.saas import PLAN_PRICES, AssetRef, generate, mrr_components

SEEDS = st.integers(min_value=0, max_value=2**32 - 1)
ASSETS = st.dictionaries(
    keys=st.from_regex(r"FD00[1-4]_(train|test)_[0-9]{1,3}", fullmatch=True),
    values=st.integers(min_value=1, max_value=400),
    max_size=60,
).map(lambda cycles: [AssetRef(asset_id, max_cycle) for asset_id, max_cycle in cycles.items()])


def _identity_holds(row: dict) -> bool:
    rebuilt = (
        row["starting_mrr"]
        + row["new_mrr"]
        + row["expansion_mrr"]
        - row["contraction_mrr"]
        - row["churned_mrr"]
    )
    return abs(rebuilt - row["ending_mrr"]) < 1e-9


@settings(max_examples=200, deadline=None)
@given(seed=SEEDS, assets=ASSETS)
def test_every_asset_has_one_owner_at_every_cycle(seed, assets):
    frames = generate(assets, seed=seed)
    customers = {row["customer_id"] for row in frames["customers"]}
    by_asset: dict[str, list[dict]] = {}
    for row in frames["asset_assignments"]:
        assert row["customer_id"] in customers
        by_asset.setdefault(row["asset_id"], []).append(row)
    assert set(by_asset) == {asset.asset_id for asset in assets}
    max_cycle = {asset.asset_id: asset.max_cycle for asset in assets}
    for asset_id, rows in by_asset.items():
        rows.sort(key=lambda row: row["start_cycle"])
        assert rows[0]["start_cycle"] == 1
        assert rows[-1]["end_cycle"] is None
        for first, second in pairwise(rows):
            assert first["end_cycle"] < max_cycle[asset_id]
            assert second["start_cycle"] == first["end_cycle"] + 1


@settings(max_examples=100, deadline=None)
@given(seed=SEEDS)
def test_customer_history_versions_meet_end_to_end(seed):
    frames = generate([], seed=seed)
    by_customer: dict[str, list[dict]] = {}
    for row in frames["customer_history"]:
        by_customer.setdefault(row["customer_id"], []).append(row)
    for versions in by_customer.values():
        versions.sort(key=lambda row: row["valid_from"])
        assert versions[-1]["valid_to"] is None
        for first, second in pairwise(versions):
            assert first["valid_to"] == second["valid_from"]


@settings(max_examples=100, deadline=None)
@given(seed=SEEDS)
def test_mrr_components_rebuild_each_month_from_the_last(seed):
    frames = generate([], seed=seed)
    components = mrr_components(frames["subscription_months"], frames["plans"])
    previous: dict[str, float] = {}
    for row in components:
        assert _identity_holds(row)
        assert row["starting_mrr"] == previous.get(row["customer_id"], 0.0)
        previous[row["customer_id"]] = row["ending_mrr"]


MONTH_ROWS = st.lists(
    st.fixed_dictionaries(
        {
            "customer_id": st.sampled_from(["C01", "C02", "C03"]),
            "month_start": st.dates(min_value=date(2023, 1, 1), max_value=date(2025, 12, 1)).map(
                lambda day: day.replace(day=1)
            ),
            "subscription_status": st.sampled_from(["active", "churned", "paused"]),
            "seats": st.integers(min_value=0, max_value=60),
            "plan_code": st.sampled_from(sorted(PLAN_PRICES)),
        }
    ),
    max_size=40,
    unique_by=lambda row: (row["customer_id"], row["month_start"]),
)


@settings(max_examples=300, deadline=None)
@given(MONTH_ROWS)
def test_mrr_components_split_any_change_into_exactly_one_movement(months):
    plans = [{"plan_code": code, "price_usd_per_asset_month": price} for code, price in PLAN_PRICES.items()]
    for row in mrr_components(months, plans):
        assert _identity_holds(row)
        movements = [row[key] for key in ("new_mrr", "expansion_mrr", "contraction_mrr", "churned_mrr")]
        assert all(value >= 0 for value in movements)
        assert sum(1 for value in movements if value > 0) <= 1
