"""The *Vehicle data* widget also offers the plugins' own channels, named as their package describes them (``owndata.py``)."""

import sqlite3

from tests.test_row_values import _plugin, _save
from tests.test_web import create_vehicle

from carassistant import addons, cardata, db, i18n, items, owndata, rowsio, transform, vehiclebackup, widgets


def _db(*names, value="1"):
    """Only the two tables the rows are read from, with a signal of each name."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT)")
    conn.execute("CREATE TABLE vehicle_signals (vehicle_id INTEGER, name TEXT, value TEXT, updated TEXT)")
    conn.execute("CREATE TABLE signal_state (vehicle_id INTEGER, addon_id TEXT, direction TEXT, name TEXT)")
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


def test_values_with_the_same_name_say_where_they_come_from_and_numbers_count_up(monkeypatch):
    monkeypatch.setattr(owndata.config, "language", lambda: "en")
    conn = _db("x.dsi.gear", "x.obd.gear", "x.row_10", "x.row_2")
    labels = [r["label"] for r in owndata.rows(conn, 1, i18n.translator("en"), [_package("x", "X")])]
    assert labels == ["Gear · dsi", "Gear · obd", "Row 2", "Row 10"]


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
        assert f'data-ch="own.{rid}"' in page, shown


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
    assert mark({rest: "2"}) == first and mark({ticked: "2"}) != first
