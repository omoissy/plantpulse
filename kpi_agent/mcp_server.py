"""Minimal stdio MCP server with one tool: ask_kpi.

The tool calls MetricFlow. It does not expose a SQL tool.
"""

from __future__ import annotations

import json
import sys

from kpi_agent.__main__ import answer

PROTOCOL = "2024-11-05"


def _send(payload: dict) -> None:
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()


def _tools() -> list[dict]:
    return [
        {
            "name": "ask_kpi",
            "description": (
                "Answer a PlantPulse KPI question by querying the MetricFlow semantic layer. "
                "Covers uptime, MTBF, MTTR, utilization, MRR, ARR, churn, and net revenue retention. "
                "Does not accept or run SQL."
            ),
            "inputSchema": {
                "type": "object",
                "properties": {"question": {"type": "string"}},
                "required": ["question"],
                "additionalProperties": False,
            },
        }
    ]


def handle(message: dict) -> dict | None:
    method = message.get("method")
    message_id = message.get("id")
    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": message_id,
            "result": {
                "protocolVersion": PROTOCOL,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "plantpulse-kpi", "version": "1.0.0"},
            },
        }
    if method == "notifications/initialized":
        return None
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": message_id, "result": {"tools": _tools()}}
    if method == "tools/call":
        params = message.get("params") or {}
        name = params.get("name")
        if name != "ask_kpi":
            return {
                "jsonrpc": "2.0",
                "id": message_id,
                "error": {"code": -32602, "message": "Unknown tool. This server only answers KPI questions."},
            }
        question = (params.get("arguments") or {}).get("question", "")
        text = answer(str(question))
        return {
            "jsonrpc": "2.0",
            "id": message_id,
            "result": {"content": [{"type": "text", "text": text}], "isError": False},
        }
    if message_id is None:
        return None
    return {"jsonrpc": "2.0", "id": message_id, "error": {"code": -32601, "message": "Method not found"}}


def main() -> None:
    for line in sys.stdin:
        if not line.strip():
            continue
        response = handle(json.loads(line))
        if response is not None:
            _send(response)


if __name__ == "__main__":
    main()
