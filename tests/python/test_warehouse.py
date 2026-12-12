import importlib.util
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from plantpulse_data import warehouse  # noqa: E402


def _clear(monkeypatch):
    for name in ("MOTHERDUCK_TOKEN", "motherduck_token", "PLANTPULSE_WAREHOUSE"):
        monkeypatch.delenv(name, raising=False)


def test_local_is_the_default(monkeypatch):
    _clear(monkeypatch)
    assert not warehouse.use_motherduck()
    assert warehouse.dbt_target() == "dev"


def test_token_selects_motherduck(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("MOTHERDUCK_TOKEN", "example")
    assert warehouse.use_motherduck()
    assert warehouse.dbt_target() == "motherduck"


def test_local_override_wins_over_token(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("MOTHERDUCK_TOKEN", "example")
    monkeypatch.setenv("PLANTPULSE_WAREHOUSE", "local")
    assert not warehouse.use_motherduck()
    assert warehouse.dbt_target() == "dev"


def test_blank_token_stays_local(monkeypatch):
    _clear(monkeypatch)
    monkeypatch.setenv("MOTHERDUCK_TOKEN", "   ")
    assert not warehouse.use_motherduck()


def test_profile_reads_token_from_environment():
    profile = yaml.safe_load((ROOT / "profiles.yml").read_text())["plantpulse"]
    assert profile["target"] == "dev"
    motherduck = profile["outputs"]["motherduck"]
    assert motherduck["type"] == "duckdb"
    assert motherduck["path"] == "md:plantpulse"
    assert motherduck["motherduck_token"] == "{{ env_var('MOTHERDUCK_TOKEN') }}"


def test_load_motherduck_refuses_without_token(monkeypatch):
    _clear(monkeypatch)
    spec = importlib.util.spec_from_file_location("load_motherduck", ROOT / "scripts" / "load_motherduck.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with pytest.raises(SystemExit, match="MOTHERDUCK_TOKEN"):
        module.main()


def test_dashboard_sources_fall_back_to_published_extracts(monkeypatch):
    _clear(monkeypatch)
    spec = importlib.util.spec_from_file_location("sources", ROOT / "dashboard" / "sources.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    tables, source = module.load_all()
    assert source == "published extracts"
    assert tables["fleet"]
    assert tables["revenue_by_month"]
