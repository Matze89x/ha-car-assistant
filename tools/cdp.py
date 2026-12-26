"""A very small Chrome DevTools client (standard library only) for the screenshots that need a click or a photo upload first.

``make_screenshots.py`` takes plain pictures of pages with ``chrome --screenshot``. A picture of the odometer plate turned over, or of the fill-up
form after a receipt was scanned, needs a person to tap and to pick a photo: this starts the same headless Chrome with a debugging port, opens the
page, lets a script do what the person does, and takes the picture.

  with Browser() as b:
      b.open(url, width=500, height=900, scale=2)
      b.run("document.querySelector('button').click()")
      b.wait_for("document.querySelector('.done')")
      b.shot(path, clip=(0, 0, 500, 300))
"""

from __future__ import annotations

import atexit
import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path


def find_chrome() -> str | None:
    """Google Chrome or Chromium: ``CHROME`` (a path), the Mac application, or a program of that name on the path; None when there is none."""
    candidates = [os.environ.get("CHROME") or "", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    candidates += [shutil.which(name) or "" for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")]
    return next((c for c in candidates if c and Path(c).exists()), None)


CHROME = find_chrome() or "chrome"


class _Socket:
    """The client side of a WebSocket: the handshake, masked text frames out, text frames in."""

    def __init__(self, url: str):
        host, _, rest = url.removeprefix("ws://").partition("/")
        name, _, port = host.partition(":")
        self.sock = socket.create_connection((name, int(port)), timeout=60)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(
            (
                f"GET /{rest} HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            ).encode()
        )
        reply = b""
        while b"\r\n\r\n" not in reply:
            reply += self.sock.recv(4096)
        if b" 101 " not in reply.split(b"\r\n", 1)[0]:
            raise RuntimeError("the browser refused the connection")
        self.buffer = reply.split(b"\r\n\r\n", 1)[1]

    def _read(self, n: int) -> bytes:
        while len(self.buffer) < n:
            chunk = self.sock.recv(1 << 20)
            if not chunk:
                raise RuntimeError("the browser closed the connection")
            self.buffer += chunk
        data, self.buffer = self.buffer[:n], self.buffer[n:]
        return data

    def send(self, text: str) -> None:
        payload = text.encode()
        head = bytearray([0x81])
        n = len(payload)
        if n < 126:
            head.append(0x80 | n)
        elif n < 1 << 16:
            head += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            head += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        self.sock.sendall(bytes(head) + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

    def recv(self) -> str:
        message = b""
        while True:
            b0, b1 = self._read(2)
            n = b1 & 0x7F
            if n == 126:
                (n,) = struct.unpack(">H", self._read(2))
            elif n == 127:
                (n,) = struct.unpack(">Q", self._read(8))
            data = self._read(n)
            opcode = b0 & 0x0F
            if opcode == 0x8:
                raise RuntimeError("the browser closed the connection")
            if opcode in (0x1, 0x0):
                message += data
                if b0 & 0x80:
                    return message.decode()


_shared: dict | None = None  # the ONE Chrome of this process (a test worker): started at the first use, ended with the process


def _start_chrome() -> dict:
    """Starts a headless Chrome with its own profile and a debugging port; ``{"proc", "port", "tmp"}`` once it answers. Now and then Chrome does not come up on a
    busy machine (the CI runs many tests at once): a second start is cheap."""
    for _attempt in range(2):
        tmp = Path(tempfile.mkdtemp(prefix="ca-chrome-"))
        port = _free_port()
        proc = subprocess.Popen(
            [
                CHROME,
                "--headless=new",
                "--disable-gpu",
                "--hide-scrollbars",
                "--disable-extensions",
                "--disable-background-networking",
                "--disable-sync",
                "--disable-component-update",
                "--no-default-browser-check",
                "--disable-dev-shm-usage",
                "--mute-audio",
                "--no-first-run",
                *(
                    ["--no-sandbox"] if hasattr(os, "geteuid") and os.geteuid() == 0 else []
                ),  # a root user (a container) cannot use the sandbox
                f"--remote-debugging-port={port}",
                f"--user-data-dir={tmp}",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        end = time.time() + 25
        while time.time() < end and proc.poll() is None:
            try:
                json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/version", timeout=2))
                return {"proc": proc, "port": port, "tmp": tmp}
            except Exception:
                time.sleep(0.3)
        proc.kill()  # it never came up (or died): clean up and try once more
        proc.wait(timeout=10)
        shutil.rmtree(tmp, ignore_errors=True)
    raise RuntimeError("Chrome did not start")


def _stop_chrome(chrome: dict) -> None:
    chrome["proc"].terminate()
    try:
        chrome["proc"].wait(timeout=10)
    except subprocess.TimeoutExpired:
        chrome["proc"].kill()
    time.sleep(0.3)  # Chrome is still writing its profile for a moment
    shutil.rmtree(chrome["tmp"], ignore_errors=True)


def _shared_chrome() -> dict:
    global _shared
    if _shared is None or _shared["proc"].poll() is not None:  # (a Chrome that died is replaced)
        if _shared is not None:
            shutil.rmtree(_shared["tmp"], ignore_errors=True)
        _shared = _start_chrome()
    return _shared


@atexit.register
def _end_shared() -> None:
    global _shared
    if _shared is not None:
        _stop_chrome(_shared)
        _shared = None


class Browser:
    """One browser for one test. By default a tab in its OWN browser context (own cookies and storage, as a fresh profile) of the one Chrome of this process:
    starting a Chrome for every test cost over a second each. ``CA_CHROME_SHARED=0`` starts a Chrome of its own for every ``Browser`` (the old way)."""

    def __init__(self):
        self.next_id = 0
        self.events: list[dict] = []  # what the page reported since the last ``drain``: script errors, console errors, failed requests
        self.own: dict | None = None
        self.context = ""
        if os.environ.get("CA_CHROME_SHARED", "1") == "0":
            self.own = _start_chrome()
            chrome = self.own
        else:
            chrome = _shared_chrome()
        self.port = chrome["port"]
        if self.own is not None:
            self.proc, self.tmp = chrome["proc"], chrome["tmp"]
            pages = json.load(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json", timeout=5))
            page_ws = next(p for p in pages if p.get("type") == "page")["webSocketDebuggerUrl"]
        else:
            version = json.load(urllib.request.urlopen(f"http://127.0.0.1:{self.port}/json/version", timeout=5))
            self.root = _Socket(version["webSocketDebuggerUrl"])
            self.context = self._root_call("Target.createBrowserContext")["browserContextId"]
            target_id = self._root_call("Target.createTarget", url="about:blank", browserContextId=self.context)["targetId"]
            page_ws = f"ws://127.0.0.1:{self.port}/devtools/page/{target_id}"
        self.ws = _Socket(page_ws)
        self.call("Page.enable")
        for domain in ("Runtime", "Network", "Log"):
            self.call(f"{domain}.enable")
        # A phone has no scrollbar that takes room from the page. The Chrome of the CI (Linux) shows one of 15 px although --hide-scrollbars is given, so every layout
        # was measured 15 px narrower there than on a Mac (a 375 px phone as 360): hide them for real - with the command, and (for a Chrome that ignores it) with the style.
        try:
            self.call("Emulation.setScrollbarsHidden", hidden=True)
        except Exception:  # (a Chrome without the command: the style below does it)
            pass
        self.call(
            "Page.addScriptToEvaluateOnNewDocument",  # (it runs before the page has an <html> element: wait for it)
            source=(
                "(function(){function add(){if(document.getElementById('ca-no-scrollbar')){return;}var s=document.createElement('style');s.id='ca-no-scrollbar';"
                "s.textContent='html{scrollbar-width:none}::-webkit-scrollbar{display:none}';(document.head||document.documentElement).appendChild(s);}"
                "if(document.documentElement){add();}else{new MutationObserver(function(m,o){if(document.documentElement){o.disconnect();add();}}).observe(document,{childList:true});}})()"
            ),
        )
        if os.environ.get(
            "CA_CHROME_CPU_THROTTLE"
        ):  # e.g. 6: Chrome runs six times slower - to find the timing problems of a slow machine (the CI) here
            self.call("Emulation.setCPUThrottlingRate", rate=float(os.environ["CA_CHROME_CPU_THROTTLE"]))

    def __enter__(self) -> Browser:
        return self

    def __exit__(self, *exc) -> None:
        self.close()

    def _root_call(self, method: str, **params):
        """A command to the browser itself (not to the page): the contexts and the tabs."""
        self.root_id = getattr(self, "root_id", 0) + 1
        self.root.send(json.dumps({"id": self.root_id, "method": method, "params": params}))
        while True:
            reply = json.loads(self.root.recv())
            if reply.get("id") == self.root_id:
                if "error" in reply:
                    raise RuntimeError(f"{method}: {reply['error']}")
                return reply.get("result", {})

    def close(self) -> None:
        if self.own is not None:
            _stop_chrome(self.own)
            self.own = None
            return
        if self.context:  # the context goes with its tab, its cookies and its storage
            try:
                self._root_call("Target.disposeBrowserContext", browserContextId=self.context)
            except Exception:  # (the Chrome is already gone: nothing to clean up)
                pass
            self.context = ""
        for sock in (getattr(self, "ws", None), getattr(self, "root", None)):
            try:
                sock.sock.close()  # type: ignore[union-attr]
            except Exception:
                pass

    def call(self, method: str, **params):
        self.next_id += 1
        self.ws.send(json.dumps({"id": self.next_id, "method": method, "params": params}))
        while True:
            reply = json.loads(self.ws.recv())
            if reply.get("id") == self.next_id:
                if "error" in reply:
                    raise RuntimeError(f"{method}: {reply['error']}")
                return reply.get("result", {})
            if "method" in reply:
                self.events.append(reply)

    def drain(self) -> list[dict]:
        """Everything the page has reported since the last call, as plain facts: ``{"kind": "exception" | "console" | "failed" | "http" | "csp", "text": ...}``."""
        time.sleep(0.05)
        try:  # pick up what is still on its way (the socket is only read while a call waits)
            self.call("Runtime.evaluate", expression="1")
        except RuntimeError:
            pass
        out = []
        for e in self.events:
            m, p = e.get("method", ""), e.get("params", {})
            if m == "Runtime.exceptionThrown":
                d = p.get("exceptionDetails", {})
                out.append(
                    {"kind": "exception", "text": (d.get("exception", {}).get("description") or d.get("text", "")).splitlines()[0][:200]}
                )
            elif m == "Runtime.consoleAPICalled" and p.get("type") in ("error", "assert"):
                out.append(
                    {"kind": "console", "text": " ".join(str(a.get("value", a.get("description", ""))) for a in p.get("args", []))[:200]}
                )
            elif m == "Network.loadingFailed" and not p.get("canceled"):
                out.append({"kind": "failed", "text": f"{p.get('errorText', '')} {p.get('requestId', '')}"})
            elif m == "Network.responseReceived" and p.get("response", {}).get("status", 0) >= 400:
                out.append({"kind": "http", "text": f"{p['response']['status']} {p['response']['url']}"})
            elif m == "Log.entryAdded" and p.get("entry", {}).get("level") == "error":
                out.append(
                    {
                        "kind": "csp" if "Content Security Policy" in p["entry"].get("text", "") else "console",
                        "text": p["entry"].get("text", "")[:200],
                    }
                )
        self.events = []
        # A map tile that OpenStreetMap could not deliver (a busy or missing network) is answered 502 by the tile proxy (tiles_web.py, tested in test_tiles.py):
        # that is the network, not the page - the failed request and the console line the browser writes for it (one each, without an address) are left out
        tiles = [e for e in out if e["kind"] == "http" and e["text"].startswith("502 ") and "/tiles/" in e["text"]]
        if tiles:
            skip = len(tiles)
            kept = []
            for e in out:
                if e in tiles:
                    continue
                if skip and e["kind"] == "console" and "status of 502" in e["text"]:
                    skip -= 1
                    continue
                kept.append(e)
            out = kept
        return out

    def open(self, url: str, width: int, height: int, scale: int = 1, settle: float = 2.5) -> None:
        # CA_SCROLLBAR_PX=15: every page opens that much narrower - how the layouts look in a desktop browser WITH a scrollbar of 15 px (and how the CI saw them
        # before the scrollbars were hidden: a 375 px phone was a 360 px one there). A harder test of the small-phone layouts; never set in the tests themselves.
        width -= int(os.environ.get("CA_SCROLLBAR_PX", "0"))
        self.call("Emulation.setDeviceMetricsOverride", width=width, height=height, deviceScaleFactor=scale, mobile=False)
        self.run("window.__leaving = true")  # a mark on the page we leave: the new one has none
        went = self.call("Page.navigate", url=url)
        new_page = bool(went.get("loaderId")) and not went.get("errorText")  # (a jump inside the page, or a download, keeps the old one)
        if not new_page:
            time.sleep(0.2)
        ready = "!window.__leaving && document.readyState === 'complete'" if new_page else "document.readyState === 'complete'"
        end = time.time() + 20
        while time.time() < end:
            try:
                if self.run(ready):
                    break
            except RuntimeError:  # the old page is being taken down under the question
                pass
            time.sleep(0.05)
        time.sleep(settle)  # the scripts and the first animations

    def run(self, js: str):
        """Run a script in the page (a promise is awaited); the value it returns comes back."""
        res = self.call("Runtime.evaluate", expression=js, awaitPromise=True, returnByValue=True)
        if "exceptionDetails" in res:
            raise RuntimeError(res["exceptionDetails"].get("exception", {}).get("description", "script failed"))
        return res["result"].get("value")

    def wait_for(self, js: str, seconds: float = 40) -> None:
        end = time.time() + seconds
        while time.time() < end:
            try:
                if self.run(f"!!({js})"):
                    return
            except RuntimeError as err:
                if "TypeError" not in str(
                    err
                ):  # a page that is just being replaced has no body yet: wait on; any other script error is real
                    raise
            time.sleep(0.05)
        raise RuntimeError(f"timed out waiting for: {js}")

    def shot(self, path: Path, clip: tuple[float, float, float, float] | None = None, scale: float | None = None) -> None:
        """The visible page as PNG; ``clip`` is (x, y, width, height) in page pixels."""
        params: dict = {"format": "png"}
        if clip:
            params["clip"] = {"x": clip[0], "y": clip[1], "width": clip[2], "height": clip[3], "scale": scale or 1}
        data = self.call("Page.captureScreenshot", **params)["data"]
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_bytes(base64.b64decode(data))


def upload_script(selector: str, data: bytes, name: str, mime: str) -> str:
    """A script that puts a file into a file input the way a person picking a photo does (the page's own change handler runs)."""
    b64 = base64.b64encode(data).decode()
    return (
        "(function(){var b=atob('" + b64 + "'),a=new Uint8Array(b.length);for(var i=0;i<b.length;i++){a[i]=b.charCodeAt(i);}"
        "var dt=new DataTransfer();dt.items.add(new File([a],'" + name + "',{type:'" + mime + "'}));"
        "var el=document.querySelector('" + selector + "');el.files=dt.files;el.dispatchEvent(new Event('change',{bubbles:true}));})()"
    )


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]
