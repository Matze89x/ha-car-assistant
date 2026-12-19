"""One system of pages for both kinds of package: a PLUGIN describes the same drawn pages (display, table, chart, text, list) as an integration."""

import json

from carassistant import addons, db, pagemods
from test_display_page import PKG as DISPLAY_PKG
from test_display_page import _signal
from test_pagemods import _car


def _install_plugin(client, vid, pkg):
    client.post(f"/v/{vid}/plugins/upload", files={"package": ("plugin.json", json.dumps(pkg), "application/json")})
    with db.tx() as conn:
        item = next(a for a in addons.list_for(conn, vid) if a["addon_id"] == pkg["id"])
    client.post(f"/v/{vid}/plugins/{item['id']}/active", data={"active": "1"})
    return item["id"]


PLUGIN = {**DISPLAY_PKG, "id": "plug-pages", "kind": "plugin", "name": "Plugin pages"}


def test_a_plugin_page_is_listed_like_an_integration_page(client):
    vid, _slug = _car(client)
    _install_plugin(client, vid, PLUGIN)
    with db.tx() as conn:
        found = next(m for m in pagemods.active_modules(conn, vid) if m["addon_id"] == "plug-pages")
    assert found["kind"] == "plugin" and found["pages"][0]["kind"] == "display"
    assert found["import"] == [] and found["emergency"] == {}  # what only an integration has stays with it


def test_a_plugin_display_page_is_drawn_with_the_same_rings_and_bars(client):
    vid, slug = _car(client)
    _install_plugin(client, vid, PLUGIN)
    _signal(vid, "perf.soot", "40")
    _signal(vid, "perf.soot_max", "50")
    html = client.get(f"/v/{slug}/pages/plug-pages").text
    assert 'data-dsp="soot"' in html and "dsp dsp-k-ring soon" in html


def test_a_plugin_without_pages_adds_nothing(client):
    vid, _slug = _car(client)
    _install_plugin(client, vid, {"id": "no-pages", "kind": "plugin", "name": "No pages", "version": "1"})
    with db.tx() as conn:
        assert all(m["addon_id"] != "no-pages" for m in pagemods.active_modules(conn, vid))
