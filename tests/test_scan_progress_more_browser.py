"""The photo of the odometer and the papers of the fixed costs go through the same bar as the receipt (static/scanup.js), in a real browser: the upload is slowed down
(Chrome's own network throttle, ``Network.emulateNetworkConditions``) so that the bar can be seen filling with the REAL percent, then the reading runs as a job and the
result stands there - the number in its field and the note instead of the bar, or the page of the paper. A page of a paper is sent as a JPEG of 3000 px at the most. Needs a real
browser (tools/cdp.py) and Tesseract for the readings: skipped without them."""

import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

from test_scan_shrink_browser import CHOOSE, HOLD, LOOK  # noqa: E402  (the same stand-ins for the page's XMLHttpRequest and fetch)


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant import receipt

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    if not receipt.available():
        pytest.skip("Tesseract is not installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        b.call("Network.enable")
        yield b, base, slug


def _slow(b, kb_per_second):
    b.call(
        "Network.emulateNetworkConditions",
        offline=False,
        latency=40,
        downloadThroughput=-1,
        uploadThroughput=int(kb_per_second * 1024) if kb_per_second else -1,
    )


WATCH = """(function () { /* what the bar showed, in order: the phases and the percents of the upload */
  var bar = document.querySelector('%s'), seen = [], ups = [];
  window.__watch = { seen: seen, ups: ups, hidden: [] };
  new MutationObserver(function () {
    var s = bar.getAttribute('data-seen') || '', u = bar.getAttribute('data-up');
    if (u !== null && (ups.length === 0 || ups[ups.length - 1] !== +u)) ups.push(+u);
    window.__watch.seen = s; window.__watch.hidden.push(bar.hidden);
  }).observe(bar, { attributes: true, subtree: true, childList: true });
})()"""


def _cluster():
    import practice_photos as pp

    return pp.cluster_cases()[0].data  # (an analog cluster, 86 020 km; made up)


@pytest.mark.parametrize(
    ("url", "box", "height"),
    [("/vehicles/new", ".vf-odo", 1600), ("/v/{slug}/e/trips?tab=odometer", ".odo-add", 900)],
    ids=["form-of-a-new-car", "list-of-readings"],
)
def test_the_photo_of_the_odometer_fills_the_bar_with_the_real_percent_and_then_the_number(app, url, box, height):
    from cdp import upload_script

    b, base, slug = app
    b.open(base + url.format(slug=slug), 390, height, 1, settle=1.0)
    b.wait_for(f"document.querySelector('{box} [data-scan-file]')", seconds=15)
    b.run(WATCH % f"{box} [data-scan-prog]")
    _slow(b, 25)  # (a photo of 120 KB takes about five seconds)
    b.run(upload_script(f"{box} [data-scan-file]", _cluster(), "cluster.jpg", "image/jpeg"))
    b.wait_for(
        f"(function () {{ var p = document.querySelector('{box} [data-scan-prog]'); return !p.hidden && +p.getAttribute('data-up') > 20; }})()",
        seconds=30,
    )
    assert b.run(f"document.querySelector('{box} [data-scan-prog] .upd-prog-label').textContent") == "Uploading the photo …"
    assert b.run(f"document.querySelector('{box} [data-scan-prog] .upd-prog-detail').textContent").endswith("KB")
    assert b.run(f"document.querySelector('{box} [data-scan-note]').hidden") is True  # (the bar is shown where the note stands: not both)
    assert b.run(f"document.querySelectorAll('{box} [data-scan-btn]')[0].disabled") is True  # (no second photo while this one goes)
    _slow(b, 0)
    b.wait_for(f"document.querySelector('{box} [data-scan-note]') && !document.querySelector('{box} [data-scan-note]').hidden", seconds=60)
    got = json.loads(
        b.run(
            "(function (box) { var q = function (x) { return document.querySelector(box + ' ' + x); }; return JSON.stringify({ w: window.__watch, v: document.querySelector('input[name=odometer]').value,"
            " bar: q('[data-scan-prog]').hidden, note: q('[data-scan-note]').className, btn: q('[data-scan-btn]').disabled }); })("
            + json.dumps(box)
            + ")"
        )
    )
    assert got["v"] == "86020" and got["bar"] is True and "ok" in got["note"] and got["btn"] is False
    assert (
        got["w"]["ups"][0] < 100 and got["w"]["ups"][-1] == 100 and got["w"]["ups"] == sorted(got["w"]["ups"])
    )  # (the real percent, never backwards)
    assert got["w"]["seen"].split()[0] == "prepare" and got["w"]["seen"].split()[-1] == "done" and "upload" in got["w"]["seen"].split()


def test_a_dropped_connection_offers_try_again_with_the_same_photo(app):
    from cdp import upload_script

    b, base, _slug = app
    b.open(f"{base}/vehicles/new", 390, 1600, 1, settle=1.0)
    b.wait_for("document.querySelector('.vf-odo [data-scan-file]')", seconds=15)
    b.call(
        "Network.emulateNetworkConditions", offline=True, latency=0, downloadThroughput=0, uploadThroughput=0
    )  # (the connection is gone when the photo is to go)
    b.run(upload_script(".vf-odo [data-scan-file]", _cluster(), "cluster.jpg", "image/jpeg"))
    b.wait_for("document.querySelector('.vf-odo [data-scan-prog]').getAttribute('data-state') === 'failed'", seconds=60)
    assert "interrupted" in b.run("document.querySelector('.vf-odo [data-scan-prog] .upd-prog-label').textContent")
    assert b.run("document.querySelector('.vf-odo [data-scan-btn]').disabled") is True  # (the buttons stay locked: Try again or Cancel)
    _slow(b, 0)
    b.run("document.querySelector('.vf-odo [data-scan-prog] .button.primary').click()")
    b.wait_for(
        "document.querySelector('.vf-odo [data-scan-note]') && !document.querySelector('.vf-odo [data-scan-note]').hidden", seconds=60
    )
    assert b.run("document.querySelector('input[name=odometer]').value") == "86020"


def test_cancel_stops_the_photo_and_leaves_the_field_alone(app):
    from cdp import upload_script

    b, base, _slug = app
    b.open(f"{base}/vehicles/new", 390, 1600, 1, settle=1.0)
    b.wait_for("document.querySelector('.vf-odo [data-scan-file]')", seconds=15)
    _slow(b, 15)
    b.run(upload_script(".vf-odo [data-scan-file]", _cluster(), "cluster.jpg", "image/jpeg"))
    b.wait_for("+document.querySelector('.vf-odo [data-scan-prog]').getAttribute('data-up') > 5", seconds=30)
    b.run("document.querySelector('.vf-odo [data-scan-prog] .scan-prog-acts .button:last-child').click()")
    _slow(b, 0)
    time.sleep(0.5)
    assert b.run("document.querySelector('.vf-odo [data-scan-prog]').hidden") is True
    assert b.run("document.querySelector('.vf-odo [data-scan-note]').textContent") == "Cancelled."
    assert (
        b.run("document.querySelector('input[name=odometer]').value") == ""
        and b.run("document.querySelector('.vf-odo [data-scan-btn]').disabled") is False
    )


# ------------------------------------------------------------------ the papers


@pytest.fixture
def papers(app):
    b, base, slug = app
    b.open(f"{base}/v/{slug}/e/fixed", 390, 1200, 1, settle=1.0)
    b.wait_for("document.querySelector('#invdlg [data-send]')", seconds=15)
    return b, base, slug


PHOTO = "#invdlg input[data-send][capture]"
FILE = "#invdlg input[data-send][multiple]"


def _sent(b, selector, w, h, type_):
    b.run(HOLD)
    before = b.run(f"{CHOOSE}('{selector}', {w}, {h}, '{type_}')")
    b.wait_for("window.__body", seconds=120)
    return before, json.loads(b.run(LOOK))


def test_a_big_photo_of_a_paper_is_sent_as_a_jpeg_of_3000_px(papers):
    before, sent = _sent(papers[0], PHOTO, 4000, 3000, "image/jpeg")
    assert sent["type"] == "image/jpeg" and (sent["w"], sent["h"]) == (3000, 2250), sent
    assert sent["size"] < before * 0.8, (before, sent)


def test_a_paper_of_3000_px_or_less_and_a_pdf_are_sent_as_they_are(papers):
    b = papers[0]
    before, sent = _sent(b, PHOTO, 1800, 1200, "image/jpeg")
    assert before < 1536 * 1024 and (sent["w"], sent["h"]) == (1800, 1200) and sent["size"] == before, (before, sent)
    b.open(f"{papers[1]}/v/{papers[2]}/e/fixed", 390, 1200, 1, settle=1.0)
    b.wait_for("document.querySelector('#invdlg [data-send]')", seconds=15)
    before, sent = _sent(b, FILE, 10, 10, "application/pdf")
    assert sent["type"] == "application/pdf" and sent["size"] == before, (before, sent)


def test_a_pdf_goes_through_the_bar_and_the_page_of_the_paper_opens(app):
    from cdp import upload_script

    from test_invoice import WORKSHOP, _pdf

    b, base, slug = app
    b.open(f"{base}/v/{slug}/e/fixed", 390, 1200, 1, settle=1.0)
    b.wait_for("document.querySelector('#invdlg [data-send]')", seconds=15)
    b.run(WATCH % "#invdlg [data-scan-prog]")
    _slow(b, 8)
    lines = [line for line in WORKSHOP.strip().split("\n") if line.strip()]
    b.run(upload_script(FILE, _pdf(lines), "rechnung.pdf", "application/pdf"))
    b.wait_for("+document.querySelector('#invdlg [data-scan-prog]').getAttribute('data-up') > 20", seconds=30)
    _slow(b, 0)
    b.wait_for("location.pathname.indexOf('/invoices/') >= 0", seconds=60)
    b.wait_for("document.body.innerText.indexOf('277.03') >= 0", seconds=15)  # (the page of step 1: the total of the paper)
    assert "Step 1 of 3" in b.run("document.body.innerText")
