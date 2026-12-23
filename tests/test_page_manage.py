"""``manage`` of a page of a package: buttons to the settings of a plugin of the car."""

from __future__ import annotations

import html
import json
import re

from carassistant import addons, db, icons, sources
from test_pagemods import _car


def _pages() -> list[dict]:
    return [
        {
            "id": "values",
            "kind": "display",
            "title": "Values",
            "items": [{"id": "s", "data": "speed_kmh"}],
            "manage": [
                {"plugin": "demo-plug", "tab": "one", "label": "Manage one", "l10n": {"de": {"label": "Eins verwalten"}}},
                {"plugin": "not-there", "label": "Nothing"},
                {"plugin": "../evil", "label": "Nothing"},
                {"plugin": "demo-plug", "tab": "bad tab", "label": "Manage two"},
                {"plugin": "demo-plug", "label": "Too many"},
                {"plugin": "demo-plug", "label": "Far too many"},
            ],
        }
    ]


def test_the_links_of_a_page_are_cleaned():
    (page,) = addons.clean_pages(_pages())
    assert [(m["plugin"], m["tab"], m["label"]) for m in page["manage"]] == [
        ("demo-plug", "one", "Manage one"),
        ("not-there", "", "Nothing"),
        ("demo-plug", "", "Manage two"),
    ]


def test_a_package_of_the_standard_source_keeps_the_help_before_the_buttons(client):
    vid, slug = _car(client)
    manifest = {"id": "demo-pages", "name": "Demo pages", "kind": "integration", "pages": addons.clean_pages(_pages())}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources WHERE url = ?", (sources.DEFAULT_URL,)).fetchone()["id"]
        for aid, kind, m in (("demo-pages", "integration", manifest), ("demo-plug", "plugin", {"id": "demo-plug", "name": "Demo"})):
            conn.execute(
                "INSERT INTO vehicle_addons(vehicle_id, addon_id, kind, manifest, active, status, created_at, source_id) VALUES(?,?,?,?,1,'ready',?,?)",
                (vid, aid, kind, json.dumps({"settings": [], **m}), "2026-01-01T00:00:00Z", source),
            )
    client.keep_package_names = True
    head = client.get(f"/v/{slug}/pages/demo-pages/values").text.split('class="page-head"', 1)[1].split('class="notice-slot"', 1)[0]
    assert head.index("help-btn") < head.index("Manage one")


def test_the_page_shows_a_button_only_for_an_installed_plugin(client):
    vid, slug = _car(client)
    manifest = {"id": "demo-pages", "name": "Demo pages", "kind": "integration", "pages": addons.clean_pages(_pages())}
    with db.tx() as conn:
        tabs = [{"type": "tab", "id": "one", "label": "One", "icon": "car-wrench"}]
        for aid, kind, m in (
            ("demo-pages", "integration", manifest),
            ("demo-plug", "plugin", {"id": "demo-plug", "name": "Demo", "settings": tabs}),
        ):
            conn.execute(
                "INSERT INTO vehicle_addons(vehicle_id, addon_id, kind, manifest, active, status, created_at) VALUES(?,?,?,?,1,'ready',?)",
                (vid, aid, kind, json.dumps({"settings": [], **m}), "2026-01-01T00:00:00Z"),
            )
    client.keep_package_names = True  # (the addresses as the page writes them)
    page = client.get(f"/v/{slug}/pages/demo-pages/values")
    assert page.status_code == 200
    assert f'href="/v/{slug}/plugins/demo-plug/settings#tab-one"' in page.text
    assert "Manage one" in page.text and "Manage two" in page.text
    assert "Nothing" not in page.text and "Too many" not in page.text
    head = page.text.split('class="page-head"', 1)[1].split('class="notice-slot"', 1)[0]  # at the top right, in the header of the page
    one, two = (
        re.search(rf'<a class="button manage" [^>]*aria-label="{name}">(.*?)</a>', head, flags=re.S)
        for name in ("Manage one", "Manage two")
    )
    assert one and two and "help-btn" not in head  # an own integration (not from the standard source) has no (?)
    assert icons.ICONS["car-wrench"] in one.group(1) and icons.ICONS["settings"] in two.group(1)


def test_a_button_has_one_target_and_the_package_chooses_it():
    (page,) = addons.clean_pages(
        [
            {
                **_pages()[0],
                "manage": [
                    {"label": "Trips", "app": "/trips", "icon": "map-marker"},
                    {"label": "Docs", "url": "https://example.com/help?x=1#y"},
                    {"label": "Two", "app": "trips", "url": "https://example.com"},
                    {"label": "None"},
                    {"label": "Script", "url": "javascript:alert(1)"},
                    {"label": "Log-in", "url": "https://user:pw@example.com"},
                    {"label": "Up", "app": "../settings"},
                    {"label": "Away", "app": "//example.com"},
                    {"label": "Box", "url": "http://dongle.example.com:8080/", "icon": "No Such Name"},
                    {"label": "Too many", "app": "map"},
                ],
            }
        ]
    )
    assert page["manage"] == [
        {"app": "trips", "label": "Trips", "icon": "map-marker"},
        {"url": "https://example.com/help?x=1#y", "label": "Docs"},
        {"url": "http://dongle.example.com:8080/", "label": "Box"},
    ]


def test_app_and_web_buttons_show_without_a_plugin(client):
    vid, slug = _car(client)
    pages = _pages()
    pages[0]["manage"] = [
        {"label": "To the trips", "app": "trips"},
        {"label": "Read more", "url": "https://example.com/help", "icon": "no-such-icon"},
    ]
    manifest = {"id": "demo-pages", "name": "Demo pages", "kind": "integration", "pages": addons.clean_pages(pages)}
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_addons(vehicle_id, addon_id, kind, manifest, active, status, created_at) VALUES(?,'demo-pages','integration',?,1,'ready',?)",
            (vid, json.dumps({"settings": [], **manifest}), "2026-01-01T00:00:00Z"),
        )
    client.keep_package_names = True
    head = client.get(f"/v/{slug}/pages/demo-pages/values").text.split('class="page-head"', 1)[1].split('class="notice-slot"', 1)[0]
    inside = re.search(rf'<a class="button manage" href="/v/{slug}/trips" title="To the trips"[^>]*>(.*?)</a>', head, flags=re.S)
    assert inside and icons.ICONS["arrow-right"] in inside.group(1)
    web = re.search(
        r'<a class="button manage" href="https://example.com/help" target="_blank" rel="noopener noreferrer"[^>]*>(.*?)</a>',
        head,
        flags=re.S,
    )
    assert web and icons.ICONS["open-in-new"] in web.group(1)  # (an unknown icon name keeps the usual one)


def test_a_plugin_that_is_missing_has_no_button_and_an_outside_address_is_not_rewritten(client):
    vid, slug = _car(client)
    pages = _pages()
    pages[0]["manage"] = [{"label": "Manage one", "plugin": "demo-plug"}, {"label": "Outside", "url": "https://example.com/v/x/plugins/1"}]
    manifest = {"id": "demo-pages", "name": "Demo pages", "kind": "integration", "pages": addons.clean_pages(pages)}
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_addons(vehicle_id, addon_id, kind, manifest, active, status, created_at) VALUES(?,'demo-pages','integration',?,1,'ready',?)",
            (vid, json.dumps({"settings": [], **manifest}), "2026-01-01T00:00:00Z"),
        )
        conn.execute(  # (restored from a backup without its package)
            "INSERT INTO vehicle_addons(vehicle_id, addon_id, kind, manifest, active, status, created_at) VALUES(?,'demo-plug','plugin',?,0,'missing',?)",
            (vid, json.dumps({"id": "demo-plug", "name": "Demo", "settings": []}), "2026-01-01T00:00:00Z"),
        )
    client.keep_package_names = True
    head = client.get(f"/v/{slug}/pages/demo-pages/values").text.split('class="page-head"', 1)[1].split('class="notice-slot"', 1)[0]
    assert "Manage one" not in head
    address = re.search(r'<a class="button manage" href="([^"]+)"[^>]*title="Outside"', head).group(1)
    assert html.unescape(address) == "https://example.com/v/x/plugins/1"
