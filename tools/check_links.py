#!/usr/bin/env python3
"""EVERY link of every page leads somewhere that answers: the widgets of the Home page, the tiles, the tabs, the More list, the buttons that are links.

  python tools/check_links.py [--base http://localhost:8099] [--max 1500]

Without ``--base`` it starts the app itself on a free port with the made-up demo cars of the screenshots (like tools/pagecheck.py) and a car without data. It opens
the start pages, takes every address it finds (``href``, ``data-href``, ``data-url``, ``data-go``, ``data-link`` and the address of a form that only reads), opens
each of them and the addresses on THOSE pages in turn, and says every address that does not answer with a page: ``a 404 or a 500 on /v/<car>/service, linked from
/v/<car>``. An address that belongs to a function a car has switched off may not be linked at all. The same check runs as a test over the demo cars
(tests/test_links_everywhere.py). Exit code 1 when a link is broken."""

from __future__ import annotations

import argparse
import re
import sys
import urllib.parse
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

ATTRS = ("href", "data-href", "data-url", "data-go", "data-link")
SKIP = re.compile(  # not a page: files, the API, the way out, a flow that leaves the app, or something that changes data when asked for
    r"^/(static|api|mcp|healthz|logout|oauth|auth)(/|$)|/(delete|download|export|backup|restore|archive|calendar\.ics|photo|media|file|files|thumb|icon)(/|\?|$)|\.(zip|pdf|png|jpg|jpeg|gif|webp|svg|mp4|gpx|csv|ics|json)(\?|$)"
)


VARIANT = {
    "page",
    "opage",
    "ap",
    "month",
    "day",
    "edit",
    "add",
    "m",
    "invoice",
    "q",
    "highlight",
    "start",
    "from",
    "to",
    "id",
}  # the same page again: another batch, another day, one entry open


GROUPS = ("service", "papers")  # the Workshop and the Documents: ONE switch for all their pages
SWITCHES = ("trips", "fuel", "security", "map", "report", "appointments", "tires", "stations")
VARIANTS = (  # what a car may have switched off - a link to a switched-off function is a page that is not there (a 404)
    ("everything on", ()),
    ("everything off", (*GROUPS, *SWITCHES)),
    ("Workshop off", ("service",)),
    ("Trips off", ("trips",)),
    ("Fuel off", ("fuel",)),
    ("Documents off", ("papers",)),
    ("Security and map off", ("security", "map")),
    ("Costs off", ("report",)),
    ("Appointments and tyres off", ("appointments", "tires")),
)


class Links(HTMLParser):
    """The internal addresses a page mentions."""

    def __init__(self) -> None:
        super().__init__()
        self.found: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        for name in ATTRS:
            if a.get(name):
                self.found.add(a[name])  # type: ignore[arg-type]
        if tag == "form" and a.get("action") and (a.get("method") or "get").lower() == "get":
            self.found.add(a["action"])  # type: ignore[arg-type]


def internal(raw: str, here: str, base_path: str = "") -> str | None:
    """``/v/car/service?tab=x`` for a link of the app, None for anything else (another site, a mail address, only a fragment, a script)."""
    raw = raw.strip()
    if not raw or raw.startswith(("#", "mailto:", "tel:", "javascript:", "data:", "http://", "https://", "//")):
        return None
    joined = urllib.parse.urljoin(here, raw)
    parts = urllib.parse.urlsplit(joined)
    path = parts.path
    if base_path and path.startswith(base_path):
        path = path[len(base_path) :] or "/"
    if SKIP.search(path):
        return None
    query = [(k, v) for k, v in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if k not in VARIANT]
    return path + (f"?{urllib.parse.urlencode(query)}" if query else "")


def crawl(client, starts: list[str], limit: int = 1500) -> tuple[list[str], int]:
    """``(broken, pages)``: every address that did not answer with a page - and where it was linked from - and how many pages were opened."""
    seen: set[str] = set()
    queue = list(starts)
    sources: dict[str, str] = {s: "(start)" for s in starts}
    broken: list[str] = []
    pages = 0
    while queue and pages < limit:
        path = queue.pop(0)
        if path in seen:
            continue
        seen.add(path)
        res = client.get(path, follow_redirects=False)
        if res.status_code in (307, 308):  # 307/308 is how an OLD address is sent on: no page of the app may still link to one
            broken.append(
                f"{res.status_code} on {path} (an old address, now {res.headers.get('location', '?')}), linked from {sources.get(path, '?')}"
            )
            continue
        hops = 0
        while res.status_code in (301, 302, 303, 307, 308) and hops < 4:
            target = internal(res.headers.get("location", ""), path)
            if target is None:
                break
            res = client.get(target, follow_redirects=False)
            hops += 1
        pages += 1
        if res.status_code >= 400 or res.status_code in (301, 302, 303, 307, 308):
            broken.append(f"{res.status_code} on {path}, linked from {sources.get(path, '?')}")
            continue
        if "text/html" not in res.headers.get("content-type", ""):
            continue
        parser = Links()
        parser.feed(res.text)
        for raw in sorted(parser.found):
            target = internal(raw, path)
            if target and target not in seen and target not in sources:
                sources[target] = path
                queue.append(target)
    return broken, pages


def switch(client, slug: str, key: str, on: bool) -> None:
    """One function of one car on or off - through the same address the switch of the page posts to."""
    path = f"/v/{slug}/modules-group/{key}" if key in GROUPS else f"/v/{slug}/modules/{key}"
    client.post(path, data={"enabled": "1" if on else "0"}, follow_redirects=False)


def crawl_variants(client, slugs: list[str], limit: int, only: tuple[str, ...] = ()) -> tuple[list[str], int]:
    """Every variant of what the cars have switched off, one after the other: ``(broken, pages)``; the variant is named in front of each finding."""
    broken: list[str] = []
    total = 0
    for title, off in VARIANTS:
        if only and title not in only:
            continue
        for slug in slugs:
            for key in off:
                switch(client, slug, key, False)
        starts = ["/", "/vehicles", "/more", "/about"] + [f"/v/{slug}{page}" for slug in slugs for page in ("", "/more")]
        found, pages = crawl(client, list(dict.fromkeys(starts)), limit)
        total += pages
        broken += [f"[{title}] {line}" for line in found]
        for slug in slugs:
            for key in off:
                switch(client, slug, key, True)
    return broken, total


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", help="an app that runs already (default: start one with the demo cars)")
    ap.add_argument("--max", type=int, default=1500)
    args = ap.parse_args()
    import httpx2

    if args.base:
        client = httpx2.Client(base_url=args.base, timeout=60)
        starts = ["/", "/vehicles", "/more", "/about", "/settings/car", "/settings/user", "/settings/system"]
        for slug in re.findall(r"/v/([a-z0-9-]+)", client.get("/vehicles").text):
            starts += [f"/v/{slug}", f"/v/{slug}/more"]
        starts = list(dict.fromkeys(starts))
        broken, pages = crawl(client, starts, args.max)
    else:
        import os
        import subprocess
        import tempfile
        import time

        import check_alignment
        import make_screenshots as ms

        with tempfile.TemporaryDirectory() as tmp:
            data = Path(tmp)
            check_alignment._seed(data, "en")
            port = ms.free_port()
            env = {
                **os.environ,
                "CARASSISTANT_DATA": str(data),
                "CARASSISTANT_DEV": "1",
                "CARASSISTANT_PORT": str(port),
                "CARASSISTANT_DEV_NETWORK_PORT": "8321",
                "PYTHONPATH": str(ROOT / "carassistant" / "app"),
            }
            server = subprocess.Popen([sys.executable, "-m", "carassistant"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                base = f"http://127.0.0.1:{port}"
                ms.wait_for(base + "/healthz")
                import pagecheck

                pagecheck.add_bare_car(base)
                client = httpx2.Client(base_url=base, timeout=60)
                time.sleep(0.5)
                slugs = [ms.DIESEL, ms.EV, ms.COMPACT, pagecheck.BARE_CAR]
                broken, pages = crawl_variants(client, slugs, args.max)
            finally:
                server.terminate()
                server.wait(timeout=10)
    print(f"{pages} pages opened")
    print("\n".join(broken) if broken else "every link of every page leads to a page")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main())
