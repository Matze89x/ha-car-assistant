"""A free signal named exactly like a channel that is one value is the channel's value too (owner, 2026-12-22): a hand entry or a plugin's mapping
"armed" for alarm_state reaches the Security page, while a name with a prefix stays a free signal of its own."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from tests.test_messages import _car
from tests.test_web import create_vehicle, slug

from carassistant import addons, connectors, db, forget, linkmap, rowsio, transform, trips, vehiclebackup


def _live(vid, key):
    with db.tx() as conn:
        row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vid, key)).fetchone()
    return row["value"] if row else None


def test_a_signal_named_like_the_alarm_channel_is_the_alarm(client):
    vid, h = _car(client, "Signal Alarm")
    r = client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"alarm_state": "armed"}}, headers=h)
    assert r.status_code == 200
    assert _live(vid, "alarm_state") == "armed"
    assert "Secured" in client.get(f"/v/{slug(vid)}/security").text  # the word the person sees (Gesichert in German)


def test_an_ignition_word_of_a_signal_is_the_yes_no_of_the_channel(client):
    vid, h = _car(client, "Signal Ignition")
    client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"ignition": "on"}}, headers=h)
    assert _live(vid, "ignition") == "on"


def test_a_value_the_channel_refuses_stays_a_free_signal(client):
    vid, h = _car(client, "Signal Refused")
    r = client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"alarm_state": "Armed please"}}, headers=h)
    assert r.status_code == 200
    assert _live(vid, "alarm_state") is None


KEY = "values"


@pytest.fixture(autouse=True)
def _nothing_told_yet():
    """The memory of what a log has said already belongs to the process, not to the fresh database of a test - and so does the connection map's memory
    of what a plugin said a moment ago."""
    connectors._signal_told.clear()
    rowsio._told.clear()
    linkmap._seen.clear()


def _updated(vid, key):
    with db.tx() as conn:
        row = conn.execute("SELECT updated FROM live WHERE vehicle_id = ? AND key = ?", (vid, key)).fetchone()
    return row["updated"] if row else None


def _lines(vid, *words):
    with db.tx() as conn:
        said = [r["message"] for r in conn.execute("SELECT message FROM vehicle_logs WHERE vehicle_id = ?", (vid,))]
    return [m for m in said if any(word in m for word in words)]


def _rows_plugin(client, catalogue, own=()):
    """A car with a plugin whose rows are named like channels (the ``label_from_channel`` case). ``catalogue``: {row id: the channel picked, "" for
    *Disconnected*} (a row that is not named says No); ``own``: own rows the same way. Returns (car, install, headers of the plugin)."""
    target = {"key": "target", "type": "interface", "label": "Channel", "single": True}
    setting = {
        "key": KEY,
        "type": "items",
        "label": "Values",
        "label_from_channel": True,
        "catalog": [{"id": i, "label": i, "fields": [target]} for i in ("coolant_temp_c", "outside_temp_c", "cabin_temp_c")],
        "custom": {"label": "Own", "fields": [target]},
    }
    manifest = {"id": "rows-plugin", "kind": "plugin", "name": "Rows", "version": "1", "settings": [setting]}
    vid = create_vehicle(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    form = {f"{KEY}__items": "1"}
    for row, channel in catalogue.items():
        form |= {f"{KEY}__{row}__on": "1", f"{KEY}__{row}__target": channel}
    for n, (row, channel) in enumerate(own):
        form |= {f"{KEY}__~{n}__id": row, f"{KEY}__~{n}__target": channel}
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data=form).status_code == 303
    return vid, pk, {"Authorization": f"Bearer {token}"}


def _send(client, vid, headers, **signals):
    r = client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": signals}, headers=headers)
    assert r.status_code == 200, r.text


def test_the_raw_value_of_a_row_that_is_not_connected_never_reaches_the_channel(client):
    vid, pk, h = _rows_plugin(client, {"coolant_temp_c": ""}, own=[("oil_temp_c", "")])
    with db.tx() as conn:
        transform.save(conn, pk, {"row.coolant_temp_c": "value - 40"})
    _send(client, vid, h, coolant_temp_c=130, outside_temp_c="n/a", oil_temp_c=57)  # Disconnected, says No, an own row
    assert [_live(vid, k) for k in ("coolant_temp_c", "outside_temp_c", "oil_temp_c")] == [None, None, None]
    rows = client.get(f"/api/v1/vehicles/{vid}/rows", headers=h).json()["rows"]
    assert rows["coolant_temp_c"]["value"] == 90 and rows["oil_temp_c"]["value"] == 57  # the values of the rows, as before
    assert not _lines(vid, "is a channel")  # nothing was tried, so nothing is refused in the log
    _send(client, vid, h, alarm_state="armed")  # no row of this name: still the channel
    assert _live(vid, "alarm_state") == "armed"


def test_a_row_connected_to_its_own_channel_takes_the_signal_another_channel_does_not(client):
    vid, pk, h = _rows_plugin(client, {"coolant_temp_c": "coolant_temp_c", "outside_temp_c": "cabin_temp_c"})
    with db.tx() as conn:
        transform.save(conn, pk, {"coolant_temp_c": "value - 40"})
    _send(client, vid, h, coolant_temp_c=130, outside_temp_c=21)
    assert _live(vid, "coolant_temp_c") == "90"
    assert _live(vid, "outside_temp_c") is None and _live(vid, "cabin_temp_c") is None


def test_an_older_batch_never_replaces_a_newer_channel_value(client):
    vid, h = _car(client, "Signal Times")
    url = f"/api/v1/vehicles/{vid}/batch"
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"oil_temp_c": 90, "alarm_state": "armed"}, headers=h).status_code == 200
    was = _updated(vid, "oil_temp_c")
    old = (datetime.now(UTC) - timedelta(days=2)).isoformat(timespec="seconds")
    late = {"t": old, "signals": {"oil_temp_c": 20, "alarm_state": "triggered", "battery_pct": 40}}
    assert client.post(url, json=late, headers=h).json()["parts"] == {"signals": 200}
    assert _live(vid, "oil_temp_c") == "90" and _updated(vid, "oil_temp_c") == was
    assert _live(vid, "alarm_state") == "armed"
    assert _live(vid, "battery_pct") == "40" and _updated(vid, "battery_pct") == old  # a channel without a value gets it, with its time


def test_the_converted_value_of_the_data_part_is_not_replaced_by_the_raw_signal(client):
    vid, h = _car(client, "Signal Both")
    now = datetime.now(UTC).isoformat(timespec="seconds")
    for body in ({"t": now}, {}):  # with and without a time of the package
        body |= {"data": {"oil_temp_c": 88}, "signals": {"oil_temp_c": 128}}  # (the raw figure would pass the check of the channel, too)
        assert client.post(f"/api/v1/vehicles/{vid}/batch", json=body, headers=h).status_code == 200
        assert _live(vid, "oil_temp_c") == "88"


def test_a_refused_value_is_said_once_not_with_every_delivery(client):
    vid, h = _car(client, "Signal Flood")
    for _ in range(8):
        _send(client, vid, h, fuel_level_pct="55")
    assert 1 <= len(_lines(vid, "'fuel_level_pct' is a channel")) <= 2  # (2: the ten minutes turned over in between)


def test_a_signal_that_reached_its_channel_is_no_naming_mistake_but_a_series_still_is(client):
    vid, _, h = _rows_plugin(client, {})
    _send(client, vid, h, alarm_state="armed", ignition="on")
    batch = {"data": {"oil_temp_c": 90}, "signals": {"oil_temp_c": 130}}
    assert client.post(f"/api/v1/vehicles/{vid}/batch", json=batch, headers=h).status_code == 200
    assert not _lines(vid, "official channel", "no row of this plugin", "does not start with")
    series = {"samples": [{"series": "speed_kmh", "t": 1800000000, "v": 1}]}
    assert client.post(f"/api/v1/vehicles/{vid}/series", json=series, headers=h).status_code == 200
    assert _lines(vid, "'speed_kmh' is (or contains) an official channel")


def test_with_the_refusal_switched_on_a_channel_name_still_is_the_channel(client, monkeypatch):
    monkeypatch.setattr(connectors, "REFUSE_OFFICIAL_NAMES", True)
    vid, h = _car(client, "Signal Later")
    _send(client, vid, h, alarm_state="armed")
    assert _live(vid, "alarm_state") == "armed"
    _send(client, vid, h, alarm_state="Armed please")  # not taken by the channel: stays a free signal, as documented
    assert client.get(f"/api/v1/vehicles/{vid}/signals", headers=h).json()["signals"]["alarm_state"]["value"] == "Armed please"
    for body in ({"signals": {"odometer_km": 5}}, {"signals": {"x.speed_kmh": 5}}):
        assert client.post(f"/api/v1/vehicles/{vid}/signals", json=body, headers=h).status_code == 422
    series = {"samples": [{"series": "speed_kmh", "t": 1800000000, "v": 1}]}
    assert client.post(f"/api/v1/vehicles/{vid}/series", json=series, headers=h).status_code == 422


def test_a_refused_delivery_writes_no_channel(client):
    vid, h = _car(client, "Signal Refusal")
    r = client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"alarm_state": "triggered", "Bad Name": 1}}, headers=h)
    assert r.status_code == 422
    assert _live(vid, "alarm_state") is None  # nothing was stored, so nothing may start the alarm
    part = {"signals": {"fuel_level": 40, "Bad Name": 1}}
    assert client.post(f"/api/v1/vehicles/{vid}/batch", json=part, headers=h).json()["parts"] == {"signals": 422}
    assert _live(vid, "fuel_level") is None


@pytest.mark.parametrize("how", ["delete window", "row off"])
def test_a_channel_value_that_came_as_a_signal_can_be_taken_back(client, how):
    vid, pk, h = _rows_plugin(client, {"outside_temp_c": "outside_temp_c"})
    _send(client, vid, h, outside_temp_c=21, alarm_state="triggered")
    assert _live(vid, "outside_temp_c") == "21" and _live(vid, "alarm_state") == "triggered"
    if how == "row off":
        assert client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data={f"{KEY}__items": "1"}).status_code == 303
        assert _live(vid, "outside_temp_c") is None
    else:
        with db.tx() as conn:
            forget.wipe(conn, addons.get(conn, vid, pk), {"values"})
        assert _live(vid, "outside_temp_c") is None and _live(vid, "alarm_state") is None


def test_a_conversion_of_the_person_reads_the_word_of_the_car(client):
    vid, pk, h = _rows_plugin(client, {})
    with db.tx() as conn:
        transform.save(conn, pk, {"ignition": 'value == "ON"', "locked": 'value == "locked"'})
    _send(client, vid, h, ignition="ON", locked="locked")
    assert _live(vid, "ignition") == "on" and _live(vid, "locked") == "locked"


def test_resent_values_obey_the_row_rule_too(client):
    vid, _, h = _rows_plugin(client, {"coolant_temp_c": ""})
    at = (datetime.now(UTC) - timedelta(minutes=10)).isoformat(timespec="seconds")
    got = client.post(f"/api/v1/vehicles/{vid}/batch", json={"history": [[at, "coolant_temp_c", 130]]}, headers=h)
    assert got.status_code == 200, got.text
    assert _live(vid, "coolant_temp_c") is None
    assert client.get(f"/api/v1/vehicles/{vid}/rows", headers=h).json()["rows"]["coolant_temp_c"]["value"] == 130


def test_a_restored_car_does_not_copy_the_raw_value_of_a_row_into_the_channel(client):
    vid, pk, h = _rows_plugin(client, {"coolant_temp_c": ""})
    with db.tx() as conn:
        transform.save(conn, pk, {"row.coolant_temp_c": "value - 40"})
    _send(client, vid, h, coolant_temp_c=130)
    assert _live(vid, "coolant_temp_c") is None
    with db.tx() as conn:
        copy = vehiclebackup.restore(conn, vehiclebackup.export(conn, vid))
    assert _live(copy, "coolant_temp_c") is None


def test_signals_are_stored_in_the_order_of_post_data_and_the_drives_are_looked_at_once(client, monkeypatch):
    vid, h = _car(client, "Signal Order")
    seen: list[str] = []
    real = connectors.ingest
    looked: list[int] = []

    def _noted(conn, vehicle_id, data, *args, **kwargs):
        seen.extend(k for k in data if k != "measured_at")
        assert kwargs.get("close_drives") is False
        return real(conn, vehicle_id, data, *args, **kwargs)

    monkeypatch.setattr(connectors, "ingest", _noted)
    monkeypatch.setattr(trips, "from_track", lambda conn, vehicle_id: looked.append(vehicle_id))
    _send(client, vid, h, charging=False, alarm_state="armed", battery_pct=80)
    assert seen == ["battery_pct", "charging", "alarm_state"]  # numbers, yes / no, texts
    assert looked == [vid]
