"""The scenario player and the 'just have a look' flow: a demo car from the standard source, run by a plugin through the normal interface."""

import io
import json
import random
import zipfile
from pathlib import Path

import pytest

from carassistant import addons, connectors, db, simulator, sources, vehiclebackup
from conftest import demo_car

SCENARIO = {
    "interval_s": 5,
    "timelapse": 12,
    "places": [
        {"name": "A", "lat": 52.52, "lon": 13.405},
        {"name": "B", "lat": 52.5, "lon": 13.438},
        {"name": "C", "lat": 52.43, "lon": 13.64},
    ],
    "cycle": [["parked", 3], ["enter", 1], ["start", 1], ["drive", 8], ["stop", 1], ["leave", 1]],
    "fuel": {"pct_per_km": 0.1, "km_per_pct": 10},
    "electric": {
        "pct_per_km": 0.27,
        "km_per_pct": 5.2,
        "charge_below_pct": 40,
        "charge_step_pct": 9,
        "charge_limit_pct": 80,
        "charge_kw": 11,
    },
    "warnings": [{"code": "washer_fluid", "text": "Washer fluid low"}],
}
PLUGIN = {"id": "demo-connector", "kind": "plugin", "name": "Demo connector", "version": "1", "settings": [], "simulation": SCENARIO}


def _demo_zip(client, electric=False):
    """A demo car backup as the standard source offers it: the plugin is asked for (status missing), not part of the file."""
    vid = demo_car(client, electric)
    with db.tx() as conn:
        raw = vehiclebackup.export(conn, vid)
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
    doc = json.loads(zipfile.ZipFile(io.BytesIO(raw)).read("vehicle.json"))
    doc["vehicle"]["name"] = "Demo Electric" if electric else "Demo Diesel"
    for entry in doc["addons"]:
        entry["source_url"] = sources.DEFAULT_URL
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("vehicle.json", json.dumps(doc))
    return out.getvalue()


@pytest.fixture()
def standard_source(client, monkeypatch):
    files = {
        "vehicles/index.json": json.dumps(
            {"vehicles": [{"id": "demo-diesel", "name": "Demo Diesel"}, {"id": "demo-electric", "name": "Demo Electric"}]}
        ).encode(),
        "vehicles/demo-diesel.zip": _demo_zip(client, False),
        "vehicles/demo-electric.zip": _demo_zip(client, True),
        "plugins/index.json": json.dumps({"packages": [{"id": "demo-connector", "name": "Demo connector", "version": "1"}]}).encode(),
        "plugins/demo-connector/plugin.json": json.dumps(PLUGIN).encode(),
    }

    def fake_http(url, headers, check_host, limit=0):
        for path, body in files.items():
            if url.endswith("/" + path):
                return body
        raise sources.SourceError("err.src_missing")

    monkeypatch.setattr(sources, "_http", fake_http)
    return files


def test_scenario_is_cleaned_and_bounded():
    assert (
        simulator.clean_scenario(None) is None and simulator.clean_scenario({"places": [{"name": "x", "lat": 1, "lon": 1}]}) is None
    )  # needs 2 places
    scn = simulator.clean_scenario({**SCENARIO, "interval_s": 9999, "timelapse": -5, "evil": "x", "cycle": [["fly", 3], ["drive", 2]]})
    assert scn["interval_s"] == 60 and scn["timelapse"] == 1 and "evil" not in scn and scn["cycle"] == [["drive", 2]]
    assert addons.parse_package(json.dumps(PLUGIN).encode())["simulation"]["interval_s"] == 5  # a manifest carries its scenario


def test_a_full_cycle_goes_through_the_normal_interface(client):
    vid = demo_car(client)
    with db.tx() as conn:
        token = connectors.create_token(conn, "Demo connector", vid)
    h = {"Authorization": f"Bearer {token}"}
    scn = simulator.clean_scenario(SCENARIO)
    km0 = None
    rnd = random.Random(1)
    phases = []
    for _ in range(sum(n for _, n in scn["cycle"])):
        with db.tx() as conn:
            if km0 is None:
                km0 = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'fuel_level'", (vid,)).fetchone()["value"]
            phase, data = simulator.step(conn, vid, scn, rnd)
        phases.append(phase)
        if data:  # exactly what a plugin does: POST with its token
            assert client.post(f"/api/v1/vehicles/{vid}/data", json=data, headers=h).status_code == 200, (phase, data)
    assert list(dict.fromkeys(phases)) == [p for p, _ in scn["cycle"]]
    with db.tx() as conn:
        live = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM live WHERE vehicle_id = ?", (vid,))}
    assert live["locked"] == "locked" and live["ignition"] == "off"
    assert client.get(f"/v/{vid}").text.count("data-live-poll") == 1  # a car with a connector refreshes itself


def test_an_electric_car_plugs_in_when_its_battery_is_low(client):
    vid = demo_car(client, electric=True)
    with db.tx() as conn:
        token = connectors.create_token(conn, "Demo connector", vid)
        conn.execute("UPDATE live SET value = '30' WHERE vehicle_id = ? AND key = 'fuel_level'", (vid,))
    h = {"Authorization": f"Bearer {token}"}
    scn = simulator.clean_scenario(SCENARIO)
    for _ in range(3):
        with db.tx() as conn:
            _, data = simulator.step(conn, vid, scn, random.Random(3))
        client.post(f"/api/v1/vehicles/{vid}/data", json=data, headers=h)
    with db.tx() as conn:
        seen = {
            k: conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vid, k)).fetchone()["value"]
            for k in ("plugged", "battery_pct")
        }
    assert seen["plugged"] == "no" and float(seen["battery_pct"]) > 30  # charged, then unplugged again
    assert "<span>Charging</span>" in client.get(f"/v/{vid}/e/fuel").text


def _play(client, vid, headers, scn, rnd, steps):
    """The player's steps for one car, every report sent through the interface a plugin uses: [(phase, report), ...]."""
    out = []
    for _ in range(steps):
        with db.tx() as conn:
            phase, data = simulator.step(conn, vid, scn, rnd)
        if data:
            assert client.post(f"/api/v1/vehicles/{vid}/data", json=data, headers=headers).status_code == 200, (phase, data)
        out.append((phase, data))
    return out


def _live(vid, key):
    with db.tx() as conn:
        row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vid, key)).fetchone()
    return float(row["value"]) if row else None


def test_the_player_knows_which_energies_a_car_has(client):
    """An electric car has one level; a car with an electric AND a fuel energy (a plug-in hybrid, a range extender) has two, each on its own."""
    vid = demo_car(client)
    with db.tx() as conn:
        for first, second, expected in (
            ("diesel", None, (False, False)),
            ("electric", None, (True, False)),
            ("petrol", "electric", (False, True)),
            ("electric", "petrol", (False, True)),  # a range extender
            ("hybrid", "electric", (False, True)),  # the old kind 'hybrid'
            ("petrol", "lpg", (False, False)),  # two fuels: no battery to play
            ("hybrid", None, (False, False)),
        ):
            conn.execute("UPDATE vehicles SET fuel_type = ?, fuel2_type = ?, battery_kwh = 14.1 WHERE id = ?", (first, second, vid))
            ev, both, kwh = simulator.energies(conn, vid)
            assert (ev, both) == expected, (first, second) and kwh == 14.1


def test_a_plug_in_hybrid_charges_at_a_plug_and_drives_on_the_battery_before_the_engine(client):
    vid = demo_car(client, phev=True)
    simulator._state.pop(vid, None)  # (the memory of the player belongs to one test: ids repeat)
    with db.tx() as conn:
        token = connectors.create_token(conn, "Demo connector", vid)
        conn.execute("UPDATE live SET value = '30' WHERE vehicle_id = ? AND key = 'battery_pct'", (vid,))
    h = {"Authorization": f"Bearer {token}"}
    scn = simulator.clean_scenario(SCENARIO)
    cycle = sum(n for _, n in scn["cycle"])
    tank = _live(vid, "fuel_level")
    run = _play(client, vid, h, scn, random.Random(1), cycle)
    parked = [data for phase, data in run if phase == "parked"]
    assert [d["plugged"] for d in parked] == [True, True, False]  # plugged in, charging, then unplugged again
    assert [d["battery_pct"] for d in parked] == [60, 90, 100]  # ... a small battery fills fast
    assert all("fuel_level_pct" not in d for d in parked) and parked[0]["charge_power_kw"] == simulator.PLUG_KW  # the tank is not charged
    drives = [data for phase, data in run if phase == "drive"]
    assert (
        len(drives) == 8 and drives[-1]["battery_pct"] < 100 and any("consumption_kwh_100km" in d for d in drives)
    )  # it ran on the battery
    battery = 100.0
    for d in drives:  # a full battery lasts the drive: the engine does not run, the tank stays
        assert d["fuel_level_pct"] == tank and "consumption_l_100km" not in d and d["battery_pct"] <= battery
        assert (
            abs(d["electric_range_km"] - d["battery_pct"] * 14.1 / simulator.KWH_PER_100KM) <= 1 and d["range_km"] >= d["electric_range_km"]
        )
        battery = d["battery_pct"]
    # a battery that is nearly used up (but not low enough to plug in): the engine takes over below the floor, and both levels are reported
    with db.tx() as conn:
        conn.execute("UPDATE live SET value = '41' WHERE vehicle_id = ? AND key = 'battery_pct'", (vid,))
    drives = [data for phase, data in _play(client, vid, h, scn, random.Random(2), cycle) if phase == "drive"]
    assert all(d["battery_pct"] >= simulator.FLOOR_PCT for d in drives) and drives[-1]["battery_pct"] == simulator.FLOOR_PCT
    on_engine = [d for d in drives if d["fuel_level_pct"] < tank - 1e-9]
    assert on_engine and all(d["battery_pct"] == simulator.FLOOR_PCT and "consumption_l_100km" in d for d in on_engine)
    assert (
        _live(vid, "battery_pct") == simulator.FLOOR_PCT
    )  # (the car keeps its tank as a whole number: a short stretch on the engine is not seen there)
    # empty (parked, low): it plugs in again, the second time round too
    again = [data for phase, data in _play(client, vid, h, scn, random.Random(3), cycle) if phase == "parked"]
    assert [d["plugged"] for d in again] == [True, True, False] and again[-1]["battery_pct"] == 95  # 5 -> 35 -> 65 -> 95
    page = client.get(f"/v/{vid}/e/fuel?kind=second").text  # the charging tab of the fuel page
    assert client.get(f"/v/{vid}").status_code == 200 and "kind=second" in page


def test_a_range_extender_is_played_like_a_car_with_two_energies(client):
    vid = demo_car(client, phev=True)
    simulator._state.pop(vid, None)
    with db.tx() as conn:
        token = connectors.create_token(conn, "Demo connector", vid)
        conn.execute("UPDATE vehicles SET fuel_type = 'electric', fuel2_type = 'petrol' WHERE id = ?", (vid,))
    scn = simulator.clean_scenario(SCENARIO)
    run = _play(client, vid, {"Authorization": f"Bearer {token}"}, scn, random.Random(1), sum(n for _, n in scn["cycle"]))
    drive = [data for phase, data in run if phase == "drive"][-1]
    assert {"battery_pct", "fuel_level_pct", "electric_range_km"} <= set(drive)  # the battery and the petrol each on their own


def test_just_have_a_look_asks_first_then_loads_car_and_plugin_from_the_standard_source(client, standard_source):
    assert "/vehicles/demo" in client.get("/vehicles/new").text
    ask = client.post("/vehicles/demo", data={"kind": "combustion"})
    assert ask.status_code == 200 and "/vehicles/demo/load" in ask.text and "GitHub" in ask.text  # nothing went online yet
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0
    res = client.post("/vehicles/demo/load", data={"kind": "combustion"}, follow_redirects=False)
    assert res.status_code == 303 and "/v/demo-diesel" in res.headers["location"]
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
        item = addons.list_for(conn, vid)[0]
        # the plugin came from the source, is switched on, and may be played - an uploaded copy of it never would be
        assert item["addon_id"] == "demo-connector" and item["source_id"] and item["active"] == 1 and simulator.is_playable(item)
        assert [p[0] for p in simulator.playing(conn)] == [vid]
        conn.execute("UPDATE vehicle_addons SET source_id = NULL WHERE id = ?", (item["id"],))
        assert simulator.playing(conn) == []  # not from a source: not played
        conn.execute("UPDATE vehicle_addons SET source_id = ? WHERE id = ?", (item["source_id"], item["id"]))


def test_just_have_a_look_loads_the_plug_in_hybrid_from_the_app_when_the_source_lists_only_two_cars(client, standard_source, monkeypatch):
    """The source on the internet may not have a demo car that this version of the app brings: the app's own copy of the backup is loaded, the plugin
    that plays it still comes from the source."""
    monkeypatch.setattr(sources, "BUNDLE", Path(sources.__file__).parent / "stdsource")  # (the tests normally read only what they fake)
    ask = client.post("/vehicles/demo", data={"kind": "hybrid"})
    assert ask.status_code == 200 and 'name="kind" value="hybrid"' in ask.text  # the question carries the choice on
    res = client.post("/vehicles/demo/load", data={"kind": "hybrid"}, follow_redirects=False)
    assert res.status_code == 303 and "/v/demo-hybrid" in res.headers["location"]
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
        car = conn.execute("SELECT name, fuel_type, fuel2_type FROM vehicles WHERE id = ?", (vid,)).fetchone()
        assert tuple(car) == ("Demo Hybrid", "petrol", "electric")
        item = addons.list_for(conn, vid)[0]
        assert item["addon_id"] == "demo-connector" and item["source_id"] and item["active"] == 1 and simulator.is_playable(item)
        assert [p[0] for p in simulator.playing(conn)] == [vid] and simulator.energies(conn, vid)[1] is True
    page = client.get(f"/v/{vid}/e/fuel").text
    assert "kind=second" in page  # the fuel page of a car with two energies has its two tabs


def test_a_demo_car_that_neither_the_source_nor_the_app_has_is_not_loaded(client, standard_source):
    res = client.post(
        "/vehicles/demo/load", data={"kind": "hybrid"}, follow_redirects=False
    )  # (the tests have no copy of the app unless they ask)
    assert "m=err.demo_missing" in res.headers["location"]
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0


def test_start_stop_on_the_plugin_card_parks_the_car(client, standard_source):
    client.post("/vehicles/demo/load", data={"kind": "electric"})
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
        row = addons.list_for(conn, vid)[0]
        scn = simulator.clean_scenario(row["m"]["simulation"])
        token = simulator._token(conn, vid, simulator.playing(conn)[0][1])  # the player's own token for this plugin
    h = {"Authorization": f"Bearer {token}"}
    with db.tx() as conn:
        _, data = simulator.step(conn, vid, scn)
    assert client.post(f"/api/v1/vehicles/{vid}/data", json=data or {"speed_kmh": 0}, headers=h).status_code == 200
    page = client.get(f"/v/{vid}/plugins").text
    assert (
        "Running" in page and f'/integrations/{row["id"]}/active" checked' in page
    )  # it runs: the state says so and the switch (on) stops it
    client.post(f"/v/{vid}/integrations/{row['id']}/active", data={})  # Stop
    with db.tx() as conn:
        assert simulator.playing(conn) == []
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"speed_kmh": 5}, headers=h).status_code == 401  # a stopped plugin is refused
    page = client.get(f"/v/{vid}/plugins").text
    assert (
        "Stopped" in page and f'/integrations/{row["id"]}/active" checked' not in page
    )  # stopped: the car stands still, the switch (off) starts it again
    client.post(f"/v/{vid}/integrations/{row['id']}/active", data={"active": "1"})  # Start
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"speed_kmh": 5}, headers=h).status_code == 200


def test_just_have_a_look_is_the_only_entry_for_the_demo_cars_and_needs_the_standard_source(client, standard_source):
    client.post("/sources/1/refresh", data={"kind": "plugin"})
    page = client.get("/vehicles/new").text
    assert "/vehicles/demo" in page and "/vehicles/from-source/" not in page  # one entry, not a second list with the same cars
    assert "Demo Electric" not in page
    # the standard source is removed: there is no connection, so the entry goes away and nothing is loaded
    for kind in ("plugin", "integration"):
        client.post("/sources/1/delete", data={"kind": kind})
    assert "/vehicles/demo" not in client.get("/vehicles/new").text
    assert "m=err.demo_missing" in client.post("/vehicles/demo/load", data={"kind": "electric"}, follow_redirects=False).headers["location"]
    with db.tx() as conn:
        assert (
            conn.execute("SELECT COUNT(*) FROM vehicles").fetchone()[0] == 0
            and conn.execute("SELECT COUNT(*) FROM sources").fetchone()[0] == 0
        )


def test_a_car_offered_by_another_source_can_be_restored_from_the_add_page(client, standard_source):
    client.post("/sources", data={"kind": "plugin", "url": "https://github.com/example/own", "name": "Own"})
    page = client.get("/vehicles/new").text
    own = [p for p in ("Demo Electric", "Demo Diesel") if p in page]
    assert own and "/vehicles/from-source/" in page  # a car of another source is listed (the standard source's demo cars are not)
    with db.tx() as conn:
        sid = conn.execute("SELECT id FROM sources WHERE url = 'https://github.com/example/own'").fetchone()["id"]
    import re

    asked = client.post(f"/vehicles/from-source/{sid}/demo-electric", follow_redirects=False)
    assert (
        asked.status_code == 200 and "Fetch and set up the packages" in asked.text
    )  # the car had a plugin that is not installed here: asked
    token = re.search(r'name="token" value="([^"]+)"', asked.text).group(1)
    res = client.post(
        "/vehicles/restore/confirm", data={"token": token, "mode": "new"}, follow_redirects=False
    )  # (without the switch: data only)
    assert res.status_code == 303  # (the very first car of a fresh system goes on with the first-start guide)
    # the plugin is asked for (not installed by this way): off until the user installs and starts it
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles").fetchone()["id"]
        item = addons.list_for(conn, vid)[0]
    assert item["missing"] and item["active"] == 0


def test_the_backup_of_a_car_has_all_of_its_own_settings(client):
    from carassistant import appicon

    vid = demo_car(client)
    with db.tx() as conn:
        for key, value in (
            (f"home.widgets.{vid}", '["a"]'),
            (f"nav.slots.{vid}", "service,fuel"),
            (f"modules.off.{vid}", "tires"),
            (f"debug.{vid}", "1"),
        ):
            db.set_setting(conn, key, value)
    appicon.custom_path(vid).write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 20)
    with db.tx() as conn:
        raw = vehiclebackup.export(conn, vid)
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
        appicon.custom_path(vid).unlink()
    with db.tx() as conn:
        new = vehiclebackup.restore(conn, raw)
        for prefix, value in (("home.widgets", '["a"]'), ("nav.slots", "service,fuel"), ("modules.off", "tires"), ("debug", "1")):
            assert db.get_setting(conn, f"{prefix}.{new}") == value, prefix
    assert appicon.custom_path(new).is_file()


def test_demo_cars_always_have_every_function_on(client):
    from carassistant import modules

    for electric in (False, True):
        vid = demo_car(client, electric=electric)
        with db.tx() as conn:
            assert modules.vehicle_off(conn, vid) == set()  # the recommended set is only for a car made on the page
