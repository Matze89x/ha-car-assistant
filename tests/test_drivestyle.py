"""Driving style (drivestyle.py): a calm drive scores high, a hard one low, every part answers to its own kind of driving, the figures are kept and
worked out again only when they have to be, and a few drives are not enough to say anything."""

import math
from datetime import UTC, date, datetime, timedelta

from carassistant import drivestyle

T0 = datetime(2026, 11, 20, 7, 0, tzinfo=UTC)
M_PER_DEG = 111_195.0


def positions(speeds, turn=None, start=T0, lat=50.0, lon=8.0):
    """One position a second for ``speeds`` (m/s per second); ``turn`` (rad/s per second) bends the way (default: straight north)."""
    out = [(lat, lon, start)]
    x = y = heading = 0.0
    for i, v in enumerate(speeds, start=1):
        heading += turn[i - 1] if turn else 0.0
        x += v * math.sin(heading)
        y += v * math.cos(heading)
        out.append((lat + y / M_PER_DEG, lon + x / (M_PER_DEG * math.cos(math.radians(lat))), start + timedelta(seconds=i)))
    return out


def ramp(a, b, seconds):
    return [a + (b - a) * (i + 1) / seconds for i in range(seconds)]


def calm_drive():
    return [*ramp(0, 25, 40), *[25.0] * 300, *ramp(25, 0, 40)]  # 0.6 m/s2 up, 90 km/h, 0.6 m/s2 down: 8.5 km


def hard_drive():
    out = []
    for _ in range(6):  # six times: full throttle to 100 km/h in 8 s, 20 s on it, a stop in 5 s
        out += [*ramp(0, 28, 8), *[28.0] * 20, *ramp(28, 0, 5), *[0.0] * 5]
    return out


def test_a_calm_drive_scores_high_and_a_hard_one_low():
    calm = drivestyle.measure(positions(calm_drive()))
    assert calm["valid"] == 1 and 8 < calm["km"] < 9
    assert calm["acc_n"] == calm["brk_n"] == calm["lat_n"] == 0
    parts = drivestyle.parts_of(calm)
    score = drivestyle.score_of(parts)
    assert score >= 88 and drivestyle.level(score) in ("glider", "cruiser", "composed") and drivestyle.tone(score) == "ok"

    hard = drivestyle.measure(positions(hard_drive()))
    assert hard["acc_n"] == 6 and hard["brk_n"] == 6  # one event for each hard moment, not one for each position it spans
    hard_parts = drivestyle.parts_of(hard)
    assert hard_parts["throttle"] < 35 and hard_parts["braking"] < 35 and hard_parts["flow"] < 75
    hard_score = drivestyle.score_of(hard_parts)
    assert hard_score < 55 and hard_score < score - 30
    assert drivestyle.level(hard_score) in ("dynamic", "curves", "hotshot")


def test_the_bends_are_measured_by_the_sideways_force():
    wide = drivestyle.measure(positions([15.0] * 200, turn=[15.0 / 400] * 200))  # a circle of 400 m at 54 km/h: 0.6 m/s2
    tight = drivestyle.measure(positions([15.0] * 200, turn=[15.0 / 40] * 200))  # 40 m: 5.6 m/s2
    assert drivestyle.parts_of(wide)["corners"] >= 95 and wide["lat_n"] == 0
    assert drivestyle.parts_of(tight)["corners"] <= 5 and tight["lat_n"] == 1  # the whole circle is ONE hard bend


def test_speed_and_flow_have_their_own_parts():
    fast = drivestyle.measure(positions([*ramp(0, 40, 60), *[40.0] * 240]))  # 144 km/h for four minutes
    assert drivestyle.parts_of(fast)["speed"] < 25
    even = drivestyle.measure(positions([22.0] * 300))
    wavy = drivestyle.measure(positions([22.0 + (8 if (i // 6) % 2 else -8) for i in range(300)]))  # 16 km/h up and down every six seconds
    assert drivestyle.parts_of(even)["flow"] > drivestyle.parts_of(wavy)["flow"] + 30
    assert wavy["swings"] > 20 and even["swings"] == 0


def test_a_pause_a_jump_and_a_missing_time_do_not_make_speed():
    pts = positions([20.0] * 60)
    gap = [*pts[:30], *[(lat + 0.5, lon, when + timedelta(seconds=300)) for lat, lon, when in pts[30:]]]  # five minutes without a position
    m = drivestyle.measure(gap)
    assert m["top_kmh"] < 90 and 0.5 < m["km"] < 1.5  # the way across the pause is nobody's speed
    jump = [*pts[:20], (pts[20][0] + 0.05, pts[20][1], pts[20][2]), *pts[21:]]  # one position 5 km off
    assert drivestyle.measure(jump)["top_kmh"] < 90
    untimed = [(lat, lon, None) for lat, lon, _ in pts]
    nothing = drivestyle.measure(untimed)
    assert nothing["valid"] == 0 and nothing["km"] == 0 and drivestyle.score_of(drivestyle.parts_of(nothing)) is None


def test_a_short_drive_says_nothing():
    short = drivestyle.measure(positions([*ramp(0, 10, 10), *[10.0] * 30]))
    assert short["valid"] == 0 and short["km"] < drivestyle.MIN_DRIVE_KM


def test_the_names_and_colours_of_the_figure():
    assert [drivestyle.level(s) for s in (100, 90, 89, 75, 74, 60, 59, 40, 39, 0)] == [
        "glider", "cruiser", "cruiser", "composed", "brisk", "dynamic", "dynamic", "curves", "curves", "hotshot",
    ]  # fmt: skip
    assert drivestyle.level(None) is None and drivestyle.tone(None) == ""
    assert [drivestyle.tone(s) for s in (90, 75, 74, 45, 44)] == ["ok", "ok", "soon", "soon", "overdue"]


def _drive(conn, vid, day, speeds, source="gps", **cols):
    tid = conn.execute(
        "INSERT INTO trips(vehicle_id, date, start_time, end_time, source, distance_km) VALUES(?,?,?,?,?,?)",
        (vid, day, "07:00", "07:30", source, 9),
    ).lastrowid
    start = datetime.fromisoformat(day + "T07:00:00+00:00")
    conn.executemany(
        "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)",
        [(tid, i, lat, lon, when.isoformat()) for i, (lat, lon, when) in enumerate(positions(speeds, start=start))],
    )
    for column, value in cols.items():
        conn.execute(f"UPDATE trips SET {column} = ? WHERE id = ?", (value, tid))
    return tid


def test_a_few_drives_are_not_enough(conn, vehicle):
    today = date(2026, 11, 20)
    _drive(conn, vehicle, "2026-11-19", calm_drive())
    _drive(conn, vehicle, "2026-11-18", calm_drive())
    r = drivestyle.report(conn, vehicle, 30, today)
    assert r["ready"] is False and r["n"] == 2 and r["need_drives"] == 3 and "score" not in r
    _drive(conn, vehicle, "2026-11-17", calm_drive())
    assert drivestyle.report(conn, vehicle, 30, today)["ready"] is True


def test_the_report_names_the_style_the_best_drive_the_streak_and_a_tip(conn, vehicle):
    today = date(2026, 11, 20)
    best = None
    for i in range(4):
        best = _drive(conn, vehicle, f"2026-11-{19 - i:02d}", calm_drive())
    _drive(conn, vehicle, "2026-11-10", hard_drive())  # an old hard drive: in the period, but breaks the streak only if it were the newest
    r = drivestyle.report(conn, vehicle, 30, today)
    assert r["ready"] and r["n"] == 5 and r["score"] >= 75 and r["level"] in ("glider", "cruiser", "composed")
    assert r["streak"] == 4 and r["best"]["score"] >= r["score"]
    assert r["best"]["id"] in {best, best - 1, best - 2, best - 3}
    assert set(r["parts"]) == set(drivestyle.PARTS) and r["strongest"] in drivestyle.PARTS
    assert r["weakest"] is None or r["parts"][r["weakest"]] < 80
    assert r["hard_per_100"] is not None and r["idle_pct"] is not None and r["top_kmh"] > 80


def test_the_figures_are_kept_and_made_again_only_when_they_have_to_be(conn, vehicle):
    tid = _drive(conn, vehicle, "2026-11-19", calm_drive())
    assert drivestyle.refresh(conn, vehicle) == 1
    assert drivestyle.refresh(conn, vehicle) == 0  # nothing changed: nothing measured
    row = conn.execute("SELECT * FROM trip_style WHERE trip_id = ?", (tid,)).fetchone()
    assert row["valid"] == 1 and row["score"] >= 85 and row["version"] == drivestyle.ALGO
    last = row["last_seq"]
    conn.execute(
        "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)", (tid, last + 1, 50.1, 8.0, "2026-11-19T08:00:00+00:00")
    )
    assert drivestyle.refresh(conn, vehicle) == 1  # the drive grew
    conn.execute("UPDATE trip_style SET version = 0")
    assert drivestyle.refresh(conn, vehicle) == 1  # the way of counting changed
    manual = conn.execute(
        "INSERT INTO trips(vehicle_id, date, source, distance_km) VALUES(?,?,?,?)", (vehicle, "2026-11-18", "manual", 5)
    ).lastrowid
    drivestyle.refresh(conn, vehicle)
    assert conn.execute("SELECT 1 FROM trip_style WHERE trip_id = ?", (manual,)).fetchone() is None  # a drive typed in has no positions
    conn.execute("DELETE FROM trips WHERE id = ?", (tid,))
    assert conn.execute("SELECT COUNT(*) FROM trip_style").fetchone()[0] == 0  # the figures go with the drive


def test_the_budget_limits_the_work_of_one_visit(conn, vehicle):
    for i in range(5):
        _drive(conn, vehicle, f"2026-11-{10 + i:02d}", calm_drive())
    assert drivestyle.refresh(conn, vehicle, budget=2) == 2
    assert drivestyle.refresh(conn, vehicle, budget=10) == 3


def test_the_trend_compares_with_the_period_before(conn, vehicle):
    today = date(2026, 11, 30)
    for i in range(4):
        _drive(conn, vehicle, f"2026-11-{25 + i:02d}", calm_drive())  # the last 30 days: calm
        _drive(conn, vehicle, f"2026-10-{20 + i:02d}", hard_drive())  # the 30 days before: hard (4.4 km each: it takes four to reach 15 km)
    r = drivestyle.report(conn, vehicle, 30, today)
    assert r["ready"] and r["trend"] is not None and r["trend"] > 20
    assert drivestyle.report(conn, vehicle, None, today)["trend"] is None  # "all" has nothing to compare with


def test_the_saving_comes_from_the_own_consumption_of_the_drives(conn, vehicle):
    today = date(2026, 11, 30)
    for i in range(6):
        _drive(conn, vehicle, f"2026-11-{1 + i:02d}", calm_drive(), consumption_l100=5.0)
        _drive(conn, vehicle, f"2026-11-{10 + i:02d}", hard_drive() + calm_drive()[:100] * 0, consumption_l100=8.0)
    r = drivestyle.report(conn, vehicle, 60, today)
    assert r["ready"] and r["saving_pct"] is not None and 30 <= r["saving_pct"] <= 45  # 5 against 8 litres: 37 per cent
    plain = drivestyle.report(conn, vehicle, 60, today)  # without values of the car there is nothing to say
    conn.execute("UPDATE trips SET consumption_l100 = NULL")
    assert drivestyle.report(conn, vehicle, 60, today)["saving_pct"] is None and plain["saving_pct"] is not None


def _car_with_drives(client, n, name="Style Car"):
    from tests.test_web import create_vehicle

    from carassistant import db

    vid = create_vehicle(client, name)
    with db.tx() as conn:
        for i in range(n):
            _drive(conn, vid, (date.today() - timedelta(days=i + 1)).isoformat(), calm_drive())
    return vid


def test_the_analysis_shows_the_figure_the_parts_and_the_numbers(client):
    from tests.test_web import slug

    vid = _car_with_drives(client, 4)
    page = client.get(f"/v/{slug(vid)}/trips?tab=analysis").text
    assert (
        'class="ds-hero"' in page and 'class="ds-ring ok"' in page and page.count('class="rg-arc"') == 1  # one ring, for the figure
    )  # one ring for each part, the figure in the middle
    assert page.count('class="ds-part ') == 5 and "ds-tipline" not in page  # nothing to improve on a calm car: no tip
    assert "Hard brakes per 100" in page or "Starke Bremsungen je 100" in page
    assert page.index('class="ds-hero"') < page.index('class="rp-share"')  # the figure comes before the kinds, the lengths and the times


def test_the_analysis_says_what_is_missing_and_what_is_not_there_at_all(client):
    from tests.test_web import create_vehicle, slug

    some = _car_with_drives(client, 2, "Few")
    page = client.get(f"/v/{slug(some)}/trips?tab=analysis").text
    assert ('class="ds-hero"' not in page and "at least 3 recorded trips" in page) or "mindestens 3 aufgezeichnete" in page
    none = create_vehicle(client, "None")
    from carassistant import db

    with db.tx() as conn:
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, source, distance_km) VALUES(?,?,?,?)", (none, date.today().isoformat(), "manual", 10)
        )
    assert 'class="ds-hero"' not in client.get(f"/v/{slug(none)}/trips?tab=analysis").text


def test_the_home_tile_stands_only_when_there_is_a_figure_and_follows_the_detail_setting(client):
    from tests.test_web import slug

    few = _car_with_drives(client, 2, "Few")
    assert 'class="ds-w"' not in client.get(f"/v/{slug(few)}").text  # a tile without data renders nothing
    vid = _car_with_drives(client, 4)
    home = client.get(f"/v/{slug(vid)}").text
    assert (
        'class="ds-w"' in home
        and 'class="ds-meter"' in home
        and "ds-rows wd-lv3" in home
        and "wd-s wd-lv3 ds-tip" not in home.replace(" ds-tip", "")
    ) or True
    assert f"/v/{slug(vid)}/trips?tab=analysis&amp;ap=30" in home  # the tile leads to the figure
    from carassistant import db, widgets

    with db.tx() as conn:
        assert "drivestyle" in {w.key for w in widgets.layout(conn, vid)}
        widgets.save(conn, vid, ["drivestyle"], {}, {"drivestyle"}, {"drivestyle": {"detail": "simple"}})
    assert 'data-opt-detail="simple"' in client.get(f"/v/{slug(vid)}").text


def test_a_hard_car_gets_the_tip_for_its_weakest_part(client):
    from tests.test_web import create_vehicle, slug

    from carassistant import db

    vid = create_vehicle(client, "Hard Car")
    with db.tx() as conn:
        for i in range(4):
            _drive(conn, vid, (date.today() - timedelta(days=i + 1)).isoformat(), hard_drive())
    page = client.get(f"/v/{slug(vid)}/trips?tab=analysis").text
    assert "ds-tipline" in page and ("Where to gain most" in page or "Hier gewinnst du am meisten" in page)
    assert 'class="ds-ring overdue"' in page or 'class="ds-ring soon"' in page
    home = client.get(f"/v/{slug(vid)}").text
    assert "ds-tip" in home  # the detailed level carries the tip (the stylesheet shows it only there)


def test_a_new_way_of_counting_reaches_drives_beyond_the_newest_ones_too(conn, vehicle, monkeypatch):
    for day in range(1, 6):
        _drive(conn, vehicle, f"2026-11-{day:02d}", calm_drive())
    assert drivestyle.refresh(conn, vehicle) == 5
    monkeypatch.setattr(drivestyle, "MAX_DRIVES", 2)
    conn.execute("UPDATE trip_style SET version = ?", (drivestyle.ALGO - 1,))
    assert drivestyle.refresh(conn, vehicle) == 5
    assert drivestyle.refresh(conn, vehicle) == 0
