"""The signals of a car with two energies: each energy is read from its own value (the fuel tank from ``fuel_level_pct``, the battery from ``battery_pct``), the start page
shows both - also for a range extender, whose BATTERY is the big figure - each has its own warning levels and its own message "it is getting low", and the electric part
has its own range and consumption (Plugin API, Home Assistant)."""

from datetime import UTC, datetime

import pytest
from tests.test_notify_energy import _admin, _Post
from tests.test_web import slug

from carassistant import connectors, db, energy, ha, mqtt_ha, notify
from carassistant import status as vehicle_status

NOW = datetime(2026, 12, 1, 12, tzinfo=UTC)


def _car(client, name, first, second=None, **fields):
    r = client.post("/vehicles", data={"name": name, "fuel_type": first, "fuel2_type": second or "", "odometer": "50000"})
    assert r.status_code == 303, r.text
    with db.tx() as conn:
        vid = conn.execute("SELECT MAX(id) FROM vehicles").fetchone()[0]
        for key, value in fields.items():
            conn.execute(f"UPDATE vehicles SET {key} = ? WHERE id = ?", (value, vid))
    return vid


def _live(vid, **values):
    with db.tx() as conn:
        for key, value in values.items():
            connectors._store(conn, vid, key, str(value))


def _token(vid):
    with db.tx() as conn:
        return connectors.create_token(conn, "Plugin", vid)


# ------------------------------------------------------------------ the levels


def test_the_second_energy_has_levels_of_its_own_and_only_turns_red_where_asked():
    car = {"warn2_pct": None, "crit2_pct": None}
    assert energy.levels2(car) == {"warn_pct": 20, "crit_pct": None}
    assert [energy.state2(car, p) for p in (80, 21, 20, 3, None)] == [
        "ok",
        "ok",
        "soon",
        "soon",
        "ok",
    ]  # (a battery is empty on purpose: yellow, never red by itself)
    own = {"warn2_pct": 30, "crit2_pct": 10}
    assert [energy.state2(own, p) for p in (80, 31, 30, 11, 10, 0)] == ["ok", "ok", "soon", "soon", "overdue", "overdue"]


def test_each_energy_of_a_car_is_read_from_its_own_value():
    live = {
        "fuel_level": ("40", None),
        "battery_pct": ("72", None),
        "fuel_amount": ("16", None),
        "range_km": ("510", None),
        "electric_range_km": ("38.4", None),
    }
    hybrid = {"fuel_type": "petrol", "fuel2_type": "electric", "tank_l": 40.0, "battery_kwh": 14.1}
    got = vehicle_status.levels(live, hybrid, "fuel")
    assert got["main"] == {"pct": 40, "amount": 16.0} and got["second"] == {"pct": 72, "amount": 10.2}
    extender = {"fuel_type": "electric", "fuel2_type": "petrol", "tank_l": 9.0, "battery_kwh": 33.0}
    got = vehicle_status.levels(live, extender, "charge")
    assert got["main"] == {"pct": 72, "amount": 23.8} and got["second"] == {
        "pct": 40,
        "amount": 16.0,
    }  # the BATTERY is the first, never the petrol the plugin reported
    assert vehicle_status.electric_range(live) == 38 and vehicle_status.electric_range({}) is None


def test_a_car_with_one_energy_reads_its_level_as_it_always_did():
    live = {"fuel_level": ("55", None), "battery_pct": ("80", None)}
    assert vehicle_status.levels(live, {"fuel_type": "electric", "fuel2_type": None, "battery_kwh": 60.0, "tank_l": None}, "charge") == {
        "main": {
            "pct": 55,
            "amount": 33.0,
        },  # (the fuel level of an electric car was its battery for ever: a plugin may deliver it either way)
        "second": None,
    }
    assert (
        vehicle_status.levels({"battery_pct": ("80", None)}, {"fuel_type": "electric", "fuel2_type": None, "battery_kwh": 60.0}, "charge")[
            "main"
        ]["pct"]
        == 80
    )
    assert vehicle_status.levels(live, {"fuel_type": "diesel", "fuel2_type": None, "tank_l": 50.0}, "fuel") == {
        "main": {"pct": 55, "amount": 27.5},
        "second": None,
    }


# ------------------------------------------------------------------ Home


def test_the_start_page_of_a_plug_in_hybrid_shows_tank_battery_and_the_electric_range(client):
    vid = _car(client, "Hybrid", "petrol", "electric", tank_l=40, battery_kwh=14.1)
    _live(vid, fuel_level=48, battery_pct=72, range_km=640, electric_range_km=38.4)
    page = client.get(f"/v/{slug(vid)}").text
    assert "48 % Fuel level" in page and "72 % battery" in page and "10.2 kWh" in page
    assert "38 km on the battery alone" in page
    assert "range-block range-battery st-ok" in page  # 72 %: not yellow
    _live(vid, battery_pct=15)
    assert "range-block range-battery st-soon" in client.get(f"/v/{slug(vid)}").text  # 15 %: under the 20 % of the second energy


def test_the_start_page_of_a_range_extender_has_the_battery_big_and_the_petrol_tank_under_it(client):
    vid = _car(client, "Extender", "electric", "petrol", tank_l=9, battery_kwh=33)
    _live(vid, battery_pct=64, fuel_level=80, range_km=210, electric_range_km=190)
    page = client.get(f"/v/{slug(vid)}").text
    big = page.split('class="range-block st-')[1].split("range-battery")[0]
    assert "64 % Battery level" in big  # the first energy: the battery, in the words of a charged car
    assert "80 % tank" in page and "7.2 L" in page  # the second one: the petrol, under it
    assert "190 km on the battery alone" in page


def test_a_range_extender_never_takes_its_petrol_for_its_battery(client):
    vid = _car(client, "Extender", "electric", "petrol", tank_l=9, battery_kwh=33)
    _live(vid, fuel_level=90, range_km=100)  # only the petrol tank is known
    page = client.get(f"/v/{slug(vid)}").text
    assert "90 % Battery level" not in page and "90 % tank" in page


# ------------------------------------------------------------------ the Plugin API


def test_the_electric_part_has_its_own_fields_in_the_api(client):
    vid = _car(client, "Hybrid", "petrol", "electric", tank_l=40, battery_kwh=14.1)
    h = {"Authorization": f"Bearer {_token(vid)}"}
    root = client.get("/api/v1", headers=h).json()
    assert {"electric_range_km", "consumption_kwh_100km"} <= set(root["fields"]) and "two-energies" in root["features"]
    ok = client.post(
        f"/api/v1/vehicles/{vid}/data",
        json={"electric_range_km": 41.5, "consumption_kwh_100km": 14.2, "consumption_l_100km": 5.1},
        headers=h,
    )
    assert ok.status_code == 200 and ok.json()["result"]["electric_range_km"] == "stored"
    for bad in ({"electric_range_km": 5000}, {"consumption_kwh_100km": -1}, {"electric_range_km": "far"}):
        assert client.post(f"/api/v1/vehicles/{vid}/data", json=bad, headers=h).status_code == 422
    data = client.get(f"/api/v1/vehicles/{vid}/data", headers=h).json()["data"]
    assert data["electric_range_km"] == 41.5 and data["consumption_kwh_100km"] == 14.2
    page = client.get(f"/v/{slug(vid)}").text
    assert (
        "Electric consumption" in page and "14.2 kWh/100 km" in page and "5.1 L/100 km" in page
    )  # both consumptions, each in its own unit


def test_a_plugin_says_which_energy_a_refuel_was(client):
    vid = _car(client, "Hybrid", "petrol", "electric", tank_l=40, battery_kwh=14.1)
    h = {"Authorization": f"Bearer {_token(vid)}"}
    post = lambda body: client.post(f"/api/v1/vehicles/{vid}/refuel", json=body, headers=h)  # noqa: E731
    assert post({"date": "2026-11-15", "odometer_km": 52340, "amount": 8.5, "price_total": 2.4, "energy": "electric"}).status_code == 200
    assert (
        post({"date": "2026-11-16", "odometer_km": 52600, "amount": 30, "price_total": 54}).status_code == 200
    )  # (no energy: the first, as ever)
    assert post({"date": "2026-11-17", "odometer_km": 52800, "amount": 25, "energy": "fuel"}).status_code == 200
    with db.tx() as conn:
        rows = {
            r["odometer_km"]: (r["fuel_kind"], r["auto_kind"])
            for r in conn.execute("SELECT odometer_km, fuel_kind, auto_kind FROM fuel WHERE vehicle_id = ?", (vid,))
        }
    assert rows == {52340: ("second", "charge"), 52600: ("main", "api"), 52800: ("main", "api")}
    assert post({"energy": "steam"}).status_code == 422
    plain = _car(client, "Petrol", "petrol")
    hp = {"Authorization": f"Bearer {_token(plain)}"}
    assert client.post(f"/api/v1/vehicles/{plain}/refuel", json={"energy": "electric"}, headers=hp).status_code == 422  # no battery
    ev = _car(client, "Volt", "electric")
    he = {"Authorization": f"Bearer {_token(ev)}"}
    assert client.post(f"/api/v1/vehicles/{ev}/refuel", json={"energy": "fuel"}, headers=he).status_code == 422  # no tank
    assert (
        client.post(f"/api/v1/vehicles/{ev}/refuel", json={"energy": "electric", "amount": 20, "odometer_km": 1000}, headers=he).status_code
        == 200
    )


# ------------------------------------------------------------------ Home Assistant


def test_the_sensors_of_the_second_energy_are_named_by_what_it_is(client):
    hybrid = _car(client, "Hybrid", "petrol", "electric")
    extender = _car(client, "Extender", "electric", "petrol")
    gas = _car(client, "Gas", "petrol", "lpg")
    with db.tx() as conn:
        rows = {
            n: conn.execute("SELECT * FROM vehicles WHERE id = ?", (v,)).fetchone()
            for n, v in (("hybrid", hybrid), ("extender", extender), ("gas", gas))
        }
    sensor = mqtt_ha.BY_KEY["avg_consumption_second"]
    pay = {n: mqtt_ha.discovery_payload(r, sensor) for n, r in rows.items()}
    assert (
        pay["hybrid"]["name"] == "Average consumption electricity"
        and pay["hybrid"]["icon"] == "mdi:lightning-bolt"
        and pay["hybrid"]["unit_of_measurement"] == "kWh/100km"
    )
    assert (
        pay["extender"]["name"] == "Average consumption petrol"
        and pay["extender"]["icon"] == "mdi:gas-station"
        and pay["extender"]["unit_of_measurement"] == "L/100km"
    )
    assert pay["gas"]["name"] == "Average consumption gas" and pay["gas"]["icon"] == "mdi:gas-cylinder"  # as ever
    cost = mqtt_ha.BY_KEY["fuel_spent_total_second"]
    assert mqtt_ha.discovery_payload(rows["hybrid"], cost)["name"] == "Fuel cost total electricity"
    assert (
        mqtt_ha.discovery_payload(rows["hybrid"], mqtt_ha.BY_KEY["avg_consumption"])["name"] == "Average consumption"
    )  # the first energy's sensors are not touched


def test_the_german_names_follow_the_energy_too(client, monkeypatch):
    from carassistant import config

    monkeypatch.setattr(config, "language", lambda: "de")
    vid = _car(client, "Hybrid", "petrol", "electric")
    with db.tx() as conn:
        car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
    names = {
        k: mqtt_ha.discovery_payload(car, mqtt_ha.BY_KEY[k])["name"]
        for k in ("avg_consumption_second", "fuel_spent_total_second", "cost_per_100km_second")
    }
    assert names == {
        "avg_consumption_second": "Ø Verbrauch Strom",
        "fuel_spent_total_second": "Tankkosten Strom gesamt",
        "cost_per_100km_second": "Kosten je 100 km Strom",
    }


def test_the_electric_range_and_consumption_are_sensors_that_exist_once_the_car_delivers_them(client):
    vid = _car(client, "Hybrid", "petrol", "electric")
    with db.tx() as conn:
        car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        assert (
            "electric_range_km" not in mqtt_ha.compute_values(conn, car) or mqtt_ha.compute_values(conn, car)["electric_range_km"] is None
        )
    _live(vid, electric_range_km=41, consumption_kwh=14.2)
    with db.tx() as conn:
        car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        values = mqtt_ha.compute_values(conn, car)
        keys = {s.key for s in mqtt_ha.wanted_sensors(car, values)}
    assert values["electric_range_km"] == "41" and values["consumption_kwh"] == "14.2" and {"electric_range_km", "consumption_kwh"} <= keys


# ------------------------------------------------------------------ the message "it is getting low"


def _arrange(client, monkeypatch, first, second, **fields):
    uid = _admin(client)
    vid = _car(client, f"{first}+{second}", first, second, **fields)
    sent = []
    monkeypatch.setattr(ha, "network_port", lambda: (True, None))
    monkeypatch.setattr(notify.ha, "call_service", lambda d, s, data: sent.append(data["message"]) or (True, ""))
    with db.tx() as conn:
        notify.save_service(conn, uid, "mobile_app_x")
        notify.save_matrix(conn, uid, _Post({f"ev_{vid}": ["low_energy2"]}))
    return uid, vid, sent


def _check(vid, at=NOW):
    notify.take_energy_vehicles()
    with db.tx() as conn:
        return notify.check_energy(conn, {vid}, at)


def test_the_message_about_the_second_energy_is_told_once_and_again_after_it_was_back_up(client, monkeypatch):
    _uid, vid, sent = _arrange(client, monkeypatch, "petrol", "electric", tank_l=40, battery_kwh=14.1)
    _live(vid, fuel_level=50, battery_pct=60)
    assert _check(vid) == 0  # well above the yellow level of the second energy (20 %)
    _live(vid, battery_pct=19)
    assert _check(vid) == 1 and sent == ["Battery is getting low: 19 %"]
    for pct in (15, 8, 19):  # it stays low: never again
        _live(vid, battery_pct=pct)
        assert _check(vid) == 0
    for pct in (22, 24):  # hops up a little: still the same fall
        _live(vid, battery_pct=pct)
        assert _check(vid) == 0
    _live(vid, battery_pct=80)  # charged
    assert _check(vid) == 0
    _live(vid, battery_pct=12)  # ... and it falls again
    assert _check(vid) == 1 and sent[-1] == "Battery is getting low: 12 %"
    assert not any("Tank" in m for m in sent)  # the tank of the plug-in hybrid is not what this message is about


def test_the_second_message_is_not_the_first(client, monkeypatch):
    """Two messages, two states: the fall of the battery does not use up the message about the tank, and the other way round."""
    uid, vid, sent = _arrange(client, monkeypatch, "petrol", "electric", tank_l=40, battery_kwh=14.1)
    with db.tx() as conn:
        notify.save_matrix(conn, uid, _Post({f"ev_{vid}": ["low_energy", "low_energy2"]}))
    _live(vid, fuel_level=60, battery_pct=10)
    assert _check(vid) == 1 and sent == ["Battery is getting low: 10 %"]
    _live(vid, fuel_level=20)
    assert _check(vid) == 1 and sent[-1].startswith("Tank is getting low: 20 %")  # (the first energy has its own state)


def test_a_range_extender_tells_about_its_battery_first_and_its_petrol_second(client, monkeypatch):
    uid, vid, sent = _arrange(client, monkeypatch, "electric", "petrol", tank_l=9, battery_kwh=33)
    with db.tx() as conn:
        notify.save_matrix(conn, uid, _Post({f"ev_{vid}": ["low_energy", "low_energy2"]}))
    _live(vid, battery_pct=15, fuel_level=18)
    assert _check(vid) == 2 and sorted(sent) == ["Battery is getting low: 15 %", "Tank is getting low: 18 %"]


def test_the_person_chooses_the_level_or_switches_it_off_with_zero(client, monkeypatch):
    uid, vid, _sent = _arrange(client, monkeypatch, "petrol", "electric", tank_l=40, battery_kwh=14.1)
    with db.tx() as conn:
        car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        assert notify.energy2_threshold(conn, uid, car) == 20  # the car's yellow level of the second energy
        notify.save_matrix(conn, uid, _Post({f"ev_{vid}": ["low_energy2"], f"e2p_{vid}": "35"}))
        assert notify.energy2_threshold(conn, uid, car) == 35
        notify.save_matrix(conn, uid, _Post({f"ev_{vid}": ["low_energy2"], f"e2p_{vid}": "0"}))
        assert notify.energy2_threshold(conn, uid, car) is None  # 0 = not used
        notify.save_matrix(conn, uid, _Post({f"ev_{vid}": ["low_energy2"], f"e2p_{vid}": ""}))
        assert notify.energy2_threshold(conn, uid, car) == 20  # empty = follow the car again
        conn.execute("UPDATE vehicles SET warn2_pct = 30 WHERE id = ?", (vid,))
        car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        assert notify.energy2_threshold(conn, uid, car) == 30  # ... also when the car's level changes


def test_what_a_car_offers_follows_its_energies_and_its_readings(client):
    hybrid = _car(client, "Hybrid", "petrol", "electric")
    extender = _car(client, "Extender", "electric", "petrol")
    plain = _car(client, "Plain", "diesel")
    with db.tx() as conn:
        cars = {
            n: conn.execute("SELECT * FROM vehicles WHERE id = ?", (v,)).fetchone()
            for n, v in (("hybrid", hybrid), ("extender", extender), ("plain", plain))
        }
        assert not {"low_energy", "low_energy2"} & notify.offered_events(conn, cars["hybrid"])  # nothing reported yet
    _live(hybrid, battery_pct=50)
    _live(extender, fuel_level=50)
    _live(plain, battery_pct=50)
    with db.tx() as conn:
        got = {n: notify.offered_events(conn, c) & {"low_energy", "low_energy2"} for n, c in cars.items()}
    assert got["hybrid"] == {"low_energy2"}  # the battery is the second energy of a plug-in hybrid: its tank has not been reported
    assert got["extender"] == {"low_energy2"}  # the petrol is the second one of a range extender
    assert got["plain"] == {"low_energy"}  # a car with one energy: as it was
    _live(hybrid, fuel_level=50)
    with db.tx() as conn:
        assert notify.offered_events(conn, cars["hybrid"]) & {"low_energy", "low_energy2"} == {"low_energy", "low_energy2"}


def test_the_settings_page_words_each_message_by_its_energy_and_asks_for_the_level(client):
    _admin(client)
    hybrid = _car(client, "Hybrid", "petrol", "electric", tank_l=40, battery_kwh=14.1)
    _live(hybrid, fuel_level=50, battery_pct=50)
    page = client.get(f"/settings/user?car={slug(hybrid)}").text
    assert "Tank is getting low" in page and "Battery is getting low" in page and 'name="e2p_' in page
    assert 'name="ep_' in page  # the first energy keeps its two ways (level or range)
    plain = _car(client, "Plain", "diesel")
    _live(plain, fuel_level=50)
    assert f'name="e2p_{plain}"' not in client.get(f"/settings/user?car={slug(plain)}").text  # a car with one energy: nothing new


# ------------------------------------------------------------------ the vehicle data


def test_the_levels_of_the_second_energy_are_kept_in_the_vehicle_data_and_checked(client):
    vid = _car(client, "Hybrid", "petrol", "electric")
    r = client.post(
        f"/v/{slug(vid)}/vehicle",
        data={"name": "Hybrid", "fuel_type": "petrol", "fuel2_type": "electric", "warn2_pct": "30", "crit2_pct": "5"},
    )
    assert r.status_code == 303
    with db.tx() as conn:
        assert tuple(conn.execute("SELECT warn2_pct, crit2_pct FROM vehicles WHERE id = ?", (vid,)).fetchone()) == (30, 5)
    page = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    assert 'name="warn2_pct"' in page and 'value="30"' in page and "Second energy: yellow at or below" in page
    for bad in ({"warn2_pct": "abc"}, {"crit2_pct": "101"}):
        assert client.post(f"/v/{slug(vid)}/vehicle", data={"name": "Hybrid", "fuel_type": "petrol", **bad}).status_code == 400


@pytest.mark.parametrize("key", ["warn2_pct", "crit2_pct"])
def test_an_older_database_gets_the_new_columns(env, key):
    with db.tx() as conn:
        assert key in {r["name"] for r in conn.execute("PRAGMA table_info(vehicles)")}
        assert {"energy2_pct"} <= {r["name"] for r in conn.execute("PRAGMA table_info(user_notify_vehicle)")}
        assert {"fired2"} <= {r["name"] for r in conn.execute("PRAGMA table_info(notify_energy)")}


# ------------------------------------------------------------------ trips


def _trip(vid, day, consumption_l=None):
    with db.tx() as conn:
        cur = conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, start_km, end_km, source, distance_km, consumption_l100) VALUES(?,?,?,?,?,?,?,?,?)",
            (vid, day.date().isoformat(), "11:20", "12:00", 1000, 1040, "plugin", 40.0, consumption_l),
        )
        return cur.lastrowid


def test_a_trip_has_both_consumptions_of_a_plug_in_hybrid(client):
    from datetime import timedelta

    vid = _car(client, "Hybrid", "petrol", "electric")
    h = {"Authorization": f"Bearer {_token(vid)}"}
    day = (datetime.now() - timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0)
    trip_id = _trip(vid, day)
    body = {"ts": day.astimezone(UTC).isoformat(), "consumption_l_100km": 2.1, "consumption_kwh_100km": 14.2}
    assert client.post(f"/api/v1/vehicles/{vid}/trip-summary", json=body, headers=h).status_code == 200
    with db.tx() as conn:
        trip = conn.execute("SELECT consumption_l100, consumption_kwh100 FROM trips WHERE id = ?", (trip_id,)).fetchone()
        assert (trip["consumption_l100"], trip["consumption_kwh100"]) == (2.1, 14.2) and conn.execute(
            "SELECT COUNT(*) FROM trip_summaries"
        ).fetchone()[0] == 0
    page = client.get(f"/v/{slug(vid)}/trips/{trip_id}").text
    assert "Consumption (on-board computer)" in page and "2.1 <small>L/100 km</small>" in page
    assert "Electric consumption (on-board computer)" in page and "14.2 <small>kWh/100 km</small>" in page


def test_the_electric_figure_alone_is_enough_for_a_trip_summary(client):
    from datetime import timedelta

    vid = _car(client, "Hybrid", "petrol", "electric")
    h = {"Authorization": f"Bearer {_token(vid)}"}
    day = (datetime.now() - timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0)
    trip_id = _trip(vid, day)
    assert (
        client.post(
            f"/api/v1/vehicles/{vid}/trip-summary", json={"ts": day.astimezone(UTC).isoformat(), "consumption_kwh_100km": 12}, headers=h
        ).status_code
        == 200
    )
    with db.tx() as conn:
        assert conn.execute("SELECT consumption_kwh100 FROM trips WHERE id = ?", (trip_id,)).fetchone()[0] == 12
    assert client.post(f"/api/v1/vehicles/{vid}/trip-summary", json={}, headers=h).status_code == 422
    assert client.post(f"/api/v1/vehicles/{vid}/trip-summary", json={"consumption_kwh_100km": 500}, headers=h).status_code == 422


def test_the_consumption_of_a_trip_is_in_the_unit_of_the_cars_first_energy(client):
    from datetime import timedelta

    ev = _car(client, "Volt", "electric")
    petrol = _car(client, "Petrol", "petrol")
    day = (datetime.now() - timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0)
    assert (
        "16.5 <small>kWh/100 km</small>" in client.get(f"/v/{slug(ev)}/trips/{_trip(ev, day, 16.5)}").text
    )  # it was shown in litres before
    assert "6.5 <small>L/100 km</small>" in client.get(f"/v/{slug(petrol)}/trips/{_trip(petrol, day, 6.5)}").text


# ------------------------------------------------------------------ costs


def _bill(vid, day, amount, total, kind, station=None):
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_per_unit, price_total, full_tank, station, fuel_kind) VALUES(?,?,?,?,?,?,1,?,?)",
            (vid, day, 1000, amount, round(total / amount, 3), total, station, kind),
        )


def test_the_money_of_each_energy_is_a_category_of_its_own(client):
    from datetime import date

    from carassistant import fuelstats

    vid = _car(client, "Hybrid", "petrol", "electric")
    plain = _car(client, "Plain", "diesel")
    today = date.today()
    day = today.replace(day=1).isoformat()
    _bill(vid, day, 40.0, 60.0, "main", "Petrol Pump")
    _bill(vid, day, 11.0, 4.0, "second", "Home Wallbox")
    _bill(plain, day, 40.0, 60.0, "main")
    with db.tx() as conn:
        rows = fuelstats.costs(conn, vid, "month", 2, today)
        assert (rows[-1]["fuel"], rows[-1]["fuel2"]) == (
            60.0,
            4.0,
        )  # the first energy's money is its own: the electricity is not in it any more
        assert fuelstats.kinds_of(conn, vid) == ("fuel", "fuel2", "service", "mods", "parts", "fixed")
        only = {k: fuelstats.expenses(conn, vid, "month", 2, k, today) for k in ("fuel", "fuel2", "")}
        assert [e["kind"] for e in only["fuel"]] == ["fuel"] and [e["title"] for e in only["fuel"]] == ["Petrol Pump"]
        assert [(e["kind"], e["title"], e["cost"]) for e in only["fuel2"]] == [("fuel2", "Home Wallbox", 4.0)]
        assert sorted(e["kind"] for e in only[""]) == ["fuel", "fuel2"]
        plain_rows = fuelstats.costs(conn, plain, "month", 2, today)
        assert (plain_rows[-1]["fuel"], plain_rows[-1]["fuel2"]) == (60.0, 0.0) and fuelstats.kinds_of(
            conn, plain
        ) == fuelstats.KINDS  # nothing changes for one energy


def test_the_cost_page_of_a_plug_in_hybrid_names_both_energies_and_counts_the_electricity_in_kwh(client):
    from datetime import date

    vid = _car(client, "Hybrid", "petrol", "electric")
    day = date.today().replace(day=1).isoformat()
    _bill(vid, day, 40.0, 60.0, "main", "Petrol Pump")
    _bill(vid, day, 11.0, 4.0, "second", "Home Wallbox")
    page = client.get(f"/v/{slug(vid)}/costs").text
    assert "Fuel" in page and "Electricity" in page and 'class="b6"' in page  # the sixth colour is the electricity's
    assert "11.0 kWh" in page and "40.0 L" in page  # each fill-up in the unit of its energy
    assert f"/v/{slug(vid)}/fuel?kind=second" in page  # the electricity opens the charging tab
    shown = client.get(f"/v/{slug(vid)}/costs?c=fuel2#rp-list").text
    assert "Home Wallbox" in shown.split('id="rp-list"')[1] and "Petrol Pump" not in shown.split('id="rp-list"')[1]


def test_the_cost_page_of_a_range_extender_calls_the_first_energy_electricity(client):
    from datetime import date

    vid = _car(client, "Extender", "electric", "petrol")
    _bill(vid, date.today().replace(day=1).isoformat(), 20.0, 6.0, "main", "Home Wallbox")
    _bill(vid, date.today().replace(day=1).isoformat(), 5.0, 9.0, "second", "Petrol Pump")
    page = client.get(f"/v/{slug(vid)}/costs").text
    assert "Electricity" in page and "Petrol" in page  # (the second energy is named by what it is)


def test_the_cost_page_of_a_car_with_one_energy_is_as_it_was(client):
    from datetime import date

    vid = _car(client, "Plain", "diesel")
    _bill(vid, date.today().replace(day=1).isoformat(), 40.0, 60.0, "main", "Pump")
    page = client.get(f"/v/{slug(vid)}/costs").text
    assert 'class="b6"' not in page and "Electricity" not in page and "kind=second" not in page


# ------------------------------------------------------------------ the backup of a car


def test_a_plug_in_hybrid_keeps_both_energies_and_the_levels_of_the_second_in_its_backup(client):
    """The backup of one car carries every column of it - also the warning levels of the second energy, the energy of each entry and the electric consumption of a trip."""
    from tests.conftest import demo_car

    from carassistant import vehiclebackup

    vid = demo_car(client, phev=True)
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET warn2_pct = 30, crit2_pct = 8 WHERE id = ?", (vid,))
        conn.execute("UPDATE trips SET consumption_kwh100 = 14.5 WHERE id = (SELECT MIN(id) FROM trips WHERE vehicle_id = ?)", (vid,))
        before = {
            r[0]: r[1]
            for r in conn.execute("SELECT COALESCE(fuel_kind, 'main'), COUNT(*) FROM fuel WHERE vehicle_id = ? GROUP BY 1", (vid,))
        }
        raw = vehiclebackup.export(conn, vid)
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
        new = vehiclebackup.restore(conn, raw)
        car = conn.execute("SELECT fuel_type, fuel2_type, warn2_pct, crit2_pct FROM vehicles WHERE id = ?", (new,)).fetchone()
        after = {
            r[0]: r[1]
            for r in conn.execute("SELECT COALESCE(fuel_kind, 'main'), COUNT(*) FROM fuel WHERE vehicle_id = ? GROUP BY 1", (new,))
        }
        kwh = conn.execute("SELECT COUNT(*) FROM trips WHERE vehicle_id = ? AND consumption_kwh100 = 14.5", (new,)).fetchone()[0]
    assert tuple(car) == ("petrol", "electric", 30, 8) and after == before and set(before) == {"main", "second"} and kwh == 1
