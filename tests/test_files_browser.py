"""The page Files in a real browser (tools/cdp.py): everything in a row stands on the middle line, a list works at a phone width and a wide one (the three dots
or the buttons of the row, the size and the date as columns), a long path stays ONE line and scrolls, a file opens in the viewer inside the page - with its own
Download - and the camera and the upload are within reach on a phone. Skipped without Chrome."""

import json
import sys
from pathlib import Path

import httpx2
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

ROWS = """JSON.stringify((function () {
  var mid = function (e) { var r = e.getBoundingClientRect(); return r.top + r.height / 2; };
  var vis = function (e) { var r = e && e.getBoundingClientRect(); return !!r && r.width > 0 && r.height > 0; };
  var rows = [].slice.call(document.querySelectorAll('.fx-row')), off = [], parts = ['.fx-tick', '.mi-ic', '.fx-t', '.fx-more', '.fx-btns .icon-btn', '.fx-size', '.fx-date'];
  rows.forEach(function (row) {
    var m = mid(row);
    parts.forEach(function (sel) {
      var e = row.querySelector(sel);
      if (e && vis(e) && Math.abs(mid(e) - m) > 2) { off.push(sel + ' ' + Math.round(mid(e) - m)); }
    });
  });
  var first = rows[0], trail = document.querySelector('.fx-trail');
  return {rows: rows.length, off: off, over: document.documentElement.scrollWidth - innerWidth,
    dots: vis(first.querySelector('.fx-more')), buttons: vis(first.querySelector('.fx-btns')), cols: vis(first.querySelector('.fx-size')),
    trailH: Math.round(trail.getBoundingClientRect().height), trailScroll: trail.scrollWidth - trail.clientWidth, trailAt: Math.round(trail.scrollLeft),
    camera: vis(document.querySelector('.fx-camera'))};
})())"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        name = "A rather long folder name number "
        for relpath in (f"{name}1/{name}2/{name}3/{name}4/note.txt",):  # a deep, long path
            httpx2.post(
                f"{base}/v/{slug}/files/upload",
                files={"file": ("note.txt", b"first line\nsecond line\n")},
                data={"folder": "", "relpath": relpath},
                headers={"X-Requested-With": "fetch"},
            ).raise_for_status()
        yield b, base, slug


def _look(app, path, width):
    b, base, slug = app
    b.open(f"{base}/v/{slug}{path}", width, 1100, 1, settle=0.8)
    return json.loads(b.run(ROWS))


@pytest.mark.parametrize("width", [375, 760, 1200])
def test_a_row_stands_on_one_middle_line_and_nothing_reaches_out(app, width):
    got = _look(app, "/files", width)
    assert got["rows"] >= 3 and got["off"] == [] and got["over"] <= 0, got


def test_the_three_dots_on_a_phone_and_the_buttons_and_columns_on_a_wide_screen(app):
    narrow = _look(app, "/files", 375)
    assert narrow["dots"] and not narrow["buttons"] and not narrow["cols"], narrow
    wide = _look(app, "/files", 1200)
    assert not wide["dots"] and wide["buttons"] and wide["cols"], wide


def test_a_long_path_stays_one_line_and_scrolls_to_its_end(app):
    b, base, slug = app
    b.open(f"{base}/v/{slug}/files", 375, 1100, 1, settle=0.8)
    last = b.run(
        """(function () { var d = document.querySelectorAll('.fx-row.dir .fx-main'); for (var i = 0; i < d.length; i++) { if (/long folder/.test(d[i].textContent)) { return d[i].getAttribute('href'); } } return ''; })()"""
    )
    assert last, "the deep folder is there"
    for _ in range(4):  # go down the four folders
        href = b.run(
            """(function () { var d = document.querySelector('.fx-row.dir .fx-main'); return d ? d.getAttribute('href') : ''; })()"""
        )
        b.open(href if href.startswith("http") else f"{base}{href}" if href.startswith("/") else href, 375, 1100, 1, settle=0.8)
    got = json.loads(b.run(ROWS))
    assert got["trailH"] < 80 and got["trailScroll"] > 0 and got["trailAt"] > 0, got  # one line, longer than the window, opened at its end


def test_a_file_opens_in_the_viewer_inside_the_page_with_its_own_download(app):
    b, base, slug = app
    b.open(f"{base}/v/{slug}/files", 1200, 900, 1, settle=0.8)
    got = json.loads(
        b.run(
            """(async function () {
  var row = [].slice.call(document.querySelectorAll('.fx-row:not(.dir)')).filter(function (r) { return r.getAttribute('data-view') === 'text'; })[0];
  row.querySelector('.fx-main').click();
  await new Promise(function (ok) { setTimeout(ok, 700); });
  var dlg = document.getElementById('fx-view'), r = dlg.getBoundingClientRect(), dl = document.getElementById('fx-view-dl');
  return JSON.stringify({open: dlg.open, url: location.pathname, text: (dlg.querySelector('.fx-view-text') || {}).textContent || '', dl: dl.getAttribute('href'),
    inside: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, title: document.getElementById('fx-view-t').textContent});
})()"""
        )
    )
    assert got["open"] and got["url"].endswith("/files") and got["inside"] and got["text"].strip() and got["dl"].endswith("?dl=1"), (
        got
    )  # (nobody left the page)


def test_the_camera_button_opens_the_camera_and_shows_only_where_a_finger_is_the_pointer(app):
    b, base, slug = app
    b.open(f"{base}/v/{slug}/files", 375, 1100, 1, settle=0.8)
    got = json.loads(
        b.run(
            """JSON.stringify((function () {
  var cam = document.querySelector('input[data-fx-cam]'), label = document.querySelector('.fx-camera');
  return {capture: cam.getAttribute('capture'), accept: cam.getAttribute('accept'), multiple: cam.multiple, fine: matchMedia('(pointer: fine)').matches,
          shown: getComputedStyle(label).display !== 'none', pick: !!document.querySelector('input[data-fx-pick]:not([accept])')};
})())"""
        )
    )
    assert got["capture"] == "environment" and got["accept"] == "image/*", got  # the camera of the back, straight away
    assert got["pick"], got  # the upload button takes ANY file (no accept): the sheet of a phone offers library, camera and files
    assert got["shown"] == (not got["fine"]), got  # (shown where a finger points; a computer has no use for it)
