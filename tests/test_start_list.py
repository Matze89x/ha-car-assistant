"""The *Get started* list on the Home of a car (``startlist.py``, ``vehicle.html``): a row is there while its step is open and leaves the moment the step is
done; when nothing is open the whole list goes. The two rows at the end (the page for plugin authors with an AI assistant, the user guide) open the manual in a
new window and never keep the list alive."""

import re

import pytest
from tests.test_web import create_vehicle
from tests.test_web import slug as slug_of

from carassistant import connectors, db, helplinks, i18n, startlist, web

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
    assert with_scan.path == without.path == "/edit"  # the same page: the form and its Scan button
    assert "scan" in i18n.EN[with_scan.label].lower() and "scan" not in i18n.EN[without.label].lower()
    assert "scan" in i18n.DE[with_scan.label].lower() and "scan" not in i18n.DE[without.label].lower()
    assert i18n.DE[with_scan.label] == "Fahrzeugpass scannen oder vervollständigen"  # the owner's words (2026-12-04)
    assert i18n.DE[without.label] == "Fahrzeugpass vervollständigen"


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
    hrefs = re.findall(r'<a class="mi" href="([^"]+)"', html)
    assert hrefs[:6] == [
        f"/v/{slug}#odometer",
        f"/v/{slug}/edit",
        f"/v/{slug}/e/fuel#fuel-add",
        f"/v/{slug}/e/service",
        f"/v/{slug}/e/appointments",
        f"/v/{slug}/plugins",
    ]
    assert hrefs[6:] == [helplinks.url("en", "plugin-ai"), helplinks.url("en", "user-guide")]
    manual = re.findall(r'<a class="mi" href="https://[^"]+"[^>]*>', html)
    assert len(manual) == 2 and all(
        'target="_blank"' in a and 'rel="noopener noreferrer"' in a for a in manual
    )  # they leave the app: a new window


def test_a_row_leaves_the_home_page_when_its_step_is_done(client):
    vid = bare_car(client)
    slug = slug_of(vid)
    assert f"/v/{slug}#odometer" in section(client, vid)
    client.post(f"/v/{slug}/odometer", data={"odometer_km": "51200", "date": "2026-12-01"})
    html = section(client, vid)
    assert f"/v/{slug}#odometer" not in html and f"/v/{slug}/edit" in html  # the reading is in; the passport is still to do


def test_a_car_that_is_charged_asks_for_its_first_charging_session(client):
    r = client.post("/vehicles", data={"name": "Volt Car", "fuel_type": "electric"})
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
