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
    return client.post(f"/v/{slug(vid)}/integrations/{pk}/setup", data=form)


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
    many = [{"key": f"k{i}", "type": "text", "label": "T"} for i in range(addons.MAX_FIELDS - 1)]
    assert len(addons.clean_setting_fields([*many, _setting()])) == addons.MAX_FIELDS  # the catalogue is ONE of the forty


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
    assert keys == ["t", "s", "f0", "f1", "f2", "f3"]  # the switch and the id are no field names; only the first eight entries count
    assert field["catalog"][2]["fields"][0]["max_length"] == items.TEXT_DEFAULT  # 5000 is too long: the default
    assert field["catalog"][2]["fields"][1]["type"] == "text"  # a select without choices is a text
    assert "service_writable" not in field
    [plain] = addons.clean_setting_fields([{"key": KEY, "type": "items", "label": "L", "catalog": []}])
    assert plain["type"] == "text"  # nothing to show: a plain text field, as for any unknown type
    only_custom = addons.clean_setting_fields([{"key": KEY, "type": "items", "custom": {"fields": [{"key": "a"}]}}])[0]
    assert only_custom["type"] == "items" and only_custom["catalog"] == [] and only_custom["custom"]["max_rows"] == 20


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
        field, _form(alpha={"on": "1", "address": "", "factor": "many"}, own=[{"id": "1bad", "address": "x"}, {"id": "ok", "address": ""}])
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
    page = client.get(f"/v/{slug(vid)}/integrations/{other}/settings").text
    assert "Occupied by Plugin A" in page and f"/integrations/{first}/settings" in page  # the lock leads to the plugin that holds it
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
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert page.count("data-it-row") == 3 and page.count("data-it-own") >= 2  # three rows, the own row and the template of a new one
    assert re.search(rf'name="{KEY}__alpha__on" value="1" checked', page) and f'name="{KEY}__~0__id" value="mine"' in page
    assert f'name="{KEY}__items" value="1"' in page and ">Own rows<" in page and ">First<" in page
    assert client.post("/settings/language", data={"language": "de"}).status_code == 303
    german = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert ">Eins<" in german and ">Erste<" in german and "Die erste Zeile." in german and ">Alpha<" not in german


def test_a_long_catalogue_survives_a_car_restore(client):
    vid = create_vehicle(client)
    manifest = {"id": "items-a", "kind": "plugin", "name": "A", "version": "1", "settings": [_setting()]}
    long = json.dumps({"alpha": {"on": True, "address": "x"}, "_custom": [{"id": f"row{n}", "address": "y" * 150} for n in range(20)]})
    assert len(long) > 1000
    entry = {"id": 1, "addon_id": "items-a", "kind": "plugin", "manifest": manifest, "settings": {KEY: long, "other": "z" * 2000}}
    with db.tx() as conn:
        numbers = addons.restore_all(conn, vid, [entry], {})
        stored = json.loads(conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (numbers[1],)).fetchone()["settings"])
    assert stored[KEY] == long and len(stored["other"]) == 1000  # the catalogue is kept whole, other values stop at their limit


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
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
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
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert re.search(r'<option value="speed_kmh"\s+disabled[^>]*>[^<]*Occupied by Alpha row', page)  # greyed out, with the row that has it
    assert re.search(r'<option value="range_km" selected', page)  # its own pick stays pickable


def test_the_single_windows_are_offered_next_to_the_group_and_exclude_it(client):
    vid = create_vehicle(client)
    pk = _plugin(vid, "items-win", "Own", _own_interface_setting())
    base = {f"{KEY}__items": "1", f"{KEY}__~0__id": "q1", f"{KEY}__~0__request": "7E0"}
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert '<option value="windows"' in page and '<option value="windows.front_left"' in page and '<option value="doors.trunk"' in page
    assert _save(client, vid, pk, {**base, f"{KEY}__~0__target": "windows.front_left"}).status_code == 303  # one window
    two = {**base, f"{KEY}__~0__target": "windows.front_left", f"{KEY}__~1__id": "q2", f"{KEY}__~1__request": "7E1"}
    assert _save(client, vid, pk, {**two, f"{KEY}__~1__target": "windows.front_right"}).status_code == 303  # two windows: fine
    assert (
        _save(client, vid, pk, {**two, f"{KEY}__~1__target": "windows"}).status_code == 400
    )  # the whole group on top of one of its windows: no
    assert _save(client, vid, pk, {**two, f"{KEY}__~1__target": "windows.front_left"}).status_code == 400  # the same window twice: no
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert re.search(r'<option value="windows"\s+disabled', page)  # the group is greyed out while a window of it is taken
