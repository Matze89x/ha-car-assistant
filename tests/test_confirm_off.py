"""A switch of a package may ask before it goes OFF (``confirm_off``): in the manifest, in its translation and on the settings page."""

import json

from carassistant import addons, db
from test_pagemods import _car

PKG = {
    "id": "ask-off",
    "kind": "plugin",
    "name": "Ask off",
    "version": "1",
    "settings": [
        {
            "key": "history",
            "label": "Write history",
            "type": "bool",
            "default": True,
            "confirm_off": "Stop writing the history?",
            "l10n": {"de": {"confirm_off": "Den Verlauf nicht mehr schreiben?"}},
        },
        {"key": "other", "label": "Other", "type": "bool"},
        {"key": "text", "label": "Text", "type": "text", "confirm_off": "ignored"},
    ],
}


def test_only_a_switch_keeps_the_question():
    fields = {f["key"]: f for f in addons.parse_package(json.dumps(PKG).encode())["settings"]}
    assert fields["history"]["confirm_off"] == "Stop writing the history?"
    assert fields["history"]["l10n"]["de"]["confirm_off"].startswith("Den Verlauf")
    assert "confirm_off" not in fields["other"] and "confirm_off" not in fields["text"]


def test_the_settings_page_puts_the_question_on_the_switch(client):
    vid, slug = _car(client)
    client.post(f"/v/{vid}/plugins/upload", files={"package": ("plugin.json", json.dumps(PKG), "application/json")})
    with db.tx() as conn:
        item = next(a for a in addons.list_for(conn, vid) if a["addon_id"] == "ask-off")
    client.post(f"/v/{vid}/plugins/{item['id']}/active", data={"active": "1"})
    html = client.get(f"/v/{slug}/plugins/ask-off/settings").text
    assert html.count("data-confirm-off=") == 1
    assert "Stop writing the history?" in html or "Den Verlauf nicht mehr schreiben?" in html
