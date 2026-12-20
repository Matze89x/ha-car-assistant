"""The scripts go to the browser without comment lines, indentation and empty lines (``leanjs``): the same code, a lot less to load."""

from __future__ import annotations

import re
from pathlib import Path

from starlette.testclient import TestClient

from carassistant import config, leanjs, web

STATIC = Path(web.__file__).parent / "static"


def test_whole_comment_lines_indentation_and_empty_lines_go_the_rest_stays():
    js = "/* head\n   more */\nfunction a() {\n    // a note\n    var u = 'http://x'; // trailing\n\n    /** doc */ return u;\n}\n"
    out = leanjs.lean(js)
    assert out == "function a() {\nvar u = 'http://x'; // trailing\nreturn u;\n}\n"


def test_a_template_literal_over_several_lines_is_copied_untouched():
    js = "var t = `\n    // not a comment\n      indented  \n`;\n// gone\nvar x = 1;\n"
    assert leanjs.lean(js) == "var t = `\n    // not a comment\n      indented  \n`;\nvar x = 1;\n"
    assert leanjs.lean("var t = '\\`'; var q = `a`;\n    x();\n") == "var t = '\\`'; var q = `a`;\nx();\n"


def test_every_shipped_script_keeps_every_line_of_code():
    """Compared with the plainest means: the source without its whole comment lines and without blank space around the lines must be the lean script."""
    scripts = sorted(STATIC.glob("*.js"))
    assert len(scripts) > 20
    for script in scripts:
        source = script.read_text(encoding="utf-8")
        assert "\\\n" not in source, f"{script.name}: a string continued on the next line would lose its indentation"
        assert source.count("`") % 2 == 0, (
            f"{script.name}: an odd number of backticks - the lines of a template literal could not be told from code"
        )
        out = leanjs.lean(source)
        assert len(out) < len(source)
        # by another means: a block comment that starts a line is cut out of the whole text, then the whole comment lines; what is left, blank space ignored
        plain = re.sub(r"(?m)^[ \t]*/\*.*?\*/", "", source, flags=re.S)
        wanted = [re.sub(r"\s+", " ", ln.strip()) for ln in plain.split("\n") if ln.strip() and not ln.strip().startswith("//")]
        got = [re.sub(r"\s+", " ", ln.strip()) for ln in out.split("\n") if ln.strip()]
        assert got == wanted, script.name


def test_a_script_is_served_lean_with_an_etag_and_asked_again_it_is_not_modified(monkeypatch):
    monkeypatch.setattr(config, "dev_mode", lambda: False)
    static = TestClient(web._FreshStatic(directory=STATIC))
    source = (STATIC / "app.js").read_text(encoding="utf-8")
    first = static.get("/app.js?v=abc12345")
    assert first.status_code == 200 and first.headers["content-type"].startswith("text/javascript")
    assert len(first.content) < len(source.encode()) * 0.9
    assert first.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert static.get("/app.js", headers={"If-None-Match": first.headers["etag"]}).status_code == 304
