"""The state line of a source tile: the longest message a source can show - "the source did not answer (its limit may be used up) ..." (``err.src_stale``, what a failed
reading leaves) - wraps INSIDE its tile; it never reaches out of the screen (at 320 px, in German, it did - by 472 px, and the card cut the text off). The state is set
directly, so nothing depends on the network or on the limit of the standard source. Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

MEASURE = """(function () {
  var out = {over: document.documentElement.scrollWidth - innerWidth, tiles: 0, errors: []};
  [].forEach.call(document.querySelectorAll('.srcbox'), function (tile) {
    var t = tile.getBoundingClientRect();
    out.tiles += 1;
    [].forEach.call(tile.querySelectorAll('.src-state .badge.overdue'), function (b) {
      var r = b.getBoundingClientRect(), rg = document.createRange(), tops = {};
      rg.selectNodeContents(b);
      [].forEach.call(rg.getClientRects(), function (q) { tops[Math.round(q.top)] = 1; });
      out.errors.push({
        text: b.textContent.trim(), inside: Math.round(Math.min(r.left - t.left, t.right - r.right)), screen: Math.round(Math.min(r.left, innerWidth - r.right)),
        cut: b.scrollWidth - b.clientWidth, lines: Object.keys(tops).length
      });
    });
  });
  return JSON.stringify(out);
})()"""

# the page is there (loaded to its end, the tile with its state line drawn) - the text is measured with its own font, once that has come
READY = "document.readyState === 'complete' && !!document.querySelector('.srcbox .src-state .badge.overdue')"


@pytest.fixture(scope="module")
def app():
    """ONE app and ONE browser for the three cases (the language is a server setting, set again before each case) - a browser start is what costs most."""
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None, source_error="err.src_stale") as (base, slug, _pk), Browser() as b:
        yield b, base, slug


@pytest.mark.parametrize(
    ("width", "lang", "begins"),
    [
        (320, "de", "Die Quelle hat nicht geantwortet"),
        (390, "de", "Die Quelle hat nicht geantwortet"),
        (320, "en", "The source did not answer"),
    ],
)
def test_the_long_error_of_a_source_wraps_inside_its_tile(app, width, lang, begins):
    b, base, slug = app
    form = urllib.parse.urlencode({"language": lang}).encode()
    urllib.request.urlopen(urllib.request.Request(f"{base}/settings/language", data=form), timeout=20).read()
    for kind in ("plugins", "integrations"):  # the same tile on both lists
        b.open(f"{base}/v/{slug}/{kind}/sources", width, 900, 1, settle=0.2)
        b.wait_for(READY, seconds=20)
        b.run("document.fonts.ready.then(function () { return true; })")
        got = json.loads(b.run(MEASURE))
        assert got["tiles"] >= 1 and len(got["errors"]) == got["tiles"], (kind, got)  # every source tile says what went wrong
        for err in got["errors"]:
            assert err["text"].startswith(begins), (kind, err)
            assert err["inside"] >= 0 and err["screen"] >= 0, (kind, err)  # inside its tile and on the screen ...
            assert err["cut"] <= 1, (kind, err)  # ... the whole text is there, not cut off ...
            assert err["lines"] >= 2, (kind, err)  # ... and, being long, it took more than one line at this width
        assert got["over"] <= 0, (kind, got)
