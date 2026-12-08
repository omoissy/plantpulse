import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "prepare_data.py"


@pytest.fixture(scope="module")
def prepare():
    spec = importlib.util.spec_from_file_location("prepare_data", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _cycle_line(unit: int, cycle: int) -> str:
    return " ".join([str(unit), str(cycle)] + ["0.5"] * 24)


def test_parse_cycle_file_reads_26_columns(prepare, tmp_path):
    path = tmp_path / "test_FD003.txt"
    path.write_text(_cycle_line(1, 1) + "\n\n" + _cycle_line(1, 2) + "\n", encoding="utf-8")
    rows = prepare._parse_cycle_file(path)
    assert len(rows) == 2
    assert rows[0][:5] == ("test_FD003.txt", "FD003", "test", 1, 1)
    assert len(rows[0]) == len(prepare.CYCLE_COLUMNS)
    assert rows[1][4] == 2
    assert all(value == 0.5 for value in rows[1][5:])


def test_parse_cycle_file_refuses_a_short_row(prepare, tmp_path):
    path = tmp_path / "train_FD001.txt"
    path.write_text("1 1 0.1 0.2\n", encoding="utf-8")
    with pytest.raises(RuntimeError, match="has 4 columns, expected 26"):
        prepare._parse_cycle_file(path)


def test_parse_rul_file_numbers_units_by_line(prepare, tmp_path):
    path = tmp_path / "RUL_FD002.txt"
    path.write_text("112\n98.0\n\n", encoding="utf-8")
    assert prepare._parse_rul_file(path) == [
        ("RUL_FD002.txt", "FD002", 1, 112),
        ("RUL_FD002.txt", "FD002", 2, 98),
    ]


def test_seed_count_check_refuses_drift(prepare, monkeypatch):
    seed = [{"source_file": "RUL_FD001.txt", "sha256": "a" * 64, "byte_count": "10", "row_count": "2"}]
    monkeypatch.setattr(prepare, "seed_file_rows", lambda: seed)
    good = {"source_file": "RUL_FD001.txt", "sha256": "a" * 64, "byte_count": 10, "row_count": 2}
    prepare._check_seed_counts([good])
    with pytest.raises(RuntimeError, match="Seed pin drifted"):
        prepare._check_seed_counts([{**good, "byte_count": 11}])
    with pytest.raises(RuntimeError, match="row count 3 != seed 2"):
        prepare._check_seed_counts([{**good, "row_count": 3}])


def test_load_frame_refuses_an_empty_synthetic_table(prepare):
    with pytest.raises(RuntimeError, match="Refusing to load empty synthetic table raw.saas_plans"):
        prepare._load_frame(None, "raw.saas_plans", [], None)
