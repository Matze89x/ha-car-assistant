"""Rows as the released page stored them (no name, no correction, settings in fields), opened and saved through the page of rows: every one is kept, in its
order, and reads what it read before - whatever the car says on the day it is opened and on any other day."""

import json
from html.parser import HTMLParser

from tests.test_habridge import home, install  # noqa: F401

from carassistant import db, habridge


class Forms(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows, self.row = {}, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "template":
            self.row = None
        if "data-hb-row" in a:
            self.row = self.rows.setdefault(a["data-hb-row"], {})
        if self.row is not None and tag == "input" and a.get("name") and (a.get("type") != "checkbox" or "checked" in a):
            self.row[a["name"]] = a.get("value", "")


OLD = [
    ("odometer_km", "sensor.a", {"scale": 2.0}),
    ("speed_kmh", "sensor.a", {"unit": "mph", "offset": 1.0}),
    ("range_km", "sensor.a", {"attribute": "x"}),
    ("fuel_level_pct", "sensor.a", {}),
    ("ignition", "binary_sensor.a", {"invert": True}),
    ("charging", "sensor.a", {"yes": ["Laedt jetzt", "running"]}),
    ("plugged", "sensor.a", {"above": 2.5}),
    ("locked", "lock.a", {"attribute": "x", "invert": True}),
    ("charge_state", "sensor.a", {"words": {"charging": ["Laedt jetzt"], "plugged": ["wartet", "steht an"]}}),
    ("charge_mode", "sensor.a", {"attribute": "x"}),
    ("position", "device_tracker.a", {"track": True}),
    ("doors.front_left", "binary_sensor.a", {"invert": True}),
    ("doors.my_hatch", "binary_sensor.a", {}),
    ("windows.roof_old", "binary_sensor.a", {"yes": ["tilted"]}),
    ("lights.fog_old", "light.a", {}),
    ("warnings.old_code", "binary_sensor.a", {"text": "Tuer offen", "invert": True}),
    ("wb_allow", "switch.a", {}),
    ("oil_warning", "sensor.gone", {"above": 1.0}),
]
STATES = ["on", "off", "locked", "unlocked", "5", "12.5", "Laedt jetzt", "wartet", "tilted", "unavailable", "banana", "none"]


def _states(value, x="5"):
    return {
        e: {"entity_id": e, "state": value, "attributes": {"x": x, "latitude": 52.5, "longitude": 13.4}}
        for e in ("sensor.a", "binary_sensor.a", "lock.a", "device_tracker.a", "light.a", "switch.a")
    }


def _readings(pk):
    with db.tx() as conn:
        bound = habridge.bindings(conn, pk)
    out = {}
    for key, row in bound.items():
        slot, part = habridge.split(key)
        said = []
        for value in STATES:
            for x in ("5", "on", True, None, "0042"):
                r = habridge.read(slot, row["entity"], row["options"], _states(value, x), part)
                said.append((r.ok, r.value if r.ok else None, r.text if r.ok else None))
        out[key] = (row["entity"], said, row["options"].get("track"))
    return out


def test_rows_of_the_released_page_survive_open_and_save(client, home):  # noqa: F811
    vid, pk = install(client, fuel="electric")
    home.states = _states("on")
    with db.tx() as conn:
        for key, entity, options in OLD:
            conn.execute("INSERT INTO ha_bindings(addon_pk, slot, entity, options) VALUES(?,?,?,?)", (pk, key, entity, json.dumps(options)))
    before = _readings(pk)
    assert list(before) == [k for k, _e, _o in OLD]
    for now in ("on", "off", "unavailable"):  # opened while the car says this
        home.states = _states(now)
        forms = Forms()
        forms.feed(client.get(f"/v/{vid}/plugins/{pk}/settings").text)
        assert set(forms.rows) - {""} == set(before), set(before) ^ set(forms.rows)
        refused = {}
        for key in before:
            if key == "oil_warning":
                continue  # its entity is gone: it cannot be saved, and stays as it is
            form = {**forms.rows[key], "old": key, "channel": key}
            got = client.post(
                f"/v/{vid}/plugins/{pk}/bridge/row", data=form, headers={"Accept": "application/json", "X-Requested-With": "fetch"}
            ).json()
            if not got.get("ok"):
                refused[key] = got
        assert not refused, refused
        after = _readings(pk)
        assert list(after) == list(before), "order or rows"
        different = {k: (before[k], after[k]) for k in before if before[k] != after[k]}
        assert not different, (
            now,
            list(different),
            {k: [(i, a, b) for i, (a, b) in enumerate(zip(v[0][1], v[1][1], strict=True)) if a != b][:3] for k, v in different.items()},
        )
