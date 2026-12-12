"""A distance typed with a thousands mark (85.100 km) is 85,100 km, not 85."""

import pytest
from tests.test_web import create_vehicle, slug

from carassistant.entities import parse_distance


@pytest.mark.parametrize(
    ("typed", "km"),
    [("85100", 85100), ("85.100", 85100), ("85,100", 85100), ("85 100", 85100), ("1.234.567", 1234567), ("12,5", 12.5), ("900", 900)],
)
def test_a_thousands_mark_is_no_decimal(typed, km):
    assert parse_distance(typed, "f.odometer") == km


def test_every_entry_keeps_the_whole_distance(client):
    from carassistant import db

    vid = create_vehicle(client)
    client.post(f"/v/{vid}/odometer/quick", data={"odometer": "50.200"})
    client.post(f"/v/{vid}/odometer", data={"odometer_km": "50.300"})
    client.post(f"/v/{vid}/e/fuel", data={"date": "2026-12-10", "amount": "40", "odometer_km": "50.400"})
    with db.tx() as conn:
        seen = [r[0] for r in conn.execute("SELECT odometer_km FROM odometer WHERE vehicle_id = ?", (vid,))]
        fuel = conn.execute("SELECT odometer_km FROM fuel").fetchone()[0]
    assert {50200, 50300} <= set(seen) and fuel == 50400


def test_a_new_entry_shows_the_odometer_of_now(client, monkeypatch):
    from carassistant import summary

    vid = create_vehicle(client)  # 50,000 km, typed by hand: only shown
    page = client.get(f"/v/{slug(vid)}/e/fuel").text
    assert 'name="odometer_km" value="" placeholder="50,000"' in page
    monkeypatch.setattr(summary, "odometer_from_car", lambda conn, vehicle_id: True)
    for kind in ("fuel", "service"):
        assert 'name="odometer_km" value="50,000"' in client.get(f"/v/{slug(vid)}/e/{kind}").text, kind
