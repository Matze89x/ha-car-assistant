"""Weiteres -> Vehicles: a car that is deleted, archived or brought back there leaves the person ON that list (they go on with the next car) - not on Home.
Anywhere else (the settings of the car itself) Home stays the place to land, and a ``back`` that is no known place is ignored."""

from tests.test_web import create_vehicle, slug

ORIGIN = {"Origin": "http://testserver"}


def _where(response) -> str:
    assert response.status_code == 303, response.text
    return response.headers["location"]


def test_deleting_a_car_on_the_vehicle_list_stays_on_the_list(client):
    first, second = create_vehicle(client, "First Car"), create_vehicle(client, "Second Car")
    page = client.get("/vehicles").text
    assert page.count('name="back" value="vehicles"') >= 2, "every delete button of the list says where to come back to"
    where = _where(client.post(f"/v/{slug(first)}/delete", data={"back": "vehicles"}, headers=ORIGIN, follow_redirects=False))
    assert where.startswith("/vehicles") and "m=deleted" in where, where
    assert "First Car" not in client.get("/vehicles").text and "Second Car" in client.get("/vehicles").text
    assert second


def test_archiving_and_bringing_a_car_back_stays_on_the_list(client):
    vid = create_vehicle(client, "Archive Me")
    create_vehicle(client, "Other Car")  # (the last active car would make the page the full one anyway)
    where = _where(client.post(f"/v/{slug(vid)}/archive", data={"back": "vehicles"}, headers=ORIGIN, follow_redirects=False))
    assert where.startswith("/vehicles") and "m=saved" in where, where
    where = _where(client.post(f"/v/{slug(vid)}/archive", data={"back": "vehicles"}, headers=ORIGIN, follow_redirects=False))
    assert where.startswith("/vehicles"), where


def test_anywhere_else_a_deleted_car_sends_the_person_home(client):
    vid = create_vehicle(client, "Gone Car")
    where = _where(client.post(f"/v/{slug(vid)}/delete", headers=ORIGIN, follow_redirects=False))
    assert where.startswith("/?") or where == "/", where  # (the car whose own page it was is gone: Home)


def test_a_back_that_is_no_known_place_is_ignored(client):
    vid = create_vehicle(client, "Evil Car")
    where = _where(client.post(f"/v/{slug(vid)}/delete", data={"back": "https://evil.example/"}, headers=ORIGIN, follow_redirects=False))
    assert "evil.example" not in where and not where.startswith("/vehicles"), where
