"""The raw data view (rawdata.py): what arrived and what became of it, also for a refused delivery. The VIN is shown as it came (it is only compared with the one typed in)."""

import sqlite3

from carassistant import rawdata


def test_a_delivery_is_noted_field_by_field_and_a_refused_one_names_its_culprit():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE plugin_raw (addon_pk INTEGER PRIMARY KEY, data TEXT NOT NULL)")
    rawdata.record(
        conn, 1, {"speed_kmh": 50, "vin": "ABC12345", "range_km": 4}, {"speed_kmh": "stored", "range_km": "ignored (taken by X)"}
    )
    got = rawdata.read(conn, 1)
    assert got["speed_kmh"]["state"] == "stored" and got["speed_kmh"]["raw"] == "50"
    assert got["range_km"] == {**got["range_km"], "state": "ignored", "why": "taken by X"} and got["vin"]["raw"] == '"ABC12345"'
    rawdata.record(conn, 1, {"charging": "X", "speed_kmh": 60}, None, "'charging' must be true or false.")
    got = rawdata.read(conn, 1)
    assert got["charging"]["state"] == "refused" and got["speed_kmh"]["state"] == "dropped" and got["speed_kmh"]["why"] == "charging"
    rawdata.record(conn, None, {"speed_kmh": 1}, {})  # not a plugin: nothing
    assert rawdata.read(conn, 2) == {}


def test_every_field_of_the_catalog_is_kept_and_unknown_names_cannot_push_one_out():
    from carassistant import connectors

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE plugin_raw (addon_pk INTEGER PRIMARY KEY, data TEXT NOT NULL)")
    fields = sorted(connectors.KNOWN - {"measured_at"})
    assert len(connectors.KNOWN) <= rawdata.MAX_FIELDS  # the guard: the catalog never outgrows the store
    rawdata.record(conn, 1, {f: 1 for f in fields}, {f: "stored" for f in fields})
    assert set(rawdata.read(conn, 1)) == set(fields)
    rawdata.record(conn, 1, {f"junk_{i}": 1 for i in range(500)}, None, "Unknown field(s).")
    got = rawdata.read(conn, 1)
    assert set(fields) <= set(got) and len(got) == len(fields) + rawdata.MAX_UNKNOWN <= rawdata.MAX_FIELDS
    assert "junk_499" in got and "junk_0" not in got  # the newest unknown ones stay
