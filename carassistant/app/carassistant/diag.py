"""The diagnosis recorder: what goes in and out of the app, written down so that an error can be found afterwards (docs/diagnosis.md).

While it is switched on, the app notes - in a file of its own, ``diag.db`` in the data folder, never in the database of the cars - one short entry for

* every page and every call of the interface that comes in (the ROUTE it matched, the status, how long it took, how many units of work it did on the database
  and how long they took, how many of them wrote),
* every unit of work on the database that is slow, that failed or that was locked (and, summed up per place in the code, all the others),
* every warning and error of the log of the add-on,
* the lines the app writes into the log of a plugin, and how many lines a plugin sent (the text of a warning or an error only),
* what the trips made of the positions a tracker gave (why a drive became a trip, or why it did not),
* the stages of an update, and every request that leaves for a source, Home Assistant or a service of a connector (which kind of host, the status, the time).

It is made to be anonymous from the start: NOTHING is noted that says where a car is (no position, no address, only distances), no query string, no body, no
header, no token, no name of a person or a car. What does reach a text - a line of a log - is cleaned once more when the report is made
(``diagreport.py``): names, plates, numbers of a car, entities, addresses, positions, e-mail addresses, keys. Nothing leaves the app by itself: a report is
built when somebody asks for it, shown first and downloaded by hand.

Cost: switched off, every place asks one number (a clock and a comparison). Switched on, an entry is a tuple put on a queue (a few microseconds); a thread
of its own writes the queue to the file every few seconds in ONE transaction, so the memory card is touched once per batch, not once per entry. Entries
older than 48 hours, and everything beyond 200 000 entries, are dropped."""

from __future__ import annotations

import contextvars
import hashlib
import json
import logging
import re
import sqlite3
import sys
import threading
import time
from collections import deque
from pathlib import Path
from urllib.parse import urlsplit

from . import config

log = logging.getLogger(__name__)

SETTING = "diag.on"
WINDOWS = (15, 60, 180, 360, 720, 1440, 2880)  # minutes a report may reach back
KEEP_SECONDS = 48 * 3600
MAX_ROWS = 200_000
FLUSH_SECONDS = 5.0
TALLY_SECONDS = 60.0  # the sums of the memory: once a minute
TRIM_SECONDS = 600.0
SLOW_TX_MS = 250.0  # a unit of work on the database that takes longer than this is noted by itself
QUEUE_MAX = 30_000  # a queue that nobody empties (the thread is not running) never grows beyond this
CHECK_SECONDS = 2.0  # how long the switch is remembered
SKIP_PREFIXES = ("/static/", "/healthz")
LEVELS = ("debug", "info", "warn", "warning", "error")
SOURCE_NAME = re.compile(r"[a-z][a-z0-9_.-]{0,19}")
PUBLIC_HOSTS = (
    "github.com",
    "githubusercontent.com",
    "openstreetmap.org",
    "supervisor",
)  # named as they are; every other host is only a mark

_queue: deque = deque(maxlen=QUEUE_MAX)
_state = [False, -1e9]  # [on, when it was asked]
_agg_lock = threading.Lock()
_sites: dict[str, list] = {}  # place in the code -> [units, milliseconds, longest, wrote, failed]
_plug_lines: dict[tuple, int] = {}  # (car, plugin, level, source, own) -> how many lines
_file_lock = threading.RLock()
_stop = threading.Event()
_thread: threading.Thread | None = None
_last_trim = [float("-inf")]  # never trimmed yet (time.monotonic() may be small on a machine that has just started)
_last_tally = [0.0]
_seen_logs: dict[tuple, list] = {}
_decided: set[tuple] = set()


# ------------------------------------------------------------------ the switch


def default_on() -> bool:
    """On in the Developer add-on (its number has a fourth part, ``0.7.10.2``: the counter of the build), off in the release; a person's own choice wins."""
    return config.app_version().count(".") >= 3


def switch() -> bool:
    """What the person chose (or the default when nothing was chosen yet)."""
    value = config.stored_setting(SETTING)
    return default_on() if value is None else value == "1"


def on() -> bool:
    """The switch, remembered for two seconds: this is asked at every place that records, so it has to cost next to nothing."""
    now = time.monotonic()
    if now - _state[1] > CHECK_SECONDS:
        _state[0] = switch()
        _state[1] = now
    return _state[0]


def forget() -> None:
    """The switch was changed: ask again at the next entry."""
    _state[1] = -1e9


def window_choices() -> list[tuple[int, str]]:
    """The choices of the window of a report: the minutes and the words for them (``15 min``, ``1 h``, ``24 h``)."""
    return [(m, f"{m} min" if m < 60 else f"{m // 60} h") for m in WINDOWS]


def file_path() -> Path:
    return config.data_dir() / "diag.db"


# ------------------------------------------------------------------ writing an entry


def record(kind: str, **data) -> None:
    """One entry. ``data`` holds numbers and short words only - never a position, a name or a free text that was not cleaned (see ``diagreport``)."""
    if on():
        _queue.append((time.time(), kind, data))


class Unit:
    """What one request did on the database (the counters of ``tx_end``)."""

    __slots__ = ("ms", "tx", "writes")

    def __init__(self) -> None:
        self.tx = 0
        self.ms = 0.0
        self.writes = 0


_unit: contextvars.ContextVar[Unit | None] = contextvars.ContextVar("diag_unit", default=None)


def tx_begin():
    """A unit of work on the database starts (``db.tx``): its start and the place in the code that asked for it, or ``None`` while nothing is recorded."""
    if not on():
        return None
    try:
        frame = sys._getframe(3)  # tx_begin <- the generator of db.tx <- contextlib's __enter__ <- the caller
        where = (frame.f_code.co_filename, frame.f_code.co_name, frame.f_lineno)
    except ValueError:
        where = ("?", "?", 0)
    return time.perf_counter(), where


def _site(where: tuple, with_line: bool = False) -> str:
    name = Path(where[0]).stem
    return f"{name}.{where[1]}:{where[2]}" if with_line else f"{name}.{where[1]}"


def error_name(exc: BaseException | None) -> str | None:
    """The kind of an error, not its words (those may hold anything): ``OperationalError`` or ``OperationalError:locked``."""
    if exc is None:
        return None
    name = type(exc).__name__
    return f"{name}:locked" if "locked" in str(exc).lower() else name


def tx_end(watch: tuple, changes: int, failed: BaseException | None) -> None:
    """The unit of work is over: add it to the request that asked for it, to its place in the code, and note it by itself when it was slow or failed."""
    started, where = watch
    ms = (time.perf_counter() - started) * 1000
    unit = _unit.get()
    if unit is not None:
        unit.tx += 1
        unit.ms += ms
        unit.writes += 1 if changes else 0
    site = _site(where)
    with _agg_lock:
        entry = _sites.get(site)
        if entry is None:
            entry = _sites[site] = [0, 0.0, 0.0, 0, 0]
        entry[0] += 1
        entry[1] += ms
        entry[2] = max(entry[2], ms)
        entry[3] += 1 if changes else 0
        entry[4] += 1 if failed else 0
    if failed is not None or ms >= SLOW_TX_MS:
        record("dbtx", site=_site(where, True), ms=round(ms), w=changes, err=error_name(failed))


# ------------------------------------------------------------------ the requests (an ASGI layer around the app)


class Watch:
    """One entry per request: the pattern of the route (never the address), the status, the time, what it did on the database. Raw ASGI, no copy of the
    body: the bytes that went out are only counted."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not on():
            return await self.app(scope, receive, send)
        path = scope.get("path", "")
        if path.startswith(SKIP_PREFIXES):
            return await self.app(scope, receive, send)
        unit = Unit()
        token = _unit.set(unit)
        started = time.perf_counter()
        status = 0
        sent = 0
        stream = False

        async def watch(message):
            nonlocal status, sent, stream
            if message["type"] == "http.response.start":
                status = message["status"]
                for key, value in message.get("headers") or ():
                    if key == b"content-type" and value.startswith(b"text/event-stream"):
                        stream = True
            elif message["type"] == "http.response.body":
                sent += len(message.get("body") or b"")
            await send(message)

        try:
            await self.app(scope, receive, watch)
        except Exception:
            status = status or 500
            raise
        finally:
            _unit.reset(token)
            from .logsetup import label

            named = scope.get("carassistant_label")
            record(
                "req",
                r=label(scope),
                m=scope.get("method", "?"),
                st=status,
                ms=round((time.perf_counter() - started) * 1000, 1),
                tx=unit.tx,
                dbms=round(unit.ms, 1),
                w=unit.writes,
                out=sent,
                k="stream" if stream else "plugin" if isinstance(named, str) and named else "api" if path.startswith("/api/") else "page",
            )


# ------------------------------------------------------------------ the log of the add-on


def _exc_brief(exc_info) -> str | None:
    """Where an error came from (the kind and the last three places in the code), not what it said."""
    if not exc_info or not exc_info[0]:
        return None
    places = []
    tb = exc_info[2]
    while tb is not None:
        places.append(f"{Path(tb.tb_frame.f_code.co_filename).stem}.{tb.tb_frame.f_code.co_name}:{tb.tb_lineno}")
        tb = tb.tb_next
    return f"{exc_info[0].__name__} @ {' < '.join(reversed(places[-3:]))}"


class LogTap(logging.Handler):
    """Warnings and errors of the log of the add-on: each one once a minute (a repeat only counts), the text cleaned at the report. The lines about the
    plugins are left out here - they come with their own entry (``plugin_line``)."""

    def __init__(self) -> None:
        super().__init__(logging.WARNING)

    def emit(self, record_: logging.LogRecord) -> None:
        if record_.levelno < logging.WARNING or record_.name in ("carassistant.plugins", __name__) or not on():
            return
        try:
            text = record_.getMessage()
        except Exception:
            text = str(record_.msg)
        key = (record_.name, record_.levelno, text[:120])
        now = time.monotonic()
        entry = _seen_logs.get(key)
        if entry is not None and now - entry[0] < 60:
            entry[1] += 1
            return
        if len(_seen_logs) > 500:
            _seen_logs.clear()
        skipped = entry[1] if entry else 0
        _seen_logs[key] = [now, 0]
        record("log", lvl=record_.levelname, lg=record_.name, msg=text[:300], exc=_exc_brief(record_.exc_info), rep=skipped)


# ------------------------------------------------------------------ plugins, trips, updates, the way out


def plugin_line(vehicle_id: int, addon_id: str | None, level: str, source: str, text: str, own: bool) -> None:
    """A line of the log of a plugin: the app's own lines (``own``) and a warning or an error of the plugin keep their text (cleaned at the report), every
    other line of a plugin is only counted."""
    if not on():
        return
    level = (
        level if level in LEVELS else "other"
    )  # (a plugin names its own level and source: only the usual levels and a short, plain name - ``poll``, ``login`` - get through)
    source = source if isinstance(source, str) and SOURCE_NAME.fullmatch(source) else "other"
    if own or level in ("warn", "warning", "error"):
        record("plug", car=vehicle_id, id=addon_id or "app", lvl=level, src=source, msg=str(text)[:240], own=own)
        return
    key = (vehicle_id, addon_id or "app", level, source, own)
    with _agg_lock:
        if (
            key in _plug_lines or len(_plug_lines) < 2000
        ):  # (a plugin that makes up a new source for every line cannot make the memory grow)
            _plug_lines[key] = _plug_lines.get(key, 0) + 1


def trip(vehicle_id: int, key: tuple, **data) -> None:
    """What the trips made of one run of positions. A decision is noted once (``key`` says which)."""
    if not on():
        return
    full = (vehicle_id, *key)
    if full in _decided:
        return
    if len(_decided) > 2000:
        _decided.clear()
    _decided.add(full)
    record("trip", car=vehicle_id, **data)


def host_label(url_or_host: str) -> str:
    """A public host by its name, any other by a mark: the address of a person's own server is not written down."""
    text = url_or_host or ""
    host = (urlsplit(text).hostname if "//" in text else text.split("/")[0]) or ""
    host = host.lower()
    for known in PUBLIC_HOSTS:
        if host == known or host.endswith("." + known):
            return host
    return "host-" + hashlib.sha256(host.encode()).hexdigest()[:4]


class _Out:
    __slots__ = ("host", "kind", "nbytes", "started", "status")

    def __init__(self, kind: str, host: str) -> None:
        self.kind, self.host, self.started, self.status, self.nbytes = kind, host, time.perf_counter(), None, None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> bool:
        err = None
        if exc is not None:
            err = type(exc).__name__
            first = exc.args[0] if exc.args else None
            if isinstance(first, str) and first.startswith("err."):  # the app's own key of the error, not words that came from outside
                err += f" {first}"
        record(
            "out",
            k=self.kind,
            host=self.host,
            st=self.status,
            ms=round((time.perf_counter() - self.started) * 1000),
            bytes=self.nbytes,
            err=err,
        )
        return False


class _NoOut:
    __slots__ = ()

    def __enter__(self):
        return self

    def __exit__(self, *_exc) -> bool:
        return False

    def __setattr__(self, _name, _value) -> None:  # (nothing is kept while nothing is recorded)
        pass


_NO_OUT = _NoOut()


def out(kind: str, url_or_host: str):
    """``with diag.out("sources", url) as o:`` around a request that leaves the app; set ``o.status`` and ``o.nbytes`` when they are known."""
    return _Out(kind, host_label(url_or_host)) if on() else _NO_OUT


# ------------------------------------------------------------------ the file


def _open() -> sqlite3.Connection:
    path = file_path()
    try:
        conn = sqlite3.connect(path, timeout=5)
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, ts REAL NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL)")
        conn.execute("CREATE INDEX IF NOT EXISTS events_ts ON events(ts)")
        return conn
    except sqlite3.DatabaseError:  # a file that is broken is only a record: start a new one
        _remove_files()
        conn = sqlite3.connect(path, timeout=5)
        conn.execute("CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY, ts REAL NOT NULL, kind TEXT NOT NULL, data TEXT NOT NULL)")
        conn.execute("CREATE INDEX IF NOT EXISTS events_ts ON events(ts)")
        return conn


def _remove_files() -> None:
    base = file_path()
    for suffix in ("", "-wal", "-shm"):
        Path(str(base) + suffix).unlink(missing_ok=True)


def _tallies(now: float) -> list[tuple]:
    """The sums that were kept in the memory, as entries (and the memory is empty again)."""
    global _sites, _plug_lines
    with _agg_lock:
        sites, _sites = _sites, {}
        lines, _plug_lines = _plug_lines, {}
    batch = [
        (now, "dbsite", {"site": site, "n": n, "ms": round(total), "max": round(longest), "w": wrote, "f": failed})
        for site, (n, total, longest, wrote, failed) in sites.items()
    ]
    batch += [
        (now, "plugn", {"car": car, "id": addon, "lvl": level, "src": source, "own": own, "n": count})
        for (car, addon, level, source, own), count in lines.items()
    ]
    return batch


def flush(force: bool = True) -> int:
    """Write what is waiting to the file (one transaction); returns the number of entries. Never raises: a record that cannot be kept is no reason to fail.
    The sums kept in the memory (calls of the database, lines of the plugins) are written once a minute by the writing thread (``force=False``): written with
    every round they were four of five entries of the file. Whoever reads or ends the record asks for all of it."""
    batch: list[tuple] = []
    while len(batch) < 100_000:
        try:
            batch.append(_queue.popleft())
        except IndexError:
            break
    if force or time.monotonic() - _last_tally[0] >= TALLY_SECONDS:
        _last_tally[0] = time.monotonic()
        batch += _tallies(time.time())
    if not batch:
        return 0
    with _file_lock:
        try:
            conn = _open()
            try:
                conn.executemany(
                    "INSERT INTO events(ts, kind, data) VALUES(?,?,?)",
                    [(ts, kind, json.dumps(data, separators=(",", ":"), default=str)) for ts, kind, data in batch],
                )
                conn.commit()
                if time.monotonic() - _last_trim[0] > TRIM_SECONDS:
                    _trim(conn)
            finally:
                conn.close()
        except (sqlite3.Error, OSError):
            log.debug("the diagnosis could not be written", exc_info=True)
            return 0
    return len(batch)


def _trim(conn: sqlite3.Connection) -> None:
    _last_trim[0] = time.monotonic()
    conn.execute("DELETE FROM events WHERE ts < ?", (time.time() - KEEP_SECONDS,))
    conn.execute("DELETE FROM events WHERE id <= (SELECT MAX(id) FROM events) - ?", (MAX_ROWS,))
    conn.commit()


def rows_since(minutes: int) -> list[tuple[float, str, dict]]:
    """The entries of the last ``minutes`` (the queue is written first), oldest first."""
    flush()
    path = file_path()
    if not path.exists():
        return []
    with _file_lock:
        try:
            conn = _open()
            try:
                found = conn.execute(
                    "SELECT ts, kind, data FROM events WHERE ts >= ? ORDER BY ts, id", (time.time() - minutes * 60,)
                ).fetchall()
            finally:
                conn.close()
        except (sqlite3.Error, OSError):
            return []
    out_rows = []
    for ts, kind, data in found:
        try:
            out_rows.append((ts, kind, json.loads(data)))
        except ValueError:
            continue
    return out_rows


def stats() -> dict:
    """What the file holds: the number of entries, how far back they reach (hours) and its size (kB)."""
    flush(force=False)
    path = file_path()
    if not path.exists():
        return {"rows": 0, "hours": 0.0, "kb": 0}
    with _file_lock:
        try:
            conn = _open()
            try:
                count, oldest = conn.execute("SELECT COUNT(*), MIN(ts) FROM events").fetchone()
            finally:
                conn.close()
        except (sqlite3.Error, OSError):
            return {"rows": 0, "hours": 0.0, "kb": 0}
    size = sum(Path(str(path) + s).stat().st_size for s in ("", "-wal") if Path(str(path) + s).exists())
    return {"rows": count or 0, "hours": round((time.time() - oldest) / 3600, 3) if oldest else 0.0, "kb": round(size / 1024)}


def clear() -> None:
    """Forget everything that was recorded (the file is deleted)."""
    while True:
        try:
            _queue.popleft()
        except IndexError:
            break
    with _agg_lock:
        _sites.clear()
        _plug_lines.clear()
    _decided.clear()
    with _file_lock:
        _remove_files()


# ------------------------------------------------------------------ the thread that writes


def _loop() -> None:
    while not _stop.wait(FLUSH_SECONDS):
        try:
            flush(force=False)
            if time.monotonic() - _last_trim[0] > TRIM_SECONDS and file_path().exists():
                with _file_lock:
                    conn = _open()
                    try:
                        _trim(conn)
                    finally:
                        conn.close()
        except Exception:  # (this thread must not end)
            log.debug("the diagnosis thread had a problem", exc_info=True)


def start() -> None:
    """The thread that writes the queue to the file; started once by the server (``__main__``), never by the tests."""
    global _thread
    if _thread is not None and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_loop, name="diagnosis", daemon=True)
    _thread.start()
    record("sys", ev="start", ver=config.app_version())


def stop() -> None:
    record("sys", ev="stop")
    _stop.set()
    flush()
