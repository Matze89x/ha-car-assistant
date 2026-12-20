"""A recorded trip says WHICH plugin delivered its points and in which version (``vehicle_track.src`` -> ``trips.via``): after an update of a plugin
a person can see which version recorded a drive. The version is the one installed (what an *Update* changes) - or the one the plugin says it runs
(the header ``X-Plugin-Version``)."""

import json
import re
from datetime import UTC, datetime, timedelta

from tests.test_web import create_vehicle

from carassistant import addons, connectors, db, trips

HDR = lambda token, **more: {"Authorization": f"Bearer {token}", **more}  # noqa: E731


def _plugin(vid, addon_id="example-car", name="Example car", version="8.0"):
    """A plugin without a service on a car, with its token; returns (install, token)."""
    manifest = {"id": addon_id, "kind": "plugin", "name": name, "version": version, "settings": []}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        return pk, addons.new_token(conn, vid, addons.get(conn, vid, pk))


def _drive(client, vid, token, hours_ago, headers=None, n=10):
    """Post a drive of ``n`` points (30 s apart, about 200 m each) that began ``hours_ago`` hours ago."""
    start = datetime.now(UTC) - timedelta(hours=hours_ago)
    points = [
        {"ts": (start + timedelta(seconds=i * 30)).isoformat(), "lat": 52.5 + i * 0.002, "lon": 13.4, "speed_kmh": 50} for i in range(n)
    ]
    r = client.post(f"/api/v1/vehicles/{vid}/track", headers=HDR(token, **(headers or {})), json={"points": points})
    assert r.status_code == 200, r.text


def _finish(vid):
    """Twenty quiet minutes later every drive is over: it becomes a trip."""
    with db.tx() as conn:
        trips.from_track(conn, vid, datetime.now(UTC) + timedelta(minutes=30))


def _vias(vid):
    with db.tx() as conn:
        return [r["via"] for r in conn.execute("SELECT via FROM trips WHERE vehicle_id = ? ORDER BY id", (vid,))]


def test_a_trip_names_the_plugin_and_the_installed_version(client):
    vid = create_vehicle(client)
    _, token = _plugin(vid, name="Example car", version="8.0")
    _drive(client, vid, token, hours_ago=3)
    _finish(vid)
    assert _vias(vid) == ["Example car 8.0"]


def test_the_version_the_plugin_says_it_runs_wins(client):
    vid = create_vehicle(client)
    _, token = _plugin(vid, version="1")
    _drive(client, vid, token, hours_ago=3, headers={"X-Plugin-Version": "8.1-beta2"})
    _finish(vid)
    assert _vias(vid) == ["Example car 8.1-beta2"]


def test_a_header_that_is_not_a_version_is_ignored_and_costs_no_drive(client):
    vid = create_vehicle(client)
    _, token = _plugin(vid, version="3")
    for hours, bad in ((5, "x" * 60), (4, "<script>alert(1)</script>"), (3, "8.1 evil")):
        _drive(client, vid, token, hours_ago=hours, headers={"X-Plugin-Version": bad})
    _finish(vid)
    assert _vias(vid) == ["Example car 3"] * 3  # the installed version, every time


def test_an_update_during_a_drive_shows_both_versions_in_the_order_they_came(client):
    vid = create_vehicle(client)
    _, token = _plugin(vid, version="1")
    start = datetime.now(UTC) - timedelta(minutes=5)  # a drive that is still going: it is no trip before it is over

    def post(first, last, version):
        points = [{"ts": (start + timedelta(seconds=i * 30)).isoformat(), "lat": 52.5 + i * 0.002, "lon": 13.4} for i in range(first, last)]
        assert (
            client.post(
                f"/api/v1/vehicles/{vid}/track", headers=HDR(token, **{"X-Plugin-Version": version}), json={"points": points}
            ).status_code
            == 200
        )

    post(0, 5, "8.0")
    post(5, 10, "8.1")
    _finish(vid)
    assert _vias(vid) == ["Example car 8.0 → Example car 8.1"]


def test_a_token_that_belongs_to_no_package_is_known_by_its_own_name(client):
    vid = create_vehicle(client)
    r = client.post("/integrations/api/tokens", data={"name": "my-script", "vehicle_id": str(vid)})
    token = re.search(r"ca_[A-Za-z0-9_-]{20,}", r.text).group(0)
    _drive(client, vid, token, hours_ago=3, headers={"X-Plugin-Version": "2.4"})
    _drive(client, vid, token, hours_ago=1)  # no header: just the name
    _finish(vid)
    assert _vias(vid) == ["my-script 2.4", "my-script"]


def test_points_and_trips_from_before_say_nothing_and_the_page_shows_the_old_text(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, category, source, distance_km) VALUES(?, '2026-11-01', '08:00', '08:30', 'private', 'track', 12)",
            (vid,),
        )
    page = client.get(f"/v/{vid}/trips")
    assert page.status_code == 200
    assert "Recorded by a plugin from the position of the car" in page.text


def test_the_trip_page_names_the_plugin_and_never_runs_what_the_name_holds(client):
    vid = create_vehicle(client)
    _, token = _plugin(vid, name="<b>Evil</b> & co", version="9")
    _drive(client, vid, token, hours_ago=3)
    _finish(vid)
    page = client.get(f"/v/{vid}/trips")
    assert page.status_code == 200
    assert "<dd>&lt;b&gt;Evil&lt;/b&gt; &amp; co</dd>" in page.text  # the name only, escaped, without the version
    assert "co 9" not in page.text
    assert "<b>Evil</b>" not in page.text


def test_the_helpers_are_careful_with_what_they_are_given():
    assert connectors.reported_version("8.1") == "8.1"
    assert connectors.reported_version("  v8.1 ") == "v8.1"
    assert (
        connectors.reported_version("") is None and connectors.reported_version(None) is None and connectors.reported_version("a b") is None
    )
    assert connectors.reported_version("x" * 41) is None
    assert connectors.source_text("Example", "8.1") == "Example 8.1"
    assert connectors.source_text("Example", None) == "Example"
    assert connectors.source_text("", "8.1") is None
    assert len(connectors.source_text("n" * 200, "8.1") or "") <= connectors.SRC_MAX
    assert connectors.deliverer_of_manifest('{"name": "Example", "version": "2"}') == "Example 2"
    assert connectors.deliverer_of_manifest("not json") is None and connectors.deliverer_of_manifest(None) is None
    assert connectors.deliverer_of_manifest({"id": "example"}, "3") == "example 3"  # no name: the id


def test_the_documented_rules_of_a_drive_hold(client):
    """docs/api.md, "How a drive becomes a trip": what a plugin is told is what the app does."""
    vid = create_vehicle(client)
    _, token = _plugin(vid)
    # a time without a zone counts as UTC
    assert connectors._iso("2026-11-15T08:00:00") == "2026-11-15T08:00:00+00:00"
    assert connectors._iso("2026-11-15T09:00:00+01:00") == "2026-11-15T08:00:00+00:00"

    # a drive that is still going is no trip - until the ignition is reported off after its last point: then it is one AT ONCE
    start = datetime.now(UTC) - timedelta(minutes=5)
    points = [{"ts": (start + timedelta(seconds=i * 30)).isoformat(), "lat": 52.5 + i * 0.002, "lon": 13.4} for i in range(10)]
    assert client.post(f"/api/v1/vehicles/{vid}/track", headers=HDR(token), json={"points": points}).status_code == 200
    assert _vias(vid) == []
    assert client.post(f"/api/v1/vehicles/{vid}/data", headers=HDR(token), json={"ignition": False}).status_code == 200
    assert _vias(vid) == ["Example car 8.0"]

    # a drive collected offline and sent in two requests is TWO trips (the first request leaves it older than ten minutes)
    with db.tx() as conn:
        conn.execute("DELETE FROM trips")
        conn.execute("DELETE FROM vehicle_track")
    old = datetime.now(UTC) - timedelta(hours=3)
    first = [{"ts": (old + timedelta(seconds=i * 30)).isoformat(), "lat": 52.5 + i * 0.002, "lon": 13.4} for i in range(5)]
    second = [{"ts": (old + timedelta(seconds=i * 30)).isoformat(), "lat": 52.5 + i * 0.002, "lon": 13.4} for i in range(5, 10)]
    client.post(f"/api/v1/vehicles/{vid}/track", headers=HDR(token), json={"points": first})
    client.post(f"/api/v1/vehicles/{vid}/track", headers=HDR(token), json={"points": second})
    assert len(_vias(vid)) == 2
    # ... and the same drive in ONE request is one trip
    with db.tx() as conn:
        conn.execute("DELETE FROM trips")
        conn.execute("DELETE FROM vehicle_track")
    client.post(f"/api/v1/vehicles/{vid}/track", headers=HDR(token), json={"points": first + second})
    assert len(_vias(vid)) == 1

    # less than 0.3 km, or a single point: left out
    with db.tx() as conn:
        conn.execute("DELETE FROM trips")
        conn.execute("DELETE FROM vehicle_track")
    short = [{"ts": (old + timedelta(seconds=i * 30)).isoformat(), "lat": 52.5 + i * 0.0001, "lon": 13.4} for i in range(4)]  # ~33 m
    client.post(f"/api/v1/vehicles/{vid}/track", headers=HDR(token), json={"points": short})
    client.post(
        f"/api/v1/vehicles/{vid}/track",
        headers=HDR(token),
        json={"points": [{"ts": (old + timedelta(hours=1)).isoformat(), "lat": 52.6, "lon": 13.4}]},
    )
    assert _vias(vid) == []


def test_an_ignition_that_flickers_cuts_one_drive_into_several_trips(client):
    """docs/api.md, "The ignition", and the mistakes table of docs/plugin-ai.md: every ``false`` after a point ends the drive at once. A sender that works the
    ignition out from the engine (a start-stop engine stops at a red light) turns ONE drive into several trips - so the docs tell it to report the key."""
    vid = create_vehicle(client)
    _, token = _plugin(vid)
    start = datetime.now(UTC) - timedelta(minutes=8)

    def leg(first, count):
        return [
            {"ts": (start + timedelta(seconds=(first + i) * 20)).isoformat(), "lat": 52.5 + (first + i) * 0.002, "lon": 13.4}
            for i in range(count)
        ]

    def post(path, body):
        assert client.post(f"/api/v1/vehicles/{vid}/{path}", headers=HDR(token), json=body).status_code == 200

    post("track", {"points": leg(0, 10)})
    assert _vias(vid) == []  # the drive is still going
    post("data", {"ignition": False})  # a red light: the engine stopped - and the drive is over
    assert len(_vias(vid)) == 1
    post("data", {"ignition": True})
    post("track", {"points": leg(10, 10)})  # the same journey goes on
    post("data", {"ignition": False})
    assert len(_vias(vid)) == 2  # ... and is a second trip


def test_the_trip_page_names_the_plugin_without_its_version():
    from carassistant import trips

    assert trips.via_names("Example car 8.0") == "Example car"
    assert trips.via_names("Example car 8.0 → Example car 8.1") == "Example car"  # updated during the drive: one name
    assert trips.via_names("Example car 119") == "Example car"
    assert trips.via_names("my-script 2.4") == "my-script" and trips.via_names("my-script") == "my-script"
    assert trips.via_names("Plugin A 1.0 → Plugin B 2.0") == "Plugin A → Plugin B"
    assert trips.via_names(None) == "" and trips.via_names("") == ""
