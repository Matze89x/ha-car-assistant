"""The trigger of a conversion (owner, 2026-12-22): a constant rule sends its value to the channel now, and the raw value counts as received now -
as if the car had just sent it. A rule that needs a raw value says so while there is none."""

from tests.test_forget import _plugin
from tests.test_web import create_vehicle, slug

from carassistant import db, rawdata, transform


def test_a_constant_conversion_is_sent_to_its_channel_when_triggered(client):
    vid = create_vehicle(client)
    pk, _head = _plugin(client, vid, "trig-a")
    with db.tx() as conn:
        transform.merge(conn, pk, {"alarm_state": '"triggered"'})
    r = client.post(f"/v/{slug(vid)}/plugins/{pk}/rules/trigger", data={"field": "alarm_state"}, follow_redirects=False)
    assert r.status_code == 303
    with db.tx() as conn:
        live = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'alarm_state'", (vid,)).fetchone()
        raw = rawdata.read(conn, pk).get("alarm_state")
    assert live is not None and live["value"] == "triggered"
    assert raw is not None and raw["state"] == "stored"  # the raw value counts as received now


def test_a_conversion_that_needs_a_raw_value_says_so_while_there_is_none(client):
    vid = create_vehicle(client)
    pk, _head = _plugin(client, vid, "trig-b")
    with db.tx() as conn:
        transform.merge(conn, pk, {"oil_temp_c": "value + 1"})
    r = client.post(f"/v/{slug(vid)}/plugins/{pk}/rules/trigger", data={"field": "oil_temp_c"}, follow_redirects=False)
    assert r.status_code == 303 and "rules.trigger_raw" in r.headers["location"]
    with db.tx() as conn:
        assert conn.execute("SELECT 1 FROM live WHERE vehicle_id = ? AND key = 'oil_temp_c'", (vid,)).fetchone() is None


def test_the_background_trigger_answers_what_the_raw_box_shows_now(client):
    vid = create_vehicle(client)
    pk, _head = _plugin(client, vid, "trig-c")
    with db.tx() as conn:
        transform.merge(conn, pk, {"alarm_state": '"triggered"'})
    r = client.post(f"/v/{slug(vid)}/plugins/{pk}/rules/trigger", data={"field": "alarm_state", "ajax": "1"})
    assert r.status_code == 200
    got = r.json()
    assert got["ok"] is True and got["raw"].strip('"') == "triggered" and got["state"] == "stored"
    assert got["when"].startswith(("heute", "today")) and got["out"]  # the time is NOW, as if the car had just sent it


def test_a_text_raw_value_that_is_a_number_is_converted_like_the_car_sent_it(client):
    """The raw value is shown as JSON: a number sent as text stands there as "127.0" - the trigger reads it as the number 127.0."""
    from carassistant import rawdata

    vid = create_vehicle(client)
    pk, _head = _plugin(client, vid, "trig-d")
    with db.tx() as conn:
        transform.merge(conn, pk, {"coolant_temp_c": "value - 40"})
        rawdata.record(conn, pk, {"coolant_temp_c": "127.0"}, {"coolant_temp_c": "stored"})
    r = client.post(f"/v/{slug(vid)}/plugins/{pk}/rules/trigger", data={"field": "coolant_temp_c", "ajax": "1"})
    got = r.json()
    assert got["ok"] is True, got
    with db.tx() as conn:
        live = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'coolant_temp_c'", (vid,)).fetchone()
        shown = rawdata.read(conn, pk)["coolant_temp_c"]["raw"]
    assert live is not None and float(live["value"]) == 87.0
    assert shown == '"127.0"'  # the text the car sent, not the display quoted once more
    again = client.post(f"/v/{slug(vid)}/plugins/{pk}/rules/trigger", data={"field": "coolant_temp_c", "ajax": "1"}).json()
    assert again["ok"] is True and again["raw"] == '"127.0"', again  # a second trigger reads the same number
