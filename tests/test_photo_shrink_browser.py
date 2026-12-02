"""A big picture is scaled down in the browser BEFORE it is sent (static/media.js): a cut-out of 3000 px is 10 MB and more and takes long to upload. It
keeps its type (a PNG stays a PNG, with its transparency - the page puts the glow under a PNG), a small picture goes as it is, and what the person chose is
what the server gets. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# A picture made in the page itself (nothing to carry over the debugging connection): a gradient with fine grain, the right half transparent. It is put into the file
# input as a person's choice is; the form's submit is held back and the file the form WOULD send is kept for a look.
CHOOSE = """(async function (w, h, type, keepSubmit) {
  var c = document.createElement('canvas'); c.width = w; c.height = h; var x = c.getContext('2d'), d = x.createImageData(w, h), i, n;
  for (i = 0; i < d.data.length; i += 4) { n = ((i / 4) % w) * 200 / w; d.data[i] = n + Math.random() * 50; d.data[i + 1] = n + Math.random() * 50; d.data[i + 2] = n + Math.random() * 50; d.data[i + 3] = (type === 'image/png' && (i / 4) % w >= w / 2) ? 0 : 255; }
  x.putImageData(d, 0, 0);
  var blob = await new Promise(function (r) { c.toBlob(r, type, 0.95); });
  window.__sent = null;
  if (keepSubmit) { HTMLFormElement.prototype.submit = function () { window.__sent = this.elements['file'].files[0]; }; }
  var dt = new DataTransfer(); dt.items.add(new File([blob], 'car', { type: type }));
  var el = document.querySelector('input[data-shrink]'); el.files = dt.files; el.dispatchEvent(new Event('change', { bubbles: true }));
  return blob.size;
})"""

LOOK = """(async function () {
  var f = window.__sent, bmp = await createImageBitmap(f), c = document.createElement('canvas'); c.width = bmp.width; c.height = bmp.height;
  var x = c.getContext('2d'); x.drawImage(bmp, 0, 0);
  return JSON.stringify({ type: f.type, size: f.size, w: bmp.width, h: bmp.height, left: x.getImageData(5, 5, 1, 1).data[3], right: x.getImageData(bmp.width - 5, 5, 1, 1).data[3] });
})()"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app() as (base, slug, _pk), Browser() as b:
        yield b, base, slug


def _choose(b, base, slug, w, h, type_):
    b.open(f"{base}/v/{slug}/media", 1000, 900, 1, settle=0.6)
    before = b.run(f"{CHOOSE}({w}, {h}, '{type_}', true)")
    b.wait_for("window.__sent")
    return before, json.loads(b.run(LOOK))


def test_a_big_png_is_sent_smaller_and_keeps_its_transparency(app):
    b, base, slug = app
    before, sent = _choose(b, base, slug, 3000, 2000, "image/png")
    assert sent["type"] == "image/png" and (sent["w"], sent["h"]) == (1920, 1280), sent
    assert sent["size"] < before * 0.6, (before, sent)  # well under what was chosen
    assert sent["left"] == 255 and sent["right"] == 0, sent  # the transparent half is still transparent


def test_a_big_jpeg_is_sent_smaller(app):
    b, base, slug = app
    before, sent = _choose(b, base, slug, 4000, 3000, "image/jpeg")
    assert sent["type"] == "image/jpeg" and (sent["w"], sent["h"]) == (1920, 1440), sent
    assert sent["size"] < before * 0.6, (before, sent)


def test_a_small_picture_is_sent_as_it_is(app):
    b, base, slug = app
    before, sent = _choose(b, base, slug, 400, 300, "image/jpeg")
    assert (sent["w"], sent["h"]) == (400, 300) and sent["size"] == before, (before, sent)


def test_what_the_page_sends_arrives_at_the_server(app):
    b, base, slug = app
    b.open(f"{base}/v/{slug}/media", 1000, 900, 1, settle=0.6)
    b.run(f"{CHOOSE}(3000, 2000, 'image/png', false)")  # the form is really sent now
    b.wait_for("location.search.indexOf('m=saved') >= 0")
    got = json.loads(
        b.run(
            """(async function () {
      var r = await fetch(location.pathname.replace(/\\/media.*/, '') + '/photo', { credentials: 'same-origin' }), blob = await r.blob(), bmp = await createImageBitmap(blob);
      return JSON.stringify({ type: blob.type, w: bmp.width, h: bmp.height });
    })()"""
        )
    )
    assert got == {"type": "image/png", "w": 1920, "h": 1280}, got
