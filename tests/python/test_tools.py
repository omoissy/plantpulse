import subprocess
from pathlib import Path

from plantpulse_data.tools import tool_path

ROOT = Path(__file__).resolve().parents[2]


def test_tool_path_prefers_the_project_venv_then_path(monkeypatch, tmp_path):
    monkeypatch.setattr("shutil.which", lambda name: f"/usr/local/bin/{name}")
    assert tool_path("dbt", tmp_path) == Path("/usr/local/bin/dbt")
    local = tmp_path / ".venv" / "bin" / "dbt"
    local.parent.mkdir(parents=True)
    local.write_text("", encoding="utf-8")
    assert tool_path("dbt", tmp_path) == local


def test_tool_path_is_none_when_the_tool_is_missing(monkeypatch, tmp_path):
    monkeypatch.setattr("shutil.which", lambda name: None)
    assert tool_path("dbt", tmp_path) is None


def test_only_tools_py_names_the_project_venv():
    """A hard-coded .venv path breaks CI, which has no venv. Use tool_path instead."""
    tracked = subprocess.run(
        ["git", "ls-files", "*.py"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    offenders = [
        path
        for path in tracked
        if path != "plantpulse_data/tools.py"
        and not path.startswith("tests/")
        and '".venv"' in (ROOT / path).read_text(encoding="utf-8")
    ]
    assert offenders == []
