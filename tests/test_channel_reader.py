"""One reader for every official channel (owner's order 2026-12-20): tiles, display items and a page's Live badge attach to the official channel first."""

from datetime import UTC, datetime

from carassistant import addons, connectors, db, display


def _car(client):
    client.post("/vehicles", data={"fuel2_type": "", "name": "Reader Car", "fuel_type": "petrol"})
    with db.tx() as conn:
        return conn.execute("SELECT id FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()["id"]


def test_the_reader_gives_every_single_value_channel(client):
    vid = _car(client)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    with db.tx() as conn:
        conn.execute("INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)", (vid, "speed_kmh", "42", now))
        connectors.ingest(
            conn,
            vid,
            {
                "ignition": True,
                "locked": False,
                "odometer_km": 5000,
                "charge_state": "charging",
                "charging": True,
                "doors": {"front_left": True, "trunk": False},
                "tyre_pressure_bar": {"fl": 2.4},
            },
            "t",
        )
        read = connectors.channel_reader(conn, vid)
        assert read("speed_kmh")[0] == "42"
        assert read("ignition")[0] == "yes" and read("locked")[0] == "no" and read("charging")[0] == "yes"
        assert read("odometer_km")[0] == "5000" and read("odometer_km")[1]  # with the time it was known
        assert read("charge_state")[0] == "charging"
        assert read("doors.front_left")[0] == "yes" and read("doors.trunk")[0] == "no" and read("doors.hood") is None
        assert read("tyre_pressure_bar.fl")[0] == "2.4" and read("tyre_pressure_bar.rr") is None
        assert read("vin") is None and read("position") is None and read("nothing") is None  # (not one value / not a channel)
    assert {"odometer_km", "ignition", "doors.front_left", "tyre_pressure_bar.fl", "charge_state", "speed_kmh"} <= connectors.READABLE


def test_a_page_is_live_through_the_official_ignition_and_a_package_may_name_any_channel():
    cleaned = addons._display_source({"data": "ignition"}, "signal", "data")
    assert cleaned == {"data": "ignition"}
    assert addons._display_source({"data": "vin"}, "signal", "data") == {}  # a check key, no value to show
    assert connectors.READABLE.isdisjoint({"position", "warnings", "vin"})


def test_the_live_badge_reads_ignition(client):
    vid = _car(client)
    with db.tx() as conn:
        page = {"live": {"data": "ignition"}}
        assert display.is_live(conn, vid, page) is False  # nothing known yet
        connectors.ingest(conn, vid, {"ignition": True}, "t")
        assert display.is_live(conn, vid, page) is True
        connectors.ingest(conn, vid, {"ignition": False}, "t")
        assert display.is_live(conn, vid, page) is False


def test_the_gear_reads_r_and_n_on_tiles_and_pages():
    from carassistant import widgets

    assert [widgets.gear_word(v, v) for v in ("-1", "0", "3", "D3")] == ["R", "N", "3", "D3"]
