"""The default driver and the default category of a car (the stars in the windows of the two lists, carassistant/tripnames.py): which new drives get them, what
choosing one does to the drives that are there, and that both travel in the backups. The lists themselves: test_trip_driver.py, test_trip_category.py."""

import re
from datetime import UTC, datetime, timedelta

import pytest
from tests.test_trip_driver import TODAY, _made, _names, _new_system, _points, _say, _trip
from tests.test_trips import GPX
from tests.test_web import create_vehicle, slug

from carassistant import accounts, backup, db, fuelimport, i18n, mcp, tripimport, tripnames, trips, vehiclebackup


def _car(conn, name="Other"):
    return conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES(?, 'petrol')", (name,)).lastrowid


def _rows(conn, vid):
    return [tuple(r) for r in conn.execute("SELECT driver, category FROM trips WHERE vehicle_id = ? ORDER BY id", (vid,))]


def _lists(conn):
    tripnames.add(conn, "driver", "Driver A")
    tripnames.add(conn, "driver", "Driver B")
    tripnames.add(conn, "category", "Club")


def _chosen(conn, vid):
    return tripnames.usual(conn, vid, "driver"), tripnames.usual(conn, vid, "category")


# ------------------------------------------------------------------ choosing


def test_one_of_each_per_car_and_only_entries_of_the_lists(conn, vehicle):
    other = _car(conn)
    _lists(conn)
    assert _chosen(conn, vehicle) == ("", "")
    assert tripnames.set_usual(conn, vehicle, "driver", " driver a ") == "Driver A"  # as the list writes it
    assert tripnames.set_usual(conn, vehicle, "category", "business") == "business"
    tripnames.set_usual(conn, other, "driver", "Driver B")
    assert _chosen(conn, vehicle) == ("Driver A", "business") and _chosen(conn, other) == ("Driver B", "")
    assert tripnames.default_category(conn, vehicle) == "business"
    assert tripnames.default_category(conn, other) == tripnames.default_category(conn) == "private"
    for kind, value in (("driver", "Nobody"), ("category", "Nothing")):
        with pytest.raises(tripnames.NameRefused, match=r"tn\.gone"):
            tripnames.set_usual(conn, vehicle, kind, value)
    tripnames.set_usual(conn, vehicle, "driver", "")
    tripnames.set_usual(conn, vehicle, "category", "")
    assert _chosen(conn, vehicle) == ("", "") and tripnames.default_category(conn, vehicle) == "private"


def test_a_rename_takes_the_default_along_and_a_delete_ends_it(conn, vehicle):
    other = _car(conn)
    _lists(conn)
    for vid in (vehicle, other):
        tripnames.set_usual(conn, vid, "driver", "Driver A")
        tripnames.set_usual(conn, vid, "category", "Club")
    tripnames.rename(conn, "driver", "Driver A", "Driver C")
    tripnames.rename(conn, "category", "Club", "Society")
    assert _chosen(conn, vehicle) == _chosen(conn, other) == ("Driver C", "Society")
    tripnames.remove(conn, "driver", "driver c")
    tripnames.remove(conn, "category", "Society")
    assert _chosen(conn, vehicle) == _chosen(conn, other) == ("", "")
    tripnames.set_usual(conn, vehicle, "category", "commute")
    tripnames.rename(conn, "category", "commute", "To the office")  # a built-in keeps its key: still the default
    assert tripnames.usual(conn, vehicle, "category") == "commute"
    tripnames.remove(conn, "category", "commute")
    tripnames.add(conn, "category", "To the office")  # taken off and brought back: not the default any more
    assert tripnames.usual(conn, vehicle, "category") == ""


def test_an_account_name_that_is_the_default_of_a_car_stays_on_the_list(env):
    with db.tx() as conn:
        vid = _car(conn)
        accounts.create_user(conn, "first", "a long password 1")
        uid = accounts.create_user(conn, "alex", "a long password 2")
        tripnames.set_usual(conn, vid, "driver", "alex")
        accounts.delete_user(conn, uid, None)
        assert "alex" in _names(conn) and tripnames.usual(conn, vid, "driver") == "alex"


# ------------------------------------------------------------------ the drives there are


def test_all_of_them_overwrites_every_drive_of_this_car_only(conn, vehicle):
    other = _car(conn)
    _lists(conn)
    _trip(conn, vehicle, driver="Driver B", category="business")
    _trip(conn, vehicle)
    _trip(conn, vehicle, driver="driver a", category="commute")  # the same person, written differently
    _trip(conn, vehicle, driver="Driver A", category="private")
    _trip(conn, other, driver="Driver B", category="business")
    assert tripnames.not_theirs(conn, vehicle, "driver", "Driver A") == (3, 1)
    assert tripnames.assign_all(conn, vehicle, "driver", "Driver A") == 3
    assert [r[0] for r in _rows(conn, vehicle)] == ["Driver A"] * 4
    assert conn.execute("SELECT COUNT(*) FROM trips WHERE driver_manual = 1").fetchone()[0] == 3  # set by hand: late positions leave it
    assert tripnames.not_theirs(conn, vehicle, "category", "private") == (2, 2)
    assert tripnames.assign_all(conn, vehicle, "category", "private") == 2
    assert [r[1] for r in _rows(conn, vehicle)] == ["private"] * 4
    assert _rows(conn, other) == [("Driver B", "business")]


@pytest.mark.parametrize(("kind", "value"), [("driver", "Driver A"), ("category", "Club")])
def test_the_star_asks_first_and_writes_only_after_an_answer(client, kind, value):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _lists(conn)
        _trip(conn, vid, driver="Driver B", category="business")
        _trip(conn, vid)
    before = [("Driver B", "business"), (None, "private")]
    url = f"/v/{vid}/trip-default/{kind}"
    got = client.post(url, data={"name": value}).json()
    assert got["ask"].startswith("Also ") and "Drives affected: 2" in got["ask"] and "cannot be undone" in got["ask"]
    assert ("With another driver now: 1." in got["ask"]) is (kind == "driver")
    assert (got["yes"], got["no"]) == ("Yes, all", "New only")
    with db.tx() as conn:  # asked, nothing written
        assert tripnames.usual(conn, vid, kind) == "" and _rows(conn, vid) == before
    got = client.post(url, data={"name": value, "past": "new"}).json()
    assert got["value"] == value and got["changed"] == 0
    with db.tx() as conn:
        assert tripnames.usual(conn, vid, kind) == value and _rows(conn, vid) == before
    got = client.post(url, data={"name": value, "past": "all"}).json()
    assert got["changed"] == 2 and "Drives changed: 2" in got["message"]
    column = 0 if kind == "driver" else 1
    with db.tx() as conn:
        assert [r[column] for r in _rows(conn, vid)] == [value] * 2
        assert [r[1 - column] for r in _rows(conn, vid)] == [r[1 - column] for r in before]  # the other field stays
    assert client.post(url, data={"name": ""}).json()["value"] == ""  # taken back: no question, the drives stay
    with db.tx() as conn:
        assert tripnames.usual(conn, vid, kind) == "" and [r[column] for r in _rows(conn, vid)] == [value] * 2


def test_nothing_to_change_is_not_asked_and_wrong_calls_are_refused(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _lists(conn)
    got = client.post(f"/v/{vid}/trip-default/driver", data={"name": "Driver A"}).json()  # no drive yet
    assert got["value"] == "Driver A" and "ask" not in got
    assert client.post(f"/v/{vid}/trip-default/driver", data={"name": "Nobody"}).status_code == 400
    assert client.post(f"/v/{vid}/trip-default/colour", data={"name": "x"}).status_code == 404
    assert client.post("/v/999/trip-default/driver", data={"name": "Driver A"}).status_code == 404


def test_written_on_every_drive_it_shows_everywhere(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _lists(conn)
        _trip(conn, vid, purpose="Errand")
        _trip(conn, vid, driver="Driver B", purpose="Shop")
    client.post(f"/v/{vid}/trip-default/driver", data={"name": "Driver A", "past": "all"})
    client.post(f"/v/{vid}/trip-default/category", data={"name": "Club", "past": "all"})
    page = client.get(f"/v/{vid}/trips").text
    assert len(re.findall(r"<dd>Driver A</dd>", page)) == 2 and "<dd>Driver B</dd>" not in page
    rows = client.get(f"/v/{vid}/trips-export.csv?range=all").content.decode("utf-8-sig").splitlines()[1:]
    assert len(rows) == 2 and all("Driver A" in r and "Club" in r for r in rows)
    analysis = client.get(f"/v/{vid}/trips?tab=analysis").text
    block = analysis[analysis.index('id="ta-drivers"') : analysis.index("</section>", analysis.index('id="ta-drivers"'))]
    assert "Driver A" in block and "Driver B" not in block


# ------------------------------------------------------------------ the new drives


def test_the_form_of_a_new_drive_and_the_window_show_the_defaults(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _lists(conn)
        tripnames.set_usual(conn, vid, "driver", "Driver B")
        tripnames.set_usual(conn, vid, "category", "Club")
    page = client.get(f"/v/{vid}/trips").text
    for kind, value in (("driver", "Driver B"), ("category", "Club")):
        field = re.search(rf'<select id="tn-f-{kind}".*?</select>', page, re.S).group(0)
        assert f'<option value="{value}" selected>' in field
        window = page[page.index(f'<dialog id="tn-{kind}"') :]
        window = window[: window.index("</dialog>")]
        assert f'data-usual="{value}"' in window and window.count('aria-pressed="true"') == 1
        row = window[window.index(f'<li class="nm-row" data-value="{value}"') :]
        assert 'aria-pressed="true"' in row[: row.index("</li>")]
    gpx_form = page[page.index('name="gpx"') :]
    assert '<option value="Club" selected>' in gpx_form[: gpx_form.index("</form>")]


def test_a_recorded_drive_gets_them_and_a_reported_driver_goes_first(conn, vehicle):
    _lists(conn)
    tripnames.set_usual(conn, vehicle, "driver", "Driver A")
    tripnames.set_usual(conn, vehicle, "category", "business")
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=5)
    _points(conn, vehicle, start, 5)
    trips.from_track(conn, vehicle)
    assert _rows(conn, vehicle) == [("Driver A", "business")]
    later = start + timedelta(hours=2)
    _say(conn, vehicle, "Driver B", later - timedelta(minutes=1))
    _points(conn, vehicle, later, 5, lat=52.6)
    trips.from_track(conn, vehicle)
    assert _rows(conn, vehicle)[1] == ("Driver B", "business")


def test_late_reports_take_the_place_of_the_default_but_not_of_a_person(conn, vehicle):
    _lists(conn)
    tripnames.set_usual(conn, vehicle, "driver", "Driver A")
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=2)
    _points(conn, vehicle, start, 3)
    trips.from_track(conn, vehicle)
    assert _made(conn) == [("Driver A",)]  # nobody was reported
    _say(conn, vehicle, "Driver B", start + timedelta(minutes=3))
    _points(conn, vehicle, start + timedelta(minutes=4), 6, lat=52.52)  # the rest of the drive, delivered later
    assert _made(conn) == [("Driver B",)]
    conn.execute("UPDATE trips SET driver = 'Driver A', driver_manual = 1")  # a person says otherwise
    _points(conn, vehicle, start + timedelta(minutes=11), 3, lat=52.56)
    assert _made(conn) == [("Driver A",)]


def test_late_positions_do_not_give_an_older_drive_a_default_chosen_since(conn, vehicle):
    _lists(conn)
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=2)
    _points(conn, vehicle, start, 5)
    trips.from_track(conn, vehicle)
    tripnames.set_usual(conn, vehicle, "driver", "Driver A")  # "new drives only"
    _points(conn, vehicle, start + timedelta(minutes=6), 3, lat=52.52)
    assert _made(conn) == [(None,)]


def test_gpx_mcp_and_csv(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _lists(conn)
        tripnames.set_usual(conn, vid, "driver", "Driver A")
        tripnames.set_usual(conn, vid, "category", "Club")
        trips.import_gpx(conn, vid, GPX)
        assert _rows(conn, vid) == [("Driver A", "Club")]
        entry = {"date": TODAY, "start_km": 50000, "end_km": 50010}
        mcp.t_add_entry(conn, {"vehicle": slug(vid), "kind": "trips", "values": entry})
        mcp.t_add_entry(conn, {"vehicle": slug(vid), "kind": "trips", "values": {**entry, "driver": "", "category": "business"}})
        assert _rows(conn, vid)[1:] == [("Driver A", "Club"), (None, "business")]  # what is said counts, also "nobody"
        table = fuelimport.read(b"Date;Distance\n2026-01-05;7\n")
        read = tripimport.convert(
            table, tripimport.guess(table.columns, table.rows), {"order": "ymd", "dist": "km"}, None, tripnames.for_import(conn, vid)
        )
        assert [(r["category"], r["driver"]) for r in read.rows] == [("Club", None)]
    client.post(f"/v/{vid}/trips", data={"date": TODAY, "start_km": "51000", "end_km": "51004", "category": "private", "driver": ""})
    with db.tx() as conn:
        assert _rows(conn, vid)[-1] == (None, "private")  # typed with "nobody" chosen: stays so


def test_a_csv_word_nobody_knows_is_not_the_usual_category(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tripnames.set_usual(conn, vid, "category", "business")
        known = tripnames.for_import(conn, vid)
    assert tripimport.category_of("", known) == "business"
    assert tripimport.category_of("Freizeit und so", known) == "private"
    assert tripimport.category_of("Privat", known) == "private"


def test_late_positions_keep_a_reported_driver_who_was_renamed_since(conn, vehicle):
    tripnames.add(conn, "driver", "Driver A")
    tripnames.set_usual(conn, vehicle, "driver", "Driver A")
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=2)
    _say(conn, vehicle, "Driver A", start - timedelta(minutes=1))
    _points(conn, vehicle, start, 5)
    trips.from_track(conn, vehicle)
    tripnames.rename(conn, "driver", "Driver A", "Driver C")
    _points(conn, vehicle, start + timedelta(minutes=6), 3, lat=52.52)
    assert _made(conn) == [("Driver C",)]


# ------------------------------------------------------------------ backups and a deleted car


def test_a_vehicle_backup_brings_the_defaults_also_without_the_drives(client, monkeypatch, tmp_path):
    vid = create_vehicle(client, name="Backup Car")
    with db.tx() as conn:
        _lists(conn)
        tripnames.set_usual(conn, vid, "driver", "Driver B")
        tripnames.set_usual(conn, vid, "category", "Club")
        whole = vehiclebackup.export(conn, vid)
        bare = vehiclebackup.export(conn, vid, parts=frozenset({"settings"}))
    _new_system(monkeypatch, tmp_path)
    with db.tx() as conn:
        for data in (whole, bare):
            new = vehiclebackup.restore(conn, data)
            assert _chosen(conn, new) == ("Driver B", "Club")
            assert "Driver B" in _names(conn) and "Club" in [v for v, _ in tripnames.items(conn, "category", i18n.translator("en"))]


def test_the_system_backup_brings_the_defaults(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _lists(conn)
        tripnames.set_usual(conn, vid, "driver", "Driver A")
        tripnames.set_usual(conn, vid, "category", "Club")
    data = backup.create()
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key LIKE '%_default.%'")
    backup.restore(data)
    with db.tx() as conn:
        assert _chosen(conn, vid) == ("Driver A", "Club")


def test_a_deleted_car_takes_its_defaults_along(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _lists(conn)
        tripnames.set_usual(conn, vid, "driver", "Driver A")
        tripnames.set_usual(conn, vid, "category", "Club")
        vehiclebackup.forget_settings(conn, vid)
        assert not conn.execute("SELECT 1 FROM settings WHERE key LIKE '%_default.%'").fetchone()


def test_only_an_administrator_writes_over_the_drives_of_the_past(env, monkeypatch):
    from fastapi.testclient import TestClient

    from carassistant import web

    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    with db.tx() as conn:
        accounts.create_user(conn, "boss.login", "correct horse battery staple", admin=True)
        accounts.create_user(conn, "plain.login", "correct horse battery staple")
        conn.execute("UPDATE users SET all_cars = 'edit'")
        db.set_setting(conn, "rights.on", "1")  # (roles exist only with rights per person)
        vid = _car(conn)
        _lists(conn)
        _trip(conn, vid, driver="Driver B")
    away = TestClient(web.app, base_url="https://car.example.com", follow_redirects=False, headers={"Origin": "https://car.example.com"})
    assert away.post("/login", data={"username": "plain.login", "password": "correct horse battery staple"}).status_code == 303
    url = f"/v/{vid}/trip-default/driver"
    assert away.post(url, data={"name": "Driver A", "past": "all"}).status_code == 403
    answer = away.post(url, data={"name": "Driver A"}).json()  # not asked: the usual one for new drives only
    assert "ask" not in answer and answer["value"] == "Driver A" and answer["changed"] == 0
    with db.tx() as conn:
        assert _rows(conn, vid)[0][0] == "Driver B"
