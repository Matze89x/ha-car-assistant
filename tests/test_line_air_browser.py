"""A line never touches a thing you fill in or tap (docs/design.md, 4b / 4c) - and tools/check_ui.py really sees it when it does.

The owner found the line of "Allow zooming" hard against the bottom edge of the select above it (Settings -> User). Two things had to go wrong for that: hidden
fields between the select and the switch row kept the spacing rule of the style sheet from matching, and the check skipped every switch row (a line above AND below).
This draws that shape with the REAL style sheets: as it is, nothing may be reported; with the air taken away, the check has to say so - on the page, under a
field, and in a dialog that is closed when the page is measured. Needs Chrome / Chromium."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

SWITCH = '<label class="nm-row sw-row"><span class="nm-t">Zoom</span><span class="switch"><input type="checkbox" name="zoom"><span></span></span></label>'
FORM = (
    '<form><label>Route<select name="nav"><option>System</option></select></label>'
    '<input type="hidden" name="a" value="1"><input type="hidden" name="b" value="1"><input type="hidden" name="c" value="1">'
    + SWITCH
    + SWITCH
    + "</form>"
)
PAGE = f"""<!doctype html><html data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="{(STATIC / "app.css").as_uri()}"><link rel="stylesheet" href="{(STATIC / "pc-core.css").as_uri()}"></head>
<body><main><section class="card"><h2>Card</h2>{FORM}</section></main>
<dialog class="vsw addon-dlg" id="dlg"><section class="card">{FORM}</section></dialog></body></html>"""


def _measure(b) -> list[str]:
    import check_ui

    from carassistant.icons import ICONS

    found = json.loads(b.run(check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])))
    return [text for text in found if text.startswith(("a line ", "a switch sits", "a button sits"))]


def test_a_line_never_touches_a_field(tmp_path):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    page = tmp_path / "lines.html"
    page.write_text(PAGE, encoding="utf-8")
    with Browser() as b:
        b.open(page.as_uri(), 360, 800, settle=0.3)
        assert _measure(b) == []  # the style sheet keeps the air, whatever is hidden in between
        air = b.run(
            "document.querySelector('.sw-row').getBoundingClientRect().top - document.querySelector('select').getBoundingClientRect().bottom"
        )
        assert air >= 8
        b.run("document.head.insertAdjacentHTML('beforeend', '<style>.sw-row { margin-top: 0 !important; }</style>')")
        found = _measure(b)
        assert any(t.startswith("a line touches the field above it") and "in the dialog" not in t for t in found), found
        assert any(t.startswith("a line touches the field above it") and "in the dialog dlg" in t for t in found), found
        # the other way round: a field right under the line of a row
        b.run("var f = document.querySelector('form'); f.appendChild(f.querySelector('select').closest('label'));")
        b.run(
            "document.head.insertAdjacentHTML('beforeend', '<style>form label:not(.sw-row) { margin: 0; gap: 0; font-size: 0; } select { margin: 0 !important; }</style>')"
        )
        found = _measure(b)
        assert any(t.startswith("a line touches the field under it") for t in found), found
        assert b.run("document.querySelector('dialog').open") is False  # the check closes what it opened


ROW = '<label class="nm-row sw-row"><span class="nm-t">{}</span><span class="switch"><input type="checkbox" name="{}"><span></span></span></label>'
DATE = (
    '<label>Day<span class="jin pick"><input type="date" name="{}" value="2026-08-13"><span class="jin-a"></span></span></label>'
    "<label>Km<input></label>"
)
# the other shapes that slipped through by hand: a hidden field between two switch rows, a switch row in a cell of its own, the rows of a list group, an
# explanation before a field in a .grid, a pair with a date in a narrow window
MORE = f"""<!doctype html><html data-theme="dark"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="stylesheet" href="{(STATIC / "app.css").as_uri()}"><link rel="stylesheet" href="{(STATIC / "pc-core.css").as_uri()}"></head>
<body><main>
<section class="card"><h2>Hidden</h2><form class="hidden-between">{ROW.format("One", "a")}<input type="hidden" name="h">{ROW.format("Two", "b")}</form></section>
<section class="card"><h2>Cells</h2><form class="grid"><div class="wide">{ROW.format("Three", "c")}</div><div class="wide">{ROW.format("Four", "d")}</div></form></section>
<div class="mgroup"><a class="mi" href="#"><span class="mi-t">Five</span></a><a class="mi" href="#"><span class="mi-t">Six</span></a><button type="button" class="mi"><span class="mi-t">Seven</span></button></div>
<section class="card"><div class="sub-card"><p class="hint">What this is.</p><form><div class="grid"><label>Lines<select><option>1</option></select></label></div></form></div></section>
<section class="card" style="max-width: 280px"><form class="eq-edit"><div class="eq-two">{DATE.format("start")}</div></form></section>
</main></body></html>"""
BROKEN = (  # (the old look, stronger than every rule of the app)
    "<style>:is(#never, .sw-row) { border-top: 1px solid red !important; border-bottom: 1px solid red !important; } .mi { border-bottom: 1px solid red !important; }"
    " .sub-card > .hint + form { margin-top: 0 !important; } .sub-card .hint { margin-bottom: -4px !important; } .eq-two { grid-template-columns: 1fr 1fr !important; }</style>"
)


def test_one_line_air_after_an_explanation_and_room_for_a_date(tmp_path):
    import check_ui
    from cdp import Browser, find_chrome

    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    page = tmp_path / "more.html"
    page.write_text(MORE, encoding="utf-8")
    wanted = ("two lines", "an explanation and what follows", "a date field is too narrow")
    with Browser() as b:
        b.open(page.as_uri(), 360, 1200, settle=0.3)

        def found() -> list[str]:
            return [t for t in json.loads(b.run(check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"]))) if t.startswith(wanted)]

        assert found() == []
        b.run(f"document.head.insertAdjacentHTML('beforeend', {json.dumps(BROKEN)})")
        told = found()
        for start in wanted:
            assert any(t.startswith(start) for t in told), (start, told)
        for row in ("One", "Three", "Five", "Six"):
            assert any(t.startswith("two lines") and f'"{row}' in t for t in told), (row, told)
