"""The driver of a trip: the list a person picks from (carassistant/tripnames.py, the window inside the field), the channel ``driver`` (a drive keeps who was
reported while it was driven), and where it shows: pages, analysis, exports, import, MCP and both kinds of backup. The list of categories: test_trip_category.py."""

import io
import re
import time
import zipfile
from datetime import UTC, date, datetime, timedelta

import pytest
from tests.test_habridge import (  # noqa: F401  (the fixtures ``home`` and ``live_home`` of the Home Assistant tests)
    _at_home,
    _missed_drive,
    _no_past,
    _past,
    _route,
    _story,
    _tick_until,
    _trips_of,
    home,
    install,
    live_home,
    save,
    settle,
    state,
    stored,
)
from tests.test_web import create_vehicle, slug

from carassistant import (
    addons,
    backup,
    config,
    connectors,
    db,
    forget,
    habridge,
    i18n,
    mcp,
    mcp_more,
    mcp_ops,
    tripimport,
    tripnames,
    trips,
    vehiclebackup,
)
from carassistant import habridge_slots as cat

TODAY = date.today().isoformat()


def _trip(conn, vid, **values):
    row = {"vehicle_id": vid, "date": TODAY, "category": "private", "source": "manual", "distance_km": 10, **values}
    return conn.execute(f"INSERT INTO trips({', '.join(row)}) VALUES({', '.join('?' for _ in row)})", list(row.values())).lastrowid


def _names(conn):
    return [value for value, _label in tripnames.items(conn, "driver", i18n.translator("en"))]


def _driven(conn, trip_id):
    return conn.execute("SELECT driver, driver_manual FROM trips WHERE id = ?", (trip_id,)).fetchone()


# ------------------------------------------------------------------ the lists


def test_a_name_is_on_a_list_once_whatever_its_case_and_taking_it_off_changes_no_trip(conn, vehicle):
    assert tripnames.add(conn, "driver", "  Driver   A ") == "Driver A"
    assert tripnames.add(conn, "driver", "driver a") == "Driver A"
    assert tripnames.add(conn, "driver", "Ärger") == "Ärger" and tripnames.add(conn, "driver", "ÄRGER") == "Ärger"
    assert tripnames.add(conn, "category", "Driver A") == "Driver A"  # the two lists are their own
    assert _names(conn) == ["Driver A", "Ärger"]
    trip = _trip(conn, vehicle, driver="Driver A")
    tripnames.remove(conn, "driver", "DRIVER A")
    assert _names(conn) == ["Ärger"] and _driven(conn, trip)["driver"] == "Driver A"
    assert tripnames.add(conn, "driver", "Driver A") == "Driver A"  # entering it again simply brings it back
    assert _names(conn) == ["Driver A", "Ärger"]
    with pytest.raises(tripnames.NameRefused, match=r"err\.required"):
        tripnames.add(conn, "driver", "   ")
    assert len(tripnames.clean("x" * 500)) == 200


def test_renaming_renames_the_trips_of_all_cars_and_refuses_a_name_that_is_taken(conn, vehicle):
    other = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Other', 'petrol')").lastrowid
    tripnames.add(conn, "driver", "Driver A")
    tripnames.add(conn, "driver", "Driver B")
    one = _trip(conn, vehicle, driver="Driver A")
    two = _trip(conn, other, driver="driver a ")
    three = _trip(conn, vehicle, driver="Driver B", purpose="Driver A")
    assert tripnames.rename(conn, "driver", "driver a", "Driver C") == ("Driver C", 2)
    got = {r["id"]: (r["driver"], r["purpose"]) for r in conn.execute("SELECT id, purpose, driver FROM trips")}
    assert got == {one: ("Driver C", None), two: ("Driver C", None), three: ("Driver B", "Driver A")}  # only the column of the list
    with pytest.raises(tripnames.NameRefused, match=r"tn\.taken"):
        tripnames.rename(conn, "driver", "Driver C", "DRIVER B")
    assert tripnames.rename(conn, "driver", "Driver C", "DRIVER C") == ("DRIVER C", 2)  # another spelling of itself is allowed
    with pytest.raises(tripnames.NameRefused, match=r"tn\.gone"):
        tripnames.rename(conn, "driver", "Driver A", "x")
    with pytest.raises(tripnames.NameRefused, match=r"err\.choice"):
        tripnames.add(conn, "purpose", "x")  # the purpose of a trip is free text: there is no list of it


def test_the_window_adds_renames_and_deletes_and_answers_in_json(client):
    create_vehicle(client)
    r = client.post("/trip-names/driver", data={"action": "add", "name": "Driver B"})
    assert r.status_code == 200 and r.json()["names"] == ["Driver B"]
    assert client.post("/trip-names/driver", data={"action": "add", "name": "Driver A"}).json()["names"] == ["Driver A", "Driver B"]
    r = client.post("/trip-names/driver", data={"action": "rename", "old": "Driver B", "name": "Driver C"})
    assert r.json()["names"] == ["Driver A", "Driver C"] and r.json()["changed"] == 0
    r = client.post("/trip-names/driver", data={"action": "rename", "old": "Driver C", "name": "driver a"})
    assert r.status_code == 400 and r.json()["message"] == i18n.translator("en")("tn.taken")
    assert client.post("/trip-names/driver", data={"action": "delete", "name": "Driver C"}).json()["names"] == ["Driver A"]
    assert client.post("/trip-names/driver", data={"action": "add", "name": " "}).status_code == 400
    assert client.post("/trip-names/nonsense", data={"action": "add", "name": "x"}).status_code == 404
    assert client.post("/trip-names/driver", data={"action": "burn"}).status_code == 400


# ------------------------------------------------------------------ the forms


def _chosen(page: str, kind: str, uid: str) -> tuple[list[str], str]:
    select = re.search(rf'<select id="{uid}" name="{kind}"[^>]*>(.*?)</select>', page, re.S).group(1)
    options = re.findall(r'<option value="([^"]*)"( selected)?>', select)
    return [value for value, _ in options], next((value for value, picked in options if picked), "")


def test_the_field_offers_the_list_and_keeps_a_name_that_is_not_on_it(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tripnames.add(conn, "driver", "Driver A")
        trip = _trip(conn, vid, driver="Driver B", purpose="Customer")
    listing = client.get(f"/v/{slug(vid)}/trips").text
    assert _chosen(listing, "driver", "tn-f-driver") == (["", "Driver A"], "")
    assert 'data-open="tn-driver"' in listing and 'id="tn-driver"' in listing and "tn-purpose" not in listing
    assert "<dd>Driver B</dd>" in listing
    page = client.get(f"/v/{slug(vid)}/trips/{trip}").text
    assert _chosen(page, "driver", "tn-f-driver") == (["", "Driver A", "Driver B"], "Driver B")
    assert re.search(r'<input type="text" name="purpose" maxlength="200" value="Customer">', page) and "was_purpose" not in page
    assert 'name="was_driver" value="Driver B"' in page
    form = {"date": TODAY, "category": "private", "purpose": "Customer", "driver": "Driver B", "was_driver": "Driver B", "back": "trip"}
    assert client.post(f"/v/{vid}/trips/{trip}", data=form).status_code == 303  # saved without touching it: it stays, nobody "set" it
    with db.tx() as conn:
        assert tuple(_driven(conn, trip)) == ("Driver B", 0)
    assert client.post(f"/v/{vid}/trips/{trip}", data={**form, "driver": ""}).status_code == 303  # "none" is a choice of the person
    with db.tx() as conn:
        assert tuple(_driven(conn, trip)) == (None, 1)


def test_a_trip_added_by_hand_takes_a_driver_without_any_script(client):
    vid = create_vehicle(client)
    data = {"date": TODAY, "category": "private", "driver": "Driver A", "purpose": "Customer", "start_km": "50000", "end_km": "50012"}
    assert client.post(f"/v/{vid}/trips", data=data).status_code == 303
    with db.tx() as conn:
        row = conn.execute("SELECT driver, purpose FROM trips").fetchone()
        assert tuple(row) == ("Driver A", "Customer")
        assert _names(conn) == []  # free text stays on the trip, it is not put on the list by itself
    assert _chosen(client.get(f"/v/{slug(vid)}/trips/1").text, "driver", "tn-f-driver") == (["", "Driver A"], "Driver A")


# ------------------------------------------------------------------ the channel


def _say(conn, vid, name, at):
    connectors.ingest(conn, vid, {"driver": name, "measured_at": at.isoformat()}, "test")


def _points(conn, vid, start, n, lat=52.5, step=60):
    points = [{"ts": (start + timedelta(seconds=i * step)).isoformat(), "lat": lat + i * 0.004, "lon": 13.4} for i in range(n)]
    connectors.ingest_track(conn, vid, {"points": points})


def _made(conn):
    return [tuple(r) for r in conn.execute("SELECT driver FROM trips ORDER BY id")]


def test_a_drive_keeps_who_was_said_while_it_was_driven(conn, vehicle):
    now = datetime.now(UTC).replace(microsecond=0)
    _say(conn, vehicle, "Driver A", now - timedelta(days=4))  # set once, days ago
    _say(conn, vehicle, "Driver A", now - timedelta(days=1))  # said again: no change
    _points(conn, vehicle, now - timedelta(minutes=8), 5)
    assert _made(conn) == []  # still driving
    _say(conn, vehicle, "Driver B", now - timedelta(seconds=30))  # the next driver is set before the drive is made a trip
    assert trips.from_track(conn, vehicle, now + timedelta(minutes=30)) == 1
    assert _made(conn) == [("Driver A",)]


def test_a_switch_set_a_few_minutes_after_setting_off_counts_for_the_drive(conn, vehicle):
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(minutes=10)
    _say(conn, vehicle, "Driver A", start - timedelta(days=1))
    _points(conn, vehicle, start, 2)
    _say(conn, vehicle, "Driver B", start + timedelta(minutes=2))
    _points(conn, vehicle, start + timedelta(minutes=2), 8, lat=52.508)
    assert trips.from_track(conn, vehicle, start + timedelta(minutes=40)) == 1
    assert _made(conn) == [("Driver B",)]


def test_late_points_fill_an_empty_driver_but_never_replace_what_a_person_set(conn, vehicle):
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=2)
    _say(conn, vehicle, "Driver A", start - timedelta(days=1))
    _points(conn, vehicle, start, 5)
    trips.from_track(conn, vehicle)
    assert _made(conn) == [("Driver A",)]
    trip = conn.execute("SELECT id FROM trips").fetchone()[0]
    conn.execute("UPDATE trips SET driver = 'Driver C', driver_manual = 1 WHERE id = ?", (trip,))
    _points(conn, vehicle, start + timedelta(minutes=6), 3, lat=52.52)  # the rest of the same drive, delivered later
    assert _made(conn) == [("Driver C",)]
    conn.execute("UPDATE trips SET driver = NULL, driver_manual = 1 WHERE id = ?", (trip,))  # "none", set by a person
    _points(conn, vehicle, start + timedelta(minutes=10), 3, lat=52.54)
    assert _made(conn) == [(None,)]


def test_without_a_reported_driver_nothing_changes(conn, vehicle):
    start = datetime.now(UTC) - timedelta(hours=2)
    _points(conn, vehicle, start, 5)
    trips.from_track(conn, vehicle)
    assert _made(conn) == [(None,)]
    assert conn.execute("SELECT COUNT(*) FROM live WHERE key IN ('driver', 'driver_log')").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE driver IS NOT NULL").fetchone()[0] == 0


def test_an_empty_name_means_nobody_and_a_plugin_that_gives_the_channel_up_takes_the_history_along(conn, vehicle):
    now = datetime.now(UTC).replace(microsecond=0)
    _say(conn, vehicle, "Driver A", now - timedelta(hours=3))
    _say(conn, vehicle, "", now - timedelta(hours=2))
    before_all = (now - timedelta(hours=5)).isoformat()
    times = [before_all, *((now - timedelta(hours=h, minutes=30)).isoformat() for h in (2, 1))]
    assert tripnames.drivers_at(conn, vehicle, times) == [None, "Driver A", ""]  # nothing said, the name, nobody named
    conn.execute(
        "INSERT INTO signal_state(vehicle_id, addon_id, area, direction, name, last_ts) VALUES(?, 'p', 'trips', 'set', 'driver', ?)",
        (vehicle, now.isoformat()),
    )
    forget.channels(conn, vehicle, "p", 0, {"driver"})
    assert conn.execute("SELECT COUNT(*) FROM live WHERE key IN ('driver', 'driver_log')").fetchone()[0] == 0


def test_the_driver_of_home_assistant_is_on_the_drive(client, home, monkeypatch):  # noqa: F811
    home.states["input_select.driver"] = state("input_select.driver", "Driver A", at="2026-11-25T07:00:00+00:00")
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on", "e.driver": "input_select.driver"})
    for lat, lon, minute in ((52.52, 13.405, 0), (52.523, 13.408, 3), (52.526, 13.411, 4), (52.529, 13.414, 5)):
        moves(lat, lon, minute)
    home.states["input_select.driver"] = state("input_select.driver", "Driver B", at="2026-11-26T08:06:00+00:00")
    moves(52.529, 13.414, 7)  # parked, the next driver is set already
    clock["now"] = datetime(2026, 11, 26, 8, 30, tzinfo=UTC)
    with db.tx() as conn:
        assert trips.from_track(conn, vid) == 1
    _unused, made = _route(vid)
    assert [r["driver"] for r in made] == ["Driver A"]


def _said(value, **options):
    """What the driver row of Home Assistant reads from an entity in this state (None: nothing is known)."""
    got = habridge.read(cat.BY_KEY["driver"], "input_text.driver", options, {"input_text.driver": state("input_text.driver", value)})
    return got.value if got.ok else None


def test_home_assistant_can_say_that_nobody_is_driving():
    for nobody in ("", "  ", "none", "None", "-"):
        assert _said(nobody) == "", nobody
        assert _said(nobody, jinja="value | upper") == "", nobody  # an emptied helper has no value a correction could work on
    for unknown in ("unavailable", "unknown"):
        assert _said(unknown) is None, unknown
    assert _said(" Driver   A ") == "Driver A"
    reading = habridge.Reading(ok=True, value="", raw="")
    assert habridge.describe(cat.BY_KEY["driver"], reading, i18n.translator("en"))["text"] == "Nobody named"


@pytest.mark.parametrize(("entity", "nobody"), [("input_text.driver", ""), ("input_select.driver", "None")])
def test_an_emptied_helper_leaves_the_following_drive_without_a_driver(client, home, monkeypatch, entity, nobody):  # noqa: F811
    home.states[entity] = state(entity, "Driver A", at="2026-11-25T07:00:00+00:00")
    vid, moves, clock = _story(client, home, monkeypatch, **{"o.position.track": "on", "e.driver": entity})
    moves(52.52, 13.405, 0)
    home.states[entity] = state(entity, nobody, at="2026-11-26T08:01:00+00:00")
    for lat, lon, minute in ((52.523, 13.408, 2), (52.526, 13.411, 3), (52.529, 13.414, 4), (52.532, 13.417, 5)):
        moves(lat, lon, minute)
    assert stored(vid)["driver"] == ""
    clock["now"] = datetime(2026, 11, 26, 8, 30, tzinfo=UTC)
    with db.tx() as conn:
        assert trips.from_track(conn, vid) == 1
    _unused, made = _route(vid)
    assert [r["driver"] for r in made] == [None]  # also not from the place the car stood, before the helper was emptied


# ------------------------------------------------------------------ nobody says it any more

LONG_AGO = "2026-01-05T07:00:00+00:00"


def _from_home_assistant(client, home):  # noqa: F811
    home.states["input_select.driver"] = state("input_select.driver", "Driver A", at=LONG_AGO)
    vid, pk = install(client)
    assert save(client, vid, pk, **{"e.driver": "input_select.driver"}).status_code == 303
    habridge.tick(1000.0)
    assert stored(vid)["driver"] == "Driver A"
    return vid, pk


def _then_and_next(vid):
    """Who is reported for a moment long ago (but after the first word) and for one a minute from now."""
    with db.tx() as conn:
        return tripnames.drivers_at(conn, vid, ["2026-02-01T00:00:00+00:00", (datetime.now(UTC) + timedelta(minutes=1)).isoformat()])


def test_taking_the_driver_entity_away_ends_what_it_said(client, home):  # noqa: F811
    vid, pk = _from_home_assistant(client, home)
    assert save(client, vid, pk).status_code == 303  # the page without the driver row
    habridge.tick(2000.0)
    assert "driver" not in stored(vid)
    assert _then_and_next(vid) == ["Driver A", ""]  # what was driven then keeps the name, what comes now has none


def test_another_driver_entity_counts_from_now_on_not_back(client, home):  # noqa: F811
    vid, pk = _from_home_assistant(client, home)
    home.states["input_text.other"] = state("input_text.other", "Driver B", at=LONG_AGO)  # (set long before it was chosen here)
    assert save(client, vid, pk, **{"e.driver": "input_text.other"}).status_code == 303
    habridge.tick(2000.0)
    assert stored(vid)["driver"] == "Driver B" and _then_and_next(vid) == ["Driver A", "Driver B"]


def test_a_bridge_that_is_switched_off_names_nobody_until_it_is_on_again(client, home):  # noqa: F811
    vid, pk = _from_home_assistant(client, home)
    with db.tx() as conn:
        addons.set_active(conn, addons.get(conn, vid, pk), False)
    assert "driver" not in stored(vid) and _then_and_next(vid) == ["Driver A", ""]
    with db.tx() as conn:
        addons.set_active(conn, addons.get(conn, vid, pk), True)
    habridge.tick(2000.0)  # (also when no reading happened while it was off: it is sent again)
    assert stored(vid)["driver"] == "Driver A" and _then_and_next(vid) == ["Driver A", "Driver A"]


def test_switching_off_one_of_two_plugins_that_say_the_driver_keeps_it(conn, vehicle):
    _say(conn, vehicle, "Driver A", datetime.now(UTC) - timedelta(hours=1))
    for addon_id in ("one", "two"):
        conn.execute(
            "INSERT INTO signal_state(vehicle_id, addon_id, area, direction, name, last_ts) VALUES(?, ?, 'trips', 'set', 'driver', ?)",
            (vehicle, addon_id, LONG_AGO),
        )
    other = {"vehicle_id": vehicle, "addon_id": "other", "id": 0}
    forget.switched_off(conn, other)  # a plugin that has nothing to do with the driver
    forget.switched_off(conn, {**other, "addon_id": "one"})
    assert conn.execute("SELECT value FROM live WHERE key = 'driver'").fetchone()[0] == "Driver A"
    conn.execute("DELETE FROM signal_state WHERE addon_id = 'two'")
    forget.switched_off(conn, {**other, "addon_id": "one"})  # the only one that said it
    assert conn.execute("SELECT COUNT(*) FROM live WHERE key = 'driver'").fetchone()[0] == 0


@pytest.mark.parametrize("recorded", [True, False])
def test_a_drive_read_from_the_history_takes_the_driver_of_that_time(client, live_home, recorded):  # noqa: F811
    """The app was away while the car drove. ``recorded``: the history of Home Assistant knows that another driver was set for the drive (and set back
    after it); else it does not keep the entity at all, and what the entity says now counts from when it was said."""
    fake, link = live_home
    _no_past(fake)
    _at_home(fake, 0)
    fake.set("input_text.driver", "Driver A", at_time=_past(-60))
    vid, pk = install(client)
    assert save(client, vid, pk, **{"o.position.track": "1", "e.driver": "input_text.driver"}).status_code == 303
    assert settle(link, {"device_tracker.car", "input_text.driver"})
    with db.tx() as conn:
        conn.execute("INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, trip_id) VALUES(?, ?, 52.5, 13.4, 0)", (vid, _past(-30)))
    if recorded:
        fake.record("input_text.driver", "Driver B", _past(1))
        fake.record("input_text.driver", "Driver A", _past(11))
    else:
        fake.set("input_text.driver", "Driver B", at_time=_past(1))
        fake.history.pop("input_text.driver")
    _at_home(fake, 12, lat=_missed_drive(fake, 2))
    time.sleep(0.5)  # (the live connection has both before the next reading)
    assert _tick_until(lambda: _trips_of(vid))
    with db.tx() as conn:
        assert _made(conn) == [("Driver B",)]
    assert "input_text.driver" in fake.history_calls[0]["filter_entity_id"]


def test_a_page_drawn_before_a_rename_does_not_write_the_old_driver_back(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tripnames.add(conn, "driver", "Driver A")
        trip = _trip(conn, vid, driver="Driver A")
    assert 'name="was_driver" value="Driver A"' in client.get(f"/v/{slug(vid)}/trips/{trip}").text
    assert client.post("/trip-names/driver", data={"action": "rename", "old": "Driver A", "name": "Driver B"}).status_code == 200
    old_page = {"date": TODAY, "category": "business", "driver": "Driver A", "was_driver": "Driver A", "purpose": "Errand", "back": "trip"}
    assert client.post(f"/v/{vid}/trips/{trip}", data=old_page).status_code == 303
    with db.tx() as conn:
        assert tuple(conn.execute("SELECT driver, category, purpose FROM trips").fetchone()) == ("Driver B", "business", "Errand")


# ------------------------------------------------------------------ where it shows


def test_the_analysis_adds_up_per_driver_once_a_trip_has_one(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _trip(conn, vid, distance_km=10)
    address = f"/v/{slug(vid)}/trips?tab=analysis&ap=all"
    assert "ta-drivers" not in client.get(address).text
    with db.tx() as conn:
        _trip(conn, vid, distance_km=30, driver="Driver A")
        _trip(conn, vid, distance_km=20, driver="driver a")
        _trip(conn, vid, distance_km=15, driver="Driver B")
        from carassistant import tripstats

        got = tripstats.analyse(conn, vid, "all", lambda km: km)["drivers"]
        assert [(d["name"], d["km"], d["n"]) for d in got] == [("driver a", 50, 2), ("Driver B", 15, 1), (None, 10, 1)]
    page = client.get(address).text
    block = page[page.index('id="ta-drivers"') : page.index("</section>", page.index('id="ta-drivers"'))]
    assert "Driver B" in block and "Not set" in block


def test_the_exports_carry_the_driver_and_the_import_reads_it_back(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _trip(conn, vid, purpose="Errand")
    without = client.get(f"/v/{vid}/trips-export.csv?range=all").content.decode("utf-8-sig").splitlines()[0]
    assert without.endswith(";End date")  # no driver anywhere: the file looks as before
    with db.tx() as conn:
        conn.execute("DELETE FROM trips")
        _trip(conn, vid, driver="=Driver A", purpose="Customer", start_place="A", end_place="B")
    text = client.get(f"/v/{vid}/trips-export.csv?range=all").content.decode("utf-8-sig")
    head, row = text.splitlines()[:2]
    assert head.split(";")[-1] == "Driver" and row.split(";")[-1] == "'=Driver A"  # never a formula
    assert client.get(f"/v/{vid}/trips-export.pdf?range=all").content.startswith(b"%PDF")
    table = ["Date", "Distance", "Driver", "Purpose"]
    guessed = tripimport.guess(table)
    assert guessed["driver"] == 2 and guessed["purpose"] == 3
    assert tripimport.guess(["Datum", "Strecke", "Fahrer"])["driver"] == 2
    with db.tx() as conn:
        tripimport.insert(
            conn,
            vid,
            [
                {"date": TODAY, "start_time": None, "end_time": None, "start_km": None, "end_km": None, "distance_km": 5,
                 "start_place": None, "end_place": None, "category": "private", "purpose": None, "driver": "Driver B"}
            ],
        )  # fmt: skip
        assert conn.execute("SELECT driver FROM trips WHERE source = 'csv'").fetchone()[0] == "Driver B"


def test_the_pdf_keeps_its_width_with_a_driver(conn, vehicle):
    _trip(conn, vehicle, driver="Driver A")
    rows = conn.execute("SELECT * FROM trips").fetchall()
    car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle,)).fetchone()
    labels = {
        k: k
        for k in (
            "title",
            "period",
            "total",
            "date",
            "start",
            "end",
            "from",
            "to",
            "start_km",
            "end_km",
            "distance",
            "category",
            "purpose",
            "driver",
        )
    }
    labels.update({f"cat.{c}": c for c in ("private", "business", "commute")})
    assert trips.pdf_bytes(car, rows, TODAY, TODAY, labels).startswith(b"%PDF")


def test_mcp_lists_and_writes_the_driver_and_keeps_its_history_to_itself(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        _say(conn, vid, "Driver A", datetime.now(UTC) - timedelta(hours=1))
        made = mcp.t_add_entry(
            conn,
            {"vehicle": slug(vid), "kind": "trips", "values": {"date": TODAY, "start_km": 50000, "end_km": 50010, "driver": "Driver B"}},
        )
        got = mcp_ops.t_list_trips(conn, {"vehicle": slug(vid)})
        assert [t["driver"] for t in got["rows"]] == ["Driver B"]
        mcp.t_update_entry(conn, {"vehicle": slug(vid), "kind": "trips", "id": made["id"], "values": {"purpose": "Customer"}})
        assert tuple(_driven(conn, made["id"])) == ("Driver B", 0)
        live = mcp.t_get_vehicle(conn, {"vehicle": slug(vid)})["live"]
        assert live["driver"]["value"] == "Driver A" and "driver_log" not in live
        updated = mcp_more.t_get_connection_map(conn, {"vehicle": slug(vid)})["vehicles"][0]["live_fields_updated"]
        assert "driver" in updated and "driver_log" not in updated


# ------------------------------------------------------------------ backups


def _filled(client):
    vid = create_vehicle(client, name="Backup Car")
    with db.tx() as conn:
        tripnames.add(conn, "driver", "Driver A")
        tripnames.add(conn, "driver", "Driver B")  # on the list, on no trip
        _trip(conn, vid, driver="Driver A", purpose="Customer", driver_manual=1)
        _trip(conn, vid, driver="Driver C", purpose="Errand")  # names that are on no list
    return vid


def _new_system(monkeypatch, tmp_path):
    folder = tmp_path / "new-system"
    folder.mkdir()
    monkeypatch.setenv("CARASSISTANT_DATA", str(folder))
    config.forget_settings()
    config.forget_external()
    db.migrate()


def test_a_vehicle_backup_brings_the_names_and_the_lists_to_another_installation(client, monkeypatch, tmp_path):
    vid = _filled(client)
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
        assert vehiclebackup.export(conn, vid, parts=frozenset()) and b"Driver B" not in zipfile.ZipFile(
            io.BytesIO(vehiclebackup.export(conn, vid, parts=frozenset()))
        ).read("vehicle.json")  # without the drives, no names
    _new_system(monkeypatch, tmp_path)
    with db.tx() as conn:
        tripnames.add(conn, "driver", "driver a")  # this installation's own spelling stays
        new = vehiclebackup.restore(conn, data)
        rows = conn.execute("SELECT driver, purpose, driver_manual FROM trips WHERE vehicle_id = ? ORDER BY id", (new,)).fetchall()
        assert [tuple(r) for r in rows] == [("Driver A", "Customer", 1), ("Driver C", "Errand", 0)]
        assert _names(conn) == ["driver a", "Driver B", "Driver C"]


def test_the_system_backup_brings_the_lists_and_the_drivers(client):
    _filled(client)
    data = backup.create()
    with db.tx() as conn:
        conn.execute("DELETE FROM trip_names")
        conn.execute("UPDATE trips SET driver = NULL")
    backup.restore(data)
    with db.tx() as conn:
        assert _names(conn) == ["Driver A", "Driver B"]
        assert [r[0] for r in conn.execute("SELECT driver FROM trips ORDER BY id")] == ["Driver A", "Driver C"]
