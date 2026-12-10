"""The design means of a plugin's settings page (docs/plugin-design.md): a tab in two columns, a group that folds, a hint that folds, an icon at a section.
All of them are optional - a package that asks for none looks as before."""

import json

from tests.test_addons import MANIFEST, upload
from tests.test_web import create_vehicle, slug

from carassistant import addons, db

DESIGN = {
    **MANIFEST,
    "id": "design-demo",
    "settings": [
        {"type": "tab", "id": "main", "label": "Main", "columns": 2},
        {"key": "a", "type": "text", "label": "A", "help": "Short.", "help_fold": True},
        {"type": "section", "label": "Alerts", "icon": "settings"},
        {"type": "group", "label": "Expert", "open": True, "help": "Few words."},
        {"key": "b", "type": "text", "label": "B", "wide": True},
        {"type": "group", "label": "More"},
        {"key": "c", "type": "bool", "label": "C"},
        {
            "key": "m",
            "type": "select",
            "label": "Mode",
            "style": "segmented",
            "options": [{"value": "n", "label": "Normal"}, {"value": "d", "label": "Debug"}],
        },
        {
            "key": "s",
            "type": "multiselect",
            "label": "Services",
            "style": "chips",
            "options": [{"value": "x", "label": "X"}, {"value": "y", "label": "Y"}],
        },
        {"key": "addr", "type": "value", "label": "Address", "copy": True},
        {"type": "tab", "id": "other", "label": "Other"},
        {"key": "d", "type": "bool", "label": "D"},
    ],
}


def test_the_new_keys_are_kept_and_the_old_manifest_is_untouched():
    kept = addons.clean_setting_fields(DESIGN["settings"])
    by_key = {f["key"]: f for f in kept}
    assert by_key["a"]["help_fold"] is True and by_key["b"]["wide"] is True
    assert [f["type"] for f in kept if f["type"] == "group"] == ["group", "group"]
    assert next(f for f in kept if f["label"] == "Expert")["open"] is True
    assert "open" not in next(f for f in kept if f["label"] == "More")
    assert [(t["id"], t["columns"]) for t in addons.settings_tabs(kept)] == [("main", 2), ("other", 1)]
    plain = addons.clean_setting_fields(MANIFEST["settings"])
    assert all(k not in f for f in plain for k in ("help_fold", "wide", "open", "icon"))


def test_the_page_draws_them(client):
    vid = create_vehicle(client)
    upload(client, vid, json.dumps(DESIGN).encode())
    with db.tx() as conn:
        pk = addons.list_for(conn, vid)[0]["id"]
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert 'class="set-panel set-cols"' in page and 'class="set-panel"' in page  # the first tab in two columns, the other in one
    assert '<details class="set-fold wide" open' in page and page.count('class="set-fold wide"') + page.count('class="set-fold wide" ') >= 1
    assert page.count("</details>") >= page.count("<details")  # every fold is closed
    assert '<details class="addon-hfold"><summary aria-label="Show the hint">' in page  # the folded hint
    assert 'class="set-sec wide"' in page
    assert '<div class="seg-set">' in page and 'type="radio" name="m"' in page  # a segmented choice: radios in one row
    assert '<div class="chips-set">' in page and 'name="s__x"' in page  # chips: the same field names as the switch rows


def test_an_empty_list_shows_one_row_and_a_blank_row_is_not_saved(client):
    vid = create_vehicle(client)
    manifest = {**MANIFEST, "id": "list-demo", "settings": [{"key": "own", "type": "list", "label": "Own"}]}
    upload(client, vid, json.dumps(manifest).encode())
    with db.tx() as conn:
        pk = addons.list_for(conn, vid)[0]["id"]
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert (
        page.split("<template data-lf-row>")[0].count('class="lf-row"') == 1 and 'data-n="1"' in page
    )  # the first row is there, ready for typing
    client.post(f"/v/{slug(vid)}/integrations/{pk}/setup", data={"own__0": "", "own__0b": ""})
    with db.tx() as conn:
        row = conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
    assert not json.loads(row[0] or "{}").get("own")


def test_a_value_without_copy_has_no_copy_button(client):
    vid = create_vehicle(client)
    manifest = {
        **MANIFEST,
        "id": "copy-demo",
        "settings": [{"key": "a", "type": "value", "label": "A"}, {"key": "b", "type": "value", "label": "B", "copy": True}],
    }
    upload(client, vid, json.dumps(manifest).encode())
    with db.tx() as conn:
        pk = addons.list_for(conn, vid)[0]["id"]
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps({"a": "one", "b": "two"}), pk))
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert page.count("av-copy") == 1 and 'data-copy="two"' in page


def test_a_tab_may_carry_an_info_tile_that_is_not_counted_as_a_field(client):
    vid = create_vehicle(client)
    manifest = {
        **MANIFEST,
        "id": "intro-demo",
        "settings": [
            {"type": "tab", "id": "a", "label": "A", "help": "What to do here.", "l10n": {"de": {"help": "Was hier zu tun ist."}}},
            {"key": "x", "type": "text", "label": "X"},
            {"type": "tab", "id": "b", "label": "B"},
            {"key": "y", "type": "text", "label": "Y"},
        ],
    }
    upload(client, vid, json.dumps(manifest).encode())
    with db.tx() as conn:
        pk = addons.list_for(conn, vid)[0]["id"]
    page = client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    assert page.count('class="notice info"') == 1 and "What to do here." in page and 'data-tabfor="a"' in page


def test_the_two_cell_names_of_a_list_can_be_translated(client, monkeypatch):
    vid = create_vehicle(client)
    manifest = {
        **MANIFEST,
        "id": "listl10n",
        "settings": [
            {
                "key": "src",
                "type": "list",
                "label": "Sources",
                "name_label": "Name",
                "value_label": "Address",
                "l10n": {"de": {"name_label": "Bezeichnung", "value_label": "Adresse"}},
            }
        ],
    }
    upload(client, vid, json.dumps(manifest).encode())
    with db.tx() as conn:
        pk = addons.list_for(conn, vid)[0]["id"]
    assert 'placeholder="Name"' in client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
    from carassistant import config

    monkeypatch.setattr(config, "language", lambda: "de")
    assert 'placeholder="Bezeichnung"' in client.get(f"/v/{slug(vid)}/integrations/{pk}/settings").text
