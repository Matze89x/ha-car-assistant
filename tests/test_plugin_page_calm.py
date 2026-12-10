"""The settings page of a plugin, made calm (templates/addon_settings.html, _addon_fields.html, _addon_files.html): ONE window for the token, ONE line of information
in the log card, the files for the car in three lines (title with its marks, the facts, the button), and the status lines (``value`` settings) in one list with their
help folded away. The words about it are in docs/plugins.md ("The tab General")."""

import json
import re

from tests.test_addons import MANIFEST, upload
from tests.test_assets import _install as _install_assets
from tests.test_plugin_conditions import _install as _install_full
from tests.test_plugin_tokenless import _tokenless
from tests.test_web import create_vehicle, slug

from carassistant import addons, assets, connectors, db

TOKEN = re.compile(r"ca_[A-Za-z0-9_-]{20,}")


def _card(page: str, name: str) -> str:
    start = page.index(f'class="card {name}"')
    return page[start : page.index("</section>", start)]


def _configured(client):
    """A plugin that went through its set-up: it has a token, which the app keeps (encrypted) and an administrator can read."""
    vid = create_vehicle(client)
    upload(client, vid, json.dumps(MANIFEST).encode())
    with db.tx() as conn:
        pk = addons.list_for(conn, vid)[0]["id"]
    made = client.post(f"/v/{slug(vid)}/integrations/{pk}/setup", data={"note": "x"})
    return vid, pk, TOKEN.search(made.text).group(0)


def test_one_window_holds_the_token_and_the_new_one(client):
    vid, pk, token = _configured(client)
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert page.count('class="card addon-token tok-win"') == 1  # ONE window, not two cards
    window = _card(page, "addon-token tok-win")
    assert re.search(r"<h2>.*?Token</h2>", window, re.S)
    assert f'value="{token}"' in window and "data-copy" in window  # the token, with Copy
    assert f"/integrations/{pk}/token" in window and "New token" in window and "data-confirm=" in window  # the new one asks first
    assert window.index("data-copy") < window.index("New token")  # side by side: the token first, the new one after it
    assert window.count('class="hint"') == 1 and "A new token replaces the old one" in window  # ONE line of information
    for old in ("Token of this plugin", "Connection token", "in step 2 of the set-up"):  # the two old cards and their long texts are gone
        assert old not in page


def test_the_window_says_only_the_fingerprint_when_the_token_is_not_kept(client):
    vid, pk, token = _configured(client)
    with db.tx() as conn:
        conn.execute("UPDATE api_tokens SET token_enc = NULL")
    window = _card(client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text, "addon-token tok-win")
    assert token not in window and 'class="tok-fp"' in window and "••••" in window  # nothing to copy, the new one is still there
    assert "New token" in window and "data-copy" not in window


def test_the_log_card_has_one_line_of_information_and_it_follows_the_switch(client):
    vid, pk, _token = _configured(client)
    url = f"/v/{slug(vid)}/integrations/{pk}/settings"
    card = _card(client.get(url).text, "addon-log-set")
    assert card.count('class="hint') == 1 and "Switch it on when something does not work" in card
    assert "Switches off by itself" not in card and "als-left" not in card
    with db.tx() as conn:
        connectors.set_plugin_debug(conn, vid, MANIFEST["id"], True, 3)
    card = _card(client.get(url).text, "addon-log-set")
    assert (
        card.count('class="hint') == 1 and "Switches off by itself on" in card and "als-left" in card
    )  # the end instead of the explanation
    assert "Switch it on when something does not work" not in card


def _files_card(page: str) -> str:
    return page.split("Files for the car")[1].split("</section>")[0]


def test_a_file_for_the_car_is_three_lines_and_the_button_says_what_it_does(client, monkeypatch):
    vid, pk = _install_full(client, monkeypatch)
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({"account": "max", "car": "1.2"}), pk))
    url = f"/v/{slug(vid)}/integrations/{pk}/settings"
    card = _files_card(client.get(url).text)
    assert card.count('class="ifc-row cp"') == 1 and card.count('class="fv"') == 1  # the title, ONE line of facts, the button
    head = card.split('class="ifc-head"')[1].split("</div>")[0]
    assert "Update for the car" in head and re.search(r'class="ifc-st">.*?Update ready', head, re.S)  # the mark stands with the title
    facts = card.split('class="fv"')[1].split("</div>")[0]
    assert "install.zip" in facts and "built when you download it" in facts  # the name, and a bundle has no size yet
    assert "Ready <b>1.4</b>" in facts and "On the car <b>1.2</b>" in facts and "Last downloaded" not in facts  # nothing handed out yet
    assert "<span>Download</span>" in card and "Download again" not in card  # the first time: the plain word
    assert "sha256" not in card and card.count("<small") <= 1  # no line of checksum on this page
    assert card.count('class="hint"') == 1 and "What the plugin offers for the car." in card  # one short hint
    with db.tx() as conn:  # handed out once
        assets.record_delivery(conn, addons.get(conn, vid, pk), "install.zip")
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({"account": "max", "car": "1.4"}), pk))
    card = _files_card(client.get(url).text)
    assert card.count('class="fv"') == 1  # still ONE line: the last download joins the facts
    facts = card.split('class="fv"')[1].split("</div>")[0]
    assert "Last downloaded" in facts and "Ready <b>1.4</b>" in facts
    assert "<span>Download again</span>" in card and "Up to date" in card.split('class="ifc-st">')[1].split("</div>")[0]


def test_the_settings_changed_mark_stands_with_the_title_not_on_a_line_of_its_own(client, monkeypatch):
    vid, item = _install_assets(client, monkeypatch, _tokenless())
    base = f"/v/{vid}/integrations/{item['id']}"
    client.post(f"{base}/service/approve")
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET status = 'configured' WHERE id = ?", (item["id"],))
        assets.record_delivery(conn, addons.get(conn, vid, item["id"]), "install.zip")  # handed out once ...
        conn.execute(
            "UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({"mode": "sport"}), item["id"])
        )  # ... and the settings changed since
    card = _files_card(client.get(f"{base}/settings").text)
    row = next(r for r in card.split('<div class="ifc-row cp">')[1:] if "<b>Install</b>" in r)  # (the package also brings a file)
    head = row.split('class="ifc-head"')[1].split("</div>")[0]
    assert "Settings changed since - download again" in head and card.count("Settings changed since") == 1  # with the title
    facts = row.split('class="fv"')[1].split("</div>")[0]
    assert "Last downloaded" in facts and "Settings changed" not in facts


STATUS = {
    **MANIFEST,
    "id": "status-demo",
    "settings": [
        {"key": "account", "type": "value", "label": "Account", "help": "Who is logged in at the provider."},
        {"key": "seen", "type": "value", "label": "Last message"},
        {"type": "section", "label": "More"},
        {"key": "fw", "type": "value", "label": "Version", "help": "The version on the car.", "show_if": {"key": "mode", "equals": "on"}},
        {
            "key": "mode",
            "type": "select",
            "label": "Mode",
            "options": [{"value": "on", "label": "On"}, {"value": "off", "label": "Off"}],
            "help": "How it runs.",
        },
    ],
}


def test_status_lines_stand_in_one_list_and_their_help_is_folded(client):
    vid = create_vehicle(client)
    upload(client, vid, json.dumps(STATUS).encode())
    with db.tx() as conn:
        pk = addons.list_for(conn, vid)[0]["id"]
        conn.execute(
            "UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({"account": "max", "seen": "today", "mode": "on"}), pk)
        )
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert page.count('class="av-list"') == 2  # the heading ends the first run of lines, the second starts after it
    first = page.split('class="av-list"')[1]
    assert "Account" in first.split("Last message")[0] and first.index("Last message") < first.index("More")
    # a line with help: a fold - the whole line is the summary, the help is small text without a symbol
    folded = re.search(r'<details class="addon-field addon-value av-fold"[^>]*>(.*?)</details>', page, re.S).group(1)
    assert '<summary class="av-row">' in folded and "Account" in folded and "max" in folded
    assert '<p class="addon-help">Who is logged in at the provider.</p>' in folded
    assert 'class="hint addon-help"' not in page.split("Who is logged in")[0].split("<details")[-1]  # no info symbol on a line
    # a line without help is a plain row, nothing to fold
    plain = re.search(r'<div class="addon-field addon-value"[^>]*><div class="av-row">(.*?)</div></div>', page, re.S).group(1)
    assert "Last message" in plain and "today" in plain and "<details" not in plain
    # its condition stays on the element the page script hides (the fold itself)
    tag = re.search(
        r'<details class="addon-field addon-value av-fold" ([^>]*)><summary class="av-row"><span class="av-l">Version', page
    ).group(1)
    assert 'data-showif-key="mode"' in tag and 'data-showif-eq="on"' in tag
    # the help of a setting that is not a status line is as it was
    assert '<p class="addon-help addon-fhelp">How it runs.</p>' in page  # small muted text, no info symbol on a field
