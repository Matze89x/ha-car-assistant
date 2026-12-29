"""The 12 V battery: the charge level beside the voltage, its limit, the history of the lowest reading of each day and the three views of the tile."""

import io
import json
import zipfile
from datetime import UTC, date, datetime, timedelta

from tests.test_web import create_vehicle, slug

from carassistant import battery12, connectors, db, vehiclebackup, warnbar


def _live(**values) -> dict:
    now = datetime.now(UTC)
    return {key: (str(value), now) for key, value in values.items()}


def _send(vid: int, days_ago: float = 0, **values) -> None:
    at = (datetime.now(UTC) - timedelta(days=days_ago)).isoformat(timespec="seconds")
    with db.tx() as conn:
        got = connectors.ingest(conn, vid, {**values, "measured_at": at}, "test")
    assert all(not said.startswith("error") for said in got.values()), got


def _week(vid: int) -> list[tuple]:
    with db.tx() as conn:
        return [(d["volts"], d["pct"]) for d in battery12.days(conn, vid)]


def test_the_charge_level_is_the_big_figure_and_counts_with_the_voltage():
    both = battery12.report(_live(battery_12v_v=12.7, battery_12v_pct=82))
    assert both["ready"] and both["tone"] == "ok" and both["pct"] == 82 and both["volts"] == 12.7
    assert both["mark"] == 82 and both["warn_at"] == 50  # the scale is that of the charge level
    low = battery12.report(_live(battery_12v_v=12.7, battery_12v_pct=44))  # a fine voltage does not make an empty battery fine
    assert low["tone"] == "soon" and low["low"] == {"pct"}
    assert battery12.report(_live(battery_12v_v=11.8, battery_12v_pct=80))["low"] == {"v"}
    assert battery12.report(_live(battery_12v_pct=20))["low"] == {"pct", "red"}
    only = battery12.report(_live(battery_12v_pct=50))
    assert only["ready"] and only["volts"] is None and only["tone"] == "ok"  # exactly the limit is still fine


def test_a_reading_that_is_none_is_no_reading():
    for bad in ("x", "", "nan", "inf", "0", "-3", "101"):
        assert battery12.report(_live(battery_12v_pct=bad))["ready"] is False, bad
    assert battery12.report({})["ready"] is False


def test_the_limits_of_the_person_move_the_tile_too():
    assert battery12.report(_live(battery_12v_pct=60), limits={"battery_pct": 70})["tone"] == "soon"
    assert battery12.report(_live(battery_12v_v=12.0), limits={"battery_v": 12.1})["tone"] == "soon"


def test_a_day_counts_with_its_lowest_reading(client):
    vid = create_vehicle(client)
    _send(vid, days_ago=2, battery_12v_v=12.4, battery_12v_pct=71)
    _send(vid, battery_12v_v=12.6, battery_12v_pct=85)
    _send(vid, battery_12v_v=13.9, battery_12v_pct=88)  # the charger while driving does not hide the weakest moment
    week = _week(vid)
    assert len(week) == 7 and week[-1] == (12.6, 85) and week[-3] == (12.4, 71) and week[-2] == (None, None)
    _send(vid, days_ago=1, battery_12v_v=12.1)  # older than what is shown now: still a reading of its day
    assert _week(vid)[-2] == (12.1, None)
    with db.tx() as conn:
        assert conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'battery_12v_v'", (vid,)).fetchone()[0] == "13.9"


def test_old_days_are_dropped(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("INSERT INTO battery12_days VALUES(?,?,?,?)", (vid, (date.today() - timedelta(days=60)).isoformat(), 12.0, 50))
    _send(vid, days_ago=50, battery_12v_v=12.0)  # too old to keep
    _send(vid, battery_12v_v=12.5)
    with db.tx() as conn:
        assert [r["day"] for r in conn.execute("SELECT day FROM battery12_days WHERE vehicle_id = ?", (vid,))] == [date.today().isoformat()]


def test_the_history_and_the_limit_are_in_the_backup_of_the_car(client):
    vid = create_vehicle(client)
    _send(vid, days_ago=1, battery_12v_v=12.4, battery_12v_pct=71)
    _send(vid, battery_12v_v=12.6, battery_12v_pct=85)
    with db.tx() as conn:
        db.set_setting(conn, f"{warnbar.PREFIX}.{vid}", '{"limits": {"battery_pct": 65}, "off": []}')
        raw = vehiclebackup.export(conn, vid)
    with db.tx() as conn:
        new = vehiclebackup.restore(conn, raw)
        assert warnbar.load(conn, new)["limits"]["battery_pct"] == 65
    assert _week(new) == _week(vid)


def test_a_hand_edited_file_cannot_break_the_page_of_the_car(client):
    vid = create_vehicle(client)
    _send(vid, battery_12v_v=12.6, battery_12v_pct=85)
    with db.tx() as conn:
        raw = vehiclebackup.export(conn, vid)
    today = date.today().isoformat()

    def edited(tables):
        tables["battery12_days"] = [
            {"day": today, "volts": "12,4", "pct": "fifty"},
            {"day": today, "volts": "twelve", "pct": 40},  # the same day twice
            {"volts": 12.1},  # no day
        ]

    source = zipfile.ZipFile(io.BytesIO(raw))
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as target:
        for name in source.namelist():
            content = source.read(name)
            if name == "vehicle.json":
                data = json.loads(content)
                edited(data["tables"])
                content = json.dumps(data).encode()
            target.writestr(name, content)
    with db.tx() as conn:
        new = vehiclebackup.restore(conn, out.getvalue())
    assert _week(new)[-1] == (None, 40)
    assert client.get(f"/v/{slug(new)}").status_code == 200


def test_the_three_views_of_the_tile(client):
    vid = create_vehicle(client)
    _send(vid, days_ago=1, battery_12v_v=12.4, battery_12v_pct=44)
    _send(vid, battery_12v_v=12.6, battery_12v_pct=82)
    home = client.get(f"/v/{slug(vid)}").text
    tile = home[home.index('data-k="battery"') :]
    tile = tile[: tile.index("</section>")]
    assert 'data-opt-detail="normal"' in tile[:400]
    assert '82 <span class="unit">%</span>' in tile and "12.6 V" in tile and "All good" in tile
    assert 'class="bat-week bat-mini wd-lvn"' in tile and "44–82 %" in tile  # standard: the small bars and the span of the week
    assert '<svg class="bat-fig wd-lv3 ok"' in tile and tile.count('class="bat-series wd-lv3"') == 2  # detailed: the drawing, both series


def test_the_warning_bar_names_the_charge_level(client):
    vid = create_vehicle(client)
    _send(vid, battery_12v_v=12.6, battery_12v_pct=30)
    home = client.get(f"/v/{slug(vid)}").text
    assert "below 50 %" in home
    assert "Charge the battery" in home and "Below 50 % charge the car may not start safely." in home


def test_a_steady_value_said_again_without_a_time_counts_for_today(client):
    """A sender without measured_at repeats the same figure: the stored "last signal" keeps its old time, the history still gets today."""
    vid = create_vehicle(client)
    with db.tx() as conn:
        connectors.ingest(conn, vid, {"battery_12v_v": 12.5, "battery_12v_pct": 80}, "test")
    old = (datetime.now(UTC) - timedelta(days=40)).isoformat(timespec="seconds")
    with db.tx() as conn:
        conn.execute("UPDATE live SET updated = ? WHERE vehicle_id = ?", (old, vid))
        conn.execute("DELETE FROM battery12_days WHERE vehicle_id = ?", (vid,))
        connectors.ingest(conn, vid, {"battery_12v_v": 12.5, "battery_12v_pct": 80}, "test")
    assert _week(vid)[-1] == (12.5, 80)


def test_what_is_shown_is_what_is_compared():
    assert battery12.report(_live(battery_12v_v=11.87, battery_12v_pct=49.6))["tone"] == "ok"  # shown as 11.9 V and 50 %
    assert battery12.report(_live(battery_12v_v=11.84))["tone"] == "soon"
    assert battery12.report(_live(battery_12v_pct=49.4))["low"] == {"pct"}
