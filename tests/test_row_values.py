"""The rows of a plugin as values: a field of a row that shows only while a NEIGHBOUR field has a value (``show_if``), the conversion of a row WITHOUT a channel
and the reading ``GET /api/v1/vehicles/<id>/rows`` (rowsio.py)."""

import json

from tests.test_web import create_vehicle, slug

from carassistant import addons, db, items, rowsio, transform

KEY = "obd"


def _setting():
    return {
        "key": KEY,
        "type": "items",
        "label": "Readings",
        "catalog": [],
        "custom": {
            "label": "Own rows",
            "max_rows": 5,
            "fields": [
                {"key": "label", "type": "text", "label": "Name"},
                {"key": "channel", "type": "interface", "label": "Channel"},
                {"key": "unit", "type": "text", "label": "Unit", "max_length": 8, "show_if": {"key": "channel", "equals": ""}},
            ],
        },
    }


def _plugin(client):
    vid = create_vehicle(client)
    manifest = {"id": "rows-a", "kind": "plugin", "name": "Rows", "version": "1", "settings": [_setting()]}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    return vid, pk, {"Authorization": f"Bearer {token}"}


def _save(client, vid, pk, rows):
    form = {f"{KEY}__items": "1"}
    for n, own in enumerate(rows):
        form |= {f"{KEY}__~{n}__{k}": v for k, v in own.items()}
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data=form).status_code == 303


def test_a_field_of_a_row_is_shown_only_while_its_neighbour_says_so():
    [field] = addons.clean_setting_fields([_setting()])
    unit = field["custom"]["fields"][2]
    assert unit["show_if"] == {"key": "channel", "equals": ""}
    bad = _setting()
    bad["custom"]["fields"][2]["show_if"] = {"key": "nothing_like_it", "equals": ""}
    assert (
        "show_if" not in addons.clean_setting_fields([bad])[0]["custom"]["fields"][2]
    )  # a condition names a field of the SAME row, else it is dropped
    spec = field["custom"]["fields"]
    base = f"{KEY}__~0__"
    free = items._read(spec, {base + "label": "Soot", base + "unit": "g"}, base)
    assert free == {"label": "Soot", "unit": "g"}
    taken = items._read(spec, {base + "label": "Speed", base + "channel": "speed_kmh", base + "unit": "g"}, base)
    assert "unit" not in taken and taken["channel"] == "speed_kmh"  # not shown, so thrown away


def test_a_row_without_channel_passes_its_value_on_and_converts_it_by_its_expression(client):
    vid, pk, h = _plugin(client)
    _save(client, vid, pk, [{"id": "soot", "label": "Soot", "unit": "g"}])
    with db.tx() as conn:
        rid = items.parse(addons.get(conn, vid, pk)["vals"][KEY])[items.CUSTOM][0]["id"]
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {rid: "1580"}}, headers=h).status_code == 200
    got = client.get(f"/api/v1/vehicles/{vid}/rows", headers=h).json()["rows"][rid]
    assert got["raw"] == "1580" and got["value"] == 1580 and got["unit"] == "g" and got["channel"] == ""  # no expression yet: as it came
    with db.tx() as conn:
        transform.merge(conn, pk, {rowsio.key_of(rid): "value | float / 100"})
    got = client.get(f"/api/v1/vehicles/{vid}/rows", headers=h).json()["rows"][rid]
    assert got["raw"] == "1580" and got["value"] == 15.8
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert "1580" in page and "15.8" in page and f'data-conv="row.{rid}"' in page


def test_the_preview_of_a_row_without_channel_works(client):
    vid, pk, h = _plugin(client)
    _save(client, vid, pk, [{"id": "soot", "label": "Soot", "unit": "g"}])
    with db.tx() as conn:
        rid = items.parse(addons.get(conn, vid, pk)["vals"][KEY])[items.CUSTOM][0]["id"]
    client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {rid: "200"}}, headers=h)
    got = client.get(
        f"/v/{slug(vid)}/plugins/{pk}/rules/preview", params={"field": f"row.{rid}", f"r__row.{rid}": "value | float / 10"}
    ).json()
    assert got["raw"] == "200" and got["out"] == "20 g" and got["ok"] is True
    empty = client.get(f"/v/{slug(vid)}/plugins/{pk}/rules/preview", params={"field": f"row.{rid}"}).json()
    assert empty["out"] == "200 g"  # no expression: the value as it came


def test_a_token_of_no_plugin_reads_no_rows(client):
    from carassistant import connectors

    vid = create_vehicle(client)
    with db.tx() as conn:
        token = connectors.create_token(conn, "Plain", vid)
    assert client.get(f"/api/v1/vehicles/{vid}/rows", headers={"Authorization": f"Bearer {token}"}).status_code == 404


def test_the_unit_typed_in_the_row_shows_in_the_preview_before_it_is_saved(client):
    vid, pk, h = _plugin(client)
    _save(client, vid, pk, [{"id": "soot", "label": "Soot", "unit": "g"}])
    with db.tx() as conn:
        rid = items.parse(addons.get(conn, vid, pk)["vals"][KEY])[items.CUSTOM][0]["id"]
    client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {rid: "7"}}, headers=h)
    got = client.get(f"/v/{slug(vid)}/plugins/{pk}/rules/preview", params={"field": f"row.{rid}", "unit": "kg"}).json()
    assert got["out"] == "7 kg"


def test_the_raw_value_of_a_row_stays_in_sight_when_a_channel_is_picked(client):
    vid, pk, h = _plugin(client)
    _save(client, vid, pk, [{"id": "soot", "label": "Soot", "unit": "g"}])
    client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"soot": "1580"}}, headers=h)
    got = client.get(f"/v/{slug(vid)}/plugins/{pk}/rules/preview", params={"field": "speed_kmh", "row": "soot"}).json()
    assert (
        got["raw"] == "1580" and "km/h" in got["out"]
    )  # the channel has nothing yet: the raw value of the row is shown, the channel says what it expects


def test_the_errors_of_the_output_box_come_in_the_language_of_the_app():
    from carassistant import i18n, transform

    de = i18n.translator("de")
    assert transform.tr("not a number", de) == "keine Zahl"
    assert transform.tr("division by zero", i18n.translator("fr")) == "division par zéro"
    assert transform.tr("'**' is only for numbers", de).startswith("'**'")
    assert transform.tr("unexpected '}'", de) == "unexpected '}'"  # the wording of the expression language itself stays


def test_an_expression_that_needs_no_value_makes_one_without_raw_data():
    from carassistant import rowsio

    assert rowsio.convert(None, '"123"') == ("123", "") or rowsio.convert(None, '"123"') == (123, "")
    assert rowsio.convert(None, "value | float / 10") == (None, "")  # one that needs the value waits for it
    assert rowsio.convert(None, "") == (None, "")


def _rows_and_signals(client, names):
    vid, pk, h = _plugin(client)
    _save(client, vid, pk, [{"id": n, "label": n, "unit": "g"} for n in names])
    client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {n: "5" for n in names} | {"kombi.odo_km": "100"}}, headers=h)
    with db.tx() as conn:
        transform.merge(conn, pk, {rowsio.key_of(n): "value | float" for n in names})
    return vid, pk, h


def _names(vid):
    with db.tx() as conn:
        return set(__import__("carassistant").connectors.read_signals(conn, vid))


def test_what_was_parked_for_a_deleted_row_goes_with_it_and_free_signals_stay(client):
    vid, pk, _ = _rows_and_signals(client, ["soot", "ash"])
    assert _names(vid) >= {"soot", "ash", "kombi.odo_km"}
    _save(client, vid, pk, [{"id": "soot", "label": "soot", "unit": "g"}])  # "ash" is deleted
    assert "ash" not in _names(vid) and {"soot", "kombi.odo_km"} <= _names(vid)
    with db.tx() as conn:
        rules = transform.read(conn, pk)
    assert rowsio.key_of("ash") not in rules and rowsio.key_of("soot") in rules  # and its conversion


def test_what_a_removed_plugin_parked_for_its_rows_goes_with_it_and_free_signals_stay(client):
    vid, pk, _ = _rows_and_signals(client, ["soot"])
    with db.tx() as conn:
        addons.remove(conn, addons.get(conn, vid, pk))
    assert "soot" not in _names(vid) and "kombi.odo_km" in _names(vid)


def test_the_free_signals_never_reach_home_assistant():
    """Only the channels (the fields of the Plugin API) go on to Home Assistant; the free signals stay in the app (Debug page, read back, value tiles)."""
    from pathlib import Path

    folder = Path(__file__).resolve().parent.parent / "carassistant" / "app" / "carassistant"
    for name in ("mqtt_ha.py", "mqtt.py", "ha_legacy.py", "habridge.py", "habridge_slots.py", "halive.py", "habridge_web.py"):
        path = folder / name
        if path.exists():
            text = path.read_text(encoding="utf-8")
            assert "vehicle_signals" not in text and "read_signals" not in text, f"{name} must not read the free signals"


def test_a_free_signal_without_a_row_is_told_once_a_day_in_the_log_of_the_plugin(client):
    vid, pk, h = _plugin(client)
    _save(client, vid, pk, [{"id": "soot", "label": "Soot", "unit": "g"}])
    rowsio._told.clear()
    post = lambda signals: client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": signals}, headers=h)  # noqa: E731
    assert post({"soot": "1", "stranger_km": "100"}).status_code == 200
    assert post({"stranger_km": "101"}).status_code == 200  # the same name again today: no second line
    with db.tx() as conn:
        lines = [r["message"] for r in conn.execute("SELECT message FROM vehicle_logs WHERE vehicle_id = ?", (vid,))]
    told = [m for m in lines if "stranger_km" in m and "no row" in m]
    assert len(told) == 1 and not any("'soot'" in m and "no row" in m for m in lines)  # a row of its own is no stranger
    assert client.get(f"/api/v1/vehicles/{vid}/signals", headers=h).json()["signals"]["stranger_km"]["value"] == "101"  # nothing is refused


def test_nan_and_inf_are_texts_not_numbers_and_the_rows_answer_stays_valid_json(client):
    vid, pk, h = _plugin(client)
    _save(client, vid, pk, [{"id": "mode", "label": "Mode", "unit": ""}])
    client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"mode": "nan"}}, headers=h)
    got = client.get(f"/api/v1/vehicles/{vid}/rows", headers=h)
    assert got.status_code == 200 and got.json()["rows"]["mode"]["value"] == "nan"
    client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"mode": "Infinity"}}, headers=h)
    assert client.get(f"/api/v1/vehicles/{vid}/rows", headers=h).json()["rows"]["mode"]["value"] == "Infinity"


def test_a_name_no_row_can_have_is_not_told_in_the_log(client):
    vid, _pk, h = _plugin(client)
    rowsio._told.clear()
    client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"kombi.odo_km": "1", "strange": "2"}}, headers=h)
    with db.tx() as conn:
        lines = [r["message"] for r in conn.execute("SELECT message FROM vehicle_logs WHERE vehicle_id = ?", (vid,))]
    assert not any("kombi.odo_km" in m and "no row" in m for m in lines)  # a dot: no row could have this name
    assert any("'strange'" in m and "no row" in m for m in lines)


def test_the_vin_is_shown_open_and_the_result_of_the_comparison_in_plain_words(client):
    from carassistant import i18n, rawdata

    vid, pk, h = _plugin(client)
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET vin = 'WXYZ1234567890123' WHERE id = ?", (vid,))
    de = i18n.translator("de")
    post = lambda vin: client.post(f"/api/v1/vehicles/{vid}/data", json={"vin": vin}, headers=h)  # noqa: E731
    assert post("WXYZ1234567890123").status_code == 200
    with db.tx() as conn:
        got = rawdata.channels(conn, vid, pk, de)["vin"]
    assert (
        "WXYZ1234567890123" in got["raw"]
        and got["out"] == "Stimmt mit der eingetragenen Fahrgestellnummer überein"
        and got["state"] == "stored"
    )
    assert post("AAAA0000000000000").status_code == 409
    with db.tx() as conn:
        got = rawdata.channels(conn, vid, pk, de)["vin"]
    assert got["out"] == "Weicht von der eingetragenen Fahrgestellnummer ab" and "matches" not in got["out"]


def test_the_conversion_of_a_new_row_without_id_is_kept_at_the_first_save(client):
    """A row added with the plus has no id yet (the server gives it when saving): its conversion comes as ``row.~<place>`` and must land on the new id."""
    vid = create_vehicle(client)
    setting = _setting() | {"custom": _setting()["custom"] | {"name": False}}  # rows without a name: the server gives them ``row_n``
    manifest = {"id": "rows-b", "kind": "plugin", "name": "Rows", "version": "1", "settings": [setting]}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
    form = {f"{KEY}__items": "1", f"{KEY}__~0__label": "Soot", f"{KEY}__~0__unit": "g", "r__row.~0": "value | float / 100"}
    form |= {f"{KEY}__~1__label": "Other", f"{KEY}__~1__unit": "km", "r__row.~1": "value | int"}
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data=form).status_code in (200, 303)  # (the first save shows the token)
    with db.tx() as conn:
        addon = addons.get(conn, vid, pk)
        rows = items.parse(addon["vals"][KEY])[items.CUSTOM]
        rules = transform.read(conn, pk)
    assert len(rows) == 2
    assert rules[rowsio.key_of(rows[0]["id"])] == "value | float / 100"
    assert rules[rowsio.key_of(rows[1]["id"])] == "value | int"
    assert not any(k.startswith("row.~") or k == "" for k in rules)


def test_a_number_written_as_text_can_be_divided_in_the_expression():
    from carassistant import rowsio

    assert rowsio.convert("364", "value / 100") == (3.64, "")  # the text failed, the number is tried
    assert rowsio.convert("364", "value | float / 100") == (3.64, "")  # the old way keeps working
    assert rowsio.convert("5", 'value == "5"') == (True, "")  # a text rule on a number written as text is unchanged
    assert rowsio.convert("abc", "value / 100")[0] is None  # a text stays a text: the error is told


def _two_settings(client):
    vid = create_vehicle(client)
    own = _setting()["custom"] | {"name": False}
    own["fields"] = [*own["fields"], {"key": "last", "type": "value", "label": "Last"}]  # (a small row: it has the conversion box)
    settings = [
        _setting() | {"custom": own, "headers": {"label": "Heading", "fields": [{"key": "title", "type": "text", "label": "Title"}]}}
    ]
    settings.append(_setting() | {"key": "queries", "label": "Queries", "custom": own})
    manifest = {"id": "rows-c", "kind": "plugin", "name": "Rows", "version": "1", "settings": settings}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
    return vid, pk


def _ids(vid, pk, key):
    with db.tx() as conn:
        return [r["id"] for r in items.parse(addons.get(conn, vid, pk)["vals"][key])[items.CUSTOM]]


def test_the_new_rows_of_two_settings_keep_their_own_conversions(client):
    """Every setting numbers its rows from 0: the second one must not take over the places of the first."""
    vid, pk = _two_settings(client)
    form = {f"{KEY}__items": "1", "queries__items": "1", "r__": "value | float * 60 | round(0)"}
    form |= {
        f"{KEY}__~0__label": "First",
        f"r__row.~{KEY}~0": "value | int",
        "queries__~0__label": "Query",
        "r__row.~queries~0": "value | float",
    }
    form |= {
        f"{KEY}__~1__label": "Second",
        f"r__row.~{KEY}~1": "value | float / 10",
        "r__row.~0": "value | abs",
    }  # an older page: which setting?
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data=form).status_code in (200, 303)
    first, queries = _ids(vid, pk, KEY), _ids(vid, pk, "queries")
    with db.tx() as conn:
        rules = transform.read(conn, pk)
    assert len({*first, *queries}) == 3  # (no id twice in one plugin: a conversion and a parked value hang on it)
    assert rules == {
        rowsio.key_of(first[0]): "value | int",
        rowsio.key_of(first[1]): "value | float / 10",
        rowsio.key_of(queries[0]): "value | float",
    }
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert 'name="r__" value=""' in page and "float * 60" not in page  # the row the plus adds starts empty


def test_conversions_no_row_can_use_are_swept_once(client):
    vid, pk = _two_settings(client)
    form = {f"{KEY}__items": "1", "queries__items": "1", f"{KEY}__~0__kind": "header", f"{KEY}__~0__title": "Engine"}
    form |= {f"{KEY}__~1__label": "Free", f"{KEY}__~2__label": "Speed", f"{KEY}__~2__channel": "speed_kmh"}
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data=form).status_code in (200, 303)
    head, free, wired = _ids(vid, pk, KEY)
    keep = {rowsio.key_of(free): "value | int", "speed_kmh": "value | float"}
    with db.tx() as conn:
        stray = keep | {
            rowsio.key_of(head): "value | abs",
            rowsio.key_of(wired): "value | abs",
            "row.row_99": "value | abs",
            "": "value | abs",
        }
        conn.execute("UPDATE vehicle_addons SET rules = ? WHERE id = ?", (json.dumps(stray), pk))
        conn.execute("DELETE FROM settings WHERE key = 'migr.row_rules'")
    db.migrate()
    with db.tx() as conn:
        assert json.loads(conn.execute("SELECT rules FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()["rules"]) == keep


def test_a_damaged_entry_does_not_stop_the_start(client):
    _vid, pk = _two_settings(client)
    with db.tx() as conn:
        conn.execute(
            "UPDATE vehicle_addons SET rules = ?, settings = ? WHERE id = ?",
            ('{"row.x": "value"}', json.dumps({KEY: '{"_custom": 1}'}), pk),
        )
        conn.execute("DELETE FROM settings WHERE key = 'migr.row_rules'")
    db.migrate()


def test_of_two_boxes_of_one_channel_the_changed_one_counts():
    from starlette.datastructures import FormData

    from carassistant import addons_web

    raw = FormData([("r__rpm", "value / 4"), ("r__rpm", "value"), ("x", "1")])
    got = addons_web._rules_form({"r__rpm": "value", "x": "1"}, raw, {"rpm": "value"})
    assert got == {"r__rpm": "value / 4", "x": "1"}


def test_a_refused_save_keeps_the_typed_conversion(client):
    vid = create_vehicle(client)
    own = _setting()["custom"]
    own["fields"] = [
        *own["fields"],
        {"key": "code", "type": "text", "label": "Code", "required": True},
        {"key": "last", "type": "value", "label": "Last"},
    ]
    manifest = {"id": "rows-d", "kind": "plugin", "name": "Rows", "version": "1", "settings": [_setting() | {"custom": own}]}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
    typed = {
        f"{KEY}__items": "1",
        f"{KEY}__~0__id": "",
        f"{KEY}__~0__label": "Oil",
        f"{KEY}__~0__name": "Oil",
        f"{KEY}__~0__code": "",
        f"r__row.~{KEY}~0": "value / 7",
    }
    page = client.post(f"/v/{vid}/plugins/{pk}/setup", data=typed)
    assert page.status_code == 400
    assert "value / 7" in page.text
    again = {
        f"{KEY}__items": "1",
        f"{KEY}__~0__id": "",
        f"{KEY}__~0__label": "Oil",
        f"{KEY}__~0__name": "Oil",
        f"{KEY}__~0__code": "a1",
        f"r__row.~{KEY}~0": "value / 7",
    }
    assert f'name="r__row.~{KEY}~0"' in page.text
    assert client.post(f"/v/{vid}/plugins/{pk}/setup", data=again).status_code == 200
    with db.tx() as conn:
        assert transform.read(conn, pk) == {"row.oil": "value / 7"}


def test_a_refused_save_with_a_name_twice_keeps_the_stored_conversion(client):
    vid = create_vehicle(client)
    own = _setting()["custom"]
    own["fields"] = [*own["fields"], {"key": "last", "type": "value", "label": "Last"}]
    manifest = {"id": "rows-e", "kind": "plugin", "name": "Rows", "version": "1", "settings": [_setting() | {"custom": own}]}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
    row = {
        f"{KEY}__items": "1",
        f"{KEY}__~0__id": "",
        f"{KEY}__~0__label": "Oil",
        f"{KEY}__~0__name": "Oil",
        f"r__row.~{KEY}~0": "value / 10",
    }
    assert client.post(f"/v/{vid}/plugins/{pk}/setup", data=row).status_code == 200
    twice = row | {
        f"{KEY}__~0__id": "oil",
        "r__row.oil": "value / 10",
        f"{KEY}__~1__id": "",
        f"{KEY}__~1__name": "Oil",
        f"{KEY}__~1__label": "Oil",
    }
    del twice[f"r__row.~{KEY}~0"]
    page = client.post(f"/v/{vid}/plugins/{pk}/setup", data=twice)
    assert page.status_code == 400
    assert 'name="r__row.oil" value="value / 10"' in page.text or "value / 10" in page.text
    with db.tx() as conn:
        assert transform.read(conn, pk) == {"row.oil": "value / 10"}
