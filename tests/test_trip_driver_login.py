"""Who is signed in is the driver of a trip typed by hand: the account of the app, or the user Home Assistant names in the panel. And the accounts are on
the list of drivers from the start."""

import re
from datetime import date

import pytest
from fastapi.testclient import TestClient
from tests.test_backup_system import _new_system
from tests.test_web import create_vehicle

from carassistant import accounts, backup, db, i18n, tripnames, tripstats, vehiclebackup

PW = "correct horse battery"
TODAY = date.today().isoformat()
PANEL = {"X-Ingress-Path": "/api/hassio_ingress/abc123"}


@pytest.fixture(autouse=True)
def _reset_locks():
    from carassistant import auth_web

    auth_web._failures.clear()
    auth_web._name_failures.clear()


@pytest.fixture()
def panel(env, monkeypatch):
    """The Home Assistant panel: the Supervisor's gateway, dev mode off."""
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 5000), follow_redirects=False)


def _as(name):
    return {**PANEL, "X-Remote-User-Display-Name": name.encode("utf-8")}


def _car(client, headers):
    r = client.post("/vehicles", data={"name": "Test car", "fuel_type": "petrol", "fuel2_type": "", "odometer": "50000"}, headers=headers)
    assert r.status_code == 303, r.text
    with db.tx() as conn:
        return conn.execute("SELECT max(id) AS id FROM vehicles").fetchone()["id"]


def _chosen(page: str) -> list[str | None]:
    """What the driver field of each trip form of a page has chosen (None: nothing is marked, the first entry - nobody - shows)."""
    fields = re.findall(r'<select[^>]*name="driver"[^>]*>(.*?)</select>', page, re.S)
    assert fields
    return [next(iter(re.findall(r'<option value="([^"]*)" selected>', f)), None) for f in fields]


def _drivers():
    with db.tx() as conn:
        return [value for value, _label in tripnames.items(conn, "driver", i18n.translator("en"))]


def test_the_user_of_the_panel_is_chosen_on_a_new_drive(panel):
    vid = _car(panel, _as("Zoë Example"))
    page = panel.get(f"/v/{vid}/trips", headers=_as("Zoë Example")).text
    assert _chosen(page) == ["Zoë Example"]
    assert _drivers() == []  # (looking at a page writes nothing)
    only_login = {**PANEL, "X-Remote-User-Name": "alex"}
    assert _chosen(panel.get(f"/v/{vid}/trips", headers=only_login).text) == ["alex"]
    assert _chosen(panel.get(f"/v/{vid}/trips", headers=PANEL).text) == [None]


def test_saved_as_yourself_puts_you_on_the_list_and_nobody_else(panel):
    vid = _car(panel, _as("Alex"))
    r = panel.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": "10", "driver": "Sam"}, headers=_as("Alex"))
    assert r.status_code == 303 and _drivers() == []
    r = panel.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": "12", "driver": "Alex"}, headers=_as("Alex"))
    assert r.status_code == 303 and _drivers() == ["Alex"]


def test_a_drive_that_is_there_keeps_its_driver(panel):
    vid = _car(panel, _as("Alex"))
    panel.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": "10", "driver": ""}, headers=_as("Alex"))
    with db.tx() as conn:
        tid = conn.execute("SELECT max(id) AS id FROM trips").fetchone()["id"]
    page = panel.get(f"/v/{vid}/trips/{tid}", headers=_as("Alex")).text
    assert _chosen(page) == [None]  # nobody is put on a drive that is there already
    assert '<option value="Alex">' in page  # ... but it can be chosen


def test_a_form_that_comes_back_keeps_what_was_chosen(panel):
    vid = _car(panel, _as("Alex"))
    r = panel.post(f"/v/{vid}/trips", data={"date": "not a date", "distance_km": "10", "driver": ""}, headers=_as("Alex"))
    assert r.status_code == 400 and _chosen(r.text)[0] is None


def test_without_the_panel_the_headers_count_for_nothing(panel):
    vid = _car(panel, PANEL)
    page = panel.get(f"/v/{vid}/trips", headers={"X-Remote-User-Display-Name": "Mallory"}).text
    assert "Mallory" not in page


def test_from_outside_it_is_the_account_and_never_a_header(panel, monkeypatch):
    vid = _car(panel, PANEL)
    r = panel.post("/account/create", data={"username": "robin", "password": PW, "password2": PW}, headers=PANEL)
    assert r.status_code == 303 and _drivers() == ["robin"]
    from carassistant import web

    outside = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers={"Origin": "https://car.example.com"})
    assert outside.post("/login", data={"username": "robin", "password": PW}).status_code == 303
    forged = {**_as("Mallory"), "X-Remote-User-Name": "mallory"}
    page = outside.get(f"/v/{vid}/trips", headers=forged).text
    assert _chosen(page) == ["robin"] and "Mallory" not in page and "mallory" not in page


def test_every_account_is_a_driver_and_cannot_be_taken_off(env):
    with db.tx() as conn:
        accounts.create_user(conn, "alex", PW, "Alex Example")
        accounts.create_user(conn, "sam", PW)
    assert _drivers() == ["Alex Example", "sam"]
    with db.tx() as conn:
        for name in ("sam", "alex example"):
            with pytest.raises(tripnames.NameRefused, match=r"tn\.fixed"):
                tripnames.remove(conn, "driver", name)
        uid = conn.execute("SELECT id FROM users WHERE username = 'alex'").fetchone()["id"]
        accounts.change_username(conn, uid, PW, "alex2")  # (they are called by the display name: nothing new)
    assert _drivers() == ["Alex Example", "sam"]


def test_the_accounts_that_were_there_before_come_on_the_list_once(env):
    with db.tx() as conn:
        for name, shown in (("alex", "Alex"), ("alex.work", "alex"), ("sam", None), ("oz", "Özlem")):
            conn.execute("INSERT INTO users(username, display_name, is_admin, created_at) VALUES(?,?,0,?)", (name, shown, TODAY))
        conn.execute("INSERT INTO trip_names(kind, name) VALUES('driver', 'özlem')")  # (SQL would not see that these are one name)
        db.set_setting(conn, "migr.account_drivers", None)
    db.migrate()
    assert _drivers() == ["Alex", "sam", "özlem"]
    with db.tx() as conn:  # a list of an older version, where a user could be taken off: back once
        conn.execute("DELETE FROM trip_names WHERE name = 'sam'")
        db.set_setting(conn, tripnames.ALIAS_KEY, '{"sam": ""}')
        db.set_setting(conn, "migr.account_drivers_stay", None)
    db.migrate()
    assert _drivers() == ["Alex", "sam", "özlem"]


def test_drivers_alone_do_not_count_as_a_used_log_book(env):
    """A car backup brings its renamed categories only into a log book nobody has used; the names of the accounts do not use it."""
    with db.tx() as conn:
        accounts.create_user(conn, "alex", PW)
        assert tripnames.untouched(conn)
        tripnames.add(conn, "category", "Club")
        assert not tripnames.untouched(conn)


def test_a_name_renamed_or_deleted_on_the_list_is_that_for_whoever_signs_in_with_it(panel):
    vid = _car(panel, _as("Alex"))
    me = _as("Alex")
    panel.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": "10", "driver": "Alex"}, headers=me)

    def window(**data):
        r = panel.post("/trip-names/driver", data=data, headers=me)
        assert r.status_code == 200, r.text

    window(action="rename", old="Alex", name="Papa")
    assert _chosen(panel.get(f"/v/{vid}/trips", headers=me).text) == ["Papa"]
    window(action="delete", name="Papa")
    page = panel.get(f"/v/{vid}/trips", headers=me).text
    assert _chosen(page) == [None]
    panel.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": "11", "driver": ""}, headers=me)
    assert _drivers() == []
    window(action="add", name="Alex")
    assert _chosen(panel.get(f"/v/{vid}/trips", headers=me).text)[0] == "Alex"


def test_the_backup_of_a_car_holds_no_account_name_that_its_trips_do_not_carry(env, client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        accounts.create_user(conn, "secret.login", PW)
        accounts.create_user(conn, "kim", PW, "Kim")
        tripnames.add(conn, "driver", "Neighbour")
        assert tripnames.stored(conn, vid)["driver"] == ["Neighbour"]
    client.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": "10", "driver": "Kim"})
    with db.tx() as conn:
        assert tripnames.stored(conn, vid)["driver"] == ["Kim", "Neighbour"]
    with db.tx() as conn:
        assert "secret.login" not in str(vehiclebackup.export(conn, vid))


def _cards(page: str) -> int:
    return page.count('class="rec trip-card"')


def test_the_log_book_narrows_to_one_driver_until_the_cross(client):
    vid = create_vehicle(client)
    assert "data-who" not in client.get(f"/v/{vid}/trips").text  # no trip with a driver: nothing to choose
    for km, driver in (("10", "Alex"), ("20", "Sam"), ("30", "")):
        client.post(f"/v/{vid}/trips", data={"date": TODAY, "start_km": "100", "end_km": str(100 + int(km)), "driver": driver})
    page = client.get(f"/v/{vid}/trips").text
    assert _cards(page) == 3 and "data-who" in page and 'aria-label="Show all drivers"' not in page
    assert re.findall(r'<option value="(\w*)"', page.split("data-who")[1].split("</select>")[0]) == ["", "Alex", "Sam"]

    page = client.get(f"/v/{vid}/trips?who=alex").text
    assert _cards(page) == 1 and 'aria-label="Show all drivers"' in page and '<option value="Alex" selected>' in page
    assert _cards(client.get(f"/v/{vid}/trips").text) == 1  # it stays, without being in the address
    assert _cards(client.get(f"/v/{vid}/trips?q=zzz").text) == 0
    analysis = client.get(f"/v/{vid}/trips?tab=analysis").text
    assert "data-who" in analysis and '<option value="Alex" selected>' in analysis and 'aria-label="Show all drivers"' in analysis

    assert _cards(client.get(f"/v/{vid}/trips?who=").text) == 3  # the cross
    assert _cards(client.get(f"/v/{vid}/trips").text) == 3
    assert _cards(client.get(f"/v/{vid}/trips?who=Nobody").text) == 3  # a name no trip carries narrows nothing


def test_the_short_trips_of_the_whole_car_are_not_shown_beside_one_driver(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET fuel_type = 'diesel', energy_locked = 1 WHERE id = ?", (vid,))
    client.post(f"/v/{vid}/trips", data={"date": TODAY, "start_km": "100", "end_km": "105", "driver": "Alex"})
    assert 'id="shorttrips"' in client.get(f"/v/{vid}/trips?tab=analysis").text
    assert 'id="shorttrips"' not in client.get(f"/v/{vid}/trips?tab=analysis&who=Alex").text
    assert 'id="shorttrips"' in client.get(f"/v/{vid}/trips?tab=analysis&who=").text  # the cross


def test_the_figures_of_the_analysis_are_those_of_the_driver(env, client):
    vid = create_vehicle(client)
    for km, driver in (("10", "Alex"), ("20", "Sam")):
        client.post(f"/v/{vid}/trips", data={"date": TODAY, "start_km": "100", "end_km": str(100 + int(km)), "driver": driver})
    with db.tx() as conn:
        assert tripnames.driven_by(conn, vid, "SAM") == ("Sam", ["Sam"])
        got = tripstats.analyse(conn, vid, "all", lambda km: km, drivers=["Sam"])
        assert got["n"] == 1 and got["km"] == 20 and [d["name"] for d in got["drivers"]] == ["Sam"]
        assert tripstats.analyse(conn, vid, "all", lambda km: km)["km"] == 30


def _selected(page: str) -> str:
    return re.search(r'<option value="([^"]*)" selected', page.split("data-who")[1].split("</select>")[0])[1]


def test_a_driver_written_in_two_ways_stays_selected(env, client):
    vid = create_vehicle(client)
    for km, driver in (("10", "alex"), ("20", "Alex")):
        client.post(f"/v/{vid}/trips", data={"date": TODAY, "start_km": "100", "end_km": str(100 + int(km)), "driver": ""})
        with db.tx() as conn:  # (as an import or a plugin writes it)
            conn.execute("UPDATE trips SET driver = ? WHERE id = (SELECT MAX(id) FROM trips)", (driver,))
    page = client.get(f"/v/{vid}/trips?who=ALEX").text
    assert _cards(page) == 2 and _selected(page) == "Alex"


def test_the_kept_driver_follows_a_rename_and_is_forgotten_when_no_trip_has_the_name(client):
    vid = create_vehicle(client)
    for km, driver in (("10", "Alex"), ("20", "Sam")):
        client.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": km, "driver": driver})
    with db.tx() as conn:
        tripnames.add(conn, "driver", "Alex")
    client.get(f"/v/{vid}/trips?who=Alex")
    assert client.post("/trip-names/driver", data={"action": "rename", "old": "Alex", "name": "Papa"}).status_code == 200
    page = client.get(f"/v/{vid}/trips").text
    assert _cards(page) == 1 and _selected(page) == "Papa"
    with db.tx() as conn:
        conn.execute("UPDATE trips SET driver = '' WHERE driver = 'Papa'")
    assert _cards(client.get(f"/v/{vid}/trips").text) == 2
    with db.tx() as conn:  # the name turns up again: it narrows nothing by itself
        conn.execute("UPDATE trips SET driver = 'Papa' WHERE COALESCE(driver, '') = ''")
    assert _cards(client.get(f"/v/{vid}/trips").text) == 2


def test_a_trip_that_is_added_is_seen_and_a_link_to_one_trip_shows_it(env, client):
    vid = create_vehicle(client)
    for km, driver in (("10", "Alex"), ("20", "Sam")):
        client.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": km, "driver": driver})
    client.get(f"/v/{vid}/trips?who=Alex")
    with db.tx() as conn:
        sam = conn.execute("SELECT id FROM trips WHERE driver = 'Sam'").fetchone()["id"]
    assert _cards(client.get(f"/v/{vid}/trips?open={sam}").text) == 2  # the link shows the trip ...
    assert _cards(client.get(f"/v/{vid}/trips").text) == 1  # ... and the choice stays
    client.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": "30", "driver": "Alex"})
    assert _cards(client.get(f"/v/{vid}/trips").text) == 2  # one of the chosen driver: the choice stays
    client.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": "40", "driver": "Sam"})
    assert _cards(client.get(f"/v/{vid}/trips").text) == 4  # one the choice would hide: it is taken back


def test_the_further_batches_of_the_list_carry_the_driver(client):
    vid = create_vehicle(client)
    for i in range(60):
        client.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": str(i + 1), "driver": "Alex"})
    page = client.get(f"/v/{vid}/trips?who=Alex").text
    assert "who=Alex&amp;page=2" in page
    client.get(f"/v/{vid}/trips?who=")
    client.get(f"/v/{vid}/trips?who=Alex&page=2")  # an older window loads more: what is kept stays
    assert 'aria-label="Show all drivers"' not in client.get(f"/v/{vid}/trips").text


def test_the_name_of_a_deleted_or_renamed_account_leaves_the_list(env, client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        boss = accounts.create_user(conn, "boss", PW, admin=True)
        kim = accounts.create_user(conn, "kim", PW)
        old = accounts.create_user(conn, "old.login", PW)
        accounts.change_username(conn, old, PW, "new.login")
        assert tripnames.stored(conn, vid)["driver"] == []
        assert "old.login" not in [r["name"] for r in conn.execute("SELECT name FROM trip_names")]
        accounts.delete_user(conn, kim, boss)
        assert "kim" not in [r["name"] for r in conn.execute("SELECT name FROM trip_names")]
    assert sorted(_drivers()) == ["boss", "new.login"]


def test_saving_the_sign_in_name_unchanged_brings_nothing_back(env):
    with db.tx() as conn:
        uid = accounts.create_user(conn, "alex", PW)
        conn.execute("DELETE FROM trip_names WHERE name = 'alex'")
        accounts.change_username(conn, uid, PW, "Alex")
    assert _drivers() == []


def test_choosing_yourself_on_an_existing_trip_puts_you_on_the_list(panel):
    vid = _car(panel, _as("Alex"))
    panel.post(f"/v/{vid}/trips", data={"date": TODAY, "distance_km": "10", "driver": ""}, headers=_as("Alex"))
    with db.tx() as conn:
        row_id = conn.execute("SELECT id FROM trips").fetchone()["id"]
    assert _drivers() == []
    r = panel.post(f"/v/{vid}/trips/{row_id}", data={"date": TODAY, "driver": "Alex"}, headers=_as("Alex"))
    assert r.status_code in (200, 303) and _drivers() == ["Alex"]


def test_the_system_backup_keeps_what_was_renamed_and_the_step_of_the_accounts(client, monkeypatch, tmp_path):
    with db.tx() as conn:
        tripnames.add(conn, "driver", "Alex")
        tripnames.rename(conn, "driver", "Alex", "Papa")
    raw = backup.create()
    _new_system(monkeypatch, tmp_path)
    backup.restore(raw)
    with db.tx() as conn:
        assert tripnames.mine(conn, "alex") == "Papa" and _drivers() == ["Papa"]
        assert db.get_setting(conn, "migr.account_drivers") == "1"
