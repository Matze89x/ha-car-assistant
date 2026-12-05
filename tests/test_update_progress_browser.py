"""The bar of the update window on a real browser (static/app.js, templates/_addon_cards.html): *Update now* stays on the page, the buttons give way to a bar that
says how far the update is - as the server says it, stage by stage and with the bytes that have come - the window cannot be closed while it works, and when the
update is over the page is read again with its message. At the width of a phone nothing runs out of the screen.

The page is the real one of the app, with the real update window of a package; between it and the browser stands a small server that plays the update with the real
``updprogress`` (the numbers and the words are the ones the app would send). Skipped without a browser (tools/cdp.py).

Nothing in here runs by the clock. The page asks how far the update is only every 0.4 s, and the test looks at it through a browser that may be busy with a lot else (a
full check runs many things at once): an update that played every word for a third of a second lost a word now and then. So the update that is played WAITS: for every
word until the page has shown it (the test tells the server what it saw), a failing one in the middle of the download until the test lets it fail, and the page that is
read again after it until the test has looked at the window. A test that never looks does not hang: after ``Server.PATIENCE`` seconds the update goes on and the asserts
say what was not seen."""

import json
import mimetypes
import re
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from tests.test_update_window import LOG, REPO, _car, _offer, _pk

from carassistant import i18n, sources, updprogress

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

# What the person sees while it runs: sampled every moment, from the page itself.
LOOK = """JSON.stringify((function () {
  var dlg = document.querySelector('dialog.upd-dlg'), box = dlg.querySelector('.upd-prog'), meter = box.querySelector('[role=progressbar]');
  var bar = dlg.querySelector('.form-bar'), x = dlg.querySelector('.vsw-x'), fill = box.querySelector('.bar-fill');
  var visible = function (e) { var r = e.getBoundingClientRect(); return getComputedStyle(e).display !== 'none' && r.width > 0 && r.height > 0; };
  return {
    open: dlg.open, busy: dlg.hasAttribute('data-busy'), shown: !box.hidden && visible(box),
    pct: Number(meter.getAttribute('aria-valuenow')), width: fill.style.width,
    label: box.querySelector('.upd-prog-label').textContent, number: box.querySelector('.upd-prog-pct').textContent,
    detail: box.querySelector('.upd-prog-detail').textContent, state: box.getAttribute('data-state'), live: box.hasAttribute('data-live'),
    buttons: visible(bar), close: getComputedStyle(x).pointerEvents,
    side: document.documentElement.scrollWidth > window.innerWidth + 1,
    out: dlg.scrollWidth > dlg.clientWidth + 1 || box.getBoundingClientRect().right > dlg.getBoundingClientRect().right + 1
  };
})())"""


class Server:
    """The app, as far as the window needs it: the page, the static files, the update that is played and the answers about how far it is."""

    PATIENCE = 15  # seconds the update waits for the test before it goes on without it

    def __init__(self, page: str, slug: str, pk: int, ok: bool = True):
        self.page, self.slug, self.pk, self.ok = page, slug, pk, ok
        self.done = threading.Event()  # the update has been answered
        self.stopped = threading.Event()  # the test is over: nothing waits any more
        self.fail = threading.Event()  # a failing update stands still in the middle of the download until this is set
        self.reread = threading.Event()  # the page that is read again after a failing update is held back until this is set
        self.unseen: list[tuple[str, str]] = []  # the words the page did not show in time: (label, detail)
        self._shown: list[tuple[str, str]] = []
        self._looked = threading.Condition()
        if ok:
            self.reread.set()  # (an update that works is simply read again)
        owner = self
        t = i18n.translator("en")

        def numbers(value, digits=0):
            return f"{value:.{digits}f}"

        class Handler(BaseHTTPRequestHandler):
            def reply(self, status: int, body: bytes, kind: str):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                path = self.path.split("?")[0]
                if path == f"/v/{owner.slug}/plugins":
                    if "m=" in urlsplit(self.path).query:  # the page that is read again when the update is over
                        owner.reread.wait(owner.PATIENCE)
                    self.reply(200, owner.page.encode(), "text/html; charset=utf-8")
                elif path == f"/v/{owner.slug}/integrations/{owner.pk}/update-progress":
                    run = parse_qs(urlsplit(self.path).query).get("run", [""])[0]
                    answer = updprogress.describe(updprogress.read(owner.pk, updprogress.token_of(run)), t, numbers)
                    self.reply(200, json.dumps(answer).encode(), "application/json")
                elif path.startswith("/static/") and ".." not in path and (STATIC / path[len("/static/") :]).is_file():
                    file = STATIC / path[len("/static/") :]
                    self.reply(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")
                elif path == "/favicon.ico":
                    self.reply(204, b"", "image/x-icon")
                else:
                    self.reply(404, b"", "text/plain")

            def do_POST(self):
                if self.path != f"/v/{owner.slug}/integrations/{owner.pk}/update" or self.headers.get("X-Requested-With") != "fetch":
                    self.reply(400, b"", "text/plain")
                    return
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                pk = owner.pk
                token = updprogress.token_of(self.headers.get("X-Update-Run"))
                run = updprogress.begin(pk, updprogress.plan_for(True, False), token)
                for name, fraction, got, total in (
                    ("read", 0, None, None),
                    ("download", 0.5, 5_000_000, 10_000_000),
                    ("download", 1.0, 10_000_000, 10_000_000),
                    ("check", 0, None, None),
                    ("save", 0, None, None),
                ):
                    run.stage(name, fraction, got, total)
                    if owner.ok:
                        said = updprogress.describe(updprogress.read(pk, token), t, numbers)
                        owner.wait_shown(said["label"], said["detail"])  # every word is played until the page has shown it
                    elif name == "download" and fraction == 0.5:
                        # the test looks at the window while it works: the update stands still here until the test lets it fail
                        owner.fail.wait(owner.PATIENCE)
                        break
                run.finish(owner.ok)
                to = f"/v/{owner.slug}/plugins?m=" + ("addon.updated" if owner.ok else "err.src_net")
                self.reply(200, json.dumps({"to": to, "ok": owner.ok}).encode(), "application/json")
                owner.done.set()

            def log_message(self, *_args):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.address = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def looked(self, sample: dict) -> None:
        """The test says what the page showed at one look."""
        with self._looked:
            self._shown.append((sample["label"], sample["detail"]))
            self._looked.notify_all()

    def wait_shown(self, label: str, detail: str) -> None:
        """The update waits until the page has shown this word with these bytes; one that does not come in ``PATIENCE`` seconds is written down in ``unseen``."""
        with self._looked:
            seen = self._looked.wait_for(lambda: (label, detail) in self._shown or self.stopped.is_set(), self.PATIENCE)
        if not seen:
            self.unseen.append((label, detail))

    def stop(self) -> None:
        self.stopped.set()  # nothing waits for a test that is over
        self.fail.set()
        self.reread.set()
        with self._looked:
            self._looked.notify_all()
        self.httpd.shutdown()
        self.httpd.server_close()


def standalone(html: str) -> str:
    """The page of the app with its own script (and nothing else of the scripts)."""
    html = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    return html.replace("</body>", '<script src="/static/app.js"></script></body>', 1)


@pytest.fixture()
def fake_source(monkeypatch):
    state = {"files": dict(REPO)}

    def fake_http(url, headers, check_host, limit=0):
        for path, text in state["files"].items():
            if url.endswith("/" + path):
                return text.encode()
        raise sources.SourceError("err.src_missing")

    monkeypatch.setattr(sources, "_http", fake_http)
    return state


@pytest.fixture()
def window(client, fake_source):
    """The real page of a car with a package that has an update (``page``, ``slug``, ``pk``)."""
    car = _car(client)
    client.post(f"/sources/{car.sid}/refresh", data={"kind": "plugin"})
    client.post(f"/v/{car.vid}/packages/{car.sid}/plugin/demo-one/install")
    _offer(client, fake_source, car.sid, "2.0", LOG)
    return standalone(client.get(f"/v/{car.slug}/plugins").text), car.slug, _pk(car.vid)


def _run(b, server, slug, pk, width, lag=0.0):
    """Open the window and press *Update now*; the samples of what the person sees until the page has been read again. ``lag``: every look takes that much
    longer (a machine that has a lot to do) - the update waits for the looks, so no word is lost."""
    b.open(f"{server.address}/v/{slug}/plugins", width, 900, settle=0.6)
    b.run(f"document.querySelector('[data-open=\"upd-{pk}\"]').click()")
    b.wait_for("document.querySelector('dialog.upd-dlg').open", seconds=5)
    before = json.loads(b.run(LOOK))
    b.run("document.querySelector('dialog.upd-dlg .form-bar .primary').click()")
    samples = []
    end = time.time() + 60
    while time.time() < end:
        if "m=" in (b.run("location.search") or ""):
            break
        try:
            sample = json.loads(b.run(LOOK))
        except RuntimeError:  # the page is being read again
            break
        samples.append(sample)
        server.looked(sample)
        time.sleep(0.03 + lag)
    return before, samples


@pytest.mark.parametrize(("width", "lag"), [(320, 0.0), (1000, 0.0), (1000, 1.0)], ids=["320", "1000", "1000-slow"])
def test_the_bar_follows_the_update_and_the_page_is_read_again_when_it_is_over(window, width, lag):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    page, slug, pk = window
    server = Server(page, slug, pk)
    try:
        with Browser() as b:
            before, samples = _run(b, server, slug, pk, width, lag)
            assert (
                before["open"] and not before["shown"] and before["buttons"] and not before["busy"]
            )  # the window is as it was: the bar waits
            assert samples, "the page did not stay"
            # every word of the update came to the window, however slow the looks
            assert not server.unseen, f"the page did not show: {server.unseen}"
            running = [s for s in samples if s["shown"]]
            assert running and all(
                s["open"] and s["busy"] and not s["buttons"] and s["close"] == "none" for s in running
            )  # the buttons gave way; it cannot be closed
            counted = [s["pct"] for s in running]
            assert counted == sorted(counted), counted  # it never goes back
            assert any(s["live"] for s in running)  # a light runs over the bar while it works
            words = {s["label"] for s in running}
            assert {"Reading the new version", "Loading the package", "Checking and unpacking the files", "Saving"} <= words, words
            mid = next(s for s in running if s["detail"])  # the bytes that have come
            assert mid["detail"] == "5.0 of 10.0 MB" and mid["number"] == f"{mid['pct']} %" and mid["width"] == f"{mid['pct']}%"
            assert "10.0 of 10.0 MB" in {s["detail"] for s in running}  # ... up to the last
            assert not any(s["side"] or s["out"] for s in running), "something runs out of the window"
            server.done.wait(5)
            b.wait_for("location.search.indexOf('m=addon.updated') >= 0", seconds=8)  # read again, with its message
            assert b.run("location.pathname") == f"/v/{slug}/plugins"
    finally:
        server.stop()


def test_the_window_stays_open_when_escape_is_pressed_while_it_works_and_a_failure_shows_in_red(window):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    page, slug, pk = window
    server = Server(page, slug, pk, ok=False)
    try:
        with Browser() as b:
            b.open(f"{server.address}/v/{slug}/plugins", 390, 900, settle=0.6)
            b.run(f"document.querySelector('[data-open=\"upd-{pk}\"]').click()")
            b.wait_for("document.querySelector('dialog.upd-dlg').open", seconds=5)
            b.run("document.querySelector('dialog.upd-dlg .form-bar .primary').click()")
            b.wait_for("document.querySelector('.upd-prog .upd-prog-detail').textContent", seconds=10)  # it works now - and stands still
            b.call("Input.dispatchKeyEvent", type="keyDown", key="Escape", code="Escape", windowsVirtualKeyCode=27)
            b.call("Input.dispatchKeyEvent", type="keyUp", key="Escape", code="Escape", windowsVirtualKeyCode=27)
            time.sleep(0.1)
            assert b.run("document.querySelector('dialog.upd-dlg').open") is True  # Escape did not close it
            server.fail.set()  # now it fails
            b.wait_for("document.querySelector('.upd-prog').getAttribute('data-state') === 'failed'", seconds=8)
            failed = json.loads(b.run(LOOK))  # (the page is held back: it is not read again before the test has looked)
            assert failed["label"] == "The update did not finish." and failed["pct"] < 100 and failed["state"] == "failed"
            server.reread.set()
            b.wait_for("location.search.indexOf('m=err.src_net') >= 0", seconds=8)  # the page says what went wrong
    finally:
        server.stop()
