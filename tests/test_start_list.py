"""The *Get started* list on the Home of a car (``startlist.py``, ``vehicle.html``): a row is there while its step is open and leaves for good the first time it is
OPENED - nothing has to be saved (the owner's wish, 2026-12-04) - or the moment the step is done; when nothing is left the whole list goes. The script of the page
tells the server (``POST /v/<car>/start/<key>``). The two rows at the end (the page for plugin authors with an AI assistant, the user guide) open the manual in a new
window and never keep the list alive."""

import re

import pytest
from tests.test_web import create_vehicle
from tests.test_web import slug as slug_of

from carassistant import connectors, db, helplinks, i18n, startlist, vehiclebackup, web

PAGES = {"fuel", "service", "appointments"}  # the pages a car has switched on by default (the ones the list asks for)
EVERYTHING = ("odometer", "fuel", "service", "mods", "parts", "tasks", "appointments", "trips")


def bare_car(client, name="Start Car", **fields):
    """A car with nothing on it - not even the odometer reading and the plate the creation form of the tests puts in."""
    vid = create_vehicle(client, name)
    with db.tx() as conn:
        for table in EVERYTHING:
            conn.execute(f"DELETE FROM {table} WHERE vehicle_id = ?", (vid,))
        conn.execute("UPDATE vehicles SET vin = NULL, first_reg = NULL, hsn = NULL, tsn = NULL WHERE id = ?", (vid,))
        for column, value in fields.items():
            conn.execute(f"UPDATE vehicles SET {column} = ? WHERE id = ?", (value, vid))
    return vid


def keys(vid, pages=PAGES, scan=True):
    with db.tx() as conn:
        return [r.key for r in startlist.rows(conn, vid, set(pages), scan)]


def section(client, vid):
    """The list on the Home page of the car, or None."""
    html = client.get(f"/v/{slug_of(vid)}").text
    found = re.search(r'<section class="wd-start">(.*?)</section>', html, re.S)
    return found.group(1) if found else None


def test_every_step_is_open_on_a_car_with_nothing(client):
    vid = bare_car(client)
    assert keys(vid) == ["odometer", "passport", "fuel", "service", "appointment", "connect", "plugin-ai", "guide"]


def test_the_odometer_row_leaves_when_a_reading_is_in(client):
    vid = bare_car(client)
    assert "odometer" in keys(vid)
    with db.tx() as conn:
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, '2026-12-01', 51200, 'manual')", (vid,))
    assert "odometer" not in keys(vid) and "passport" in keys(vid)  # only that row: the others are still open


@pytest.mark.parametrize(
    "table, columns, values",
    [
        ("fuel", "date, amount, odometer_km", "'2026-12-01', 40, 60000"),
        ("service", "date, title, odometer_km", "'2026-12-01', 'Oil', 61000"),
    ],
)
def test_any_record_with_a_distance_counts_as_an_odometer_reading(client, table, columns, values):
    vid = bare_car(client)
    with db.tx() as conn:
        conn.execute(f"INSERT INTO {table}(vehicle_id, {columns}) VALUES (?, {values})", (vid,))
    assert "odometer" not in keys(vid)


@pytest.mark.parametrize(
    ("column", "value", "done"),
    [
        ("vin", "WXYZ1234567890123", True),
        ("first_reg", "2019-05", True),
        ("hsn", "0603", True),
        ("tsn", "BCV", True),
        ("vin", "   ", False),  # only blanks: nothing in
        ("plate", "AB-CD 123", False),  # the plate is no paper of the car's identity (the creation form asks for it)
        ("engine", "2.0 TDI", False),  # a technical field the certificate does not carry
    ],
)
def test_the_passport_row_leaves_when_the_papers_are_in(client, column, value, done):
    vid = bare_car(client, **{column: value})
    assert ("passport" not in keys(vid)) is done


def test_the_passport_row_says_scan_only_where_the_scan_is_installed(client):
    vid = bare_car(client)
    with db.tx() as conn:
        with_scan = next(r for r in startlist.rows(conn, vid, PAGES, True) if r.key == "passport")
        without = next(r for r in startlist.rows(conn, vid, PAGES, False) if r.key == "passport")
    assert with_scan.label == "home.start_passport" and without.label == "home.start_passport_enter"
    assert with_scan.path == without.path == "/vehicle"  # the same page: the form and its Scan button
    assert "scan" in i18n.EN[with_scan.label].lower() and "scan" not in i18n.EN[without.label].lower()
    assert "scan" in i18n.DE[with_scan.label].lower() and "scan" not in i18n.DE[without.label].lower()
    assert i18n.DE[with_scan.label] == "Fahrzeugpass scannen oder vervollständigen"  # the owner's words (2026-12-04)
    assert i18n.DE[without.label] == "Fahrzeugpass vervollständigen"


def test_saving_the_passport_page_with_nothing_in_it_does_not_end_the_step(client):
    """Nothing has to be saved any more (the owner's wish, 2026-12-04): the row goes when it is OPENED - a Save of the page is no reason for it to go."""
    vid = bare_car(client)
    saved = client.post(f"/v/{slug_of(vid)}/vehicle", data={"name": "Start Car", "fuel_type": "diesel"})  # nothing of the papers in it
    assert saved.status_code == 303
    assert "passport" in keys(vid)


ALL = ["odometer", "passport", "fuel", "service", "appointment", "connect", "plugin-ai", "guide"]
STEPS = ["odometer", "passport", "fuel", "service", "appointment", "connect"]  # the rows that are steps; the last two only teach


def opened(client, vid, key):
    """What the script of the page does in the moment of the click: tells the server that the row was opened."""
    return client.post(f"/v/{slug_of(vid)}/start/{key}")


@pytest.mark.parametrize("key", ALL)
def test_a_row_that_was_opened_leaves_the_list_for_good_although_its_step_is_still_open(client, key):
    vid = bare_car(client)
    assert keys(vid) == ALL
    told = opened(client, vid, key)
    assert told.status_code == 204 and not told.content
    assert keys(vid) == [k for k in ALL if k != key]  # that row only
    html = section(client, vid)
    assert f'data-start="{key}"' not in html and all(f'data-start="{k}"' in html for k in ALL if k != key)
    assert opened(client, vid, key).status_code == 204 and keys(vid) == [k for k in ALL if k != key]  # opened again: nothing changes


def test_a_row_that_was_opened_is_gone_for_that_car_only(client):
    first, second = bare_car(client, "First Car"), bare_car(client, "Second Car")
    opened(client, first, "odometer")
    assert "odometer" not in keys(first) and "odometer" in keys(second)
    with db.tx() as conn:
        assert startlist.seen(conn, first) == {"odometer"} and startlist.seen(conn, second) == set()


def test_the_list_is_gone_when_every_step_was_opened_and_the_two_rows_that_teach_do_not_keep_it(client):
    vid = bare_car(client)
    for key in STEPS:
        assert section(client, vid) is not None  # as long as a step is left ...
        opened(client, vid, key)
    assert keys(vid) == [] and section(client, vid) is None  # ... the last one takes the whole list with it, "Read the user guide" included


def test_the_two_rows_that_teach_can_be_opened_away_first_and_the_steps_stay(client):
    vid = bare_car(client)
    opened(client, vid, "guide")
    opened(client, vid, "plugin-ai")
    assert keys(vid) == STEPS  # the steps are still there - nobody opened them
    assert section(client, vid) is not None


def test_a_step_that_is_done_leaves_with_its_row_unopened_and_the_list_goes_when_the_rest_was_opened(client):
    vid = bare_car(client, vin="WXYZ1234567890123")
    with db.tx() as conn:
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, '2026-12-01', 51200, 'manual')", (vid,))
    assert keys(vid) == [
        "fuel",
        "service",
        "appointment",
        "connect",
        "plugin-ai",
        "guide",
    ]  # done: odometer and passport, nobody opened them
    for key in ("fuel", "service", "appointment"):
        opened(client, vid, key)
    assert keys(vid) == ["connect", "plugin-ai", "guide"]
    opened(client, vid, "connect")
    assert keys(vid) == [] and section(client, vid) is None


def test_a_row_that_does_not_exist_or_a_car_that_does_not_exist_is_refused_and_nothing_is_noted(client):
    vid = bare_car(client)
    assert opened(client, vid, "nope").status_code == 404
    assert client.post("/v/9999/start/odometer").status_code == 404  # no such car
    with db.tx() as conn:
        assert startlist.seen(conn, vid) == set()
        startlist.mark_seen(conn, vid, "nope")  # the code does not keep what the list does not know either
        assert startlist.seen(conn, vid) == set()
        assert db.get_setting(conn, f"home.start_seen.{vid}") is None


@pytest.mark.parametrize("before", [None, "guide"])
def test_two_rows_opened_in_the_same_moment_both_leave_the_list(client, monkeypatch, before):
    """Two requests that open two rows at once (two clicks, or a click and the visit of the page it leads to) must not wipe out each other's mark. The one that wrote
    last used to write back the set it had READ - without the mark of the other - and the row came back on the next visit (it showed as a flake of the browser test of the
    list on the CI). Here the second request notes its row completely between the read and the write of the first."""
    vid = bare_car(client)
    name = f"home.start_seen.{vid}"
    if before:
        with db.tx() as conn:
            startlist.mark_seen(conn, vid, before)
    real, raced = db.get_setting, []

    def get_setting(conn, key, default=None):
        value = real(conn, key, default)
        if key == name and not raced:  # the first request has READ the set: now a second one notes its row, from its read to its commit
            raced.append(True)
            with db.tx() as other:
                startlist.mark_seen(other, vid, "fuel")
        return value

    monkeypatch.setattr(db, "get_setting", get_setting)
    with db.tx() as conn:
        startlist.mark_seen(conn, vid, "passport")
    assert raced  # (the race did happen)
    monkeypatch.setattr(db, "get_setting", real)
    with db.tx() as conn:
        want = {"fuel", "passport", *([before] if before else [])}
        assert startlist.seen(conn, vid) == want
        assert db.get_setting(conn, name) == ",".join(
            sorted(want)
        )  # the stored text stays what it was: the keys, sorted, with a comma between


def test_opening_a_row_again_writes_nothing(client):
    """A visit of a page whose row is gone already costs no write (a page that is drawn does not write to the database for nothing)."""
    vid = bare_car(client)
    with db.tx() as conn:
        startlist.mark_seen(conn, vid, "passport")
    with db.tx() as conn:
        written = conn.total_changes
        startlist.mark_seen(conn, vid, "passport")
        assert conn.total_changes == written


def test_what_was_opened_is_a_per_car_setting_that_the_backup_and_the_deletion_of_the_car_know(client):
    assert (
        "home.start_seen" in vehiclebackup.SETTINGS
    )  # (tests/test_backup_complete.py finds every key of the code; the round trip is in test_vehicle_backup.py)
    vid = bare_car(client)
    opened(client, vid, "passport")
    with db.tx() as conn:
        assert db.get_setting(conn, f"home.start_seen.{vid}") == "passport"
    assert client.post(f"/v/{vid}/delete").status_code == 303
    with db.tx() as conn:
        assert db.get_setting(conn, f"home.start_seen.{vid}") is None  # nothing is left for the next car that gets the number


def test_the_first_fill_up_and_the_first_service_entry_leave_the_list_and_a_page_that_is_off_is_not_asked_for(client):
    vid = bare_car(client)
    assert keys(vid, pages={"service"}) == [
        "odometer",
        "passport",
        "service",
        "connect",
        "plugin-ai",
        "guide",
    ]  # no fill-up where the page is off
    assert keys(vid, pages=set()) == ["odometer", "passport", "connect", "plugin-ai", "guide"]
    with db.tx() as conn:
        conn.execute("INSERT INTO fuel(vehicle_id, date, amount) VALUES (?, '2026-12-01', 40)", (vid,))
    assert "fuel" not in keys(vid) and "service" in keys(vid)
    with db.tx() as conn:
        conn.execute("INSERT INTO service(vehicle_id, date, title) VALUES (?, '2026-12-02', 'Oil')", (vid,))
    assert "service" not in keys(vid)


def test_the_appointment_row_leaves_with_the_first_appointment_and_a_page_that_is_off_is_not_asked_for(client):
    vid = bare_car(client)
    assert "appointment" in keys(vid)
    assert "appointment" not in keys(vid, pages={"fuel", "service"})  # no page, no question
    with db.tx() as conn:
        conn.execute("INSERT INTO appointments(vehicle_id, title, due_date) VALUES (?, 'Inspection', '2027-05-01')", (vid,))
    after = keys(vid)
    assert "appointment" not in after
    assert "odometer" in after and "connect" in after  # only that row: a date says nothing about how the log is kept
    with db.tx() as conn:
        conn.execute("UPDATE appointments SET done = 1 WHERE vehicle_id = ?", (vid,))
    assert "appointment" not in keys(vid)  # a completed one has been entered, too


def test_connect_leaves_with_a_token_a_live_value_a_plugin_or_a_log_kept_by_hand(client):
    vid = bare_car(client)
    assert "connect" in keys(vid)
    with db.tx() as conn:
        connectors.create_token(conn, "Example", vid)
    assert "connect" not in keys(vid)  # a token of the Plugin API: something is connected (or about to be)
    with db.tx() as conn:
        conn.execute("DELETE FROM api_tokens WHERE vehicle_id = ?", (vid,))
    assert "connect" in keys(vid)
    with db.tx() as conn:
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES (?, 'fuel_level', '55', '2026-12-01T10:00:00')", (vid,))
    assert "connect" not in keys(vid)  # live values already arrive
    with db.tx() as conn:
        conn.execute("DELETE FROM live WHERE vehicle_id = ?", (vid,))
        conn.execute(
            "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, status, settings, created_at) VALUES (?, 'plugin', 'example', '{}', 'uploaded', '{}', '2026-12-01')",
            (vid,),
        )
    assert "connect" not in keys(vid)  # a plugin is installed
    with db.tx() as conn:
        conn.execute("DELETE FROM vehicle_addons WHERE vehicle_id = ?", (vid,))
        conn.execute(
            "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, status, settings, created_at) VALUES (?, 'integration', 'example', '{}', 'uploaded', '{}', '2026-12-01')",
            (vid,),
        )
    assert "connect" in keys(vid)  # an integration (a page without code) connects nothing
    with db.tx() as conn:
        conn.execute("INSERT INTO fuel(vehicle_id, date, amount) VALUES (?, '2026-12-01', 40)", (vid,))
    assert "connect" not in keys(vid)  # whoever keeps the log by hand is past this first step


def test_the_list_is_gone_when_every_step_is_done_and_the_two_ways_to_learn_more_never_keep_it_alive(client):
    vid = bare_car(client, vin="WXYZ1234567890123")
    with db.tx() as conn:
        conn.execute("INSERT INTO fuel(vehicle_id, date, amount, odometer_km) VALUES (?, '2026-12-01', 40, 60000)", (vid,))
        conn.execute("INSERT INTO service(vehicle_id, date, title) VALUES (?, '2026-12-02', 'Oil')", (vid,))
        conn.execute("INSERT INTO appointments(vehicle_id, title, due_date) VALUES (?, 'Inspection', '2027-05-01')", (vid,))
    assert keys(vid) == []  # nothing open: not even the last two rows
    assert section(client, vid) is None


def test_the_home_page_shows_the_open_rows_in_order_with_the_manual_in_a_new_window(client):
    vid = bare_car(client)
    slug = slug_of(vid)
    html = section(client, vid)
    assert html is not None
    assert "notice" not in html and not re.search(r"<p[\s>]", html)  # no line of explanation (the owner took it away)
    links = re.findall(r'<a class="mi" href="([^"]+)" data-start="([^"]+)"([^>]*)>', html)
    assert (
        [(href, key) for href, key, _rest in links]
        == [
            *((f"/v/{slug}/start/{key}", key) for key in ("odometer", "passport", "fuel", "service", "appointment", "connect")),
            (helplinks.url("en", "plugin-ai"), "plugin-ai"),
            (helplinks.url("en", "user-guide"), "guide"),
        ]
    )  # the pages of the car go through the server, which notes the row as opened and sends the person on; the two places of the manual open in a new window (the script notes them)
    manual = [rest for _href, key, rest in links if key in ("plugin-ai", "guide")]
    assert len(manual) == 2 and all(
        "data-start-more" in rest and 'target="_blank"' in rest and 'rel="noopener noreferrer"' in rest for rest in manual
    )  # they leave the app: a new window - and they are the ones the script does not count as a step
    assert not [rest for _href, key, rest in links if key not in ("plugin-ai", "guide") and ("data-start-more" in rest or "_blank" in rest)]
    assert f'<div class="mgroup" data-start-url="/v/{slug}/start/">' in client.get(f"/v/{slug}").text  # where the script tells the server


def test_a_row_leaves_the_home_page_when_its_step_is_done(client):
    vid = bare_car(client)
    slug = slug_of(vid)
    assert 'data-start="odometer"' in section(client, vid)
    client.post(f"/v/{slug}/odometer", data={"odometer_km": "51200", "date": "2026-12-01"})
    html = section(client, vid)
    assert 'data-start="odometer"' not in html and 'data-start="passport"' in html  # the reading is in; the passport is still to do


def test_a_car_that_is_charged_asks_for_its_first_charging_session(client):
    r = client.post("/vehicles", data={"fuel2_type": "", "name": "Volt Car", "fuel_type": "electric"})
    assert r.status_code == 303
    with db.tx() as conn:
        vid = conn.execute("SELECT MAX(id) FROM vehicles").fetchone()[0]
        for table in EVERYTHING:
            conn.execute(f"DELETE FROM {table} WHERE vehicle_id = ?", (vid,))
    html = section(client, vid)
    assert i18n.EN["home.start_charge"] in html and i18n.EN["home.start_fuel"] not in html


def test_every_text_of_every_row_exists_in_english_and_german():
    labels = {row.label for row in vars(startlist).values() if isinstance(row, startlist.Row)} | {
        "home.start_title",
        "home.start_charge",
    }
    for catalog in (i18n.EN, i18n.DE):
        assert not [key for key in labels if not catalog.get(key)], catalog.get("home.start_title")
        assert "home.start_text" not in catalog  # the line of explanation above the list is gone: nothing keeps its text alive
    assert i18n.CHARGE_KEYS["home.start_fuel"] == "home.start_charge"


def test_the_rows_of_the_list_ask_for_places_of_the_manual_that_exist():
    for row in (startlist.PLUGIN_AI, startlist.GUIDE):
        assert row.help in helplinks.TOPICS and not row.path  # a place of the manual, not a page of the car
    assert helplinks.TOPICS["plugin-ai"] == ("plugin-ai", None) and helplinks.TOPICS["user-guide"] == (
        "guide",
        None,
    )  # the start of each page


def test_the_page_uses_the_same_signal_for_the_scan_as_the_form_of_the_passport(client, monkeypatch):
    vid = bare_car(client)
    monkeypatch.setattr(web, "receipt_available", lambda: False)
    assert i18n.EN["home.start_passport_enter"] in section(client, vid)
    monkeypatch.setattr(web, "receipt_available", lambda: True)
    assert i18n.EN["home.start_passport"] in section(client, vid)


LEADS_TO = {
    "odometer": "/v/{slug}#odometer",
    "passport": "/v/{slug}/vehicle",
    "fuel": "/v/{slug}/fuel#fuel-add",
    "service": "/v/{slug}/service",
    "appointment": "/v/{slug}/appointments",
    "connect": "/v/{slug}/plugins",
}


@pytest.mark.parametrize("key", [*LEADS_TO, "plugin-ai", "guide"])
def test_the_link_of_a_row_notes_it_on_the_server_and_leads_on(client, key):
    """The row of the Get started list that does not go away although it was opened (reported 2026-12-05, from a phone): the server itself notes the row when its link is
    followed - the page, or the place of the manual - so nothing depends on a script or on a request that has to survive the page being left."""
    vid = bare_car(client)
    slug = slug_of(vid)
    r = client.get(f"/v/{slug}/start/{key}")
    assert r.status_code == 303
    assert r.headers["location"] == (
        LEADS_TO[key].format(slug=slug) if key in LEADS_TO else helplinks.url("en", key if key == "plugin-ai" else "user-guide")
    )
    assert f'data-start="{key}"' not in (section(client, vid) or "")  # gone, for good
    assert client.get(f"/v/9999/start/{key}").status_code == 404 and client.get(f"/v/{slug}/start/nothing").status_code == 404


@pytest.mark.parametrize(
    "page, key",
    [
        ("vehicle", "passport"),
        ("fuel", "fuel"),
        ("service", "service"),
        ("appointments", "appointment"),
        ("plugins", "connect"),
    ],
)
def test_a_visit_of_the_page_takes_the_row_off_the_list_too(client, page, key):
    """The row leaves when the person looks at its page by whatever way (tab bar, the More list, a bookmark) - not only through the row."""
    vid = bare_car(client)
    slug = slug_of(vid)
    assert f'data-start="{key}"' in section(client, vid)
    assert client.get(f"/v/{slug}/{page}").status_code == 200
    assert f'data-start="{key}"' not in (section(client, vid) or "")
