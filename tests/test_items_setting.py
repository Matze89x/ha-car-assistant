"""A setting of the type ``items`` (docs/plugins.md, "Items"): a catalogue of rows, each with No / Yes and small fields of its own; a row may name an interface of the
Plugin API (Yes takes it for the plugin on this car, No gives it back); the person may add own rows; everything is stored as ONE JSON text and the service reads an object."""

import json
import re
import sys
from pathlib import Path

from tests.test_web import create_vehicle, slug

from carassistant import addons, claims, db, items

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_plugin  # noqa: E402

KEY = "queries"


def _setting(**extra):
    return {
        "key": KEY,
        "type": "items",
        "label": "Readings",
        "catalog": [
            {
                "id": "alpha",
                "label": "Alpha",
                "group": "First",
                "help": "The first reading.",
                "default": True,
                "interface": "speed_kmh",
                "fields": [
                    {"key": "address", "type": "text", "label": "Address", "required": True, "max_length": 12},
                    {"key": "factor", "type": "number", "label": "Factor", "min": 0, "max": 10, "step": 0.5, "default": 1},
                ],
                "l10n": {"de": {"label": "Eins", "group": "Erste", "help": "Die erste Zeile."}},
            },
            {
                "id": "beta",
                "label": "Beta",
                "group": "Second",
                "interface": "heading_deg",
                "fields": [{"key": "address", "type": "text", "label": "Address"}],
            },
            {
                "id": "gamma",
                "label": "Gamma",
                "group": "Second",
                "fields": [
                    {
                        "key": "kind",
                        "type": "select",
                        "label": "Kind",
                        "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}],
                        "required": True,
                    }
                ],
            },
        ],
        "custom": {
            "label": "Own rows",
            "max_rows": 3,
            "fields": [{"key": "address", "type": "text", "label": "Address", "required": True}],
        },
        **extra,
    }


def _plugin(vid, addon_id="items-a", name="Plugin A", settings=None):
    """A plugin without a service on a car and switched on; returns the install."""
    manifest = {"id": addon_id, "kind": "plugin", "name": name, "version": "1", "settings": [settings or _setting()]}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        addons.new_token(conn, vid, addons.get(conn, vid, pk))  # (set up already: a save goes back to the list, not to the token page)
    return pk


def _form(**rows):
    """What the settings page posts: ``alpha={"on": 1, "address": "x"}``; own rows as ``own=[{...}]``."""
    form = {f"{KEY}__items": "1"}
    for row, values in rows.items():
        if row == "own":
            for n, own in enumerate(values):
                form |= {f"{KEY}__~{n}__{k}": v for k, v in own.items()}
            continue
        form |= {f"{KEY}__{row}__{k}": v for k, v in values.items()}
    return form


def _value(client, vid, pk):
    with db.tx() as conn:
        return json.loads(addons.get(conn, vid, pk)["vals"][KEY])


def _save(client, vid, pk, form):
    return client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data=form)


# ------------------------------------------------------------------ the manifest


def test_the_catalogue_is_cleaned_and_counts_as_one_setting():
    [field] = addons.clean_setting_fields([_setting()])
    assert field["type"] == "items" and [r["id"] for r in field["catalog"]] == ["alpha", "beta", "gamma"]
    alpha = field["catalog"][0]
    assert alpha["default"] is True and alpha["interface"] == "speed_kmh" and alpha["group"] == "First"
    assert [f["key"] for f in alpha["fields"]] == ["address", "factor"]
    assert alpha["fields"][0]["max_length"] == 12 and alpha["fields"][0]["required"] is True
    assert alpha["fields"][1] == {
        "key": "factor",
        "type": "number",
        "label": "Factor",
        "min": 0.0,
        "max": 10.0,
        "step": 0.5,
        "default": 1.0,
    }
    assert field["custom"]["max_rows"] == 3 and "default" not in field and "service_writable" not in field
    assert addons.clean_setting_fields([field]) == [field]  # cleaned once = cleaned
    many = [{"key": f"k{i}", "type": "text", "label": "T"} for i in range(200)]
    assert len(addons.clean_setting_fields([*many, _setting()])) == 201  # no limit for the number of settings


def test_bad_rows_and_fields_are_left_out_and_a_catalogue_without_rows_is_a_text_field():
    [field] = addons.clean_setting_fields(
        [
            {
                "key": KEY,
                "type": "items",
                "service_writable": True,
                "catalog": [
                    {"id": "Bad Id", "label": "x"},
                    {"id": "ok", "label": "Ok", "interface": "nonsense"},
                    {"id": "ok", "label": "Twice"},
                    {"id": "measured", "interface": "measured_at"},
                    {
                        "id": "wide",
                        "fields": [
                            {"key": "on", "type": "text"},
                            {"key": "id", "type": "text"},
                            {"key": "t", "type": "text", "max_length": 5000},
                            {"key": "s", "type": "select"},
                            *[{"key": f"f{i}"} for i in range(12)],
                        ],
                    },
                ],
            }
        ]
    )
    assert [r["id"] for r in field["catalog"]] == ["ok", "measured", "wide"]
    assert (
        "interface" not in field["catalog"][0] and "interface" not in field["catalog"][1]
    )  # unknown and measured_at are no interface to take
    keys = [f["key"] for f in field["catalog"][2]["fields"]]
    assert keys == [
        "t",
        "s",
        "f0",
        "f1",
        "f2",
        "f3",
        "f4",
        "f5",
        "f6",
        "f7",
    ]  # the switch and the id are no field names; only the first twelve entries count
    assert field["catalog"][2]["fields"][0]["max_length"] == items.TEXT_DEFAULT  # 5000 is too long: the default
    assert field["catalog"][2]["fields"][1]["type"] == "text"  # a select without choices is a text
    assert "service_writable" not in field
    [plain] = addons.clean_setting_fields([{"key": KEY, "type": "items", "label": "L", "catalog": []}])
    assert plain["type"] == "text"  # nothing to show: a plain text field, as for any unknown type
    only_custom = addons.clean_setting_fields([{"key": KEY, "type": "items", "custom": {"fields": [{"key": "a"}]}}])[0]
    assert only_custom["type"] == "items" and only_custom["catalog"] == [] and only_custom["custom"]["max_rows"] == 0


# ------------------------------------------------------------------ the value


def test_the_form_becomes_one_json_text_and_the_service_reads_an_object():
    manifest = addons.parse_package(
        json.dumps({"id": "items-a", "kind": "plugin", "name": "A", "version": "1", "settings": [_setting()]}).encode()
    )
    form = _form(
        alpha={"on": "1", "address": "  AB12  ", "factor": "2,5"},
        beta={"address": "ignored while No"},
        own=[{"id": "My Row", "address": "ZZ"}, {}],
    )
    assert addons.check_settings(manifest, form, {}) == {}
    values = addons.clean_settings(manifest, form, {})
    assert json.loads(values[KEY]) == {
        "alpha": {"on": True, "address": "AB12", "factor": 2.5},
        "beta": {"on": False},  # No: nothing but the No (what was typed is not kept)
        "gamma": {"on": False},
        "_custom": [{"id": "my_row", "address": "ZZ"}],  # an empty own row is not saved; the name is written the way the app wants it
    }
    assert addons.typed_settings(manifest, values)[KEY] == json.loads(values[KEY])
    assert (
        addons.clean_settings(manifest, {"unrelated": "1"}, {KEY: values[KEY]})[KEY] == values[KEY]
    )  # a form without the catalogue leaves it alone


def test_only_rows_that_say_yes_are_checked():
    manifest = addons.parse_package(
        json.dumps({"id": "items-a", "kind": "plugin", "name": "A", "version": "1", "settings": [_setting()]}).encode()
    )
    assert addons.check_settings(manifest, _form(alpha={"address": ""}), {}) == {}  # No: nothing is required
    assert addons.check_settings(manifest, _form(alpha={"on": "1", "address": ""}), {}) == {KEY: "err.items"}  # Yes: the address is needed
    assert addons.check_settings(manifest, _form(alpha={"on": "1", "address": "x", "factor": "11"}), {}) == {KEY: "err.items"}
    assert addons.check_settings(manifest, _form(alpha={"on": "1", "address": "x", "factor": "many"}), {}) == {KEY: "err.items"}
    assert addons.check_settings(manifest, _form(gamma={"on": "1", "kind": "zzz"}), {}) == {KEY: "err.items"}
    assert addons.check_settings(manifest, _form(gamma={"on": "1", "kind": "b"}), {}) == {}
    field = manifest["settings"][0]
    value = items.from_form(
        field, _form(alpha={"on": "1", "address": "", "factor": "many"}, own=[{"id": "!!!", "address": "x"}, {"id": "ok", "address": ""}])
    )
    assert items.problems(field, value) == {
        "alpha": {"address": "err.required", "factor": "err.number"},
        "~0": {"id": "err.items_id"},
        "~1": {"address": "err.required"},
    }
    twice = items.from_form(field, _form(own=[{"id": "same", "address": "x"}, {"id": "same", "address": "y"}]))
    assert items.problems(field, twice) == {"~1": {"id": "err.items_id"}}  # the name of an own row is used once
    assert items.problems(field, items.from_form(field, _form(alpha={"on": "1", "address": "x"})), taken={"speed_kmh": "Other"}) == {
        "alpha": {"_": "err.interface_taken"}
    }


def test_text_stops_at_its_limit_and_an_empty_field_takes_its_default():
    field = addons.clean_setting_fields([_setting()])[0]
    value = items.from_form(field, _form(alpha={"on": "1", "address": "x" * 50, "factor": ""}))
    assert value["alpha"] == {"on": True, "address": "x" * 12, "factor": 1}  # max_length 12; the empty factor is the default


def test_the_view_groups_rows_and_marks_what_is_wrong():
    field = addons.clean_setting_fields([_setting()])[0]
    raw = items.dump(items.from_form(field, _form(alpha={"on": "1", "address": ""}, own=[{"id": "a", "address": ""}])))
    view = items.view(field, raw, show_problems=True)
    assert [g["name"] for g in view["groups"]] == ["First", "Second"] and [r["id"] for r in view["groups"][1]["rows"]] == ["beta", "gamma"]
    alpha = view["groups"][0]["rows"][0]
    assert alpha["on"] is True and alpha["fields"][0]["error"] == "err.required" and alpha["fields"][1]["value"] == "1"
    assert view["custom"]["rows"][0]["fields"][0]["error"] == "err.required" and view["custom"]["blank"]["id"] == ""
    assert items.view(field, "not json")["groups"][0]["rows"][0]["on"] is False  # a damaged value is nothing: every row says No


def test_the_rows_are_shown_in_the_language_of_the_page_and_a_held_interface_is_marked():
    field = addons.clean_setting_fields([_setting()])[0]
    de = items.localize(field, "de", {"heading_deg": {"pk": 5, "name": "Other"}}, own_pk=9)
    assert [r["label"] for r in de["catalog"]] == ["Eins", "Beta", "Gamma"] and de["catalog"][0]["group"] == "Erste"
    assert de["catalog"][1]["taken"] == "Other" and de["catalog"][1]["taken_pk"] == 5 and "taken" not in de["catalog"][0]
    assert (
        "taken" not in items.localize(field, "de", {"heading_deg": {"pk": 9, "name": "Me"}}, own_pk=9)["catalog"][1]
    )  # the holder itself is no conflict


# ------------------------------------------------------------------ on the car: claims, defaults, the page


def test_a_new_install_starts_with_the_rows_that_ask_for_it_and_yes_takes_the_interface(client):
    vid = create_vehicle(client)
    pk = _plugin(vid)
    with db.tx() as conn:
        assert json.loads(addons.get(conn, vid, pk)["vals"][KEY]) == {
            "alpha": {"on": True, "factor": 1}
        }  # default: true, with the default of its field
        assert claims.held_by(conn, vid, pk) == ["speed_kmh"]
    assert _save(client, vid, pk, _form(alpha={"address": "x"}, beta={"on": "1", "address": "y"})).status_code == 303
    with db.tx() as conn:
        assert claims.held_by(conn, vid, pk) == ["heading_deg"]  # alpha says No now: given back; beta says Yes: taken
    assert _save(client, vid, pk, _form()).status_code == 303
    with db.tx() as conn:
        assert claims.held_by(conn, vid, pk) == []
        assert json.loads(addons.get(conn, vid, pk)["vals"][KEY]) == {
            "alpha": {"on": False},
            "beta": {"on": False},
            "gamma": {"on": False},
            "_custom": [],
        }


def test_a_row_another_plugin_holds_is_not_on_from_the_start_and_cannot_be_switched_on(client):
    vid = create_vehicle(client)
    first = _plugin(vid, "items-a", "Plugin A")
    other = _plugin(vid, "items-b", "Plugin B")
    with db.tx() as conn:
        assert claims.held_by(conn, vid, first) == ["speed_kmh"] and not claims.held_by(conn, vid, other)
        assert addons.get(conn, vid, other)["vals"].get(KEY) in (None, "")  # alpha asks for the interface A holds: nothing is on
    page = client.get(f"/v/{slug(vid)}/plugins/{other}/settings").text
    assert "Occupied by Plugin A" in page and f"/plugins/{first}/settings" in page  # the lock leads to the plugin that holds it
    assert _save(client, vid, other, _form(alpha={"on": "1", "address": "x"}, beta={"on": "1", "address": "y"})).status_code == 303
    with db.tx() as conn:
        assert claims.held_by(conn, vid, other) == ["heading_deg"]  # a hand-made Yes for a held row does not take it
        assert claims.owners(conn, vid)["speed_kmh"]["name"] == "Plugin A"
        assert json.loads(addons.get(conn, vid, other)["vals"][KEY])["alpha"] == {"on": False}


def test_a_wrong_field_comes_back_marked_and_nothing_is_saved(client):
    vid = create_vehicle(client)
    pk = _plugin(vid)
    answer = _save(client, vid, pk, _form(alpha={"on": "1", "address": ""}, own=[{"id": "mine", "address": "typed"}]))
    assert answer.status_code == 400
    assert 'value="mine"' in answer.text and 'value="typed"' in answer.text  # what was typed is shown again
    assert "it-f has-err" in answer.text and "Required field missing" in answer.text
    with db.tx() as conn:
        assert json.loads(addons.get(conn, vid, pk)["vals"][KEY]) == {"alpha": {"on": True, "factor": 1}}  # still what it was


def test_the_page_draws_one_window_per_row_with_the_fields_and_in_german(client):
    vid = create_vehicle(client)
    pk = _plugin(vid)
    _save(client, vid, pk, _form(alpha={"on": "1", "address": "AB12"}, own=[{"id": "mine", "address": "q"}]))
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert page.count("data-it-row") == 3 and page.count("data-it-own") >= 2  # three rows, the own row and the template of a new one
    assert re.search(rf'name="{KEY}__alpha__on" value="1" checked', page) and f'name="{KEY}__~0__id" value="mine"' in page
    assert f'name="{KEY}__items" value="1"' in page and ">Own rows<" in page and ">First<" in page
    assert client.post("/settings/language", data={"language": "de"}).status_code == 303
    german = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert ">Eins<" in german and ">Erste<" in german and "Die erste Zeile." in german and ">Alpha<" not in german


def test_a_long_catalogue_survives_a_car_restore(client):
    vid = create_vehicle(client)
    manifest = {"id": "items-a", "kind": "plugin", "name": "A", "version": "1", "settings": [_setting()]}
    long = json.dumps({"alpha": {"on": True, "address": "x"}, "_custom": [{"id": f"row{n}", "address": "y" * 150} for n in range(20)]})
    assert len(long) > 1000
    entry = {"id": 1, "addon_id": "items-a", "kind": "plugin", "manifest": manifest, "settings": {KEY: long, "other": "z" * 5000}}
    with db.tx() as conn:
        numbers = addons.restore_all(conn, vid, [entry], {})
        stored = json.loads(conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (numbers[1],)).fetchone()["settings"])
    assert stored[KEY] == long and len(stored["other"]) == 4000  # the catalogue is kept whole, other values stop at their limit


def test_the_checker_says_what_was_dropped_and_asks_for_min_app(tmp_path):
    bad = _setting()
    bad["catalog"][0]["fields"] = [*bad["catalog"][0]["fields"], {"key": "on", "type": "text"}]  # 'on' is no field name
    bad["catalog"][1]["interface"] = "not_a_field"
    bad["catalog"].append({"id": "Bad Id", "label": "x"})
    folder = tmp_path / "plugin-a"
    folder.mkdir()
    manifest = {"id": "plugin-a", "kind": "plugin", "name": "A", "version": "1", "settings": [bad]}
    (folder / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    _errors, notes = check_plugin.check(folder)
    text = "\n".join(notes)
    assert "some rows of 'catalog' were dropped" in text and "row 'alpha': some 'fields' were dropped" in text, notes
    assert "row 'beta': 'interface' is not a field" in text and "set 'min_app'" in text, notes
    (folder / "plugin.json").write_text(json.dumps({**manifest, "min_app": "0.7.25"}), encoding="utf-8")
    assert "set 'min_app'" not in "\n".join(check_plugin.check(folder)[1])  # said once is enough: with min_app there is nothing to ask for


def test_a_blank_own_row_is_dropped_even_when_its_fields_have_defaults():
    setting = _setting()
    setting["custom"]["fields"] = [
        {"key": "address", "type": "text", "label": "Address", "required": True},
        {"key": "every", "type": "number", "label": "Every", "default": 300},
    ]
    field = addons.clean_setting_fields([setting])[0]
    form = _form(
        own=[{"id": "", "address": "", "every": ""}, {"id": "", "address": "", "every": ""}, {"id": "real", "address": "x", "every": ""}]
    )
    value = items.from_form(field, form)
    assert value["_custom"] == [{"id": "real", "address": "x", "every": 300}]  # blanks vanish, a real row gets its default
    assert items.problems(field, value) == {}


def test_the_choice_of_a_new_own_row_stands_on_its_default():
    """A choice without a mark would be sent as the FIRST one by the browser, not as the one the package declares."""
    setting = _setting()
    options = [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]
    setting["custom"]["fields"] = [{"key": "kind", "type": "select", "label": "Kind", "options": options, "default": "b"}]
    field = addons.clean_setting_fields([setting])[0]
    assert items.view(field, "")["custom"]["blank"]["fields"][0]["value"] == "b"


# ------------------------------------------------------------------ an own row that picks an interface (kind "interface")


def _own_interface_setting():
    return {
        "key": KEY,
        "type": "items",
        "label": "Queries",
        "catalog": [],
        "custom": {
            "label": "Own queries",
            "max_rows": 5,
            "fields": [
                {"key": "request", "type": "text", "label": "Request", "required": True},
                {"key": "target", "type": "interface", "label": "Fills"},
                {"key": "factor", "type": "number", "label": "Factor", "default": 1},
            ],
        },
    }


def test_an_own_row_picks_an_interface_a_held_one_is_greyed_out_and_refused(client):
    vid = create_vehicle(client)
    _plugin(vid, "holder", "Holder", _setting())  # takes speed_kmh (alpha is on from the start)
    pk = _plugin(vid, "items-own", "Own", _own_interface_setting())
    field = addons.clean_setting_fields([_own_interface_setting()])[0]
    assert items.takes_interfaces(field) and items.custom_interface_keys(field) == ["target"]
    with db.tx() as conn:
        held = claims.owners(conn, vid)
    options = items.localize(field, "en", held, own_pk=pk)["custom"]["fields"][1]["options"]
    by_value = {o["value"]: o for o in options}
    assert "speed_kmh" in by_value and by_value["speed_kmh"].get("taken") == "Holder"
    assert "range_km" in by_value and "taken" not in by_value["range_km"] and "measured_at" not in by_value
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert re.search(r'<option value="speed_kmh"\s+disabled[^>]*>[^<]*Occupied by Holder', page)  # greyed out, with who holds it
    assert re.search(r'<option value="range_km"\s*[^>]*data-note="Open"', page)  # a free one can be picked
    # a held one is refused even in a hand-made request; a free one is taken for the plugin; the empty choice (Disconnected) takes nothing
    bad = _save(
        client, vid, pk, {f"{KEY}__items": "1", f"{KEY}__~0__id": "q1", f"{KEY}__~0__request": "7E0", f"{KEY}__~0__target": "speed_kmh"}
    )
    assert bad.status_code == 400
    with db.tx() as conn:
        assert claims.held_by(conn, vid, pk) == []
    ok = _save(
        client, vid, pk, {f"{KEY}__items": "1", f"{KEY}__~0__id": "q1", f"{KEY}__~0__request": "7E0", f"{KEY}__~0__target": "range_km"}
    )
    assert ok.status_code == 303
    with db.tx() as conn:
        assert claims.held_by(conn, vid, pk) == ["range_km"]
    value = _value(client, vid, pk)
    assert value["_custom"] == [{"id": "q1", "request": "7E0", "target": "range_km", "factor": 1}]
    off = _save(client, vid, pk, {f"{KEY}__items": "1", f"{KEY}__~0__id": "q1", f"{KEY}__~0__request": "7E0", f"{KEY}__~0__target": ""})
    assert off.status_code == 303
    with db.tx() as conn:
        assert claims.held_by(conn, vid, pk) == []  # Disconnected: given back


def test_an_interface_the_plugin_itself_uses_is_greyed_out_in_its_own_rows_and_refused(client):
    vid = create_vehicle(client)
    setting = _own_interface_setting()
    setting["catalog"] = [
        {
            "id": "alpha",
            "label": "Alpha row",
            "default": False,
            "interface": "speed_kmh",
            "fields": [{"key": "address", "type": "text", "label": "Address"}],
        }
    ]
    pk = _plugin(vid, "items-self", "Own", setting)
    row = {
        f"{KEY}__items": "1",
        f"{KEY}__alpha__on": "1",
        f"{KEY}__alpha__address": "22F1",
        f"{KEY}__~0__id": "q1",
        f"{KEY}__~0__request": "7E0",
    }
    bad = _save(client, vid, pk, {**row, f"{KEY}__~0__target": "speed_kmh"})  # the row of the catalogue has it
    assert bad.status_code == 400
    two = _save(
        client,
        vid,
        pk,
        {**row, f"{KEY}__~0__target": "range_km", f"{KEY}__~1__id": "q2", f"{KEY}__~1__request": "7E1", f"{KEY}__~1__target": "range_km"},
    )
    assert two.status_code == 400  # two own rows cannot fill the same one
    ok = _save(client, vid, pk, {**row, f"{KEY}__~0__target": "range_km"})
    assert ok.status_code == 303
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert re.search(r'<option value="speed_kmh"\s+disabled[^>]*>[^<]*Occupied by Alpha row', page)  # greyed out, with the row that has it
    assert re.search(r'<option value="range_km" selected', page)  # its own pick stays pickable


def test_the_single_windows_are_offered_next_to_the_group_and_exclude_it(client):
    vid = create_vehicle(client)
    pk = _plugin(vid, "items-win", "Own", _own_interface_setting())
    base = {f"{KEY}__items": "1", f"{KEY}__~0__id": "q1", f"{KEY}__~0__request": "7E0"}
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert '<option value="windows"' in page and '<option value="windows.front_left"' in page and '<option value="doors.trunk"' in page
    assert _save(client, vid, pk, {**base, f"{KEY}__~0__target": "windows.front_left"}).status_code == 303  # one window
    two = {**base, f"{KEY}__~0__target": "windows.front_left", f"{KEY}__~1__id": "q2", f"{KEY}__~1__request": "7E1"}
    assert _save(client, vid, pk, {**two, f"{KEY}__~1__target": "windows.front_right"}).status_code == 303  # two windows: fine
    assert (
        _save(client, vid, pk, {**two, f"{KEY}__~1__target": "windows"}).status_code == 400
    )  # the whole group on top of one of its windows: no
    assert _save(client, vid, pk, {**two, f"{KEY}__~1__target": "windows.front_left"}).status_code == 400  # the same window twice: no
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert re.search(r'<option value="windows"\s+disabled', page)  # the group is greyed out while a window of it is taken


# ------------------------------------------------------------------ a line to read in a row (type "value") and own rows without a name


def _lines_setting():
    return {
        "key": KEY,
        "type": "items",
        "label": "Readings",
        "catalog": [
            {
                "id": "alpha",
                "label": "Alpha",
                "default": True,
                "fields": [
                    {"key": "address", "type": "text", "label": "Address"},
                    {
                        "key": "source",
                        "type": "value",
                        "label": "Today",
                        "default": "from the car",
                        "placeholder": "ignored",
                        "required": True,
                        "l10n": {"de": {"label": "Heute", "default": "aus dem Auto"}},
                    },
                    {"key": "last", "type": "value", "label": "Last value received"},
                ],
            },
            {"id": "beta", "label": "Beta", "fields": [{"key": "note", "type": "value", "default": "Only a note"}]},
        ],
        "custom": {
            "label": "Own rows",
            "name": False,
            "max_rows": 4,
            "fields": [
                {"key": "address", "type": "text", "label": "Address", "required": True},
                {"key": "last", "type": "value", "label": "Last value received"},
            ],
        },
    }


def _addon(vid, pk):
    with db.tx() as conn:
        return addons.get(conn, vid, pk)


def test_a_line_to_read_is_cleaned_keeps_its_place_and_has_no_input():
    field = addons.clean_setting_fields([_lines_setting()])[0]
    source = field["catalog"][0]["fields"][1]
    assert [f["type"] for f in field["catalog"][0]["fields"]] == ["text", "value", "value"]
    assert source == {
        "key": "source",
        "type": "value",
        "label": "Today",
        "default": "from the car",
        "l10n": {"de": {"label": "Heute", "default": "aus dem Auto"}},
    }  # no placeholder, no unit, never required
    assert field["catalog"][1]["fields"][0]["label"] == ""  # a line may have no label
    assert field["custom"]["name"] is False
    value = items.from_form(field, _form(alpha={"on": "1", "address": "x", "source": "typed", "last": "typed"}))
    assert value["alpha"] == {"on": True, "address": "x"}  # nothing a form says reaches a line
    assert items.problems(field, value) == {}
    german = items.localize(field, "de")["catalog"][0]["fields"][1]
    assert german["label"] == "Heute" and german["default"] == "aus dem Auto"
    shown = items.view(items.localize(field, "de"), dump_ := items.dump({"alpha": {"on": True, "last": "12 V"}}))["groups"][0]["rows"][0][
        "fields"
    ]
    assert [(f["key"], f["value"]) for f in shown] == [
        ("address", ""),
        ("source", "aus dem Auto"),
        ("last", "12 V"),
    ]  # the fixed text until the service writes one
    assert dump_  # (the stored text is what the service wrote)


def test_the_service_writes_a_line_per_row_and_a_save_of_the_page_keeps_it(client):
    vid = create_vehicle(client)
    pk = _plugin(vid, "items-lines", "Lines", _lines_setting())
    key = f"{KEY}.alpha.last"
    with db.tx() as conn:
        assert addons.service_set(conn, addons.get(conn, vid, pk), {key: "12.5 V"}) == [key]
    assert _value(client, vid, pk)["alpha"]["last"] == "12.5 V"
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert re.search(r'class="it-rv">12\.5 V<', page) and 'class="it-rv">from the car<' in page
    assert page.index(f'name="{KEY}__alpha__address"') < page.index(
        'class="it-ro"'
    )  # the line stands where the plugin put it: below the input
    assert _save(client, vid, pk, _form(alpha={"on": "1", "address": "AB"})).status_code == 303
    assert _value(client, vid, pk)["alpha"] == {
        "on": True,
        "address": "AB",
        "last": "12.5 V",
    }  # a save does not wipe what the service wrote
    with db.tx() as conn:  # empty = back to the fixed text
        addons.service_set(conn, addons.get(conn, vid, pk), {key: ""})
    assert "last" not in _value(client, vid, pk)["alpha"]
    with db.tx() as conn:
        addons.service_set(conn, addons.get(conn, vid, pk), {key: 7})
    assert _value(client, vid, pk)["alpha"]["last"] == "7"
    with db.tx() as conn:
        addons.service_set(conn, addons.get(conn, vid, pk), {key: "x" * 500})
    assert len(_value(client, vid, pk)["alpha"]["last"]) == items.MAX_LINE
    assert _save(client, vid, pk, _form()).status_code == 303  # No: a decided No carries no line
    assert _value(client, vid, pk)["alpha"] == {"on": False}


def test_a_line_of_a_row_that_is_off_or_gone_is_ignored_and_a_typo_is_loud(client):
    vid = create_vehicle(client)
    pk = _plugin(vid, "items-lines", "Lines", _lines_setting())
    assert _save(client, vid, pk, _form(alpha={"on": "1"}, own=[{"id": "", "address": "q"}])).status_code == 303
    assert [r["id"] for r in _value(client, vid, pk)["_custom"]] == ["row_1"]
    with db.tx() as conn:
        addon = addons.get(conn, vid, pk)
        assert addons.service_set(conn, addon, {f"{KEY}.beta.note": "x"}) == []  # beta is off: nothing to show it in
        assert addons.service_set(conn, addon, {f"{KEY}.row_9.last": "x"}) == []  # an own row the person took away meanwhile
        assert addons.service_set(conn, addon, {f"{KEY}.row_1.last": "y", f"{KEY}.alpha.last": "z"}) == [
            f"{KEY}.alpha.last",
            f"{KEY}.row_1.last",
        ]
        for bad in (f"{KEY}.alpha.address", f"{KEY}.alpha.nope", f"{KEY}.row_1.address", "other.alpha.last"):
            try:
                addons.service_set(conn, addons.get(conn, vid, pk), {bad: "x"})
            except addons.SettingError as exc:
                assert exc.code == "not_writable", bad
            else:
                raise AssertionError(bad)
        try:
            addons.service_set(conn, addons.get(conn, vid, pk), {f"{KEY}.alpha.last": True})
        except addons.SettingError as exc:
            assert exc.code == "invalid_value"
        else:
            raise AssertionError("a yes / no is no text")
    value = _value(client, vid, pk)
    assert value["alpha"]["last"] == "z" and value["_custom"][0]["last"] == "y" and "note" not in value["beta"]


def test_the_lines_are_part_of_what_the_administrator_approves_and_the_api_lists_them(client):
    manifest = addons.parse_package(
        json.dumps({"id": "items-lines", "kind": "plugin", "name": "Lines", "version": "1", "settings": [_lines_setting()]}).encode()
    )
    assert addons.line_keys(manifest) == [f"{KEY}.<row>.last", f"{KEY}.<row>.note", f"{KEY}.<row>.source"]
    plain = {
        **manifest,
        "settings": [
            {
                **manifest["settings"][0],
                "catalog": [{**r, "fields": [f for f in r["fields"] if f["type"] != "value"]} for r in manifest["settings"][0]["catalog"]],
            }
        ],
    }
    assert addons.approval_fingerprint({**manifest, "service": {"entry": "x"}}) != addons.approval_fingerprint(
        {**plain, "service": {"entry": "x"}}
    )
    vid = create_vehicle(client)
    pk = _plugin(vid, "items-lines", "Lines", _lines_setting())
    assert _save(client, vid, pk, _form(alpha={"on": "1"}, own=[{"id": "", "address": "q"}])).status_code == 303
    addon = _addon(vid, pk)
    assert addons.line_keys(addon["m"], addon["vals"]) == [f"{KEY}.alpha.last", f"{KEY}.alpha.source", f"{KEY}.row_1.last"]  # beta is off
    with db.tx() as conn:
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    h = {"Authorization": f"Bearer {token}"}
    listed = client.get(f"/api/v1/vehicles/{vid}/plugin-settings", headers=h).json()["writable"]
    assert f"{KEY}.row_1.last" in listed and f"{KEY}.beta.note" not in listed
    put = client.put(f"/api/v1/vehicles/{vid}/plugin-settings", headers=h, json={"values": {f"{KEY}.row_1.last": "fine"}})
    assert put.status_code == 200 and put.json()["changed"] == [f"{KEY}.row_1.last"]
    nothing = client.put(f"/api/v1/vehicles/{vid}/plugin-settings", headers=h, json={"values": {f"{KEY}.beta.note": "x"}})
    assert nothing.status_code == 200 and nothing.json()["changed"] == []


def test_own_rows_without_a_name_get_their_ids_from_the_app():
    field = addons.clean_setting_fields([_lines_setting()])[0]
    form = _form(own=[{"id": "", "address": "a"}, {"id": "", "address": "b"}, {"id": "", "address": ""}])
    first = items.from_form(field, form)
    assert [(r["id"], r["address"]) for r in first["_custom"]] == [("row_1", "a"), ("row_2", "b")]  # a blank row is no row
    # the ids travel with the page; a new row gets the next number above the highest one in use, an old row keeps its id (and what the service wrote)
    stored = items.dump({"_custom": [{"id": "row_1", "address": "a", "last": "1"}, {"id": "row_2", "address": "b"}]})
    again = _form(own=[{"id": "row_2", "address": "b"}, {"id": "row_1", "address": "a"}, {"id": "", "address": "c"}])
    second = items.from_form(field, again, stored)
    assert [(r["id"], r.get("last")) for r in second["_custom"]] == [("row_2", None), ("row_1", "1"), ("row_3", None)]
    clash = items.from_form(
        field, _form(own=[{"id": "row_1", "address": "a"}, {"id": "row_1", "address": "b"}, {"id": "Bad Id!", "address": "c"}])
    )
    assert [r["id"] for r in clash["_custom"]] == ["row_1", "row_2", "row_3"]  # an id that is taken or wrong is made new
    assert items.problems(field, clash) == {}
    named = {**_lines_setting()}
    named["custom"] = {k: v for k, v in named["custom"].items() if k != "name"}
    assert "name" not in addons.clean_setting_fields([named])[0]["custom"]


def test_the_page_draws_no_name_field_for_own_rows_without_a_name(client):
    vid = create_vehicle(client)
    pk = _plugin(vid, "items-lines", "Lines", _lines_setting())
    assert _save(client, vid, pk, _form(alpha={"on": "1"}, own=[{"id": "", "address": "q"}])).status_code == 303
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert f'<input type="hidden" name="{KEY}__~0__id" value="row_1" data-it-id>' in page
    assert f'name="{KEY}__~0__id" value="row_1" maxlength' not in page and "Own row<" in page
    assert re.search(rf'name="{KEY}__~#__id" value=""', page)  # the template of a new row: no id yet


def test_the_checker_names_the_newer_abilities_of_items(tmp_path):
    folder = tmp_path / "plugin-b"
    folder.mkdir()
    manifest = {"id": "plugin-b", "kind": "plugin", "name": "B", "version": "1", "settings": [_lines_setting()]}
    (folder / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert "'value' line in a row" in "\n".join(check_plugin.check(folder)[1])
    plain = _setting()
    (folder / "plugin.json").write_text(json.dumps({**manifest, "settings": [plain]}), encoding="utf-8")
    assert "'value' line in a row" not in "\n".join(check_plugin.check(folder)[1])


def test_the_automatic_menu_leaves_out_what_a_catalogue_row_already_decides():
    manifest = {
        "kind": "plugin",
        "interfaces": [{"direction": "sends", "fields": ["speed_kmh", "range_km", "windows", "odometer_km"]}],
        "settings": [
            {
                "key": KEY,
                "type": "items",
                "catalog": [
                    {"id": "r", "label": "R", "interface": "range_km"},
                    {"id": "w", "label": "W", "interface": "windows.front_left"},
                ],
            }
        ],
    }
    assert addons.auto_offers(manifest) == ["speed_kmh", "odometer_km"]  # the row decides range_km, a single window excludes its group
    del manifest["settings"][0]["catalog"]
    assert addons.auto_offers(manifest) == ["speed_kmh", "range_km", "windows", "odometer_km"]


def test_saving_the_settings_of_a_plugin_stays_on_its_settings_page(client):
    vid = create_vehicle(client)
    pk = _plugin(vid)
    done = _save(client, vid, pk, _form(alpha={"on": "1", "address": "x"}))
    assert done.status_code == 303 and "/plugins/items-a/settings?m=saved" in done.headers["location"]
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings?m=saved")
    assert page.status_code == 200 and "Saved" in page.text


def test_fields_declared_once_apply_to_every_row_and_a_row_sets_its_own_defaults():
    setting = {
        "key": KEY,
        "type": "items",
        "fields": [
            {"key": "req", "type": "text", "label": "Request"},
            {"key": "factor", "type": "number", "label": "Factor", "default": 1},
            {"key": "last", "type": "value", "label": "Last", "default": "none"},
        ],
        "catalog": [
            {
                "id": "rpm",
                "label": "Engine speed",
                "values": {"req": "010C", "factor": 0.25, "nope": "x"},
                "fields": [{"key": "hdr", "type": "text", "label": "Header"}],
            },
            {
                "id": "temp",
                "label": "Temperature",
                "values": {"hdr": "7E0", "req": "x" * 500, "factor": "many"},
                "fields": [{"key": "hdr", "type": "text", "label": "Header"}, {"key": "req", "type": "text", "label": "Again"}],
            },
            {"id": "plain", "label": "Plain"},
        ],
    }
    field = addons.clean_setting_fields([setting])[0]
    rpm, temp, plain = field["catalog"]
    assert [f["key"] for f in rpm["fields"]] == ["req", "factor", "last", "hdr"]  # the shared fields first, then the row's own
    assert [(f["key"], f.get("default")) for f in rpm["fields"]] == [("req", "010C"), ("factor", 0.25), ("last", "none"), ("hdr", None)]
    assert [f["key"] for f in temp["fields"]] == ["req", "factor", "last", "hdr"]  # a key twice counts once, the shared one wins
    assert (
        temp["fields"][0]["default"] == "x" * 80 and temp["fields"][1]["default"] == 1
    )  # a default is held to the field: the text is cut, a bad number is no default
    assert [f["key"] for f in plain["fields"]] == ["req", "factor", "last"]
    assert items.defaults(field) is None and field["catalog"][0]["id"] == "rpm"
    many = {**setting, "fields": [{"key": f"s{i}", "type": "text"} for i in range(11)]}
    assert [len(r["fields"]) for r in addons.clean_setting_fields([many])[0]["catalog"]] == [
        12,
        12,
        11,
    ]  # at most 12 in all, shared ones included
    form = _form(rpm={"on": "1", "req": "", "factor": "", "hdr": "7E0"})
    value = items.from_form(field, form)
    assert value["rpm"] == {"on": True, "req": "010C", "factor": 0.25, "hdr": "7E0"}  # an empty field takes the default of ITS row


def test_a_manifest_up_to_90_kb_is_read():
    assert addons.MAX_MANIFEST == 90_000


def test_the_start_switches_on_the_undecided_rows_with_default_true_of_an_installed_plugin_once(client):
    """Owner 2026-12-12: a plugin from before the start: a row with ``default: true`` that nobody decided goes ON - once; what the person decided stays."""
    vid = create_vehicle(client)
    pk = _plugin(vid)  # alpha has default: true
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET settings = '{}' WHERE id = ?", (pk,))  # installed before: nothing decided
        claims.release(conn, pk)
        assert addons.start_catalogs(conn) == 1
    assert _value(client, vid, pk)["alpha"]["on"] is True
    with db.tx() as conn:
        assert addons.start_catalogs(conn) == 0  # nothing left undecided
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({KEY: json.dumps({"alpha": {"on": False}})}), pk))
        assert addons.start_catalogs(conn) == 0  # a decided No stays a No
    assert _value(client, vid, pk)["alpha"] == {"on": False}


# ------------------------------------------------------------------ a row that WISHES a field of the Plugin API (a field of the type "interface" with a default)


def _wish_setting():
    return {
        "key": KEY,
        "type": "items",
        "label": "Lines",
        "fields": [{"key": "target", "type": "interface", "label": "Fills"}],
        "catalog": [
            {"id": "km", "label": "Kilometres", "default": True, "values": {"target": "odometer_km"}},
            {"id": "km2", "label": "Kilometres again", "values": {"target": "odometer_km"}},
            {"id": "speed", "label": "Speed", "values": {"target": "speed_kmh"}},
            {"id": "time", "label": "Time", "values": {"target": "measured_at"}},
        ],
    }


def _shown(field, stored, held=None, own_pk=1):
    view = items.view(items.localize(field, "en", held, own_pk), stored)
    return {r["id"]: r["fields"][0]["value"] for g in view["groups"] for r in g["rows"]}


def test_a_wished_interface_is_preselected_while_it_is_free():
    field = addons.clean_setting_fields([_wish_setting()])[0]
    assert items.takes_interfaces(field)
    # the first row that wishes a field gets it; the time of a reading is no field to wish
    assert _shown(field, "") == {"km": "odometer_km", "km2": "", "speed": "speed_kmh", "time": ""}
    # held by another plugin: Disconnected
    assert _shown(field, "", {"odometer_km": {"pk": 2, "name": "Other"}})["km"] == ""
    # switched on before, nothing stored: preselected, and taken only with the next save
    stored = items.dump({"km": {"on": True}})
    assert _shown(field, stored)["km"] == "odometer_km" and items.chosen(field, stored) == []


def test_the_pick_is_what_the_plugin_takes_and_disconnected_stays():
    field = addons.clean_setting_fields([_wish_setting()])[0]
    start = items.defaults(field)
    assert items.parse(start) == {"km": {"on": True, "target": "odometer_km"}} and items.chosen(field, start) == ["odometer_km"]
    assert items.parse(items.defaults(field, {"odometer_km"})) == {"km": {"on": True}}
    off = items.from_form(field, {f"{KEY}__km__on": "1", f"{KEY}__km__target": ""})
    assert off["km"] == {"on": True, "target": ""} and items.chosen(field, off) == []
    assert _shown(field, items.dump(off))["km"] == ""  # the wish does not come back
    other = items.from_form(field, {f"{KEY}__km__on": "1", f"{KEY}__km__target": "range_km"})
    assert items.chosen(field, other) == ["range_km"]
    twice = {"km": {"on": True, "target": "range_km"}, "km2": {"on": True, "target": "range_km"}}
    assert items.problems(field, twice) == {"km2": {"target": "err.interface_used_here"}}
    assert items.problems(field, other, {"range_km": "Other"}) == {"km": {"target": "err.interface_taken"}}


def test_a_sortable_catalogue_keeps_the_order_of_the_page():
    from carassistant import items

    spec = {"key": "q", "type": "items", **items.clean_field({"sortable": True, "catalog": [{"id": "a"}, {"id": "b"}, {"id": "c"}]})}
    assert spec["sortable"] is True
    value = items.from_form(spec, {"q__c__at": "1", "q__a__at": "1", "q__b__at": "1", "q__a__on": "1"})
    assert value["_order"] == ["c", "a", "b"] and value["a"] == {"on": True}
    assert [r["id"] for r in items.view(spec, items.dump(value))["groups"][0]["rows"]] == ["c", "a", "b"]
    assert items.from_form(spec, {}, items.dump(value))["_order"] == ["c", "a", "b"]  # a form without the catalogue keeps it


def test_a_tab_with_lines_to_read_only_is_marked():
    from carassistant import addons

    fields = addons.clean_setting_fields(
        [
            {"type": "tab", "id": "a", "columns": 1},
            {"type": "value", "key": "v", "label": "V"},
            {"type": "tab", "id": "b"},
            {"type": "text", "key": "t"},
        ]
    )
    first, second = addons.settings_tabs(fields)
    assert first["read"] and first["single"] and not second["read"] and not second["single"]


def test_an_update_starts_the_rows_it_brings_at_once(client):
    from carassistant import addons, db, items

    vid = create_vehicle(client)
    before = [{"type": "multiselect", "key": "q", "label": "Q", "options": [{"value": "a", "label": "A"}], "default": "a"}]
    after = [{"type": "items", "key": "q", "label": "Q", "catalog": [{"id": "a", "default": True}, {"id": "b"}]}]
    pk = _plugin(vid, "items-update", "Update", before[0])
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", ('{"q": "a"}', pk))
        addon = addons.get(conn, vid, pk)
        manifest = addons.parse_package(json.dumps({"id": "items-update", "name": "Update", "version": "2", "settings": after}).encode())
        addons.update_manifest(conn, addon, manifest)
        stored = json.loads(conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()[0])
    assert items.parse(stored["q"]) == {"a": {"on": True}}


def test_a_label_of_zero_width_spaces_draws_no_legend(client):
    vid = create_vehicle(client)
    spec = {"type": "items", "key": "q", "label": "\u200b", "catalog": [{"id": "a"}]}
    pk = _plugin(vid, "items-bare", "Bare", spec)
    with db.tx() as conn:
        slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vid,)).fetchone()["slug"]
    html = client.get(f"/v/{slug}/plugins/{pk}/settings").text
    assert 'data-items="q" aria-label="q"' in html and "<legend>\u200b</legend>" not in html


def test_a_row_with_a_condition_carries_it_to_the_page(client):
    vid = create_vehicle(client)
    cond = {"key": "plug", "equals": "x"}
    spec = {"type": "items", "key": "q", "label": "Q", "sortable": True, "catalog": [{"id": "a", "show_if": cond}, {"id": "b"}]}
    pk = _plugin(vid, "items-cond", "Cond", spec)
    with db.tx() as conn:
        slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vid,)).fetchone()["slug"]
    html = client.get(f"/v/{slug}/plugins/{pk}/settings").text
    assert 'data-sort-id="a" data-showif-key="plug" data-showif-eq="x"' in html and 'data-sort-id="b">' in html


def test_a_text_field_may_offer_a_search():
    spec = [
        {
            "key": "hdr",
            "label": "Unit",
            "max_length": 3,
            "search": [{"value": "7E0", "label": "Engine", "hint": "usual", "l10n": {"de": {"label": "Motor"}}}, {"value": "toolong"}, "x"],
        }
    ]
    field = items.clean_fields(spec)[0]
    assert field["search"] == [{"value": "7E0", "label": "Engine", "hint": "usual", "l10n": {"de": {"label": "Motor"}}}]


def _headers_setting(**extra):
    setting = _lines_setting()
    setting["custom"]["max_rows"] = 5
    setting["headers"] = {"label": "Add category", "fields": [{"key": "title", "type": "text", "label": "Title", "max_length": 40}]}
    return {**setting, **extra}


def test_headings_are_a_second_kind_of_own_entry_in_the_same_list():
    field = addons.clean_setting_fields([_headers_setting(sortable=True)])[0]
    assert field["headers"]["label"] == "Add category" and [fd["key"] for fd in field["headers"]["fields"]] == ["title"]
    assert "headers" not in addons.clean_setting_fields([_lines_setting()])[0]  # no second button without the block
    form = _form(
        own=[
            {"kind": "header", "title": "Engine"},
            {"id": "", "address": "a"},
            {"kind": "header", "title": ""},
            {"kind": "header", "title": "Body"},
        ]
    )
    value = items.from_form(field, form)
    assert value["_custom"] == [
        {"id": "head_1", "kind": "header", "title": "Engine"},
        {"id": "row_1", "address": "a"},
        {"id": "head_2", "kind": "header", "title": "Body"},
    ]  # a heading without a title is no heading; the order is the order of the form
    assert items.problems(field, value) == {}
    # a heading is no row: nobody reads it as one
    assert items.chosen(field, items.dump(value)) == []
    again = items.from_form(
        field,
        _form(own=[{"id": "head_2", "kind": "header", "title": "Body"}, {"id": "", "kind": "header", "title": "New"}]),
        items.dump(value),
    )
    assert [r["id"] for r in again["_custom"]] == ["head_2", "head_3"]  # a heading keeps its id, a new one gets the next number


def test_headings_and_own_rows_count_together_against_the_limit():
    field = addons.clean_setting_fields([_headers_setting()])[0]
    rows = [{"kind": "header", "title": f"H{n}"} if n % 2 else {"id": "", "address": f"a{n}"} for n in range(9)]
    assert len(items.from_form(field, _form(own=rows))["_custom"]) == 5  # max_rows of custom: 5, headings included
    big = _headers_setting()
    big["custom"]["max_rows"] = 60
    assert addons.clean_setting_fields([big])[0]["custom"]["max_rows"] == 60  # (what the package asks for)
    big["custom"]["max_rows"] = 500
    assert addons.clean_setting_fields([big])[0]["custom"]["max_rows"] == 500  # no upper limit
    del big["custom"]["max_rows"]
    assert addons.clean_setting_fields([big])[0]["custom"]["max_rows"] == 0  # without one: as many as wanted


def test_the_page_draws_two_buttons_and_a_handle_on_every_own_entry(client):
    vid = create_vehicle(client)
    pk = _plugin(vid, "items-heads", "Heads", _headers_setting(sortable=True))
    form = _form(alpha={"on": "1"}, own=[{"kind": "header", "title": "Engine"}, {"id": "", "address": "q"}])
    assert _save(client, vid, pk, form).status_code == 303
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert f'name="{KEY}__~0__kind" value="header"' in page and f'name="{KEY}__~0__title" value="Engine"' in page
    assert page.count("data-it-own") >= 3 and "data-it-new-header" in page and 'data-tpl="header"' in page
    assert "<span>Add category</span>" in page and page.count('class="grip"') >= 2


def test_sortable_also_holds_when_the_catalogue_is_empty_and_only_own_rows_exist():
    setting = _headers_setting(sortable=True)
    setting["catalog"] = []
    field = addons.clean_setting_fields([setting])[0]
    assert field["sortable"] is True and field["custom"] and field["headers"]
    assert (
        items.view(field, items.dump({"_custom": [{"id": "head_1", "kind": "header", "title": "A"}]}), False)["custom"]["sortable"] is True
    )


def test_the_heading_button_and_its_field_speak_the_language_of_the_page():
    setting = _headers_setting()
    setting["headers"]["l10n"] = {"de": {"label": "Kategorie hinzufügen"}}
    setting["headers"]["fields"][0]["l10n"] = {"de": {"label": "Titel"}}
    field = addons.clean_setting_fields([setting])[0]
    de = items.localize(field, "de")["headers"]
    assert de["label"] == "Kategorie hinzufügen" and de["fields"][0]["label"] == "Titel"
    en = items.localize(field, "en")["headers"]
    assert en["label"] == "Add category" and en["fields"][0]["label"] == "Title"


def test_the_colour_follows_the_heading_above_until_the_next_heading_comes():
    field = addons.clean_setting_fields([_headers_setting(sortable=True)])[0]
    value = {
        "_custom": [
            {"id": "row_1", "address": "a"},
            {"id": "head_1", "kind": "header", "title": "A"},
            {"id": "row_2", "address": "b"},
            {"id": "row_3", "address": "c"},
            {"id": "head_2", "kind": "header", "title": "B"},
            {"id": "row_4", "address": "d"},
        ]
    }
    rows = items.view(field, items.dump(value), False)["custom"]["rows"]
    assert [r["tone"] for r in rows] == [5, 1, 1, 1, 6, 6]  # grey above the first heading, then the colours of the headings in turn


def test_a_field_may_ask_to_be_half_wide_and_a_row_may_carry_twelve_fields():
    from carassistant import items

    fields = items.clean_fields(
        [
            {"key": "shape", "type": "select", "label": "Shown as", "options": [{"value": "n", "label": "Number"}]},
            {"key": "view", "type": "select", "label": "View", "width": "half", "options": [{"value": "a", "label": "A"}]},
            {"key": "x", "type": "number", "label": "X", "width": "wide"},  # any other word: no width
            {"key": "v", "type": "value", "label": "Read only", "width": "half"},  # a line to read has no width
        ]
    )
    assert fields[1]["width"] == "half" and "width" not in fields[0] and "width" not in fields[2] and "width" not in fields[3]
    twelve = items.clean_fields([{"key": f"f{i}", "type": "text", "label": str(i)} for i in range(14)])
    assert len(twelve) == 12


def test_an_own_row_without_channel_is_only_saved_with_a_name():
    fields = [
        {"key": "label", "type": "text", "label": "Name"},
        {"key": "target", "type": "interface", "label": "Channel"},
        {"key": "last", "type": "value", "label": "Last"},
    ]
    setting = {"key": "q", "type": "items", "label": "Q", "catalog": [], "custom": {"name": False, "fields": fields}}
    field = addons.clean_setting_fields([setting])[0]

    def wrong(**row):
        return items.problems(field, {items.CUSTOM: [{"id": "row_1", **row}]})

    assert wrong() == wrong(label="  ") == {"~0": {"label": "items.err_name"}}  # an own channel needs a name
    assert wrong(label="Soot") == {} and wrong(target="dpf_soot_g") == {}  # a row that fills an official channel is that channel


def test_the_page_asks_who_holds_a_channel_now_and_says_what_it_knew(client):
    vid = create_vehicle(client)
    holder = _plugin(vid, "holder", "Holder", _setting())  # takes speed_kmh
    pk = _plugin(vid, "items-own", "Own", _own_interface_setting())
    url = f"/v/{slug(vid)}/plugins/{pk}/channels"
    got = client.get(url)
    assert got.status_code == 200 and got.headers["cache-control"] == "no-store"
    assert got.json()["taken"]["speed_kmh"] == "Holder" and "range_km" not in got.json()["taken"]
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert f'data-channels="{url}"' in page and re.search(r'data-others="\{&#34;speed_kmh&#34;: ?&#34;Holder&#34;', page)
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET active = 0 WHERE id = ?", (holder,))
    assert client.get(url).json() == {"taken": {}}  # switched off meanwhile: free
    assert client.get(f"/v/{slug(vid)}/plugins/999999/channels").status_code == 404
    assert " data-first" in page  # never saved yet: the Save stays below
    assert _save(client, vid, pk, {f"{KEY}__items": "1"}).status_code == 303
    assert (
        " data-first" not in client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    )  # saved: nothing to save until something is changed


def test_a_channel_the_page_only_preselects_is_marked_until_it_is_stored(client):
    from carassistant import addons, db

    vid = create_vehicle(client)
    line = {"key": "last", "type": "value", "label": "Last"}
    wish = {"key": "target", "type": "interface", "label": "Channel", "default": "speed_kmh"}
    pk = _plugin(
        vid, "items-wish", "Wish", {"type": "items", "key": "q", "label": "Q", "catalog": [{"id": "a", "default": True, "fields": [line]}]}
    )
    with db.tx() as conn:
        conn.execute(
            "UPDATE vehicle_addons SET settings = ?, status = 'configured' WHERE id = ?",
            (json.dumps({"q": json.dumps({"a": {"on": True}})}), pk),
        )
        after = {"type": "items", "key": "q", "label": "Q", "catalog": [{"id": "a", "default": True, "fields": [wish, line]}]}
        manifest = addons.parse_package(json.dumps({"id": "items-wish", "name": "Wish", "version": "2", "settings": [after]}).encode())
        addons.update_manifest(conn, addons.get(conn, vid, pk), manifest)
        slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vid,)).fetchone()["slug"]
    address = f"/v/{slug}/plugins/{pk}/settings"
    assert "data-unstored" in client.get(address).text  # shown as chosen, stored only by the next Save
    client.post(f"/v/{slug}/plugins/{pk}/setup", data={"q__items": "1", "q__a__on": "1", "q__a__target": "speed_kmh"})
    assert "data-unstored" not in client.get(address).text


def test_a_choice_that_is_no_longer_offered_stays_until_another_is_picked():
    """A newer version of a package drops a choice: the saved one is neither swapped for the first one by a save nor refused."""
    field = {"key": "mode", "type": "select", "label": "Mode", "options": [{"value": "a", "label": "A"}, {"value": "b", "label": "B"}]}
    f = {
        "key": "rows",
        "type": "items",
        "catalog": [{"id": "one", "label": "One", "fields": [field]}],
        "custom": {"max_rows": 4, "fields": [field]},
    }
    stored = items.dump({"one": {"on": True, "mode": "gone"}, items.CUSTOM: [{"id": "mine", "mode": "gone"}]})
    drawn = items.view(f, stored)
    assert [fd["old"] for fd in drawn["groups"][0]["rows"][0]["fields"]] == ["gone"]
    own = drawn["custom"]["rows"][0]
    assert [fd["old"] for fd in [*own["fields"], *own.get("more", [])] if fd["key"] == "mode"][:1] == ["gone"]
    form = {"rows__one__on": "1", "rows__one__mode": "gone", "rows__~0__id": "mine", "rows__~0__mode": "gone"}
    value = items.from_form(f, form, stored)
    assert value["one"]["mode"] == "gone" and value[items.CUSTOM][0]["mode"] == "gone"
    assert items.problems(f, value, before=stored) == {}
    other = items.from_form(f, {**form, "rows__one__mode": "nonsense", "rows__~0__mode": "nonsense"}, stored)
    assert items.problems(f, other, before=stored) == {"one": {"mode": "err.choice"}, "~0": {"mode": "err.choice"}}
    assert items.problems(f, value) == {"one": {"mode": "err.choice"}, "~0": {"mode": "err.choice"}}  # never saved: refused
    assert "old" not in items.view(f, items.dump({"one": {"on": True, "mode": "b"}}))["groups"][0]["rows"][0]["fields"][0]


def test_the_page_keeps_a_choice_that_is_no_longer_offered_through_a_save(client):
    vid = create_vehicle(client)
    pk = _plugin(vid)
    _save(client, vid, pk, _form(gamma={"on": "1", "kind": "b"}))
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET settings = replace(settings, ?, ?) WHERE id = ?", ('"b', '"gone', pk))
    assert _value(client, vid, pk)["gamma"]["kind"] == "gone"
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert '<option value="gone" selected>gone · old value</option>' in page
    assert _save(client, vid, pk, _form(gamma={"on": "1", "kind": "gone"})).status_code in (200, 303)
    assert _value(client, vid, pk)["gamma"]["kind"] == "gone"


def test_a_number_that_became_a_choice_does_not_block_the_save():
    f = {
        "key": "rows",
        "type": "items",
        "catalog": [
            {
                "id": "g",
                "label": "G",
                "fields": [{"key": "gear", "type": "select", "label": "Gear", "options": [{"value": "1", "label": "1"}]}],
            }
        ],
    }
    stored = items.dump({"g": {"on": True, "gear": 5}})
    value = items.from_form(f, {"rows__g__on": "1", "rows__g__gear": "5"}, stored)
    assert value["g"]["gear"] == "5" and items.problems(f, value, before=stored) == {}
