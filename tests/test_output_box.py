"""A read-only text box (``textarea`` with ``readonly``): the service writes it, the form shows it and never writes it back."""

import json

from carassistant import addons, db
from test_pagemods import _car

PKG = {
    "id": "output",
    "kind": "integration",
    "name": "Output",
    "version": "1",
    "service": {"entry": "main.py", "routes": [{"prefix": "/o/"}]},
    "settings": [
        {"key": "listing", "type": "textarea", "readonly": True, "rows": 99, "max_length": 10**9},
        {"key": "note", "type": "textarea"},
    ],
}


def test_the_service_writes_a_long_text_and_saving_the_form_keeps_it(client):
    manifest = addons.parse_package(json.dumps(PKG).encode())
    box = manifest["settings"][0]
    assert (box["rows"], box["max_length"], box["service_writable"]) == (30, addons.OUTPUT_MAX, True)
    vid, slug = _car(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()[0]
        pk = addons.add(conn, vid, manifest, source, "0" * 64)
        addons.service_set(conn, addons.get(conn, vid, pk), {"listing": "line\n" * 4000})
        addon = addons.get(conn, vid, pk)
        assert len(addon["vals"]["listing"]) == 20000  # (all of it, not cut at 1,000)
        kept = addons.clean_settings(addon["m"], {"listing": "typed", "note": "x"}, addon["vals"])
        assert kept["listing"] == addon["vals"]["listing"] and kept["note"] == "x"
    page = client.get(f"/v/{slug}/integrations/{pk}/settings").text
    assert 'class="out-box"' in page and 'name="listing"' not in page


def test_a_typed_name_of_an_own_row_becomes_an_id():
    from carassistant import items

    assert items._name_id("  Öl-Temperatur (Motor) ") == "oel_temperatur_motor"
    assert items._name_id("2. Wert") == "row_2_wert"
    assert items._name_id("!!!") == ""
    assert len(items._name_id("x" * 80)) == 32


def test_the_name_of_an_own_row_is_kept_as_typed_and_the_id_stays():
    from carassistant import items

    f = {"key": "s", "catalog": [], "custom": {"fields": [{"key": "unit", "type": "text", "label": "U"}]}}
    f["custom"]["max_rows"] = 5
    first = items.from_form(f, {"s__present": "1", "s__~0__id": "", "s__~0__name": "Öl Temperatur!"})
    assert [(r["id"], r["label"]) for r in first["_custom"]] == [("oel_temperatur", "Öl Temperatur!")]
    again = items.from_form(f, {"s__present": "1", "s__~0__id": "oel_temperatur", "s__~0__name": "Motoröl"}, first)
    assert [(r["id"], r["label"]) for r in again["_custom"]] == [("oel_temperatur", "Motoröl")]


def test_a_signal_named_like_an_own_row_breaks_no_naming_rule(client):
    from carassistant import connectors

    manifest = addons.parse_package(
        json.dumps(
            {
                "id": "rows-a",
                "kind": "plugin",
                "name": "R",
                "version": "1",
                "settings": [
                    {"key": "s", "type": "items", "catalog": [], "custom": {"fields": [{"key": "unit", "type": "text", "label": "U"}]}}
                ],
            }
        ).encode()
    )
    vid, _slug = _car(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()[0]
        pk = addons.add(conn, vid, manifest, source, "0" * 64)
        conn.execute(
            "UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({"s": json.dumps({"_custom": [{"id": "door_left"}]})}), pk)
        )
        assert connectors._row_ids(conn, vid, "rows-a") == {"door_left"}


def test_a_value_field_of_a_row_may_be_a_box():
    from carassistant import items

    fields = items.clean_fields(
        [{"key": "channel", "type": "value", "label": "Channel", "box": True}, {"key": "a", "type": "text", "box": True}]
    )
    assert [f.get("box", False) for f in fields] == [True, False]


def test_a_line_with_a_text_is_filled_by_the_app():
    from carassistant import items

    fields = [
        {"key": "target", "type": "text", "label": "T"},
        {"key": "channel", "type": "value", "label": "Channel", "box": True, "text": "x.custom.{id}", "unless": "target"},
    ]
    setting = {"key": "s", "type": "items", "catalog": [], "custom": {"max_rows": 5, "label": "", "fields": items.clean_fields(fields)}}
    shown = items.view(setting, json.dumps({"_custom": [{"id": "door"}, {"id": "b", "target": "odometer_km"}]}))["custom"]
    got = [next(f["value"] for f in r["fields"] if f["key"] == "channel") for r in shown["rows"]]
    assert got == ["x.custom.door", "odometer_km"]


def test_a_single_interface_field_is_marked():
    from carassistant import items

    fields = items.clean_fields([{"key": "target", "type": "interface", "single": True}, {"key": "other", "type": "interface"}])
    assert [f.get("single", False) for f in fields] == [True, False]


def test_a_setting_may_name_the_row_id_under_the_name():
    from carassistant import items

    raw = {
        "key": "s",
        "type": "items",
        "show_id": True,
        "catalog": [{"id": "outside_temp_c", "label": "T", "icon": "fuel", "fields": [{"key": "last", "type": "value"}]}],
    }
    f = {"key": "s", "type": "items", **items.clean_field(raw)}
    row = items.view(f, "{}")["groups"][0]["rows"][0]
    assert (f["show_id"], row["show_id"]) == (True, "outside_temp_c")


def test_an_own_row_gets_the_chip_of_the_package_and_its_channel_under_the_name():
    from carassistant import items

    raw = {
        "show_id": True,
        "custom": {"icon": "fuel", "fields": [{"key": "channel", "type": "value", "box": True, "text": "x.{id}"}]},
    }
    f = {"key": "s", "type": "items", **items.clean_field(raw)}
    row = items.view(f, json.dumps({"_custom": [{"id": "door"}]}))["custom"]["rows"][0]
    assert (row["chip"], row["show_id"]) == ("fuel", "x.door")


def test_a_setting_may_name_its_rows_by_the_channel():
    from carassistant import items

    raw = {
        "label_from_channel": True,
        "catalog": [{"id": "vin", "label": "VIN (mine)", "fields": []}, {"id": "my_own", "label": "Mine", "fields": []}],
    }
    f = {"key": "s", "type": "items", **items.clean_field(raw)}
    labels = [r["label"] for r in items.localize({**f}, "en")["catalog"]]
    assert labels[0] != "VIN (mine)" and labels[1] == "Mine"
