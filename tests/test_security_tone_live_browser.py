"""The Security page of a car that gets live values reads itself again while the doors change (static/livepoll.js) - and the COLOUR of its tile follows: green while
everything is closed, red as soon as a door or a window is open, green again when it is closed. (It stayed green with "Front left door open": the page took over the
words and the picture of the car, but not the state class of the tile, and so the tile looked calm for as long as the page stayed open.)

The pages are the real ones of the app, one for every state of the doors; between them and a real browser stands a small server that says "something changed" and
hands out the page as the app rendered it at that moment (the browser polls a hundred times as fast as it does for a person). Skipped without a browser (tools/cdp.py)."""

import json
import mimetypes
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import connectors, db

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"
FAST = "(function () { var every = window.setInterval; window.setInterval = function (f, ms) { return every.call(window, f, ms === 4000 ? 40 : ms); }; })();"
CLOSED = {"front_left": False, "front_right": False, "rear_left": False, "rear_right": False, "trunk": False}

# (what the car says, the state of the tile, a word of its headline, the state of the lock - the first fact of the tile)
STORY = [
    ({"doors": CLOSED, "locked": True}, "st-ok", "closed", "st-ok"),
    ({"doors": {**CLOSED, "front_left": True}}, "st-warn", "open", "st-ok"),  # ONE door open
    ({"doors": {**CLOSED, "front_left": True, "rear_right": True}}, "st-warn", "open", "st-ok"),  # two
    ({"doors": CLOSED, "locked": False}, "st-ok", "closed", "st-warn"),  # all closed again, the car is unlocked
    ({"doors": {**CLOSED, "trunk": True}, "locked": True}, "st-warn", "open", "st-ok"),
    ({"doors": CLOSED}, "st-ok", "closed", "st-ok"),
]  # fmt: skip


class Server:
    """What the browser talks to: the page as the app rendered it last, and the number that tells that something changed."""

    def __init__(self):
        self.page, self.version, self.missing = "", 0, []
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                path = self.path.split("?")[0]
                if path == "/v/car/live-state":
                    body, kind = json.dumps({"v": owner.version}).encode(), "application/json"
                elif path == "/v/car/security":
                    body, kind = owner.page.encode(), "text/html; charset=utf-8"
                elif path.startswith("/static/") and ".." not in path and (STATIC / path[len("/static/") :]).is_file():
                    file = STATIC / path[len("/static/") :]
                    body, kind = file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream"
                elif path == "/about-logo.svg":  # (the logo of the side bar is an address of the app; here the picture as it is)
                    body, kind = (STATIC / "about-logo.svg").read_bytes(), "image/svg+xml"
                elif path == "/favicon.ico":
                    self.send_response(204)
                    self.end_headers()
                    return
                else:
                    owner.missing.append(path)
                    self.send_error(404)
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

    def show(self, html: str) -> None:
        self.page = html
        self.version += 1

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


def standalone(html: str) -> str:
    """The page of the app without its own scripts and styles, but with the one that is tested, and with the mark that makes it read itself again."""
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    html = re.sub(r"<link\b[^>]*>", "", html)
    html = html.replace("<body", '<body data-live-poll="/v/car/live-state"', 1)
    return html.replace("</body>", '<script src="/static/livepoll.js"></script></body>', 1)


SEEN = """(async function (ms, want, word, chip) {
  var end = Date.now() + ms, last = null;
  while (Date.now() < end) {
    var tile = document.querySelector('.content section.sh'), c = document.querySelector('.content .sh-fact');
    last = { tile: tile ? tile.className : null, title: tile ? tile.querySelector('.sh-title').textContent.trim() : null, chip: c ? c.className : null };
    if (tile && tile.classList.contains(want) && last.title.toLowerCase().includes(word) && (!chip || (c && c.classList.contains(chip)))) { return { ok: true, last: last }; }
    await new Promise(function (resolve) { setTimeout(resolve, 25); });
  }
  return { ok: false, last: last };
})(MS, WANT, WORD, CHIP)"""


def test_the_tile_of_the_security_page_changes_its_colour_with_the_doors(client):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    vid = create_vehicle(client, "Door Car")
    car = slug(vid)

    def render(data):
        with db.tx() as conn:
            connectors.ingest(conn, vid, data, "test")
        return standalone(client.get(f"/v/{car}/security").text)

    server = Server()
    try:
        server.show(render(STORY[0][0]))
        with Browser() as b:
            b.call("Page.addScriptToEvaluateOnNewDocument", source=FAST)
            b.open(f"{server.address}/v/car/security", 1000, 900, settle=0.5)
            for n, (data, tile, word, chip) in enumerate(STORY):
                if n:
                    server.show(render(data))
                end = time.time() + 8
                while True:
                    server.version += 1  # (the first look at the number only takes it as the one to compare with)
                    seen = b.run(
                        SEEN.replace("MS", "300")
                        .replace("WANT", json.dumps(tile))
                        .replace("WORD", json.dumps(word))
                        .replace("CHIP", json.dumps(chip))
                    )
                    if seen["ok"] or time.time() > end:
                        break
                assert seen["ok"], f"step {n}: the tile should be {tile} and say '{word}', the browser has {seen['last']}"
            wrong = [e for e in b.drain() if e["kind"] in ("exception", "console")]
            assert not wrong, wrong
    finally:
        server.stop()


def with_styles(html: str) -> str:
    """As ``standalone``, but the style sheets stay: what moves is a matter of the style sheet."""
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    html = re.sub(r"<link\b(?![^>]*stylesheet)[^>]*>", "", html)
    html = html.replace("<body", '<body data-live-poll="/v/car/live-state"', 1)
    return html.replace("</body>", '<script src="/static/livepoll.js"></script></body>', 1)


CAR = """(function () {
  var svg = document.querySelector('.content .car-top'), rect = svg && svg.querySelector('.ct-shield');
  if (!rect) { return null; }
  return {
    cls: svg.getAttribute('class'), shield: rect.getAttribute('class'), glow: !!svg.querySelector(rect.getAttribute('filter').slice(4, -1)),
    stroke: getComputedStyle(rect).stroke, moves: getComputedStyle(rect).animationName, fade: getComputedStyle(svg).animationName,
    speed: parseFloat(getComputedStyle(rect).animationDuration)
  };
})()"""


def test_an_alarm_that_goes_off_shows_without_a_reload_and_nothing_moves_for_who_wants_it_so(client):
    """armed -> gone off used to keep the green class on the picture while the new glow had another name: no flash and no glow until the page was loaded again."""
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    vid = create_vehicle(client, "Alarm Car")
    car = slug(vid)

    def render(word):
        with db.tx() as conn:
            connectors.ingest(conn, vid, {"alarm_state": word, "doors": CLOSED, "locked": True}, "test")
        return with_styles(client.get(f"/v/{car}/security").text)

    server = Server()
    try:
        server.show(render("armed"))
        with Browser() as b:
            b.call("Page.addScriptToEvaluateOnNewDocument", source=FAST)
            b.open(f"{server.address}/v/car/security", 390, 900, settle=0.5)

            def until(word):
                end = time.time() + 8
                while True:
                    server.version += 1
                    time.sleep(0.15)
                    got = b.run(CAR)
                    if (got and f"al-{word}" in got["cls"].split()) or time.time() > end:
                        assert got and f"al-{word}" in got["cls"].split(), (word, got)
                        return got

            first = b.run(CAR)
            assert first["fade"] == "ct-in" and first["moves"] == "ct-guard" and first["speed"] >= 5 and first["stroke"] == "none", first
            server.show(render("triggered"))
            gone_off = until("triggered")
            assert gone_off["shield"] == "ct-shield triggered" and gone_off["glow"] and gone_off["moves"] == "ct-alarm", gone_off
            assert gone_off["speed"] >= 1 / 3, ("never faster than three flashes a second", gone_off)
            assert gone_off["fade"] == "none", ("a page that is drawn again does not fade the car in again", gone_off)
            server.show(render("armed"))
            assert until("armed")["moves"] == "ct-guard"
            b.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-reduced-motion", "value": "reduce"}])
            for word in ("armed", "triggered"):
                server.show(render(word))
                still = until(word)
                assert still["moves"] == "none" and still["fade"] == "none", still
            wrong = [e for e in b.drain() if e["kind"] in ("exception", "console")]
            assert not wrong, wrong
    finally:
        server.stop()
