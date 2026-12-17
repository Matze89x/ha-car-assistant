"""The photo of a receipt or of a registration certificate is scaled down in the browser BEFORE it is read on the server (static/receipt.js, static/registration.js).
It used to be made from a blob: address, which the page's rules (CSP) do not let an <img> load - so nothing was ever scaled and a picture of 15 MB or more was
refused by the server. Now: what the server would bring to 2000 px anyway (the receipt, over 2600 px) or what is over 2400 px or 1.5 MB (the certificate) goes as a smaller
JPEG; what is shorter, a PDF and a picture the browser cannot draw go as they are; and the reading of the scaled picture is the same.
Needs a real browser (tools/cdp.py) and, for the readings, Tesseract: skipped without them."""

import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# The page's own XMLHttpRequest (the photo goes with it: only that reports how much has gone) is replaced by one that keeps what would be sent and answers "a job", and
# fetch (the page then asks for the job) by one that answers "done": only the picture on its way is looked at.
HOLD = """(function () {
  window.__body = null;
  window.XMLHttpRequest = function () {
    var self = this;
    this.upload = {}; this.status = 0; this.responseText = '';
    this.open = function () {}; this.setRequestHeader = function () {}; this.abort = function () {};
    this.send = function (b) { window.__body = b; setTimeout(function () { self.status = 202; self.responseText = '{"id":"x"}'; if (self.upload.onload) self.upload.onload(); if (self.onload) self.onload(); }, 0); };
  };
  window.fetch = function (url, opt) { window.__body = (opt && opt.body) || window.__body; return Promise.resolve(new Response('{"id":"x","phase":"done","elapsed":0,"fields":{},"found":[],"unsure":[],"inspection":"","result":{}}', { status: 200, headers: { 'Content-Type': 'application/json' } })); };
})()"""

# A picture made in the page itself (a gradient with fine grain: it does not compress to nothing), put into the file input as a person's choice is.
CHOOSE = """(async function (selector, w, h, type) {
  var c = document.createElement('canvas'); c.width = w; c.height = h; var x = c.getContext('2d'), d = x.createImageData(w, h), i, n;
  for (i = 0; i < d.data.length; i += 4) { n = ((i / 4) % w) * 200 / w; d.data[i] = n + Math.random() * 50; d.data[i + 1] = n + Math.random() * 50; d.data[i + 2] = n + Math.random() * 50; d.data[i + 3] = 255; }
  x.putImageData(d, 0, 0);
  var blob = type === 'application/pdf' ? new Blob([new Uint8Array(5000)], { type: type }) : await new Promise(function (r) { c.toBlob(r, type, 0.95); });
  var dt = new DataTransfer(); dt.items.add(new File([blob], 'scan', { type: type }));
  var el = document.querySelector(selector); el.files = dt.files; el.dispatchEvent(new Event('change', { bubbles: true }));
  return blob.size;
})"""

LOOK = """(async function () {
  var f = window.__body;
  if (f.type === 'application/pdf') { return JSON.stringify({ type: f.type, size: f.size, w: 0, h: 0 }); }
  var bmp = await createImageBitmap(f);
  return JSON.stringify({ type: f.type, size: f.size, w: bmp.width, h: bmp.height });
})()"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant import receipt

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    if not receipt.available():
        pytest.skip("Tesseract is not installed")  # (without it the pages offer no scan at all)
    with running_app(None) as (base, slug, _pk), Browser() as b:
        yield b, base, slug


def _sent(b, selector, w, h, type_):
    b.run(HOLD)
    before = b.run(f"{CHOOSE}('{selector}', {w}, {h}, '{type_}')")
    b.wait_for(
        "window.__body", seconds=120
    )  # (a picture of grain of several million pixels is made and shrunk here: a loaded machine needs its time - the full check ran it into 40 s once)
    return before, json.loads(b.run(LOOK))


@pytest.fixture
def receipt_page(app):
    b, base, slug = app
    b.open(f"{base}/v/{slug}/e/fuel", 390, 1200, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-scan-file=\"file\"]')", seconds=15)
    return b


@pytest.fixture
def certificate_page(app):
    b, base, slug = app
    b.open(f"{base}/v/{slug}/edit?mode=form", 390, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-regscan]')", seconds=15)
    return b


RECEIPT = '[data-scan-file="file"]'
CERTIFICATE = '[data-reg-file="file"]'


def test_a_big_photo_of_a_receipt_is_sent_as_a_jpeg_of_2000_px(receipt_page):
    before, sent = _sent(receipt_page, RECEIPT, 4000, 3000, "image/jpeg")
    assert sent["type"] == "image/jpeg" and (sent["w"], sent["h"]) == (2000, 1500), sent
    assert sent["size"] < before * 0.6, (before, sent)


def test_a_big_png_of_a_receipt_becomes_a_jpeg_too(receipt_page):
    before, sent = _sent(receipt_page, RECEIPT, 3200, 2400, "image/png")
    assert sent["type"] == "image/jpeg" and (sent["w"], sent["h"]) == (2000, 1500), sent
    assert sent["size"] < before * 0.4, (before, sent)  # (a PNG of grain is huge)


def test_a_receipt_the_server_takes_as_it_is_is_sent_as_it_is(receipt_page):
    before, sent = _sent(
        receipt_page, RECEIPT, 2400, 1800, "image/jpeg"
    )  # (within 1.3 times of 2000 px: the server leaves it, so the page does)
    assert (sent["w"], sent["h"]) == (2400, 1800) and sent["size"] == before, (before, sent)


def test_a_receipt_that_is_near_the_limit_of_the_server_is_made_smaller_even_when_it_is_short(receipt_page):
    before, sent = _sent(receipt_page, RECEIPT, 2400, 1800, "image/png")  # (a PNG of grain: about 13 MB, the server takes 12)
    assert before > 8 * 1024 * 1024, before
    assert sent["type"] == "image/jpeg" and (sent["w"], sent["h"]) == (2400, 1800) and sent["size"] < before * 0.3, (before, sent)


def test_a_pdf_of_a_receipt_is_sent_as_it_is(receipt_page):
    before, sent = _sent(receipt_page, RECEIPT, 10, 10, "application/pdf")
    assert sent["type"] == "application/pdf" and sent["size"] == before, (before, sent)


def test_a_big_photo_of_a_certificate_is_sent_as_a_jpeg_of_2400_px(certificate_page):
    before, sent = _sent(certificate_page, CERTIFICATE, 4032, 3024, "image/jpeg")
    assert sent["type"] == "image/jpeg" and (sent["w"], sent["h"]) == (2400, 1800), sent
    assert sent["size"] < before * 0.75, (before, sent)


def test_a_small_photo_of_a_certificate_is_sent_as_it_is(certificate_page):
    before, sent = _sent(certificate_page, CERTIFICATE, 1000, 750, "image/jpeg")
    assert before < 1536 * 1024, before
    assert (sent["w"], sent["h"]) == (1000, 750) and sent["size"] == before, (before, sent)


def test_a_photo_of_a_certificate_of_2400_px_or_less_but_over_1_5_mb_is_sent_again_as_a_smaller_jpeg(certificate_page):
    before, sent = _sent(certificate_page, CERTIFICATE, 2000, 1500, "image/jpeg")
    assert before > 1536 * 1024, before
    assert sent["type"] == "image/jpeg" and (sent["w"], sent["h"]) == (2000, 1500) and sent["size"] < before, (before, sent)


def test_a_certificate_that_is_near_the_limit_of_the_server_is_made_smaller_even_when_it_is_short(certificate_page):
    before, sent = _sent(certificate_page, CERTIFICATE, 2800, 2100, "image/png")
    assert before > 8 * 1024 * 1024, before
    assert sent["type"] == "image/jpeg" and (sent["w"], sent["h"]) == (2400, 1800) and sent["size"] < before * 0.3, (before, sent)


def test_a_pdf_of_a_certificate_is_sent_as_it_is(certificate_page):
    before, sent = _sent(certificate_page, CERTIFICATE, 10, 10, "application/pdf")
    assert sent["type"] == "application/pdf" and sent["size"] == before, (before, sent)


# ------------------------------------------------------------------ the reading of a scaled picture is the reading of the picture


def _enlarged(data: bytes, width: int, quality: int = 88) -> bytes:
    """The same photo, made bigger: what a phone with more pixels gives (nothing is added, but the file is as big as a big one)."""
    from PIL import Image

    img = Image.open(io.BytesIO(data)).convert("RGB")
    out = io.BytesIO()
    img.resize((width, round(img.height * width / img.width)), Image.LANCZOS).save(out, "JPEG", quality=quality)
    return out.getvalue()


def test_a_big_photo_of_a_certificate_is_read_the_same_after_the_scaling(app):
    import practice_registration as pr
    from cdp import upload_script

    b, base, slug = app
    sample = {s.name: s for s in pr.samples()}["diesel-wagon"]
    b.open(f"{base}/v/{slug}/edit?mode=form", 390, 1500, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-regscan]')", seconds=15)
    b.run(
        "(function(){var f=document.getElementById('vform');['vin','model','hsn','tsn','first_reg'].forEach(function(n){if(f.elements[n]){f.elements[n].value='';}});})()"
    )
    big = _enlarged(sample.data, 4032)
    assert len(big) > 1_000_000
    b.run(upload_script('[data-reg-file="file"]', big, "certificate.jpg", "image/jpeg"))
    b.wait_for(
        "document.querySelector('[data-reg-note]') && !document.querySelector('[data-reg-note]').hidden && !document.querySelector('[data-reg-note]').classList.contains('busy')",
        seconds=150,
    )
    got = json.loads(
        b.run(
            "JSON.stringify({vin: document.getElementById('vform').elements['vin'].value, hsn: document.getElementById('vform').elements['hsn'].value, tsn: document.getElementById('vform').elements['tsn'].value})"
        )
    )
    assert got["vin"] == sample.truth["vin"] and got["hsn"] == sample.truth["hsn"] and got["tsn"] == sample.truth["tsn"], got


def test_a_big_photo_of_a_receipt_is_read_the_same_after_the_scaling(app):
    import practice_photos as pp
    from cdp import upload_script

    b, base, slug = app
    case = next(c for c in pp.receipt_cases() if c.truth["amount"] and c.truth["odometer"])
    b.open(f"{base}/v/{slug}/e/fuel", 390, 1200, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-scan-file=\"file\"]')", seconds=15)
    big = _enlarged(case.data, 2300)  # (a narrow till roll: the long side is what counts - 2300 px wide is over 2800 px high)
    from PIL import Image

    assert max(Image.open(io.BytesIO(big)).size) > 2600
    b.run(upload_script('[data-scan-file="file"]', big, "receipt.jpg", "image/jpeg"))
    b.wait_for(
        "(function(){var n=document.querySelector('[data-scan-note]');return n && !n.hidden && !n.classList.contains('busy');})()",
        seconds=150,
    )
    got = json.loads(
        b.run(
            "(function(){var f=document.querySelector('[data-scan-file=\"file\"]').form;return JSON.stringify({amount:f.elements['amount'].value,price:f.elements['price_per_unit'].value,total:f.elements['price_total'].value});})()"
        )
    )
    assert abs(float(got["total"]) - case.truth["price_total"]) < 0.005, (got, case.truth)
    assert abs(float(got["amount"]) - case.truth["amount"]) < 0.005 and abs(float(got["price"]) - case.truth["price_per_unit"]) < 0.0005, (
        got,
        case.truth,
    )


# ------------------------------------------------------------------ the bar: the phases of a real scan, with a real upload


def _enlarged_for_upload(data: bytes) -> bytes:
    return _enlarged(data, 2000, 92)


def _phases(b, bar: str) -> tuple[str, str]:
    got = json.loads(
        b.run(
            f"(function(){{var e=document.querySelector('{bar}');return JSON.stringify([e.getAttribute('data-seen')||'', e.getAttribute('data-up')||'']);}})()"
        )
    )
    return got[0], got[1]


def _slow_upload(b, bytes_per_second: int) -> None:
    b.call("Network.enable")
    b.call("Network.emulateNetworkConditions", offline=False, latency=0, downloadThroughput=-1, uploadThroughput=bytes_per_second)


def _shot(b, name: str, bar: str) -> None:
    import os

    where = os.environ.get("SCP_SHOTS")
    if where:
        b.run(f"document.querySelector('{bar}').scrollIntoView({{block: 'center'}})")
        b.shot(Path(where) / f"scp_{name}.png")


def _watch(b, bar: str, shots: str) -> tuple[str, str]:
    """Waits until the bar says done (a shot of the upload at about the half and one of the reading on the way); returns the phases it showed and how far the upload came."""
    caught = set()
    end = __import__("time").time() + 170
    while __import__("time").time() < end:
        seen, up = _phases(b, bar)
        if "upload" in seen.split()[-1:] and up and 25 <= int(up) <= 90 and "upload" not in caught:
            caught.add("upload")
            _shot(b, f"{shots}_uploading", bar)
        if seen.split()[-1:] in (["reading"], ["checking"]) and "reading" not in caught:
            caught.add("reading")
            _shot(b, f"{shots}_reading", bar)
        if "done" in seen.split():
            return seen, up
        __import__("time").sleep(0.15)
    raise AssertionError(_phases(b, bar))


def test_a_receipt_shows_preparing_uploading_reading_and_done_with_a_real_upload(app):
    import practice_photos as pp
    from cdp import upload_script

    b, base, slug = app
    case = next(c for c in pp.receipt_cases() if c.truth["amount"] and c.truth["odometer"])
    data = _enlarged_for_upload(case.data)
    b.open(f"{base}/v/{slug}/e/fuel", 390, 1000, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-scan-file=\"file\"]') && window.CAScan", seconds=15)
    b.run("document.getElementById('fuel-add').hidden = false")  # (the form of a new refuel is open: the person sees the bar)
    _slow_upload(b, max(40_000, len(data) // 6))  # (about six seconds on the way: the percent is seen on its way)
    try:
        b.run(upload_script('[data-scan-file="file"]', data, "receipt.jpg", "image/jpeg"))
        seen, up = _watch(b, "[data-scan-prog]", "receipt")
    finally:
        _slow_upload(b, -1)
    phases = seen.split()
    assert phases[0] == "prepare" and phases.index("upload") < phases.index("reading") < phases.index("done") and phases[-1] == "done", seen
    assert up == "100", up  # the real percent of the upload reached the end
    got = json.loads(
        b.run(
            "(function(){var f=document.querySelector('[data-scan-file=\"file\"]').form;return JSON.stringify({total:f.elements['price_total'].value,amount:f.elements['amount'].value});})()"
        )
    )
    assert abs(float(got["total"]) - case.truth["price_total"]) < 0.005 and abs(float(got["amount"]) - case.truth["amount"]) < 0.005, got


def test_a_certificate_shows_the_same_phases_and_cancel_ends_the_waiting(app):
    import practice_registration as pr
    from cdp import upload_script

    b, base, slug = app
    sample = {s.name: s for s in pr.samples()}["diesel-wagon"]
    data = _enlarged_for_upload(sample.data)
    b.open(f"{base}/v/{slug}/edit?mode=form", 390, 1000, 1, settle=1.0)
    b.wait_for("document.querySelector('[data-regscan]') && window.CAScan", seconds=15)
    b.run("document.getElementById('regdlg').showModal()")
    _slow_upload(b, max(40_000, len(data) // 6))
    try:
        b.run(upload_script('[data-reg-file="file"]', data, "certificate.jpg", "image/jpeg"))
        seen, up = _watch(b, "[data-reg-prog]", "certificate")
    finally:
        _slow_upload(b, -1)
    phases = seen.split()
    assert phases[0] == "prepare" and phases.index("upload") < phases.index("reading") < phases.index("done"), seen
    assert up == "100", up
    # Cancel: a second scan is stopped while it is on its way - the buttons are free again and nothing is filled in
    b.run("document.getElementById('vform').elements['vin'].value = ''")
    _slow_upload(b, 20_000)
    try:
        b.run(upload_script('[data-reg-file="file"]', data, "certificate.jpg", "image/jpeg"))
        b.wait_for(
            "(document.querySelector('[data-reg-prog]').getAttribute('data-seen') || '').split(' ').slice(-1)[0] === 'upload'", seconds=30
        )
        b.run("document.querySelector('[data-reg-prog] .scan-prog-acts button:last-child').click()")
        assert b.run("document.querySelector('[data-reg-prog]').hidden && !document.querySelector('[data-reg-btn=\"file\"]').disabled")
        assert b.run("document.getElementById('vform').elements['vin'].value") == ""
    finally:
        _slow_upload(b, -1)
