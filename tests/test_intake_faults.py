"""Data coming in: what one refused, late or taken value must not do to all the others - resent history, a track, grouped values (doors, tyres), connectors
without code, the Home Assistant bridge, free signals and the small answer of a batch."""

import json
from datetime import UTC, datetime, timedelta

from tests import test_connector, test_habridge
from tests.test_claims import _live, _plugin
from tests.test_connector import SPEC, _install, _log
from tests.test_habridge import _story, install, save, state, stored
from tests.test_web import create_vehicle

from carassistant import addons, claims, connector, connectors, db, events, habridge

home, service = test_habridge.home, test_connector.service  # their fixtures

VIN, OTHER_VIN = "EXAMPLE1234567890", "EXAMPLE0987654321"
OLDER = "ignored (older than the stored value)"


def _ago(**kw) -> str:
    return (datetime.now(UTC) - timedelta(**kw)).isoformat(timespec="seconds")


def _car(client, addon="late-plugin", name="Late"):
    vid = create_vehicle(client)
    pk, token = _plugin(vid, addon, name)
    return vid, {"Authorization": f"Bearer {token}"}, pk


def _post(client, vid, h, part, body, **kw):
    return client.post(f"/api/v1/vehicles/{vid}/{part}", headers=h, json=body, **kw)


def _stamps(vid):
    with db.tx() as conn:
        return {
            r["key"]: (r["value"], r["updated"]) for r in conn.execute("SELECT key, value, updated FROM live WHERE vehicle_id = ?", (vid,))
        }


def _set_vin(vid):
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET vin = ? WHERE id = ?", (VIN, vid))


def _lines(vid):
    with db.tx() as conn:
        return [r["message"] for r in conn.execute("SELECT message FROM vehicle_logs WHERE vehicle_id = ? ORDER BY id", (vid,))]


# ------------------------------------------------------------------ resent history


def test_a_refused_history_value_blocks_no_other_of_the_same_moment(client):
    vid, h, _pk = _car(client)
    at = _ago(hours=1)
    history = [[at, "fuel_level_pct", 55], [at, "range_km", 500], [at, "outside_temp_c", 87], [at, "locked", True]]
    got = _post(client, vid, h, "batch", {"seq": 1, "history": history}).json()
    assert got["history"] == {"entries": 3, "ignored_old": 0, "clamped": 0, "rejected": 1}
    live = _stamps(vid)
    assert live["fuel_level"] == ("55", at) and live["range_km"] == ("500", at) and live["locked"] == ("locked", at)
    assert "outside_temp_c" not in live


def test_a_town_of_a_history_moment_names_the_position_of_that_moment_also_beside_a_bad_value(client):
    vid, h, _pk = _car(client)
    _post(
        client,
        vid,
        h,
        "data",
        {"position": {"lat": 50, "lon": 8}, "place": "Oldtown", "street": "Old street 1", "measured_at": _ago(hours=3)},
    )
    at = _ago(hours=1)
    history = [[at, "place", "Newtown"], [at, "position", {"lat": 52, "lon": 13}], [at, "outside_temp_c", 87]]
    assert _post(client, vid, h, "batch", {"history": history}).json()["history"]["rejected"] == 1
    live = _live(vid)
    assert live["position"] == "52.000000,13.000000" and live["place"] == "Newtown" and "street" not in live


def test_a_history_moment_with_a_wrong_vin_stores_nothing_also_beside_a_bad_value(client):
    vid, h, _pk = _car(client)
    _set_vin(vid)
    at = _ago(hours=1)
    history = [[at, "vin", OTHER_VIN], [at, "fuel_level_pct", 55], [at, "outside_temp_c", 87]]
    got = _post(client, vid, h, "batch", {"history": history}).json()
    assert got["history"]["rejected"] == 3 and got["history"]["entries"] == 0
    assert _live(vid) == {}


def test_the_small_answer_still_says_that_history_entries_were_refused(client):
    vid, h, _pk = _car(client)
    small = {**h, "Prefer": "return=minimal"}
    got = _post(client, vid, small, "batch", {"history": [[_ago(hours=1), "fuel_level_pct", 101]]})
    assert got.status_code == 200 and got.json()["history"]["rejected"] == 1
    assert _post(client, vid, small, "batch", {"history": [[_ago(hours=1), "fuel_level_pct", 50]]}).status_code == 204


# ------------------------------------------------------------------ a track and the fields another plugin holds


def test_a_track_does_not_move_a_car_whose_position_another_plugin_took(client):
    vid = create_vehicle(client)
    alpha, token_a = _plugin(vid, "plugin-a", "Alpha")
    _beta, token_b = _plugin(vid, "plugin-b", "Beta")
    a, b = {"Authorization": f"Bearer {token_a}"}, {"Authorization": f"Bearer {token_b}"}
    with db.tx() as conn:
        claims.register(conn, vid, alpha, ["position", "speed_kmh"])
    _post(client, vid, a, "data", {"position": {"lat": 50, "lon": 8, "place": "Oldtown"}, "speed_kmh": 0, "measured_at": _ago(hours=1)})
    got = _post(client, vid, b, "track", {"points": [{"lat": 10, "lon": 10, "speed_kmh": 99}]})
    assert got.status_code == 200 and got.json()["stored"] == 1  # the point of the route is kept
    assert _post(client, vid, b, "batch", {"track": [[None, 11, 11, 88]]}).json()["parts"] == {"track": 200}
    live = _live(vid)
    assert live["position"] == "50.000000,8.000000" and live["speed_kmh"] == "0" and live["place"] == "Oldtown"
    assert any("taken by Alpha" in line for line in _lines(vid))
    assert (
        _post(client, vid, a, "track", {"points": [{"lat": 12, "lon": 12, "speed_kmh": 30}]}).json()["stored"] == 1
    )  # the holder moves it
    assert _live(vid)["position"] == "12.000000,12.000000" and _live(vid)["speed_kmh"] == "30"


def test_the_bridge_moves_the_position_it_took_itself_by_its_track(client, home, monkeypatch):
    vid, moves, _clock = _story(client, home, monkeypatch, **{"o.position.track": "on"})
    moves(52.5200, 13.4050, 0)
    moves(52.5300, 13.4200, 1)
    moves(52.5400, 13.4350, 2)
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE vehicle_id = ?", (vid,)).fetchone()[0] >= 2
    assert not [line for line in _lines(vid) if "taken by" in line]
    assert stored(vid)["position"] == "52.540000,13.435000"


# ------------------------------------------------------------------ a position that moved on takes its names along


def test_a_position_sent_by_track_takes_the_old_town_and_street_along(client):
    vid, h, _pk = _car(client)
    _post(
        client,
        vid,
        h,
        "data",
        {"position": {"lat": 50, "lon": 8, "place": "Oldtown", "street": "Old street 1"}, "measured_at": _ago(hours=1)},
    )
    _post(client, vid, h, "track", {"points": [{"ts": _ago(minutes=50), "lat": 50.0005, "lon": 8.0005}]})  # a few metres: the names stay
    assert _live(vid)["place"] == "Oldtown" and _live(vid)["street"] == "Old street 1"
    _post(client, vid, h, "track", {"points": [{"ts": _ago(minutes=30), "lat": 52, "lon": 13}]})
    live = _live(vid)
    assert live["position"] == "52.000000,13.000000" and "place" not in live and "street" not in live


def test_a_town_of_the_same_batch_as_the_track_stays(client):
    vid, h, _pk = _car(client)
    _post(client, vid, h, "data", {"position": {"lat": 50, "lon": 8}, "measured_at": _ago(hours=1)})
    batch = {"t": _ago(seconds=0), "data": {"place": "Newtown"}, "track": [[_ago(minutes=1), 53, 14]]}
    assert _post(client, vid, h, "batch", batch).json()["parts"] == {"data": 200, "track": 200}
    assert _live(vid)["place"] == "Newtown" and _live(vid)["position"] == "53.000000,14.000000"


# ------------------------------------------------------------------ grouped values that were measured earlier than a sibling


def test_a_door_or_a_warning_measured_earlier_than_a_sibling_is_added(client):
    vid, h, _pk = _car(client)
    later, earlier = _ago(hours=1), _ago(hours=2)
    first = {"doors": {"front_left": True}, "tyre_pressure_bar": {"fl": 2.4}, "warnings": {"low_oil": "Oil low"}, "measured_at": later}
    _post(client, vid, h, "data", first)
    second = {
        "doors": {"front_right": True},
        "tyre_pressure_bar": {"fr": 2.5},
        "warnings": {"washer": "Washer low"},
        "measured_at": earlier,
    }
    result = _post(client, vid, h, "data", second).json()["result"]
    assert result == {"doors": "stored", "tyre_pressure_bar": "stored", "warnings": "stored"}
    live = _stamps(vid)
    assert json.loads(live["doors"][0]) == {"front_left": True, "front_right": True}
    assert json.loads(live["tyre_pressure_bar"][0]) == {"fl": 2.4, "fr": 2.5}
    assert json.loads(live["warnings"][0]) == {"low_oil": "Oil low", "washer": "Washer low"}
    assert live["doors"][1] == live["tyre_pressure_bar"][1] == live["warnings"][1] == later  # a time never goes backwards
    with db.tx() as conn:
        codes = {r["code"] for r in conn.execute("SELECT code FROM vehicle_messages WHERE vehicle_id = ? AND cleared_at IS NULL", (vid,))}
    assert codes == {"low_oil", "washer"}


def test_an_older_word_about_what_is_already_there_loses_and_the_answer_says_so(client):
    vid, h, _pk = _car(client)
    later, earlier = _ago(hours=1), _ago(hours=2)
    _post(client, vid, h, "data", {"doors": {"front_left": True}, "fuel_level_pct": 50, "locked": True, "measured_at": later})
    old = {"doors": {"front_left": False}, "fuel_level_pct": 70, "locked": False, "measured_at": earlier}
    assert _post(client, vid, h, "data", old).json()["result"] == {"doors": OLDER, "fuel_level_pct": OLDER, "locked": OLDER}
    removal = {"doors": {"front_left": None}, "measured_at": earlier}
    assert _post(client, vid, h, "data", removal).json()["result"] == {"doors": OLDER}
    live = _live(vid)
    assert json.loads(live["doors"]) == {"front_left": True} and live["fuel_level"] == "50" and live["locked"] == "locked"
    same = {"doors": {"front_left": True}, "fuel_level_pct": 50, "measured_at": earlier}  # says what is stored: nothing is lost
    assert _post(client, vid, h, "data", same).json()["result"] == {"doors": "stored", "fuel_level_pct": "stored"}


def test_a_resent_backlog_brings_back_no_message_that_went_and_leaves_no_old_door_state(client):
    vid, h, _pk = _car(client)
    _post(client, vid, h, "data", {"doors": {"front_left": False}, "warnings": {"low_oil": None}})  # now: nothing is wrong
    came, went = _ago(hours=2), _ago(hours=1)
    history = [  # what happened while the car was away, resent afterwards
        [came, "warnings", {"low_oil": "Oil low"}],
        [came, "doors", {"trunk": True}],
        [went, "warnings", {"low_oil": None}],
        [went, "doors", {"trunk": False}],
    ]
    assert _post(client, vid, h, "batch", {"history": history}).json()["history"]["rejected"] == 0
    live = _live(vid)
    assert json.loads(live["warnings"]) == {}
    assert json.loads(live["doors"]) == {"front_left": False}


def test_a_late_report_brings_back_no_message_that_went_after_it_was_made(client):
    vid, h, _pk = _car(client)
    _post(client, vid, h, "data", {"warnings": {"low_oil": "Oil low"}, "measured_at": _ago(hours=3)})
    _post(client, vid, h, "data", {"warnings": {"low_oil": None}, "measured_at": _ago(hours=1)})
    late = {"warnings": {"low_oil": "Oil low"}, "measured_at": _ago(hours=2)}
    assert _post(client, vid, h, "data", late).json()["result"] == {"warnings": OLDER}
    assert json.loads(_live(vid)["warnings"]) == {}


def test_tyres_and_doors_chosen_one_after_the_other_are_all_stored(client, home):
    def bar(entity, value, hour):
        home.states[entity] = state(entity, value, "bar", "pressure", at=f"2026-11-26T{hour:02d}:00:00+00:00")

    bar("sensor.t_fl", "2.1", 10)
    bar("sensor.t_fr", "2.2", 9)
    bar("sensor.t_rl", "2.3", 8)
    bar("sensor.t_rr", "2.4", 7)
    vid, pk = install(client)
    chosen = {"e.tyre_fl": "sensor.t_fl"}
    for step, wheel in enumerate(("fl", "fr", "rl", "rr")):
        chosen[f"e.tyre_{wheel}"] = f"sensor.t_{wheel}"
        assert save(client, vid, pk, **chosen).status_code == 303
        assert habridge.tick(1000.0 + 31 * step) == 1
    assert json.loads(stored(vid)["tyre_pressure_bar"]) == {"fl": 2.1, "fr": 2.2, "rl": 2.3, "rr": 2.4}
    bar("sensor.t_other", "2.9", 6)  # another entity for a wheel that is there already, with an older report
    assert save(client, vid, pk, **{**chosen, "e.tyre_fr": "sensor.t_other"}).status_code == 303
    assert habridge.tick(2000.0) == 1
    assert json.loads(stored(vid)["tyre_pressure_bar"])["fr"] == 2.9


# ------------------------------------------------------------------ a town that an entity of its own delivers


def test_a_chosen_town_and_street_stay_when_the_car_moves_within_them(client, home):
    def tracker(lat, minute):
        home.states["device_tracker.car"] = state(
            "device_tracker.car", "not_home", at=f"2026-11-26T08:{minute:02d}:00+00:00", latitude=lat, longitude=13.405, gps_accuracy=8
        )

    home.states["sensor.town"] = state("sensor.town", "Exampletown")
    home.states["sensor.road"] = state("sensor.road", "Example Road 1")
    tracker(52.52, 0)
    vid, pk = install(client)
    assert save(client, vid, pk, **{"e.place": "sensor.town", "e.street": "sensor.road"}).status_code == 303
    assert habridge.tick(1000.0) == 1
    assert stored(vid)["place"] == "Exampletown" and stored(vid)["street"] == "Example Road 1"
    for step, lat in enumerate((52.53, 52.54), start=1):  # about a kilometre each
        tracker(lat, 10 * step)
        assert habridge.tick(1000.0 + 31 * step) == 1
        assert stored(vid)["position"].startswith(f"{lat:.6f}")
        assert stored(vid).get("place") == "Exampletown" and stored(vid).get("street") == "Example Road 1"


# ------------------------------------------------------------------ one bad value from the bridge or a connector


def test_the_bridge_stores_nothing_of_a_delivery_with_a_wrong_vin(client):
    vid, pk = install(client)
    _set_vin(vid)
    with db.tx() as conn:
        addon = addons.get(conn, vid, pk)
        done, refused = habridge.deliver(conn, addon, None, {"vin": OTHER_VIN, "range_km": 300, "outside_temp_c": 87})
    assert done == {} and set(refused) == {"vin", "range_km", "outside_temp_c"}
    assert stored(vid) == {}


def test_the_bridge_stores_nothing_while_its_vin_entity_names_another_car(client, home):
    home.states["sensor.vin"] = state("sensor.vin", OTHER_VIN, at="2026-11-26T07:00:00+00:00")  # (reported at a time of its own)
    home.states["sensor.fuel_range"] = state("sensor.fuel_range", "300", "km", "distance", at="2026-11-26T08:00:00+00:00")
    vid, pk = install(client)
    _set_vin(vid)
    assert save(client, vid, pk, **{"e.vin": "sensor.vin", "e.range_km": "sensor.fuel_range"}).status_code == 303
    assert habridge.tick(1000.0) == 1
    assert stored(vid) == {}
    assert any("VIN does not match" in line for line in _lines(vid))
    home.states["sensor.vin"] = state("sensor.vin", VIN, at="2026-11-26T07:30:00+00:00")  # the right car is chosen
    assert habridge.tick(1031.0) == 1
    assert stored(vid)["range_km"] == "300"


def _answer(service, **data):
    service.answer = (200, json.dumps({"data": data}).encode())


GOOD = {"fuel": {"ratio": 0.5}, "charge": {"state": "IDLE"}, "pos": {"lat": 52.5, "lon": 13.4}}


def test_a_connector_leaves_out_only_the_refused_field_and_says_which(client, service):
    vid, pk = _install(client)
    _answer(service, **GOOD, odometer={"km": 0})  # a placeholder next to good values
    assert connector.tick(now=0.0) == 1
    live = _live(vid)
    assert live["fuel_level"] == "50" and live["position"] == "52.500000,13.400000" and live["charging"] == "no"
    assert connector._state[pk]["fails"] == 0  # no slowing down: the run brought values
    said = [m for level, _source, m in _log(vid) if level == "warn"]
    assert len(said) == 1 and "odometer_km" in said[0]
    assert connector.tick(now=301.0) == 1 and len(_log(vid)) == 1  # the same again is not said again ...
    assert connector.tick(now=3901.0) == 1 and len(_log(vid)) == 2  # ... until an hour has passed
    _answer(service, **{**GOOD, "charge": {"state": "maybe"}}, odometer={"km": 60000})
    assert connector.tick(now=4300.0) == 1
    assert "charging" in _log(vid)[-1][2] and _log(vid)[-1][0] == "warn"  # a value that cannot be read, said without the debug log


def test_a_connector_with_a_wrong_vin_stores_nothing(client, service):
    spec = {**SPEC, "map": [*SPEC["map"], {"field": "vin", "from": "car", "path": "data.vin"}]}
    vid, pk = _install(client, spec=spec)
    _set_vin(vid)
    _answer(service, **GOOD, odometer={"km": 0}, vin=OTHER_VIN)
    assert connector.tick(now=0.0) == 1
    assert _live(vid) == {} and connector._state[pk]["fails"] == 1
    assert "the values were refused" in _log(vid)[-1][2]


def test_ingest_each_never_goes_past_the_vin(client):
    vid = create_vehicle(client)
    _set_vin(vid)
    with db.tx() as conn:
        for body in ({"vin": OTHER_VIN, "range_km": 300}, {"vin": "!!", "range_km": 300}):
            try:
                connectors.ingest_each(conn, vid, body, "test")
            except connectors.ApiError:
                pass
            else:
                raise AssertionError(body)
    assert _live(vid) == {}


# ------------------------------------------------------------------ free signals


def test_a_channel_value_sent_as_a_signal_wakes_the_worker(client):
    vid, h, _pk = _car(client, "my-plugin", "Mine")
    events.dirty.clear()
    assert _post(client, vid, h, "signals", {"signals": {"my_plugin.boost": 1.2}}).status_code == 200
    assert not events.dirty.is_set()  # nothing the sensors show has changed
    assert _post(client, vid, h, "signals", {"signals": {"locked": "unlocked", "ignition": "off"}}).status_code == 200
    assert events.dirty.is_set()


def test_a_delayed_batch_with_a_removal_overwrites_and_removes_nothing_newer(client):
    vid, h, _pk = _car(client, "my-plugin", "Mine")
    first = {"t": _ago(hours=3), "signals": {"my_plugin.gone": "g"}}
    _post(client, vid, h, "batch", first)
    new = _ago(minutes=1)
    _post(client, vid, h, "batch", {"t": new, "signals": {"my_plugin.v": "new", "my_plugin.w": "w"}})
    delayed = {"t": _ago(hours=2), "signals": {"my_plugin.v": "old", "my_plugin.gone": None, "my_plugin.w": None, "my_plugin.x": "x"}}
    assert _post(client, vid, h, "batch", delayed).json()["parts"] == {"signals": 200}
    signals = client.get(f"/api/v1/vehicles/{vid}/signals", headers=h).json()["signals"]
    assert signals["my_plugin.v"] == {"value": "new", "updated": new}
    assert signals["my_plugin.w"]["value"] == "w"  # written after the time of the removal: it stays
    assert "my_plugin.gone" not in signals and signals["my_plugin.x"]["value"] == "x"
    _post(client, vid, h, "batch", {"t": _ago(seconds=0), "signals": {"my_plugin.w": None}})
    assert "my_plugin.w" not in client.get(f"/api/v1/vehicles/{vid}/signals", headers=h).json()["signals"]
