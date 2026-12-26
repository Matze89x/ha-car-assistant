"""The suggestions of the map search while somebody types: own place names, visited places of the recorded trips and towns of the list that comes with the
app. Nothing of it asks an online service."""

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def car(env, monkeypatch):
    from carassistant import db, places, web

    def boom(*a, **k):
        raise AssertionError("nothing may be asked online while somebody types")

    monkeypatch.setattr(places.requests, "get", boom)
    with db.tx() as conn:
        conn.execute("INSERT INTO vehicles (name, slug, fuel_type) VALUES ('Test', 'test', 'petrol')")
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
    client = TestClient(web.app, base_url="http://testserver", headers={"Origin": "http://testserver"})
    return client, vid


def _map_on():
    from carassistant import db
    from carassistant import status as vs

    with db.tx() as conn:
        db.set_setting(conn, vs.MAP_SETTING, "1")


def _trip(vid, date, start, end, streets=("", ""), points=((52.50, 13.40), (48.14, 11.58))):
    from carassistant import db

    with db.tx() as conn:
        tid = conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_place, end_place, start_street, end_street, category, source, distance_km) "
            "VALUES(?,?,?,?,?,?, 'private', 'track', 5)",
            (vid, date, start, end, streets[0] or None, streets[1] or None),
        ).lastrowid
        for seq, (lat, lon) in enumerate(points or ()):
            conn.execute("INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,NULL)", (tid, seq, lat, lon))
    return tid


def test_the_towns_of_the_app_begin_with_the_typed_text():
    from carassistant import citydb

    near_berlin = citydb.search("berl", (52.5, 13.4), "en")
    assert near_berlin[0]["name"] == "Berlin" and near_berlin[0]["km"] < 10 and near_berlin[0]["key"].startswith("berl")
    assert len(near_berlin) <= 5
    # accents and case do not matter, and the German name is found and shown in German
    for typed in ("MUNCH", "münch"):
        assert any(t["name"] == "München" for t in citydb.search(typed, (48.1, 11.6), "de"))
        assert any(t["name"] == "Munich" for t in citydb.search(typed, (48.1, 11.6), "en"))
    assert citydb.search("b") == [] and citydb.search("   ") == [] and citydb.search("zzzzqqq") == []
    names = [(t["lat"], t["lon"]) for t in citydb.search("san ", (40.4, -3.7), "en", limit=20)]
    assert len(names) == len(set(names)) == 20  # one row per place
    assert citydb.fold("  Saint-Étienne ") == "saint etienne" and citydb.fold("Łódź") == "lodz" and citydb.fold("Straße") == "strasse"


def test_nothing_is_suggested_while_the_map_is_off(car):
    client, vid = car
    assert client.get(f"/v/{vid}/map/suggest?q=berl").status_code == 404
    assert client.get(f"/v/{vid}/map/places.json").status_code == 404
    _map_on()
    assert client.get("/v/999/map/suggest?q=berl").status_code == 404


def test_towns_with_their_distance_and_nothing_goes_online(car):
    client, vid = car
    _map_on()
    res = client.get(f"/v/{vid}/map/suggest?q=Potsd&lat=52.5&lon=13.4")
    assert res.status_code == 200 and res.headers["Cache-Control"] == "no-store"
    town = res.json()["towns"][0]
    assert town["name"] == "Potsdam" and town["distance"].endswith(" km") and set(town) == {"name", "key", "lat", "lon", "distance"}
    assert client.get(f"/v/{vid}/map/suggest?q=Potsd").json()["towns"][0]["distance"] == ""  # no spot to measure from
    assert client.get(f"/v/{vid}/map/suggest?q=Potsd&lat=999&lon=13").json()["towns"][0]["distance"] == ""
    assert client.get(f"/v/{vid}/map/suggest?q=p").json()["towns"] == []


def test_own_names_and_the_places_of_recorded_trips(car):
    from carassistant import aliases, db

    client, vid = car
    _map_on()
    _trip(vid, "2026-11-01", "Northtown", "Southtown", ("Oak Road 1", "Mill Lane"), ((50.0, 8.0), (50.1, 8.1)))
    _trip(vid, "2026-11-03", "Southtown", "Northtown", ("Mill Lane", "Oak Road 1"), ((50.11, 8.11), (50.01, 8.01)))
    _trip(vid, "2026-11-04", "50.20000, 8.20000", "Eastburg")  # coordinates are no name to type
    _trip(vid, "2026-11-05", "Typed by hand", "Nowhere", points=None)  # no route: nobody knows where that is
    with db.tx() as conn:
        aliases.save(conn, vid, 50.0, 8.0, "Home", 25)
        conn.execute("INSERT INTO vehicles (name, slug, fuel_type) VALUES ('Other', 'other', 'petrol')")
        other = conn.execute("SELECT id FROM vehicles WHERE slug = 'other'").fetchone()["id"]
    res = client.get(f"/v/{vid}/map/places.json")
    assert res.status_code == 200 and res.headers["Cache-Control"] == "no-store"
    got = res.json()
    assert got["own"] == [{"name": "Home", "lat": 50.0, "lon": 8.0}]
    seen = {(p["name"], p["address"]): (p["lat"], p["lon"]) for p in got["visited"]}
    assert seen[("Oak Road 1", "Northtown")] == (50.01, 8.01)  # where it was the last time
    assert seen[("Mill Lane", "Southtown")] == (50.11, 8.11)
    assert ("Northtown", "") in seen and ("Southtown", "") in seen and ("Eastburg", "") in seen
    assert not any("50.2" in name or name in ("Typed by hand", "Nowhere") for name, _ in seen)
    assert [p["name"] for p in got["visited"]].index("Eastburg") > [p["name"] for p in got["visited"]].index("Northtown")  # most used first
    assert client.get(f"/v/{other}/map/places.json").json() == {"own": [], "visited": []}  # each car has its own


def test_with_the_trip_log_off_no_visited_place_leaves_the_car(car, monkeypatch):
    from carassistant import aliases, db, modules

    client, vid = car
    _map_on()
    _trip(vid, "2026-11-01", "Northtown", "Southtown")
    with db.tx() as conn:
        aliases.save(conn, vid, 50.0, 8.0, "Home", 25)
    monkeypatch.setattr(modules, "is_enabled", lambda conn, key, vehicle_id=None: key != "trips")
    got = client.get(f"/v/{vid}/map/places.json").json()
    assert got["visited"] == [] and [p["name"] for p in got["own"]] == ["Home"]


def test_the_field_is_a_combobox_with_its_list(car):
    client, vid = car
    _map_on()
    page = client.get(f"/v/{vid}/map").text
    assert 'role="combobox"' in page and 'aria-controls="map-sug-list"' in page and 'aria-expanded="false"' in page
    assert 'id="map-sug-list" role="listbox"' in page and 'data-suggest="/v/test/map/suggest"' in page
    assert 'data-places="/v/test/map/places.json"' in page
