import hashlib
import zipfile
from pathlib import Path

import pytest

from plantpulse_data import download
from plantpulse_data.pins import FALLBACK_URL, PRIMARY_URL

TRAIN = b"1 1 0.1 0.2 100.0\n1 2 0.1 0.2 100.0\n\n"
RUL = b"112\n98\n"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _zip(path: Path, members: dict[str, bytes]) -> Path:
    with zipfile.ZipFile(path, "w") as archive:
        for name, payload in members.items():
            archive.writestr(name, payload)
    return path


@pytest.fixture
def pins(monkeypatch):
    expected = {"train_FD001.txt": _sha(TRAIN), "RUL_FD001.txt": _sha(RUL)}
    monkeypatch.setattr(download, "file_pins", lambda: dict(expected))
    return expected


def test_extract_writes_files_and_counts_non_blank_rows(tmp_path, pins):
    archive = _zip(
        tmp_path / "c.zip",
        {"CMAPSSData/train_FD001.txt": TRAIN, "CMAPSSData/RUL_FD001.txt": RUL, "CMAPSSData/readme.pdf": b"%PDF"},
    )
    records = download.extract_and_verify(archive, tmp_path / "out")
    by_name = {row["source_file"]: row for row in records}
    assert set(by_name) == {"train_FD001.txt", "RUL_FD001.txt"}
    assert by_name["train_FD001.txt"] == {
        "source_file": "train_FD001.txt",
        "sha256": pins["train_FD001.txt"],
        "byte_count": len(TRAIN),
        "row_count": 2,
    }
    assert by_name["RUL_FD001.txt"]["row_count"] == 2
    assert (tmp_path / "out" / "train_FD001.txt").read_bytes() == TRAIN
    assert not (tmp_path / "out" / "readme.pdf").exists()


def test_extract_refuses_a_changed_member(tmp_path, pins):
    archive = _zip(tmp_path / "c.zip", {"train_FD001.txt": TRAIN + b"1 3 0 0 0\n", "RUL_FD001.txt": RUL})
    with pytest.raises(RuntimeError, match="train_FD001.txt sha256 .* does not match pin"):
        download.extract_and_verify(archive, tmp_path / "out")


def test_extract_refuses_an_unexpected_text_file(tmp_path, pins):
    archive = _zip(tmp_path / "c.zip", {"train_FD001.txt": TRAIN, "RUL_FD001.txt": RUL, "extra.txt": b"x\n"})
    with pytest.raises(RuntimeError, match="unexpected text file extra.txt"):
        download.extract_and_verify(archive, tmp_path / "out")


def test_extract_refuses_a_missing_pinned_file(tmp_path, pins):
    archive = _zip(tmp_path / "c.zip", {"train_FD001.txt": TRAIN})
    with pytest.raises(RuntimeError, match="Pinned files missing from the zip: \\['RUL_FD001.txt'\\]"):
        download.extract_and_verify(archive, tmp_path / "out")


def _no_download(url, destination):
    raise AssertionError(f"unexpected download of {url}")


def test_ensure_zip_uses_a_cached_file_that_matches_the_pin(tmp_path, monkeypatch):
    payload = b"zip bytes"
    cached = tmp_path / "CMAPSSData.zip"
    cached.write_bytes(payload)
    monkeypatch.setattr(download, "zip_sha256", lambda: _sha(payload))
    monkeypatch.setattr(download, "_download", _no_download)
    meta = download.ensure_zip(cached)
    assert meta == {
        "sha256": _sha(payload),
        "md5": hashlib.md5(payload).hexdigest(),
        "url": "cache",
        "byte_count": str(len(payload)),
    }


def test_ensure_zip_falls_back_to_the_mirror(tmp_path, monkeypatch):
    payload = b"good zip"
    calls = []

    def fake_download(url, destination):
        calls.append(url)
        if url == PRIMARY_URL:
            raise OSError("primary down")
        destination.write_bytes(payload)

    monkeypatch.setattr(download, "zip_sha256", lambda: _sha(payload))
    monkeypatch.setattr(download, "_download", fake_download)
    meta = download.ensure_zip(tmp_path / "CMAPSSData.zip")
    assert calls == [PRIMARY_URL, FALLBACK_URL]
    assert meta["url"] == FALLBACK_URL
    assert meta["sha256"] == _sha(payload)


def test_ensure_zip_refuses_a_download_with_the_wrong_digest(tmp_path, monkeypatch):
    cached = tmp_path / "CMAPSSData.zip"
    cached.write_bytes(b"stale")
    monkeypatch.setattr(download, "zip_sha256", lambda: _sha(b"expected"))
    monkeypatch.setattr(download, "_download", lambda url, destination: destination.write_bytes(b"tampered"))
    with pytest.raises(RuntimeError, match="does not match pinned"):
        download.ensure_zip(cached)


def test_ensure_zip_reports_when_every_mirror_fails(tmp_path, monkeypatch):
    def failing(url, destination):
        raise OSError(f"cannot reach {url}")

    monkeypatch.setattr(download, "zip_sha256", lambda: _sha(b"expected"))
    monkeypatch.setattr(download, "_download", failing)
    with pytest.raises(RuntimeError, match="Could not download C-MAPSS.*cannot reach .*zenodo"):
        download.ensure_zip(tmp_path / "CMAPSSData.zip")
