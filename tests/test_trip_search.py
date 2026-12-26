"""The search of the trips finds what the card of a trip shows: own names of places, streets, the date as it is written."""

from __future__ import annotations

from tests.test_place_names import _trip
from tests.test_web import create_vehicle, slug

from carassistant import db, regional


def _found(client, vid, text: str) -> int:
    page = client.get(f"/v/{slug(vid)}/trips", params={"q": text}).text
    return page.count('class="trip-when"')


def test_the_search_finds_a_trip_by_the_own_name_of_a_place(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        home = _trip(conn, vid, 50.0, 8.0)
        _trip(conn, vid, 51.0, 9.0)
    assert _found(client, vid, "Büro") == 0
    client.post(f"/v/{vid}/trips/{home}/place", data={"end": "start", "name": "Büro"})
    assert (
        _found(client, vid, "Büro") == 1 and _found(client, vid, "büro") == 1 and _found(client, vid, "BÜ") == 1
    )  # any case, part of a word
    assert _found(client, vid, "nowhere") == 0


def test_the_search_finds_a_trip_by_its_street_and_by_the_date_as_written(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        one = _trip(conn, vid, 50.0, 8.0)
        conn.execute("UPDATE trips SET date = '2026-03-07', start_street = 'Example Lane' WHERE id = ?", (one,))
    with db.tx() as conn:
        shown = regional.fdate("2026-03-07")
    assert _found(client, vid, "example lane") == 1
    assert _found(client, vid, shown) == 1 and _found(client, vid, "2026-03-07") == 1
    assert _found(client, vid, "1999") == 0
