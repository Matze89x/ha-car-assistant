"""The tiles that only showed numbers (*Engine and gearbox*, the value tiles of plugins) are part of the widget *Vehicle data*: nobody loses a value that
showed before, what was hidden stays hidden, and what the person unticks stays unticked."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime

from tests.test_web import create_vehicle, slug

from carassistant import db, mcp, mcp_more, widgets  # noqa: F401 (mcp first: mcp_more belongs to it)

TILES = [
    {"id": "heat", "label": "Heater", "icon": "gauge", "signal": "p_one.heat", "unit": "min"},
    {"id": "pace", "label": "Pace", "icon": "gauge", "data": "speed_kmh", "unit": "km/h"},
]


def _say(vid: int, **values) -> None:
    with db.tx() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?, ?, ?, ?)",
                (vid, key, str(value), datetime.now(UTC).isoformat(timespec="seconds")),
            )


def _layout(vid: int, *items: dict) -> None:
    """A dashboard as an older version stored it."""
    with db.tx() as conn:
        db.set_setting(conn, f"home.widgets.{vid}", json.dumps(list(items)))


def _car_data(channels: str = "", on: bool = True) -> dict:
    return {"k": "car_data", "s": "m", "on": on, "o": {"channels": channels}}


def _plugin(vid: int) -> None:
    manifest = {"id": "p-one", "kind": "plugin", "name": "Plugin One", "icon": "plug", "tiles": TILES}
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, status, active, created_at) "
            "VALUES(?, 'plugin', 'p-one', ?, 'configured', 1, datetime('now'))",
            (vid, json.dumps(manifest)),
        )
        conn.execute("INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?, 'p_one.heat', '45', datetime('now'))", (vid,))


def _shown(client, vid: int) -> dict[str, str]:
    """``{label: value}`` of the values of *Vehicle data* that are there to see."""
    page = client.get(f"/v/{slug(vid)}").text
    cells = re.findall(
        r'<div class="(cd-item[^"]*)" data-ch="[^"]*"([^>]*)><span class="cd-l">(.*?)</span><span class="cd-v">(.*?)</span></div>', page
    )
    return {
        re.sub(r"<svg.*?</svg>", "", label).strip(): value
        for classes, attrs, label, value in cells
        if "cd-parked" not in classes and " hidden" not in attrs
    }


def _save(client, vid: int, channels: str) -> None:
    order = [w.key for w in widgets.REGISTRY]
    r = client.post(f"/v/{slug(vid)}/widgets", data={"k": order, "on_car_data": "1", "opt_car_data_channels": channels})
    assert r.status_code == 303


def test_the_engine_values_show_in_vehicle_data_and_have_no_tile_of_their_own(client):
    vid = create_vehicle(client)
    _say(vid, gearbox_oil_temp_c=68, gear=4, engine_rpm=1830, ignition="on")
    assert "powertrain" not in widgets.BY_KEY
    assert 'data-k="powertrain"' not in client.get(f"/v/{slug(vid)}").text
    shown = _shown(client, vid)
    assert "68 °C" in shown.values() and "4" in shown.values() and "1830 rpm" in shown.values(), shown
    _say(vid, ignition="off")  # parked: no gear and no engine speed, the temperature stays
    shown = _shown(client, vid)
    assert "68 °C" in shown.values() and "4" not in shown.values() and "1830 rpm" not in shown.values(), shown


def test_who_had_hidden_the_engine_tile_does_not_get_its_values(client):
    vid = create_vehicle(client)
    _say(vid, gearbox_oil_temp_c=68)
    _layout(vid, {"k": "powertrain", "s": "s", "on": False}, _car_data())
    assert "68 °C" not in _shown(client, vid).values()
    _save(client, vid, "")  # the next save drops the old entry: what was hidden is remembered
    assert "68 °C" not in _shown(client, vid).values()


def test_a_list_of_ones_own_gets_the_values_once(client):
    vid = create_vehicle(client)
    _say(vid, gearbox_oil_temp_c=68, speed_kmh=50)
    _layout(vid, {"k": "powertrain", "s": "s", "on": True}, _car_data("speed"))
    assert "68 °C" in _shown(client, vid).values()
    _save(client, vid, "speed")  # the person unticks it ...
    assert "68 °C" not in _shown(client, vid).values()
    _save(client, vid, "speed")  # ... and it stays so
    assert "68 °C" not in _shown(client, vid).values()


def test_a_hidden_widget_comes_on_with_just_what_the_old_tile_showed(client):
    vid = create_vehicle(client)
    _say(vid, gearbox_oil_temp_c=68, speed_kmh=50)
    _layout(vid, {"k": "powertrain", "s": "s", "on": True}, _car_data(on=False))
    page = client.get(f"/v/{slug(vid)}").text
    assert 'class="wd-slot m locked" data-k="car_data"' in page  # on again (not "off")
    assert list(_shown(client, vid).values()) == ["68 °C"]


def test_the_values_of_a_plugin_stand_in_vehicle_data_with_its_words(client):
    vid = create_vehicle(client)
    _say(vid, speed_kmh=50)
    _plugin(vid)
    assert 'data-k="x-tile-' not in client.get(f"/v/{slug(vid)}").text
    shown = _shown(client, vid)
    assert shown.get("Heater") == "45 min" and shown.get("Pace") == "50 km/h", shown


def test_a_plugin_installed_later_adds_its_values_to_a_list_of_ones_own(client):
    vid = create_vehicle(client)
    _say(vid, speed_kmh=50)
    _save(client, vid, "speed")
    _plugin(vid)
    shown = _shown(client, vid)
    assert shown.get("Heater") == "45 min" and shown.get("Pace") == "50 km/h", shown


def test_a_hidden_value_tile_stays_hidden(client):
    vid = create_vehicle(client)
    _say(vid, speed_kmh=50)
    _plugin(vid)
    _layout(vid, {"k": "x-tile-p-one-heat", "s": "s", "on": False}, _car_data())
    shown = _shown(client, vid)
    assert "Heater" not in shown and shown.get("Pace") == "50 km/h", shown


def test_the_old_keys_are_still_taken_from_an_assistant(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        result = mcp_more.t_set_home_widgets(
            conn, {"vehicle": slug(vid), "widgets": [{"key": "powertrain", "on": False}, {"key": "x-tile-p-one-heat"}, {"key": "car_data"}]}
        )
    assert result


def test_a_hidden_widget_stays_hidden_while_the_old_tile_had_nothing_to_show(client):  # every save stored the tile, seen or not
    vid = create_vehicle(client)
    _say(vid, speed_kmh=50)
    _layout(vid, {"k": "powertrain", "s": "s", "on": True}, _car_data("speed", on=False))
    with db.tx() as conn:
        car = next(w for w in widgets.layout(conn, vid) if w.key == "car_data")
    assert not car.on and car.opts["channels"] == "speed"


def test_a_value_that_was_not_there_when_the_list_was_saved_still_comes(client):
    vid = create_vehicle(client)
    _say(vid, speed_kmh=50)
    _save(client, vid, "speed")
    _say(vid, gearbox_oil_temp_c=68)
    assert "68 °C" in _shown(client, vid).values()


def test_two_plugins_with_a_value_of_the_same_name_both_show(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        for addon, label, value in (("aaa", "Temp A", "11"), ("bbb", "Temp B", "22")):
            manifest = {"id": addon, "kind": "plugin", "name": addon, "icon": "plug"}
            manifest["tiles"] = [{"id": "t", "label": label, "icon": "gauge", "signal": "temp"}]
            conn.execute(
                "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, status, active, created_at) "
                "VALUES(?, 'plugin', ?, ?, 'configured', 1, datetime('now'))",
                (vid, addon, json.dumps(manifest)),
            )
            conn.execute(
                "INSERT INTO row_values(vehicle_id, addon_id, row_id, value, updated) VALUES(?, ?, 'temp', ?, datetime('now'))",
                (vid, addon, value),
            )
    shown = _shown(client, vid)
    assert "11" in shown.values() and "22" in shown.values(), shown


def test_all_leaves_a_hidden_value_tile_off_until_all_is_chosen_anew(client):
    vid = create_vehicle(client)
    _say(vid, speed_kmh=50)
    _plugin(vid)
    _layout(vid, {"k": "x-tile-p-one-pace", "s": "s", "on": False}, _car_data("all"))
    assert "Pace" not in _shown(client, vid)
    _save(client, vid, "all")  # saved as it was
    assert "Pace" not in _shown(client, vid)
    _save(client, vid, "speed")
    _save(client, vid, "all")  # "All" pressed
    assert "Pace" in _shown(client, vid)


def test_essentials_only_of_the_engine_tile_stays_the_first_two(client):
    vid = create_vehicle(client)
    _say(vid, gearbox_oil_temp_c=68, gear=4, engine_rpm=1830, ignition="on")
    _layout(vid, {"k": "powertrain", "s": "s", "on": True, "o": {"detail": "simple"}}, _car_data())
    values = _shown(client, vid).values()
    assert "68 °C" in values and "4" in values and "1830 rpm" not in values, values


def test_a_tile_the_stored_arrangement_does_not_name_yet_counted_as_shown(client):  # installed or updated to after the last save
    vid = create_vehicle(client)
    _say(vid, speed_kmh=50)
    _layout(vid, _car_data("speed", on=False))
    _plugin(vid)
    assert 'class="wd-slot m locked" data-k="car_data"' in client.get(f"/v/{slug(vid)}").text
    assert sorted(_shown(client, vid).values()) == ["45 min", "50 km/h"]


def test_the_button_all_brings_the_hidden_values_back_also_when_all_was_chosen_already(client):
    vid = create_vehicle(client)
    _say(vid, speed_kmh=50)
    _plugin(vid)
    _layout(vid, {"k": "x-tile-p-one-pace", "s": "s", "on": False}, _car_data("all"))
    order = [w.key for w in widgets.REGISTRY]
    form = {"k": order, "on_car_data": "1", "opt_car_data_channels": "all", "all_pressed": "1"}
    assert client.post(f"/v/{slug(vid)}/widgets", data=form).status_code == 303
    assert "Pace" in _shown(client, vid)


def test_the_button_all_brings_hidden_engine_values_back_for_good(client):
    vid = create_vehicle(client)
    _say(vid, gearbox_oil_temp_c=68, gear=4, ignition="on")
    _layout(vid, {"k": "powertrain", "s": "s", "on": False}, _car_data())
    assert "68 °C" not in _shown(client, vid).values()
    _save(client, vid, "all")
    _save(client, vid, "auto")  # back to "Automatic": what was brought back stays
    assert "68 °C" in _shown(client, vid).values(), _shown(client, vid)
