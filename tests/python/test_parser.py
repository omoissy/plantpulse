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
