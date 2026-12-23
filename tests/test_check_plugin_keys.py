"""The plugin checker knows every top-level key the app reads from a ``plugin.json`` - it once called ``setup``, ``bundles`` and ``files`` typos."""

import json
import re
from pathlib import Path

import check_plugin  # tools/ is on the path (conftest)


def test_the_checker_knows_every_key_parse_package_reads():
    source = (Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "addons.py").read_text(encoding="utf-8")
    start = source.index("def parse_package")
    body = source[start : source.index("\ndef ", start + 10)]
    read = set(re.findall(r'data(?:\.get\(|\[)"([a-z_0-9]+)"', body))
    assert read and not read - check_plugin.KNOWN, sorted(read - check_plugin.KNOWN)


def test_the_checker_says_what_the_app_does_with_an_import_key(tmp_path):
    """``import`` is read only for an integration with pages, and only the readers the app has are offered: the checker tells the rest in plain words."""
    page = {"id": "list", "title": "T", "item": "I", "fields": [{"key": "name", "label": "Name", "type": "text", "role": "title"}]}

    def notes_for(**extra):
        folder = tmp_path / extra.pop("folder")
        folder.mkdir()
        manifest = {"id": folder.name, "kind": "integration", "name": "X", "version": "1", "description": "d", "icon": "puzzle", **extra}
        (folder / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
        errors, notes = check_plugin.check(folder / "plugin.json")
        assert not errors, errors
        return " ".join(notes)

    assert "import:" not in notes_for(folder="ok-one", pages=[page], **{"import": ["logs"]})
    assert "no reader 'nothing'" in notes_for(folder="odd-one", pages=[page], **{"import": ["nothing"]})
    assert "the app drops it" in notes_for(folder="no-pages", **{"import": ["logs"]})


def test_the_checker_names_a_download_icon_the_app_does_not_know_and_the_tests_a_when_can_use(tmp_path):
    """A download may carry an ``icon`` (the app's symbols) and a ``when`` with the same tests as ``show_if``: an unknown icon is a note (the arrow stays), an
    unreadable ``when`` drops the download and the note names the tests that can be used."""
    folder = tmp_path / "dl-plug"
    (folder / "service").mkdir(parents=True)
    (folder / "service/main.py").write_text("print(1)", encoding="utf-8")
    (folder / "CHANGELOG.md").write_text("## 1 - 2026-12-04\n- First version\n", encoding="utf-8")
    mode = {
        "key": "mode",
        "type": "select",
        "label": "Mode",
        "options": [{"value": "eco", "label": "Eco"}, {"value": "sport", "label": "Sport"}],
    }

    def notes_for(downloads):
        manifest = {
            "id": "dl-plug",
            "name": "X",
            "version": "1",
            "description": "d",
            "icon": "puzzle",
            "service": {"entry": "service/main.py", "routes": [{"prefix": "/svc/", "public": False}]},
            "settings": [mode],
            "downloads": downloads,
        }
        (folder / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
        errors, notes = check_plugin.check(folder)
        assert not errors, errors
        return " ".join(notes)

    fine = notes_for(
        [
            {"label": "Log", "path": "/svc/log.txt", "icon": "bug"},
            {"label": "Eco", "path": "/svc/eco.zip", "when": {"key": "mode", "in": ["eco", "sport"]}},
        ]
    )
    assert "is not in the icon set" not in fine and "were dropped" not in fine
    odd = notes_for([{"label": "Pack", "path": "/svc/pack.zip", "icon": "no-such-icon"}])
    assert (
        "Download 'Pack': the icon 'no-such-icon' is not in the icon set" in odd and "were dropped" not in odd
    )  # kept, with the arrow down
    gone = notes_for([{"label": "Eco", "path": "/svc/eco.zip", "when": {"key": "mode", "in": []}}])
    assert "were dropped" in gone and "not_in" in gone  # the note names the tests a when can use


def test_own_rows_that_cannot_be_named_are_reported(tmp_path):
    rows = {
        "key": "q",
        "type": "items",
        "label": "Q",
        "catalog": [],
        "custom": {"name": False, "fields": [{"key": "last", "type": "value", "label": "Last"}]},
    }
    manifest = {"id": "nameless", "kind": "plugin", "name": "Nameless", "version": "1.0.0", "min_app": "1.0.0", "settings": [rows]}
    (tmp_path / "plugin.json").write_text(json.dumps(manifest), encoding="utf-8")
    _errors, notes = check_plugin.check(tmp_path)
    assert any("every channel needs a name" in note for note in notes), notes
