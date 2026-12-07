"""The oldest Car Assistant a package needs (``min_app``, docs/sources.md): an update is not shown and a package is not installed while this installation is
older, and the numbers are compared as numbers (the Developer add-on, 0.7.22.3, is newer than 0.7.22)."""

import json
import sys
from pathlib import Path

import pytest

from carassistant import addons, config, db, sources

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import check_source  # noqa: E402


def _files(version="1.9", min_app=""):
    entry = {"id": "demo-one", "name": "Demo One", "description": "First", "version": version, **({"min_app": min_app} if min_app else {})}
    return {
        "integrations/index.json": json.dumps({"packages": []}),
        "plugins/index.json": json.dumps({"packages": [entry]}),
        "plugins/demo-one/plugin.json": json.dumps(
            {"id": "demo-one", "name": "Demo One", "version": version, "description": "First", **({"min_app": min_app} if min_app else {})}
        ),
    }


@pytest.fixture()
def source(monkeypatch):
    state = {"files": _files()}

    def fake_http(url, headers, check_host, limit=0):
        for path, text in state["files"].items():
            if url.endswith("/" + path):
                return text.encode()
        raise sources.SourceError("err.src_missing")

    monkeypatch.setattr(sources, "_http", fake_http)
    return state


def _car(client):
    client.post("/vehicles", data={"fuel2_type": "", "name": "Min Car", "fuel_type": "petrol"})
    with db.tx() as conn:
        row = conn.execute("SELECT id, slug FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()
        sid = conn.execute("SELECT id FROM sources WHERE is_default = 1").fetchone()[0]
    return row["id"], row["slug"], sid


def _app(monkeypatch, number):
    monkeypatch.setattr(config, "app_version", lambda: number)


def test_the_numbers_are_compared_as_numbers(monkeypatch):
    _app(monkeypatch, "0.7.22.3")  # the Developer add-on counts further than its release
    assert sources.app_ok("") and sources.app_ok("0.7.22") and sources.app_ok("0.7.9") and sources.app_ok("0.7")
    assert not sources.app_ok("0.7.23") and not sources.app_ok("0.8") and not sources.app_ok("1.0")
    _app(monkeypatch, "0.7.21")
    assert not sources.app_ok("0.7.22") and sources.app_ok("0.7.21") and sources.app_ok("0.7.3")


def test_only_a_version_number_counts_as_a_minimum():
    assert [addons.clean_min_app(x) for x in ("0.7.22", " 1.2 ", "0.7.22.4", "later", "", "1", 7, None, "0.7.22-beta", "1.2.3.4.5")] == [
        "0.7.22",
        "1.2",
        "0.7.22.4",
        "",
        "",
        "",
        "",
        "",
        "",
        "",
    ]
    manifest = addons.parse_package(
        json.dumps({"id": "x-one", "kind": "plugin", "name": "X", "version": "1", "min_app": "0.7.22"}).encode()
    )
    assert manifest["min_app"] == "0.7.22"
    assert "min_app" not in addons.parse_package(
        json.dumps({"id": "x-one", "kind": "plugin", "name": "X", "version": "1", "min_app": "soon"}).encode()
    )


def test_an_update_for_a_newer_app_is_not_shown_until_the_app_is_new_enough(client, source, monkeypatch):
    vid, _slug, sid = _car(client)
    _app(monkeypatch, "0.7.21")
    client.post(f"/sources/{sid}/refresh", data={"kind": "plugin"})
    client.post(f"/v/{vid}/packages/{sid}/plugin/demo-one/install")
    source["files"] = _files("2.0", min_app="0.7.22")
    client.post(f"/sources/{sid}/refresh", data={"kind": "plugin"})
    with db.tx() as conn:
        item = addons.list_for(conn, vid)[0]
        assert not item["has_update"] and item["latest"] == "" and sources.updates_for(conn, vid, "plugin") == 0
    assert client.post(f"/v/{vid}/integrations/{item['id']}/update").status_code in (
        303,
        302,
    )  # a call by hand changes nothing: the manifest asks too
    with db.tx() as conn:
        assert addons.list_for(conn, vid)[0]["m"]["version"] == "1.9"
    _app(monkeypatch, "0.7.22")  # the release came: the same list now offers the update
    with db.tx() as conn:
        item = addons.list_for(conn, vid)[0]
        assert item["has_update"] and item["latest"] == "2.0" and sources.updates_for(conn, vid, "plugin") == 1
    client.post(f"/v/{vid}/integrations/{item['id']}/update")
    with db.tx() as conn:
        assert addons.list_for(conn, vid)[0]["m"]["version"] == "2.0"


def test_a_package_for_a_newer_app_is_marked_and_not_installed(client, source, monkeypatch):
    vid, slug, sid = _car(client)
    source["files"] = _files("1.0", min_app="0.7.22")
    _app(monkeypatch, "0.7.21")
    client.post(f"/sources/{sid}/refresh", data={"kind": "plugin"})
    tile = client.get(f"/v/{slug}/plugins/add").text
    assert (
        'aria-disabled="true" title="Needs Car Assistant 0.7.22 or newer."' in tile
    )  # no message on the tile: the button says it on hover
    assert f'href="/v/{slug}/packages/{sid}/plugin/demo-one"' not in tile  # and nothing to open
    assert '<span class="pk-d"><svg' not in tile.split("Demo One")[1].split("</div>")[0]
    detail = client.get(f"/v/{slug}/packages/{sid}/plugin/demo-one").text
    assert (
        'aria-disabled="true" title="Needs Car Assistant 0.7.22 or newer."' in detail
        and f"/packages/{sid}/plugin/demo-one/install" not in detail
    )
    answer = client.post(f"/v/{vid}/packages/{sid}/plugin/demo-one/install")  # (by hand: the server refuses as well)
    assert "addon.err_min_app" in answer.headers["location"] or "newer" in answer.headers["location"]
    with db.tx() as conn:
        assert addons.list_for(conn, vid) == []
    _app(monkeypatch, "0.7.22.1")
    assert "Needs Car Assistant" not in client.get(f"/v/{slug}/plugins/add").text
    assert f'href="/v/{slug}/packages/{sid}/plugin/demo-one"' in client.get(f"/v/{slug}/plugins/add").text
    client.post(f"/v/{vid}/packages/{sid}/plugin/demo-one/install")
    with db.tx() as conn:
        assert [a["addon_id"] for a in addons.list_for(conn, vid)] == ["demo-one"]


def test_the_check_of_a_source_wants_the_same_minimum_in_the_index_and_in_the_package(tmp_path):
    manifest = {
        "id": "my-plugin",
        "kind": "plugin",
        "name": "My plugin",
        "version": "1",
        "description": "Hi.",
        "icon": "plug",
        "min_app": "0.7.22",
    }
    (tmp_path / "plugins" / "my-plugin").mkdir(parents=True)
    (tmp_path / "plugins" / "my-plugin" / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    (tmp_path / "integrations").mkdir()
    (tmp_path / "integrations" / "index.json").write_text(json.dumps({"packages": []}), encoding="utf-8")
    index = tmp_path / "plugins" / "index.json"
    index.write_text(
        json.dumps({"packages": [{"id": "my-plugin", "name": "My plugin", "version": "1", "min_app": "0.7.22"}]}), encoding="utf-8"
    )
    assert check_source.check_source(tmp_path)[0] == []
    index.write_text(json.dumps({"packages": [{"id": "my-plugin", "name": "My plugin", "version": "1"}]}), encoding="utf-8")
    assert any("min_app differs" in e for e in check_source.check_source(tmp_path)[0])
    manifest["min_app"] = "soon"
    (tmp_path / "plugins" / "my-plugin" / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    assert any("min_app is 'soon'" in e for e in check_source.check_source(tmp_path)[0])
