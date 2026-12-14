"""A menu of interfaces in the settings of a plugin (``type: "interfaces"``, docs/plugins.md): the person ticks what the plugin fills, ONLY that is taken for it
on this car (claims.py), what another plugin of the car holds is locked and says who holds it, and what is ticked off is free again for the next plugin."""

import json
import re
import sys
from pathlib import Path

from tests.test_web import create_vehicle, slug

from carassistant import addons, claims, db, i18n, interfaces

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_plugin  # noqa: E402

HDR = lambda token: {"Authorization": f"Bearer {token}"}  # noqa: E731


def _menu(offers=None, claims_fixed=None, key="take"):
    field = {"key": key, "type": "interfaces", "label": "What it delivers"}
    if offers is not None:
        field["offers"] = offers
    return {"settings": [field], **({"claims": claims_fixed} if claims_fixed else {})}


def _plugin(vid, addon_id, name, extra=None):
    """A plugin without a service on a car and switched on; returns (install, token)."""
    manifest = {
        "id": addon_id,
        "kind": "plugin",
        "name": name,
        "version": "1",
        **(extra or _menu(["fuel_level_pct", "range_km", "odometer_km"])),
    }
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        return pk, addons.new_token(conn, vid, addons.get(conn, vid, pk))


def _save(client, vid, pk, ticked, key="take"):
    return client.post(f"/v/{slug(vid)}/integrations/{pk}/setup", data={f"{key}__{name}": "1" for name in ticked})


def _rows(client, vid, pk, key="take"):
    """The menu of a plugin as the page draws it: ``{interface: (locked, holder named)}``."""
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    out = {}
    for row in re.findall(r'<label class="nm-row sw-row[^"]*">.*?</label>', page, re.S):
        name = re.search(rf'name="{key}__([a-z_0-9]+)"', row)
        if name:
            out[name.group(1)] = ("disabled" in row, re.search(r"Occupied by ([^<]+)<", row) is not None)
    return out


def test_the_type_is_stored_as_a_multiselect_with_the_offered_interfaces():
    [field] = addons.clean_setting_fields(
        [
            {
                "key": "take",
                "type": "interfaces",
                "label": "L",
                "style": "chips",
                "offers": ["range_km", "nonsense", "range_km", "measured_at", "fuel_level_pct", 5],
            }
        ]
    )
    assert field["type"] == "multiselect" and field["offers"] == [
        "range_km",
        "fuel_level_pct",
    ]  # unknown, doubled and measured_at are left out; the order stays
    assert [o["value"] for o in field["options"]] == ["range_km", "fuel_level_pct"] and "style" not in field
    [everything] = addons.clean_setting_fields([{"key": "take", "type": "interfaces"}])
    assert (
        len(everything["offers"]) > 30 and "measured_at" not in everything["offers"]
    )  # none named = every interface that has a name in the app
    assert "tyre_pressure_bar" in everything["offers"]


def test_the_choices_are_named_in_the_language_of_the_page_and_a_held_one_says_who():
    held = {"fuel_level_pct": {"pk": 5, "name": "Other"}}
    en = addons.interface_options(["fuel_level_pct", "tyre_pressure_bar"], "en", held, 9)
    assert en[0] == {
        "value": "fuel_level_pct",
        "label": i18n.translator("en")("hab.slot.fuel_level_pct"),
        "eg": "65 %",
        "taken": "Other",
        "taken_pk": 5,
    }
    assert "taken" not in en[1] and en[1]["label"] == "Tyre pressure (all four tyres)"
    assert "taken" not in addons.interface_options(["fuel_level_pct"], "de", held, 5)[0]  # the holder itself is no conflict


def test_what_is_ticked_is_taken_and_only_that(client):
    vid = create_vehicle(client)
    a, _ = _plugin(vid, "plugin-a", "Plugin A")
    assert _save(client, vid, a, ["fuel_level_pct", "range_km"]).status_code == 303
    with db.tx() as conn:
        assert claims.held_by(conn, vid, a) == ["fuel_level_pct", "range_km"]  # odometer_km was offered but not ticked: it stays free
        assert "odometer_km" not in claims.owners(conn, vid)
        assert addons.get(conn, vid, a)["vals"]["take"] == "fuel_level_pct,range_km"
        assert addons.typed_settings(addons.get(conn, vid, a)["m"], addons.get(conn, vid, a)["vals"])["take"] == [
            "fuel_level_pct",
            "range_km",
        ]  # the service reads a list


def test_a_taken_interface_is_locked_in_the_menu_of_the_next_plugin_and_cannot_be_posted(client):
    vid = create_vehicle(client)
    a, _ = _plugin(vid, "plugin-a", "Plugin A")
    b, _ = _plugin(vid, "plugin-b", "Plugin B")
    _save(client, vid, a, ["fuel_level_pct", "range_km"])
    assert _rows(client, vid, b) == {"fuel_level_pct": (True, True), "range_km": (True, True), "odometer_km": (False, False)}
    page = client.get(f"/v/{slug(vid)}/integrations/{b}/settings").text
    assert f"/integrations/{a}/settings" in page  # the lock leads to the plugin that holds it: there it is set free
    refused = _save(client, vid, b, ["fuel_level_pct", "odometer_km"])  # a hand-made post of a locked one
    assert refused.status_code == 400 and i18n.EN["err.interface_taken"] in refused.text.replace("&#39;", "'")
    with db.tx() as conn:
        assert claims.held_by(conn, vid, b) == []  # nothing of it was saved
    assert _save(client, vid, b, ["odometer_km"]).status_code == 303  # the free one is fine
    with db.tx() as conn:
        assert claims.owners(conn, vid)["odometer_km"]["name"] == "Plugin B"


def test_ticking_off_frees_it_for_the_other_plugin_at_once(client):
    vid = create_vehicle(client)
    a, _ = _plugin(vid, "plugin-a", "Plugin A")
    b, token_b = _plugin(vid, "plugin-b", "Plugin B")
    _save(client, vid, a, ["fuel_level_pct", "range_km"])
    got = client.post(
        f"/api/v1/vehicles/{vid}/data", headers=HDR(token_b), json={"fuel_level_pct": 40, "measured_at": "2026-11-26T08:00:00Z"}
    )
    assert "taken by Plugin A" in json.dumps(got.json())  # the value of B for a taken interface is ignored and says so
    _save(client, vid, a, ["range_km"])  # A lets go of the fuel level ...
    assert _rows(client, vid, b)["fuel_level_pct"] == (False, False)  # ... it is free in the menu of B ...
    assert _save(client, vid, b, ["fuel_level_pct"]).status_code == 303  # ... B takes it ...
    got = client.post(
        f"/api/v1/vehicles/{vid}/data", headers=HDR(token_b), json={"fuel_level_pct": 40, "measured_at": "2026-11-26T08:05:00Z"}
    )
    assert "taken by" not in json.dumps(got.json())  # ... and its values are stored
    with db.tx() as conn:
        assert (
            claims.owners(conn, vid)["fuel_level_pct"]["name"] == "Plugin B" and claims.owners(conn, vid)["range_km"]["name"] == "Plugin A"
        )


def test_a_plugin_that_is_off_holds_nothing_and_the_fixed_claims_stay(client):
    vid = create_vehicle(client)
    a, _ = _plugin(vid, "plugin-a", "Plugin A", _menu(["fuel_level_pct", "range_km"], claims_fixed=["odometer_km"]))
    b, _ = _plugin(vid, "plugin-b", "Plugin B")
    _save(client, vid, a, ["fuel_level_pct"])
    with db.tx() as conn:
        assert claims.held_by(conn, vid, a) == ["fuel_level_pct", "odometer_km"]  # what it says in plugin.json and what the person chose
    assert _rows(client, vid, b)["odometer_km"] == (True, True)  # the fixed one is locked for B as well
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET active = 0 WHERE id = ?", (a,))
    assert _rows(client, vid, b)["fuel_level_pct"] == (False, False)  # A is off: it holds nothing, B may choose


def test_an_update_of_the_package_keeps_what_the_person_chose(client):
    vid = create_vehicle(client)
    a, _ = _plugin(vid, "plugin-a", "Plugin A")
    _save(client, vid, a, ["range_km"])
    with db.tx() as conn:
        addon = addons.get(conn, vid, a)
        addons._take_claims(conn, vid, a, addon["m"])  # what an install, an update and a restore do
        assert claims.held_by(conn, vid, a) == ["range_km"]


def test_the_page_of_a_package_lists_what_it_may_take_and_check_plugin_notes_wrong_names(tmp_path):
    manifest = addons.parse_package(
        json.dumps({"id": "plugin-a", "kind": "plugin", "name": "A", "version": "1", **_menu(["range_km"])}).encode()
    )
    rows = interfaces.preview(manifest, i18n.translator("en"))["rows"]["sends"]
    assert [r["fields"] for r in rows if r["name"] == i18n.EN["pkg.row_choice"]] == [["range_km"]]
    folder = tmp_path / "plugin-a"
    folder.mkdir()
    (folder / "plugin.json").write_text(
        json.dumps({"id": "plugin-a", "kind": "plugin", "name": "A", "version": "1", **_menu(["range_km", "not_a_field"])}),
        encoding="utf-8",
    )
    _errors, notes = check_plugin.check(folder)
    assert any("not_a_field" in n and "offers" in n for n in notes), notes


def _stored(vid, pk):
    with db.tx() as conn:
        return json.loads(conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()["settings"] or "{}")


def test_a_new_install_has_everything_on_except_what_another_plugin_holds(client):
    vid = create_vehicle(client)
    a, _ = _plugin(vid, "plugin-a", "Plugin A")  # offers fuel, range, odometer
    with db.tx() as conn:
        assert claims.held_by(conn, vid, a) == ["fuel_level_pct", "odometer_km", "range_km"]  # all of it from the first minute
    b, _ = _plugin(vid, "plugin-b", "Plugin B", _menu(["fuel_level_pct", "range_km", "outside_temp_c"]))
    assert _stored(vid, b)["take"] == "outside_temp_c"  # what A holds is not B's: no conflict, B stays on
    with db.tx() as conn:
        assert claims.held_by(conn, vid, b) == ["outside_temp_c"]
        assert addons.get(conn, vid, b)["active"] == 1
    assert _rows(client, vid, b) == {"fuel_level_pct": (True, True), "range_km": (True, True), "outside_temp_c": (False, False)}
    page = client.get(f"/v/{slug(vid)}/integrations/{b}/settings").text
    assert re.search(r'name="take__outside_temp_c" value="1" checked', page)  # it is shown ticked


def test_the_package_can_say_what_is_ticked_from_the_start():
    [none] = addons.clean_setting_fields([{"key": "take", "type": "interfaces", "offers": ["range_km", "odometer_km"], "default": []}])
    assert none["default"] == "" and addons.interface_default(none, set()) == []
    [some] = addons.clean_setting_fields(
        [{"key": "take", "type": "interfaces", "offers": ["range_km", "odometer_km"], "default": ["odometer_km", "x"]}]
    )
    assert some["default"] == "odometer_km" and addons.interface_default(some, {"odometer_km"}) == []  # a taken one is never ticked
    [every] = addons.clean_setting_fields([{"key": "take", "type": "interfaces", "offers": ["range_km", "odometer_km"]}])
    assert "default" not in every and addons.interface_default(every, {"range_km"}) == ["odometer_km"]


def _says(fields, claims_fixed=None, settings=None):
    """A plugin that only SAYS what it sends (a declared interface) and has no menu of its own."""
    return {
        "interfaces": [{"direction": "sends", "name": "Values", "fields": fields}],
        **({"claims": claims_fixed} if claims_fixed else {}),
        "settings": settings or [],
    }


def test_every_plugin_that_says_what_it_sends_gets_the_menu_by_itself(client):
    from carassistant.addons import MENU_KEY

    vid = create_vehicle(client)
    a, _ = _plugin(
        vid, "plugin-a", "Plugin A", _says(["fuel_level_pct", "range_km", "not_a_field", "measured_at"], claims_fixed=["range_km"])
    )
    with db.tx() as conn:
        addon = addons.get(conn, vid, a)
        assert [f["offers"] for f in addon["m"]["settings"] if f.get("offers")] == [
            ["fuel_level_pct"]
        ]  # unknown names and the fixed claim are not offered
        assert claims.held_by(conn, vid, a) == ["fuel_level_pct", "range_km"]  # on from the start, plus the fixed one
    assert _stored(vid, a)[MENU_KEY] == "fuel_level_pct"
    b, _ = _plugin(vid, "plugin-b", "Plugin B", _says(["fuel_level_pct", "odometer_km"]))
    assert _rows(client, vid, b, MENU_KEY) == {"fuel_level_pct": (True, True), "odometer_km": (False, False)}
    assert _save(client, vid, a, [], MENU_KEY).status_code == 303  # A lets the fuel level go ...
    assert _rows(client, vid, b, MENU_KEY)["fuel_level_pct"] == (False, False)  # ... and it is free in the menu of B
    with db.tx() as conn:
        assert claims.held_by(conn, vid, a) == ["range_km"]  # only the fixed one is left


def test_a_package_that_says_nothing_has_no_menu_and_one_with_tabs_gets_a_tab(client):
    vid = create_vehicle(client)
    quiet, _ = _plugin(vid, "plugin-q", "Plugin Q", {"settings": []})
    with db.tx() as conn:
        assert addons.get(conn, vid, quiet)["m"]["settings"] == []
    tabbed, _ = _plugin(
        vid,
        "plugin-t",
        "Plugin T",
        _says(["range_km"], settings=[{"type": "tab", "id": "main", "label": "Main"}, {"key": "note", "type": "text", "label": "Note"}]),
    )
    with db.tx() as conn:
        kinds = [(f["type"], f.get("id") or f["key"]) for f in addons.get(conn, vid, tabbed)["m"]["settings"]]
    assert kinds == [("tab", "main"), ("text", "note"), ("tab", "app-interfaces"), ("multiselect", addons.MENU_KEY)]


def test_an_update_or_a_restore_never_grabs_interfaces_on_its_own(client):
    vid = create_vehicle(client)
    a, _ = _plugin(vid, "plugin-a", "Plugin A")
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET settings = '{}' WHERE id = ?", (a,))  # an install from before the menu existed
        claims.register(conn, vid, a, [])
        addons._take_claims(conn, vid, a, addons.get(conn, vid, a)["m"])  # what an update does
        assert claims.held_by(conn, vid, a) == []
    assert "take" not in _stored(vid, a)


def test_a_plugin_from_before_the_menu_says_so_instead_of_on_from_the_start(client):
    vid = create_vehicle(client)
    new, _ = _plugin(vid, "plugin-new", "Plugin New")
    old, _ = _plugin(vid, "plugin-old", "Plugin Old")
    with db.tx() as conn:  # the plugin was there before the menu: no choice stored, nothing held
        conn.execute("UPDATE vehicle_addons SET settings = '{}' WHERE id = ?", (old,))
        claims.release(conn, old)
    page_new = client.get(f"/v/{slug(vid)}/integrations/{new}/settings").text
    page_old = client.get(f"/v/{slug(vid)}/integrations/{old}/settings").text
    assert "installed before this menu existed" not in page_new
    assert "installed before this menu existed" in page_old
    assert not re.search(r'name="take__[a-z_0-9]+" value="1" checked', page_old)  # nothing is ticked: it holds nothing, it sends as before
    assert client.post(f"/v/{slug(vid)}/integrations/{old}/setup", data={"take__outside_temp_c": "1"}).status_code in (200, 303)
    assert "installed before this menu existed" not in client.get(f"/v/{slug(vid)}/integrations/{old}/settings").text  # decided now


def test_the_start_ticks_the_menu_of_an_active_plugin_from_before_the_menu_once(client):
    vid = create_vehicle(client)
    a, _ = _plugin(vid, "plugin-a", "Plugin A")  # offers fuel, range, odometer
    b, _ = _plugin(vid, "plugin-b", "Plugin B", _menu(["fuel_level_pct", "outside_temp_c"]))
    with db.tx() as conn:
        for pk in (a, b):  # both were there before the menu: no choice stored, nothing held
            conn.execute("UPDATE vehicle_addons SET settings = '{}' WHERE id = ?", (pk,))
            claims.release(conn, pk)
        assert addons.start_menus(conn) == 2
        assert sorted(claims.held_by(conn, vid, a)) == ["fuel_level_pct", "odometer_km", "range_km"]  # what it delivered, now ticked
        assert claims.held_by(conn, vid, b) == ["outside_temp_c"]  # the oldest keeps what it had; the other gets the rest
        assert addons.start_menus(conn) == 0  # once: from now on it is the person's
    assert sorted(_stored(vid, a)["take"].split(",")) == ["fuel_level_pct", "odometer_km", "range_km"]


def test_the_start_leaves_a_plugin_that_is_off_alone(client):
    vid = create_vehicle(client)
    a, _ = _plugin(vid, "plugin-a", "Plugin A")
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET settings = '{}', active = 0 WHERE id = ?", (a,))
        claims.release(conn, a)
        assert addons.start_menus(conn) == 0
    assert "take" not in _stored(vid, a)
