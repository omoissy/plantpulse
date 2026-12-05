"""Write a mermaid lineage diagram from the dbt manifest."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "target" / "manifest.json"
DEST = ROOT / "docs" / "lineage.md"

LAYERS = ("staging", "intermediate", "marts", "snapshots")


def _layer(path: str) -> str:
    for name in LAYERS:
        if f"/{name}/" in path or path.startswith(f"{name}/"):
            return name
    if "snapshots" in path:
        return "snapshots"
    return "other"


def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    nodes = manifest["nodes"]
    keep = {}
    for unique_id, node in nodes.items():
        if node.get("package_name") != "plantpulse":
            continue
        if node.get("resource_type") not in {"model", "snapshot", "seed"}:
            continue
        keep[unique_id] = node

    lines = [
        "# Model lineage",
        "",
        "The picture is the dbt docs lineage graph for `fact_asset_day`,",
        "captured from a local `dbt docs serve` by `scripts/capture_screenshots.py`.",
        "",
        "![dbt docs lineage for fact_asset_day](figures/lineage.png)",
        "",
        "The mermaid graph is the same project, written from `target/manifest.json`",
        "by this script. Elementary and package nodes are omitted.",
        "",
        "```mermaid",
        "flowchart LR",
    ]
    for unique_id, node in sorted(keep.items(), key=lambda item: item[1]["name"]):
        layer = _layer(node.get("original_file_path") or node.get("path") or "")
        if node["resource_type"] == "seed":
            layer = "seed"
        node_id = node["name"]
        lines.append(f"    {node_id}[{node_id}]:::{layer}")
    for unique_id, node in keep.items():
        for parent in node.get("depends_on", {}).get("nodes", []):
            if parent not in keep:
                continue
            lines.append(f"    {keep[parent]['name']} --> {node['name']}")
    lines.extend(
        [
            "    classDef staging fill:#d6eaf8,stroke:#1a5276",
            "    classDef intermediate fill:#fcf3cf,stroke:#7d6608",
            "    classDef marts fill:#d5f5e3,stroke:#0e6655",
            "    classDef snapshots fill:#f5cba7,stroke:#6e2c00",
            "    classDef seed fill:#e8daef,stroke:#4a235a",
            "    classDef other fill:#f4f6f7,stroke:#566573",
            "```",
            "",
        ]
    )
    DEST.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {DEST}")


if __name__ == "__main__":
    main()
