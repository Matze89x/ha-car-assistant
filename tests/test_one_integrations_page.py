"""A car has ONE page for its integrations (the functions it shows, the plugins, the sources). The old page *Integrations & modules* - one switch for ALL cars, and the
settings of the integrations that the System tab shows as well - is gone: its address leads to the page of a car, what it had switched off for all cars is switched
off in every car, and the way back from a function that is off leads to the page of THAT car."""

import re

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import db, modules


def test_the_old_address_leads_to_the_page_of_a_car(client):
    assert client.get("/integrations").headers["location"] == "/vehicles"  # no car yet
    one, two = create_vehicle(client, "Alpha"), create_vehicle(client, "Beta")
    assert client.get("/integrations").headers["location"] == f"/v/{slug(one)}/integrations"  # the first car (by name)
    client.cookies.set("ca_last", slug(two))
    assert client.get("/integrations").headers["location"] == f"/v/{slug(two)}/integrations"  # the one opened last
    assert client.get(client.get("/integrations").headers["location"]).status_code == 200


def test_the_switch_routes_of_the_old_page_are_gone(client):
    vid = create_vehicle(client)
    assert client.post("/integrations/module/trips", data={"enabled": "0"}).status_code in (404, 405)
    assert client.post("/integrations/module-group/service", data={"enabled": "0"}).status_code in (404, 405)
    with db.tx() as conn:
        assert not modules.vehicle_off(conn, vid)  # nothing was switched


def test_what_was_off_for_all_cars_is_off_in_every_car_and_the_old_list_is_gone(client):
    one, two = create_vehicle(client, "Alpha"), create_vehicle(client, "Beta")
    with db.tx() as conn:
        db.set_setting(conn, modules.SETTING, "tires,service,tasks,parts,mods")  # 0.6.1: switched off for all cars (a group: the Workshop)
        db.set_setting(conn, f"modules.off.{two}", "map,tires")  # and one car hid more of its own
        modules.fold_system_level(conn)
        assert db.get_setting(conn, modules.SETTING) is None  # the old list is removed
        assert {"tires", "service", "tasks", "parts", "mods"} <= modules.vehicle_off(conn, one)  # the group went whole into every car
        assert {"tires", "service", "map"} <= modules.vehicle_off(conn, two) and "trips" not in modules.vehicle_off(conn, two)
        before = {vid: modules.vehicle_off(conn, vid) for vid in (one, two)}
        modules.fold_system_level(conn)  # safe to run again
        assert {vid: modules.vehicle_off(conn, vid) for vid in (one, two)} == before
    assert (
        client.get(f"/v/{one}/e/tires").status_code == 404 and client.get(f"/v/{one}/e/trips").status_code == 200
    )  # what a person sees is as it was


def test_the_next_start_folds_the_old_list(env):
    """The migration step runs when the app starts (db.migrate), so an update - or a restored old backup - brings the list into the cars."""
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type, slug) VALUES('Old', 'petrol', 'old')").lastrowid
        db.set_setting(conn, modules.SETTING, "docs,manual")
    db.migrate()
    with db.tx() as conn:
        assert {"files", "manual"} <= modules.vehicle_off(conn, vid) and db.get_setting(conn, modules.SETTING) is None


def test_a_function_is_on_somewhere_while_one_car_has_it(client):
    one, two = create_vehicle(client, "Alpha"), create_vehicle(client, "Beta")
    with db.tx() as conn:
        assert modules.on_for_some_car(conn, "appointments")
        modules.set_vehicle_enabled(conn, one, "appointments", False)
        assert modules.on_for_some_car(conn, "appointments")
        modules.set_vehicle_enabled(conn, two, "appointments", False)
        assert not modules.on_for_some_car(conn, "appointments")


def test_the_way_back_from_a_function_that_is_off_leads_to_the_page_of_that_car(client):
    one, two = create_vehicle(client, "Alpha"), create_vehicle(client, "Beta")
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, two, "tires", False)
    page = client.get(f"/v/{slug(two)}/e/tires")
    assert page.status_code == 404
    card = re.search(r'<section class="card empty">.*?</section>', page.text, re.S).group(0)
    assert (
        f'href="/v/{slug(two)}/integrations"' in card and f"/v/{slug(one)}/" not in card
    )  # the button of the message: the integrations of THAT car


def test_no_page_links_to_the_old_address(client):
    vid = create_vehicle(client)
    for path in (
        "/",
        "/vehicles",
        f"/v/{slug(vid)}",
        f"/v/{slug(vid)}/more",
        f"/v/{slug(vid)}/integrations",
        "/settings/system",
        "/settings/car",
        "/about",
    ):
        text = client.get(path).text
        assert 'href="/integrations"' not in text, path


@pytest.mark.parametrize("key", ["integrations.title", "integrations.intro", "integrations.modules", "addon.system_off"])
def test_the_texts_of_the_old_page_are_gone(key):
    from carassistant import i18n

    assert key not in i18n.EN and all(key not in catalog for catalog in i18n.CATALOGS.values())
