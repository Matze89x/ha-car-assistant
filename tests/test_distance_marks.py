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


def test_a_reading_that_lost_its_figures_is_marked(client):
    vid = create_vehicle(client)  # 50,000 km
    client.post(f"/v/{vid}/e/fuel", data={"date": "2026-12-10", "amount": "40", "odometer_km": "50"})
    client.post(f"/v/{vid}/e/service", data={"date": "2026-12-10", "title": "Oil", "odometer_km": "50400"})
    page = client.get(f"/v/{slug(vid)}/e/fuel").text
    assert page.count("km-cut") == 1
    assert "km-cut" not in client.get(f"/v/{slug(vid)}/e/service").text
