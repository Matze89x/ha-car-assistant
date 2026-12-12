"""An index entry with ``"dev_only": true`` is offered by the Developer add-on only (its Dockerfile sets CARASSISTANT_INSTANCE=dev); the released app leaves it out."""

import json
from pathlib import Path

from carassistant import sources

INDEX = {
    "packages": [
        {"id": "plain-one", "name": "Plain", "version": "1"},
        {"id": "only-dev", "name": "Only dev", "version": "1", "dev_only": True, "min_app": "0.8.1.3"},
    ]
}


def _ids(raw, monkeypatch, instance):
    if instance is None:
        monkeypatch.delenv("CARASSISTANT_INSTANCE", raising=False)
    else:
        monkeypatch.setenv("CARASSISTANT_INSTANCE", instance)
    good, skipped = sources._clean_entries(raw["packages"], "plugin")
    return [p["id"] for p in good], skipped


def test_the_released_app_leaves_a_dev_only_entry_out_without_an_error(monkeypatch):
    for instance in (None, "", "main", "prod"):
        ids, skipped = _ids(INDEX, monkeypatch, instance)
        assert ids == ["plain-one"] and skipped == []


def test_the_developer_add_on_lists_it(monkeypatch):
    ids, skipped = _ids(INDEX, monkeypatch, "dev")
    assert ids == ["plain-one", "only-dev"] and skipped == []


def test_only_a_real_yes_counts(monkeypatch):
    raw = {"packages": [{"id": "odd", "dev_only": "true"}, {"id": "odd2", "dev_only": 1}]}
    assert _ids(raw, monkeypatch, None)[0] == ["odd", "odd2"]  # (anything but true is no mark: the entry stays what it was)


def test_the_released_add_on_does_not_switch_the_developer_mark_on():
    root = Path(__file__).resolve().parent.parent
    assert "CARASSISTANT_INSTANCE=dev" not in (root / "carassistant" / "Dockerfile").read_text(encoding="utf-8")
    assert "CARASSISTANT_INSTANCE=dev" in (root / "carassistant-dev" / "Dockerfile").read_text(encoding="utf-8")
    assert json.loads((root / "release.json").read_text(encoding="utf-8"))["dev"]
