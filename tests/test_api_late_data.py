"""Resending after a gap (feature ``batch-history``): ``history`` entries with their own times, a duplicate ``seq``, time order, the 24 hour limit, the clock clamp, no doubled track points
or events, field claims for every entry, the last ``seq`` surviving a restart, and old clients unchanged."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from tests.test_claims import _plugin
from tests.test_web import create_vehicle

from carassistant import claims, config, db


@pytest.fixture()
def car(env):
    from carassistant import web

    client = TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)
    vid = create_vehicle(client)
    pk, token = _plugin(vid, "late-plugin", "Late")
    return client, vid, {"Authorization": f"Bearer {token}"}, pk


def _ago(**kw) -> str:
    return (datetime.now(UTC) - timedelta(**kw)).isoformat(timespec="seconds")


def _batch(client, vid, h, body, **kw):
    return client.post(f"/api/v1/vehicles/{vid}/batch", headers=h, json=body, **kw)


def _signal(client, vid, h, name):
    return client.get(f"/api/v1/vehicles/{vid}/signals", headers=h).json()["signals"].get(name)


def _live(vid):
    with db.tx() as conn:
        return {
            r["key"]: (r["value"], r["updated"]) for r in conn.execute("SELECT key, value, updated FROM live WHERE vehicle_id = ?", (vid,))
        }


def test_it_is_listed_in_features(car):
    client, _vid, h, _pk = car
    assert "batch-history" in client.get("/api/v1", headers=h).json()["features"]
    assert "history-3d" in client.get("/api/v1", headers=h).json()["features"]


def test_history_values_are_stored_with_their_measured_time(car):
    client, vid, h, _pk = car
    t1 = _ago(hours=2)
    r = _batch(client, vid, h, {"history": [[t1, "kombi.odo_km", 100], [t1, "fuel_level_pct", 55]]})
    assert r.status_code == 200 and r.json()["parts"] == {"history": 200} and r.json()["ignored_old"] == 0
    assert _signal(client, vid, h, "kombi.odo_km") == {"value": "100", "updated": t1}
    assert _live(vid)["fuel_level"] == ("55", t1)


def test_an_old_resent_value_never_overwrites_a_newer_one(car):
    client, vid, h, _pk = car
    new, old = _ago(minutes=5), _ago(hours=3)
    _batch(client, vid, h, {"history": [[new, "kombi.v", 2], [new, "fuel_level_pct", 70]]})
    _batch(client, vid, h, {"history": [[old, "kombi.v", 1], [old, "fuel_level_pct", 20]]})
    assert _signal(client, vid, h, "kombi.v") == {"value": "2", "updated": new}
    assert _live(vid)["fuel_level"] == ("70", new)
    # ... and a live value (arrival time) of today is not overwritten by a resent one either
    _batch(client, vid, h, {"signals": {"kombi.live": 9}})
    _batch(client, vid, h, {"history": [[old, "kombi.live", 1]]})
    assert _signal(client, vid, h, "kombi.live")["value"] == "9"


def test_the_newest_measured_time_wins_whatever_the_order_in_the_list(car):
    client, vid, h, _pk = car
    t1, t2, t3 = _ago(hours=3), _ago(hours=2), _ago(hours=1)
    _batch(client, vid, h, {"history": [[t3, "kombi.v", 3], [t1, "kombi.v", 1], [t2, "kombi.v", 2]]})
    assert _signal(client, vid, h, "kombi.v") == {"value": "3", "updated": t3}
    # a later batch with older entries only fills nothing
    _batch(client, vid, h, {"history": [[t2, "kombi.v", 22]]})
    assert _signal(client, vid, h, "kombi.v")["value"] == "3"


def test_a_duplicate_seq_stores_nothing_and_says_so(car):
    client, vid, h, _pk = car
    t = _ago(hours=1)
    first = _batch(client, vid, h, {"seq": 5, "history": [[t, "kombi.a", 1]], "track": [[t, 48.1, 11.5, 30]]})
    assert first.json()["ok"] is True and "duplicate" not in first.json()
    again = _batch(client, vid, h, {"seq": 5, "signals": {"kombi.b": 2}, "data": {"battery_pct": 33}})
    assert again.status_code == 200 and again.json() == {"ok": True, "seq": 5, "duplicate": True, "parts": {}}
    assert again.headers["x-control"] == "interval_s=120; debug=0"
    assert _signal(client, vid, h, "kombi.b") is None and "battery_pct" not in _live(vid)
    older = _batch(client, vid, h, {"seq": 4, "signals": {"kombi.b": 2}})
    assert older.json()["duplicate"] is True and _signal(client, vid, h, "kombi.b") is None
    assert _batch(client, vid, h, {"seq": 6, "signals": {"kombi.b": 2}}).json().get("duplicate") is None
    assert _signal(client, vid, h, "kombi.b")["value"] == "2"
    # a duplicate is answered with a body even when the caller asked for the smallest answer
    mini = _batch(client, vid, {**h, "Prefer": "return=minimal"}, {"seq": 6, "signals": {"kombi.c": 1}})
    assert mini.status_code == 200 and mini.json()["duplicate"] is True


def test_without_a_seq_there_is_no_duplicate_check_and_seq_counts_per_car_and_plugin(car):
    client, vid, h, _pk = car
    for _ in range(2):
        assert "duplicate" not in _batch(client, vid, h, {"signals": {"kombi.a": 1}}).json()
    _batch(client, vid, h, {"seq": 9, "signals": {"kombi.a": 1}})
    _pk2, token2 = _plugin(vid, "other-plugin", "Other")
    assert "duplicate" not in _batch(client, vid, {"Authorization": f"Bearer {token2}"}, {"seq": 9, "signals": {"kombi.a": 2}}).json()


def test_the_last_seq_survives_a_restart(car):
    from carassistant import web

    client, vid, h, _pk = car
    _batch(client, vid, h, {"seq": 77, "signals": {"kombi.a": 1}})
    config.forget_settings()  # (what a restart forgets: everything that lived in memory)
    fresh = TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)
    assert _batch(fresh, vid, h, {"seq": 77, "signals": {"kombi.a": 2}}).json()["duplicate"] is True
    assert _signal(fresh, vid, h, "kombi.a")["value"] == "1"
    assert "duplicate" not in _batch(fresh, vid, h, {"seq": 78, "signals": {"kombi.a": 3}}).json()


def test_entries_arriving_out_of_order_are_put_in_time_order(car):
    client, vid, h, _pk = car
    t1, t2, t3 = _ago(hours=3), _ago(hours=2), _ago(hours=1)
    _batch(client, vid, h, {"track": [[t3, 48.3, 11.5, 3], [t1, 48.1, 11.5, 1], [t2, 48.2, 11.5, 2]]})
    pts = client.get(f"/api/v1/vehicles/{vid}/track", headers=h).json()["points"]
    assert [p["ts"] for p in pts] == [t1, t2, t3]
    # a later batch with an older point: the position of the car stays the newest one
    _batch(client, vid, h, {"track": [[_ago(hours=5), 10.0, 10.0]]})
    assert _live(vid)["position"][0] == "48.300000,11.500000"


def test_entries_older_than_3_days_are_ignored_and_counted(car):
    client, vid, h, _pk = car
    r = _batch(
        client,
        vid,
        h,
        {
            "history": [
                [_ago(days=3, hours=1), "kombi.old", 1],
                [_ago(days=4), "fuel_level_pct", 9],
                [_ago(days=2, hours=23), "kombi.ok", 2],
            ]
        },
    )
    body = r.json()
    assert body["ignored_old"] == 2 and body["history"]["entries"] == 1
    assert _signal(client, vid, h, "kombi.old") is None and "fuel_level" not in _live(vid)
    assert _signal(client, vid, h, "kombi.ok")["value"] == "2"
    assert r.headers["x-ignored-old"] == "2"


def test_a_time_beyond_five_minutes_ahead_is_taken_as_now(car):
    client, vid, h, _pk = car
    far = (datetime.now(UTC) + timedelta(hours=2)).isoformat(timespec="seconds")
    near = (datetime.now(UTC) + timedelta(minutes=2)).isoformat(timespec="seconds")
    before = datetime.now(UTC)
    r = _batch(client, vid, h, {"history": [[far, "kombi.far", 1], [near, "kombi.near", 2]]})
    assert r.json()["history"]["clamped"] == 1
    for name in ("kombi.far", "kombi.near"):
        stamp = datetime.fromisoformat(_signal(client, vid, h, name)["updated"])
        assert before - timedelta(seconds=2) <= stamp <= datetime.now(UTC) + timedelta(seconds=2)


def test_a_resend_does_not_double_track_points_or_events(car):
    client, vid, h, _pk = car
    t = _ago(hours=1)
    body = {"events": [{"type": "speed_sign", "ts": t, "value": 50}], "track": [[t, 48.1, 11.5, 30], [_ago(minutes=59), 48.2, 11.6]]}
    _batch(client, vid, h, body)
    _batch(client, vid, h, body)
    _batch(client, vid, h, {"track": [[t, 48.1, 11.5, 30]]})
    assert len(client.get(f"/api/v1/vehicles/{vid}/events", headers=h).json()["events"]) == 1
    assert len(client.get(f"/api/v1/vehicles/{vid}/track", headers=h).json()["points"]) == 2
    # another place or another kind at the same second is another entry
    _batch(client, vid, h, {"events": [{"type": "speed_sign", "ts": t, "value": 30, "lat": 1, "lon": 2}, {"type": "other", "ts": t}]})
    assert len(client.get(f"/api/v1/vehicles/{vid}/events", headers=h).json()["events"]) == 3


def test_the_single_endpoints_keep_storing_what_they_are_given(car):
    client, vid, h, _pk = car
    pts = {"points": [{"ts": _ago(hours=1), "lat": 48.1, "lon": 11.5}]}
    client.post(f"/api/v1/vehicles/{vid}/track", headers=h, json=pts)
    client.post(f"/api/v1/vehicles/{vid}/track", headers=h, json=pts)
    assert len(client.get(f"/api/v1/vehicles/{vid}/track", headers=h).json()["points"]) == 2  # (as before: only the batch dedupes)


def test_the_field_claims_of_other_plugins_apply_to_every_entry(car):
    client, vid, h, _pk = car
    other, _t = _plugin(vid, "owner-plugin", "Owner")
    with db.tx() as conn:
        claims.register(conn, vid, other, ["fuel_level_pct"])
    t = _ago(hours=1)
    r = _batch(client, vid, h, {"history": [[t, "fuel_level_pct", 11], [t, "range_km", 222]]})
    assert r.json()["parts"]["history"] == 200
    live = _live(vid)
    assert "fuel_level" not in live and live["range_km"] == ("222", t)


def test_a_bad_entry_is_refused_without_blocking_the_good_ones(car):
    client, vid, h, _pk = car
    t = _ago(hours=1)
    r = _batch(client, vid, h, {"history": [[t, "fuel_level_pct", 999], [t, "kombi.ok", 1], [t, "BAD NAME", 1], [t, "kombi.nul", None]]})
    assert r.json()["history"]["rejected"] == 3 and _signal(client, vid, h, "kombi.ok")["value"] == "1"
    for bad in ("x", [["no time", "kombi.a", 1]], [[t, "kombi.a"]], [[t, 5, 1]], [[t] * 4]):
        r = _batch(client, vid, h, {"history": bad})
        assert r.json()["parts"]["history"] == 422 and r.json()["errors"]["history"]["error"] == "invalid_value"
    assert _batch(client, vid, h, {"history": [[t, "kombi.a", 1]] * 501}).json()["parts"]["history"] == 422


def test_old_clients_are_unchanged(car):
    client, vid, h, _pk = car
    r = _batch(client, vid, h, {"seq": 1, "data": {"battery_pct": 40}, "signals": {"kombi.odo": 5}, "track": [[None, 48.1, 11.5]]})
    assert r.json() == {"ok": True, "seq": 1, "parts": {"data": 200, "signals": 200, "track": 200}}
    assert "x-ignored-old" not in r.headers
    assert _batch(client, vid, {**h, "Prefer": "return=minimal"}, {"seq": 2, "data": {"battery_pct": 41}}).status_code == 204
    assert _signal(client, vid, h, "kombi.odo")["value"] == "5"
    assert client.post(f"/api/v1/vehicles/{vid}/signals", headers=h, json={"signals": {"kombi.x": 1}}).json()["stored"] == 1


def test_each_source_of_one_token_counts_its_seq_on_its_own(car):
    client, vid, h, _pk = car
    assert _batch(client, vid, h, {"seq": 900, "source": "car", "signals": {"kombi.a": 1}}).json().get("duplicate") is None
    # the other sender counts from a smaller number: not a duplicate, its data is taken
    assert _batch(client, vid, h, {"seq": 40, "source": "plugin", "signals": {"kombi.b": 2}}).json().get("duplicate") is None
    assert _signal(client, vid, h, "kombi.b")["value"] == "2"
    # each count is still checked inside its own source
    assert _batch(client, vid, h, {"seq": 900, "source": "car", "signals": {"kombi.a": 9}}).json()["duplicate"] is True
    assert _batch(client, vid, h, {"seq": 40, "source": "plugin", "signals": {"kombi.b": 9}}).json()["duplicate"] is True
    # without a source it is the old count per car and token, separate from both
    assert _batch(client, vid, h, {"seq": 1, "signals": {"kombi.c": 3}}).json().get("duplicate") is None


def test_a_source_must_be_a_short_plain_word(car):
    client, vid, h, _pk = car
    for bad in ("Car", "a b", "x" * 17, 5, ["car"]):
        r = _batch(client, vid, h, {"seq": 1, "source": bad, "signals": {"kombi.a": 1}})
        assert r.status_code == 422 and r.json()["error"] == "invalid_value"


def _drive(h, client, vid, start_min_ago: int, minutes: int):
    """A drive of ``minutes`` minutes, a point a minute, about 1 km apart, sent as one request."""
    base = datetime.now(UTC) - timedelta(minutes=start_min_ago)
    pts = [[(base + timedelta(minutes=i)).isoformat(timespec="seconds"), 48.0 + i * 0.009, 11.5, 50] for i in range(minutes)]
    return pts


def test_the_early_minutes_of_a_drive_that_come_days_later_move_its_start_back(car):
    client, vid, h, _pk = car
    pts = _drive(h, client, vid, 2 * 24 * 60 + 60, 30)  # two days ago, 30 minutes
    late, rest = pts[:4], pts[4:]
    _batch(client, vid, h, {"track": rest})  # the connection came 4 minutes late: the drive starts at the 5th point
    with db.tx() as conn:
        t0 = conn.execute("SELECT * FROM trips WHERE vehicle_id = ?", (vid,)).fetchall()
    assert len(t0) == 1
    km0, start0 = t0[0]["distance_km"], t0[0]["start_time"]
    _batch(client, vid, h, {"seq": 1, "track": late})  # what the car collected while it was offline arrives
    with db.tx() as conn:
        trips = conn.execute("SELECT * FROM trips WHERE vehicle_id = ?", (vid,)).fetchall()
        first = conn.execute("SELECT ts FROM trip_points WHERE trip_id = ? ORDER BY seq LIMIT 1", (trips[0]["id"],)).fetchone()
        seqs = [r["seq"] for r in conn.execute("SELECT seq FROM trip_points WHERE trip_id = ? ORDER BY seq", (trips[0]["id"],))]
    assert len(trips) == 1  # (still ONE drive)
    assert trips[0]["distance_km"] > km0 + 2.0
    assert first["ts"] == late[0][0] and seqs == list(range(len(seqs)))
    assert trips[0]["start_time"] != start0


def test_a_delivery_for_another_car_is_refused_before_its_body_is_read(car):
    """The deliveries run on a worker thread, but the order stays: the token is checked first (403), only then the body (413 too large, 400 not JSON)."""
    client, vid, h, _pk = car
    other = vid + 50
    huge = b'{"x": "' + b"a" * 150_000 + b'"}'  # (more than one POST data may be: 100 kB)
    for path in ("data", "batch"):
        assert client.post(f"/api/v1/vehicles/{other}/{path}", headers=h, content=huge).status_code == 403
        assert client.post(f"/api/v1/vehicles/{other}/{path}", headers=h, content=b"{").status_code == 403
        if path == "data":  # (a batch is allowed a bigger body than a plain delivery; for the right car it is the body that is refused)
            assert client.post(f"/api/v1/vehicles/{vid}/{path}", headers=h, content=huge).status_code == 413
        assert client.post(f"/api/v1/vehicles/{vid}/{path}", headers=h, content=b"{").status_code == 400
    assert client.put(f"/api/v1/vehicles/{other}/plugin-settings", headers=h, content=huge).status_code == 403


def test_the_same_batch_sent_at_once_is_stored_once(car):
    """Retries that overlap (a plugin that did not see the answer) must not be stored twice: the deliveries are written one after the other."""
    from concurrent.futures import ThreadPoolExecutor

    client, vid, h, _pk = car
    t = _ago(minutes=10)
    body = {"seq": 9, "history": [[t, "kombi.once", 1]], "track": [[t, 48.1, 11.5, 30]]}
    with ThreadPoolExecutor(6) as pool:
        answers = [f.result().json() for f in [pool.submit(_batch, client, vid, h, body) for _ in range(6)]]
    assert sum(1 for a in answers if a.get("duplicate") is None) == 1 and sum(1 for a in answers if a.get("duplicate")) == 5
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 1
