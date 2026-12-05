from datetime import date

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
        rebuilt = row["starting_mrr"] + row["new_mrr"] + row["expansion_mrr"] - row["contraction_mrr"] - row["churned_mrr"]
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
        for (start, end), (next_start, _next_end) in zip(intervals, intervals[1:]):
            assert end < next_start
