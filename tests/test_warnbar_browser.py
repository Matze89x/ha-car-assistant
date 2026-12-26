"""The warning bar in a real browser. The editor on the dashboard, on a phone (375 px) and on the desktop: a tap on a field opens its window, the switch applies at
once, a limit is saved with Save, and nothing ends the editing by the way. The bar itself: a tap opens a field before it follows
its link, the alarm that has gone off blinks (and stands still for who asked for less motion), and both still work after the live poll has drawn the bar again.
Skipped without a Chrome / Chromium."""

import json
import sys
import time
from pathlib import Path

import pytest
from tests.test_livepoll_browser import FAST, Server, settled_bar
from tests.test_warnbar import _live
from tests.test_web import create_vehicle, slug

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

# the window of a field, as it stands on the screen: what is shown in it and whether everything keeps the measures of the design
WINDOW = """(function () {
  var d = document.getElementById('wbopt'), r = d.getBoundingClientRect(), edge = parseFloat(getComputedStyle(d).borderLeftWidth);
  var seen = function (e) { return e.getClientRects().length > 0; };
  var row = d.querySelector('label.sw-row'), form = d.querySelector('[data-wbopt-limits]'), save = form.querySelector('.form-bar button');
  var line = function (e, side) { return parseFloat(getComputedStyle(e)['border' + side + 'Width']); };
  var full = function (e) { var b = e.getBoundingClientRect(); return Math.abs(b.left - r.left - edge) < 1 && Math.abs(r.right - edge - b.right) < 1; };
  return {
    open: d.open, title: document.getElementById('wbopt-t').textContent,
    inside: r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight + 1,
    wider: document.documentElement.scrollWidth > innerWidth || d.scrollWidth > d.clientWidth,
    hints: Array.prototype.filter.call(d.querySelectorAll('.hint'), seen).map(function (p) { return p.getAttribute('data-wbopt-hint'); }),
    fields: Array.prototype.filter.call(d.querySelectorAll('input[name^=lim_]'), seen).map(function (i) { return i.name + '=' + i.value; }),
    on: d.querySelector('input[type=checkbox][name=on]').checked,
    rowFull: full(row), rowLines: line(row, 'Top') + line(row, 'Bottom'),
    limitLine: seen(form) ? [full(form), line(form, 'Top'), line(form, 'Bottom')] : null,
    save: seen(save) ? [Math.round(r.right - edge - save.getBoundingClientRect().right), Math.round(r.bottom - edge - save.getBoundingClientRect().bottom)] : null
  };
})()"""
EDITING = "document.getElementById('wgrid').classList.contains('editing')"


@pytest.mark.parametrize("width,height", [(375, 812), (1280, 900)])
def test_every_field_of_the_bar_is_set_on_the_dashboard(width, height):
    from cdp import Browser, find_chrome

    from browser_app import click, running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")

    def chip(field):
        return f"[data-wbar-edit] .wchip[data-field={field}]"

    def window(b, field):
        click(b, chip(field))
        b.wait_for("document.getElementById('wbopt').open", seconds=10)
        return b.run(WINDOW)

    def close(b):
        click(b, "#wbopt .vsw-x")
        b.wait_for("!document.getElementById('wbopt').open", seconds=10)

    def kept(b, what):
        """What the server has stored: the page as it would be drawn now."""
        return b.run(
            "fetch(location.pathname, {cache: 'no-store'}).then(function (r) { return r.text(); }).then(function (html) {"
            " var d = new DOMParser().parseFromString(html, 'text/html'); return String(" + what + "); })"
        )

    with running_app(None) as (base, car, _pk), Browser() as b:
        b.open(f"{base}/v/{car}", width, height, 1, settle=1.5)
        b.run("window.__same_page = 1; document.getElementById('wd-toggle').click(); 1")
        assert b.run(EDITING) is True
        b.drain()

        hu = window(b, "hu")
        assert hu["title"] == "Inspection" and hu["on"] is True and hu["fields"] == ["lim_hu_days=60"], hu
        assert hu["inside"] and not hu["wider"] and hu["hints"] == [], hu
        assert hu["rowFull"] and hu["rowLines"] == 0 and hu["limitLine"] == [True, 1, 0], hu  # one line, from edge to edge
        assert hu["save"] == [10, 10], hu  # the red Save at the bottom right, one window distance from both edges

        # Save closes the window; the next opening shows what was stored (99999 is more than a year: kept in its range)
        b.run("var i = document.querySelector('#wbopt [name=lim_hu_days]'); i.value = '99999'; 1")
        click(b, "#wbopt .form-bar button")
        b.wait_for("!document.getElementById('wbopt').open", seconds=10)
        b.wait_for("document.querySelector('.toast-host .notice.ok')", seconds=10)
        b.wait_for("document.querySelector('#wbopt [name=lim_hu_days]').defaultValue === '365'", seconds=10)
        assert window(b, "hu")["fields"] == ["lim_hu_days=365"]
        b.run("document.querySelector('#wbopt [name=lim_hu_days]').value = '7'; 1")  # typed and not saved: gone
        close(b)
        assert window(b, "hu")["fields"] == ["lim_hu_days=365"]
        close(b)

        # two limits in one window, and a field without one; the switch applies at once and the chip shows it
        service = window(b, "service")
        assert service["fields"] == ["lim_service_days=30", "lim_service_km=1000"] and service["inside"], service
        close(b)
        washer = window(b, "diag")
        assert washer["fields"] == [] and washer["limitLine"] is None and washer["save"] is None and washer["hints"] == [], washer
        assert washer["rowFull"] and washer["rowLines"] == 0, washer  # nothing follows: no line at all
        click(b, "#wbopt label.sw-row")
        b.wait_for(f"document.querySelector('{chip('diag')}').classList.contains('off')", seconds=10)
        time.sleep(0.6)
        assert kept(b, "d.querySelector('[data-field=diag]').getAttribute('aria-pressed')") == "false"
        assert b.run("document.getElementById('wbopt').open") is True
        close(b)
        assert window(b, "diag")["on"] is False
        close(b)
        soot = window(b, "dpf")
        assert soot["hints"] == ["dpf"] and soot["fields"] == ["lim_dpf_aborted=1"] and soot["inside"], soot
        close(b)
        energy = window(b, "fuel")
        assert energy["hints"] == ["energy"] and energy["fields"] == [], energy
        assert b.run("document.querySelector('#wbopt [data-wbopt-hint=energy] a').getAttribute('href')").endswith(
            "/vehicle?mode=form&open=energy"
        )
        close(b)

        # a tap between the fields does not end the editing
        click(b, "[data-wbar-edit] .wbe-hint")
        assert b.run(EDITING) is True and b.run("document.documentElement.scrollWidth <= innerWidth")
        assert [e for e in b.drain() if e["kind"] in ("exception", "console")] == []

        # the end of the editing draws the page again, with what was switched off
        click(b, "#wd-toggle")
        b.wait_for("!window.__same_page && document.readyState === 'complete' && !!document.querySelector('[data-wbar-edit]')", seconds=20)
        assert b.run("document.querySelector('[data-wbar-edit] [data-field=diag]').getAttribute('aria-pressed')") == "false"
        assert [e for e in b.drain() if e["kind"] in ("exception", "console")] == []


def _page(client, car: str) -> str:
    """The Home page with the stylesheets and only the two scripts that are tested, marked so that it reads itself again."""
    import re

    html = re.sub(r"<script\b.*?</script>", "", client.get(f"/v/{car}").text, flags=re.S)
    html = re.sub(r"<body\b[^>]*>", '<body data-live-poll="/v/car/live-state">', html, count=1)
    scripts = '<script src="/static/app.js"></script><script src="/static/livepoll.js"></script>'
    return html.replace("</body>", scripts + "</body>", 1)


BAR = """JSON.stringify(Array.prototype.map.call(document.querySelectorAll('[data-wbar] .wchip'), function (c) {
  return [c.classList.contains('soon') ? 'soon' : c.classList.contains('bad') ? 'bad' : 'go', c.getAttribute('title'), c.hasAttribute('data-blink'),
          (c.getAttribute('href') || '').split('/').pop(), c.classList.contains('open')];
}))"""


def test_an_alarm_shows_on_a_page_that_is_open_and_its_field_still_opens(client):
    from cdp import Browser, find_chrome

    from browser_app import click

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    vid = create_vehicle(client)
    car = slug(vid)

    def render(**values):
        _live(vid, **values)
        return _page(client, car)

    server = Server(at="/v/car")
    try:
        server.show(render(washer_low="yes", battery_12v_v=11.7, alarm_state="armed"))
        with Browser() as b:
            b.call("Page.addScriptToEvaluateOnNewDocument", source=FAST)
            b.open(f"{server.address}/v/car", 375, 812, settle=0.5)
            washer, weak = ["soon", "Washer fluid: top up", False, "", False], ["soon", "12 V battery: below 11.9 V", False, "", False]
            assert json.loads(b.run(BAR)) == [weak, washer]
            b.run("document.querySelectorAll('[data-wbar] .wchip')[0].click(); 1")

            # the same field turns red and moves to the right: its colour follows, it is still the one that is open
            server.show(render(battery_12v_v=11.2))
            seen = settled_bar(b, server, BAR, lambda s: s[1][0] == "bad")
            assert seen == [washer, ["bad", "12 V battery: below 11.9 V", False, "", True]], seen

            # another field takes its place (as many as before): words, link and blinking are those of the new one, and it is not open
            server.show(render(battery_12v_v=12.6, alarm_state="triggered"))
            seen = settled_bar(b, server, BAR, lambda s: s[1][2])
            assert seen == [washer, ["bad", "Alarm system: Alarm", True, "security", False]], seen
            alarm = "getComputedStyle(document.querySelector('[data-wbar] .wchip[data-blink]'), '::after')"
            assert b.run(f"[{alarm}.animationName, {alarm}.animationDuration]") == ["wc-alarm", "0.8s"]
            b.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
            assert b.run(f"[{alarm}.animationName, {alarm}.opacity]") == ["none", "1"]
            assert "rgba(250, 122, 122" in b.run(f"{alarm}.backgroundImage")  # it stands there in red
            b.call("Emulation.setEmulatedMedia", features=[])

            # one field more: the bar is a new one, a tap still opens a field
            server.show(render(battery_12v_v=11.2))
            seen = settled_bar(b, server, BAR, lambda s: len(s) == 3)
            assert [s[2] for s in seen] == [False, False, True], seen
            click(b, "[data-wbar] .wchip[data-blink]")
            assert json.loads(b.run(BAR))[2][4] is True
            assert b.run("location.pathname") == "/v/car"  # the first tap opens, it does not leave the page

            # and it calms down again
            server.show(render(alarm_state="armed"))
            assert all(not s[2] for s in settled_bar(b, server, BAR, lambda s: len(s) == 2))
            assert [e for e in b.drain() if e["kind"] in ("exception", "console")] == []

            # an opened field with a page behind it: the second tap follows the link
            linked = "[data-wbar] a.wchip[href$='/security']"
            server.show(render(alarm_state="triggered"))
            settled_bar(b, server, BAR, lambda s: any(x[2] for x in s))
            if not b.run(f"document.querySelector(\"{linked}\").classList.contains('open')"):
                click(b, linked)
                time.sleep(0.5)
            assert b.run("location.pathname") == "/v/car"
            click(b, linked)
            b.wait_for("location.pathname.endsWith('/security')", seconds=15)
    finally:
        server.stop()
