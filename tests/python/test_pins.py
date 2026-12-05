from plantpulse_data.pins import file_pins, seed_file_rows, seed_source_pin, zip_sha256


def test_zip_pin_matches_seed():
    pin = seed_source_pin()
    assert pin["zip_sha256"] == zip_sha256()
    assert pin["zip_md5"] == "79a22f36e80606c69d0e9e4da5bb2b7a"
    assert pin["synthetic_seed"] == "42"


def test_file_pins_match_seed():
    pins = file_pins()
    rows = seed_file_rows()
    assert set(pins) == {row["source_file"] for row in rows}
    for row in rows:
        assert pins[row["source_file"]] == row["sha256"]
        assert len(row["sha256"]) == 64
