"""Short trips of a DIESEL car (shorttrips.py): what the last 30 days of trips say, only for a diesel, as a tile on Home, a block in the trip analysis and a
message; always a hint, never a diagnosis."""

from datetime import UTC, date, datetime, timedelta

from carassistant import db, i18n, notify, shorttrips, widgets

TODAY = date(2026, 12, 7)


def _day(back: int, today: date = TODAY) -> str:
    return (today - timedelta(days=back)).isoformat()


def _trip(conn, vid, back, km, start="08:00", end=None, minutes=None, today: date = TODAY):
    if minutes is not None:
        h, m = divmod(8 * 60 + minutes, 60)
        end = f"{h:02d}:{m:02d}"
    conn.execute(
        "INSERT INTO trips(vehicle_id, date, start_time, end_time, category, source, distance_km) VALUES(?,?,?,?,?,?,?)",
        (vid, _day(back, today), start if end or minutes else None, end, "private", "manual", km),
    )


def _diesel(conn, name="Diesel Car"):
    return conn.execute("INSERT INTO vehicles(name, fuel_type, energy_locked) VALUES(?, 'diesel', 1)", (name,)).lastrowid


def _petrol(conn):
    return conn.execute("INSERT INTO vehicles(name, fuel_type, energy_locked) VALUES('Petrol Car', 'petrol', 1)").lastrowid


def test_only_short_trips_and_no_long_drive_is_the_red_word(conn):
    vid = _diesel(conn)
    for back in range(1, 8):
        _trip(conn, vid, back, 4, minutes=9)
    r = shorttrips.report(conn, vid, TODAY)
    assert r["ready"] and r["n"] == 7 and r["short"] == 7 and r["share"] == 100 and r["streak"] == 7
    assert r["last_warm"] is None and r["since_warm"] is None and r["tone"] == "overdue"


def test_a_long_drive_now_and_then_keeps_it_calm(conn):
    vid = _diesel(conn)
    for back in range(2, 8):
        _trip(conn, vid, back, 4, minutes=9)
    _trip(conn, vid, 1, 45, minutes=50)  # yesterday: 54 km/h for fifty minutes
    r = shorttrips.report(conn, vid, TODAY)
    assert r["short"] == 6 and r["streak"] == 0 and r["last_warm"] == _day(1) and r["since_warm"] == 1 and r["tone"] == "ok"


def test_the_hint_gets_clearer_with_the_days_since_the_last_long_drive(conn):
    vid = _diesel(conn)
    _trip(conn, vid, 10, 40, minutes=45)  # a long drive ten days ago
    for back in (1, 2, 3, 4):
        _trip(conn, vid, back, 5, minutes=10)
    for back in (5, 6):
        _trip(conn, vid, back, 30, minutes=40)  # two medium ones: 45 km/h, long enough - but they are the long drives of the last days
    r = shorttrips.report(conn, vid, TODAY)
    assert r["last_warm"] == _day(5) and r["tone"] == "ok"  # the last one was five days ago
    conn.execute("DELETE FROM trips WHERE vehicle_id = ? AND date IN (?, ?)", (vid, _day(5), _day(6)))
    for back in (5, 6, 7):
        _trip(conn, vid, back, 5, minutes=10)
    r = shorttrips.report(conn, vid, TODAY)
    assert r["since_warm"] == 10 and r["share"] == 88 and r["tone"] == "soon"  # more than a week, many short ones
    for back in (16, 17, 18):
        _trip(conn, vid, back, 5, minutes=10)
    conn.execute("UPDATE trips SET date = ? WHERE vehicle_id = ? AND date = ? AND distance_km = 40", (_day(20), vid, _day(10)))
    assert shorttrips.report(conn, vid, TODAY)["tone"] == "overdue"  # two weeks and more without a long drive


def test_a_jam_with_the_engine_running_is_no_long_drive_and_a_trip_without_times_counts_by_its_length(conn):
    vid = _diesel(conn)
    _trip(conn, vid, 1, 8, minutes=40)  # forty minutes, 12 km/h: short (under ten km) and no long drive
    _trip(conn, vid, 2, 30, minutes=None)  # no times: thirty kilometres count as a long drive
    _trip(conn, vid, 3, 4, minutes=None)  # no times: four kilometres are short
    _trip(conn, vid, 4, 18, minutes=12)  # fast but twelve minutes: short
    _trip(conn, vid, 5, 20, minutes=30)  # 40 km/h for half an hour: a long drive
    r = shorttrips.report(conn, vid, TODAY)
    assert r["n"] == 5 and r["short"] == 3 and r["streak"] == 1 and r["last_warm"] == _day(2)


def test_too_few_trips_say_nothing_and_the_window_is_thirty_days(conn):
    vid = _diesel(conn)
    for back in (1, 2, 3, 4):
        _trip(conn, vid, back, 3, minutes=8)
    _trip(conn, vid, 45, 3, minutes=8)  # outside the thirty days
    r = shorttrips.report(conn, vid, TODAY)
    assert not r["ready"] and r["n"] == 4 and r["tone"] == "" and r["need"] == 5


def test_a_petrol_car_has_no_short_trips_to_watch(conn):
    vid = _petrol(conn)
    for back in range(1, 9):
        _trip(conn, vid, back, 3, minutes=8)
    assert shorttrips.report(conn, vid, TODAY) is None
    assert "shorttrips" not in [w.key for w in widgets.registry(conn, vid)]
    assert "shorttrips" in [w.key for w in widgets.registry(conn, _diesel(conn))]
    vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
    assert "short_trips" not in notify.offered_events(conn, vehicle)


def _car(client, name, fuel):
    client.post("/vehicles", data={"fuel2_type": "", "name": name, "fuel_type": fuel})
    with db.tx() as conn:
        row = conn.execute("SELECT id, slug FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()
    return row["id"], row["slug"]


def test_a_diesel_gets_the_tile_on_home_the_block_in_the_analysis_and_one_message_a_week(client):
    vid, slug = _car(client, "Short Diesel", "diesel")
    petrol, petrol_slug = _car(client, "Short Petrol", "petrol")
    with db.tx() as conn:
        for back in range(0, 8):
            _trip(conn, vid, back, 4, minutes=9, today=date.today())
            _trip(conn, petrol, back, 4, minutes=9, today=date.today())
    home = client.get(f"/v/{slug}").text
    assert "Time for a long drive" in home and "8 of 8 trips were short" in home and "100 % short" in home and "Short trips" in home
    assert "Time for a long drive" not in client.get(f"/v/{petrol_slug}").text
    analysis = client.get(f"/v/{slug}/trips?tab=analysis").text
    assert "Time for a long drive" in analysis and "a hint, not a diagnosis" in analysis and "Short in a row" in analysis
    assert "How it is counted" in analysis and "none in 30 days" in analysis  # how it counts is folded; no long drive at all
    assert "Short in a row" not in client.get(f"/v/{petrol_slug}/trips?tab=analysis").text
    with db.tx() as conn:
        vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        assert "short_trips" in notify.offered_events(conn, vehicle) and "short_trips" in notify.EVENTS
        lines, keys, pages = notify._lines_for(conn, vehicle, {"short_trips"}, datetime.now(UTC), "u1", i18n.translator("en"))
        assert len(lines) == 1 and "longer drive" in lines[0] and "damage" not in lines[0].lower() and len(keys) == 1
        assert pages == {"/trips"}
        assert notify._lines_for(conn, vehicle, {"maint_due"}, datetime.now(UTC), "u1", i18n.translator("en"))[0] == []


def test_many_short_trips_are_never_called_a_good_mix_because_of_one_long_drive_lately(conn):
    vid = _diesel(conn)
    for back in range(1, 13):
        _trip(conn, vid, back, 4, minutes=9, today=TODAY)
    _trip(conn, vid, 0, 40, minutes=40, today=TODAY)
    r = shorttrips.report(conn, vid, TODAY)
    assert r["tone"] == "ok" and r["share"] > 80 and r["head"] == "warm" and r["bar"] == "soon"
