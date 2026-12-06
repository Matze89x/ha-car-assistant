"""The notice for a browser that is too old (static/embed.js decides, templates/base.html carries it, static/oldbrowser.js closes it).

The pages need ``:has()``, container queries and ``color-mix()`` (docs/install.md, "System requirements"). A browser that cannot do them shows the pages broken and says
nothing - so the page says it: ONE notice tile at the top of the content with a (?) to the table of the browsers and an *Understood* button at the bottom right. A
current browser never sees it. Needs a real browser (tools/cdp.py); skipped without one. The old browser is made by a script that runs before the page and answers
``CSS.supports`` the way Safari 15.3 would (the engine of the test is a current Chromium: no older one is tried)."""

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

STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

OLD_SAFARI = """(function () {
  var real = window.CSS && CSS.supports ? CSS.supports.bind(CSS) : null;
  CSS.supports = function (a, b) {
    var text = String(a) + (b === undefined ? '' : ':' + b);
    if (/selector\\(:has|container-type|color-mix/.test(text)) { return false; }
    return real ? real.apply(CSS, arguments) : false;
  };
})()"""

MEASURE = """JSON.stringify((function () {
  var note = document.querySelector('.ob-note'), root = document.documentElement;
  if (!note) { return {note: false}; }
  var tile = note.querySelector('.notice'), btn = note.querySelector('[data-old-browser-ok]'), text = note.querySelector('.ob-t'), help = note.querySelector('.help-link');
  var shown = note.getClientRects().length > 0, r = function (el) { return el ? el.getBoundingClientRect() : null; }, t = r(tile), b = r(btn), n = r(note);
  return {
    note: true, cls: root.classList.contains('old-browser'), shown: shown, stored: (function () { try { return localStorage.getItem('ca-old-browser'); } catch (e) { return 'x'; } })(),
    text: text ? text.textContent.trim() : '', help: help ? help.getAttribute('href') : null,
    top: n ? Math.round(n.top) : null, tileLeft: t ? Math.round(t.left) : null, tileRight: t ? Math.round(t.right) : null, screen: root.clientWidth,
    btnRight: b ? Math.round(b.right) : null, btnBottom: b ? Math.round(b.bottom) : null, tileBottom: t ? Math.round(t.bottom) : null,
    btnH: b ? Math.round(b.height) : null, over: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
  };
})())"""


def test_the_page_carries_the_notice_hidden_and_the_check_is_in_the_first_script():
    """Without a browser: the markup is on every page and hidden by default; the check runs from embed.js (before the first paint) in plain old JavaScript."""
    css = (STATIC / "pc-core.css").read_text(encoding="utf-8")
    assert ".ob-note { display: none; }" in css and "html.old-browser .ob-note { display: block;" in css
    rules = css[css.index("/* The notice of a browser that is too old") : css.index(".ob-note .form-bar")]
    rules = rules[rules.index("*/") :]  # (the comment says what the rules avoid)
    assert ":has(" not in rules and "@container" not in rules and "color-mix(" not in rules, "the notice must work where those do not"
    embed = (STATIC / "embed.js").read_text(encoding="utf-8")
    for needle in (
        '"selector(:has(*))"',
        '"container-type", "inline-size"',
        '"color-mix(in srgb, red, blue)"',
        "ca-old-browser",
        'classList.add("old-browser")',
    ):
        assert needle in embed, f"embed.js: {needle}"
    for name in ("embed.js", "oldbrowser.js"):  # a browser that old cannot read let / const / arrow functions / template strings
        code = (STATIC / name).read_text(encoding="utf-8")
        code = "\n".join(line.split("//")[0] for line in code.splitlines() if not line.strip().startswith(("/*", "*", "//")))
        for word in ("let ", "const ", "=>", "`", "async ", "?."):
            assert word not in code, f"{name}: {word!r} is no JavaScript of a browser that old"


def test_every_page_has_the_notice_in_both_languages(client):
    from tests.test_web import create_vehicle

    vid = create_vehicle(client)
    for lang, word in (("en", "too old"), ("de", "zu alt")):
        client.post("/settings/language", data={"language": lang})
        for path in (f"/v/{vid}", f"/v/{vid}/e/service", "/settings/user"):
            page = client.get(path).text
            assert 'class="ob-note' in page and "data-old-browser-ok" in page and word in page, (lang, path)
            assert "/static/oldbrowser.js" in page, path
            assert "install.html#system-requirements" in page or "install.html#systemvoraussetzungen" in page, (lang, path)


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (390, "en"), (1200, "de")])
def test_an_old_browser_sees_the_notice_once_and_a_current_one_never(width, lang):
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        urllib.request.urlopen(
            urllib.request.Request(f"{base}/settings/language", data=urllib.parse.urlencode({"language": lang}).encode())
        )
        page = f"{base}/v/{slug}/e/service"

        b.open(page, width, 900, 1, settle=0.6)  # a current browser
        got = json.loads(b.run(MEASURE))
        assert got["note"] and not got["cls"] and not got["shown"], ("a current browser must not see the notice", got)

        script = b.call("Page.addScriptToEvaluateOnNewDocument", source=OLD_SAFARI)  # Safari 15.3
        b.open(page, width, 900, 1, settle=0.6)
        b.run(pagecheck.FONTS_READY)
        got = json.loads(b.run(MEASURE))
        assert got["cls"] and got["shown"], ("an old browser sees the notice", got)
        assert ("zu alt" if lang == "de" else "too old") in got["text"], got
        assert got["help"] and "install.html#" in got["help"], ("a (?) leads to the table of the browsers", got)
        assert not got["over"], ("the notice pushes the page wider than the screen", got)
        assert got["tileLeft"] >= 0 and got["tileRight"] <= got["screen"], ("the tile stands inside the screen", got)
        assert got["tileBottom"] - got["btnBottom"] <= 20 and got["screen"] - got["btnRight"] >= 0, (
            "the button stands at the bottom right of the tile",
            got,
        )
        assert got["btnH"] == 36, ("a small button (36 px)", got)

        b.run("document.querySelector('[data-old-browser-ok]').click()")  # Understood: gone, and gone for good
        got = json.loads(b.run(MEASURE))
        assert not got["cls"] and not got["shown"] and got["stored"] == "1", got
        b.open(page, width, 900, 1, settle=0.6)  # the next page of that browser
        got = json.loads(b.run(MEASURE))
        assert not got["cls"] and not got["shown"], ("it does not come back once it is closed", got)
        b.call("Page.removeScriptToEvaluateOnNewDocument", identifier=script["identifier"])


EDGES = """JSON.stringify((function () {
  var r = function (el) { return el && el.getClientRects().length ? el.getBoundingClientRect() : null; };
  var pick = function (sel) { var el = document.querySelector(sel); return r(el); };
  var round = function (box) { return box ? [Math.round(box.left), Math.round(box.right)] : null; };
  return {
    note: round(pick('.ob-note .notice')),
    pane: round(pick('.more-pane')),
    main: round(pick('.vpage > main')),
    head: round(pick('.vpage > main > .page-head')),
    hero: round(pick('.vpage > .vehicle-hero')),
    grid: round(pick('.vpage > main .wgrid')),
    over: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1,
  };
})())"""


@pytest.mark.parametrize("width", [320, 390, 768, 999, 1000, 1100, 1280, 1500])
def test_the_notice_stands_over_the_page_edge_to_edge_in_every_layout(width):
    """The tile begins and ends where the page below it does: over the More list and the page (wide), over the header of a page, over the widgets of Home - not 2 px or
    58 px beside it (the wide layout is 1280 px, the narrow one has 16 px at the sides, Home in two columns 14 px)."""
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        b.call("Page.addScriptToEvaluateOnNewDocument", source=OLD_SAFARI)
        seen = 0
        for path, kind in (("/e/service", "more"), ("/e/fuel", "sub"), ("", "home")):
            b.open(f"{base}/v/{slug}{path}", width, 900, 1, settle=0.6)
            b.run(pagecheck.FONTS_READY)
            got = json.loads(b.run(EDGES))
            note = got["note"]
            assert note and not got["over"], (path, width, got)
            if kind == "more" and got["pane"]:  # (the list stands next to the page from 1000 px on)
                want = [got["pane"][0], got["main"][1]]
            elif kind == "home" and width >= 1000:  # two columns: the car at the left, the widgets at the right
                want = [got["hero"][0], got["grid"][1]]
            elif kind == "home":
                want = got["grid"]
            else:
                want = got["head"]
            assert want and all(abs(a - c) <= 1 for a, c in zip(note, want, strict=True)), (
                path,
                width,
                "the tile and the page begin / end at the same places",
                note,
                want,
                got,
            )
            seen += 1
        assert seen == 3


def test_a_browser_without_css_supports_gets_the_notice_too():
    """The oldest browsers have no ``CSS.supports`` at all (Internet Explorer, Safari before 9): no answer is the answer."""
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        b.call("Page.addScriptToEvaluateOnNewDocument", source="delete CSS.supports;")
        b.open(f"{base}/v/{slug}/e/service", 390, 900, 1, settle=0.6)
        got = json.loads(b.run(MEASURE))
        assert got["cls"] and got["shown"], got
