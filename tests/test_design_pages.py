"""The design pages (``tools/design_pages.py``) are ONE made-up package with every kind of page - drawn for a plugin and for an integration alike."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import design_pages  # noqa: E402

from carassistant import addons, db  # noqa: E402
from test_pagemods import _car  # noqa: E402

KINDS = {"list", "table", "display", "chart", "text"}


def _kind(page: dict) -> str:
    return page.get("kind") or "list"


@pytest.mark.parametrize("kind", ["plugin", "integration"])
def test_nothing_is_lost_when_the_package_is_read(kind):
    wanted = design_pages.manifest(kind)
    package = addons.parse_package(json.dumps(wanted).encode())
    assert [p["id"] for p in package["pages"]] == [p["id"] for p in wanted["pages"]]
    assert {_kind(p) for p in package["pages"]} == KINDS  # every kind of page the app draws is in it
    assert len(package["pages"][0]["fields"]) == len(design_pages.ENTRY_FIELDS)
    assert [next(iter(b)) for b in package["pages"][4]["blocks"]] == ["h", "p", "list", "link", "button"]


@pytest.mark.parametrize("kind", ["plugin", "integration"])
def test_every_page_is_drawn(client, kind):
    vid, slug = _car(client)
    pkg = design_pages.manifest(kind)
    client.post(f"/v/{vid}/{kind}s/upload", files={"package": ("plugin.json", json.dumps(pkg), "application/json")})
    with db.tx() as conn:
        item = next(a for a in addons.list_for(conn, vid) if a["addon_id"] == "design-pages")
    client.post(f"/v/{vid}/{kind}s/{item['id']}/active", data={"active": "1"})
    for page in pkg["pages"]:
        r = client.get(f"/v/{slug}/pages/design-pages/{page['id']}")
        assert r.status_code == 200, (kind, page["id"])
    assert (
        "Open the manual" in client.get(f"/v/{slug}/pages/design-pages/manual").text
        or "Anleitung" in client.get(f"/v/{slug}/pages/design-pages/manual").text
    )
