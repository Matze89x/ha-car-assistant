"""THE field and its segments (docs/design.md, 4b): a button, a link, a symbol or a unit INSIDE the frame of a field looks like the calendar of a date field - the same
width, height, background, line, size of the symbol - and the value never runs under it. The rule lives in tools/check_ui.py (``FIELD_SEGMENTS``, which the crawl of every
page runs, too); here it is run over the pages that HAVE such fields, also with what the crawl does not show (a search that is on, a new row of the Home Assistant plugin, a list
with ready-made lines, the drive of a chart, the windows), dark and light. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# what stands folded away on these pages and carries such a field
OPEN = (
    "(function () { document.querySelectorAll('details').forEach(function (d) { d.open = true; });"
    " document.querySelectorAll('.eq-panel, .tp-add, .set-panel, .odo-entry, .stn-find, .za-edit').forEach(function (e) { e.hidden = false; });"
    " document.querySelectorAll('.it-row').forEach(function (e) { e.classList.add('is-open'); });"
    " var add = document.querySelector('[data-hb-add]'); if (add) { add.click(); }"
    " var front = document.querySelector('.odo-front[data-odo-open]'); if (front) { front.click(); }"
    " document.querySelectorAll('.ifp select').forEach(function (s) { if (!s.value) { s.parentElement.querySelector('.ifp-btn').click();"
    " var row = Array.prototype.find.call(document.querySelectorAll('dialog.ifp-pop[open] .ifp-row'), function (r) { return r.getAttribute('data-v') && !r.disabled; });"
    " if (row) { row.click(); } else { var x = document.querySelector('dialog.ifp-pop[open] .ifp-x'); if (x) { x.click(); } } } });"
    " return 1; })()"
)

LIGHT = (
    "new Promise(function (done) { document.documentElement.setAttribute('data-theme', 'light'); var l = document.createElement('link'); l.rel = 'stylesheet';"
    " l.href = '/static/themes/light.css'; l.onload = function () { setTimeout(done, 400); }; document.head.appendChild(l); })"
)

# how many segments a person sees now, by the field they stand in: a page that stops showing them would pass the rule without testing anything
COUNT = (
    "JSON.stringify(Array.prototype.filter.call(document.querySelectorAll('.fld-act, .jin-a, .jin-open, .odo-cam, .odo-go, .map-search > button, .sb-ic, .fld > .unit, .inp-unit > .unit'),"
    " function (e) { return e.getBoundingClientRect().width > 0; }).map(function (e) { return e.parentElement.closest('.fld, .jin, .odo-box, .map-search, .eq-searchbox, .inp-unit, .ifp').className; }))"
)


def _measure(b) -> list[str]:
    import check_ui

    from carassistant.icons import ICONS

    found = json.loads(b.run(check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])))
    return [text for text in found if text.startswith("field segment")]


def _sweep(b, base, pages, light=False) -> None:
    import pagecheck

    problems = []
    for width in (360, 1200):
        for path, want in pages:
            b.open(base + path, width, 900, 1, settle=0.8)
            b.run(pagecheck.FONTS_READY)
            if light:
                b.run(LIGHT)
            b.run(OPEN)
            b.run("new Promise(function (done) { setTimeout(done, 700); })")  # (the plate of the odometer turns over)
            seen = json.loads(b.run(COUNT))
            for name in want:
                assert any(name in frame for frame in seen), f"{path} at {width}: no segment in a {name!r} field ({seen})"
            problems += [f"{path} [{width}px{', light' if light else ''}]: {text}" for text in _measure(b)]
    assert not problems, "\n".join(dict.fromkeys(problems))


def _browser():
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    return Browser


@pytest.mark.parametrize("light", [False, True], ids=["dark", "light"])
def test_every_button_in_a_field_looks_like_the_one_of_the_date_field(light):
    Browser = _browser()
    import design_variants

    from browser_app import running_app
    from carassistant.receipt import available as reads_photos

    package = design_variants.manifest()
    for field in package["settings"]:
        if field["type"] == "list":
            field["templates"] = [{"name": "Ready", "value": "r"}]
    with running_app(package) as (base, slug, pk), Browser() as b:
        car = f"{base}/v/{slug}"[len(base) :]
        _sweep(
            b,
            base,
            [
                ("/settings/user", ["fld"]),
                (f"{car}/trips?q=a", ["eq-searchbox", "jin pick"]),
                (car, ["odo-box"]),
                (f"{car}/map", ["map-search"]),
                (f"{car}/fuel", ["jin pick"]),
                (f"{car}/maintenance", ["jin pick", "fld"]),
                (f"{car}/manual", []),
                ("/vehicles/new", ["fld"] if reads_photos() else []),  # (its one segment is the camera of the odometer: text recognition)
                (f"{car}/plugins/{pk}/settings", ["jin", "inp-unit", "jin is-plain", "lf-tpl fld"]),
            ],
            light,
        )


def test_the_drive_of_a_chart_and_the_entity_of_home_assistant_are_such_fields_too():
    Browser = _browser()
    import design_pages

    from browser_app import running_app
    from test_habridge import BRIDGE

    charts = design_pages.manifest()
    with running_app(charts) as (base, slug, _pk), Browser() as b:
        _sweep(b, base, [(f"/v/{slug}/pages/{charts['id']}/chart", ["chart-drive"])])
    with running_app(BRIDGE) as (base, slug, _pk), Browser() as b:
        _sweep(b, base, [(f"/v/{slug}/plugins/{BRIDGE['id']}/settings", ["hb-fld", "jin", "ifp"])])


GOOGLE = "from carassistant import db\nwith db.tx() as conn:\n    db.set_setting(conn, 'google.help', '1')\n"


def test_the_google_search_of_the_vehicle_passport_is_the_segment_of_its_field():
    """Settings > System, "Google search next to vehicle fields": static/lookup.js puts the magnifier INTO the field (it floated on top of it before)."""
    Browser = _browser()
    from browser_app import running_app

    with running_app(prepare=GOOGLE) as (base, slug, _pk), Browser() as b:
        _sweep(b, base, [(f"/v/{slug}/vehicle?mode=form", ["fld", "jin pick"])])
        b.open(base + f"/v/{slug}/vehicle?mode=form", 360, 900, settle=0.8)
        got = json.loads(
            b.run(
                "JSON.stringify(Array.prototype.map.call(document.querySelectorAll('a.gs'), function (a) {"
                " var i = a.parentElement.querySelector('input'); return [a.parentElement.className, i.getAttribute('aria-label'), a.getAttribute('aria-label')]; }))"
            )
        )
        assert len(got) > 5 and all(frame == "fld" and name and name == link for frame, name, link in got), got


def test_a_search_that_is_sent_is_sent_by_its_magnifier():
    Browser = _browser()
    from browser_app import click, running_app

    with running_app() as (base, slug, _pk), Browser() as b:
        b.open(base + f"/v/{slug}/trips?q=a", 360, 900, settle=0.8)
        assert (
            b.run("document.querySelector('.tp-search input').labels.length") == 0
        )  # (no label around the clear link: it named the input)
        b.run("document.querySelector('.tp-search input').value = 'zzz'")
        click(b, ".tp-search button.sb-ic")
        time.sleep(1.5)  # (the page is left: a script that waits inside it would die with it)
        assert b.run("location.search") == "?q=zzz"


def test_the_rule_sees_a_button_that_looks_different(tmp_path):
    """The check itself: the real style sheets, then one button made wider, another colour and a bigger symbol, and a value that runs under it."""
    Browser = _browser()
    static = ROOT / "carassistant" / "app" / "carassistant" / "static"
    icon = '<svg class="ico" viewBox="0 0 24 24"></svg>'
    page = tmp_path / "field.html"
    page.write_text(
        f'<!doctype html><html data-theme="dark"><head><meta charset="utf-8"><link rel="stylesheet" href="{(static / "app.css").as_uri()}">'
        f'<link rel="stylesheet" href="{(static / "pc-core.css").as_uri()}"></head><body><main><section class="card">'
        f'<div class="fld"><input name="address" value="x"><button type="button" class="fld-act">{icon}</button></div></section></main></body></html>',
        encoding="utf-8",
    )
    with Browser() as b:
        b.open(page.as_uri(), 360, 800, settle=0.3)
        assert _measure(b) == []
        b.run(
            "document.head.insertAdjacentHTML('beforeend', '<style>.fld > button.fld-act { width: 46px !important; background: red !important; margin-left: -60px !important; }"
            " .fld > button.fld-act > .ico { width: 24px !important; }</style>')"
        )
        b.run("new Promise(function (done) { setTimeout(done, 400); })")  # (a button fades to its new colour)
        found = "\n".join(_measure(b))
        for words in ("px wide", "another background", "a symbol of 24 px", "the value runs under"):
            assert words in found, (words, found)
        b.run(
            "document.querySelector('.fld').insertAdjacentHTML('afterend', '<p style=\"position:relative\"><input name=\"code\">"
            '<a class="gs" href="#" style="position:absolute;left:4px;top:4px;width:24px;height:24px">x</a></p>\')'
        )
        assert 'a.gs lies over a field and is no segment: "code"' in "\n".join(_measure(b))
        b.run("var a = document.querySelector('.fld > button.fld-act'); a.hidden = true;")
        assert "is hidden and still drawn" not in "\n".join(_measure(b))
        b.run("document.head.insertAdjacentHTML('beforeend', '<style>.fld > button.fld-act[hidden] { display: flex !important; }</style>')")
        assert "button.fld-act is hidden and still drawn" in "\n".join(_measure(b))
