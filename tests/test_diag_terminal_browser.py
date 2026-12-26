"""The terminal of the live connection on a phone, in a real browser (static/plugdiag.js): a tap or the button in its heading opens it to the whole screen and
closes it again - also with the phone on its side, where the bar stands at the SIDE (measured as a bar at the bottom it left the terminal no height, so it could not
be opened) - and when the connection ends the terminal is gone with nothing left stuck. Skipped without a browser (tools/cdp.py)."""

import json
import mimetypes
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from tests.test_connectors import hdr
from tests.test_diag_connect import LIVE_BUTTONS, _plug, _press, _token
from tests.test_web import slug

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"


class Server:
    """The page of the app as it rendered it last, its mark, and the static files."""

    def __init__(self):
        self.page = ""
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                path = self.path.split("?")[0]
                if path.endswith("/security/diag"):
                    mark = re.search(r'data-v="([^"]*)"', owner.page).group(1)
                    body, kind = json.dumps({"v": mark}).encode(), "application/json"
                elif path.endswith("/diagnosis"):
                    body, kind = owner.page.encode(), "text/html; charset=utf-8"
                elif path.startswith("/static/") and ".." not in path and (STATIC / path[len("/static/") :]).is_file():
                    body = (STATIC / path[len("/static/") :]).read_bytes()
                    kind = mimetypes.guess_type(path)[0] or "application/octet-stream"
                else:
                    self.send_response(204)
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *_args):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


STATE = """new Promise(function (done) { setTimeout(function () {
  var t = document.querySelector('.dg-term'), b = t && t.querySelector('.dg-full');
  done({ there: !!t, height: t ? Math.round(t.getBoundingClientRect().height) : 0, cls: document.documentElement.className, window: innerHeight,
    button: b ? getComputedStyle(b).display : 'none', pressed: b ? b.getAttribute('aria-pressed') : null });
}, 400); })"""


def _tap(browser, selector: str) -> None:
    """A finger on an element (brought to the top of the screen first): the browser makes the click of it."""
    at = browser.run(
        "(function () { var e = document.querySelector("
        + json.dumps(selector)
        + "); e.scrollIntoView({ block: 'start', behavior: 'instant' });"
        "var r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + Math.min(r.height / 2, 30) }; })()"
    )
    browser.call("Input.dispatchTouchEvent", type="touchStart", touchPoints=[at])
    browser.call("Input.dispatchTouchEvent", type="touchEnd", touchPoints=[])


def test_the_terminal_opens_and_closes_on_a_phone_upright_and_on_its_side(client, monkeypatch):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    send = {"id": "send", "label": "Send", "action": "/priv/send", "command": "send"}
    vid, pk, sent = _plug(client, monkeypatch, [*LIVE_BUTTONS, send])
    token = _token(client, vid, pk)
    _press(client, vid, pk, "connect")
    session = sent[-1][1]["session"]

    def say(**more):
        client.post(f"/api/v1/vehicles/{vid}/diag-session", headers=hdr(token), content=json.dumps({"session": session, **more}))
        return client.get(f"/v/{slug(vid)}/diagnosis").text

    connected = say(state="connected", lines=[{"d": "rx", "t": f"line {n}"} for n in range(40)])
    ended = say(state="closed")
    assert 'id="diag-term"' in connected and "dg-term" not in ended  # no connection, no terminal
    server = Server()
    try:
        for width, height in ((375, 812), (844, 390), (320, 560)):
            server.page = connected
            with Browser() as b:
                b.open(f"{server.address}/v/{slug(vid)}/diagnosis", width, height, settle=0.8)
                b.call("Emulation.setTouchEmulationEnabled", enabled=True)
                half = b.run(STATE)
                assert half["there"] and half["button"] != "none" and half["pressed"] == "false", (width, half)
                _tap(b, ".dg-term .dg-log")  # a tap into it
                full = b.run(STATE)
                assert "dg-open" in full["cls"] and full["height"] > half["height"] + 60 and full["pressed"] == "true", (width, half, full)
                assert full["height"] >= full["window"] - 100, ("the whole screen above the bar", width, full)
                _tap(b, ".dg-term .dg-full")  # the button closes it
                again = b.run(STATE)
                assert "dg-open" not in again["cls"] and again["height"] == half["height"], (width, again)
                _tap(b, ".dg-term .dg-full")  # and opens it
                assert b.run(STATE)["height"] == full["height"], width
                b.run("document.documentElement.classList.add('dg-typing')")  # (as if the field had the cursor)
                server.page = ended  # the connection ends while the terminal fills the screen
                end = time.time() + 8
                while (gone := b.run(STATE))["there"] and time.time() < end:
                    pass
                assert not gone["there"] and "dg-open" not in gone["cls"] and "dg-typing" not in gone["cls"], (width, gone)
                wrong = [e for e in b.drain() if e["kind"] in ("exception", "console")]
                assert not wrong, (width, wrong)
        server.page = connected
        with Browser() as b:  # a wide screen shows the terminal as it is: no button
            b.open(f"{server.address}/v/{slug(vid)}/diagnosis", 1200, 800, settle=0.5)
            assert b.run(STATE)["button"] == "none"
    finally:
        server.stop()


SIGNS = """[].map.call(document.querySelectorAll('.dg-log .dbg-line'), function (row) {
  var i = row.querySelector('.dbg-lv .ico').getBoundingClientRect(), m = row.querySelector('.dbg-msg'), r = m.getBoundingClientRect();
  return { kind: row.className.match(/dg-(\\w+)/)[1], size: i.width, x: i.left + i.width / 2, off: (i.top + i.height / 2) - (r.top + parseFloat(getComputedStyle(m).lineHeight) / 2) }; })"""


def test_the_signs_of_the_terminal_stand_in_one_column_in_the_middle_of_their_lines(client, monkeypatch):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    vid, pk, sent = _plug(client, monkeypatch, LIVE_BUTTONS)
    token = _token(client, vid, pk)
    _press(client, vid, pk, "connect")
    lines = [{"d": d, "t": "a long answer " * 12 if d == "rx" else f"line {d}"} for d in ("tx", "rx", "info", "warn", "app")]
    client.post(
        f"/api/v1/vehicles/{vid}/diag-session",
        headers=hdr(token),
        content=json.dumps({"session": sent[-1][1]["session"], "state": "connected", "lines": lines}),
    )
    server = Server()
    try:
        server.page = client.get(f"/v/{slug(vid)}/diagnosis").text
        for width in (375, 844, 1280):
            with Browser() as b:
                b.open(f"{server.address}/v/{slug(vid)}/diagnosis", width, 800, settle=0.8)
                got = b.run(SIGNS)
                assert {"tx", "rx", "info", "warn", "app"} <= {g["kind"] for g in got}, (width, got)
                assert all(abs(g["off"]) <= 1 for g in got), ("in the middle of the first line", width, got)
                assert max(g["x"] for g in got) - min(g["x"] for g in got) <= 0.5, ("one column", width, got)
                assert len({round(g["size"]) for g in got}) == 1, ("one size", width, got)
    finally:
        server.stop()
