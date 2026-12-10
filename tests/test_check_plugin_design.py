"""tools/check_plugin.py says what is not in the look of the app (docs/plugin-design.md) - notes only; and the example of the page checks clean."""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_plugin  # noqa: E402


def _check(tmp_path, data):
    folder = tmp_path / data["id"]
    folder.mkdir()
    (folder / "plugin.json").write_text(json.dumps(data), encoding="utf-8")
    return check_plugin.check(folder)


def test_the_example_of_the_design_page_has_no_design_note(tmp_path):
    text = (ROOT / "docs" / "plugin-design.md").read_text(encoding="utf-8")
    data = json.loads(re.search(r"```json\n(.*?)```", text, re.S).group(1))
    errors, notes = _check(tmp_path, data)
    assert not errors
    assert not [n for n in notes if n.startswith("settings:")], notes


def test_long_hints_a_section_first_in_a_tab_and_unknown_icons_are_noted(tmp_path):
    data = {
        "id": "look-demo",
        "name": "Look",
        "version": "1",
        "kind": "plugin",
        "settings": [
            {"type": "tab", "id": "a", "label": "A", "icon": "no-such-icon"},
            {"type": "tab", "id": "b", "label": "B"},
            {"type": "section", "label": "B"},
            {"key": "x", "type": "text", "label": "X", "help": "word " * 30},
        ],
    }
    errors, notes = _check(tmp_path, data)
    text = "\n".join(notes)
    assert not errors
    assert "no-such-icon" in text and "starts with a section" in text and "one short hint" in text
