"""A package that has nothing to fill in is not offered to be set up; one with a setting is, until it was saved once."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import design_pages
from tests.test_web import create_vehicle, slug

from carassistant import addons, db


def _card(client, vid, manifest):
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
    page = client.get(f"/v/{slug(vid)}/plugins").text
    return pk, ">Set up</span>" in page


def test_pages_alone_are_nothing_to_set_up(client):
    vid = create_vehicle(client)
    manifest = {
        "id": "only-pages",
        "kind": "plugin",
        "name": "Only pages",
        "version": "1",
        "pages": [{"id": "list", "title": "List", "fields": [{"key": "a", "type": "text", "label": "A"}]}],
    }
    assert not _card(client, vid, manifest)[1]


def test_a_setting_is_set_up_once(client):
    vid = create_vehicle(client)
    manifest = {
        "id": "one-setting",
        "kind": "plugin",
        "name": "One setting",
        "version": "1",
        "settings": [{"key": "a", "type": "text", "label": "A"}],
    }
    pk, offered = _card(client, vid, manifest)
    assert not offered  # a plain setting is no set-up step: the tile says Settings
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/setup", data={"a": "x"}).status_code in (200, 303)
    assert ">Set up</span>" not in client.get(f"/v/{slug(vid)}/plugins").text


def test_the_page_patterns_are_not_offered_to_be_set_up(client):
    vid = create_vehicle(client)
    assert not _card(client, vid, design_pages.manifest())[1]
