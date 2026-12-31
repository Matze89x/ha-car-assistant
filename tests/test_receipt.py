"""Reading a fuel receipt: the parser on the text Tesseract finds (no photo needed)."""

import re
import sys
from datetime import date
from pathlib import Path

import pytest

from carassistant import receipt

TODAY = date(2026, 11, 23)

ARAL = """
ARAL Tankstelle
Musterstrasse 12
69117 Heidelberg
Tel. 01234 56789

Datum: 21.11.2026   Uhrzeit 17:42
Zapfsaeule 4
Super E10      45,32 l
Preis/l        1,789 EUR/l
Gesamtbetrag   81,08 EUR
MwSt 19%       12,95 EUR
Vielen Dank fuer Ihren Besuch
"""

SHELL_MISREAD = """
Shell
Kassenbon
Datum 03.11.26
V-Power Diesel
Menge  38,O7 L
EUR/L 1,659
Summe EUR 63,19
EC-Karte 63,19
"""


def test_a_typical_receipt_is_read_completely():
    r = receipt.parse(ARAL, TODAY)
    assert r["amount"] == 45.32
    assert r["price_per_unit"] == 1.789
    assert r["price_total"] == 81.08
    assert r["date"] == "2026-11-21"
    assert r["station"] == "Aral Heidelberg"
    assert r["notes"] == "Super E10"
    assert r["checked"] is True
    assert set(r["found"]) == {"date", "amount", "price_per_unit", "price_total", "station", "notes"}


def test_a_letter_o_inside_a_number_is_read_as_zero_and_the_product_is_named():
    r = receipt.parse(SHELL_MISREAD, TODAY)
    assert r["amount"] == 38.07
    assert r["price_per_unit"] == 1.659
    assert r["price_total"] == 63.19
    assert r["date"] == "2026-11-03"
    assert r["station"] == "Shell"
    assert r["notes"] == "V-Power Diesel"


def test_a_missing_total_is_calculated_and_a_missing_amount_too():
    text = "Aral\nSuper E10\nMenge 40,00 l\nPreis 1,800 EUR/l\n"
    r = receipt.parse(text, TODAY)
    assert (r["amount"], r["price_per_unit"], r["price_total"]) == (40.0, 1.8, 72.0)
    text = "Jet\nDiesel\nPreis 1,700 EUR/l\nSumme EUR 51,00\n"
    r = receipt.parse(text, TODAY)
    assert r["price_total"] == 51.0 and r["amount"] == 30.0


def test_a_date_in_the_future_or_a_phone_number_is_no_refuel_date():
    r = receipt.parse("Aral\nTel 01.02.2040\nDatum 05.11.2026\n", TODAY)
    assert r["date"] == "2026-11-05"
    r = receipt.parse("Aral\nDatum 2026-10-30\n", TODAY)
    assert r["date"] == "2026-10-30"


def test_an_unknown_station_takes_its_name_from_the_head_and_text_without_a_refuel_gives_nothing():
    r = receipt.parse("Muster Autohof GmbH\nDiesel\nMenge 50,00 l\n1,600 EUR/l\nGesamt 80,00\n", TODAY)
    assert r["station"] == "Muster Autohof GmbH"
    assert r["price_total"] == 80.0
    empty = receipt.parse("", TODAY)
    assert empty["found"] == [] and empty["amount"] is None
    noise = receipt.parse("Brot 2,49\nMilch 1,19\nSumme 3,68\n", TODAY)
    assert noise["amount"] is None and noise["price_per_unit"] is None


def test_the_check_amount_times_price_equals_total_picks_the_matching_numbers():
    text = "Esso\nMenge 12,00 l\nMenge 30,00 l\nPreis/l 1,500 EUR/l\nGesamt 45,00\nBar 50,00\n"
    r = receipt.parse(text, TODAY)
    assert (r["amount"], r["price_total"]) == (30.0, 45.0)


def test_something_that_is_no_photo_is_refused():
    import pytest

    with pytest.raises(ValueError):
        receipt.clean(b"this is not an image")
    with pytest.raises(ValueError):
        receipt.scan(b"x" * (receipt.MAX_BYTES + 1))


def test_an_unreadable_value_is_calculated_and_said_so():
    r = receipt.parse("Aral\nSuper E10\nMenge A532 l\nPreis/l 1,789 EUR/l\nGesamtbetrag 81,08 EUR\n", TODAY)
    assert r["amount"] == 45.32 and r["derived"] == ["amount"]
    r = receipt.parse(ARAL, TODAY)
    assert r["derived"] == []


def test_the_scan_route_fills_in_the_units_shown(env, monkeypatch):
    from fastapi.testclient import TestClient

    from carassistant import db, receipt_web, web
    from carassistant import receipt as rc

    with db.tx() as conn:
        conn.execute("INSERT INTO vehicles (name, slug, fuel_type) VALUES ('Test', 'test', 'petrol')")
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
    monkeypatch.setattr(rc, "available", lambda: True)
    monkeypatch.setattr(rc, "scan", lambda data, today=None: rc.parse(ARAL, TODAY))
    client = TestClient(web.app, base_url="http://testserver", headers={"Origin": "http://testserver"})
    r = client.post(f"/v/{vid}/fuel/scan", content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"})
    assert r.status_code == 200, r.text
    d = r.json()
    assert (d["amount"], d["price_per_unit"], d["price_total"], d["station"]) == ("45.32", "1.789", "81.08", "Aral Heidelberg")
    assert receipt_web.shown(rc.parse("", TODAY), __import__("carassistant.units", fromlist=["x"]).of(None), "L")["amount"] == ""
    monkeypatch.setattr(rc, "available", lambda: False)
    assert client.post(f"/v/{vid}/fuel/scan", content=b"x").status_code == 501


def test_one_misread_digit_of_the_amount_is_corrected_from_price_and_total():
    r = receipt.parse("Shell\nV-Power Diesel\nMenge 32,18 L\nPreis/Liter 1,659 EUR\nBetrag EUR 86,57\n", TODAY)
    assert r["amount"] == 52.18 and r["derived"] == ["amount"] and r["price_total"] == 86.57
    far = receipt.parse("Shell\nMenge 10,00 L\nPreis/Liter 1,659 EUR\nBetrag EUR 86,57\n", TODAY)
    assert far["amount"] == 10.0 and far["derived"] == []  # not one digit: nothing is guessed


def test_the_word_total_before_an_amount_is_no_station():
    r = receipt.parse("BP Service Station\n12 High Street\nVolume 41.20 L\nPrice 1.589 /L\nTotal 65.47 EUR\n", TODAY)
    assert r["station"] == "BP" and r["price_total"] == 65.47
    assert receipt.parse("TotalEnergies Access\nDiesel\n", TODAY)["station"].startswith("TotalEnergies")


# ------------------------------------------------------------------ the odometer


def test_a_number_with_km_behind_it_is_the_odometer_even_when_the_unit_is_misread_and_km_h_never_counts():
    from carassistant import odometer_vote as o

    assert o.labelled("86020 km") == [86020] and o.labelled("86.020 km") == [86020] and o.labelled("52 340 KM") == [52340]
    assert o.labelled("86020 krn") == [86020] and o.labelled("86020 k m") == [86020]  # what the text recognition makes of a small "km"
    assert (
        o.labelled("120 km/h") == [] and o.labelled("120 kmh") == [] and o.labelled("24,5 km") == []
    )  # a speed or a trip counter with a decimal


def test_an_odd_number_is_not_plausible():
    from carassistant import odometer_scan as o

    assert o.plausible(52500, 52340) and not o.plausible(1200, 52340) and not o.plausible(900_000, 52340)  # below the last: a trip counter
    assert o.plausible(52340, None) and not o.plausible(12, None)


def test_the_odometer_scan_route_answers_in_the_unit_shown_and_the_quick_save_stores_kilometres(env, monkeypatch):
    from fastapi.testclient import TestClient

    from carassistant import db, odometer_scan, summary, web
    from carassistant import receipt as rc

    with db.tx() as conn:
        conn.execute("INSERT INTO vehicles (name, slug, fuel_type) VALUES ('Test', 'test', 'petrol')")
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
        summary.add_odometer(conn, vid, 52000)
    monkeypatch.setattr(rc, "available", lambda: True)
    seen = {}

    def fake(data, last=None, unit="km"):
        seen["last"] = last
        return {"value": 52340, "plausible": True}

    monkeypatch.setattr(odometer_scan, "read", fake)
    client = TestClient(web.app, base_url="http://testserver", headers={"Origin": "http://testserver"})
    r = client.post(f"/v/{vid}/odometer/scan", content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"})
    assert r.status_code == 200 and r.json() == {"odometer": "52340", "plausible": True, "last": 52000} and seen["last"] == 52000
    monkeypatch.setattr(odometer_scan, "read", lambda data, last=None, unit="km": {"value": None, "plausible": False})
    assert client.post(f"/v/{vid}/odometer/scan", content=b"x").json()["odometer"] == ""
    monkeypatch.setattr(rc, "available", lambda: False)
    assert client.post(f"/v/{vid}/odometer/scan", content=b"x").status_code == 501
    # the quick save: the number as shown (here kilometres), spaces allowed, nonsense refused
    assert client.post(f"/v/{vid}/odometer/quick", data={"odometer": "52 340"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert summary.current_odometer(conn, vid) == 52340
    client.post(f"/v/{vid}/odometer/quick", data={"odometer": "abc"})
    with db.tx() as conn:
        assert summary.current_odometer(conn, vid) == 52340  # nothing changed


def test_the_form_that_adds_a_car_reads_the_odometer_from_a_photo_too(client, monkeypatch):
    """No car yet - so no last reading to compare with: the photo is read for any number that can be an odometer. The field of the new car has its camera
    inside it (the same one the dashboard has), the script and the words; without text recognition nothing is offered and typing works as ever."""
    from carassistant import odometer_scan
    from carassistant import receipt as rc

    seen = {}

    def fake(data, last=None, unit="km"):
        seen["last"] = last
        if data == b"not a photo":
            raise ValueError("not a photo")
        return {"value": 85432, "plausible": True}

    monkeypatch.setattr(odometer_scan, "read", fake)
    monkeypatch.setattr(rc, "available", lambda: True)
    res = client.post("/odometer/scan", content=b"\xff\xd8\xff", headers={"Content-Type": "image/jpeg"})
    assert res.status_code == 200 and res.json() == {"odometer": "85432", "plausible": True, "last": None} and seen["last"] is None
    assert client.post("/odometer/scan", content=b"not a photo").status_code == 400
    page = client.get("/vehicles/new").text
    assert page.count("data-scan-btn") == 1 and page.count("data-scan-file") == 1 and 'data-scan="/odometer/scan"' in page
    assert (
        'class="fld-act" data-scan-btn' in page and "receipt.js" in page
    )  # the camera sits in the field, as the actions of the other fields do
    assert 'name="odometer"' in page and "data-t-busy" in page and "data-t-ok" in page and "data-t-none" in page and "data-t-err" in page
    monkeypatch.setattr(rc, "available", lambda: False)
    page = client.get("/vehicles/new").text
    assert "data-scan-btn" not in page and "receipt.js" not in page and 'name="odometer"' in page
    assert client.post("/odometer/scan", content=b"x").status_code == 501


def test_the_dashboard_has_the_quick_entry_and_only_offers_the_photo_when_text_recognition_is_there(client, monkeypatch):
    from tests.test_web import create_vehicle, slug

    from carassistant import db, summary
    from carassistant import receipt as rc

    vid = create_vehicle(client)
    with db.tx() as conn:
        summary.add_odometer(conn, vid, 52000)
    monkeypatch.setattr(rc, "available", lambda: True)
    page = client.get(f"/v/{slug(vid)}").text
    assert (
        'class="odo-entry"' in page
        and f"/v/{slug(vid)}/odometer/scan" in page
        and "receipt.js" in page
        and page.count("data-scan-btn") == 1  # one photo button: the phone offers camera or library
    )
    monkeypatch.setattr(rc, "available", lambda: False)
    page = client.get(f"/v/{slug(vid)}").text
    assert 'class="odo-entry"' in page and "data-scan-btn" not in page  # typing always works


# ------------------------------------------------------------------ an odometer that runs backwards


def test_outliers_are_the_readings_that_break_the_rising_order_and_of_two_that_contradict_the_higher_is_odd():
    from carassistant.summary import outliers

    assert outliers([4300, 4100]) == {0}  # two that contradict each other: the higher is the odd one (it would stay the highest for good)
    assert outliers([52000, 520000, 52500, 53000]) == {1}  # a typo that is too high: only the typo
    assert outliers([52000, 5200, 52500]) == {1}  # a typo that is too low
    assert outliers([1, 2, 2, 3]) == set() and outliers([]) == set() and outliers([7]) == set()


def test_a_lower_or_far_higher_number_asks_first_and_is_saved_only_when_confirmed(client):
    from tests.test_web import create_vehicle, slug

    from carassistant import db, summary

    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("DELETE FROM odometer WHERE vehicle_id = ?", (vid,))  # the car starts without a reading
        summary.add_odometer(conn, vid, 4300)
    url = f"/v/{slug(vid)}/odometer/quick"
    page = client.post(url, data={"odometer": "4100"})  # lower than the last reading
    assert page.status_code == 200 and 'name="confirm"' in page.text and 'value="4100"' in page.text  # the question, not the saving
    with db.tx() as conn:
        assert (
            summary.current_odometer(conn, vid) == 4300 and conn.execute("SELECT COUNT(*) FROM odometer").fetchone()[0] == 1
        )  # nothing saved yet
    far = client.post(url, data={"odometer": "430000"})
    assert far.status_code == 200 and 'name="confirm"' in far.text
    assert client.post(url, data={"odometer": "4500"}, follow_redirects=False).status_code == 303  # a normal step: saved at once
    ok = client.post(url, data={"odometer": "4100", "confirm": "1"}, follow_redirects=False)  # confirmed: saved
    assert ok.status_code == 303
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM odometer").fetchone()[0] == 3


def test_the_odometer_list_marks_what_does_not_fit_and_a_plain_reading_can_be_deleted(client):
    from tests.test_web import create_vehicle, slug

    from carassistant import db, modules, summary

    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("DELETE FROM odometer WHERE vehicle_id = ?", (vid,))
        for day, km in (("2026-01-01", 52000), ("2026-02-01", 520000), ("2026-03-01", 52500)):
            conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, ?, ?, 'manual')", (vid, day, km))
        rows = summary.odometer_readings(conn, vid)
        assert [r["km"] for r in rows] == [52500, 520000, 52000] and [r["odd"] for r in rows] == [
            "",
            "higher",
            "",
        ]  # newest first, only the typo marked
        bad = next(r for r in rows if r["odd"])
        modules.set_vehicle_enabled(
            conn, vid, "trips", False
        )  # a new car starts without trips: the list is a page of its own (no menu lists it)
    own = client.get(f"/v/{slug(vid)}/odometer", follow_redirects=False)
    assert (
        own.status_code == 200 and 'class="odo-hrow odd"' in own.text and own.text.count("odo-hrow") == 4
    )  # (three readings, the odd one a second time)
    assert 'class="odo-check"' in own.text and "1 reading does not fit the others" in own.text  # the ones that do not fit are listed on top
    with db.tx() as conn:
        modules.set_vehicle_enabled(
            conn, vid, "trips", True
        )  # with trips on the list is a window of the trips page, and the old address leads there
    old = client.get(f"/v/{slug(vid)}/odometer", follow_redirects=False)
    assert old.status_code == 303 and old.headers["location"].endswith(f"/v/{slug(vid)}/trips?tab=odometer")
    page = client.get(f"/v/{slug(vid)}/trips?tab=odometer").text
    assert 'id="odo-readings"' in page and 'class="odo-hrow odd"' in page and page.count("odo-hrow") == 4 and 'class="odo-check"' in page
    assert (
        'id="odo-readings"' not in client.get(f"/v/{slug(vid)}/trips").text
    )  # the trips page opens on the trips: the readings are a tab of it
    assert 'id="odo-readings"' not in client.get(f"/v/{slug(vid)}/vehicle").text  # the passport holds what is set, not a running list
    dashboard = client.get(f"/v/{slug(vid)}").text
    assert (
        "odo-all odd" in dashboard and f'href="/v/{slug(vid)}/odometer"' in dashboard
    )  # the dashboard points at it (the one address that knows where the list is)
    assert client.post(f"/v/{slug(vid)}/odometer/{bad['id']}/delete", follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert [r["odd"] for r in summary.odometer_readings(conn, vid)] == ["", ""]


def test_the_odometer_list_loads_month_by_month_and_stays_when_a_plugin_reports_it(client):
    from datetime import date, timedelta

    from tests.test_web import create_vehicle, slug

    from carassistant import connectors, db, modules, summary

    vid = create_vehicle(client)
    first = date(2024, 1, 1)
    with db.tx() as conn:
        conn.execute("DELETE FROM odometer WHERE vehicle_id = ?", (vid,))
        for i in range(300):
            km = 90_000 if i == 2 else 10_000 + i * 20  # an old typo far above its neighbours
            conn.execute(
                "INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, ?, ?, 'manual')",
                (vid, (first + timedelta(days=i)).isoformat(), km),
            )
        rows = summary.odometer_readings(conn, vid)
        modules.set_vehicle_enabled(conn, vid, "trips", False)  # (the list on its own page: the same list, the same batches)
    assert len(rows) == 300 and any(r["odd"] for r in rows)
    own = f"/v/{slug(vid)}/odometer"
    page = client.get(own).text
    assert page.count('<details class="odo-month') == 3  # three months at a time to start with: one line each, the readings open from it
    assert (
        'data-into="#odo-list"' in page and "odometer?opage=2" in page and "3 of 10 months" in page
    )  # the next batch loads while scrolling
    assert 'id="odo-list"' in page and 'class="odo-hist"' not in page  # no scroll box inside a card
    assert 'class="odo-ch"' in page  # the chart of the whole history is on the first batch
    later = client.get(f"{own}?opage=2").text
    assert later.count('<details class="odo-month') == 3 and 'class="odo-ch"' not in later and 'class="odo-check"' not in later
    assert client.get(f"{own}?opage=60").text.count('<details class="odo-month') == 1 and client.get(f"{own}?opage=zzz").status_code == 200
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "trips", True)
    assert client.get(own, follow_redirects=False).status_code == 303  # with trips on the list is a tab of the trips page
    tab = f"/v/{slug(vid)}/trips?tab=odometer"
    window = client.get(tab).text
    assert window.count('<details class="odo-month') == 3 and "opage=2" in window and 'id="odo-readings"' in window
    assert client.get(tab + "&opage=2").text.count('<details class="odo-month') == 3
    with (
        db.tx() as conn
    ):  # a plugin reports the odometer: nothing to type any more - but the list stays, says where a value came from, lets a wrong one go
        connectors.create_token(conn, "Plug", vid)
        newest = conn.execute("SELECT id FROM odometer WHERE vehicle_id = ? ORDER BY date DESC, id DESC LIMIT 1", (vid,)).fetchone()["id"]
        conn.execute("UPDATE odometer SET source = 'api:Plug' WHERE id = ?", (newest,))
        assert summary.odometer_from_car(conn, vid)
    reported = client.get(tab).text
    assert 'id="odo-readings"' in reported and 'class="odo-add"' not in reported  # the list stays, the box to type in is gone
    assert "Plugin: Plug" in reported and f"/odometer/{newest}/delete" in reported  # it says who entered the reading, and it can be deleted
    assert "A plugin or Home Assistant reports the odometer" in reported
    assert "?tab=odometer" in client.get(f"/v/{slug(vid)}/trips").text  # (the tab is there)
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "trips", False)
    assert "A plugin or Home Assistant reports the odometer" in client.get(own).text  # (the page of its own says the same)


def test_the_odometer_entry_is_at_the_top_of_the_list_when_no_plugin_reports_it(client, monkeypatch):
    from tests.test_web import create_vehicle, slug

    from carassistant import db, modules
    from carassistant import receipt as rc

    monkeypatch.setattr(rc, "available", lambda: True)  # the photo button needs the text recognition (not installed in every environment)
    vid = create_vehicle(client)
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "trips", False)
    page = client.get(f"/v/{slug(vid)}/odometer").text
    assert (
        'class="odo-add"' in page and 'name="odometer"' in page and f"/v/{slug(vid)}/odometer/quick" in page and "data-scan-btn" in page
    )  # typed by hand: the entry box (with the photo button) sits at the top of the readings
    assert 'class="odo-add"' not in client.get(f"/v/{slug(vid)}/vehicle").text  # (the passport has none: its data are set, not running)
    with db.tx() as conn:
        conn.execute("UPDATE odometer SET source = 'plugin-x' WHERE vehicle_id = ?", (vid,))
    assert 'class="odo-add"' not in client.get(f"/v/{slug(vid)}/odometer").text  # the car reports it: nothing to type


def test_the_odometer_on_the_dashboard_is_a_flip_card_that_shows_the_last_reading_in_the_box(client):
    from tests.test_web import create_vehicle, slug

    from carassistant import db

    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("DELETE FROM odometer WHERE vehicle_id = ?", (vid,))
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, '2026-01-01', 12345, 'manual')", (vid,))
    page = client.get(f"/v/{slug(vid)}").text
    assert (
        'class="odo-face odo-front" data-odo-open role="button"' in page and 'class="odo-pencil"' not in page
    )  # the figure is the button, no icon
    assert (
        'class="odo-flip"' in page and 'class="odo-face odo-front"' in page and 'class="odo-face odo-back"' in page
    )  # figure in front, box behind
    assert "odo-flip open" not in page and 'class="odo-close"' not in page  # shown from the front; a tap outside turns it back
    assert 'placeholder="12,345"' in page  # the last reading is the hint in the box - not text to delete
    assert (
        'name="odometer" inputmode="numeric" pattern="[0-9\\s.,\']*" maxlength="9" autocomplete="off" value' not in page
    )  # and nothing is typed for you


def test_the_plate_is_fixed_while_a_plugin_reports_the_odometer_and_the_hidden_side_is_inert(client):
    from tests.test_web import create_vehicle, slug

    from carassistant import db

    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("DELETE FROM odometer WHERE vehicle_id = ?", (vid,))
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, '2026-01-01', 12345, 'manual')", (vid,))
    page = client.get(f"/v/{slug(vid)}").text
    assert (
        'class="odo-face odo-back" inert' in page and 'class="odo-flip"' in page and page.count("odo-flip odo-static") == 1
    )  # typed by hand: it turns over, the back is not reachable by Tab (the one plate that is static is the look of the odometer widget)
    with db.tx() as conn:
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES (?, '2026-01-02', 12400, 'plugin')", (vid,))
    page = client.get(f"/v/{slug(vid)}").text
    assert (
        page.count("odo-flip odo-static") == 1  # only the plate look of the odometer widget
        and 'class="odo-flip"' not in page
        and "odo-face odo-back" not in page
        and "data-odo-open" not in page
        and 'class="odo-card"' not in page  # reported by the car: nothing to type, so nothing under the car ...
        and re.search(
            r'class="wd-slot [a-z]+" data-k="odometer"', page
        )  # ... the odometer widget shows it, and it is on by default for such a car
    )


# ------------------------------------------------------------------ the lower half of a cluster, the odometer on a receipt, real photos


def test_a_number_before_its_unit_is_the_odometer_and_a_trip_counter_or_a_speed_is_not():
    from carassistant import odometer_vote as o

    assert o.labelled("TRIP A 24.5 km\n86020 km") == [86020]  # the trip counter has a decimal
    assert o.labelled("86.020 km  53 450 mi") == [86020, 53450]  # thousands groups are joined
    assert o.labelled("86O20 km") == [86020]  # a letter O inside the number
    assert o.labelled("260 km/h  12 km") == []  # a speed is no odometer, 12 is no number of an odometer


def test_the_lower_half_of_a_photo_is_read_first_and_the_dial_numbers_above_do_not_win(monkeypatch):
    import io

    from PIL import Image

    from carassistant import odometer_ocr
    from carassistant import odometer_scan as o

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import practice_photos as pp

    img = Image.new("L", (600, 600), 30)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    png = buf.getvalue()

    def fake(image, psm, until, digits=False, tsv=False):
        if image.width != o.PAGE_SIDE:
            return ""  # (a sheet of rows: there are none on an empty picture)
        if image.height < image.width:  # the lower half
            text = "86020\n245" if digits else "TRIP A 24.5 km\n86020 km"
        else:  # the whole photo: the dial numbers run together
            text = "20 40 60 80 100 120 140 160 180 173195 86020" if digits else "km/h 260 220"
        return pp.table(text) if tsv else text

    monkeypatch.setattr(odometer_ocr, "read_text", fake)
    assert o.read(png, 85500) == {"value": 86020, "plausible": True, "candidates": [86020]}
    assert o.read(png, None) == {"value": 86020, "plausible": True, "candidates": [86020]}
    low = o.read(png, 86500)  # below the last reading: the number on the display is shown, flagged - not a made-up "plausible" one
    assert (low["value"], low["plausible"], low["candidates"][0]) == (86020, False, 86020)


def test_a_receipt_that_prints_the_odometer_gives_it_and_one_without_does_not():
    text = ARAL + "\nKM-Stand: 86.020\n"
    r = receipt.parse(text, TODAY)
    assert r["odometer"] == 86020 and "odometer" in r["found"]
    assert receipt.parse(ARAL, TODAY)["odometer"] is None
    assert receipt.parse("Aral\nSuper E10\nMenge 40,00 l\nPreis 1,800 EUR/l\nKilometerstand 123456\n", TODAY)["odometer"] == 123456
    assert (
        receipt.parse("Aral\nSuper E10\nMenge 40,00 l\nPreis 1,800 EUR/l\nKunden-Nr 7777777\n", TODAY)["odometer"] is None
    )  # only a labelled number


def test_the_odometer_of_a_receipt_is_offered_only_when_it_fits_the_last_reading():
    from carassistant import receipt_web, units

    shown = receipt_web.shown(receipt.parse(ARAL + "\nKM-Stand: 86020\n", TODAY), units.of(None), "L", 85500)
    assert shown["odometer_km"] == "86020" and "odometer" in shown["found"]
    low = receipt_web.shown(receipt.parse(ARAL + "\nKM-Stand: 86020\n", TODAY), units.of(None), "L", 90000)  # below the last reading
    assert "odometer_km" not in low and "odometer" not in low["found"]
    assert receipt_web.shown(receipt.parse(ARAL + "\nKM-Stand: 86020\n", TODAY), units.of(None), "L", None)["odometer_km"] == "86020"


def test_the_start_list_opens_the_odometer_plate_and_the_fill_up_form(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client)
    from carassistant import db

    with db.tx() as conn:  # a car with nothing on it shows the start list
        for table in ("odometer", "fuel", "service", "trips", "mods", "parts", "tasks", "appointments"):
            conn.execute(f"DELETE FROM {table} WHERE vehicle_id = ?", (vid,))
    page = client.get(f"/v/{slug(vid)}").text
    assert "wd-start" in page
    assert (
        f"/v/{slug(vid)}/start/odometer" in page and f"/v/{slug(vid)}/start/fuel" in page
    )  # the server notes the row, then leads on (test_start_list.py)
    assert client.get(f"/v/{slug(vid)}/start/odometer", follow_redirects=False).headers["location"] == f"/v/{slug(vid)}#odometer"
    assert client.get(f"/v/{slug(vid)}/start/fuel", follow_redirects=False).headers["location"] == f"/v/{slug(vid)}/fuel#fuel-add"


def test_photos_are_read_by_the_real_text_recognition_when_it_is_installed():
    import pytest

    if not receipt.available():
        pytest.skip("Tesseract is not installed")
    import demo_photos

    from carassistant import odometer_scan as o

    cluster = demo_photos.cluster_photo(odometer=86_020, trip=24.5)
    got = o.read(cluster, 85_500)
    assert (got["value"], got["plausible"]) == (86020, True)
    assert o.read(cluster, None)["value"] == 86020  # the dial numbers (0 ... 260) and the trip counter are not it
    r = receipt.scan(demo_photos.receipt_photo(odometer=86_020))
    assert (r["amount"], r["price_per_unit"], r["price_total"], r["notes"], r["odometer"]) == (42.7, 1.649, 70.41, "Diesel", 86020)
    assert r["checked"] and r["station"].lower().startswith("example")


# ------------------------------------------------------------------ a price that blurred, a town that was misread, a PDF

LATER = date(2026, 11, 28)  # the receipt below is of the 27th
BLURRED_PRICE = """
bft Tankstelle Beispielstadt
Beispielweg 1a
12345 Bj ldstoak ihe
+ 42,79 Liter  SAEULENNUMMER 2
DIESEL     A     84,25 EUR
1,959 EUR/Liter
KUNDENBELEG
BFT Freie Tankstelle
Beispielweg 1a
69117 Heidelberg aed - :
Datum  27.11.2026
Betrag 84,25 EUR
TOTAL  84,25 EUR
MWST 19,00% A  13,45 EUR
"""


def test_a_price_that_blurred_is_calculated_from_the_amount_and_the_total():
    r = receipt.parse(BLURRED_PRICE, LATER)
    # 42.79 l x 1.959 = 83.82, but the total says 84.25 (printed four times): the small digits of the price are the ones that blur
    assert (r["amount"], r["price_per_unit"], r["price_total"]) == (42.79, 1.969, 84.25)
    assert r["derived"] == ["price_per_unit"] and r["checked"] is False
    assert r["notes"] == "Diesel" and r["date"] == "2026-11-27"


def test_a_misread_town_is_dropped_and_the_one_that_reads_well_is_used():
    assert receipt._town("Bj ldstoak ihe") == ""  # the first word is a fragment: the whole line was misread
    assert receipt._town("Heidelberg aed - :") == "Heidelberg"  # a fragment after the name ends it
    assert receipt._town("Bad Homburg") == "Bad Homburg" and receipt._town("Frankfurt am Main") == "Frankfurt am Main"
    assert receipt.parse(BLURRED_PRICE, LATER)["station"] == "bft Heidelberg"  # not "bft Bj ldstoak ihe"


def test_a_reading_that_was_completed_beats_one_whose_numbers_do_not_fit():
    fit = receipt.parse("Shell\nDatum 01.11.2026\nDiesel 40,00 l\n1,500 EUR/l\nSumme 60,00 EUR", TODAY)
    loose = {**fit, "checked": False, "derived": [], "found": list(fit["found"])}
    calculated = {**fit, "checked": False, "derived": ["price_per_unit"], "found": list(fit["found"])}
    assert receipt._score(fit) > receipt._score(calculated) > receipt._score(loose)


def test_a_receipt_that_is_a_pdf_is_read_like_a_photo():
    from tests.test_invoice import _pdf

    lines = [line.strip() for line in BLURRED_PRICE.strip().split("\n")]
    r = receipt.scan_file(_pdf(lines), LATER)
    assert (r["amount"], r["price_total"], r["date"]) == (42.79, 84.25, "2026-11-27")
    assert receipt.scan_file(b"%PDF-1.4 not really", LATER)["found"] == []  # an unreadable PDF: nothing found, no error


def test_a_town_that_is_no_place_is_dropped_and_the_station_is_asked_for():
    """A receipt read badly gave "bft Geshe": a word that is no place stays out, the brand stays, and the reading says the station is not complete."""
    text = "bft Tankstelle\nExample Street 1\n69117 Geshe\nDatum 27.11.2026\nDiesel 42,79 l\n1,969 EUR/l\nTOTAL 84,25 EUR"
    got = receipt.parse(text, LATER)
    assert (got["station"], got["station_ok"]) == ("bft", False)
    complete = receipt.parse(text.replace("Geshe", "Heidelberg"), LATER)
    assert (complete["station"], complete["station_ok"]) == ("bft Heidelberg", True)


def test_a_place_that_was_read_a_little_wrong_is_corrected_but_never_guessed():
    assert receipt._town("Friedrichshafcn") == "Friedrichshafen"  # one letter off, one place that fits
    assert receipt._town("Heidelbarg") == "Heidelberg"  # a long name one letter off
    assert receipt._town("Kasscl") == ""  # a short name must be exact: no guess
    assert receipt._town("Gesche") != "Geseke"  # not just any place that looks alike
    assert receipt._place("Fr1edrichshafen") == "Friedrichshafen"


def test_a_word_on_two_lines_of_the_address_is_kept_even_when_it_is_no_known_place():
    """A village below 1,000 inhabitants is not in the list of places: the address is printed twice, and a word that stands there twice is no misreading."""
    text = "Aral\nExample Street 1\n12345 Hinterwaldhausen\nKundenbeleg\nExample Street 1\n12345 Hinterwaldhausen\nDiesel 42,79 l\n1,969 EUR/l\nTOTAL 84,25 EUR"
    got = receipt.parse(text, LATER)
    assert (got["station"], got["station_ok"]) == ("Aral Hinterwaldhausen", True)
    once = receipt.parse(text.replace("Kundenbeleg\nExample Street 1\n12345 Hinterwaldhausen\n", ""), LATER)
    assert (once["station"], once["station_ok"]) == ("Aral", False)  # once only: could be a misreading


def _fake_reader(monkeypatch, texts):
    """``scan`` with the text recognition replaced: the n-th reading of the photo is ``texts[n]`` (the last one again and again)."""
    import io

    from PIL import Image

    calls = iter(range(10_000))
    monkeypatch.setattr(receipt, "read_text", lambda data, psm=6, digits=False: texts[min(next(calls), len(texts) - 1)])
    out = io.BytesIO()
    Image.new("L", (300, 600), 255).save(out, "PNG")
    return out.getvalue()


HALF_READ = "bft Tankstelle\nExample Street 1\n69117 Geshe\nDatum 27.11.2026\nDiesel 42,79 l\n1,969 EUR/l\nTOTAL 84,25 EUR"


def test_a_station_that_is_only_half_read_is_tried_again_in_other_views(monkeypatch):
    """The numbers fit on the first reading, but the town of the station does not: other views of the photo are read for it, the better one wins."""
    photo = _fake_reader(monkeypatch, [HALF_READ, HALF_READ.replace("Geshe", "Heidelberg")])
    got = receipt.scan(photo, LATER)
    assert (got["station"], got["station_ok"]) == ("bft Heidelberg", True)
    assert (got["amount"], got["price_total"]) == (42.79, 84.25)


def test_a_station_that_stays_half_read_says_so(monkeypatch):
    photo = _fake_reader(monkeypatch, [HALF_READ])
    got = receipt.scan(photo, LATER)
    assert (got["station"], got["station_ok"]) == ("bft", False)  # the brand is kept, the person completes it


def test_the_scan_route_hands_over_whether_the_station_is_complete(client, monkeypatch):
    from conftest import demo_car

    demo_car(client)
    monkeypatch.setattr(receipt, "available", lambda: True)
    monkeypatch.setattr(receipt, "scan_file", lambda data, today=None: receipt.parse(HALF_READ, LATER))
    got = client.post("/v/1/fuel/scan", content=b"x", headers={"content-type": "image/jpeg"}).json()
    assert got["station"] == "bft" and got["station_ok"] is False


def test_the_first_line_is_the_station_only_when_it_names_a_business():
    """A line with the name of a person (the one who runs the station) is no station - the reader had taken it for one."""
    person = "Max Mustermann\nExample Street 1\nDatum 27.11.2026\nDiesel 42,79 l\n1,969 EUR/l\nTOTAL 84,25 EUR"
    assert receipt.parse(person, LATER)["station"] == ""
    business = person.replace("Max Mustermann", "Autohof Example")
    assert receipt.parse(business, LATER)["station"] == "Autohof Example"


# the slip of a card payment: no litres and no price on it; a company prints the address of its head office above the line of the station
CARD_SLIP = """
Orlen Example sp. z o.o.
al. Example 5, 42-200 Czestochowa
Stacja Paliw nr 12 - Radom
26-600 Radom, ul. Example 7
## NIEFISKALNY ##
POKWITOWANIE
DOSTEPNE SRODKI: 412,10 PLN
SPRZEDAZ:            187,40 PLN
KOD AUTORYZACJI: 000000
DATA: 2026-11-27 GODZINA: 12:00:00
"""


def test_a_card_slip_gives_the_sum_of_the_sale_and_the_station_that_sold_the_fuel():
    got = receipt.parse(CARD_SLIP, LATER)
    assert (got["price_total"], got["date"]) == (187.40, "2026-11-27")  # the sale, not the balance printed before it
    assert (got["amount"], got["price_per_unit"]) == (None, None)  # they are not on the slip: nothing is made up
    assert (got["station"], got["station_ok"]) == ("Orlen Radom", True)  # not the town of the head office


def test_the_head_office_is_never_taken_for_a_station_whose_town_cannot_be_read():
    unread = CARD_SLIP.replace("- Radom", "- Xq zzk").replace("26-600 Radom", "2/600 Xqzzk")
    got = receipt.parse(unread, LATER)
    assert (got["station"], got["station_ok"]) == ("Orlen", False)  # the person completes it
    one_address = "Orlen Example sp. z o.o.\nul. Example 7\n26-600 Radom\nDiesel 40,00 l\n6,000 PLN/l\nSUMA 240,00 PLN"
    assert receipt.parse(one_address, LATER)["station"] == "Orlen Radom"  # one address only: that is the station


def test_a_town_cut_off_at_the_end_is_completed_and_a_shorter_real_name_stays():
    assert receipt._town("Czestochow") == "Częstochowa"  # the last letter was not read
    assert receipt._town("Bad Homburg") == "Bad Homburg"  # the whole first words of a longer name
    broken = CARD_SLIP.replace("- Radom", "- Czestocho! wa ae").replace("26-600 Radom", "2/600 Xqzzk")
    assert receipt.parse(broken, LATER)["station"] == "Orlen Częstochowa"  # broken apart on the line of the station


def test_a_value_that_only_another_view_of_the_photo_found_is_kept(monkeypatch):
    """A shadow across the receipt: one view reads the head, another one only the sum - both belong to the form."""
    head = "Orlen Example\nStacja Paliw nr 12 - Radom\nDiesel\nDATA: 2026-11-27"
    photo = _fake_reader(monkeypatch, [head, "SPRZEDAZ: 187,40 PLN", "nothing"])
    got = receipt.scan(photo, LATER)
    assert (got["price_total"], got["station"], got["date"]) == (187.40, "Orlen Radom", "2026-11-27")
    assert "price_total" in got["found"]


def test_a_line_in_litres_and_a_sum_before_the_discount_are_not_the_sum_paid():
    litres = receipt.parse("Orlen\n26-600 Radom\nSprzedaz: 31,23 L\nDo zaplaty 196,44 PLN", LATER)
    assert (litres["amount"], litres["price_total"]) == (31.23, 196.44)
    paid = receipt.parse("Orlen\n26-600 Radom\nSPRZEDAZ: 200,00 PLN\nRABAT: -5,00 PLN\nSUMA PLN 195,00", LATER)
    assert paid["price_total"] == 195.00


@pytest.mark.parametrize("line", ["DOSTEPNE SRODKI: 412,10 PLN", "Saldo 412,10 EUR", "Reszta PLN 12,60", "Rueckgeld EUR 5,00"])
def test_a_balance_or_the_change_is_never_the_sum(line):
    assert receipt.parse(f"Orlen\n{line}", LATER)["price_total"] is None


@pytest.mark.parametrize(
    "pump", ["Dystrybutor paliwa nr 3", "Paliwo nr 1", "Stanowisko paliwa nr 2", "Dystrybutor paliw nr 4", "Stacja paliw nr 3"]
)
def test_a_pump_line_or_a_station_number_below_the_address_keeps_the_only_address(pump):
    text = f"Orlen Example sp. z o.o.\n26-600 Radom ul. Example 7\n{pump}\nSUMA PLN 90,00"
    assert receipt.parse(text, LATER)["station"] == "Orlen Radom"


@pytest.mark.parametrize(
    ("line", "town"),
    [
        ("Stacja Paliw nr 12 Polna 7", "Radom"),  # a street, not a town
        ("Stacja Paliw nr 12 - Terminal 01", "Radom"),
        ("Stacja Paliw nr 12 MOYA", "Radom"),  # a brand, not a town
        ("Stacja Paliw nr 12, Kamienna Góra", "Kamienna Góra"),
        ("Stacja Paliw nr 12 / Nowy Sącz", "Nowy Sącz"),
        ("Stacja Paliw nr 12 - Nowy Sącz, ul. Example 7", "Nowy Sącz"),
    ],
)
def test_the_line_of_the_station_gives_its_town_and_nothing_else(line, town):
    assert receipt.parse(f"Orlen\n{line}\n26-600 Radom\nSUMA PLN 120,00", LATER)["station"] == f"Orlen {town}"


@pytest.mark.parametrize("short", ["Mińsk Maz", "Ostrów Maz", "Piotrków Tryb", "Steinhör"])
def test_a_town_that_is_shortened_is_kept_as_written_never_turned_into_another(short):
    assert receipt._town(f"{short}.") == short


def test_a_station_line_that_names_an_unreadable_place_still_rules_out_the_head_office():
    head = "Orlen Example sp. z o.o.\nal. Example 5, 42-200 Czestochowa\n"
    slip = head + "Stacja Paliw nr 12 - Xq zzk\n2/600 Xqzzk\nSPRZEDAZ: 187,40 PLN"  # no readable address below it
    read = receipt.parse(slip, LATER)
    assert (read["station"], read["station_ok"]) == ("Orlen", False)


def test_the_same_picture_read_twice_is_one_view_and_a_weak_sum_needs_two():
    def view(kind, **values):
        base = {"amount": None, "price_per_unit": None, "price_total": None, "derived": [], "checked": False, "total_labelled": False}
        return kind, {**base, **values}

    def best():
        return view(None)[1]

    one = best()
    receipt._fill_missing(one, [view(None, amount=24.79), view(None, amount=24.79)])
    assert one["amount"] is None  # one picture, read with two page layouts
    receipt._fill_missing(one, [view("bin", price_total=12.60)])
    assert one["price_total"] is None  # a figure with only a currency beside it, one view
    receipt._fill_missing(one, [view("bin", price_total=12.60), view("sharp", price_total=12.60)])
    assert one["price_total"] == 12.60
    other = best()
    receipt._fill_missing(other, [view("bin", price_total=5.0), view("bin", price_total=5.0, total_labelled=True)])
    assert other["price_total"] == 5.0  # labelled as the sum: one view is enough
    odd = best()
    receipt._fill_missing(
        odd,
        [view("bin", price_total=84.25, total_labelled=True), *[view(k, amount=24.79, price_per_unit=1.969) for k in ("sharp", "left")]],
    )
    assert (odd["amount"], odd["price_per_unit"], odd["price_total"]) == (None, None, None)  # they do not fit: none of them


@pytest.mark.parametrize(
    ("line", "total"),
    [
        ("SUMME EUR 75,65 Rückgeld EUR 4,35", 75.65),
        ("SUMA PLN 195,00 RESZTA PLN 5,00", 195.0),
        ("BAR EUR 63,96 Rueckgeld EUR 0,00", 63.96),
        ("Betrag EUR 75,65 Saldo 0,00", 75.65),
        ("SPRZEDAZ: 187,40 PLN SRODKI: 100,00", 187.40),
    ],
)
def test_the_change_or_a_balance_behind_the_sum_does_not_take_the_sum_with_it(line, total):
    assert receipt.parse(f"Aral Tankstelle\n50667 Köln\n{line}", LATER)["price_total"] == total


def test_a_quantity_with_another_unit_and_a_lone_sum_that_is_the_quantity_elsewhere_are_not_the_sum(monkeypatch):
    assert receipt.parse("Orlen\nSPRZEDAZ: 31,23 dm3", LATER)["price_total"] is None
    photo = _fake_reader(monkeypatch, ["Orlen\n26-600 Radom\nSprzedaz: 31,23 L", "Sprzedaz: 31,23 I", "nothing"])
    assert receipt.scan(photo, LATER)["price_total"] is None


@pytest.mark.parametrize(
    ("line", "station"),
    [("Stacja Paliw nr 1 - MOYA", "Moya Radom"), ("Stacja Paliw nr 12 - ul. Polna 1", "Moya Radom")],
)
def test_a_brand_or_a_street_behind_the_number_names_no_other_place(line, station):
    text = f"Example sp. z o.o.\n26-600 Radom ul. Polna 1\n{line}\nMoya\nSUMA PLN 120,00"
    assert receipt.parse(text, LATER)["station"] == station


def test_a_word_without_a_dash_does_not_override_the_address():
    text = "Orlen\nStacja Paliw nr 12 Polna\n26-600 Radom\nSUMA PLN 120,00"
    assert receipt.parse(text, LATER)["station"] == "Orlen Radom"


@pytest.mark.parametrize(
    "line", ["satya Paliw nr 12 - Radom", "fe slaty Paliw nr 12 - Radom", "e Stacja Pally nr 12 - Radom", "stacy Paliw nt 12 - Radom"]
)
def test_a_shaken_station_line_is_still_the_station_line_and_never_the_name(line):
    text = f"Kzr wq sp. z o.o.\nal. Example 5, 42-200 Czestochowa\n{line}\nSPRZEDAZ: 187,40 PLN"
    read = receipt.parse(text, LATER)
    assert (read["station"], read["station_ok"]) == ("Radom", False)  # no brand: the town alone, to be completed - no garbled words


def _fake_views(monkeypatch, texts):
    """``scan`` with each view of the photo reading its own text: ``{"c6": the photo as it is, "c4", "sharp", "bin", "left", ...}``; a view not named reads nothing."""
    import io

    from PIL import Image

    monkeypatch.setattr(receipt, "variant", lambda data, kind: f"V:{kind}".encode())
    monkeypatch.setattr(
        receipt, "read_text", lambda data, psm=6, digits=False: texts.get(data[2:].decode() if data[:2] == b"V:" else f"c{psm}", "")
    )
    out = io.BytesIO()
    Image.new("L", (300, 600), 255).save(out, "PNG")
    return out.getvalue()


def test_a_brand_one_view_saw_in_the_noise_loses_to_the_one_more_views_read(monkeypatch):
    slip = "Stacja Paliw nr 12 - Radom\nSPRZEDAZ: 187,40 PLN"
    mol = "MOL\nStacja Paliw nr 12 - Radom"
    got = receipt.scan(_fake_views(monkeypatch, {"c6": f"~ bp ::\n{slip}", "c4": mol, "sharp": mol}), LATER)
    assert (got["station"], got["station_ok"]) == ("MOL Radom", True)
    got = receipt.scan(_fake_views(monkeypatch, {"bin": "~ bp ::", "left": "Stacja Paliw nr 12 - Radom"}), LATER)
    assert got["station"] == "Radom"  # two letters in one of many views are noise
    got = receipt.scan(_fake_views(monkeypatch, {"c6": "~ bp ::\nStacja Paliw nr 12 - Radom"}), LATER)
    assert got["station"] == "Radom"  # also when it is the best reading itself that carries the noise


@pytest.mark.parametrize(
    ("line", "station"),
    [
        ("BP Tankstelle", "BP Radom"),
        ("  BP  ", "BP Radom"),
        ("Stacja BP", "BP Radom"),
        ("bp buoweI 76", "Radom"),
        ("BP ZIAOP 81 OPMIO", "Radom"),
    ],
)
def test_two_letters_are_a_brand_only_where_a_receipt_prints_one(monkeypatch, line, station):
    slip = f"{line}\nStacja Paliw nr 12 - Radom"
    assert receipt.scan(_fake_views(monkeypatch, {"c6": slip, "c4": slip, "sharp": slip}), LATER)["station"] == station


def test_a_sum_that_more_views_read_replaces_a_lone_other_one(monkeypatch):
    head = "Orlen\nStacja Paliw nr 12 - Radom\nDATA: 2026-11-27"
    photo = _fake_reader(monkeypatch, [f"{head}\nSPRZEDAZ: 195,40 PLN", "SPRZEDAZ: 187,40 PLN", "SPRZEDAZ: 187,40 PLN", "nothing"])
    assert receipt.scan(photo, LATER)["price_total"] == 187.40


@pytest.mark.parametrize(
    ("head", "station"),
    [("Q1 Tankstelle", "Q1 Osnabrück"), ("BP-Tankstelle Muster", "BP Osnabrück"), ("Autohof BP Osnabrück", "BP Osnabrück")],
)
def test_a_two_letter_brand_of_a_clean_receipt_stays(monkeypatch, head, station):
    slip = f"{head}\n49074 Osnabrück\nDiesel 40,00 l x 1,679 EUR/l\nSUMME EUR 67,16"  # no date: the other views are read too
    views = {name: slip for name in ("c6", "c4", "sharp", "bin", "left", "right", "left2", "right2")}
    got = receipt.scan(_fake_views(monkeypatch, views), LATER)
    assert (got["station"], got["station_ok"]) == (station, True)


@pytest.mark.parametrize("noise", ["jet", "star", "bp"])
def test_one_noisy_view_does_not_rename_a_station_without_a_known_brand(monkeypatch, noise):
    slip = "Freie Tankstelle Meier\n49074 Osnabrück\nDiesel 40,00 l x 1,679 EUR/l\nSUMME EUR 67,16"
    views = {name: slip for name in ("c6", "c4", "sharp", "left", "right", "left2", "right2")}
    want = receipt.scan(_fake_views(monkeypatch, views), LATER)["station"]
    assert want.startswith("Freie Tankstelle Meier")
    got = receipt.scan(_fake_views(monkeypatch, {**views, "bin": f"~ {noise} ::\n{slip}"}), LATER)
    assert got["station"] == want
    got = receipt.scan(_fake_views(monkeypatch, {**views, "bin": f"~ {noise} ::"}), LATER)
    assert got["station"] == want


@pytest.mark.parametrize("other", ["Pfand EUR 5,00", "Sie sparen EUR 4,00"])
def test_a_sum_named_as_one_is_not_replaced_by_an_unnamed_figure(monkeypatch, other):
    for head in ("", "Menge 40,00 l\n"):
        views = {"c6": f"{head}Summe EUR 80,00", "sharp": other, "bin": other}
        assert receipt.scan(_fake_views(monkeypatch, views), LATER)["price_total"] == 80.0


def test_a_company_above_a_numbered_station_line_stays_the_name():
    text = "PPHU Kowalski sp. z o.o.\nStacja Paliw nr 2\nul. Polna 4\n26-600 Radom\nON 40,00 l x 6,00\nSUMA PLN 240,00"
    got = receipt.parse(text, LATER)
    assert (got["station"], got["station_ok"]) == ("PPHU Kowalski sp z oo", True)


def test_two_letters_in_a_garbled_line_do_not_make_it_the_name():
    text = "Be MUL Polska sy 0\nUNbialdZka 50 A ag-2 1) Radom\n- ey oLatya Paliw nr 12 Radom\nSPRZEDAZ: 187,40 PLN"
    got = receipt.parse(text, LATER)
    assert (got["station"], got["station_ok"]) == ("Radom", False)


@pytest.mark.parametrize("head", ["bp", "BP Connect", "BP Garage", "BP Müller", "bp Zajazd", "bp Autobahnstation"])
def test_a_line_that_starts_with_bp_and_has_only_words_is_the_brand(monkeypatch, head):
    slip = f"{head}\n49074 Osnabrück\nDiesel 40,00 l x 1,679 EUR/l\nSUMME EUR 67,16"  # no date: the other views are read too
    views = {name: slip for name in ("c6", "c4", "sharp", "bin", "left", "right", "left2", "right2")}
    got = receipt.scan(_fake_views(monkeypatch, views), LATER)
    assert (got["station"], got["station_ok"]) == ("BP Osnabrück", True)


@pytest.mark.parametrize(
    ("line", "town"),
    [
        ("Ostrów Wlkp.", "Ostrów Wielkopolski"),
        ("Mińsk Maz.", "Mińsk Mazowiecki"),
        ("Piotrków Tryb.", "Piotrków Trybunalski"),
        ("Bielsko-B.", "Bielsko-Biala"),
    ],
)
def test_a_town_cut_short_on_the_station_line_is_taken_in_full_from_the_address(line, town):
    text = (
        f"ORLEN S.A.\nul. Chemików 7, 09-411 Płock\nStacja Paliw nr 88 - {line}\nul. Długa 1\n63-400 {town}\n"
        "2026-11-27\nON 40,00 l x 5,130\nSUMA PLN 205,20"
    )
    assert receipt.parse(text, LATER)["station"] == f"Orlen {town}"


@pytest.mark.parametrize("company", ["PPHU Kowalski sp. z o.o.", "Auchan Polska Sp. z o.o."])
def test_a_company_keeps_its_name_when_nothing_points_to_another_place(company):
    text = f"{company}\nul. Polna 4\n26-600 Radom\nNIP 796-000-00-00\nStacja Paliw nr 1\nON 40,00 l x 6,00\nSUMA PLN 240,00"
    got = receipt.parse(text, LATER)
    assert got["station"].startswith(company.split()[0]) and got["station_ok"] is True


def _reference_outliers(values):
    """The plain search that ``summary.outliers`` replaced: every value against every earlier one (quadratic, and the whole definition in one place)."""
    n = len(values)
    best_len = [1] * n
    best_start = list(values)
    parent = [-1] * n
    for i in range(n):
        for j in range(i):
            if values[j] <= values[i]:
                cand = (best_len[j] + 1, best_start[j])
                if cand > (best_len[i], best_start[i]) or (best_len[i] == 1 and parent[i] == -1 and cand[0] > 1):
                    best_len[i], best_start[i], parent[i] = cand[0], cand[1], j
    if not n:
        return set()
    top = max(best_len)
    end = min((i for i in range(n) if best_len[i] == top), key=lambda i: (values[i] - best_start[i], values[i], -i))
    keep = set()
    while end != -1:
        keep.add(end)
        end = parent[end]
    return set(range(n)) - keep


def test_the_fast_search_of_the_odd_readings_gives_exactly_what_the_plain_search_gives():
    """``outliers`` takes one pass for a history in order and an ``n log n`` search otherwise. Both must answer exactly what the plain search answers -
    which run is kept when several are equally long, too. A random check: many equal values (ties), short and long lists, lists in order and broken ones."""
    import random

    from carassistant.summary import outliers

    rng = random.Random(7)
    for _ in range(6000):
        top = rng.choice((3, 8, 40, 1000))
        values = [rng.randint(0, top) for _ in range(rng.randint(0, 30))]
        assert outliers(values) == _reference_outliers(values), values
        ordered = sorted(values)
        assert outliers(ordered) == _reference_outliers(ordered) == set(), ordered
    for _ in range(300):  # a long, mostly rising history with a few typos, like a real one
        km = 0
        values = []
        for _ in range(rng.randint(100, 250)):
            km += rng.randint(0, 60)
            values.append(km)
        for _ in range(rng.randint(0, 4)):
            values[rng.randrange(len(values))] = rng.choice((rng.randint(0, km), km * 10, rng.randint(0, 100)))
        assert outliers(values) == _reference_outliers(values), values
    assert outliers([]) == set() and outliers([5]) == set() and outliers([5, 5, 5]) == set()


def test_a_view_that_was_read_before_is_not_read_again_while_one_photo_is_read(monkeypatch):
    """Tesseract gives the same text for the same picture and options, so ``remembering`` reads each view once per photo - and forgets it afterwards."""
    asked: list[tuple[bytes, int, bool]] = []

    def fake_run(data: bytes, psm: int, digits: bool) -> str:
        asked.append((data, psm, digits))
        return f"text {len(data)} {psm} {digits}"

    monkeypatch.setattr(receipt, "_run", fake_run)
    with receipt.remembering():
        first = receipt.read_text(b"view-a")
        assert receipt.read_text(b"view-a") == first  # the same view, the same options: from memory
        assert (
            receipt.read_text(b"view-a", psm=4) != first and receipt.read_text(b"view-a", digits=True) != first
        )  # other options are other reads
        receipt.read_text(b"view-b")
    assert len(asked) == 4
    assert receipt._memo is None  # nothing is kept after the photo
    receipt.read_text(b"view-a")
    receipt.read_text(b"view-a")
    assert len(asked) == 6  # outside of a photo every call reads


def test_the_memory_of_a_photo_is_dropped_when_the_reading_fails(monkeypatch):
    monkeypatch.setattr(receipt, "_run", lambda data, psm, digits: "x")
    try:
        with receipt.remembering():
            receipt.read_text(b"view")
            raise RuntimeError("the photo broke")
    except RuntimeError:
        pass
    assert receipt._memo is None
