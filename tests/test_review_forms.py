"""Findings of the review before 0.9.2 in the forms and their scripts: a pre-filled distance with the grouping of the language passes the field's own pattern,
the inspection switch of the registration scan belongs to the form of the car, the question of a done job names the date the server takes, the conversion
trigger is no button with a window, and it writes what the intake would write - also for one door or tyre."""

import json
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest
from tests.test_forget import _plugin, _save
from tests.test_web import create_vehicle, slug

from carassistant import claims, db, rawdata, receipt, transform

APP = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant"


# ------------------------------------------------------------------ distances written with the grouping of the language


def test_every_number_pattern_of_a_template_takes_the_grouping_of_every_language():
    found = 0
    for page in sorted((APP / "templates").glob("*.html")):
        for pattern in re.findall(r'pattern="(\[0-9[^"]*[.,][^"]*)"', page.read_text(encoding="utf-8")):
            found += 1
            for typed in (
                "187108",
                "187.108",
                "187,108",
                "187 108",
                "187\u00a0108",
                "187\u202f108",
                "187'108",
            ):  # (space, no-break, narrow)
                assert re.fullmatch(pattern, typed), (page.name, pattern, typed)
    assert found >= 10


class _Inputs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inputs: list[dict] = []
        self.odo: list[str] = []  # data-odo of a form: app.js writes it into "installed_km"

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "input" and a.get("pattern"):
            self.inputs.append(a)
        if a.get("data-odo") and tag == "form":
            self.odo.append(a["data-odo"])


@pytest.mark.parametrize("lang", ["pl", "fr"])
def test_the_prefilled_distances_of_the_new_forms_pass_their_own_pattern(client, lang):
    vid = create_vehicle(client)
    car = slug(vid)
    client.post("/settings/language", data={"language": lang})
    client.post(f"/v/{car}/odometer", data={"odometer_km": "187108"})
    client.post(f"/v/{car}/maintenance", data={"title": "Oil", "interval_km": "15000"})
    client.keep_nbsp = True  # the bytes as the browser gets them
    grouped = []
    for name in ("service", "parts", "mods", "maintenance", "trips"):
        page = client.get(f"/v/{car}/{name}")
        assert page.status_code == 200, name
        got = _Inputs()
        got.feed(page.text)
        for field in got.inputs:
            if value := field.get("value"):
                assert re.fullmatch(field["pattern"], value), (name, field.get("name"), value)
                grouped.append((name, value))
        for value in got.odo:
            assert re.fullmatch(next((f["pattern"] for f in got.inputs if f.get("name") == "installed_km"), r"[0-9\s.,']*"), value), (
                name,
                value,
            )
    assert any("\u00a0" in v or "\u202f" in v for _n, v in grouped), grouped  # (the language does group with such a space)


# ------------------------------------------------------------------ the switch of the registration scan


def test_the_inspection_switch_of_the_scan_is_part_of_the_form_of_the_car(client, monkeypatch):
    monkeypatch.setattr(receipt, "available", lambda: True)
    vid = create_vehicle(client)
    page = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    box = re.search(r'<input type="checkbox" name="reg_inspection"[^>]*>', page)
    assert box, "no inspection switch in the window of the scan"
    assert ' form="vform"' in box[0], box[0]  # it stands outside the form: without this it is never sent


# ------------------------------------------------------------------ the scripts, in a real browser


def _trigger(client, vid, pk, field):
    got = client.post(f"/v/{slug(vid)}/plugins/{pk}/rules/trigger", data={"field": field, "ajax": "1"})
    assert got.status_code == 200, got.text[:300]
    return got.json()


def _sent(client, vid, addon_id, rules, raw):
    """A plugin with these conversions that has sent ``raw`` (kept as raw data, nothing stored in the channels yet)."""
    pk, head = _plugin(client, vid, addon_id)
    with db.tx() as conn:
        transform.merge(conn, pk, rules)
        if raw:
            rawdata.record(conn, pk, raw, {field: "stored" for field in raw})
    return pk, head


def _value(vid, key):
    with db.tx() as conn:
        row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = ?", (vid, key)).fetchone()
    return row["value"] if row else None


def _raw(pk, field):
    with db.tx() as conn:
        row = rawdata.read(conn, pk).get(field)
    return json.loads(row["raw"]) if row else None


def test_the_trigger_reads_hex_text_as_the_intake_does(client):
    vid = create_vehicle(client)
    pk, head = _sent(client, vid, "trig-hex", {"coolant_temp_c": "value|byte(0)-40"}, None)
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"coolant_temp_c": "0050"}, headers=head).status_code == 200
    assert float(_value(vid, "coolant_temp_c")) == 40
    got = _trigger(client, vid, pk, "coolant_temp_c")
    assert got["ok"] is True, got
    assert float(_value(vid, "coolant_temp_c")) == 40  # not 10: "0050" is two bytes, not the number fifty
    assert _raw(pk, "coolant_temp_c") == "0050"


def test_the_trigger_converts_every_wheel_of_the_tyre_pressures(client):
    vid = create_vehicle(client)
    pk, _head = _sent(client, vid, "trig-tyres", {"tyre_pressure_bar": "value - 1"}, {"tyre_pressure_bar": {"fl": 3.4}})
    got = _trigger(client, vid, pk, "tyre_pressure_bar")
    assert got["ok"] is True, got
    assert json.loads(_value(vid, "tyre_pressure_bar")) == {"fl": 2.4}
    assert _raw(pk, "tyre_pressure_bar") == {"fl": 3.4}


def test_the_trigger_of_one_door_reads_it_out_of_the_doors_and_writes_only_it(client):
    vid = create_vehicle(client)
    pk, _head = _sent(client, vid, "trig-door", {"doors.front_left": "value == 1"}, {"doors": {"front_left": 1, "front_right": 0}})
    got = _trigger(client, vid, pk, "doors.front_left")
    assert got["ok"] is True, got
    assert got["raw"] == "1" and got["state"] == "stored"
    assert json.loads(_value(vid, "doors")) == {"front_left": True}
    assert _raw(pk, "doors") == {"front_left": 1, "front_right": 0}  # what was sent for the other door is still there


def test_a_constant_conversion_of_one_door_needs_no_raw_value(client):
    vid = create_vehicle(client)
    pk, _head = _sent(client, vid, "trig-const", {"doors.front_left": "true"}, None)
    got = _trigger(client, vid, pk, "doors.front_left")
    assert got["ok"] is True, got
    assert json.loads(_value(vid, "doors")) == {"front_left": True}
    assert _raw(pk, "doors") == {"front_left": True}


def test_the_trigger_does_not_say_done_for_a_door_another_plugin_holds(client):
    vid = create_vehicle(client)
    pk, _head = _sent(client, vid, "trig-held", {"doors.front_left": "true"}, {"doors": {"front_right": False}})
    other, _other_head = _plugin(client, vid, "trig-holder")
    with db.tx() as conn:
        claims.register(conn, vid, other, ["doors.front_left"])
    got = _trigger(client, vid, pk, "doors.front_left")
    assert got["ok"] is False, got
    assert _value(vid, "doors") is None and _raw(pk, "doors") == {"front_right": False}


def test_the_trigger_of_a_row_reads_its_parked_text_as_the_row_does(client):
    vid = create_vehicle(client)
    pk, head = _plugin(client, vid, "trig-row")
    _save(client, vid, pk, [{"id": "temp", "channel": "coolant_temp_c"}])
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"temp": "0050"}}, headers=head).status_code == 200
    with db.tx() as conn:
        transform.merge(conn, pk, {"row.temp": "value|byte(0)-40"})
    got = _trigger(client, vid, pk, "row.temp")
    assert got["ok"] is True, got
    assert float(_value(vid, "coolant_temp_c")) == 40


def test_the_trigger_reads_one_of_many_doors_and_never_converts_a_cut_text(client):
    vid = create_vehicle(client)
    doors = {d: "closed" for d in ("front_left", "front_right", "rear_left", "rear_right", "trunk", "hood")}
    pk, _head = _sent(client, vid, "trig-long", {"doors.front_left": 'value == "closed"'}, {"doors": doors})
    assert _raw(pk, "doors") == doors  # longer than 120 characters, kept whole
    assert _trigger(client, vid, pk, "doors.front_left")["ok"] is True
    with db.tx() as conn:
        transform.save(conn, pk, {"oil_service": "value"})
        rawdata.record(conn, pk, {"oil_service": "x" * 200}, {"oil_service": "stored"})
    assert str(_raw_text(pk, "oil_service")).endswith("…")
    assert _trigger(client, vid, pk, "oil_service")["ok"] is False
    assert str(_raw_text(pk, "oil_service")).endswith("…")  # the stored raw value is left as it is


def _raw_text(pk, field):
    with db.tx() as conn:
        return rawdata.read(conn, pk).get(field, {}).get("raw")
