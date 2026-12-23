"""Two lists drawn as one (``include``) on a real browser: a row of the catalogue is moved among the own rows with its handle, takes the colour of the
heading above it, stays there after Save, and nothing runs out of the screen of a phone. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

PACKAGE = {
    "id": "joined-demo",
    "kind": "plugin",
    "name": "Joined demo",
    "version": "1.0.0",
    "settings": [
        {
            "key": "official",
            "type": "items",
            "label": "Official channels",
            "fields": [{"key": "last", "type": "value", "label": "Last"}],
            "catalog": [
                {
                    "id": "km",
                    "label": "Odometer with a rather long name that has to wrap on a narrow phone",
                    "icon": "car",
                    "default": True,
                },
                {"id": "rpm", "label": "Engine speed", "icon": "speedometer"},
            ],
        },
        {
            "key": "own",
            "type": "items",
            "label": "All values",
            "sortable": True,
            "include": "official",
            "custom": {"fields": [{"key": "source", "type": "text", "label": "Source"}, {"key": "last", "type": "value", "label": "Last"}]},
            "headers": {"label": "Heading"},
        },
    ],
}

STATE = """JSON.stringify({
  rows: Array.prototype.map.call(document.querySelectorAll('[data-it-list] > [data-sort-item]'), function (r) {
    return [r.hasAttribute('data-it-fixed') ? r.getAttribute('data-sort-id') : (r.classList.contains('it-header') ? 'head' : 'own'), r.getAttribute('data-tone'),
            (r.querySelector('.it-top > .mi-ic') || {className: ''}).className.match(/\\bc[1-7]\\b/)?.[0] || ''];
  }),
  del: document.querySelectorAll('[data-it-fixed] .it-del').length,
  count: document.querySelector('.it-add').getAttribute('data-n'),
  lock: Array.prototype.every.call(document.querySelectorAll('[data-it-fixed] .it-fix svg'), function (s) { return s.getBoundingClientRect().width > 0; }),
  wide: document.documentElement.scrollWidth > window.innerWidth + 1 || Array.prototype.some.call(document.querySelectorAll('.it-row *'), function (e) {
    var r = e.getBoundingClientRect(); return r.width && (r.right > window.innerWidth + 1 || r.left < -1);
  })
})"""

KEY = """(function () {
  var g = document.querySelector('[data-sort-id="%s"] .grip');
  g.focus(); g.dispatchEvent(new KeyboardEvent('keydown', {key: '%s', bubbles: true}));
})()"""


@pytest.fixture(scope="module")
def page():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(PACKAGE) as (base, slug, pk), Browser() as b:
        yield b, f"{base}/v/{slug}/plugins/{pk}/settings"


@pytest.mark.parametrize("width", [320, 390, 1000])
def test_the_one_list_fits_every_screen_and_shows_its_locks(page, width):
    b, address = page
    b.open(address, width, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-it-fixed]')", seconds=15)
    got = json.loads(b.run(STATE))
    assert not got["wide"] and got["lock"] and got["del"] == 0, got
    assert [r[0] for r in got["rows"]] == ["@km", "@rpm"], got


def test_a_fixed_row_moves_under_a_heading_and_stays_there(page):
    from browser_app import click

    b, address = page
    b.open(address, 390, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-it-fixed]')", seconds=15)
    click(b, '.it-add[data-tpl="header"]')
    b.run(
        "var t = document.querySelector('.it-header .it-title'); t.value = 'Engine'; t.dispatchEvent(new Event('input', {bubbles: true}));"
    )
    b.run(KEY % ("@rpm", "ArrowDown"))  # below the new heading
    got = json.loads(b.run(STATE))
    assert [r[0] for r in got["rows"]] == ["@km", "head", "@rpm"] and got["count"] == "1", got
    head, rpm = got["rows"][1], got["rows"][2]
    assert rpm[1] == head[1] != got["rows"][0][1] and rpm[2] == f"c{rpm[1]}", got  # the colour of the heading above, on the chip too
    click(b, "form#aform .form-bar button.primary, form#aform .form-bar button[type=submit]")
    b.wait_for("location.pathname.endsWith('/setup')", seconds=15)  # (the first save shows the token of the new plugin)
    b.open(address, 390, 900, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-it-fixed]')", seconds=15)
    again = json.loads(b.run(STATE))
    assert [r[0] for r in again["rows"]] == ["@km", "head", "@rpm"], again
    assert again["rows"][2][1] == head[1], again
