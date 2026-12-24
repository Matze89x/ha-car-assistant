"""The energy of a car (first and second) is chosen ONCE, when the car is created, and cannot be changed afterwards.

* Creating a car: nothing is preselected and BOTH questions have to be answered (the second with "None" when the car has only one); the server refuses anything else.
* A car that has its energy is LOCKED: the form shows the tiles dimmed and disabled, and what is sent for them is ignored.
* A car of before that only has the old default (petrol, no second energy) is open: the person has to decide it - once.
* What is shown follows from the energy: the plugin for Home Assistant offers AdBlue to a diesel, the battery and the wallbox to a car that is charged ...
"""

import io
import json
import re
import sqlite3
import zipfile

from tests.test_web import create_vehicle, slug

from carassistant import db, energy, habridge, i18n, vehiclebackup
from carassistant import habridge_slots as cat

PICK = re.compile(r'<input form="vform" type="radio" name="(fuel_type|fuel2_type)" value="([^"]*)"([^>]*)>')


def _radios(html):
    """``{(group, value): the attributes of the radio}`` of the energy tiles of the vehicle form."""
    return {(m[1], m[2]): m[3] for m in PICK.finditer(html)}


def _row(vid):
    with db.tx() as conn:
        return dict(conn.execute("SELECT fuel_type, fuel2_type, energy_locked FROM vehicles WHERE id = ?", (vid,)).fetchone())


def _count():
    with db.tx() as conn:
        return conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0]


# ---- the database: which cars of before are open ---------------------------------------------------------------------------------------------------------


def test_only_the_old_default_of_a_car_of_before_is_left_open():
    """The form used to preselect petrol and "no second energy": a car that has exactly that may never have been chosen (a diesel left on the default would stay wrong
    for good). Every other energy was clicked on purpose and is locked as it is."""
    conn = sqlite3.connect(":memory:")
    for script in db.MIGRATIONS[:82]:
        conn.executescript(script)
    conn.execute("INSERT INTO vehicles(name) VALUES('Default')")  # petrol: the column default
    conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Petrol', 'petrol')")
    conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Diesel', 'diesel')")
    conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Plug', 'electric')")
    conn.execute("INSERT INTO vehicles(name, fuel_type, fuel2_type) VALUES('Gas', 'petrol', 'lpg')")
    conn.execute("INSERT INTO vehicles(name, fuel_type, fuel2_type) VALUES('Phev', 'petrol', 'electric')")
    conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Old hybrid', 'hybrid')")
    conn.executescript(db.MIGRATIONS[82])
    flags = dict(conn.execute("SELECT name, energy_locked FROM vehicles").fetchall())
    assert flags == {"Default": 0, "Petrol": 0, "Diesel": 1, "Plug": 1, "Gas": 1, "Phev": 1, "Old hybrid": 1}


def test_a_new_database_has_the_column_and_a_row_inserted_directly_counts_as_chosen(vehicle, conn):
    assert conn.execute("SELECT energy_locked FROM vehicles WHERE id = ?", (vehicle,)).fetchone()[0] == 1


# ---- creating a car ---------------------------------------------------------------------------------------------------------------------------------------


def test_the_form_of_a_new_car_preselects_nothing_and_asks_for_both(client):
    html = client.get("/vehicles/new").text
    radios = _radios(html)
    assert {k for k in radios if k[0] == "fuel_type"} >= {("fuel_type", "petrol"), ("fuel_type", "diesel"), ("fuel_type", "electric")}
    assert ("fuel2_type", "") in radios  # "None" is a tile like the others ...
    assert not any("checked" in attrs for attrs in radios.values())  # ... and nothing is chosen, not even that
    assert all("required" in attrs and "disabled" not in attrs for attrs in radios.values())
    assert "energy-locked" not in html and i18n.EN["energy.open_notice"] not in html


def test_a_car_needs_both_answers_and_a_pair_that_exists(client):
    assert client.post("/vehicles", data={"name": "A", "fuel2_type": ""}).status_code == 400  # no first energy
    no_second = client.post("/vehicles", data={"name": "B", "fuel_type": "diesel"})
    assert no_second.status_code == 400 and "Choose the second energy" in no_second.text  # "nothing chosen" is not "none"
    assert (
        client.post("/vehicles", data={"name": "C", "fuel_type": "diesel", "fuel2_type": "petrol"}).status_code == 400
    )  # a pair that does not exist
    assert client.post("/vehicles", data={"name": "D", "fuel_type": "steam", "fuel2_type": ""}).status_code == 400
    assert _count() == 0  # none of them left a car behind


def test_a_new_car_is_created_with_its_energies_and_locked(client):
    assert client.post("/vehicles", data={"name": "Plain", "fuel_type": "diesel", "fuel2_type": ""}).status_code == 303
    assert client.post("/vehicles", data={"name": "Plug", "fuel_type": "petrol", "fuel2_type": "electric"}).status_code == 303
    with db.tx() as conn:
        cars = {r["name"]: (r["fuel_type"], r["fuel2_type"], r["energy_locked"]) for r in conn.execute("SELECT * FROM vehicles")}
    assert cars == {"Plain": ("diesel", None, 1), "Plug": ("petrol", "electric", 1)}


# ---- a car that has its energy ----------------------------------------------------------------------------------------------------------------------------


def test_what_is_sent_for_the_energy_of_a_locked_car_is_ignored(client):
    vid = create_vehicle(client, fuel="diesel")
    for sent in (
        {"fuel_type": "electric", "fuel2_type": ""},
        {"fuel_type": "petrol", "fuel2_type": "lpg"},
        {"fuel_type": "diesel", "fuel2_type": "electric"},
        {},  # what the page itself sends: the tiles are disabled
    ):
        assert client.post(f"/v/{slug(vid)}/vehicle", data={"name": "Renamed", **sent}).status_code == 303
        assert _row(vid) == {"fuel_type": "diesel", "fuel2_type": None, "energy_locked": 1}
    with db.tx() as conn:
        assert (
            conn.execute("SELECT name FROM vehicles WHERE id = ?", (vid,)).fetchone()[0] == "Renamed"
        )  # everything else is saved as before


def test_the_form_of_a_locked_car_shows_its_energy_dimmed_and_out_of_reach(client):
    vid = create_vehicle(client, fuel="petrol", second="electric")
    html = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    radios = _radios(html)
    assert all("disabled" in attrs and "required" not in attrs for attrs in radios.values())  # nothing to click, nothing to fill in
    assert [k for k, attrs in radios.items() if "checked" in attrs] == [("fuel_type", "petrol"), ("fuel2_type", "electric")]
    assert (
        html.count("energy-locked") >= 2 and i18n.EN["energy.locked_tip"] in html
    )  # both tiles rows: dimmed, with the reason as a tooltip
    assert i18n.EN["energy.locked_hint"] in html
    assert "the-energy-of-a-car-is-fixed" in html  # the (?) leads to the place of the manual that explains it
    assert i18n.EN["energy.open_notice"] not in html


def _energy_columns(html):
    """The two columns of the compact energy card as ``[(heading, what it shows)]`` - [] when the card is the full choice."""
    card = re.search(r'<div class="season-pick energy-cols">(.*?)</div>\s*</div>\s*<p class="energy-note">', html, re.S)
    if not card:
        return []
    cols = re.findall(r'<span class="tf-l">(.*?)</span>\s*<label class="sp">.*?<b>(.*?)</b>', card.group(1), re.S)
    return [(re.sub(r"<[^>]+>", "", head).strip(), shown.strip()) for head, shown in cols]


def test_a_locked_car_shows_its_energy_in_two_small_columns_with_one_tile_each(client):
    """The card of a car that has its energy is small: "First energy" and "Second energy", ONE tile under each - the choice it was made from is not offered again."""
    html = client.get(f"/v/{slug(create_vehicle(client, fuel='petrol', second='electric'))}/vehicle?mode=form").text
    assert _energy_columns(html) == [("First energy", "Petrol"), ("Second energy", "Electricity (plug)")]
    assert len(_radios(html)) == 2  # one (checked, disabled) radio per energy - not the five and six of the open choice
    assert "fuel-pick" not in html and "vf-fuel" not in html and "Diesel" not in html


def test_a_locked_car_with_one_energy_shows_none_as_chosen(client):
    vid = create_vehicle(client, fuel="diesel")
    html = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    radios = _radios(html)
    assert [k for k, attrs in radios.items() if "checked" in attrs] == [("fuel_type", "diesel"), ("fuel2_type", "")]
    assert _energy_columns(html) == [("First energy", "Diesel"), ("Second energy", i18n.EN["fuel2.none"])]


def test_a_car_with_the_old_hybrid_energy_shows_it_in_the_first_column(client):
    vid = create_vehicle(client, fuel="petrol")
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET fuel_type = 'hybrid' WHERE id = ?", (vid,))
    columns = _energy_columns(client.get(f"/v/{slug(vid)}/vehicle?mode=form").text)
    assert columns == [("First energy", i18n.EN["fuel_type.hybrid"]), ("Second energy", i18n.EN["fuel2.none"])]


def test_a_refused_save_of_a_locked_car_still_shows_its_energy(client):
    vid = create_vehicle(client, fuel="diesel")
    bad = client.post(
        f"/v/{slug(vid)}/vehicle", data={"name": "Broken", "year": "abc", "fuel_type": "electric"}
    )  # a wrong year: the page comes back
    assert bad.status_code == 400
    assert [k for k, attrs in _radios(bad.text).items() if "checked" in attrs] == [("fuel_type", "diesel"), ("fuel2_type", "")]
    assert _row(vid)["fuel_type"] == "diesel"


# ---- a car of before whose energy was never decided -------------------------------------------------------------------------------------------------------


def _open_car(client):
    vid = create_vehicle(client, fuel="petrol")
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET energy_locked = 0 WHERE id = ?", (vid,))  # what the migration does to a car with the old default
    return vid


def test_an_open_car_must_choose_now_and_nothing_is_preselected(client):
    vid = _open_car(client)
    html = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    radios = _radios(html)
    assert not any("checked" in attrs for attrs in radios.values())  # not even the petrol it has in the database
    assert all("required" in attrs and "disabled" not in attrs for attrs in radios.values())
    assert i18n.EN["energy.open_notice"] in html and "energy-locked" not in html
    refused = client.post(f"/v/{slug(vid)}/vehicle", data={"name": "My Car"})  # saving without a choice is refused ...
    assert refused.status_code == 400 and _row(vid)["energy_locked"] == 0
    one_half = client.post(f"/v/{slug(vid)}/vehicle", data={"name": "My Car", "fuel_type": "diesel"})  # ... and so is half of it
    assert one_half.status_code == 400 and _row(vid)["energy_locked"] == 0


def test_an_open_car_is_locked_by_the_choice_and_keeps_it(client):
    vid = _open_car(client)
    assert client.post(f"/v/{slug(vid)}/vehicle", data={"name": "My Car", "fuel_type": "diesel", "fuel2_type": ""}).status_code == 303
    assert _row(vid) == {"fuel_type": "diesel", "fuel2_type": None, "energy_locked": 1}
    client.post(f"/v/{slug(vid)}/vehicle", data={"name": "My Car", "fuel_type": "electric", "fuel2_type": ""})  # too late now
    assert _row(vid)["fuel_type"] == "diesel"
    assert i18n.EN["energy.open_notice"] not in client.get(f"/v/{slug(vid)}/vehicle?mode=form").text


def test_an_open_car_is_told_on_its_home_and_on_its_passport_until_it_chooses(client):
    open_id, locked_id = _open_car(client), create_vehicle(client, "Chosen car", "diesel")
    assert i18n.EN["energy.open_home"] in client.get(f"/v/{slug(open_id)}").text
    assert i18n.EN["energy.open_notice"] in client.get(f"/v/{slug(open_id)}/vehicle").text
    assert i18n.EN["energy.open_home"] not in client.get(f"/v/{slug(locked_id)}").text
    assert i18n.EN["energy.open_notice"] not in client.get(f"/v/{slug(locked_id)}/vehicle").text
    client.post(f"/v/{slug(open_id)}/vehicle", data={"name": "My Car", "fuel_type": "petrol", "fuel2_type": ""})
    assert i18n.EN["energy.open_home"] not in client.get(f"/v/{slug(open_id)}").text


# ---- the backup of a car ---------------------------------------------------------------------------------------------------------------------------------


def _without_the_flag(data: bytes) -> bytes:
    """A backup as an older version wrote it: the car row has no ``energy_locked``."""
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as zin, zipfile.ZipFile(out, "w") as zout:
        for item in zin.infolist():
            raw = zin.read(item.filename)
            if item.filename == "vehicle.json":
                doc = json.loads(raw)
                doc["vehicle"].pop("energy_locked")
                raw = json.dumps(doc).encode()
            zout.writestr(item, raw)
    return out.getvalue()


def test_a_backup_from_before_the_lock_keeps_a_chosen_energy_and_reopens_the_old_default(client):
    petrol, diesel = create_vehicle(client, "Old petrol", "petrol"), create_vehicle(client, "Old diesel", "diesel")
    with db.tx() as conn:
        backups = {vid: _without_the_flag(vehiclebackup.export(conn, vid)) for vid in (petrol, diesel)}
        conn.execute("DELETE FROM vehicles")
    flags = {}
    for vid, data in backups.items():
        with db.tx() as conn:
            new = vehiclebackup.restore(conn, data)
            flags[vid] = _row_of(conn, new)
    assert flags[petrol] == ("petrol", None, 0)  # the old default: the person decides once
    assert flags[diesel] == ("diesel", None, 1)


def _row_of(conn, vid):
    r = conn.execute("SELECT fuel_type, fuel2_type, energy_locked FROM vehicles WHERE id = ?", (vid,)).fetchone()
    return (r["fuel_type"], r["fuel2_type"], r["energy_locked"])


def test_a_backup_of_today_carries_the_lock(client):
    vid = create_vehicle(client, "Today", "petrol")
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
        new = vehiclebackup.restore(conn, data)
        assert _row_of(conn, new) == ("petrol", None, 1)  # decided in the car it came from, decided in the copy


# ---- what the energy has: the helpers and the plugin for Home Assistant ----------------------------------------------------------------------------------


CARS = {
    "diesel": {"fuel_type": "diesel", "fuel2_type": None, "energy_locked": 1},
    "petrol": {"fuel_type": "petrol", "fuel2_type": None, "energy_locked": 1},
    "electric": {"fuel_type": "electric", "fuel2_type": None, "energy_locked": 1},
    "plug-in diesel": {"fuel_type": "diesel", "fuel2_type": "electric", "energy_locked": 1},
    "plug-in petrol": {"fuel_type": "petrol", "fuel2_type": "electric", "energy_locked": 1},
    "range extender": {"fuel_type": "electric", "fuel2_type": "petrol", "energy_locked": 1},
    "bi-fuel": {"fuel_type": "petrol", "fuel2_type": "lpg", "energy_locked": 1},
    "old hybrid": {"fuel_type": "hybrid", "fuel2_type": None, "energy_locked": 1},
    "open": {"fuel_type": "petrol", "fuel2_type": None, "energy_locked": 0},
}


def _slots_of(car):
    return {key for key, slot in cat.BY_KEY.items() if habridge.relevant(slot, car, {})}


def test_has_says_what_a_car_with_this_energy_has():
    got = {name: (energy.has(car, "tank"), energy.has(car, "electric"), energy.has(car, "diesel")) for name, car in CARS.items()}
    assert got == {
        "diesel": (True, False, True),
        "petrol": (True, False, False),
        "electric": (False, True, False),
        "plug-in diesel": (True, True, True),
        "plug-in petrol": (True, True, False),
        "range extender": (True, True, False),  # the petrol tank of an electric car with a small engine
        "bi-fuel": (True, False, False),
        "old hybrid": (True, True, True),  # it does not say what it burns: nothing is hidden by mistake
        "open": (True, True, True),  # an energy that is not decided yet hides nothing
    }


def test_the_slots_of_the_plugin_follow_the_energy():
    always = {"odometer_km", "range_km", "battery_12v_v", "doors", "tyre_fl", "position", "service_due_days", "coolant_temp_c"}
    tank = {"fuel_level_pct", "fuel_amount", "consumption_l_100km", "oil_level_pct", "oil_warning", "oil_change_due_km"}
    charge = {
        "battery_pct",
        "charging",
        "plugged",
        "charge_power_kw",
        "electric_range_km",
        "consumption_kwh_100km",
        "charge_state",
        "wb_start",
        "charge_total_kwh",
    }
    diesel = {
        "adblue_level_pct",
        "adblue_range_km",
        "dpf_soot_g",
        "dpf_regen_km_since",
        "dpf_regen_h_since",
        "dpf_regen_aborted",
        "oil_ash_g",
    }
    for name, car in CARS.items():
        got = _slots_of(car)
        assert always <= got, name
    assert tank | diesel <= _slots_of(CARS["diesel"]) and not charge & _slots_of(CARS["diesel"])
    assert tank <= _slots_of(CARS["petrol"]) and not (charge | diesel) & _slots_of(CARS["petrol"])  # no AdBlue for a petrol car
    assert charge <= _slots_of(CARS["electric"]) and not (tank | diesel) & _slots_of(CARS["electric"])  # no tank, no oil, no AdBlue
    assert tank | charge | diesel <= _slots_of(CARS["plug-in diesel"])
    assert tank | charge <= _slots_of(CARS["plug-in petrol"]) and not diesel & _slots_of(CARS["plug-in petrol"])
    assert tank | charge | diesel <= _slots_of(CARS["old hybrid"]) and _slots_of(CARS["open"]) == set(cat.BY_KEY)


def test_a_slot_that_is_bound_stays_even_when_the_energy_has_no_use_for_it():
    adblue = cat.BY_KEY["adblue_level_pct"]
    assert not habridge.relevant(adblue, CARS["electric"], {})
    assert habridge.relevant(
        adblue, CARS["electric"], {"adblue_level_pct": {"entity": "sensor.x"}}
    )  # the person bound it: it is not taken away
    door = cat.BY_KEY["doors"]
    assert habridge.relevant(door, CARS["electric"], {})  # a slot that is for every car is not touched


def _plugin_page(client, fuel, second=""):
    from tests.test_habridge import install

    vid, pk = install(client, fuel=fuel, second=second)
    return client.get(f"/v/{vid}/plugins/{pk}/settings").text


def _rows_of(page, group):
    """The names of the entity fields inside ONE group of the page of the plugin (empty when the group is not drawn)."""
    start = page.find(f'id="{group}"')
    if start < 0:
        return set()
    return set(re.findall(r'name="e\.([a-z_0-9]+)"', page[start : page.index("</details>", start)]))


def test_the_page_of_the_plugin_offers_only_what_the_energy_has(client):
    diesel = _plugin_page(client, "diesel")
    assert 'option value="adblue_level_pct"' in diesel and 'option value="fuel_level_pct"' in diesel
    assert 'option value="battery_pct"' not in diesel and 'option value="charging"' not in diesel
    assert 'option value="wb_' not in diesel  # every row of the wallbox needs a car that is charged: the group is gone, not drawn empty
    assert 'option value="battery_12v_v"' in diesel  # the 12 V battery is for every car
    electric = _plugin_page(client, "electric")
    assert (
        'option value="battery_pct"' in electric and 'option value="wb_' in electric and 'option value="battery_12v_v"' in electric
    )  # (the 12 V battery is for every car)
    assert (
        'option value="adblue_level_pct"' not in electric
        and 'option value="fuel_level_pct"' not in electric
        and 'option value="oil_level_pct"' not in electric
    )
    petrol = _plugin_page(client, "petrol")
    assert 'option value="fuel_level_pct"' in petrol and 'option value="adblue_level_pct"' not in petrol
