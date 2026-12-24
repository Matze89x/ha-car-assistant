"""The *Vehicle data* widget also offers the plugins' own channels, named as their package describes them (``owndata.py``)."""

import json
import sqlite3

import pytest
from tests.test_row_values import _plugin, _save
from tests.test_web import create_vehicle

from carassistant import addons, cardata, db, i18n, items, owndata, rowsio, transform, vehiclebackup, widgets


def _db(*names, value="1"):
    """Only the tables the rows are read from, with a signal of each name."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("CREATE TABLE vehicle_signals (vehicle_id INTEGER, name TEXT, value TEXT, updated TEXT)")
    conn.execute("CREATE TABLE signal_state (vehicle_id INTEGER, addon_id TEXT, direction TEXT, name TEXT)")
    conn.execute("CREATE TABLE row_values (vehicle_id INTEGER, addon_id TEXT, row_id TEXT, value TEXT, updated TEXT)")
    for name in names:
        conn.execute("INSERT INTO vehicle_signals VALUES (1, ?, ?, '')", (name, value))
    return conn


def _package(addon_id, name, **manifest):
    return {"id": 1, "vehicle_id": 1, "addon_id": addon_id, "vals": {}, "m": {"name": name, "settings": [], **manifest}}


PLUGIN = _package(
    "my-plugin",
    "My plugin",
    tiles=[{"id": "g", "label": "Gear", "signal": "my_plugin.gear", "l10n": {"de": {"label": "Gang"}}}],
    settings=[{"type": "items", "key": "rows", "catalog": [{"id": "boost", "label": "Boost pressure"}]}],
)


def test_own_channels_have_their_names_and_the_name_of_their_plugin(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "en")
    conn = _db()
    for name, value in (("my_plugin.gear", "3"), ("boost", "1.25"), ("my_plugin.sport_mode", "true"), ("ignition", "on")):
        conn.execute("INSERT INTO vehicle_signals VALUES (1, ?, ?, '')", (name, value))
    conn.execute("INSERT INTO signal_state VALUES (1, 'my-plugin', 'set', 'signals.boost')")
    rows = owndata.rows(conn, 1, i18n.translator("en"), [PLUGIN])
    got = {r["id"]: (r["label"], r["value"]) for r in rows}
    assert got == {
        "own.boost": ("Boost pressure", "1.25"),
        "own.my_plugin.gear": ("Gear", "3"),
        "own.my_plugin.sport_mode": ("Sport mode", "On"),
    }  # "ignition" is the official channel
    assert {(r["group"], r["group_label"]) for r in rows} == {("own:my-plugin", "My plugin")}


def test_each_plugin_names_only_its_own_values_and_hidden_raw_values_are_for_administrators(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "en")
    conn = _db("other.temp", "cabin.temp", value="5")
    described = _package("cabin", "Cabin", tiles=[{"signal": "temp", "label": "Cabin sensor", "unit": "°C"}])
    both = [described, _package("other", "Other")]
    t = i18n.translator("en")
    assert {r["id"]: r["label"] for r in owndata.rows(conn, 1, t, both)} == {"own.cabin.temp": "Cabin sensor", "own.other.temp": "Temp"}
    assert [r["id"] for r in owndata.rows(conn, 1, t, both, admin=False)] == ["own.cabin.temp"]


def test_names_stay_plain_the_channel_tells_two_apart_and_numbers_count_up(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "en")
    conn = _db("x.dsi.gear", "x.obd.gear", "x.row_10", "x.row_2")
    rows = owndata.rows(conn, 1, i18n.translator("en"), [_package("x", "X")])
    assert [(r["label"], r["channel"]) for r in rows] == [
        ("Gear", "dsi.gear"),
        ("Gear", "obd.gear"),
        ("Row 2", "row_2"),
        ("Row 10", "row_10"),
    ]


def test_a_stopped_plugin_has_no_rows_like_it_has_no_tiles():
    conn = _db("my_plugin.gear", "something")
    stopped = {**PLUGIN, "active": 0}
    assert [r["id"] for r in owndata.rows(conn, 1, i18n.translator("en"), [stopped])] == ["own.something"]


def test_a_value_of_no_known_plugin_stands_with_the_own_channels():
    [row] = owndata.rows(_db("something"), 1, i18n.translator("en"), [])
    assert (row["group"], row["group_label"], row["label"]) == ("own:", i18n.translator("en")("wd.g_own"), "Something")


def test_every_row_stands_under_a_heading_of_the_settings_window():
    live = {"speed_kmh": ("0", None), "doors": ('{"trunk": true, "frunk": false}', None), "lights": ('{"fog": true}', None)}
    live |= {"charge_voltage_v": ("230", None), "tyre_pressure_bar": ('{"fl": 2.4}', None), "position": ("52.1,9.2", None)}
    rows = cardata.rows(live, i18n.translator("en"), chosen="all", odometer=1000)
    assert {r["group"] for r in rows} <= set(cardata.GROUPS)
    assert {"odometer_km", "doors.frunk", "lights.fog", "tyre_pressure_bar.fl", "position"} <= {r["id"] for r in rows}


def test_a_name_with_dots_can_be_ticked():
    base = widgets.BY_KEY["car_data"]
    asked = "own.my_plugin.gear,doors.front_left,lights.low_beam"
    assert widgets._chosen(base, {"channels": asked}, base) == {"channels": asked}
    assert widgets._chosen(base, {"channels": "all"}, base) == {"channels": "all"}


def test_a_row_without_channel_is_shown_converted_and_with_its_unit(client):
    vid, pk, headers = _plugin(client)
    _save(client, vid, pk, [{"id": "soot", "label": "Soot", "unit": "g"}])
    with db.tx() as conn:
        rid = items.parse(addons.get(conn, vid, pk)["vals"]["obd"])[items.CUSTOM][0]["id"]
        transform.merge(conn, pk, {rowsio.key_of(rid): "value | float / 100"})
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {rid: "1580"}}, headers=headers).status_code == 200
    with db.tx() as conn:
        [row] = owndata.rows(conn, vid, i18n.translator("en"), addons.list_for(conn, vid))
    assert row["label"] == "Soot" and row["value"].replace(",", ".") == "15.8 g" and row["group_label"] == "Rows"


def test_a_ticked_own_channel_is_on_the_home_page_also_while_the_widget_is_hidden(client):
    vid, pk, headers = _plugin(client)
    _save(client, vid, pk, [{"id": "soot", "label": "Soot", "unit": "g"}])
    with db.tx() as conn:
        rid = items.parse(addons.get(conn, vid, pk)["vals"]["obd"])[items.CUSTOM][0]["id"]
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {rid: "7"}}, headers=headers).status_code == 200
    for shown in ({"car_data"}, set()):  # hidden: the tile stays on the page (for the eye of Edit page), with its ticked value
        with db.tx() as conn:
            widgets.save(conn, vid, ["car_data"], {}, shown, {"car_data": {"channels": f"own.{rid}"}})
        page = client.get(f"/v/{vid}").text
        assert f'data-ch="own.{rid}" data-channel="{rid}"' in page, shown


def test_the_choice_comes_back_with_the_backup_of_the_car(client):
    vid, _pk, _headers = _plugin(client)
    choice = "own.my_plugin.gear,doors.front_left,lights.low_beam"
    with db.tx() as conn:
        widgets.save(conn, vid, ["car_data"], {}, {"car_data"}, {"car_data": {"channels": choice}})
        raw = vehiclebackup.export(conn, vid)
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
    with db.tx() as conn:
        new = vehiclebackup.restore(conn, raw)
        assert next(w for w in widgets.layout(conn, new) if w.key == "car_data").opts["channels"] == choice


def test_odd_words_of_a_package_do_not_break_the_page(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "en")
    conn = _db("x.a", "x.b", value="2.5")
    odd = _package(
        "x",
        "X",
        tiles=[{"signal": "a", "label": "Revs x10\u00b3", "decimals": True, "icon": ["gauge"]}, {"signal": "b", "label": "1\u00b2"}],
    )
    assert [(r["value"], r["icon"]) for r in owndata.rows(conn, 1, i18n.translator("en"), [odd])] == [("2.5", "gauge"), ("2.5", "gauge")]


def test_a_converted_row_keeps_its_unit_even_when_a_tile_names_the_raw_value(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "en")
    conn = _db("boost", value="1580")
    plugin = _package(
        "x",
        "X",
        tiles=[{"signal": "boost", "label": "Boost", "unit": "mbar", "decimals": 0}],
        settings=[{"type": "items", "key": "rows", "catalog": [], "custom": {"fields": []}}],
    )
    plugin["vals"] = {"rows": {items.CUSTOM: [{"id": "boost", "label": "Boost", "unit": "bar"}]}}
    plugin["rules"] = '{"row.boost": "value | float / 1000"}'
    [row] = owndata.rows(conn, 1, i18n.translator("en"), [plugin])
    assert row["value"] == "1.58 bar"


def test_a_page_of_another_package_can_name_a_value_in_full(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "en")
    conn = _db("sender.gear")
    shows = _package("shows", "Shows", page={"items": [{"signal": "sender.gear", "label": "Gear in use"}]})
    both = [_package("sender", "Sender"), shows]
    [row] = owndata.rows(conn, 1, i18n.translator("en"), both, admin=False)
    assert (row["label"], row["group_label"]) == ("Gear in use", "Sender")


def test_with_nothing_to_show_but_something_to_choose_the_tile_waits_in_edit_page(client):
    empty = create_vehicle(client, name="Empty")  # (a car as the form creates it has an odometer, and nothing else to show)
    assert 'data-k="car_data"' not in client.get(f"/v/{empty}").text  # only an odometer: no tile at all
    vid, pk, headers = _plugin(client)
    _save(client, vid, pk, [{"id": "soot", "label": "Soot", "unit": "g"}])
    with db.tx() as conn:
        rid = items.parse(addons.get(conn, vid, pk)["vals"]["obd"])[items.CUSTOM][0]["id"]
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {rid: "7"}}, headers=headers).status_code == 200
    page = client.get(f"/v/{vid}").text
    assert f'data-ch="own.{rid}"' in page and "data-wd-idle" in page


def test_a_ticked_own_value_changes_the_mark_of_the_page_like_a_live_value(client):
    vid, pk, headers = _plugin(client)
    _save(client, vid, pk, [{"id": "soot", "label": "Soot"}, {"id": "other", "label": "Other"}])
    with db.tx() as conn:
        ticked, rest = [r["id"] for r in items.parse(addons.get(conn, vid, pk)["vals"]["obd"])[items.CUSTOM]]
        widgets.save(conn, vid, ["car_data"], {}, {"car_data"}, {"car_data": {"channels": f"own.{ticked}"}})

    def mark(signals):
        assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": signals}, headers=headers).status_code == 200
        return client.get(f"/v/{vid}/live-state").json()["v"]

    first = mark({ticked: "1", rest: "1"})
    changed = mark({ticked: "2"})
    assert changed != first
    assert mark({"rows_a.out.soot": "2"}) != changed  # (a row may show what is stored under another name than its id)
    assert mark({"rows_a.raw.soot": "41"}) == mark({"rows_a.raw.soot": "42"})  # an answer as the device gave it is never shown
    with db.tx() as conn:
        widgets.save(conn, vid, ["car_data"], {}, {"car_data"}, {"car_data": {"channels": "odometer_km"}})
    assert mark({ticked: "3"}) == mark({ticked: "4"})  # no own value ticked


def _rows_package(dsi=(), queries=(), rules=None, **manifest):
    """A package with two ``items`` settings of own rows; ``sent`` is the line its service writes the name a row's value goes to."""
    fields = [{"key": k, "type": t} for k, t in (("label", "text"), ("target", "interface"), ("unit", "text"), ("sent", "value"))]
    settings = [{"type": "items", "key": key, "catalog": [], "custom": {"fields": fields}} for key in ("dsi", "queries")]
    package = _package("x", "X", settings=settings, **manifest)
    package["vals"] = {key: json.dumps({items.CUSTOM: list(rows)}) for key, rows in (("dsi", dsi), ("queries", queries))}
    package["rules"] = json.dumps({rowsio.key_of(k): v for k, v in (rules or {}).items()})
    return package


def _listed(package, signals, **kw):
    conn = _db()
    for name, value in signals.items():
        conn.execute("INSERT INTO vehicle_signals VALUES (1, ?, ?, '')", (name, value))
    with pytest.MonkeyPatch.context() as patched:
        patched.setattr(owndata.config, "language", lambda: "en")  # (the decimal sign of the expected values)
        return {r["id"]: (r["label"], r["value"]) for r in owndata.rows(conn, 1, i18n.translator("en"), [package], **kw)}


def test_raw_answers_are_never_offered():
    got = _listed(_rows_package(), {"x.obd.raw.row_1": "621A", "adapter.RAW.row_2": "41", "raw": "1", "x.rawness": "2"})
    assert list(got) == ["own.x.rawness"]


def test_a_row_that_sends_its_value_under_a_name_of_its_own_is_listed_once():
    row = {"id": "oil", "label": "Oil level", "unit": "%", "sent": "x.dsi.oil"}
    package = _rows_package(dsi=[row], rules={"oil": "value / 10"})
    once = {"own.oil": ("Oil level", "76 %")}
    assert _listed(package, {"oil": "750", "x.dsi.oil": "76"}) == once  # what is sent there wins, and is not converted again
    assert _listed(package, {"oil": "750"}) == {"own.oil": ("Oil level", "75 %")}  # nothing there yet: the raw value, converted
    assert _listed(package, {"x.dsi.oil": "76"}) == {"own.x.dsi.oil": ("Oil level", "76 %")}
    # the app keeps a row's raw value under the bare id only: a name with the prefix is a signal of its own
    assert _listed(package, {"x.oil": "750", "x.dsi.oil": "76"}) == {"own.x.dsi.oil": ("Oil level", "76 %"), "own.x.oil": ("Oil", "750")}


def test_the_selection_shows_the_address_a_row_sends_under_not_the_id_of_the_row():
    package = _rows_package(queries=[{"id": "row_1", "label": "Soot", "sent": "x.obd.soot"}])
    conn = _db("row_1", "x.obd.soot", value="3")
    [row] = owndata.rows(conn, 1, i18n.translator("en"), [package])
    assert (row["id"], row["channel"]) == ("own.row_1", "obd.soot")  # the stored choice keeps the id


def test_the_raw_value_of_a_connected_row_is_not_offered():
    package = _rows_package(queries=[{"id": "soot", "label": "Soot", "target": "dpf_soot_g", "sent": "dpf_soot_g"}])
    assert _listed(package, {"soot": "390", "dpf_soot_g": "3.9"}) == {}


def test_two_rows_with_one_id_keep_their_own_words():
    package = _rows_package(
        dsi=[{"id": "row_1", "label": "Cooling", "sent": "x.dsi.row_1"}],
        queries=[{"id": "row_1", "label": "Soot", "target": "dpf_soot_g", "sent": "dpf_soot_g"}],
    )
    assert _listed(package, {"row_1": "true", "x.dsi.row_1": "true"}) == {"own.row_1": ("Cooling", "On")}


def test_only_a_name_of_its_own_joins_a_row_and_a_tile_may_name_that_name():
    foreign = _rows_package(dsi=[{"id": "oil", "label": "Oil", "sent": "other.oil"}])
    assert set(_listed(foreign, {"oil": "1", "other.oil": "2"})) == {"own.oil", "own.other.oil"}
    named = _rows_package(dsi=[{"id": "oil", "label": "Oil", "sent": "x.dsi.oil"}], tiles=[{"signal": "x.dsi.oil", "label": "Oil level"}])
    assert _listed(named, {"oil": "1", "x.dsi.oil": "2"}, admin=False) == {"own.oil": ("Oil level", "2")}


def test_the_line_the_app_or_the_manifest_fills_names_where_the_value_goes_too():
    fields = [{"key": "out", "type": "value", "text": "x.custom.{id}", "unless": "target"}, {"key": "target", "type": "interface"}]
    package = _package("x", "X", settings=[{"type": "items", "key": "r", "catalog": [], "custom": {"fields": fields}}])
    package["vals"] = {"r": json.dumps({items.CUSTOM: [{"id": "oil"}]})}
    assert _listed(package, {"oil": "75", "x.custom.oil": "76"}) == {"own.oil": ("Oil", "76")}
    catalogue = [{"id": "gear", "label": "Gear", "fields": [{"key": "out", "type": "value", "default": "x.drive.gear"}]}]
    package = _package("x", "X", settings=[{"type": "items", "key": "r", "catalog": catalogue}])
    package["vals"] = {"r": json.dumps({"gear": {"on": True}})}
    assert _listed(package, {"x.drive.gear": "4"}) == {"own.x.drive.gear": ("Gear", "4")}


def test_two_plugins_with_the_same_row_id_both_keep_their_value(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "en")
    a = _rows_package(dsi=[{"id": "row_1", "label": "Cooling", "sent": "x.dsi.row_1"}])
    b = {
        **_package("y", "Y", settings=a["m"]["settings"]),
        "vals": {"dsi": json.dumps({items.CUSTOM: [{"id": "row_1", "label": "Seat", "sent": "y.dsi.row_1"}]})},
    }
    conn = _db()
    for name, value in (("row_1", "1.2"), ("x.dsi.row_1", "88"), ("y.dsi.row_1", "1.2")):
        conn.execute("INSERT INTO vehicle_signals VALUES (1, ?, ?, '')", (name, value))
    conn.execute("INSERT INTO signal_state VALUES (1, 'y', 'set', 'signals.row_1')")
    got = {r["id"]: (r["label"], r["value"]) for r in owndata.rows(conn, 1, i18n.translator("en"), [a, b])}
    assert got == {"own.x.dsi.row_1": ("Cooling", "88"), "own.row_1": ("Seat", "1.2")}
    stopped = owndata.rows(conn, 1, i18n.translator("en"), [a, {**b, "active": 0}])
    assert [r["id"] for r in stopped] == ["own.x.dsi.row_1"]


def test_a_connected_row_hides_only_what_no_other_row_of_that_id_needs():
    package = _rows_package(
        queries=[{"id": "row_1", "label": "Soot", "target": "dpf_soot_g", "sent": "x.obd.soot"}], dsi=[{"id": "row_1", "label": "Cooling"}]
    )
    assert _listed(package, {"row_1": "90", "x.obd.soot": "3.9"}) == {"own.row_1": ("Cooling", "90")}


def test_a_name_with_raw_is_not_where_the_value_goes_and_a_failing_expression_shows_nothing():
    fields = [{"key": k, "type": t} for k, t in (("label", "text"), ("answer", "value"), ("sent", "value"))]
    package = _package("x", "X", settings=[{"type": "items", "key": "r", "catalog": [], "custom": {"fields": fields}}])
    package["vals"] = {"r": json.dumps({items.CUSTOM: [{"id": "soot", "label": "Soot", "answer": "x.raw.soot", "sent": "x.obd.soot"}]})}
    assert _listed(package, {"soot": "390", "x.raw.soot": "621A", "x.obd.soot": "3.9"}) == {"own.soot": ("Soot", "3.9")}
    broken = _rows_package(dsi=[{"id": "soot", "label": "Soot", "unit": "g"}], rules={"soot": "value | float / 100"})
    assert _listed(broken, {"soot": "621ABE"}) == {}


def test_a_tile_of_another_package_names_what_a_row_sends():
    package = _rows_package(dsi=[{"id": "oil", "label": "Oil", "sent": "x.dsi.oil"}])
    pages = _package("shows", "Shows", page={"items": [{"signal": "x.dsi.oil", "label": "Oil temperature", "unit": "°C"}]})
    conn = _db()
    for name, value in (("oil", "750"), ("x.dsi.oil", "76")):
        conn.execute("INSERT INTO vehicle_signals VALUES (1, ?, ?, '')", (name, value))
    [row] = owndata.rows(conn, 1, i18n.translator("en"), [package, pages], admin=False)
    assert (row["id"], row["label"], row["value"]) == ("own.oil", "Oil temperature", "76 °C")


def test_two_settings_with_one_row_id_both_keep_their_value():
    package = _rows_package(dsi=[{"id": "row_1", "label": "Cooling", "sent": "x.dsi.row_1"}], queries=[{"id": "row_1", "label": "Soot"}])
    assert _listed(package, {"row_1": "2", "x.dsi.row_1": "true"}) == {"own.row_1": ("Soot", "2"), "own.x.dsi.row_1": ("Cooling", "On")}


def test_the_words_of_a_catalogue_row_are_for_its_own_id_and_a_tile_of_the_sent_name_wins():
    catalogue = [{"id": "oil", "label": "Oil level", "fields": []}]
    package = _package("x", "X", settings=[{"type": "items", "key": "r", "catalog": catalogue}])
    assert _listed(package, {"oil": "750", "x.oil": "12"}) == {"own.oil": ("Oil level", "750"), "own.x.oil": ("Oil", "12")}
    tiles = [{"signal": "oil", "label": "Oil sensor", "unit": "mV"}, {"signal": "x.dsi.oil", "label": "Oil level", "unit": "%"}]
    package = _rows_package(dsi=[{"id": "oil", "sent": "x.dsi.oil"}], tiles=tiles)
    assert _listed(package, {"oil": "750", "x.dsi.oil": "76"}) == {"own.oil": ("Oil level", "76 %")}


def test_the_first_name_that_holds_a_value_is_where_a_row_sends_and_a_row_may_be_called_raw():
    fields = [{"key": k, "type": t} for k, t in (("label", "text"), ("one", "value"), ("two", "value"))]
    package = _package("x", "X", settings=[{"type": "items", "key": "r", "catalog": [], "custom": {"fields": fields}}])
    package["vals"] = {"r": json.dumps({items.CUSTOM: [{"id": "raw", "label": "Raw", "one": "x.a.oil", "two": "x.b.oil"}]})}
    assert _listed(package, {"raw": "1", "x.b.oil": "2"}) == {"own.raw": ("Raw", "2")}
    conn = _db("raw")
    before = owndata.marker(conn, 1, "own.raw")
    conn.execute("UPDATE vehicle_signals SET value = '2'")
    assert owndata.marker(conn, 1, "own.raw") != before


def test_state_words_are_written_in_the_language_of_the_app(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "de")
    conn = _db()
    for name, value in (("x.door", "closed"), ("x.drive", "Comfort"), ("x.heat", "true"), ("x.note", "closed for work")):
        conn.execute("INSERT INTO vehicle_signals VALUES (1, ?, ?, '')", (name, value))
    got = {r["channel"]: r["value"] for r in owndata.rows(conn, 1, i18n.translator("de"), [_package("x", "X")])}
    assert got == {"door": "Zu", "drive": "Komfort", "heat": "An", "note": "closed for work"}
    for lang in ("en", "de", "fr", "pl"):
        t = i18n.translator(lang)
        assert all(i18n.state_word(word, t) not in (None, "", key) for word, key in i18n.STATE_WORDS.items()), lang


def test_what_a_row_reads_is_not_listed_a_second_time_and_neither_is_what_the_package_calls_technical(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "en")
    conn = _db(
        "my_plugin.ns.perf.rpm", "my_plugin.ns.perf.power", "my_plugin.ns.perf.rpm_max", "my_plugin.link.ip", "my_plugin.version", "revs"
    )
    rows = [{"id": "revs", "label": "Revs", "source": "perf.rpm"}, {"id": "part", "label": "Part", "source": "perf.power#unit"}]
    package = _package(
        "my-plugin",
        "My plugin",
        technical_signals=addons.clean_technical(["link.*", "version", "Not a name", 5]),
        settings=[{"type": "items", "key": "rows", "catalog": [], "custom": {"fields": [{"key": "source", "type": "text"}]}}],
    )
    package["vals"] = {"rows": json.dumps({items.CUSTOM: rows})}
    listed = {r["id"] for r in owndata.rows(conn, 1, i18n.translator("en"), [package])}
    assert listed == {"own.revs", "own.my_plugin.ns.perf.power", "own.my_plugin.ns.perf.rpm_max"}  # (a part of a value hides nothing)
    assert addons.clean_technical(["link.*", "version", "Not a name", 5]) == ["link.*", "version"]

    # a row with nothing to show hides nothing, and two names that end alike are two values
    conn = _db("my_plugin.ns.perf.rpm", "my_plugin.engine.temp", "my_plugin.turbo.temp", "temps")
    rows = [{"id": "silent", "label": "Silent", "source": "perf.rpm"}, {"id": "temps", "label": "Temps", "source": "temp"}]
    package["vals"] = {"rows": json.dumps({items.CUSTOM: rows})}
    listed = {r["id"] for r in owndata.rows(conn, 1, i18n.translator("en"), [package])}
    assert listed == {"own.temps", "own.my_plugin.ns.perf.rpm", "own.my_plugin.engine.temp", "own.my_plugin.turbo.temp"}


def test_the_diagnosis_channels_are_official_and_not_offered_as_own_values(client):
    from carassistant import claims, connectors

    assert tuple(f"car.diag.{n}" for n in ("state", "adapter", "address", "firmware", "protocol", "error")) == connectors.DIAG_CHANNELS
    t = i18n.translator("de")
    for name in connectors.DIAG_CHANNELS:
        assert name in connectors.CLAIMABLE and name in connectors.CHANNEL_NAMES and connectors.channel_parts(name) == (name, "")
        assert claims.overlapping(name) == []  # (one field: no group "car" above it)
        assert addons.channel_label(name, t) == t(f"iface.{name}") != f"iface.{name}"
        assert items.interface_category(name) == "diag"
    vid = create_vehicle(client)
    with db.tx() as conn:
        connectors.ingest(conn, vid, {"car.diag.protocol": "CAN 500"}, "test")
        assert connectors.snapshot(conn, vid)["data"]["car.diag.protocol"] == "CAN 500"
        assert connectors.channel_reader(conn, vid)("car.diag.protocol")[0] == "CAN 500"


def test_a_single_light_can_be_taken_and_picked_like_one_door(client):
    from carassistant import claims, connectors, status

    t = i18n.translator("de")
    for name in status.LIGHT_NAMES:
        channel = f"lights.{name}"
        assert channel in connectors.CLAIMABLE and channel in connectors.READABLE
        assert addons.channel_label(channel, t) == t(f"cd.light.{name}")
        assert items.interface_category(channel) == "drive"
    assert addons.clean_claims(["lights.fog"]) == ["lights.fog"]
    assert claims.overlapping("lights.fog") == ["lights"] and "lights.hazard" in claims.overlapping("lights")
