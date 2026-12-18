"""Fixes of the system check of 2026-12-18: a recorded trip keeps its distance when it is edited, a future time of a track point is clamped, numbers must be finite,
the conversion mi/kWh, the contract end of a backup, the charge of a plug-in hybrid next to a refuel of the same day."""

from datetime import UTC, datetime, timedelta

import pytest

from carassistant import connectors, entities, habridge


def test_editing_a_recorded_trip_keeps_its_distance(conn, vehicle):
    tid = conn.execute(
        "INSERT INTO trips(vehicle_id, date, start_time, end_time, category, source, distance_km) VALUES(?,?,?,?,?,?,?)",
        (vehicle, "2026-05-01", "07:00", "07:30", "private", "track", 27.4),
    ).lastrowid
    entity = entities.ENTITIES["trips"]
    values = entities._trip_prepare({"date": "2026-05-01", "category": "business", "start_km": None, "end_km": None})
    entities.update(conn, entity, vehicle, tid, values)
    row = conn.execute("SELECT * FROM trips WHERE id = ?", (tid,)).fetchone()
    assert row["distance_km"] == 27.4 and row["category"] == "business"


def test_the_distance_made_from_two_odometer_readings_goes_with_them(conn, vehicle):
    tid = conn.execute(
        "INSERT INTO trips(vehicle_id, date, category, source, start_km, end_km, distance_km) VALUES(?,?,?,?,?,?,?)",
        (vehicle, "2026-05-01", "private", "manual", 100, 142, 42.0),
    ).lastrowid
    values = entities._trip_prepare({"date": "2026-05-01", "category": "private", "start_km": None, "end_km": None})
    values["start_km"] = values["end_km"] = None
    entities.update(conn, entities.ENTITIES["trips"], vehicle, tid, values)
    assert conn.execute("SELECT distance_km FROM trips WHERE id = ?", (tid,)).fetchone()["distance_km"] is None


@pytest.mark.parametrize("raw", ["nan", "inf", "-inf", "1e999", "1e30"])
def test_numbers_of_a_form_must_be_finite_and_sensible(raw):
    with pytest.raises(entities.FormError):
        entities.parse_float(raw, "f.amount")
    assert entities.parse_float("12,5", "f.amount") == 12.5


def test_a_track_point_from_the_future_is_taken_as_now(conn, vehicle):
    ahead = (datetime.now(UTC) + timedelta(hours=2)).isoformat(timespec="seconds")
    connectors.ingest_track(conn, vehicle, {"points": [{"ts": ahead, "lat": 48.1, "lon": 11.5}]})
    stamp = conn.execute("SELECT ts FROM vehicle_track WHERE vehicle_id = ?", (vehicle,)).fetchone()["ts"]
    assert datetime.fromisoformat(stamp) <= datetime.now(UTC) + timedelta(seconds=2)


def test_miles_per_kwh_are_converted_right():
    assert habridge.convert("l/100km", "mi/kWh", 4) == pytest.approx(15.534, abs=0.01)


def test_the_web_app_reads_the_page_again_when_it_comes_back_after_a_while(client):
    """An app on the home screen that was in the background shows the page it left, hours old: resume.js reads it again after a minute away."""
    page = client.get("/")
    assert "/static/resume.js" in page.text
    js = client.get("/static/resume.js").text
    assert "visibilitychange" in js and "location.reload()" in js and "AWAY = 60" in js
    assert "=>" not in js and "const " not in js and "let " not in js  # (a phone that is a few versions behind must read it, too)


def test_a_plugin_restart_that_sends_slow_values_does_not_make_the_car_look_awake():
    """Warnings and due dates that come in at once when a plugin starts again are no sign that the car was on."""
    from datetime import UTC, datetime

    from carassistant import status

    t = lambda h, m: datetime(2026, 12, 18, h, m, tzinfo=UTC)  # noqa: E731
    live = {
        "ignition": ("off", t(13, 56)),
        "warnings": ("{}", t(17, 22)),
        "oil_change_due_km": ("1000", t(17, 22)),
    }
    assert status.last_signal(live) == t(13, 56)
    assert status.last_signal({"warnings": ("{}", t(17, 22))}) == t(17, 22)  # nothing else yet: it still says something
    assert status.last_signal({}) is None


def test_the_trip_export_follows_the_units_of_the_server():
    from carassistant import trips, units

    rows = [
        {"date": "2026-12-01", "start_time": "08:00", "end_time": "09:00", "start_place": "A", "end_place": "B", "start_km": 1000.0, "end_km": 1100.0,
         "distance_km": 100.0, "category": "business", "purpose": "x"}
    ]  # fmt: skip
    labels = {k: k for k in ("date", "start", "end", "from", "to", "start_km", "end_km", "distance", "category", "purpose")}
    labels["cat.business"] = "business"
    metric = trips.csv_bytes(rows, labels).decode("utf-8-sig")
    assert "100,0" in metric and "(km)" not in metric  # as it always was
    miles = units.Units("us", "USD")
    shown = trips.csv_bytes(rows, labels, miles.d, miles.dist_unit).decode("utf-8-sig")
    assert "distance (mi)" in shown and "62,1" in shown
