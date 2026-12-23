"""A name written once stays, one channel is not filled by two lists of a plugin, and a channel another plugin sends says so."""

from __future__ import annotations

import json
import re
from pathlib import Path

from tests.test_web import create_vehicle, slug

from carassistant import addons, db, items, pluginsvc, rawdata

SPEC = [
    {
        "id": "official",
        "label": "Official channels",
        "type": "items",
        "catalog": [{"id": "km", "label": "Odometer", "interface": "odometer_km"}],
    },
    {
        "id": "own",
        "key": "own",
        "label": "Own channels",
        "type": "items",
        "custom": {
            "fields": [
                {"key": "label", "type": "text", "label": "Shown name", "once": True},
                {"key": "target", "type": "interface", "label": "Channel"},
            ]
        },
    },
]


def _manifest() -> dict:
    return {"settings": [{"key": s["id"], "label": s["label"], "type": "items", **items.clean_field(s)} for s in SPEC]}


def _form(official: bool, name: str, target: str, rid: str = "row_1") -> dict:
    return {
        "official__items": "1",
        **({"official__km__on": "1"} if official else {}),
        "own__items": "1",
        "own__~0__id": rid,
        "own__~0__label": name,
        "own__~0__target": target,
    }


def test_a_field_written_once_keeps_its_saved_value():
    m = _manifest()
    own = m["settings"][1]
    assert own["custom"]["fields"][0]["once"] is True
    first = items.dump(items.from_form(own, _form(False, "Oil level", ""), ""))
    again = items.from_form(own, _form(False, "Renamed", "", rid=items.parse(first)["_custom"][0]["id"]), first)
    assert again["_custom"][0]["label"] == "Oil level"


def _page() -> dict:
    """The manifest as the settings page has it: the rows in the language of the page, with the choices of the channel fields."""
    m = _manifest()
    for f in m["settings"]:
        f.update(items.localize(f, "en"))
    return m


def _fields(view: dict, part: str) -> list[dict]:
    row = view["custom"]["rows"][0] if part == "row" else view["custom"]["blank"]
    return row.get("more") or row["fields"]


def test_the_saved_name_is_shown_fixed_and_a_new_row_is_not():
    own = _page()["settings"][1]
    first = items.dump(items.from_form(own, _form(False, "Oil level", ""), ""))
    label = next(fd for fd in _fields(items.view({**own, "saved": first}, first), "row") if fd["key"] == "label")
    assert label["locked"] is True and label["value"] == "Oil level"
    assert not any(fd.get("locked") for fd in _fields(items.view({**own, "saved": ""}, first), "row"))


def test_one_channel_is_not_filled_by_two_lists():
    m = _manifest()
    errors = addons.check_settings(m, _form(True, "Kilometres", "odometer_km"), {})
    assert errors == {"own": "err.items", "official": "err.items"}
    assert addons.check_settings(m, _form(True, "Speed", "speed_kmh"), {}) == {}
    assert addons.check_settings(m, _form(False, "Kilometres", "odometer_km"), {}) == {}


def test_what_was_set_up_twice_before_still_saves():
    m = _manifest()
    form = _form(True, "Kilometres", "odometer_km")
    old = {f["key"]: items.dump(items.from_form(f, form, "")) for f in m["settings"]}
    assert addons.check_settings(m, form, old) == {}


def test_the_picker_of_the_other_list_shows_it_taken():
    m = _page()
    official, own = m["settings"]
    values = {"official": items.dump(items.from_form(official, _form(True, "x", ""), "")), "own": ""}
    addons.mark_rows(m, values, values, {"speed_kmh": "Other plugin"})
    options = {o["value"]: o for o in next(fd for fd in _fields(items.view(own, ""), "blank") if fd["type"] == "interface")["options"]}
    assert options["odometer_km"]["taken"] == "Official channels"
    assert options["speed_kmh"]["filled"] == "Other plugin" and "taken" not in options["speed_kmh"]


def test_only_what_another_plugin_sent_lately_and_the_car_took_counts(client):
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name) VALUES('Example')").lastrowid
        pks = [
            conn.execute(
                "INSERT INTO vehicle_addons(vehicle_id, addon_id, kind, manifest, active, created_at) VALUES(?,?,?,?,1,?)",
                (vid, aid, "plugin", f'{{"name": "{aid}"}}', "2026-01-01T00:00:00Z"),
            ).lastrowid
            for aid in ("one", "two")
        ]
        rawdata.record(conn, pks[0], {"speed_kmh": 10, "doors": {"front_left": True}}, {"speed_kmh": "stored", "doors": "stored"})
        rawdata.record(conn, pks[0], {"rpm": 1}, {"rpm": "ignored (taken by two)"})
        got = rawdata.filled(conn, vid, pks[1])
        assert got["speed_kmh"] == got["doors"] == got["doors.front_left"] == "one"
        assert "doors.trunk" not in got and "rpm" not in got
        assert rawdata.filled(conn, vid, pks[0]) == {}


def _named() -> dict:
    """Own rows the person names (no text field ``label``), with a field written once."""
    spec = {
        "id": "named",
        "key": "named",
        "type": "items",
        "custom": {
            "fields": [
                {"key": "address", "type": "text", "label": "Address", "once": True},
                {
                    "key": "mode",
                    "type": "select",
                    "label": "Mode",
                    "once": True,
                    "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
                },
            ]
        },
    }
    return {"key": "named", "label": "Named", "type": "items", **items.clean_field(spec)}


def _named_form(*rows: tuple[str, str, str]) -> dict:
    """The rows as the page posts them: ``(saved id or "", typed name, address)``."""
    form = {"named__items": "1"}
    for n, (rid, name, address) in enumerate(rows):
        form |= {f"named__~{n}__id": rid, f"named__~{n}__name": name, f"named__~{n}__address": address}
    return form


def test_a_new_row_with_the_name_of_a_saved_one_is_new():
    f = _named()
    first = items.dump(items.from_form(f, _named_form(("", "oil", "OLD")), ""))
    replaced = items.from_form(f, _named_form(("", "oil", "NEW")), first)  # taken away and added anew, in one save
    assert replaced["_custom"][0]["address"] == "NEW"
    twice = items.from_form(f, _named_form(("oil", "oil", "OLD"), ("", "oil", "SECOND")), first)
    assert [r["address"] for r in twice["_custom"]] == ["OLD", "SECOND"]  # (the save is refused for the name; nothing typed is lost)
    shown = items.view({**f, "saved": first}, items.dump(twice))["custom"]["rows"]
    kept, new = shown[0], shown[1]
    assert kept["id"] == "oil" and next(fd for fd in (kept.get("more") or kept["fields"]) if fd["key"] == "address")["locked"]
    assert new["id"] == "" and new["name"] == "oil" and not any(fd.get("locked") for fd in (new.get("more") or new["fields"]))


def test_a_fixed_value_the_field_no_longer_allows_can_be_set_again():
    f = _named()
    old = json.dumps({"_custom": [{"id": "oil", "address": "OLD", "mode": "gone"}]})
    form = _named_form(("oil", "oil", "typed")) | {"named__~0__mode": "b"}
    value = items.from_form(f, form, old)
    assert value["_custom"][0]["mode"] == "b" and value["_custom"][0]["address"] == "OLD"
    assert addons.check_settings({"settings": [f]}, form, {"named": old}) == {}
    fields = items.view({**f, "saved": old}, old)["custom"]["rows"][0]
    assert not next(fd for fd in (fields.get("more") or fields["fields"]) if fd["key"] == "mode").get("locked")


def test_a_heading_has_nothing_written_once():
    f = items.clean_field(
        {
            "custom": {"fields": [{"key": "address", "type": "text"}]},
            "headers": {"fields": [{"key": "title", "type": "text", "once": True}]},
        }
    )
    assert "once" not in f["headers"]["fields"][0]


def test_a_row_keeps_its_own_channel_in_the_picker_even_when_another_list_fills_it_too():
    """A greyed-out choice is not sent: a row whose channel was greyed out would lose it at the next save without anybody touching it."""
    m = _page()
    own = m["settings"][1]
    form = _form(True, "Kilometres", "odometer_km")
    old = {f["key"]: items.dump(items.from_form(f, form, "")) for f in m["settings"]}  # (set up twice before this rule)
    addons.mark_rows(m, old, old, {})
    picker = next(fd for fd in _fields(items.view(own, old["own"]), "row") if fd["type"] == "interface")
    assert picker["value"] == "odometer_km"
    assert not next(o for o in picker["options"] if o["value"] == "odometer_km").get("taken")


def test_every_list_counts_when_a_step_shows_only_one_of_them():
    m = _manifest()
    stored = {"official": items.dump(items.from_form(m["settings"][0], _form(True, "x", ""), ""))}
    step = {"settings": [m["settings"][1]]}
    form = {k: v for k, v in _form(False, "Kilometres", "odometer_km").items() if k.startswith("own")}  # (the step sends its list only)
    assert addons.check_settings(step, form, stored) == {}  # (a step alone cannot know)
    assert addons.check_settings(step, form, stored, full=m) == {"own": "err.items"}


def test_the_set_up_step_shows_the_same_as_the_settings_page(client, monkeypatch):
    manifest = {
        "id": "rows-guide",
        "kind": "plugin",
        "name": "Rows",
        "version": "1",
        "settings": [{**SPEC[1], "label": "Own channels"}],
        "setup": {"flow": [{"id": "rows", "type": "form", "settings": ["own"]}]},
    }
    vid = create_vehicle(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)
        conn.execute(
            "UPDATE vehicle_addons SET active = 1, settings = ? WHERE id = ?",
            (json.dumps({"own": json.dumps({"_custom": [{"id": "row_1", "label": "Oil level"}]})}), pk),
        )
    text = client.get(f"/v/{slug(vid)}/plugins/{pk}/guide").text
    assert re.search(r'value="Oil level"[^>]* readonly', text)


def test_a_folding_row_shows_a_saved_name_as_text_in_its_head(client):
    """Rows that fold away (a line ``last``): a saved name written once stands as text beside the chip and the buttons; a new row keeps its field."""
    fields = [*SPEC[1]["custom"]["fields"], {"key": "last", "type": "value", "label": "Last"}]
    manifest = {
        "id": "rows-fold",
        "kind": "plugin",
        "name": "Rows",
        "version": "1",
        "settings": [{**SPEC[1], "custom": {"fields": fields}}],
    }
    vid = create_vehicle(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)
        conn.execute(
            "UPDATE vehicle_addons SET active = 1, settings = ? WHERE id = ?",
            (json.dumps({"own": json.dumps({"_custom": [{"id": "row_1", "label": "Oil level"}]})}), pk),
        )
    text = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    head = text.split('name="own__~0__label"')[0].rsplit('<div class="it-top">', 1)[1]
    assert re.search(r'<span class="it-h" title="[^"]+"><b>Oil level</b>', head)
    assert re.search(r'<input type="hidden" name="own__~0__label" value="Oil level">', text)  # still sent with the form
    assert 'class="it-title" name="own__~0__label"' not in text
    assert re.search(r'<input type="text" class="it-title" name="own__~#__label" value=""', text)  # a new row


def test_every_page_the_app_draws_has_the_place_for_the_manage_buttons():
    templates = Path(addons.__file__).parent / "templates"
    for name in ("chart_page", "display_page", "table_page", "text_page", "module_page", "plan_page", "emergency", "emergency_checklist"):
        text = (templates / f"{name}.html").read_text(encoding="utf-8")
        head = re.search(r"\{% call page_head\(.*?\{% endcall %\}", text, flags=re.S)  # at the top right: inside the header
        assert head and '{% include "_page_manage.html" %}' in head.group(0), name
        assert head.group(0).find('"_page_manage.html"') < head.group(0).find("button primary") or "button primary" not in head.group(0), (
            name
        )


def test_a_step_that_is_drawn_again_still_shows_its_rows(client, monkeypatch):
    """A check the service refuses draws the step once more: a list of rows is no field of the form, it was drawn empty and the next press stored it so."""
    manifest = {
        "id": "rows-check",
        "kind": "plugin",
        "name": "Rows",
        "version": "1",
        "settings": [{**SPEC[1], "label": "Own channels"}],
        "service": {"entry": "service/main.py", "python": ">=3.9", "requirements": [], "routes": [{"prefix": "/priv/", "public": False}]},
        "setup": {"flow": [{"id": "rows", "type": "check", "action": "/priv/check", "settings": ["own"]}]},
    }
    vid = create_vehicle(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)
        conn.execute(
            "UPDATE vehicle_addons SET active = 1, settings = ? WHERE id = ?",
            (json.dumps({"own": json.dumps({"_custom": [{"id": "row_1", "label": "Oil level"}]})}), pk),
        )
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    monkeypatch.setattr(pluginsvc, "ready", lambda pk_: True)
    monkeypatch.setattr(pluginsvc, "ask", lambda *a, **k: (False, "Not now.", {}))
    sent = {"step": "1", "do": "check", "own__items": "1", "own__~0__id": "row_1", "own__~0__label": "Oil level", "own__~0__target": ""}
    got = client.post(f"/v/{slug(vid)}/plugins/{pk}/guide/flow", data=sent)
    assert got.status_code == 422 and "Not now." in got.text
    assert re.search(r'value="Oil level"[^>]* readonly', got.text)
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: False)  # the plugin is switched off meanwhile
    got = client.post(f"/v/{slug(vid)}/plugins/{pk}/guide/flow", data=sent)
    assert got.status_code == 409 and re.search(r'value="Oil level"[^>]* readonly', got.text)
