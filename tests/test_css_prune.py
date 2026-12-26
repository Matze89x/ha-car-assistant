"""tools/css_prune.py: a comment with an apostrophe must not hide the rules after it."""

import importlib.util
from pathlib import Path

SPEC = importlib.util.spec_from_file_location("css_prune", Path(__file__).resolve().parents[1] / "tools" / "css_prune.py")
prune = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prune)


def test_rules_after_a_comment_with_an_apostrophe(tmp_path, monkeypatch):
    monkeypatch.setattr(prune, "used", lambda name: name != "gone")
    sheet = tmp_path / "x.css"
    sheet.write_text(".kept { color: red; /* the car's colour { */ }\n.gone { margin: 0; }\n.kept, .gone { padding: 0; }\n")
    prune.main(sheet, True)
    left = sheet.read_text()
    assert ".gone" not in left
    assert "/* the car's colour { */" in left and left.count(".kept") == 2
