"""``POST /api/v1/vehicles/<id>/rows`` (feature ``rows-raw``): the raw values of a plugin's own rows, kept per row and per plugin - no free signal, no channel."""

import io
import json
import zipfile

from tests.test_row_values import _plugin, _save
from tests.test_web import create_vehicle, slug

from carassistant import addons, connectors, db, forget, items, owndata, rowsio, transform, vehiclebackup


def _ids(vid, pk):
    with db.tx() as conn:
        return [r["id"] for r in items.parse(addons.get(conn, vid, pk)["vals"]["obd"])[items.CUSTOM]]


def _setup(client, labels=("Soot",)):
    vid, pk, h = _plugin(client)
    _save(client, vid, pk, [{"id": name.lower(), "label": name, "unit": "g"} for name in labels])
    return vid, pk, h, _ids(vid, pk)


def _post(client, vid, h, values):
    return client.post(f"/api/v1/vehicles/{vid}/rows", json={"values": values}, headers=h)


def _state(vid):
    with db.tx() as conn:
        return connectors.read_state(conn, vid, "rows-a")


def _held(vid):
    with db.tx() as conn:
        return {r["row_id"]: r["value"] for r in conn.execute("SELECT row_id, value FROM row_values WHERE vehicle_id = ?", (vid,))}


def test_the_value_is_converted_and_is_no_free_signal(client):
    vid, pk, h, [rid] = _setup(client)
    assert "rows-raw" in client.get("/api/v1", headers=h).json()["features"]
    with db.tx() as conn:
        transform.merge(conn, pk, {rowsio.key_of(rid): "value | float / 100"})
    answer = _post(client, vid, h, {rid: "1580"}).json()
    got = answer["rows"][rid]
    assert got["raw"] == "1580" and got["value"] == 15.8 and got["unit"] == "g" and got["skipped"] is False and got["updated"]
    assert answer["rejected"] == {}
    assert client.get(f"/api/v1/vehicles/{vid}/signals", headers=h).json()["signals"] == {}
    assert client.get(f"/api/v1/vehicles/{vid}/rows", headers=h).json()["rows"][rid]["value"] == 15.8
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert "1580" in page and "15.8" in page
    preview = client.get(f"/v/{slug(vid)}/plugins/{pk}/rules/preview", params={"field": f"row.{rid}", f"r__row.{rid}": "value | float"})
    assert preview.json()["raw"] == "1580" and preview.json()["out"] == "1580 g"


def test_an_expression_that_gives_nothing_says_skipped(client):
    vid, pk, h, [rid] = _setup(client)
    with db.tx() as conn:
        transform.merge(conn, pk, {rowsio.key_of(rid): "none if value == '0' else value"})
    got = _post(client, vid, h, {rid: "0"}).json()["rows"][rid]
    assert got["skipped"] is True and got["value"] is None and got["error"] == ""
    assert _post(client, vid, h, {rid: "5"}).json()["rows"][rid]["skipped"] is False


def test_an_older_value_never_replaces_a_newer_one_and_null_removes(client):
    vid, _pk, h, [rid] = _setup(client)
    _post(client, vid, h, {rid: {"value": 7, "measured_at": "2026-12-01T10:00:00Z"}})
    got = _post(client, vid, h, {rid: {"value": 3, "measured_at": "2026-11-01T10:00:00Z"}}).json()["rows"][rid]
    assert got["raw"] == "7" and got["updated"].startswith("2026-12-01T10:00:00")
    _post(client, vid, h, {rid: None})
    assert _held(vid) == {}


def test_one_refused_row_takes_no_other_one_down(client):
    vid, _pk, h, [soot, ash] = _setup(client, ("Soot", "Ash"))
    res = _post(client, vid, h, {soot: "1", ash: "x" * 2001, "stranger": "2"})
    assert res.status_code == 200 and res.json()["rejected"] == {ash: "too_long", "stranger": "unknown_row"}
    assert _held(vid) == {soot: "1"}
    res = _post(client, vid, h, {soot: {"value": "2", "measured_at": "soon"}, ash: {"measured_at": "2026-12-01T10:00:00Z"}})
    assert res.json()["rejected"] == {soot: "bad_time", ash: "not_a_value"}
    assert _post(client, vid, h, {}).status_code == 422
    assert _post(client, vid, h, {f"r{n}": "1" for n in range(301)}).status_code == 422


def test_two_hundred_long_values_fit_in_one_call(client):
    vid, _pk, h, [rid] = _setup(client)
    res = _post(client, vid, h, {rid: "1", **{f"x{n}": "v" * 2000 for n in range(199)}})
    assert res.status_code == 200 and len(res.json()["rejected"]) == 199


def test_a_row_value_counts_before_a_signal_until_the_signal_is_sent_again(client):
    vid, _pk, h, [rid] = _setup(client)
    signal = lambda value: client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {rid: value}}, headers=h)  # noqa: E731
    raw = lambda: client.get(f"/api/v1/vehicles/{vid}/rows", headers=h).json()["rows"][rid]["raw"]  # noqa: E731
    signal("1")
    _post(client, vid, h, {rid: "2"})
    assert raw() == "2"
    signal(None)  # the old signal is tidied away after moving over: the row value stays
    assert raw() == "2" and _held(vid) == {rid: "2"}
    signal("3")  # a plugin that goes back to signals
    assert raw() == "3" and _held(vid) == {}


def test_what_was_refused_is_told_also_to_who_asks_for_the_smallest_answer(client):
    vid, _pk, h, [rid] = _setup(client)
    url = f"/api/v1/vehicles/{vid}/rows?compact=1"
    assert client.post(url, json={"values": {rid: "1"}}, headers=h).status_code == 204
    res = client.post(url, json={"values": {"stranger": "2"}}, headers=h)
    assert res.status_code == 200 and res.json()["rejected"] == {"stranger": "unknown_row"}


def test_only_what_was_kept_is_a_data_point_and_it_goes_with_its_value(client):
    vid, pk, h, [soot, ash] = _setup(client, ("Soot", "Ash"))
    points = lambda: {r["name"]: r["value"] for r in _state(vid) if r["grp"] == "rows"}  # noqa: E731
    _post(client, vid, h, {soot: {"value": "5", "measured_at": "2026-12-01T10:00:00Z"}, ash: "1"})
    _post(client, vid, h, {soot: {"value": "999", "measured_at": "soon"}, "nope": "x" * 3000})
    _post(client, vid, h, {soot: {"value": "4", "measured_at": "2026-11-01T10:00:00Z"}})  # older: not kept
    assert points() == {soot: "5", ash: "1"}
    _post(client, vid, h, {soot: None})
    assert points() == {ash: "1"}
    _save(client, vid, pk, [{"id": soot, "label": "Soot", "unit": "g"}])
    assert points() == {}


def test_the_map_and_the_traffic_list_know_the_call(client):
    from carassistant import linkmap, traffic

    linkmap._seen.clear()  # (the same words a moment ago are not written again: other tests use the same names)
    vid, _pk, h, [rid] = _setup(client)
    _post(client, vid, h, {rid: "1"})
    with db.tx() as conn:
        names = [r["name"] for r in conn.execute("SELECT name FROM signal_state WHERE vehicle_id = ?", (vid,))]
    assert names == ["rows"]
    assert traffic.CALL_WORDS["POST /rows"] == "trp.call_send"


def test_two_plugins_with_the_same_row_id_are_both_in_the_car_data_widget(client):
    from carassistant import i18n

    vid, _pk, h, [rid] = _setup(client)
    with db.tx() as conn:
        [first] = addons.list_for(conn, vid)
        manifest = {"id": "rows-b", "kind": "plugin", "name": "Other", "version": "1", "settings": first["m"]["settings"]}
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        other = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (other,))
        token = addons.new_token(conn, vid, addons.get(conn, vid, other))
    _save(client, vid, other, [{"id": rid, "label": "Ash", "unit": "g"}])
    _post(client, vid, h, {rid: "10"})
    _post(client, vid, {"Authorization": f"Bearer {token}"}, {rid: "20"})
    with db.tx() as conn:
        listed = owndata.rows(conn, vid, i18n.translator("en"), addons.list_for(conn, vid))
    assert sorted((r["label"], r["value"]) for r in listed) == [("Ash", "20 g"), ("Soot", "10 g")]


def test_the_car_data_widget_lists_it_and_notices_a_change(client):
    from carassistant import i18n

    vid, _pk, h, [rid] = _setup(client)
    _post(client, vid, h, {rid: "1580"})
    with db.tx() as conn:
        listed = owndata.rows(conn, vid, i18n.translator("en"), addons.list_for(conn, vid))
        before = owndata.marker(conn, vid, "all")
    assert [(r["label"], r["value"]) for r in listed] == [("Soot", "1580 g")]
    _post(client, vid, h, {rid: "1600"})
    with db.tx() as conn:
        assert owndata.marker(conn, vid, "all") != before


def test_it_is_no_sign_of_life_of_the_car_and_the_data_points_show_it(client):
    vid, pk, h, [rid] = _setup(client)
    _post(client, vid, h, {rid: "1580"})
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM live WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0
        points = [(r["grp"], r["name"], r["value"]) for r in connectors.read_state(conn, vid, "rows-a")]
    assert points == [("rows", rid, "1580")]
    assert "Rows" in client.get(f"/v/{slug(vid)}/log/{pk}").text


def test_a_deleted_row_a_cleared_window_and_a_removed_plugin_take_the_value_with_them(client):
    vid, pk, h, [soot, ash] = _setup(client, ("Soot", "Ash"))
    _post(client, vid, h, {soot: "1", ash: "2"})
    _save(client, vid, pk, [{"id": soot, "label": "Soot", "unit": "g"}])
    assert _held(vid) == {soot: "1"}
    with db.tx() as conn:
        addon = addons.get(conn, vid, pk)
        assert forget.wipe_counts(conn, addon)["values"] == 1
        forget.wipe(conn, addon, {"values"})
    assert _held(vid) == {}
    _post(client, vid, h, {soot: "1"})
    with db.tx() as conn:
        addons.remove(conn, addons.get(conn, vid, pk))
    assert _held(vid) == {}


def test_the_car_backup_brings_it_back(client):
    vid, _pk, h, [rid] = _setup(client)
    _post(client, vid, h, {rid: "1580"})
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    doc = json.loads(zipfile.ZipFile(io.BytesIO(data)).read("vehicle.json"))
    assert [r["value"] for r in doc["tables"]["row_values"]] == ["1580"]
    from tests.test_vehicle_backup import _restore

    assert _restore(client, data).status_code == 303
    with db.tx() as conn:
        new = conn.execute("SELECT id FROM vehicles WHERE id != ?", (vid,)).fetchone()["id"]
        [item] = addons.list_for(conn, new)
        assert rowsio.stored_values(conn, new, item["addon_id"])[rid][0] == "1580"


def test_a_token_of_no_plugin_writes_no_rows(client):
    from tests.test_web import create_vehicle

    vid = create_vehicle(client)
    with db.tx() as conn:
        token = connectors.create_token(conn, "Plain", vid)
    assert _post(client, vid, {"Authorization": f"Bearer {token}"}, {"row_1": "1"}).status_code == 404


def test_the_window_raw_data_shows_nothing_twice_and_a_package_may_switch_it_off(client):
    vid, pk, h = _plugin(client)
    assert client.post(f"/api/v1/vehicles/{vid}/data", json={"speed_kmh": 137}, headers=h).status_code == 200
    page = f"/v/{slug(vid)}/plugins/{pk}/settings"
    assert 'data-raw-row="speed_kmh"' in client.get(page).text
    with db.tx() as conn:  # "raw_data": false in plugin.json: no window ...
        conn.execute("UPDATE vehicle_addons SET manifest = json_set(manifest, '$.raw_data', json('false')) WHERE id = ?", (pk,))
    assert 'data-raw-row="speed_kmh"' not in client.get(page).text
    with db.tx() as conn:  # ... but a conversion that is at work is never hidden
        transform.merge(conn, pk, {"speed_kmh": "value | float"})
    assert 'data-raw-row="speed_kmh"' in client.get(page).text
    parsed = addons.parse_package(json.dumps({"id": "raw-off", "kind": "plugin", "name": "R", "version": "1", "raw_data": False}).encode())
    assert parsed["raw_data"] is False


def test_a_compact_row_without_channel_and_stored_raw_data_stay_reachable(client):
    vid = create_vehicle(client)
    row = {"id": "soot", "label": "Soot", "icon": "speedometer", "fields": [{"key": "last", "type": "value"}]}
    setting = {"key": "readings", "type": "items", "label": "Readings", "catalog": [row]}
    manifest = {"id": "demo-compact", "kind": "plugin", "name": "Compact", "version": "1", "settings": [setting]}
    with db.tx() as conn:
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()))
        conn.execute(
            "UPDATE vehicle_addons SET active = 1, settings = ? WHERE id = ?",
            (json.dumps({"readings": json.dumps({"soot": {"on": True}})}), pk),
        )
        head = {"Authorization": f"Bearer {addons.new_token(conn, vid, addons.get(conn, vid, pk))}"}
    assert _post(client, vid, head, {"soot": "1580"}).status_code == 200
    with db.tx() as conn:
        transform.merge(conn, pk, {rowsio.key_of("soot"): "value | float / 100"})
    page = client.get(f"/v/{slug(vid)}/plugins/{pk}/settings").text
    assert "1580" in page and 'data-conv="row.soot"' in page
