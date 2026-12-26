"""Found by using the release the way a person does: a trip page left open, a trip over several days, an alarm with old data,
a backup from an older version and a car that drives at a steady speed."""

from datetime import UTC, date, datetime, timedelta

from tests.test_api_writes import car  # noqa: F401  (the fixture)
from tests.test_trip_when import _row, _trip
from tests.test_vehicle_backup import _restore
from tests.test_web import create_vehicle, slug

from carassistant import connectors, db, fuelstats, summary, tripstats, vehiclebackup


def _day(back: int) -> str:
    return (date.today() - timedelta(days=back)).isoformat()


def _fields(vid, tid):
    """What the trip page sends when nobody typed anything into its date and time fields."""
    row = _row(tid)
    shown = {"date": row["date"], "start_time": row["start_time"], "end_time": row["end_time"], "end_date": row["end_date"] or row["date"]}
    return {"back": "trip", "category": "private", **shown, **{f"was_{k}": v for k, v in shown.items()}}


def test_saving_a_trip_page_leaves_the_times_nobody_touched_alone(client):
    vid = create_vehicle(client, "Open Page")
    with db.tx() as conn:
        tid = _trip(conn, vid, _day(3), "10:00", "10:30", source="track")
    sent = _fields(vid, tid)
    assert 'name="was_end_time" value="10:30"' in client.get(f"/v/{slug(vid)}/trips/{tid}").text
    with db.tx() as conn:  # late positions arrive while the page is open
        conn.execute("UPDATE trips SET end_time = '11:15' WHERE id = ?", (tid,))
    client.post(f"/v/{vid}/trips/{tid}", data={**sent, "purpose": "Visit"}, follow_redirects=False)
    row = _row(tid)
    assert (row["end_time"], row["purpose"], row["end_manual"] or 0, row["start_manual"] or 0) == ("11:15", "Visit", 0, 0)
    client.post(f"/v/{vid}/trips/{tid}", data={**sent, "end_time": "11:45"}, follow_redirects=False)  # this one was typed
    assert (_row(tid)["end_time"], _row(tid)["end_manual"]) == ("11:45", 1)


def test_a_trip_over_several_days_is_no_driving_time(client):
    vid = create_vehicle(client, "Long Way")
    with db.tx() as conn:
        long = _trip(conn, vid, _day(10), "08:00", "09:00", end_date=_day(7), distance_km=490.0)
        _trip(conn, vid, _day(2), "08:00", "09:00", distance_km=60.0)
        got = tripstats.analyse(conn, vid, "all", lambda km: km)
    assert (got["km"], got["minutes"], round(got["avg_kmh"])) == (550.0, 60, 60)
    page = client.get(f"/v/{slug(vid)}/trips/{long}").text
    assert "73:00" in page and ">7 <small>km/h" not in page


def test_the_reading_at_the_end_of_a_trip_belongs_to_the_day_it_ended(client):
    vid = create_vehicle(client, "Counter")
    with db.tx() as conn:
        for back, km in ((14, 10000), (7, 11500)):
            summary.record_odometer(conn, vid, km, "test", _day(back))
        _trip(conn, vid, _day(10), "08:00", "18:00", end_date=_day(5), start_km=10200, end_km=12600)
        _trip(conn, vid, _day(2), "23:30", "00:30", start_km=12600, end_km=12650)
        rows = summary.odometer_readings(conn, vid)
    assert [(r["date"], r["km"], r["odd"]) for r in rows if r["kind"] == "trips"] == [(_day(1), 12650, ""), (_day(5), 12600, "")]


def test_an_older_backup_does_not_reset_the_log_limits_of_the_car(client):
    vid = create_vehicle(client, "Limits")
    with db.tx() as conn:
        older = vehiclebackup.export(conn, vid)
        connectors.set_log_keep(conn, vid, 5000)
        connectors.set_log_days(conn, vid, 30)
    older = _without_marker(older)
    assert _restore(client, older, "replace").status_code == 303
    with db.tx() as conn:
        assert (connectors.log_keep(conn, vid), connectors.log_days(conn, vid)) == (5000, 30)
        connectors.set_log_keep(conn, vid, 1000)
        connectors.set_log_days(conn, vid, 7)
        newer = vehiclebackup.export(conn, vid)  # this file knows the settings: a car with the defaults is restored with the defaults
        connectors.set_log_keep(conn, vid, 200)
    assert _restore(client, newer, "replace").status_code == 303
    with db.tx() as conn:
        assert connectors.log_keep(conn, vid) == 1000


def test_a_drive_over_midnight_is_not_counted_twice_in_the_kilometres(client):
    vid = create_vehicle(client, "Midnight")
    with db.tx() as conn:
        conn.execute("DELETE FROM odometer WHERE vehicle_id = ?", (vid,))  # (the reading the car was created with, dated today)
        for back, km in ((6, 1000), (3, 1020)):  # (the second one was sent during the drive, before midnight)
            summary.record_odometer(conn, vid, km, "test", _day(back))
        _trip(conn, vid, _day(3), "23:30", "00:30", start_km=1000, end_km=1050)
        got = fuelstats.kilometres(conn, vid, "day", 8)
    assert sum(v or 0 for _key, v in got) == 50


def _without_marker(data: bytes) -> bytes:
    import io
    import json
    import zipfile

    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as src, zipfile.ZipFile(out, "w") as dst:
        for name in src.namelist():
            raw = src.read(name)
            if name.endswith(".json"):
                got = json.loads(raw)
                if isinstance(got, dict) and got.pop("log_limits", None):
                    raw = json.dumps(got).encode()
            dst.writestr(name, raw)
    return out.getvalue()


def test_an_alarm_that_went_off_still_says_how_old_the_data_is(client, car):  # noqa: F811
    _c, vid, _t, _h = car
    old = (datetime.now().astimezone() - timedelta(days=3)).isoformat(timespec="seconds")
    with db.tx() as conn:
        connectors._store(conn, vid, "alarm_state", "triggered", old)
        connectors._store(conn, vid, "locked", "locked", old)
    page = client.get(f"/v/{slug(vid)}/security").text
    head = page.split('class="sh-facts"')[0]
    assert "3 days" in head or "3 Tagen" in head


def test_the_same_speed_at_a_new_place_is_news(client, car):  # noqa: F811
    _c, vid, _t, h = car
    old = (datetime.now(UTC) - timedelta(minutes=10)).isoformat(timespec="seconds")  # (stored times are UTC)

    def send(body):
        assert client.post(f"/api/v1/vehicles/{vid}/data", headers=h, json=body).status_code == 200
        with db.tx() as conn:
            return conn.execute("SELECT updated FROM live WHERE vehicle_id = ? AND key = 'speed_kmh'", (vid,)).fetchone()["updated"]

    send({"speed_kmh": 50, "position": {"lat": 50.0, "lon": 8.0}})
    with db.tx() as conn:
        conn.execute("UPDATE live SET updated = ? WHERE vehicle_id = ?", (old, vid))
    assert send({"speed_kmh": 50, "position": {"lat": 50.0, "lon": 8.0}}) == old, "the same place: a remembered value sent again"
    assert send({"speed_kmh": 50, "position": {"lat": 50.01, "lon": 8.0}}) > old
