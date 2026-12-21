"""Tankerkönig knows Germany only: a car abroad still gets the stations of the map."""

import pytest
from tests.test_web import allow_online, create_vehicle, slug

from carassistant import db, stations


@pytest.mark.parametrize(
    ("position", "asked"),
    [
        ("52.3507,14.5610", ["osm"]),  # Słubice, Poland: not asked at all
        ("48.8566,2.3522", ["tankerkoenig", "osm"]),  # Paris: nothing there, so the map
    ],
)
def test_abroad_the_map_lists_the_stations(client, monkeypatch, position, asked):
    vid = create_vehicle(client)
    allow_online()  # (the search loads from the internet: only with the permission)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO live(vehicle_id, key, value, updated) VALUES (?, 'position', ?, '2026-12-12T00:00:00+00:00')", (vid, position)
        )
    called = []

    def nearby(lat, lon, radius, fuel, source, sort):
        called.append(source)
        return [], source

    monkeypatch.setattr(stations, "nearby", nearby)
    monkeypatch.setattr(stations, "default_source", lambda country="": "tankerkoenig")
    monkeypatch.setattr(stations, "key_gap", lambda country, electric=False: None)
    client.get(f"/v/{slug(vid)}/fuel?go=1")
    assert called == asked
