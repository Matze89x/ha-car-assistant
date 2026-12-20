"""The style sheets go to the browser without their comments (``leancss``): the same rules, a lot less to load."""

from __future__ import annotations

import re
from pathlib import Path

from starlette.testclient import TestClient

from carassistant import config, leancss, web

STATIC = Path(web.__file__).parent / "static"
COMMENT = re.compile(r"/\*.*?\*/", re.S)


def _words(css: str) -> str:
    """Everything that matters to a browser, laid out the same way: blank space is one space."""
    return re.sub(r"\s+", " ", css).strip()


def _bare(css: str) -> str:
    """No blank space at all and no ``;`` before ``}``: what is left when only a lost or changed rule could make two sheets differ."""
    return re.sub(r"\s+", "", css).replace(";}", "}")


def test_comments_go_but_a_string_or_an_address_that_looks_like_one_stays():
    css = '/* note */\na {\n    content: "/* not a comment */";  /* trailing */\n    background: url(data:image/svg+xml;base64,AAA//*BBB);\n}\n\n\n'
    out = leancss.lean(css)
    assert "note" not in out and "trailing" not in out
    assert 'content:"/* not a comment */"' in out
    assert "url(data:image/svg+xml;base64,AAA//*BBB)" in out
    assert "\n\n" not in out and not out.startswith((" ", "\n"))


def test_only_blank_space_no_browser_needs_goes():
    out = leancss.lean(
        'a  >  b , c :hover {\n  margin : 1px  2px ;\n  content: "x  y; z";\n  width: calc( 1px + 2px );\n}\n@media (min-width: 1px) { a { b: c; } }'
    )
    assert out.startswith("a>b,c :hover{margin :1px 2px;")  # a blank BEFORE a colon (a descendant) and between two values stays
    assert 'content:"x  y; z"' in out  # a string is copied as it is
    assert "calc( 1px + 2px )" in out  # a sign inside calc() needs its blanks
    assert "@media (min-width:1px){a{b:c}" in out


def test_a_comment_between_two_words_still_separates_them():
    assert _words(leancss.lean("margin: 1px/**/2px;")) == "margin:1px 2px;"


def test_every_shipped_style_sheet_keeps_every_rule():
    """Not the same function twice: the lean text must read like the source with its comments cut out by the plainest means."""
    sheets = sorted(STATIC.rglob("*.css"))
    assert len(sheets) > 5
    for sheet in sheets:
        source = sheet.read_text(encoding="utf-8")
        assert "\\\n" not in source, f"{sheet.name}: a string continued on the next line would lose its indentation"
        assert _bare(leancss.lean(source)) == _bare(COMMENT.sub(" ", source)), sheet.name


def test_the_big_style_sheet_is_served_lean_with_an_etag_and_asked_again_it_is_not_modified(monkeypatch):
    monkeypatch.setattr(config, "dev_mode", lambda: False)
    static = TestClient(web._FreshStatic(directory=STATIC))
    source = (STATIC / "pc-core.css").read_text(encoding="utf-8")
    first = static.get("/pc-core.css?v=abc12345")
    assert first.status_code == 200 and first.headers["content-type"].startswith("text/css")
    assert "/*" not in first.text and len(first.content) < len(source.encode()) * 0.75
    assert first.headers["cache-control"] == "public, max-age=31536000, immutable"
    again = static.get("/pc-core.css", headers={"If-None-Match": first.headers["etag"]})
    assert again.status_code == 304
    head = static.head("/pc-core.css")
    assert head.status_code == 200 and int(head.headers["content-length"]) == len(first.content) and head.content == b""


def test_a_build_that_changed_no_style_or_script_keeps_the_address(monkeypatch):
    monkeypatch.setattr(web, "__version__", "9.9.9")
    same = web._asset_version()
    monkeypatch.setattr(web, "__version__", "9.9.10")
    assert web._asset_version() == same  # (nothing in static changed: the browser keeps what it has)
    assert "." not in same and len(same) == 8
