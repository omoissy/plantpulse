"""Read the committed source pins. One place, used by the loader and the tests."""

from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN_FILE = ROOT / "provenance" / "cmapss.sha256"
FILE_PIN = ROOT / "provenance" / "cmapss_files.sha256"
SEED_FILES = ROOT / "seeds" / "expected_cmapss_files.csv"
SEED_PIN = ROOT / "seeds" / "expected_source_pin.csv"

PRIMARY_URL = "https://data.nasa.gov/docs/legacy/CMAPSSData.zip"
FALLBACK_URL = "https://zenodo.org/records/15346912/files/CMAPSSData.zip?download=1"


def zip_sha256() -> str:
    return PIN_FILE.read_text(encoding="utf-8").strip()


def file_pins() -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in FILE_PIN.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        digest, name = line.split(maxsplit=1)
        pins[name.strip()] = digest
    return pins


def seed_file_rows() -> list[dict[str, str]]:
    with SEED_FILES.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def seed_source_pin() -> dict[str, str]:
    with SEED_PIN.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 1:
        raise RuntimeError(f"{SEED_PIN} must contain exactly one pin row")
    return rows[0]
