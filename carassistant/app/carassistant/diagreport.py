"""The diagnosis report: the entries of ``diag`` as ONE text that a person can look at and send (docs/diagnosis.md).

The recorder (``diag.py``) keeps nothing that says where a car is or who someone is. This module makes the second line of defence for the text that did get in
(a line of a log, a warning with a name in it) and builds the report:

* **Names** - what the database knows (the names, plates, numbers and slugs of the cars, the names of the people, the entities of Home Assistant, the
  address of the app from outside, the values a plugin was given as settings, the names of places) is looked up in the text and replaced: the cars are ``car1``,
  ``car2`` (in the order of their numbers), the people ``user1``. A text a PLUGIN sent has every number of more than three digits and every decimal number
  replaced by ``#`` as well (positions, odometer readings, times and phone numbers are numbers).
* **Patterns** - positions, e-mail addresses, addresses of the web (only the kind of host stays), numbers of a network, long keys, the number of a car
  (VIN), a plate written in the usual way, a path with a user's name.
* **Times** are counted back from the moment the report was made (``T-01:30:00``): no clock time and no date is in it.

Nothing here reads a position or writes anything but the text; the report is built when somebody asks for it."""

from __future__ import annotations

import json
import re
import sqlite3
import time
from collections import Counter, defaultdict
from urllib.parse import urlsplit

from . import config, db, diag

_COMMON = {"true", "false", "none", "null", "on", "off", "yes", "no", "debug", "info", "metric", "auto", "default", "enabled", "disabled"}
_KEYWORDS = re.compile(r"user|name|mail|pass|token|secret|key|vin|plate|account|address|city|street|phone|lat|lon|pin|code|id$", re.I)
_URL = re.compile(r"https?://[^\s\"'<>)\]]+", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_IPV6 = re.compile(r"(?<![\w:])(?:[0-9a-fA-F]{1,4}:){3,7}[0-9a-fA-F]{0,4}(?![\w:])|(?<![\w:])[0-9a-fA-F:]*::[0-9a-fA-F:]*(?![\w:])")
_COORD = re.compile(r"(?<![\w.])-?\d{1,3}\.\d{3,}(?![\w])")
_VIN = re.compile(r"\b[A-HJ-NPR-Z0-9]{17}\b")
_PLATE = re.compile(r"\b[A-ZÄÖÜ]{1,3}[ -][A-Z]{1,2} ?\d{1,4}[EH]?\b")
_BEARER = re.compile(r"(?i)\b(bearer|basic)\s+[\w.~+/=-]+")
_KEY = re.compile(r"\b[A-Za-z0-9_-]{24,}\b")
_ENTITY = re.compile(
    r"\b(?:sensor|binary_sensor|device_tracker|person|zone|number|input_number|input_text|input_boolean|input_select|switch|lock|climate|cover|light|select|button|"
    r"weather|sun|camera|fan|media_player|vacuum|automation|script|scene|update|text|event)\.[a-z0-9_]+\b"
)
_PATH = re.compile(r"(?:/Users|/home|C:\\Users)[/\\][^\s/\\]+")
_LONG = re.compile(r"\b\d{6,}\b")
_DECIMAL = re.compile(r"-?\d+\.\d+")
_BIG = re.compile(r"\b\d{4,}\b")
_NUMBERS = re.compile(r"\d+")


class Scrub:
    """Replaces what is private in a text."""

    def __init__(self, known: dict[str, str] | None = None):
        words = sorted((known or {}), key=len, reverse=True)
        self.known = known or {}
        self._known = (
            re.compile("(?<![A-Za-z0-9])(?:" + "|".join(re.escape(w) for w in words) + ")(?![A-Za-z0-9])", re.I) if words else None
        )

    def text(self, text: object, plugin_text: bool = False) -> str:
        out = str(text if text is not None else "")
        if self._known is not None:
            out = self._known.sub(
                lambda m: self.known.get(m.group(0)) or self.known.get(m.group(0).lower()) or self._lookup(m.group(0)), out
            )
        out = _URL.sub(lambda m: f"<url {diag.host_label(m.group(0))}>", out)
        out = _BEARER.sub(r"\1 <token>", out)
        out = _EMAIL.sub("<email>", out)
        out = _IPV6.sub("<ip>", out)
        out = _IPV4.sub("<ip>", out)
        out = _ENTITY.sub("<entity>", out)
        out = _PATH.sub("<path>", out)
        out = _VIN.sub("<vin>", out)
        out = _PLATE.sub("<plate>", out)
        out = _KEY.sub("<key>", out)
        out = _COORD.sub("<number>", out)
        out = _LONG.sub("<number>", out)
        if plugin_text:
            out = _DECIMAL.sub("#.#", out)
            out = _BIG.sub("#", out)
        return out

    def _lookup(self, found: str) -> str:
        for word, token in self.known.items():
            if word.lower() == found.lower():
                return token
        return "<private>"


def shape(text: str) -> str:
    """A text with its numbers taken out - what two lines have in common when they only differ in a number (to count them together)."""
    return _NUMBERS.sub("#", text)


def _add(known: dict[str, str], value: object, token: str, minimum: int = 3) -> None:
    text = str(value or "").strip()
    if len(text) >= minimum and text.lower() not in _COMMON:
        known.setdefault(text, token)


def known_secrets(conn: sqlite3.Connection) -> tuple[dict[str, str], dict[int, str], list[dict]]:
    """``(text -> what stands instead, vehicle id -> mark of the car, the cars with their plugins)``."""
    known: dict[str, str] = {}
    cars: dict[int, str] = {}
    overview: list[dict] = []
    for n, row in enumerate(conn.execute("SELECT id, name, plate, vin, slug, fuel_type FROM vehicles ORDER BY id"), 1):
        mark = f"car{n}"
        cars[row["id"]] = mark
        overview.append({"mark": mark, "fuel": row["fuel_type"] or "?", "id": row["id"], "plugins": []})
        _add(known, row["name"], mark)
        _add(known, row["slug"], mark)
        plate = str(row["plate"] or "").strip()
        for variant in {
            plate,
            plate.replace(" ", ""),
            plate.replace("-", ""),
            plate.replace(" ", "").replace("-", ""),
            plate.replace("-", " "),
        }:
            _add(known, variant, "<plate>", 4)
        _add(known, row["vin"], "<vin>", 6)
    for n, row in enumerate(conn.execute("SELECT username, display_name, handle FROM users ORDER BY id"), 1):
        for value in (row["username"], row["display_name"], row["handle"]):
            _add(known, value, f"user{n}")
    entities = [r["entity"] for r in conn.execute("SELECT DISTINCT entity FROM ha_bindings")]
    for n, entity in enumerate(entities, 1):
        _add(known, entity, f"entity{n}", 4)
        _add(known, entity.partition(".")[2], f"entity{n}", 6)
    external = config.external_url() or ""
    if external:
        _add(known, external, "<external-address>", 5)
        _add(known, urlsplit(external).hostname, "<external-address>", 4)
    for row in conn.execute("SELECT vehicle_id, addon_id, manifest, settings FROM vehicle_addons ORDER BY id"):
        try:
            version = str((json.loads(row["manifest"]) or {}).get("version", "?"))
        except ValueError:
            version = "?"
        for car in overview:
            if car["id"] == row["vehicle_id"]:
                car["plugins"].append(f"{row['addon_id']} {version}")
        try:
            values = json.loads(row["settings"] or "{}")
        except ValueError:
            values = {}
        if isinstance(values, dict):
            for key, value in values.items():
                if isinstance(value, str) and (_KEYWORDS.search(str(key)) or re.search(r"[\d@._-]", value)):
                    _add(known, value, "<setting>", 5 if not _KEYWORDS.search(str(key)) else 4)
    try:
        for row in conn.execute("SELECT * FROM place_names LIMIT 5000"):
            for value in dict(row).values():
                if isinstance(value, str) and not re.fullmatch(r"[\d.\-,:\s]+", value):
                    _add(known, value, "<place>", 4)
    except sqlite3.Error:
        pass
    return known, cars, overview


# ------------------------------------------------------------------ the report


def _rel(now: float, ts: float) -> str:
    seconds = round(now - ts)
    sign = "-" if seconds >= 0 else "+"
    seconds = abs(seconds)
    return f"T{sign}{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def _pct(values: list[float], share: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round(share * (len(ordered) - 1)))]


def _table(rows: list[list], head: list[str]) -> list[str]:
    cells = [[str(c) for c in r] for r in rows]
    widths = [max(len(h), *(len(r[i]) for r in cells)) if cells else len(h) for i, h in enumerate(head)]
    line = lambda parts: "  " + "  ".join(p.ljust(widths[i]) if i == 0 else p.rjust(widths[i]) for i, p in enumerate(parts))  # noqa: E731
    return [line(head), "  " + "  ".join("-" * w for w in widths), *(line(r) for r in cells)]


def _window_label(minutes: int) -> str:
    return f"{minutes // 60} h" if minutes >= 60 and minutes % 60 == 0 else f"{minutes} min"


def build(minutes: int, now: float | None = None) -> str:
    """The report of the last ``minutes`` as plain text."""
    minutes = minutes if minutes in diag.WINDOWS else 60
    now = now or time.time()
    rows = diag.rows_since(minutes)
    try:
        with db.tx() as conn:
            known, cars, overview = known_secrets(conn)
    except sqlite3.Error:
        known, cars, overview = {}, {}, []
    scrub = Scrub(known)
    car = lambda vid: cars.get(vid, "car?")  # noqa: E731
    by_kind: dict[str, list] = defaultdict(list)
    for ts, kind, data in rows:
        by_kind[kind].append((ts, data))

    out: list[str] = []
    add = out.append
    add("Car Assistant - diagnosis report")
    add("=" * 32)
    add(f"Version   : {config.app_version()}")
    add(
        f"Window    : the last {_window_label(minutes)}; times are counted back from the moment this report was made (T-01:30:00 = 90 minutes before)"
    )
    if rows:
        add(f"Recorded  : {len(rows)} entries, from {_rel(now, rows[0][0])} to {_rel(now, rows[-1][0])}")
    else:
        add("Recorded  : nothing in this window (the recording was switched off, or nothing happened yet)")
    add(
        "Cleaned   : no position (only distances), no names (cars are car1.., people user1..), no plates or VIN, no addresses, e-mails, keys or tokens;"
    )
    add("            the words of a plugin have their numbers taken out. Plugin ids and versions stay as they are.")
    add("Cars      : " + ("; ".join(f"{c['mark']} {c['fuel']} [{', '.join(c['plugins']) or 'no plugin'}]" for c in overview) or "none"))
    starts = [(ts, d) for ts, d in by_kind.get("sys", []) if d.get("ev") == "start"]
    if starts:
        add("Starts    : " + ", ".join(f"{_rel(now, ts)} {d.get('ver', '')}" for ts, d in starts[-6:]))
    add("")

    # --- requests
    requests = by_kind.get("req", [])
    plain = [d for _ts, d in requests if d.get("k") != "stream"]
    add(f"== Pages and calls by route ({len(requests)} requests) ==")
    if plain:
        groups: dict[str, list[dict]] = defaultdict(list)
        for d in plain:
            groups[f"{d.get('m', '?')} {d.get('r', '?')}"].append(d)
        table = []
        for name, items in sorted(groups.items(), key=lambda kv: -sum(i.get("ms", 0) for i in kv[1]))[:40]:
            times = [i.get("ms", 0) for i in items]
            table.append(
                [
                    name,
                    len(items),
                    sum(1 for i in items if i.get("st", 0) >= 500),
                    sum(1 for i in items if 400 <= i.get("st", 0) < 500),
                    f"{_pct(times, 0.5):.0f}",
                    f"{_pct(times, 0.95):.0f}",
                    f"{max(times):.0f}",
                    f"{sum(i.get('tx', 0) for i in items) / len(items):.1f}",
                    f"{sum(i.get('dbms', 0) for i in items) / len(items):.0f}",
                    sum(1 for i in items if i.get("w")),
                ]
            )
        out += _table(table, ["route", "n", "5xx", "4xx", "p50 ms", "p95 ms", "max ms", "db units", "db ms", "wrote"])
        add(
            "  (sorted by the time they took altogether; 'db units' and 'db ms' are per request on average, 'wrote' counts the requests that changed something)"
        )
        slow = sorted(plain, key=lambda d: -d.get("ms", 0))[:10]
        add("")
        add("Slowest requests:")
        stamp = {id(d): ts for ts, d in requests}
        for d in slow:
            add(
                f"  {_rel(now, stamp.get(id(d), now))}  {d.get('m')} {d.get('r')} -> {d.get('st')}  {d.get('ms'):.0f} ms (database {d.get('dbms', 0):.0f} ms in {d.get('tx', 0)} units)"
            )
    streams = Counter(d.get("r") for _ts, d in requests if d.get("k") == "stream")
    if streams:
        add("")
        add("Long-lived connections (live updates): " + ", ".join(f"{r} x{n}" for r, n in streams.items()))
    failed = Counter((f"{d.get('m')} {d.get('r')}", d.get("st")) for _ts, d in requests if d.get("st", 0) >= 400 or d.get("st") == 0)
    if failed:
        add("")
        add("Requests that failed:")
        for (route, status), n in failed.most_common(25):
            add(f"  {n:5d} x  {route} -> {status}")
    add("")

    # --- database
    add("== Database: units of work by place in the code ==")
    sites: dict[str, list[float]] = defaultdict(lambda: [0, 0.0, 0.0, 0, 0])
    for _ts, d in by_kind.get("dbsite", []):
        s = sites[d.get("site", "?")]
        s[0] += d.get("n", 0)
        s[1] += d.get("ms", 0)
        s[2] = max(s[2], d.get("max", 0))
        s[3] += d.get("w", 0)
        s[4] += d.get("f", 0)
    if sites:
        table = [
            [name, int(s[0]), f"{s[1]:.0f}", f"{s[1] / s[0]:.1f}" if s[0] else "0", f"{s[2]:.0f}", int(s[3]), int(s[4])]
            for name, s in sorted(sites.items(), key=lambda kv: -kv[1][1])[:30]
        ]
        out += _table(table, ["place", "units", "total ms", "avg ms", "max ms", "wrote", "failed"])
    else:
        add("  (nothing)")
    slow_tx = by_kind.get("dbtx", [])
    if slow_tx:
        add("")
        add(f"Slow or failed units (more than {diag.SLOW_TX_MS:.0f} ms, or an error):")
        for ts, d in sorted(slow_tx, key=lambda e: -e[1].get("ms", 0))[:25]:
            add(
                f"  {_rel(now, ts)}  {d.get('site')}  {d.get('ms')} ms  rows changed {d.get('w', 0)}"
                + (f"  ERROR {d['err']}" if d.get("err") else "")
            )
    add("")

    # --- warnings and errors
    add("== Warnings and errors of the log of the add-on ==")
    logs = by_kind.get("log", [])
    if logs:
        grouped: dict[tuple, list] = {}
        for ts, d in logs:
            text = scrub.text(d.get("msg", ""))
            key = (d.get("lvl"), d.get("lg"), shape(text)[:160])
            g = grouped.setdefault(key, [0, ts, ts, text, d.get("exc")])
            g[0] += 1 + int(d.get("rep", 0) or 0)
            g[2] = ts
        for (level, logger, _shape), (n, first, last, text, exc) in sorted(grouped.items(), key=lambda kv: -kv[1][0])[:40]:
            add(f"  {n:5d} x  {level} {logger}: {text}")
            add(f"           first {_rel(now, first)}, last {_rel(now, last)}" + (f"; from {scrub.text(exc)}" if exc else ""))
    else:
        add("  (none)")
    add("")

    # --- plugins
    add("== Plugins: what their logs hold ==")
    counts: Counter = Counter()
    for _ts, d in by_kind.get("plugn", []):
        counts[
            (car(d.get("car")), d.get("id"), d.get("lvl"), scrub.text(d.get("src"), plugin_text=True), "app" if d.get("own") else "plugin")
        ] += d.get("n", 0)
    for _ts, d in by_kind.get("plug", []):
        counts[
            (car(d.get("car")), d.get("id"), d.get("lvl"), scrub.text(d.get("src"), plugin_text=True), "app" if d.get("own") else "plugin")
        ] += 1
    if counts:
        table = [
            [c, p, lvl, src, who, n]
            for (c, p, lvl, src, who), n in sorted(counts.items(), key=lambda kv: (kv[0][0], str(kv[0][1]), -kv[1]))[:60]
        ]
        out += _table(table, ["car", "plugin", "level", "source", "written by", "lines"])
    else:
        add("  (no lines)")
    texts: dict[tuple, list] = {}
    for ts, d in by_kind.get("plug", []):
        if d.get("lvl") in ("debug", "info") and not d.get("own"):
            continue
        text = scrub.text(d.get("msg", ""), plugin_text=not d.get("own"))
        key = (car(d.get("car")), d.get("id"), d.get("lvl"), shape(text)[:160])
        g = texts.setdefault(key, [0, ts, ts, text])
        g[0] += 1
        g[2] = ts
    if texts:
        add("")
        add("Lines worth reading (warnings and errors, and the lines the app wrote itself; numbers of a plugin's text are taken out):")
        for (c, plugin, level, _s), (n, first, last, text) in sorted(texts.items(), key=lambda kv: kv[1][2], reverse=True)[:50]:
            add(f"  {n:4d} x  {c} {plugin} [{level}] {text}")
            add(f"           first {_rel(now, first)}, last {_rel(now, last)}")
    add("")

    # --- trips
    add("== Trips: what became of the positions a tracker gave ==")
    decisions = by_kind.get("trip", [])
    if decisions:
        table = []
        for ts, d in decisions[-60:]:
            table.append(
                [
                    _rel(now, ts),
                    car(d.get("car")),
                    d.get("outcome"),
                    d.get("pts"),
                    f"{d.get('km', 0):.2f}",
                    f"{d.get('span', 0) / 60:.0f}",
                    f"{d.get('gap', 0) / 60:.0f}" if d.get("gap") is not None else "-",
                    d.get("closed"),
                    d.get("ign") or "-",
                ]
            )
        out += _table(table, ["when", "car", "outcome", "positions", "km", "minutes", "gap before min", "closed by", "ignition"])
        add(
            "  (outcome: trip = a trip of the log book was made; left out = a single position or under 300 m; stop = the reports kept coming from one place for a quarter of an hour, the standing around is in no trip; waiting = a run that has not ended for a long time; "
            "track: rare = the car showed up far away after a long silence; track: parked = it moves while the ignition entity says off; "
            "track: late ignition = the ignition turned on after the drive had begun, the start was kept; "
            "track: far start = the way to a far report was added when the car drove on from there)"
        )
    else:
        add("  (no decision in this window)")
    add("")

    # --- updates and the way out
    add("== Updates ==")
    updates = by_kind.get("upd", [])
    if updates:
        for ts, d in updates[-40:]:
            add(
                f"  {_rel(now, ts)}  {d.get('ev', 'stage')} {d.get('stage', '')} {d.get('pct', '')}{'%' if d.get('pct') is not None else ''} {'ok' if d.get('ok') else ''}".rstrip()
            )
    else:
        add("  (none)")
    add("")
    add("== Requests that leave the app ==")
    outgoing: dict[tuple, list] = defaultdict(list)
    for _ts, d in by_kind.get("out", []):
        outgoing[(d.get("k"), d.get("host"), d.get("st"), d.get("err"))].append(d)
    if outgoing:
        table = [
            [
                k,
                host,
                st if st is not None else "-",
                err or "-",
                len(items),
                f"{sum(i.get('ms', 0) for i in items) / len(items):.0f}",
                max(i.get("ms", 0) for i in items),
                sum(i.get("bytes") or 0 for i in items),
            ]
            for (k, host, st, err), items in sorted(outgoing.items(), key=lambda kv: -len(kv[1]))[:40]
        ]
        out += _table(table, ["kind", "host", "status", "error", "n", "avg ms", "max ms", "bytes"])
    else:
        add("  (none)")
    add("")

    # --- the timeline
    add("== Timeline (what is not routine: errors, slow or failed units, trips, updates, plugin events, starts) ==")
    interesting: list[tuple[float, str]] = []
    for ts, kind, d in rows:
        if kind == "log":
            interesting.append((ts, f"log   {d.get('lvl')} {scrub.text(d.get('msg', ''))[:200]}"))
        elif kind == "plug" and (d.get("own") or d.get("lvl") in ("warn", "warning", "error")):
            interesting.append(
                (
                    ts,
                    f"plug  {car(d.get('car'))} {d.get('id')} [{d.get('lvl')}] {scrub.text(d.get('msg', ''), plugin_text=not d.get('own'))[:200]}",
                )
            )
        elif kind == "dbtx":
            interesting.append((ts, f"db    {d.get('site')} {d.get('ms')} ms" + (f" ERROR {d['err']}" if d.get("err") else "")))
        elif kind == "trip":
            interesting.append(
                (
                    ts,
                    f"trip  {car(d.get('car'))} {d.get('outcome')} positions {d.get('pts')} {d.get('km', 0):.2f} km, closed by {d.get('closed')}",
                )
            )
        elif kind == "upd":
            interesting.append((ts, f"upd   {d.get('ev', 'stage')} {d.get('stage', '')} {d.get('pct', '')}"))
        elif kind == "sys":
            interesting.append((ts, f"sys   {d.get('ev')} {d.get('ver', '')}"))
        elif kind == "out" and (d.get("err") or (d.get("st") or 0) >= 400):
            interesting.append((ts, f"out   {d.get('k')} {d.get('host')} -> {d.get('st') or d.get('err')} {d.get('ms')} ms"))
        elif kind == "req" and ((d.get("st") or 0) >= 500 or d.get("ms", 0) >= 1500):
            interesting.append((ts, f"req   {d.get('m')} {d.get('r')} -> {d.get('st')} {d.get('ms'):.0f} ms"))
    shown = interesting[-300:]
    if len(interesting) > len(shown):
        add(f"  ({len(interesting) - len(shown)} older lines left out)")
    for ts, text in shown:
        add(f"  {_rel(now, ts)}  {text}")
    if not shown:
        add("  (nothing)")
    add("")
    add("End of the report.")
    return "\n".join(out) + "\n"
