"""Download the pinned C-MAPSS zip and check every text member."""

from __future__ import annotations

import hashlib
import http.client
import urllib.request
import zipfile
from pathlib import Path

from plantpulse_data.pins import FALLBACK_URL, PRIMARY_URL, file_pins, zip_sha256

USER_AGENT = "plantpulse-data-loader/1.0"
TEXT_SUFFIXES = {".txt"}


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def _download(url: str, destination: Path) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(request, timeout=25) as response, destination.open("wb") as handle:
        while True:
            chunk = response.read(1024 * 256)
            if not chunk:
                break
            handle.write(chunk)


def ensure_zip(destination: Path) -> dict[str, str]:
    """Return digest metadata for the zip. Download only when the pin does not match."""
    expected = zip_sha256()
    if destination.exists():
        payload = destination.read_bytes()
        actual = _sha256(payload)
        if actual == expected:
            return {"sha256": actual, "md5": _md5(payload), "url": "cache", "byte_count": str(len(payload))}
    last_error: Exception | None = None
    for url in (PRIMARY_URL, FALLBACK_URL):
        try:
            _download(url, destination)
        except (OSError, http.client.HTTPException) as exc:  # try the next mirror
            last_error = exc
            continue
        payload = destination.read_bytes()
        actual = _sha256(payload)
        if actual != expected:
            raise RuntimeError(
                f"Downloaded {url} sha256 {actual} does not match pinned {expected}."
            )
        return {"sha256": actual, "md5": _md5(payload), "url": url, "byte_count": str(len(payload))}
    raise RuntimeError(f"Could not download C-MAPSS from the pinned URLs. Last error: {last_error}")


def extract_and_verify(zip_path: Path, extract_dir: Path) -> list[dict[str, object]]:
    """Extract text members and refuse the run if any digest differs from the pin."""
    expected = file_pins()
    extract_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, object]] = []
    with zipfile.ZipFile(zip_path) as archive:
        for info in archive.infolist():
            name = Path(info.filename).name
            if not name or Path(info.filename).suffix.lower() not in TEXT_SUFFIXES:
                continue
            if name not in expected:
                raise RuntimeError(f"Zip contains unexpected text file {name}")
            payload = archive.read(info)
            actual = _sha256(payload)
            if actual != expected[name]:
                raise RuntimeError(f"{name} sha256 {actual} does not match pin {expected[name]}")
            target = extract_dir / name
            target.write_bytes(payload)
            row_count = sum(1 for line in payload.decode("utf-8", "replace").splitlines() if line.strip())
            records.append(
                {
                    "source_file": name,
                    "sha256": actual,
                    "byte_count": len(payload),
                    "row_count": row_count,
                }
            )
    missing = sorted(set(expected) - {row["source_file"] for row in records})
    if missing:
        raise RuntimeError(f"Pinned files missing from the zip: {missing}")
    return records
