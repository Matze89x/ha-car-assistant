"""The page kind ``table``: sorting heads, a search box, a symbol in front of a row and buttons of the package on every row (``row_key`` goes to the plugin)."""

import json

from carassistant import addons, db, pagemods, pluginsvc
from test_pagemods import _car

PKG = {
    "id": "tbl-extras",
    "kind": "integration",
    "name": "Table extras",
    "version": "1",
    "pages": [
        {
            "id": "scan",
            "kind": "table",
            "title": "Scan",
            "sort": True,
            "filter": True,
            "icon_field": "symbol",
            "row_key": "addr",
            "row_buttons": ["clear", "clear", "nope", "Bad Id"],
            "fields": [
                {"key": "addr", "label": "Address", "type": "text"},
                {"key": "name", "label": "Unit", "type": "text"},
                {"key": "n", "label": "Faults", "type": "number"},
                {"key": "symbol", "label": "Symbol", "type": "text"},
            ],
        }
    ],
    "buttons": [{"id": "clear", "label": "Clear", "icon": "delete", "action": "/x/clear", "confirm": "Clear it?"}],
    "service": {"entry": "main.py", "routes": [{"prefix": "/x/"}]},
}
ROWS = [("01", "Engine", 3, "alert"), ("02", "Gearbox", 10, ""), ("03", "Airbag", 0, "check")]


def test_the_manifest_keeps_what_fits():
    page = addons.parse_package(json.dumps(PKG).encode())["pages"][0]
    assert page["sort"] and page["filter"] and page["icon_field"] == "symbol" and page["row_key"] == "addr"
    assert page["row_buttons"] == ["clear", "nope"]  # a name that is no id goes; whether a button exists is seen when the page is drawn
    bad = {**PKG, "pages": [{**PKG["pages"][0], "icon_field": "none", "row_key": "none", "sort": "yes"}]}
    page = addons.parse_package(json.dumps(bad).encode())["pages"][0]
    assert not {"icon_field", "row_key", "sort"} & set(page)


def _setup(client):
    vid, slug = _car(client)
    manifest = addons.parse_package(json.dumps(PKG).encode())
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()[0]
        pk = addons.add(conn, vid, manifest, source, "0" * 64)  # (a package with a service comes from a source)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        page = manifest["pages"][0]
        for addr, name, faults, symbol in ROWS:
            pagemods.add(conn, vid, "tbl-extras", page, {"addr": addr, "name": name, "n": faults, "symbol": symbol})
    return vid, slug, pk


def test_numbers_sort_as_numbers_and_the_filter_finds(client):
    _vid, slug, _pk = _setup(client)
    html = client.get(f"/v/{slug}/pages/tbl-extras/scan?sort=n&dir=desc").text
    assert html.index("Gearbox") < html.index("Engine") < html.index("Airbag")  # 10, 3, 0 - not "3", "10", "0"
    html = client.get(f"/v/{slug}/pages/tbl-extras/scan?sort=n&dir=asc").text
    assert html.index("Airbag") < html.index("Engine") < html.index("Gearbox")
    html = client.get(f"/v/{slug}/pages/tbl-extras/scan?q=gear").text
    assert "Gearbox" in html and "Engine" not in html and "Airbag" not in html
    assert "mdi" in html or "<svg" in html  # the symbol column is there


def test_a_row_button_shows_only_for_an_approved_service(client, monkeypatch):
    _vid, slug, _pk = _setup(client)
    assert "button/clear" not in client.get(f"/v/{slug}/pages/tbl-extras/scan").text  # nobody approved the service
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    html = client.get(f"/v/{slug}/pages/tbl-extras/scan").text
    assert html.count("button/clear") == 3 and 'name="row" value="02"' in html and 'name="back" value="scan"' in html
    assert 'data-confirm="Clear it?"' in html


def test_the_answer_page_goes_back_to_the_table(client):
    vid, _slug, pk = _setup(client)
    html = client.post(f"/v/{vid}/integrations/{pk}/button/clear", data={"row": "02", "back": "scan"}).text
    assert 'href="/v/' in html and '/pages/tbl-extras/scan"' in html  # the way back leads to the table, not to the package list
    html = client.post(f"/v/{vid}/integrations/{pk}/button/clear", data={"row": "02", "back": "../x"}).text
    assert "/pages/tbl-extras/../x" not in html


def test_an_inline_press_answers_with_a_message_and_a_level(client, monkeypatch):
    vid, _slug, pk = _setup(client)
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    monkeypatch.setattr(pluginsvc, "running", lambda pk: True)
    seen = {}

    def fake(pk, path, payload, vehicle_id, user="ha", timeout=10.0):
        seen.update(path=path, payload=payload)
        return True, "Ignition is off", {"message": "Ignition is off", "level": "warn"}

    monkeypatch.setattr(pluginsvc, "ask", fake)
    r = client.post(f"/v/{vid}/integrations/{pk}/button/clear", data={"row": "02", "back": "scan", "inline": "1"})
    assert r.status_code == 200 and r.json() == {"ok": True, "message": "Ignition is off", "level": "warn"}
    assert seen["path"] == "/x/clear" and seen["payload"]["row"] == "02"
    monkeypatch.setattr(pluginsvc, "ask", lambda *a, **k: (False, "", {}))
    r = client.post(f"/v/{vid}/integrations/{pk}/button/clear", data={"row": "02", "inline": "1"})
    assert r.json()["ok"] is False and r.json()["level"] == "error" and r.json()["message"]  # a words of ours when the plugin says none
    monkeypatch.setattr(pluginsvc, "ask", lambda *a, **k: (True, "Cleared", {"message": "Cleared", "level": "bogus"}))
    assert (
        client.post(f"/v/{vid}/integrations/{pk}/button/clear", data={"inline": "1"}).json()["level"] == "info"
    )  # an unknown level is none


def test_the_row_forms_are_sent_in_the_background(client):
    _vid, slug, _pk = _setup(client)
    html = client.get(f"/v/{slug}/pages/tbl-extras/scan").text
    assert 'data-reload="tbl"' in html


def test_a_page_of_an_integration_may_use_a_button_of_a_plugin_of_the_same_car(client, monkeypatch):
    vid, slug = _car(client)
    plugin = {**PKG, "id": "svc-plugin", "kind": "plugin", "name": "Service plugin", "pages": []}
    integration = {
        "id": "page-int",
        "kind": "integration",
        "name": "Pages",
        "version": "1",
        "pages": [{**PKG["pages"][0], "row_buttons": ["svc-plugin:clear", "svc-plugin:missing", "other-plugin:clear"]}],
    }
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()[0]
        ppk = addons.add(conn, vid, addons.parse_package(json.dumps(plugin).encode()), source, "0" * 64)
        ipk = addons.add(conn, vid, addons.parse_package(json.dumps(integration).encode()))
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id IN (?, ?)", (ppk, ipk))
        page = addons.parse_package(json.dumps(integration).encode())["pages"][0]
        pagemods.add(conn, vid, "page-int", page, {"addr": "07", "name": "Engine", "n": 1, "symbol": ""})
    assert "button/clear" not in client.get(f"/v/{slug}/pages/page-int/scan").text  # the plugin's service is not approved
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    html = client.get(f"/v/{slug}/pages/page-int/scan").text
    assert html.count(f"/plugins/{ppk}/button/clear") == 1 and "other-plugin" not in html and "missing" not in html
    assert 'name="back_addon" value="page-int"' in html
    answer = client.post(f"/v/{vid}/plugins/{ppk}/button/clear", data={"row": "07", "back": "scan", "back_addon": "page-int"}).text
    assert "/pages/page-int/scan" in answer  # the way back leads to the integration's page
    answer = client.post(f"/v/{vid}/plugins/{ppk}/button/clear", data={"row": "07", "back": "scan", "back_addon": "nothing"}).text
    assert "/pages/nothing/" not in answer


def test_a_row_button_is_neither_on_the_tile_nor_in_the_settings_and_counts_in_no_limit():
    buttons = [{"id": f"t{n}", "label": f"Tile {n}", "action": "/x/t"} for n in range(3)]
    buttons += [{"id": f"s{n}", "label": f"Set {n}", "action": "/x/s", "place": "settings"} for n in range(4)]
    buttons += [
        {"id": "row_a", "label": "Read", "action": "/x/read", "place": "row", "command": "lock"},
        {"id": "row_b", "label": "No route", "place": "row", "page": "scan"},  # a row button calls the service: this one is dropped
        {"id": "row_c", "label": "Nothing", "place": "row"},
    ]
    parsed = addons.parse_package(json.dumps({**PKG, "buttons": buttons}).encode())["buttons"]
    assert [b["id"] for b in parsed] == [*(f"t{n}" for n in range(3)), *(f"s{n}" for n in range(4)), "row_a"]
    row = parsed[-1]
    assert row["place"] == "row" and "command" not in row  # a row button is never a command towards the car


def test_the_card_and_the_settings_page_leave_a_row_button_out(client, monkeypatch):
    _vid, slug, pk = _setup(client)
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    manifest = addons.parse_package(json.dumps({**PKG, "buttons": [{**PKG["buttons"][0], "place": "row"}]}).encode())
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET manifest = ? WHERE id = ?", (json.dumps(manifest), pk))
    assert "button/clear" in client.get(f"/v/{slug}/pages/tbl-extras/scan").text  # in the table
    assert "button/clear" not in client.get(f"/v/{slug}/integrations").text  # not on the card
    assert "button/clear" not in client.get(f"/v/{slug}/integrations/tbl-extras/settings").text  # not in the settings


def _long(client, count=120):
    vid, slug, pk = _setup(client)
    with db.tx() as conn:
        conn.execute("DELETE FROM page_rows WHERE vehicle_id = ?", (vid,)) if False else None
        page = addons.parse_package(json.dumps(PKG).encode())["pages"][0]
        for n in range(count):
            pagemods.add(conn, vid, "tbl-extras", page, {"addr": f"{n:03d}", "name": f"Unit {n:03d}", "n": n, "symbol": ""})
    return vid, slug, pk


def test_a_long_table_comes_in_pieces_with_a_button_for_the_next(client):
    _vid, slug, _pk = _long(client)
    first = client.get(f"/v/{slug}/pages/tbl-extras/scan").text
    assert (
        first.count("<tr>") + first.count("<tr ") - first.count('class="tbl-group"') - first.count("tbl-more") <= 51
    )  # one header row + 50 rows
    assert "tbl-more" in first and "data-more=" in first
    fetch = first.split('data-more="')[1].split('"')[0].replace("&amp;", "&")
    assert "part=1" in fetch and "start=50" in fetch
    piece = client.get(fetch).text
    assert "<html" not in piece and piece.count("<td ") + piece.count("<td>") >= 50  # only rows
    assert "start=100" in piece  # and the button after them
    last = client.get(fetch.replace("start=50", "start=100")).text
    assert "tbl-more" not in last  # 20 are left: no further button
    longer = client.get(f"/v/{slug}/pages/tbl-extras/scan?n=100").text  # without the script: a longer page
    assert "n=150" in longer


def test_a_piece_keeps_the_search_and_the_sort(client):
    _vid, slug, _pk = _long(client)
    page = client.get(f"/v/{slug}/pages/tbl-extras/scan?q=Unit&sort=name&dir=desc").text
    fetch = page.split('data-more="')[1].split('"')[0].replace("&amp;", "&")
    assert "q=Unit" in fetch and "sort=name" in fetch and "dir=desc" in fetch
    piece = client.get(fetch).text
    assert piece.index("Unit 069") < piece.index("Unit 068")  # goes on where the first piece ended (119 ... 70 came first)
