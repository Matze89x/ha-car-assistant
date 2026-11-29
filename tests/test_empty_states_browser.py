"""The empty state of a page that has nothing to show yet but one first thing to do (no car yet): the card of the design book - a symbol, ONE sentence and the main
button centred under it - and the rules of the design crawl (tools/check_ui.py) hold on it. A fresh installation is the only place it shows. Needs a real browser
(tools/cdp.py); skipped without one. The symbol may be the neutral car from the side (``img.es-pic``): the two places of the first car share one macro."""

import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

PAGES = ("/settings/car", "/vehicles")  # the Car tab of the settings and the page of the vehicles, without a car
MEASURE = """JSON.stringify((function () {
  var card = document.querySelector('main .card.empty-state');
  if (!card) { return {card: false}; }
  var cr = card.getBoundingClientRect(), mid = function (e) { var r = e.getBoundingClientRect(); return (r.left + r.right) / 2; };
  var icon = card.querySelector(':scope > .ico, :scope > img.es-pic'), text = card.querySelector(':scope > p'), btn = card.querySelector('.es-act .button.primary');
  return {
    card: true, icon: !!icon, text: !!text, button: !!btn,
    ordered: !!(icon && text && btn) && icon.getBoundingClientRect().bottom <= text.getBoundingClientRect().top + 1 && text.getBoundingClientRect().bottom <= btn.getBoundingClientRect().top + 1,
    off: btn ? Math.round(Math.abs(mid(btn) - (cr.left + cr.right) / 2) * 10) / 10 : null,
    iconOff: icon ? Math.round(Math.abs(mid(icon) - (cr.left + cr.right) / 2) * 10) / 10 : null,
  };
})())"""


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "de"), (1200, "en")])
def test_no_car_yet_is_a_centred_empty_state_with_the_main_button_under_its_sentence(width, lang):
    import check_ui
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant.icons import ICONS

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    rules = check_ui.MEASURE.replace("__INFO_PATH__", ICONS["info"])
    with running_app(None, guide="empty") as (base, _slug, _pk), Browser() as b:
        data = urllib.parse.urlencode({"language": lang}).encode()
        urllib.request.urlopen(urllib.request.Request(f"{base}/setup/language", data=data))
        for page in PAGES:
            b.open(f"{base}{page}", width, 900, 1, settle=0.8)
            b.run(pagecheck.FONTS_READY)
            slips = json.loads(b.run(rules))
            assert not slips, (page, lang, width, slips)  # the design rules of every page
            got = json.loads(b.run(MEASURE))
            assert got["card"] and got["icon"] and got["text"] and got["button"], (
                page,
                got,
            )  # the card of the design book, with its first action
            assert got["ordered"], (page, "symbol, sentence and button are not one under the other", got)
            assert got["off"] <= 1.5 and got["iconOff"] <= 1.5, (page, "the symbol and the button are not centred in the card", got)
