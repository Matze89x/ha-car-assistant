"""What happens when a car does not deliver a value (no odometer, no ignition, no speed, no times), and what goes back to Home Assistant."""

from datetime import UTC, date, datetime, timedelta

from carassistant import db, fuelstats, mqtt_ha, status, summary, trips, warnbar
from test_connectors import api, hdr, setup  # noqa: F401  (the fixture and the helpers of the Plugin API tests)


def _points(start, count=10, speed=40, times=True):
    return [
        {"lat": 52.5 + m * 0.002, "lon": 13.4, **({"ts": (start + timedelta(minutes=m)).isoformat()} if times else {}),
         **({"speed_kmh": speed} if speed else {})}
        for m in range(count)
    ]  # fmt: skip


def _trip(conn, day, end, km):
    conn.execute(
        "INSERT INTO trips(vehicle_id, date, end_time, category, source, distance_km) VALUES(1, ?, ?, 'private', 'track', ?)",
        (day, end, km),
    )


def test_recorded_trips_count_as_kilometres_without_an_odometer(api):  # noqa: F811
    setup(api)
    today = date(2026, 11, 20)
    with db.tx() as conn:
        conn.execute("DELETE FROM odometer")
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km) VALUES(1, '2026-09-01', 50000)")
        _trip(conn, "2026-11-03", "10:00", 100.5)
        _trip(conn, "2026-11-04", "10:00", 66.3)
        assert fuelstats.kilometres(conn, 1, "month", 1, today)[0][1] == 166.8
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km) VALUES(1, '2026-11-19', 50900)")
        assert fuelstats.kilometres(conn, 1, "month", 1, today)[0][1] == 900  # the readings say more: they count


def test_a_noticed_refuel_never_takes_an_old_odometer(api):  # noqa: F811
    setup(api)
    now = datetime.now(UTC)
    with db.tx() as conn:
        conn.execute("DELETE FROM odometer")
        conn.execute("DELETE FROM live WHERE key = 'odometer_km'")
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km) VALUES(1, '2025-01-01', 50000)")
        assert summary.recent_odometer(conn, 1, now) is None
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km) VALUES(1, ?, 50900)", (now.date().isoformat(),))
        assert summary.recent_odometer(conn, 1, now) == 50900


def test_a_summary_waits_for_the_drive_that_is_still_open(api):  # noqa: F811
    setup(api)
    day = (datetime.now() - timedelta(days=1)).astimezone().replace(hour=12, minute=0, second=0, microsecond=0)
    with db.tx() as conn:
        _trip(conn, day.date().isoformat(), "11:45", 3.3)
        for m in range(8):  # the next drive, not a trip yet
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon) VALUES(1, ?, ?, 13.4)",
                ((day - timedelta(minutes=8 - m)).astimezone(UTC).isoformat(), 52.5 + m * 0.003),
            )
        conn.execute("INSERT INTO trip_summaries(vehicle_id, ts, consumption) VALUES(1, ?, 14.2)", (day.astimezone(UTC).isoformat(),))
        assert trips.attach_summaries(conn, 1) == 0
        assert conn.execute("SELECT consumption_l100 FROM trips").fetchone()[0] is None


def test_two_partial_summaries_fill_the_same_trip(api):  # noqa: F811
    setup(api)
    day = (datetime.now() - timedelta(days=1)).astimezone().replace(hour=12, minute=0, second=0, microsecond=0)
    at = day.astimezone(UTC).isoformat()
    with db.tx() as conn:
        _trip(conn, day.date().isoformat(), "11:43", 5.0)
        _trip(conn, day.date().isoformat(), "12:00", 6.0)
        conn.execute("INSERT INTO trip_summaries(vehicle_id, ts, consumption) VALUES(1, ?, 7.1)", (at,))
        conn.execute("INSERT INTO trip_summaries(vehicle_id, ts, minutes) VALUES(1, ?, 6)", (at,))
        assert trips.attach_summaries(conn, 1) == 2
        got = conn.execute("SELECT end_time, consumption_l100, bc_minutes FROM trips ORDER BY end_time").fetchall()
        assert [tuple(r) for r in got] == [("11:43", None, None), ("12:00", 7.1, 6)]


def test_a_batch_without_times_sent_twice_is_stored_once(api):  # noqa: F811
    token = setup(api)
    body = {"points": _points(None, 5, times=False)}
    for _ in range(3):
        assert api.post("/api/v1/vehicles/1/track", headers=hdr(token), json=body).status_code == 200
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicle_track").fetchone()[0] == 5


def test_a_newer_position_without_a_speed_drops_the_old_speed(api):  # noqa: F811
    token = setup(api)
    start = datetime.now(UTC) - timedelta(minutes=30)
    api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": _points(start, 1, speed=50)})
    api.post("/api/v1/vehicles/1/track", headers=hdr(token), json={"points": _points(start + timedelta(minutes=20), 1, speed=None)})
    with db.tx() as conn:
        assert conn.execute("SELECT value FROM live WHERE key = 'speed_kmh'").fetchone() is None


def test_lights_and_handbrake_warnings_are_offered_with_the_ignition_only():
    now = datetime.now(UTC)
    assert not warnbar.has_channel("lights", {"lights": ("{}", now)})
    assert warnbar.has_channel("lights", {"lights": ("{}", now), "ignition": ("off", now)})
    assert not warnbar.has_channel("handbrake", {"parking_brake": ("no", now)})


def test_lights_single_parts_and_own_channels_go_to_home_assistant(api):  # noqa: F811
    token = setup(api)
    body = {"doors": {"front_left": True, "trunk": False}, "lights": {"low_beam": True}}
    assert api.post("/api/v1/vehicles/1/data", headers=hdr(token), json=body).status_code == 200
    assert api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": {"my_plugin.boost": "1.4"}}).status_code == 200
    with db.tx() as conn:
        vehicle = conn.execute("SELECT * FROM vehicles").fetchone()
        values = mqtt_ha.compute_values(conn, vehicle)
        assert values["doors.front_left"] == "ON" and values["doors.trunk"] == "OFF" and values["doors.hood"] is None
        assert values["lights"] == "ON" and values["lights.low_beam"] == "ON"
        keys = {s.key for s in mqtt_ha.wanted_sensors(vehicle, values)}
        assert {"lights", "lights.low_beam", "doors.trunk"} <= keys and "doors.hood" not in keys
        own = mqtt_ha.own_channels(conn, 1)
        assert [(o["slot"], o["value"]) for o in own] == [("own_my_plugin__boost", "1.4")]
        payload = mqtt_ha.own_payload(vehicle, own[0])
        assert payload["unique_id"].endswith("_own_my_plugin__boost") and payload["state_topic"].endswith("/own_my_plugin__boost/state")


def test_nothing_private_goes_out_as_an_own_channel(api):  # noqa: F811
    token = setup(api)
    signals = {
        "my_plugin.vin": "WXYZZZ12345678901",
        "my_plugin.home_lat": "52.5",
        "my_plugin.note": "52.51234, 13.41234",
        "my_plugin.a.b": "1",
    }
    assert api.post("/api/v1/vehicles/1/signals", headers=hdr(token), json={"signals": signals}).status_code == 200
    with db.tx() as conn:
        assert [o["value"] for o in mqtt_ha.own_channels(conn, 1)] == ["1"]
    mqtt_ha.remember_own(1, ["own_x"])
    assert mqtt_ha.own_sent(1) == ["own_x"]


def test_trip_kilometres_are_not_counted_again_in_the_next_reading(api):  # noqa: F811
    setup(api)
    with db.tx() as conn:
        conn.execute("DELETE FROM odometer")
        for day, km in (("2026-09-30", 10000), ("2026-12-01", 10500)):
            conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km) VALUES(1, ?, ?)", (day, km))
        _trip(conn, "2026-11-10", "10:00", 400)
        got = [km for _key, km in fuelstats.kilometres(conn, 1, "month", 3, date(2026, 12, 20))]
        assert got == [0, 400, 100]


def test_the_demo_cars_fill_every_charging_channel(api):  # noqa: F811
    import demo_data

    from carassistant import connectors

    with db.tx() as conn:
        vid = demo_data.create(conn, electric=True)
        have = {r[0] for r in conn.execute("SELECT key FROM live WHERE vehicle_id = ?", (vid,))}
    wanted = {key for _api, (key, _a, _b) in {**connectors.NUMBERS, **connectors.TEXTS}.items() if key.startswith("charge_")}
    assert wanted - have == set()
    assert status.parse_flags("{}") == {}
