"""The button *Start route*: ONE button, the same everywhere the app points at a place (the station rows, the position card, the map), opens the navigation app of the
person who looks - their own choice under Settings -> User, else the one of the whole app (System), else Google Maps. The personal settings are ONE window."""

from tests.test_status import seed
from tests.test_web import allow_online, create_vehicle, slug

from carassistant import accounts, db, lists, navproviders, stations, status, userprefs


def _owner():
    with db.tx() as conn:
        return accounts.admin_id(conn) or accounts.create_user(conn, "owner", "a-long-pass-123", "Owner", True)


def test_the_navigation_app_is_the_persons_own_then_the_systems_then_google(client):
    uid = _owner()
    with db.tx() as conn:
        assert navproviders.for_person(conn, uid) == "google" and navproviders.for_person(conn, None) == "google"
        navproviders.set_chosen(conn, "waze")  # the system's choice
        assert navproviders.for_person(conn, uid) == "waze" and navproviders.for_person(conn, None) == "waze"
        userprefs.put(conn, uid, "nav", "apple")  # the person's own beats it
        assert navproviders.for_person(conn, uid) == "apple" and navproviders.for_person(conn, None) == "waze"
        userprefs.put(conn, uid, "nav", "no-such-app")  # a value nobody offers is ignored
        assert navproviders.for_person(conn, uid) == "waze"
        assert navproviders.options(conn, 1, uid)[1] == "waze" and navproviders.name_of("waze") == "Waze"


def test_the_one_form_saves_the_app_and_the_list_size_per_person(client):
    uid = _owner()
    client.post("/settings/prefs", data={"nav": "waze", "page_size": "25"})
    with db.tx() as conn:
        assert userprefs.get(conn, uid, "nav") == "waze" and userprefs.get(conn, uid, "page_size") == "25"
        assert navproviders.chosen(conn) == ""  # the system's own choice is untouched
    client.post("/settings/prefs", data={"nav": ""})  # "like the system"
    with db.tx() as conn:
        assert userprefs.get(conn, uid, "nav") is None and userprefs.get(conn, uid, "page_size") == "25"  # (the other values stay)
    client.post("/settings/prefs", data={"nav": "no-such-app"})
    with db.tx() as conn:
        assert userprefs.get(conn, uid, "nav") is None


def test_without_a_login_the_app_and_the_list_size_are_one_setting_for_everyone(client):
    client.post("/settings/prefs", data={"nav": "waze", "page_size": "25"})
    with db.tx() as conn:
        assert navproviders.chosen(conn) == "waze" and db.get_setting(conn, lists.SETTING, "") == "25"
    page = client.get("/settings/user").text
    assert (
        'id="prefs"' in page and 'name="nav"' in page and 'name="page_size"' in page and 'name="start_car"' not in page
    )  # only what works for everyone


def test_the_personal_settings_are_one_window(client):
    _owner()
    create_vehicle(client, "Phone Car")
    page = client.get("/settings/user").text
    assert page.count('id="prefs"') == 1 and 'id="lists"' not in page and 'id="look"' not in page  # the three windows became one
    card = page[page.index('id="prefs"') : page.index('id="webapp"')]
    for field in ('name="start_car"', 'name="page_size"', 'name="nav"'):
        assert field in card
    assert "Route starten" not in card and "Start route with" in card and "System (Google Maps)" in card


def test_station_rows_have_the_button_and_open_the_app_of_the_person(client, monkeypatch):
    uid = _owner()
    vid = create_vehicle(client, "Pump Car")
    allow_online()  # (the search loads from the internet: only with the permission)
    found = [stations.Station("Station A", "", "Main St. 1, 12345 Town", 52.5, 13.4, 1.0, 1.8, True)]
    monkeypatch.setattr(stations, "nearby", lambda *a, **k: (found, "tankerkoenig"))
    page = client.get(f"/v/{slug(vid)}/fuel?go=1&sort=price&lat=52.5&lon=13.4").text
    assert 'class="button small route-btn"' in page and "Start route" in page
    assert (
        "google.com/maps/dir/?api=1&amp;destination=52.500000%2C13.400000" in page and "openstreetmap.org/?mlat" not in page
    )  # Google Maps until chosen
    assert '<a class="stn' not in page and '<div class="stn' in page  # the row is no link of its own: its button is the link
    with db.tx() as conn:
        userprefs.put(conn, uid, "nav", "waze")
    assert (
        "waze.com/ul?ll=52.500000,13.400000&amp;navigate=yes" in client.get(f"/v/{slug(vid)}/fuel?go=1&sort=price&lat=52.5&lon=13.4").text
    )


def test_the_map_starts_with_the_app_of_the_person(client):
    uid = _owner()
    vid = create_vehicle(client, "Map Car")
    seed(vid, position="52.5,13.4")
    with db.tx() as conn:
        db.set_setting(conn, status.MAP_SETTING, "1")  # the map is off until a person switches it on
        userprefs.put(conn, uid, "nav", "waze")
    assert 'data-first="waze"' in client.get(f"/v/{slug(vid)}/map").text


def test_the_search_place_tabs_stand_in_grey_until_one_is_chosen(client, monkeypatch):
    allow_online()  # (the search loads from the internet: only with the permission)
    vid = create_vehicle(client, "Pump Car")
    found = [stations.Station("Station A", "", "Main St. 1, 12345 Town", 52.5, 13.4, 1.0, 1.8, True)]
    monkeypatch.setattr(stations, "nearby", lambda *a, **k: (found, "tankerkoenig"))
    before = client.get(f"/v/{slug(vid)}/fuel").text
    assert '<nav class="seg-tabs idle"' in before  # nothing chosen: both tabs grey, none green
    after = client.get(f"/v/{slug(vid)}/fuel?go=1&sort=price&lat=52.5&lon=13.4").text
    assert '<nav class="seg-tabs idle"' not in after and 'class="on"' in after  # a search was made: the chosen tab is lit


def test_the_sort_of_the_fuel_search_has_a_word_next_to_every_symbol(client, monkeypatch):
    allow_online()  # (the search loads from the internet: only with the permission)
    vid = create_vehicle(client, "Pump Car")
    found = [stations.Station("Station A", "", "Main St. 1, 12345 Town", 52.5, 13.4, 1.0, 1.8, True)]
    monkeypatch.setattr(stations, "nearby", lambda *a, **k: (found, "tankerkoenig"))
    page = client.get(f"/v/{slug(vid)}/fuel?go=1&sort=price&lat=52.5&lon=13.4").text
    assert '<nav class="seg-tabs sort"' in page and "<span>Price</span>" in page and "<span>Distance</span>" in page
    assert "seg-icons" not in page  # the round switch with symbols only is not used by the app any more
