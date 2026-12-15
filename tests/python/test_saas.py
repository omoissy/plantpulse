from datetime import date
from itertools import pairwise

from plantpulse_synth.saas import AssetRef, generate, mrr_components


def _assets() -> list[AssetRef]:
    return [AssetRef(f"FD001_train_{index}", 100 + index) for index in range(1, 31)]


def test_generator_is_deterministic():
    first = generate(_assets(), seed=42)
    second = generate(_assets(), seed=42)
    assert first == second


def test_mrr_identity_and_labels():
    frames = generate(_assets(), seed=42)
    assert all(row["is_synthetic"] for row in frames["customers"])
    assert all(row["is_synthetic"] for row in frames["subscription_months"])
    assert {row["plan_code"] for row in frames["plans"]} == {"monitor", "predict", "autopilot"}
    components = mrr_components(frames["subscription_months"], frames["plans"])
    assert components
    for row in components:
        rebuilt = (
            row["starting_mrr"]
            + row["new_mrr"]
            + row["expansion_mrr"]
            - row["contraction_mrr"]
            - row["churned_mrr"]
        )
        assert abs(rebuilt - row["ending_mrr"]) < 1e-9
    assert any(row["churned_mrr"] > 0 for row in components)
    assert any(row["expansion_mrr"] > 0 for row in components)
    assert any(row["new_mrr"] > 0 and row["month_start"] > date(2023, 1, 1) for row in components)


def test_assignments_do_not_overlap_in_cycles():
    frames = generate(_assets(), seed=42)
    by_asset: dict[str, list[tuple[int, int]]] = {}
    for row in frames["asset_assignments"]:
        end = row["end_cycle"] if row["end_cycle"] is not None else 10**9
        by_asset.setdefault(row["asset_id"], []).append((row["start_cycle"], end))
    for intervals in by_asset.values():
        intervals.sort()
        for (_start, end), (next_start, _next_end) in pairwise(intervals):
            assert end < next_start


def test_add_months_rolls_years_and_returns_month_start():
    from plantpulse_synth.saas import add_months

    assert add_months(date(2023, 11, 1), 3) == date(2024, 2, 1)
    assert add_months(date(2023, 1, 1), -1) == date(2022, 12, 1)
    assert add_months(date(2023, 1, 31), 1) == date(2023, 2, 1)


def test_month_range_is_inclusive_and_empty_when_reversed():
    from plantpulse_synth.saas import month_range

    assert month_range(date(2023, 11, 1), date(2024, 1, 1)) == [date(2023, 11, 1), date(2023, 12, 1), date(2024, 1, 1)]
    assert month_range(date(2024, 2, 1), date(2024, 1, 1)) == []


def test_upgrade_plan_climbs_the_ladder_and_stops_at_the_top():
    from plantpulse_synth.saas import upgrade_plan

    assert upgrade_plan("monitor") == "predict"
    assert upgrade_plan("predict") == "autopilot"
    assert upgrade_plan("autopilot") == "autopilot"


def test_mrr_components_classify_each_movement():
    plans = [
        {"plan_code": "monitor", "price_usd_per_asset_month": 45},
        {"plan_code": "predict", "price_usd_per_asset_month": 140},
    ]

    def month(m, plan, seats, status="active"):
        return {"customer_id": "C1", "month_start": date(2024, m, 1), "plan_code": plan, "seats": seats,
                "subscription_status": status}

    # Rows are passed out of order on purpose: the function sorts by customer and month.
    rows = [month(3, "predict", 10), month(1, "monitor", 10), month(2, "monitor", 10),
            month(4, "predict", 8), month(5, "predict", 0, "ended"), month(6, "monitor", 2)]
    got = {row["month_start"].month: row for row in mrr_components(rows, plans)}
    assert got[1]["new_mrr"] == 450.0 and got[1]["starting_mrr"] == 0.0
    assert got[2]["ending_mrr"] == 450.0 and got[2]["new_mrr"] == 0.0 and got[2]["expansion_mrr"] == 0.0
    assert got[3]["expansion_mrr"] == 1400.0 - 450.0
    assert got[4]["contraction_mrr"] == 1400.0 - 1120.0
    assert got[5]["churned_mrr"] == 1120.0 and got[5]["ending_mrr"] == 0.0
    # Coming back after a zero month counts as new MRR, not expansion.
    assert got[6]["new_mrr"] == 90.0 and got[6]["expansion_mrr"] == 0.0


def test_generator_event_counts_and_churn_rows():
    frames = generate(_assets(), seed=42)
    customers = frames["customers"]
    assert len(customers) == 24
    ended = {row["customer_id"] for row in customers if row["customer_status"] == "ended"}
    assert len(ended) == 6
    # 6 churned + 8 expanded + 4 contracted customers each get a second history version.
    assert len(frames["customer_history"]) == 24 + 18
    for customer_id in ended:
        months = sorted(
            (row for row in frames["subscription_months"] if row["customer_id"] == customer_id),
            key=lambda row: row["month_start"],
        )
        assert months[-1]["subscription_status"] == "ended"
        assert months[-1]["seats"] == 0
        assert all(row["subscription_status"] == "active" for row in months[:-1])


def test_history_versions_are_contiguous():
    frames = generate(_assets(), seed=42)
    by_customer: dict[str, list[dict]] = {}
    for row in frames["customer_history"]:
        by_customer.setdefault(row["customer_id"], []).append(row)
    for versions in by_customer.values():
        versions.sort(key=lambda row: row["valid_from"])
        assert versions[-1]["valid_to"] is None
        for first, second in pairwise(versions):
            assert first["valid_to"] == second["valid_from"]


def test_every_asset_starts_at_cycle_one_and_transfers_split_at_midpoint():
    assets = _assets()
    frames = generate(assets, seed=42)
    max_cycle = {asset.asset_id: asset.max_cycle for asset in assets}
    by_asset: dict[str, list[dict]] = {}
    for row in frames["asset_assignments"]:
        by_asset.setdefault(row["asset_id"], []).append(row)
    assert set(by_asset) == set(max_cycle)
    for asset_id, rows in by_asset.items():
        rows.sort(key=lambda row: row["start_cycle"])
        assert rows[0]["start_cycle"] == 1
        assert rows[-1]["end_cycle"] is None
        if len(rows) == 2:
            assert rows[0]["end_cycle"] == max_cycle[asset_id] // 2
            assert rows[1]["start_cycle"] == rows[0]["end_cycle"] + 1
            assert rows[0]["customer_id"] != rows[1]["customer_id"]


def test_a_different_seed_changes_the_frames():
    assert generate(_assets(), seed=42) != generate(_assets(), seed=7)
