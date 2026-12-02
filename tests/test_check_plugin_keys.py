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
