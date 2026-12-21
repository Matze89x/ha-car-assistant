"""A car with TWO energies (a plug-in hybrid: petrol + electricity; a range extender: electricity + petrol; a bi-fuel car: petrol + gas) has a tab for each on the fuel
page. What is on the page - the list, the figures, the form with its unit, the station search, the wallbox, the reminders of a noticed refuel - belongs to the energy
that is open; a car with one energy has the page as it always was."""

import re
from datetime import UTC, datetime

from tests.test_web import allow_online, slug

from carassistant import charge_detect, connectors, db, energy, refuel_detect, stations


def _no_network(monkeypatch):
    """A search that was pressed finds nothing - and asks no server."""
    monkeypatch.setattr(stations, "nearby_charge", lambda lat, lon, radius, source, sort, min_kw=0, plug="": ([], "osm"))
    monkeypatch.setattr(stations, "nearby", lambda lat, lon, radius, fuel, source, sort: ([], source))


def _car(client, name, first, second=None, **fields):
    r = client.post("/vehicles", data={"name": name, "fuel_type": first, "fuel2_type": second or "", "odometer": "50000"})
    assert r.status_code == 303, r.text
    with db.tx() as conn:
        vid = conn.execute("SELECT MAX(id) FROM vehicles").fetchone()[0]
        for key, value in fields.items():
            conn.execute(f"UPDATE vehicles SET {key} = ? WHERE id = ?", (value, vid))
    return vid


def _entry(vid, day, km, amount, kind, price=None, station=None):
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_per_unit, price_total, full_tank, station, fuel_kind) VALUES(?,?,?,?,?,?,1,?,?)",
            (vid, day, km, amount, price, round(amount * price, 2) if price else None, station, kind),
        )


def _tabs(page):
    """The tab bar under the page header: ``[(address, title, is open)]`` - empty for a page without one."""
    nav = re.search(r'<nav class="seg-tabs[^"]*" aria-label="[^"]*">((?:(?!</nav>).)*)</nav>\s*<div class="notice-slot"', page, re.S)
    if nav is None:
        return []
    return [
        (href, title, cls == "on") for href, cls, title in re.findall(r'<a href="([^"]*)" class="([^"]*)" title="([^"]*)"', nav.group(1))
    ]


# ------------------------------------------------------------------ the helpers of energy.py


def test_the_energies_of_a_car_in_the_order_of_the_page():
    both = energy.kinds({"fuel_type": "petrol", "fuel2_type": "electric"})
    assert [(e["kind"], e["fuel"], e["electric"], e["unit"]) for e in both] == [
        ("main", "petrol", False, "L"),
        ("second", "electric", True, "kWh"),
    ]
    assert [e["fuel"] for e in energy.kinds({"fuel_type": "cng", "fuel2_type": "petrol"})] == ["cng", "petrol"]
    assert energy.kinds({"fuel_type": "diesel", "fuel2_type": None})[0]["unit"] == "L" and len(energy.kinds({"fuel_type": "electric"})) == 1


def test_which_energy_is_the_electricity_and_which_is_in_a_tank():
    cases = {  # (first, second): (the electricity is ..., the tank is ...)
        ("petrol", None): (None, "main"),
        ("petrol", "electric"): ("second", "main"),  # a plug-in hybrid
        ("diesel", "lpg"): (None, "main"),
        ("electric", None): ("main", None),
        ("electric", "petrol"): ("main", "second"),  # a range extender
        ("hybrid", "electric"): ("second", "main"),  # an older hybrid with a plug
        ("hybrid", None): ("main", "main"),  # an older hybrid without: its charges always went into the one list
    }
    for (first, second), (charged, tank) in cases.items():
        car = {"fuel_type": first, "fuel2_type": second}
        assert (energy.electric_kind(car), energy.tank_kind(car)) == (charged, tank), (first, second)
    assert (
        energy.unit_for("electric") == "kWh"
        and energy.unit_for("cng") == "kg"
        and energy.unit_for("petrol") == "L"
        and energy.unit_for(None) == "L"
    )
    assert energy.kind_unit({"fuel_type": "petrol", "fuel2_type": "electric"}, "second") == "kWh"
    assert energy.kind_unit({"fuel_type": "petrol", "fuel2_type": "electric"}, "main") == "L"


# ------------------------------------------------------------------ the page


def test_a_car_with_one_energy_has_no_tabs_and_no_kind_in_its_form(client):
    vid = _car(client, "Plain", "diesel")
    page = client.get(f"/v/{slug(vid)}/fuel").text
    assert not _tabs(page) and 'name="fuel_kind"' not in page and "kind=second" not in page
    assert "Fuel & charging" not in page and "<h1>" in page


def test_a_plug_in_hybrid_has_a_tab_for_the_fuel_and_one_for_the_charging(client):
    vid = _car(client, "Hybrid", "petrol", "electric")
    me = slug(vid)
    first = client.get(f"/v/{me}/fuel").text
    assert _tabs(first) == [(f"/v/{me}/fuel", "Fuel", True), (f"/v/{me}/fuel?kind=second", "Charging", False)]
    assert "Fuel &amp; charging" in first  # the page is about both
    second = client.get(f"/v/{me}/fuel?kind=second").text
    assert _tabs(second) == [(f"/v/{me}/fuel", "Fuel", False), (f"/v/{me}/fuel?kind=second", "Charging", True)]


def test_the_tab_has_the_words_and_the_unit_of_its_energy(client):
    vid = _car(client, "Hybrid", "petrol", "electric")
    fuel = client.get(f"/v/{vid}/fuel").text
    charge = client.get(f"/v/{vid}/fuel?kind=second").text
    assert 'name="fuel_kind" value="main"' in fuel and "Amount (L)" in fuel and "Filled up completely" in fuel
    assert 'name="fuel_kind" value="second"' in charge and "Energy (kWh)" in charge and "Charged completely" in charge
    assert "Amount (L)" not in charge and "Energy (kWh)" not in fuel
    assert "No fill-ups yet" in fuel and "No charging sessions yet" in charge  # the empty page says it in the words of the tab


def test_each_tab_lists_only_the_entries_of_its_energy(client):
    vid = _car(client, "Hybrid", "petrol", "electric")
    _entry(vid, "2026-01-10", 1000, 40.0, "main", 1.8, "Petrol Pump")
    _entry(vid, "2026-01-12", 1100, 11.5, "second", 0.3, "Home Wallbox")
    _entry(vid, "2026-01-20", 1500, 35.0, "main", 1.7, "Other Pump")
    fuel = client.get(f"/v/{vid}/fuel").text
    charge = client.get(f"/v/{vid}/fuel?kind=second").text
    assert "Petrol Pump" in fuel and "Other Pump" in fuel and "Home Wallbox" not in fuel
    assert "Home Wallbox" in charge and "Petrol Pump" not in charge
    assert "40,0 L" in fuel.replace(".", ",") or "40.0 L" in fuel
    assert "11.5 kWh" in charge and "kWh" not in re.sub(r"[^>]*Energy \(kWh\)[^<]*", "", fuel)  # nothing in kWh on the petrol tab


def test_an_entry_is_typed_and_kept_in_the_unit_of_its_energy_and_goes_back_to_its_tab(client):
    """The litres are shown in gallons by a server in US units; the kilowatt hours are not - so 12 typed on the charging tab are 12 kWh, never 45 litres."""
    vid = _car(client, "Hybrid", "petrol", "electric")
    client.post("/settings/units", data={"units": "us", "currency": "USD"})
    base = {"date": "2026-01-01", "odometer_km": "10000", "price_total": "5", "full_tank": "1"}
    charge = client.post(f"/v/{vid}/fuel", data={**base, "amount": "12", "fuel_kind": "second"}, follow_redirects=False)
    assert charge.status_code == 303 and "/fuel?kind=second&m=saved" in charge.headers["location"]  # back on the tab where it was typed
    fuel = client.post(f"/v/{vid}/fuel", data={**base, "amount": "10", "fuel_kind": "main"}, follow_redirects=False)
    assert fuel.status_code == 303 and "kind=second" not in fuel.headers["location"]
    with db.tx() as conn:
        rows = {r["fuel_kind"]: r["amount"] for r in conn.execute("SELECT fuel_kind, amount FROM fuel WHERE vehicle_id = ?", (vid,))}
    assert rows["second"] == 12 and round(rows["main"], 3) == 37.854  # kWh as typed; 10 gallons are 37.854 litres
    shown = client.get(f"/v/{vid}/fuel?kind=second").text
    assert "Energy (kWh)" in shown and 'value="12.0"' in shown and "12.0 kWh" in shown


def test_a_form_that_comes_back_with_an_error_stays_on_its_tab(client):
    vid = _car(client, "Hybrid", "petrol", "electric")
    r = client.post(f"/v/{vid}/fuel", data={"odometer_km": "10", "amount": "12", "fuel_kind": "second"})  # no date
    assert r.status_code == 400 and _tabs(r.text)[1][2] and 'name="fuel_kind" value="second"' in r.text


def test_deleting_an_entry_goes_back_to_the_tab_it_stood_on(client):
    vid = _car(client, "Hybrid", "petrol", "electric")
    _entry(vid, "2026-01-12", 1100, 11.5, "second", 0.3)
    with db.tx() as conn:
        row_id = conn.execute("SELECT id FROM fuel WHERE vehicle_id = ?", (vid,)).fetchone()[0]
    r = client.post(f"/v/{vid}/fuel/{row_id}/delete", follow_redirects=False)
    assert r.status_code == 303 and "kind=second" in r.headers["location"]


def test_an_entry_that_is_opened_opens_the_tab_of_its_energy(client):
    vid = _car(client, "Hybrid", "petrol", "electric")
    _entry(vid, "2026-01-12", 1100, 11.5, "second", 0.3, "Home Wallbox")
    with db.tx() as conn:
        row_id = conn.execute("SELECT id FROM fuel WHERE vehicle_id = ?", (vid,)).fetchone()[0]
    page = client.get(f"/v/{vid}/fuel?edit={row_id}").text  # (a link of a message or of a card does not know the tab)
    assert _tabs(page)[1][2] and "Home Wallbox" in page


def test_a_car_with_one_energy_cannot_book_on_a_second_one(client):
    vid = _car(client, "Plain", "diesel")
    client.post(f"/v/{vid}/fuel", data={"date": "2026-01-01", "odometer_km": "10", "amount": "12", "fuel_kind": "second"})
    with db.tx() as conn:
        assert conn.execute("SELECT fuel_kind FROM fuel WHERE vehicle_id = ?", (vid,)).fetchone()[0] == "main"


def test_a_range_extender_is_charged_first_and_filled_second(client):
    vid = _car(client, "Extender", "electric", "petrol")
    first = client.get(f"/v/{vid}/fuel").text
    assert [(t, on) for _h, t, on in _tabs(first)] == [("Charging", True), ("Fuel", False)]
    second = client.get(f"/v/{vid}/fuel?kind=second").text
    assert (
        "Amount (L)" in second and "Filled up completely" in second and 'name="fuel_kind" value="second"' in second
    )  # the petrol tank is the second energy
    assert "Energy (kWh)" in first and "Charged completely" in first


def test_two_fuels_are_tabs_named_by_their_fuel(client):
    vid = _car(client, "Gas car", "petrol", "lpg")
    assert [t for _h, t, _on in _tabs(client.get(f"/v/{vid}/fuel").text)] == ["Petrol", "LPG"]
    gas = client.get(f"/v/{vid}/fuel?kind=second").text
    assert "Amount (L)" in gas and "Fuel &amp; charging" not in gas  # petrol and gas are both filled up: no charging in the title


# ------------------------------------------------------------------ the search follows the tab


def test_the_search_is_for_the_energy_that_is_open(client, monkeypatch):
    allow_online()  # (the search loads from the internet: only with the permission)
    _no_network(monkeypatch)
    vid = _car(client, "Hybrid", "petrol", "electric", plug_ac="type2")
    fuel = client.get(f"/v/{vid}/fuel").text
    charge = client.get(f"/v/{vid}/fuel?kind=second").text
    assert "Fuel stations" in fuel and "Charging station search" not in fuel
    assert "Charging station search" in charge and "Fuel stations" not in charge
    assert (
        "<h2>Fuel stations</h2>" in fuel and "<h2>Charging stations</h2>" in charge
    )  # one short word as the title: the sort tabs keep the top right
    found_fuel = client.get(f"/v/{vid}/fuel?go=1&lat=50.0&lon=8.0").text
    assert (
        'title="Distance"' in found_fuel and 'title="Price"' in found_fuel
    )  # on a phone the tabs show the symbol alone: the word is the tooltip
    assert (
        'name="kind" value="second"' in charge and 'name="kind"' not in fuel.split('id="stform"')[1].split("</form>")[0]
    )  # the form of the search keeps the tab
    found = client.get(f"/v/{vid}/fuel?kind=second&go=1&lat=50.0&lon=8.0").text
    assert "Plugs of your car: Type 2." in found  # the plugs are the ones of the car
    diesel = _car(client, "Diesel hybrid", "diesel", "electric")
    assert "stn-card" in client.get(f"/v/{diesel}/fuel").text


def test_the_links_of_the_search_keep_the_tab(client, monkeypatch):
    allow_online()  # (the search loads from the internet: only with the permission)
    _no_network(monkeypatch)
    vid = _car(client, "Hybrid", "petrol", "electric")
    page = client.get(f"/v/{vid}/fuel?kind=second&go=1&lat=50.0&lon=8.0").text
    assert re.search(r'href="[^"]*go=1[^"]*kind=second', page)  # the sort and the filters of the charging points
    fuel = client.get(f"/v/{vid}/fuel?go=1&lat=50.0&lon=8.0&sort=price").text
    assert "kind=second" not in fuel.split('id="stform"')[1]  # the first tab has none
    gas = _car(client, "Extender", "electric", "petrol")
    tank = client.get(f"/v/{gas}/fuel?kind=second&go=1&lat=50.0&lon=8.0&sort=price").text
    assert re.search(r"sort=distance[^\"]*kind=second", tank)  # the fuel search of the second tab: its sort links stay on it


def test_nobody_searches_gas_stations(client):
    """No open source knows the stations of autogas or natural gas: the tab of a gas has no search (and no cog for it) instead of a search of petrol."""
    allow_online()  # (the search loads from the internet: only with the permission)
    vid = _car(client, "Gas car", "petrol", "lpg")
    assert 'id="stform"' in client.get(f"/v/{vid}/fuel").text
    gas = client.get(f"/v/{vid}/fuel?kind=second").text
    assert 'id="stform"' not in gas and 'data-toggle-panel="#fuel-settings"' not in gas


def test_the_wallbox_and_the_charges_are_on_the_charging_tab_only(client):
    vid = _car(client, "Hybrid", "petrol", "electric", battery_kwh=14.1)
    with db.tx() as conn:
        for key, value in (("charging", "yes"), ("charge_power_kw", "7.4"), ("battery_pct", "40"), ("charge_state", "charging")):
            connectors._store(conn, vid, key, value)
    fuel, charge = client.get(f"/v/{vid}/fuel").text, client.get(f"/v/{vid}/fuel?kind=second").text
    assert "wb-ring" in charge and "wb-ring" not in fuel  # the card of the wallbox: only where the car is charged


# ------------------------------------------------------------------ what the car notices by itself


def _old(vid, minutes=45):
    from datetime import timedelta

    with db.tx() as conn:
        conn.execute(
            "UPDATE charge_sessions SET started = ? WHERE vehicle_id = ? AND ended IS NULL",
            ((datetime.now(UTC) - timedelta(minutes=minutes)).isoformat(timespec="seconds"), vid),
        )


def _charge(vid, kwh="7.4"):
    with db.tx() as conn:
        connectors._store(conn, vid, "charging", "yes")
        connectors._store(conn, vid, "charge_session_kwh", kwh)
    _old(vid)
    with db.tx() as conn:
        connectors._store(conn, vid, "charging", "no")


def test_a_charge_of_a_plug_in_hybrid_is_an_entry_of_its_second_energy(client):
    vid = _car(client, "Hybrid", "petrol", "electric", battery_kwh=14.1)
    _charge(vid)
    with db.tx() as conn:
        (row,) = conn.execute("SELECT fuel_kind, amount, auto_kind FROM fuel WHERE vehicle_id = ?", (vid,)).fetchall()
        assert (row["fuel_kind"], row["amount"], row["auto_kind"]) == ("second", 7.4, "charge")
        assert charge_detect.sessions(conn, vid)  # ... and the session is there for the charging tab
    assert "7.4 kWh" in client.get(f"/v/{vid}/fuel?kind=second").text and "7.4 kWh" not in client.get(f"/v/{vid}/fuel").text


def test_a_charge_of_an_electric_car_stays_an_entry_of_its_first_energy(client):
    vid = _car(client, "Volt", "electric", battery_kwh=60.0)
    _charge(vid)
    with db.tx() as conn:
        assert conn.execute("SELECT fuel_kind FROM fuel WHERE vehicle_id = ?", (vid,)).fetchone()[0] == "main"


def test_a_car_that_cannot_be_charged_has_no_charging_session(client):
    vid = _car(client, "Petrol", "petrol")
    _charge(vid)
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM fuel WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0


def test_a_refuel_is_an_entry_of_the_energy_that_is_in_a_tank(client):
    hybrid = _car(client, "Hybrid", "petrol", "electric", tank_l=40)
    extender = _car(client, "Extender", "electric", "petrol", tank_l=9)
    for vid in (hybrid, extender):
        with db.tx() as conn:
            connectors._store(conn, vid, "fuel_level", "10")
            connectors._store(conn, vid, "fuel_level", "90")
    with db.tx() as conn:
        assert (
            conn.execute("SELECT fuel_kind FROM fuel WHERE vehicle_id = ?", (hybrid,)).fetchone()[0] == "main"
        )  # the tank of a plug-in hybrid is its first energy
        assert (
            conn.execute("SELECT fuel_kind FROM fuel WHERE vehicle_id = ?", (extender,)).fetchone()[0] == "second"
        )  # the petrol of a range extender its second
        assert [t["kind"] for t in refuel_detect.todo(conn, extender)] == ["second"]


def test_the_reminder_of_a_noticed_charge_stands_on_the_charging_tab(client):
    vid = _car(client, "Hybrid", "petrol", "electric", battery_kwh=14.1)
    with db.tx() as conn:
        connectors._store(conn, vid, "battery_pct", "20")
        connectors._store(conn, vid, "charging", "yes")
        connectors._store(conn, vid, "charge_power_kw", "3.6")
        connectors._store(conn, vid, "battery_pct", "80")
    _old(vid)
    with db.tx() as conn:
        connectors._store(conn, vid, "charging", "no")
        assert [t["kind"] for t in refuel_detect.todo(conn, vid)] == ["second"]
    fuel, charge = client.get(f"/v/{vid}/fuel").text, client.get(f"/v/{vid}/fuel?kind=second").text
    assert "Charging noticed" in charge and "Charging noticed" not in fuel
    assert "kind=second&amp;edit=" in charge  # the button leads to the entry ON that tab


def test_the_charging_tab_is_one_card_of_figures_and_ONE_list_of_charges_with_what_the_car_saw(client):
    import re

    from carassistant import db
    from conftest import demo_car

    vid = demo_car(client, phev=True)
    page = client.get(f"/v/{vid}/fuel?kind=second").text
    assert (
        'id="charge-stats"' in page and page.count('class="card fuel-stats') == 1 and "<dt>Charges</dt>" not in page
    )  # ONE card: the figures of the entries are part of it
    assert (
        "Electricity (plug)" in page and "last 30 days" not in page
    )  # like the card of the fill-ups: the name of the energy, over all the charges
    assert "data-viewtab" not in page and "data-viewpane" not in page and 'id="charge-sessions"' not in page  # no second list, no tabs
    assert (
        page.index('id="stations"') < page.index('id="charge-stats"') < page.index('class="rec-grid fuel-grid"')
    )  # search, figures, the list
    with db.tx() as conn:
        linked = conn.execute("SELECT COUNT(*) FROM charge_sessions WHERE vehicle_id = ? AND fuel_id IS NOT NULL", (vid,)).fetchone()[0]
        total = conn.execute("SELECT COUNT(*) FROM charge_sessions WHERE vehicle_id = ?", (vid,)).fetchone()[0]
    assert linked == total > 20  # every charge of the car is booked as an entry (the demo does what the detection does)
    cards = re.findall(r'<article class="rec rcpt[" ].*?</article>', page, re.S)
    seen = [c for c in cards if re.search(r"\d\d:\d\d [-–] \d\d:\d\d \(", c) and re.search(r"\d+ → \d+ %", c)]
    assert len(seen) >= 8  # the charges of the car show their time, their levels and their power in the card of the entry
    assert "data-viewtab" not in client.get(f"/v/{vid}/fuel").text
