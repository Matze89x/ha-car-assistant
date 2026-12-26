"""The live connection to a diagnostic plug (the workshop on Security > Diagnosis, docs/api.md "diag-session").

A plugin with a button for the command ``connect`` keeps a session with the plug of the car: the person presses *Connect*, the plugin reports how far it is and what goes back and forth (lines, like a
terminal), and the other buttons (read again, clear all, ...) work inside that session. A plugin may also say whether a connection can be made at all (``POST /diag-ready``: is the plug reachable, is the
ignition on). Everything here is news of the moment: it lives in memory only - never in the database, never in a backup - and a restart of the app ends every session. The app never talks to the plug itself."""

from __future__ import annotations

import logging
import re
import secrets
import threading
import time
from collections import deque
from datetime import UTC, datetime

from . import claims, config, connectors, db, i18n, linkmap
from .connectors import ApiError

STATES = ("connecting", "connected", "failed", "closed")
LIVE = ("connecting", "connected")
REASONS = ("no_adapter", "no_car", "lost", "refused")
BUSY = ("scan", "clear")
CAN = ("scan", "quick", "scan_unit", "clear_faults", "clear_all", "send", "adapter_info", "readiness")  # what a plugin may name in ``can``
KINDS = ("tx", "rx", "info", "warn")  # what a plugin may send; ``app`` is the app's own (what the person pressed)
MAX_LINES = 500
MAX_POST_LINES = 50
MAX_TEXT = 160
LOST_S = 30  # a plugin that says nothing for this long while connected is gone
HOLD_S = 30  # how long a job that was sent is held for before the plugin has said it began
IDLE_S = 300  # the person did nothing for this long (no button, no typed line, no job that came to its end): the plug is let go, the page open or not - never while a job runs. So long after a connection ended or failed, what it said is gone too
IGNITION = ("on", "off", "unknown")  # what a plugin may say in ``diag-ready``
READY_S, READY_MIN_S, READY_MAX_S = 60, 5, 900  # how long such a word holds (``ttl_s``)

log = logging.getLogger(__name__)
_CONTROL = re.compile(r"[\ud800-\udfff\x00-\x1f\x7f‎‏‪-‮⁦-⁩]+")
_LOCK = threading.RLock()
_STORE_LOCK = threading.Lock()  # one writer of the channels at a time
_SESSIONS: dict[int, dict] = {}
_READY: dict[tuple[int, str], dict] = {}  # (car, plugin) -> {"reachable", "ignition", "until"}


def _clean(value: object, limit: int) -> str:
    return _CONTROL.sub(" ", value).strip()[:limit] if isinstance(value, str) else ""


def _add(s: dict, kind: str, text: str) -> None:
    s["n"] += 1
    s["lines"].append({"i": s["n"], "at": datetime.now().astimezone(), "d": kind, "t": text})


def _end(s: dict, state: str, reason: str = "", at: float | None = None) -> None:
    """The connection is over (``failed`` / ``closed``), since ``at``."""
    s["state"], s["reason"], s["busy"] = state, reason, ""
    s["ended"] = time.monotonic() if at is None else at
    s["rev"] += 1


def _age(s: dict) -> None:
    """Time passes: a silent plugin is lost, a session the person does nothing with is closed, and what an ended one said is forgotten (called under the lock,
    whenever the session is looked at)."""
    now = time.monotonic()
    if s["state"] in LIVE:
        if s["busy"] and s["held"] and now >= s["held"]:  # the job was sent and the plugin never said it began: the hold is over
            s["busy"], s["progress"], s["held"], s["acted"] = "", None, 0.0, now
            s["rev"] += 1
        if now - s["seen_plugin"] > LOST_S:
            _end(s, "failed", "lost", s["seen_plugin"] + LOST_S)
        elif not s["busy"] and now - s["acted"] > IDLE_S:
            _end(s, "closed", at=s["acted"] + IDLE_S)
    if s["state"] not in LIVE and not s["gone"] and now - s["ended"] > IDLE_S:  # old messages and lines are no news any more
        s["gone"] = True
        s["lines"].clear()
        s["rev"] += 1


def open_session(vehicle_id: int, addon_id: str) -> str:
    """A new session for the car (*Connect* was pressed). A live one is kept: pressing twice starts nothing twice."""
    with _LOCK:
        s = get(vehicle_id)
        if s is not None and s["state"] in LIVE and s["addon"] == addon_id:
            return s["sid"]
        now = time.monotonic()
        _SESSIONS[vehicle_id] = {
            "sid": secrets.token_hex(4),
            "addon": addon_id,
            "state": "connecting",
            "reason": "",
            "adapter": {},
            "can": None,
            "busy": "",
            "held": 0.0,
            "opened": datetime.now(UTC).replace(microsecond=0),
            "handled": False,
            "progress": None,
            "lines": deque(maxlen=MAX_LINES),
            "n": 0,
            "rev": 0,
            "seen_plugin": now,
            "acted": now,  # the last thing the person did (or a job came to its end)
            "ended": 0.0,
            "gone": False,  # ended long ago: nothing is shown of it any more
        }
        return _SESSIONS[vehicle_id]["sid"]


def get(vehicle_id: int) -> dict | None:
    """The session of the car (a copy), ``None`` without one (or one that ended long ago)."""
    with _LOCK:
        s = _SESSIONS.get(vehicle_id)
        if s is None:
            return None
        _age(s)
        return None if s["gone"] else {**s, "lines": list(s["lines"])}


def acted(vehicle_id: int, addon_id: str) -> None:
    """The person did something in this connection (a button, a typed line): it stays open for another ``IDLE_S``."""
    with _LOCK:
        if (s := _SESSIONS.get(vehicle_id)) and s["addon"] == addon_id:
            _age(s)  # (one that has run out is not brought back)
            if s["state"] in LIVE:
                s["acted"] = time.monotonic()


def said(vehicle_id: int, text: str, kind: str = "app") -> None:
    """A line of the app itself: what the person pressed, or why it was not sent."""
    with _LOCK:
        if s := _SESSIONS.get(vehicle_id):
            _add(s, kind, _clean(text, MAX_TEXT))
            s["rev"] += 1


def note(vehicle_id: int, kind: str, text: str) -> None:
    """A word of the app in the terminal (``help``: ONE line with its own line breaks; ``warn``: what was typed cannot be done). Only the app writes it, never a plugin."""
    with _LOCK:
        if s := _SESSIONS.get(vehicle_id):
            _add(s, kind, text)
            s["rev"] += 1


# What a person may type into the log: asking only. Anything that writes, codes, resets a unit or clears is not in here (clearing has its own button, which shows what
# would be gone and asks first).
_READ_ONLY = re.compile(
    r"AT(I|@1|RV|DP|DPN|AR|SH([0-9A-F]{3}|[0-9A-F]{6})|CRA[0-9A-F]{3})"
    r"|0[129]([0-9A-F]{2}){1,6}|03|07|0A|19([0-9A-F]{2}){1,5}|22([0-9A-F]{4}){1,3}"
)


def read_only(line: object) -> str | None:
    """What was typed, tidied (upper case, no spaces), when it only asks the car or the plug - else ``None``."""
    if not isinstance(line, str) or len(line) > 40 or not line.isascii() or not line.isprintable():
        return None
    packed = "".join(line.split()).upper()
    return packed if _READ_ONLY.fullmatch(packed) else None


# The answers of the standard services that the app says in plain words under the raw line (mode 01: the value; 03 / 07 / 0A: the fault codes). The rest stays as it came.
_PIDS = {
    "04": ("load", 1, lambda b: f"{round(b[0] * 100 / 255)} %"),
    "0C": ("rpm", 2, lambda b: f"{(b[0] * 256 + b[1]) // 4} /min"),
    "11": ("throttle", 1, lambda b: f"{round(b[0] * 100 / 255)} %"),
    "2F": ("fuel", 1, lambda b: f"{round(b[0] * 100 / 255)} %"),
    "42": ("volt", 2, lambda b: f"{(b[0] * 256 + b[1]) / 1000:.1f} V"),
}
_HEX = re.compile(r"(?:[0-9A-F]{2})+")


# The adapter's own words (ELM327), by how the line starts (spaces left out) -> ``dgs.plug_<key>``.
_PLUG = {
    "NODATA": "nodata",
    "UNABLETOCONNECT": "noconnect",
    "CANERROR": "can",
    "BUSINIT": "businit",
    "BUSBUSY": "busbusy",
    "BUSERROR": "bus",
    "FBERROR": "fb",
    "DATAERROR": "data",
    "<DATAERROR": "data",
    "<RXERROR": "data",
    "BUFFERFULL": "full",
    "STOPPED": "stopped",
    "LVRESET": "lv",
    "ACTALERT": "alert",
    "LPALERT": "alert",
    "?": "unknown",
    "ERR": "internal",
}
# A negative answer of a control unit is ``7F <service> <code>`` (ISO 14229-1); these codes have words (``dgs.nrc_<code>``).
_NRC = frozenset(
    [
        "10",
        "11",
        "12",
        "13",
        "14",
        "21",
        "22",
        "24",
        "25",
        "26",
        "31",
        "33",
        "34",
        "35",
        "36",
        "37",
        "38",
        "70",
        "71",
        "72",
        "73",
        "78",
        "7E",
        "7F",
        "80",
        "81",
        "82",
        "83",
        "84",
        "85",
        "86",
        "87",
        "88",
        "89",
        "8A",
        "8B",
        "8C",
        "8D",
        "8F",
        "90",
        "91",
        "92",
        "93",
        "94",
    ]
)


def explain(answer: str) -> tuple[str, str] | None:
    """``(text key, value)`` for an answer of a standard service, else ``None``."""
    packed = "".join(answer.split()).upper().removeprefix("SEARCHING...")
    for start, key in _PLUG.items():
        if packed.startswith(start) and (start != "?" or packed == "?") and not (start == "BUSINIT" and packed.endswith("OK")):
            return f"dgs.plug_{key}", ""
    if not _HEX.fullmatch(packed):
        return None
    if len(packed) % 6 == 0 and all(packed[i : i + 2] == "7F" for i in range(0, len(packed), 6)):
        code = packed[-2:]  # (several in a row: "answer follows" first - the last one counts)
        return (f"dgs.nrc_{code}" if code in _NRC else "dgs.nrc_other"), code
    mode, rest = packed[:2], packed[2:]
    if mode == "41" and (pid := _PIDS.get(rest[:2])) and len(rest) == 2 + pid[1] * 2:
        return f"dgs.v_{pid[0]}", pid[2](bytes.fromhex(rest[2:]))
    if mode in ("43", "47", "4A"):
        if len(rest) % 4 == 2:  # (on CAN a byte with the number of codes comes first)
            rest = rest[2:]
        if len(rest) % 4:
            return None
        codes = ["PCBU"[int(c[0], 16) >> 2] + str(int(c[0], 16) & 3) + c[1:] for c in re.findall("....", rest) if c != "0000"]
        return ("dgs.v_codes", ", ".join(codes)) if codes else ("dgs.v_nocodes", "")
    return None


def reserve(vehicle_id: int, what: str, addon_id: str) -> bool:
    """Take the session for a job (``scan`` / ``clear``) before the command is sent: ``False`` while another one runs, so that nothing is read or cleared twice at
    once. Without a live session of this plugin there is nothing to take (``True``). Until the plugin says it has begun, a word of its own that says nothing runs does
    not free the session."""
    with _LOCK:
        s = _SESSIONS.get(vehicle_id)
        if s is not None:
            _age(s)
        if s is None or s["state"] not in LIVE or s["addon"] != addon_id:
            return True
        if s["busy"]:
            return False
        s["busy"], s["progress"], s["held"] = what, None, time.monotonic() + HOLD_S
        s["rev"] += 1
        return True


def release(vehicle_id: int, addon_id: str) -> None:
    """A job that was not taken on frees the session again - only the plugin's own: another plugin's failed command says nothing about it."""
    with _LOCK:
        if (s := _SESSIONS.get(vehicle_id)) and s["addon"] == addon_id:
            if s["busy"]:
                s["acted"] = time.monotonic()
            s["busy"], s["progress"], s["held"] = "", None, 0.0
            s["rev"] += 1


def ended(vehicle_id: int) -> datetime | None:
    """A connection that has just ended (failed, closed): the moment it was opened, ONCE - what was asked inside it ends with it."""
    with _LOCK:
        s = _SESSIONS.get(vehicle_id)
        if s is None:
            return None
        _age(s)
        if s["state"] in LIVE or s["handled"]:
            return None
        s["handled"] = True
        return s["opened"]


def close(vehicle_id: int) -> None:
    """*Disconnect*: closed at once, whatever the plugin answers."""
    with _LOCK:
        if s := _SESSIONS.get(vehicle_id):
            _end(s, "closed")


def post(vehicle_id: int, addon_id: str | None, data: object) -> dict:
    """``POST /api/v1/vehicles/<id>/diag-session``: what the plugin says. The answer tells it whether the session is still open - on ``open: false`` it lets go of the plug."""
    if not isinstance(data, dict) or not isinstance(data.get("session"), str):
        raise ApiError("invalid_value", "The body must be an object with the session.", 422)
    with _LOCK:
        s = _SESSIONS.get(vehicle_id)
        if s is not None:
            _age(s)
        if s is None or s["sid"] != data["session"] or s["addon"] != addon_id or s["state"] not in LIVE:
            return {"open": False}
        before = (s["state"], s["reason"], s["busy"], dict(s["adapter"]), s["progress"], s["n"], s["can"])
        s["seen_plugin"] = time.monotonic()
        lines = data.get("lines")
        for item in lines[:MAX_POST_LINES] if isinstance(lines, list) else ():
            if isinstance(item, dict) and item.get("d") in KINDS and (text := _clean(item.get("t"), MAX_TEXT)):
                _add(s, item["d"], text)
                if item["d"] == "rx" and (said_so := explain(text)):
                    _add(s, "info", i18n.translator(config.language())(said_so[0], value=said_so[1]))
        adapter = data.get("adapter")
        if isinstance(adapter, dict):
            for key in ("name", "protocol"):
                if text := _clean(adapter.get(key), 40):
                    s["adapter"][key] = text
            volt = adapter.get("voltage")
            if (
                isinstance(volt, int | float) and not isinstance(volt, bool) and 0 <= volt <= 60
            ):  # (the range first: a huge integer has no float)
                s["adapter"]["voltage"] = round(float(volt), 1)
        if isinstance(data.get("can"), list):  # what this car's plug can do right now: the other buttons go (an older box in the car)
            s["can"] = frozenset(c for c in data["can"][:32] if isinstance(c, str) and c in CAN)
        if data.get("state") in STATES:
            s["state"] = data["state"]
            s["reason"] = data["reason"] if data.get("reason") in REASONS else ""
        if "busy" in data:
            if data["busy"] in BUSY:
                s["busy"], s["held"] = data["busy"], 0.0  # the plugin has begun: from now on its word ends the job
            elif time.monotonic() >= s["held"]:
                s["busy"] = ""
        prog = data.get("progress")
        if isinstance(prog, dict):
            done, total = prog.get("done"), prog.get("total")
            if isinstance(done, int) and isinstance(total, int) and 0 <= done <= total <= 999:
                s["progress"] = {"done": done, "total": total}
        if not s["busy"] or s["state"] not in LIVE:
            s["busy"], s["progress"] = "", None
        if before[2] and not s["busy"]:  # a job came to its end
            s["acted"] = time.monotonic()
        if s["state"] not in LIVE:  # the plugin said it itself: failed, closed
            s["ended"] = time.monotonic()
        if (s["state"], s["reason"], s["busy"], s["adapter"], s["progress"], s["n"], s["can"]) != before:
            s["rev"] += 1
        return {"open": s["state"] in LIVE}


def _channel_values(s: dict) -> dict[str, str]:
    """What the session says about the plug, as channels (called under the lock)."""
    values = {"car.diag.state": s["state"], "car.diag.error": s["reason"] if s["state"] == "failed" else ""}
    for key, name in (("name", "car.diag.adapter"), ("protocol", "car.diag.protocol")):
        if text := s["adapter"].get(key):  # (not told yet: what was known before stays)
            values[name] = text
    return values


def store(vehicle_id: int) -> None:
    """The session is also the channels ``car.diag.state`` / ``error`` / ``adapter`` / ``protocol``, so a plugin sends this once (owner, 2026-12-24).
    Written only when it changed; the field claims apply like for the plugin's own delivery. A write that fails is tried again at the next call."""
    with _STORE_LOCK:  # the request of the plugin and the worker: what is read later is written later
        with _LOCK:
            s = _SESSIONS.get(vehicle_id)
            if s is None:
                return
            _age(s)
            values, addon_id = _channel_values(s), s["addon"]
            if s.get("told") == values:
                return
        try:
            with db.tx() as conn:
                if (pk := claims.pk_of(conn, vehicle_id, addon_id)) is not None:
                    name = conn.execute(
                        "SELECT t.name FROM api_tokens t JOIN vehicle_addons a ON a.token_id = t.id WHERE a.id = ?", (pk,)
                    ).fetchone()
                    free, _taken = claims.guard(conn, vehicle_id, values, pk)
                    connectors.ingest(conn, vehicle_id, values, name["name"] if name else addon_id, caller=pk, close_drives=False)
                    # noted like a POST data of the plugin: removing it (or clearing its data) takes these values along (forget.py)
                    linkmap.record(conn, vehicle_id, addon_id, "POST", ["", "api", "v1", "vehicles", str(vehicle_id), "data"], free)
        except Exception:  # (the live connection itself must not fail for this)
            log.exception("Storing the diagnosis channels failed")
            return
        with _LOCK:
            s["told"] = values


def end_stored() -> None:
    """After a start (or a car was restored) a stored ``connecting`` / ``connected`` without a session is from before: it says ``closed``."""
    with _STORE_LOCK, db.tx() as conn:
        rows = conn.execute("SELECT vehicle_id FROM live WHERE key = 'car.diag.state' AND value IN ('connecting', 'connected')").fetchall()
        for r in rows:
            if r["vehicle_id"] not in vehicles():
                connectors._store(conn, r["vehicle_id"], "car.diag.state", "closed")


def vehicles() -> list[int]:
    """The cars that have (had) a session since the start."""
    with _LOCK:
        return list(_SESSIONS)


def report_ready(vehicle_id: int, addon_id: str | None, data: object) -> None:
    """``POST /api/v1/vehicles/<id>/diag-ready``: whether this plugin can connect now. Each word replaces the one before and holds for ``ttl_s``; one whose ``ts`` is
    older than that says nothing any more. Every key is optional - what is not said blocks nothing."""
    if not isinstance(data, dict):
        raise ApiError("invalid_value", "The body must be an object.", 422)
    reachable, ignition, ttl = data.get("reachable"), data.get("ignition"), data.get("ttl_s")
    if reachable is not None and not isinstance(reachable, bool):
        raise ApiError("invalid_value", "'reachable' must be true or false.", 422)
    if ignition is not None and ignition not in IGNITION:
        raise ApiError("invalid_value", "'ignition' must be 'on', 'off' or 'unknown'.", 422)
    if ttl is None:
        ttl = READY_S
    elif not isinstance(ttl, int | float) or isinstance(ttl, bool) or not 0 < ttl < 1e9:  # (the range first: a huge integer has no float)
        raise ApiError("invalid_value", "'ttl_s' must be a number of seconds.", 422)
    ttl = min(max(ttl, READY_MIN_S), READY_MAX_S)
    if data.get("ts") is not None:
        try:
            said_at = datetime.fromisoformat(connectors._iso(data["ts"]))
        except ValueError:
            raise ApiError("invalid_value", "'ts' must be a time in ISO 8601.", 422) from None
        ttl -= max(0.0, (datetime.now(UTC) - said_at).total_seconds())
    if addon_id:  # (a token without a plugin speaks for no button)
        with _LOCK:
            _READY[(vehicle_id, addon_id)] = {"reachable": reachable, "ignition": ignition, "until": time.monotonic() + ttl}


def ready(vehicle_id: int, addon_id: str) -> dict | None:
    """What the plugin last said about connecting, while that word still holds."""
    with _LOCK:
        r = _READY.get((vehicle_id, addon_id))
        return dict(r) if r and time.monotonic() < r["until"] else None


def unmet(vehicle_id: int, addon_id: str) -> list[str]:
    """What stands in the way of *Connect* as far as the plugin has said: ``ignition`` (it is off) and / or ``adapter`` (not reachable). Missing, old or unknown: nothing."""
    r = ready(vehicle_id, addon_id) or {}
    return [name for name, missing in (("ignition", r.get("ignition") == "off"), ("adapter", r.get("reachable") is False)) if missing]


def revision(vehicle_id: int) -> str:
    """The part of the page's mark that comes from here: it changes with the session and with what the plugins say about connecting (also when that runs out)."""
    s = get(vehicle_id)
    with _LOCK:
        now = time.monotonic()
        words = sorted(f"|{a}:{r['reachable']}:{r['ignition']}" for (v, a), r in _READY.items() if v == vehicle_id and now < r["until"])
    return (f"{s['sid']}.{s['rev']}.{s['state']}" if s else "-") + "".join(words)
