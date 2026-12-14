"""The packages that come with the app speak every language the app does that has pages of its own for them: wherever a package has a German text (``l10n.de``)
it has a Polish and a French one too, with the same keys - and so do the checklists of the emergency card. A new language of the app brings its texts here, a new text of
a package brings all of them (docs/translating.md)."""

import json
from pathlib import Path

import pytest

BUNDLE = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "stdsource"
_DEV_ONLY = {
    p["id"]
    for index in BUNDLE.glob("*/index.json")
    for p in json.loads(index.read_text(encoding="utf-8")).get("packages", [])
    if p.get("dev_only") is True  # tools for the Developer add-on: no pages in other languages
}
PACKAGES = sorted(m for m in BUNDLE.glob("*/*/plugin.json") if m.parent.name not in _DEV_ONLY)
LANGUAGES = ("de", "pl", "fr")


def _nodes(obj, path=""):
    """Every dict with an ``l10n``, with its path."""
    if isinstance(obj, dict):
        if isinstance(obj.get("l10n"), dict):
            yield path or "/", obj
        for key, value in obj.items():
            yield from _nodes(value, f"{path}/{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from _nodes(value, f"{path}[{i}]")


def _pack_texts(obj, path=""):
    """The ``{"en": ..., "de": ...}`` texts of the packs of the emergency card."""
    if isinstance(obj, dict):
        if {"en", "de"} <= set(obj) and all(isinstance(v, str) for v in obj.values()):
            yield path, obj
            return
        for key, value in obj.items():
            yield from _pack_texts(value, f"{path}/{key}")
    elif isinstance(obj, list):
        for i, value in enumerate(obj):
            yield from _pack_texts(value, f"{path}[{i}]")


@pytest.mark.parametrize("manifest", PACKAGES, ids=lambda p: p.parent.name)
def test_every_german_text_of_a_package_has_a_polish_one(manifest):
    data = json.loads(manifest.read_text(encoding="utf-8"))
    for path, node in _nodes(data):
        l10n = node["l10n"]
        for lang in LANGUAGES[1:]:
            assert set(l10n.get(lang, {})) == set(l10n["de"]), (
                f"{manifest.parent.name}{path}: the {lang} texts {sorted(l10n.get(lang, {}))} != de {sorted(l10n['de'])}"
            )
    for path, text in _pack_texts(data.get("emergency") or {}):
        assert text.get("pl"), f"{manifest.parent.name}: the pack text {path} has no Polish version"


def test_the_lists_of_the_source_name_the_packages_in_every_language():
    for kind in ("integrations", "plugins"):
        listed = json.loads((BUNDLE / kind / "index.json").read_text(encoding="utf-8"))["packages"]
        for item in listed:
            if item.get("dev_only") is True:
                continue
            assert set((item.get("l10n") or {}).get("pl", {})) == set((item.get("l10n") or {}).get("de", {})), item["id"]
            manifest = json.loads((BUNDLE / kind / item["id"] / "plugin.json").read_text(encoding="utf-8"))
            assert str(manifest["version"]) == str(item["version"]), item["id"]


def test_the_polish_and_french_texts_fit_the_limits_of_the_reader():
    """What is longer than the limit is cut without a message (docs/plugins.md): a description of a package at 300 characters, a label at 60, a help at 300."""
    limits = {"name": 80, "description": 300, "label": 60, "help": 300, "title": 80, "item": 60, "group": 40, "empty": 160, "text_due": 200}
    for manifest in PACKAGES:
        for path, node in _nodes(json.loads(manifest.read_text(encoding="utf-8"))):
            for lang in LANGUAGES[1:]:
                for key, text in (node["l10n"].get(lang) or {}).items():
                    assert len(text) <= limits.get(key, 10**6), f"{manifest.parent.name}{path} {lang} {key}: {len(text)} characters"
