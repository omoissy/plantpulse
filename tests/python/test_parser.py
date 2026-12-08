import pytest

from kpi_agent.mcp_server import handle
from kpi_agent.parser import UnsupportedQuestion, parse_question


def test_phrases_resolve_to_metric_names():
    assert parse_question("What is net revenue retention by month?").metric.name == "net_revenue_retention"
    assert parse_question("Show logo churn by segment").metric.name == "logo_churn"
    assert parse_question("What is churn?").metric.name == "gross_revenue_churn"
    assert parse_question("ARR please").group_by == ("metric_time__month",)
    parsed = parse_question("MTBF by dataset")
    assert parsed.metric.name == "mtbf"
    assert parsed.group_by == ("asset_day__dataset",)


def test_rejects_non_kpi_and_illegal_group():
    with pytest.raises(UnsupportedQuestion):
        parse_question("What is the average of sensor 2?")
    with pytest.raises(UnsupportedQuestion):
        parse_question("What is MRR by dataset?")


def test_mcp_lists_only_the_kpi_tool():
    response = handle(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {"protocolVersion": "2024-11-05"},
        }
    )
    assert response["result"]["serverInfo"]["name"] == "plantpulse-kpi"
    listed = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
    names = [tool["name"] for tool in listed["result"]["tools"]]
    assert names == ["ask_kpi"]
    refused = handle(
        {
            "jsonrpc": "2.0",
            "id": 3,
            "method": "tools/call",
            "params": {"name": "ask_kpi", "arguments": {"question": "select * from fact_cycle"}},
        }
    )
    text = refused["result"]["content"][0]["text"]
    assert "MetricFlow" in text
    assert "select" not in text.lower() or "I only answer" in text


def test_group_by_resolution_and_defaults():
    assert parse_question("What is MRR?").group_by == ("metric_time__month",)
    assert parse_question("What is uptime?").group_by == ()
    assert parse_question("Uptime % by split").group_by == ("asset_day__split",)
    assert parse_question("utilization train vs test").group_by == ("asset_day__split",)
    assert parse_question("MRR monthly by region").group_by == (
        "metric_time__month",
        "subscription_month__region",
    )
    assert parse_question("Mean time to repair by fleet").metric.name == "mttr"


def test_illegal_group_message_names_the_allowed_dimensions():
    with pytest.raises(UnsupportedQuestion) as excinfo:
        parse_question("MTBF by plan")
    message = str(excinfo.value)
    assert "MTBF cannot be grouped by plan_code" in message
    assert "asset_day__dataset" in message


def test_catalog_is_internally_consistent():
    from plantpulse_metrics.catalog import BY_NAME, HEADLINE, PHRASES

    assert len(BY_NAME) == len(HEADLINE)
    assert {name for _phrase, name in PHRASES} == set(BY_NAME)
    for spec in HEADLINE:
        assert set(spec.default_group_by) <= spec.group_bys


def test_mcp_rejects_unknown_tools_and_methods():
    unknown_tool = handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "run_sql"}})
    assert unknown_tool["error"]["code"] == -32602
    unknown_method = handle({"jsonrpc": "2.0", "id": 5, "method": "resources/list"})
    assert unknown_method["error"]["code"] == -32601
    assert handle({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None
    assert handle({"jsonrpc": "2.0", "method": "something/else"}) is None


def test_answer_formats_metricflow_rows(monkeypatch):
    import kpi_agent.__main__ as cli

    calls = []

    def fake_query(metric, group_by):
        calls.append((metric, group_by))
        return [{"asset_day__dataset": "FD001", "mtbf": "206.3"}]

    monkeypatch.setattr(cli, "query", fake_query)
    text = cli.answer("MTBF by dataset")
    assert calls == [("mtbf", ("asset_day__dataset",))]
    lines = text.splitlines()
    assert lines[0] == "MTBF (asset_day__dataset)"
    assert lines[2] == "Source: MetricFlow metric mtbf"
    assert lines[-2:] == ["asset_day__dataset | mtbf", "FD001 | 206.3"]

    monkeypatch.setattr(cli, "query", lambda metric, group_by: [])
    assert cli.answer("What is uptime?").endswith("MetricFlow returned no rows.")


def test_cli_demo_returns_nonzero_when_metricflow_fails(monkeypatch, capsys):
    import kpi_agent.__main__ as cli

    def broken(metric, group_by):
        raise RuntimeError("MetricFlow is not installed.")

    monkeypatch.setattr(cli, "query", broken)
    assert cli.main(["--demo"]) == 1
    out = capsys.readouterr().out
    assert "MetricFlow is not installed." in out
    assert "I only answer PlantPulse KPI questions" in out
    with pytest.raises(SystemExit):
        cli.main([])


def test_metricflow_query_requires_an_mf_binary(monkeypatch, tmp_path):
    from kpi_agent import metricflow

    monkeypatch.setattr(metricflow, "ROOT", tmp_path)
    monkeypatch.setattr(metricflow.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="MetricFlow is not installed"):
        metricflow.query("mtbf", ())


def test_mf_binary_prefers_the_project_venv_then_path(monkeypatch, tmp_path):
    from kpi_agent import metricflow

    monkeypatch.setattr(metricflow.shutil, "which", lambda name: "/usr/local/bin/mf" if name == "mf" else None)
    assert metricflow.mf_binary(tmp_path) == metricflow.Path("/usr/local/bin/mf")
    local = tmp_path / ".venv" / "bin" / "mf"
    local.parent.mkdir(parents=True)
    local.write_text("", encoding="utf-8")
    assert metricflow.mf_binary(tmp_path) == local
