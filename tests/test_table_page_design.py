"""Table pages for a finer design: no buttons on a row without a key, a note per group, a curve per row, a row that opens a page, the order of the groups -
and a page that waits for a plugin."""

import json

from carassistant import addons, db, pagemods, pluginsvc
from test_pagemods import _car

PAGES = [
    {
        "id": "values",
        "kind": "table",
        "title": "Values",
        "row_key": "addr",
        "row_buttons": ["read"],
        "group_by": "grp",
        "group_note": "stand",
        "group_order": ["Motor", "DPF", "Gearbox"],
        "row_page": "goto",
        "series_field": "hist",
        "fields": [
            {"key": "grp", "label": "Group", "type": "text"},
            {"key": "stand", "label": "Stand", "type": "text"},
            {"key": "addr", "label": "Address", "type": "text"},
            {"key": "name", "label": "Name", "type": "text"},
            {"key": "goto", "label": "Page", "type": "text"},
            {"key": "hist", "label": "History", "type": "text"},
        ],
    },
    {"id": "unit", "kind": "text", "title": "Unit", "blocks": [{"p": "A unit."}]},
    {"id": "waits", "kind": "text", "title": "Waits", "needs_plugin": "the-plugin", "blocks": [{"p": "Only with the plugin."}]},
]
PKG = {
    "id": "tbl-design",
    "kind": "integration",
    "name": "Design",
    "version": "1",
    "pages": PAGES,
    "buttons": [{"id": "read", "label": "Read", "action": "/x/read"}],
    "service": {"entry": "main.py", "routes": [{"prefix": "/x/"}]},
}
ROWS = [
    {"grp": "Gearbox", "stand": "Stand 10:00", "addr": "7E1", "name": "Gear", "goto": "unit", "hist": ""},
    {"grp": "Motor", "stand": "Stand 14:32", "addr": "", "name": "Zeitpunkt", "goto": "", "hist": ""},
    {"grp": "Motor", "stand": "later", "addr": "7E0", "name": "Boost", "goto": "nowhere", "hist": json.dumps([[1, 88], [2, 90], [3, 92]])},
    {"grp": "Zeta", "stand": "", "addr": "7E9", "name": "Late", "goto": "", "hist": ""},
    {"grp": "Alpha", "stand": "", "addr": "7E8", "name": "Early", "goto": "", "hist": ""},
]


def _setup(client):
    vid, slug = _car(client)
    manifest = addons.parse_package(json.dumps(PKG).encode())
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()[0]
        pk = addons.add(conn, vid, manifest, source, "0" * 64)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        for row in ROWS:
            pagemods.add(conn, vid, "tbl-design", manifest["pages"][0], row)
    return vid, slug, pk


def test_the_manifest_keeps_the_new_keys_and_drops_what_does_not_fit():
    page = addons.parse_package(json.dumps(PKG).encode())["pages"][0]
    assert (page["group_note"], page["row_page"], page["series_field"]) == ("stand", "goto", "hist")
    assert page["group_order"] == ["Motor", "DPF", "Gearbox"]
    bad = {**PKG, "pages": [{**PAGES[0], "group_note": "none", "row_page": "none", "series_field": "none", "group_order": [1, ""]}]}
    page = addons.parse_package(json.dumps(bad).encode())["pages"][0]
    assert not {"group_note", "row_page", "series_field", "group_order"} & set(page)
    waits = next(p for p in addons.parse_package(json.dumps(PKG).encode())["pages"] if p["id"] == "waits")
    assert waits["needs_plugin"] == "the-plugin"


def test_groups_notes_curves_and_links(client, monkeypatch):
    _vid, slug, _pk = _setup(client)
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    html = client.get(f"/v/{slug}/pages/tbl-design/values").text
    order = [html.index(name) for name in ("Motor", "Gearbox", "Alpha", "Zeta")]
    assert order == sorted(order)  # the named groups first, in the order given; the others alphabetically after them
    assert "Stand 14:32" in html and "tbl-note" in html  # the note of the FIRST row of the group
    assert "later" not in html and "Stand 10:00" in html  # (the helper fields are no columns)
    assert html.count('data-href="') == 1 and "/pages/tbl-design/unit" in html  # a page of its own package only
    assert 'data-series="88.0,90.0,92.0"' in html  # the pairs give their values
    assert "<form" not in html.split("Zeitpunkt")[1].split("</tr>")[0]  # no key, no buttons
    assert html.count("button/read") == 4  # every row with a key: Boost, Gear, Late, Early


def test_a_page_that_needs_a_plugin_is_hidden_until_it_is_there(client, monkeypatch):
    vid, _slug, _pk = _setup(client)
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    with db.tx() as conn:
        assert "waits" not in [p["id"] for p in pagemods.module(conn, vid, "tbl-design")["pages"]]
        plugin = addons.parse_package(json.dumps({"id": "the-plugin", "kind": "plugin", "name": "P", "version": "1"}).encode())
        ppk = addons.add(conn, vid, plugin)
        conn.execute("UPDATE vehicle_addons SET active = 0 WHERE id = ?", (ppk,))
        assert "waits" not in [p["id"] for p in pagemods.module(conn, vid, "tbl-design")["pages"]]  # installed but off
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (ppk,))
        assert "waits" in [p["id"] for p in pagemods.module(conn, vid, "tbl-design")["pages"]]


SWITCH_PKG = {
    **PKG,
    "id": "tbl-switch",
    "pages": [
        {
            **PAGES[0],
            "row_switch": {"field": "hist_on", "setting": "setting", "confirm_off": True},
            "fields": [
                *PAGES[0]["fields"],
                {"key": "hist_on", "label": "On", "type": "text"},
                {"key": "setting", "label": "S", "type": "text"},
            ],
        }
    ],
    "settings": [{"key": "hist_oil", "label": "Write the history", "type": "bool"}, {"key": "other", "label": "Other", "type": "text"}],
}


def test_a_row_switch_turns_one_yes_no_setting(client, monkeypatch):
    vid, slug = _car(client)
    manifest = addons.parse_package(json.dumps(SWITCH_PKG).encode())
    page = manifest["pages"][0]
    assert page["row_switch"] == {"field": "hist_on", "setting_field": "setting", "confirm_off": True}
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()[0]
        pk = addons.add(conn, vid, manifest, source, "0" * 64)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        for row in (
            {"grp": "A", "addr": "1", "name": "Oil", "hist_on": "1", "setting": "hist_oil"},
            {"grp": "A", "addr": "2", "name": "Text setting", "hist_on": "0", "setting": "other"},  # not a yes / no setting: no switch
        ):
            pagemods.add(conn, vid, "tbl-switch", page, row)
    monkeypatch.setattr(pluginsvc, "restart", lambda pk: None)
    html = client.get(f"/v/{slug}/pages/tbl-switch/values").text
    assert html.count("data-rowswitch") == 1 and f"/integrations/{pk}/rowswitch" in html and "data-confirm-off=" in html
    assert 'value="hist_oil"' in html and "checked" in html
    on = client.post(f"/v/{vid}/integrations/{pk}/rowswitch", data={"setting": "hist_oil", "on": "1"}).json()
    assert on["ok"] is True
    with db.tx() as conn:
        assert addons.get(conn, vid, pk)["vals"]["hist_oil"] == "1"
    client.post(f"/v/{vid}/integrations/{pk}/rowswitch", data={"setting": "hist_oil"})
    with db.tx() as conn:
        assert addons.get(conn, vid, pk)["vals"]["hist_oil"] == "0"
    assert (
        client.post(f"/v/{vid}/integrations/{pk}/rowswitch", data={"setting": "other", "on": "1"}).status_code == 404
    )  # only a yes / no setting
    assert client.post(f"/v/{vid}/integrations/{pk}/rowswitch", data={"setting": "nothing", "on": "1"}).status_code == 404


def test_a_page_that_waits_for_a_plugin_does_not_read_the_whole_package_list(client, monkeypatch):
    """The navigation asks for the pages of the packages several times on every page: building the full list there made every page of a car with many
    packages take about a second (0.8.24 and 0.9.0)."""
    vid, _slug, _pk = _setup(client)

    def never(*_args, **_kw):
        raise AssertionError("the whole package list was read for the navigation")

    def waits():
        with db.tx() as conn:
            found = pagemods.active_modules(conn, vid)
        return any(p["id"] == "waits" for m in found for p in m["pages"])

    monkeypatch.setattr(addons, "list_for", never)
    assert not waits()  # the plugin it waits for is not there
    with db.tx() as conn:
        plugin = addons.parse_package(json.dumps({"id": "the-plugin", "kind": "plugin", "name": "The plugin", "version": "1"}).encode())
        pk = addons.add(conn, vid, plugin, conn.execute("SELECT id FROM sources LIMIT 1").fetchone()[0], "0" * 64)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
    assert waits()
