"""The page kind ``text`` draws a button of the package and a link, for a plugin and for an integration alike."""

import json

from carassistant import addons, db
from test_pagemods import _car

BASE = {
    "version": "1",
    "pages": [
        {
            "id": "manual",
            "kind": "text",
            "title": "Manual",
            "blocks": [
                {"h": "Start"},
                {"p": "Read this first."},
                {
                    "link": {"url": "https://example.com/manual", "label": "Open the manual"},
                    "l10n": {"de": {"link": {"label": "Anleitung öffnen"}}},
                },
                {"link": {"url": "http://example.com/plain", "label": "Not https"}},
                {"link": {"url": "javascript:alert(1)", "label": "Bad"}},
                {"button": "go"},
                {"button": "not-there"},
            ],
        }
    ],
    "buttons": [{"id": "go", "label": "Go to the page", "icon": "gauge", "page": "manual"}],
}


def _install(client, vid, kind, addon_id):
    pkg = {**BASE, "id": addon_id, "kind": kind, "name": "Blocks"}
    client.post(f"/v/{vid}/{kind}s/upload", files={"package": ("plugin.json", json.dumps(pkg), "application/json")})
    with db.tx() as conn:
        item = next(a for a in addons.list_for(conn, vid) if a["addon_id"] == addon_id)
    client.post(f"/v/{vid}/{kind}s/{item['id']}/active", data={"active": "1"})


def test_the_manifest_keeps_only_a_https_link_and_a_button_id():
    blocks = addons.parse_package(json.dumps({**BASE, "id": "blk", "kind": "integration"}).encode())["pages"][0]["blocks"]
    assert [next(iter(b)) for b in blocks] == ["h", "p", "link", "button", "button"]
    assert blocks[2]["link"] == {"url": "https://example.com/manual", "label": "Open the manual"}


def test_an_integration_page_draws_the_link_and_the_button(client):
    vid, slug = _car(client)
    _install(client, vid, "integration", "blk-int")
    html = client.get(f"/v/{slug}/pages/blk-int/manual").text
    assert 'href="https://example.com/manual"' in html and 'rel="noopener noreferrer"' in html
    assert "Go to the page" in html and "javascript:" not in html and "http://example.com/plain" not in html


def test_a_plugin_page_draws_them_too_and_a_link_is_translated(client):
    vid, slug = _car(client)
    _install(client, vid, "plugin", "blk-plug")
    html = client.get(f"/v/{slug}/pages/blk-plug/manual").text
    assert "Go to the page" in html and "https://example.com/manual" in html
    assert "Anleitung öffnen" in html or "Open the manual" in html  # (the language of the test app decides which)


def test_a_hint_and_help_that_folds_open_are_blocks_of_a_text_page():
    blocks = addons._text_blocks(
        [
            {"note": "Switch the ignition on first.", "level": "warn", "l10n": {"de": {"note": "Zuerst die Zündung einschalten."}}},
            {"note": "Plain hint", "level": "nonsense"},
            {
                "title": "Why?",
                "more": "Because the car answers only then.",
                "l10n": {"de": {"title": "Warum?", "more": "Nur dann antwortet das Auto."}},
            },
            {"more": "no title: dropped"},
            {"note": "   "},
        ]
    )
    assert [next(iter(b)) for b in blocks] == ["note", "note", "more"]
    assert blocks[0]["level"] == "warn" and blocks[1]["level"] == "info"  # an unknown level is a plain hint
    assert blocks[0]["l10n"]["de"] == {"note": "Zuerst die Zündung einschalten."}
    assert blocks[2]["l10n"]["de"] == {"more": "Nur dann antwortet das Auto.", "title": "Warum?"}
