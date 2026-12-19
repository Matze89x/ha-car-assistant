"""Home works out nothing for a function that is switched off. ``vehicle.html`` leaves out the tile of such a function, so the figures of the tile are never
read (``web.vehicle_overview``): a car that does not use a function pays nothing for it. For everything that is on the page stays what it was."""

import pytest
from tests.test_wallbox_card import electric
from tests.test_web import create_vehicle
from tests.test_web import slug as slug_of

from carassistant import db, fuelstats, modules, summary, wallbox, web

# What the tiles of each function read on Home: the functions that must not run while the function is off.
TILES = {
    "fuel": [(fuelstats, "overall"), (fuelstats, "price_series"), (web, "_last_fill_up")],
    "trips": [(web, "_last_trip"), (web, "_week_km")],
    "service": [(web, "_recent_service"), (summary, "workshop_outlook")],
    "appointments": [(summary, "appointment_outlook")],
}


def spy(monkeypatch, owner, name):
    """``owner.name`` still does what it did; the list it returns says how often it was called."""
    calls: list[str] = []
    real = getattr(owner, name)

    def wrapper(*args, **kwargs):
        calls.append(name)
        return real(*args, **kwargs)

    monkeypatch.setattr(owner, name, wrapper)
    return calls


@pytest.mark.parametrize("key", sorted(TILES))
def test_home_reads_nothing_for_a_function_that_is_switched_off(client, monkeypatch, key):
    vid = create_vehicle(client, "Quiet Car")
    slug = slug_of(vid)
    calls = {f"{owner.__name__}.{name}": spy(monkeypatch, owner, name) for owner, name in TILES[key]}
    assert client.get(f"/v/{slug}").status_code == 200
    assert all(calls.values()), calls  # the control: while the function is on, the tiles are worked out
    for made in calls.values():
        made.clear()
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, key, False)
    assert client.get(f"/v/{slug}").status_code == 200
    assert {name: made for name, made in calls.items() if made} == {}, "worked out for a tile that is not drawn"


def test_home_works_out_no_wallbox_tile_while_the_fuel_function_is_off(client, monkeypatch):
    vid, slug = electric(client, "Plug Car")
    made = spy(monkeypatch, wallbox, "page")
    assert client.get(f"/v/{slug}").status_code == 200
    assert made  # the control: a charging car that shows the tile asks the wallbox
    made.clear()
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "fuel", False)
    assert client.get(f"/v/{slug}").status_code == 200
    assert not made


def test_a_function_that_is_on_shows_what_home_worked_out_for_it(client):
    """The figures are the same as before: the tiles of a car with entries in every function show them, and a function that is off takes its tile away."""
    vid = create_vehicle(client, "Busy Car")
    slug = slug_of(vid)
    client.post(
        f"/v/{slug}/fuel",
        data={"date": "2026-11-01", "amount": "40", "price_total": "60", "odometer_km": "42000", "full_tank": "1"},
    )
    client.post(
        f"/v/{slug}/fuel",
        data={"date": "2026-11-20", "amount": "30", "price_total": "45", "odometer_km": "42500", "full_tank": "1"},
    )
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, start_km, end_km, distance_km, category, source) VALUES(?,?,?,?,?,?,?,?,?)",
            (vid, "2026-11-25", "08:00", "08:40", 42500, 42520, 20, "private", "manual"),
        )
        conn.execute("INSERT INTO appointments(vehicle_id, title, due_date, done) VALUES(?, 'Inspection', '2027-01-15', 0)", (vid,))
    page = client.get(f"/v/{slug}").text
    for tile in ("fuel", "fuel_avg", "trips", "appointments"):
        assert f'data-k="{tile}"' in page, tile
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "fuel", False)
        modules.set_vehicle_enabled(conn, vid, "trips", False)
    page = client.get(f"/v/{slug}").text
    for tile in ("fuel", "fuel_avg", "trips"):
        assert f'data-k="{tile}"' not in page, tile
    assert 'data-k="appointments"' in page  # what is still on stays
