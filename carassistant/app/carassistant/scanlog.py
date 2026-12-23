"""The request log of the Diagnosis tab: what a person asked the car for, in what state the car was, whether the plugin took the request up, how far it got and how it ended.

One row per request in ``scan_requests`` (migration 99). The log is a trail for finding out afterwards why a diagnosis did not come - it is NEVER part of the request: every function
here catches what goes wrong and returns quietly, so a failing log cannot make a button, a plugin call or a page fail. Only numbers, codes and short words are kept (who asked: the login
name of the person or ``system``, never a token; the car: ignition, speed, a running trip, the age of the live signals - no position). Rows are kept for ``KEEP_DAYS`` days and
at most ``KEEP_ROWS`` per car.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import UTC, datetime, timedelta

from . import status

log = logging.getLogger(__name__)

KEEP_DAYS = 90
KEEP_ROWS = 200
KINDS = ("full", "quick", "clear", "unit")
OUTCOMES = (
    "done",
    "silent_never_picked_up",
    "silent_stalled",
    "withdrawn",
    "unconfirmed",
    "error",
    "discarded",
    "superseded",
)
REASON_KEYS = {  # a code (ours or the plugin's ``reason``) -> the words of the tile and of the request log
    "never_picked_up": "scx.r.never_picked_up",
    "no_sign": "scx.r.no_sign",
    "stalled": "scx.r.stalled",
    "too_slow": "scx.r.too_slow",
    "adapter_busy": "scx.r.adapter_busy",
    "ignition_off": "scx.r.ignition_off",
    "no_gateway": "scx.r.no_gateway",
    "timeout": "scx.r.timeout",
    "user_driving": "scx.r.user_driving",
    "unit_refused": "scx.r.unit_refused",
    "bus_error": "scx.r.bus_error",
    "late": "scx.r.late",
    "no_contact": "scx.r.no_contact",
    "refused": "scx.r.refused",
    "aborted": "scx.r.aborted",
    "cancelled": "scx.r.cancelled",
}


def reason_text(code: str, t) -> str:
    """The words for a reason code of the request log or of a plugin (``reason``); a code nobody knows is shown as it is (it is a short word of letters - ``clean_state``), a text of ours
    (the log keeps the words of a refusal) as it is."""
    return t(REASON_KEYS[code]) if code in REASON_KEYS else code


SHOWN = 10  # rows of the fold on the Diagnosis tab
TEXT_MAX = 120


def _iso(now: datetime | None) -> str:
    return (now or datetime.now(UTC)).isoformat(timespec="seconds")


def context(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> dict:
    """The car at the moment of a request: ``{"ign": "on" | "off" | None, "speed_kmh", "trip", "live_age_s", "driving"}``. Never raises (an empty dict when it cannot be read)."""
    try:
        from . import trips

        live = status.rows(conn, vehicle_id)
        ign = status.ignition(live)
        speed = status._num(live, "speed_kmh")
        age = status.live_age(live, now)
        trip = trips.running(conn, vehicle_id, now) is not None
        out: dict = {"ign": None if ign is None else ("on" if ign else "off")}
        if speed is not None:
            out["speed_kmh"] = round(speed)
        out["trip"] = trip
        if age is not None:
            out["live_age_s"] = age
        out["driving"] = driving(ign, speed, trip, age)
        return out
    except Exception:
        log.debug("scan request context failed", exc_info=True)
        return {}


STANDING_KMH = 7  # up to this the car counts as standing: a GPS fix of a parked car can read a few km/h


def driving(ign: bool | None, speed: float | None, trip: bool, live_age: int | None) -> bool:
    """Is the car driving? Only a hint and a note in the request log: nothing is refused for it. Only with the ignition ON (an unknown ignition says nothing). A known speed
    says it alone - a drive stays "running" for minutes after the car stopped; without a speed a running trip or fresh live signals count."""
    if ign is not True:
        return False
    if speed is not None:
        return speed > STANDING_KMH
    return trip or live_age is not None


def _prune(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None) -> None:
    cut = _iso((now or datetime.now(UTC)) - timedelta(days=KEEP_DAYS))
    conn.execute("DELETE FROM scan_requests WHERE vehicle_id = ? AND requested_at < ?", (vehicle_id, cut))
    conn.execute(
        "DELETE FROM scan_requests WHERE vehicle_id = ? AND id NOT IN (SELECT id FROM scan_requests WHERE vehicle_id = ? ORDER BY id DESC LIMIT ?)",
        (vehicle_id, vehicle_id, KEEP_ROWS),
    )


def request(
    conn: sqlite3.Connection,
    vehicle_id: int,
    kind: str,
    by: str | None,
    ctx: dict,
    ok: bool,
    message: str = "",
    now: datetime | None = None,
) -> int | None:
    """A request was sent (``ok``: the plugin's service answered) or refused / failed (``message`` says why: outcome ``error``). A request that is still open is given up for the
    new one (``superseded``). Returns the number of the row, or ``None`` when the log could not be written."""
    try:
        when = _iso(now)
        kind = kind if kind in KINDS else "full"
        if ok:
            conn.execute(
                "UPDATE scan_requests SET finished_at = ?, outcome = 'superseded', reason = '' WHERE vehicle_id = ? AND finished_at IS NULL",
                (when, vehicle_id),
            )
        cur = conn.execute(
            "INSERT INTO scan_requests(vehicle_id, requested_at, kind, requested_by_name, car_context, accepted_at, service_status, finished_at, outcome, reason) "
            "VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                vehicle_id,
                when,
                kind,
                (by or "system")[:60],
                json.dumps(ctx, separators=(",", ":")),
                when if ok else None,
                "ok" if ok else (message or "failed")[:TEXT_MAX],
                None if ok else when,
                "" if ok else "error",
                "" if ok else (message or "failed")[:TEXT_MAX],
            ),
        )
        _prune(conn, vehicle_id, now)
        return cur.lastrowid
    except Exception:
        log.debug("scan request log failed", exc_info=True)
        return None


def state(conn: sqlite3.Connection, vehicle_id: int, rid: int | None, blob: dict, now: datetime | None = None) -> None:
    """The plugin said how far it is (``scan-state``) for the request ``rid``: the first word is the pick-up, every word is the last sign of life."""
    if rid is None:
        return
    try:
        when = _iso(now)
        short = {k: blob[k] for k in ("state", "step", "n", "reason", "progress") if k in blob}
        conn.execute(
            "UPDATE scan_requests SET picked_up_at = COALESCE(picked_up_at, ?), last_state = ?, last_state_at = ? "
            "WHERE id = ? AND vehicle_id = ? AND finished_at IS NULL",
            (when, json.dumps(short, ensure_ascii=False, separators=(",", ":")), when, rid, vehicle_id),
        )
    except Exception:
        log.debug("scan request state log failed", exc_info=True)


def finish(
    conn: sqlite3.Connection,
    vehicle_id: int,
    rid: int | None,
    outcome: str,
    reason: str = "",
    now: datetime | None = None,
    again: bool = False,
) -> None:
    """The request ended. A request that ended before keeps its first word - except that a result which comes late (``again``) turns any end without a result (silence, an end by the plugin, a request given back) into ``done`` (reason ``late``)."""
    if rid is None:
        return
    try:
        guard = "outcome NOT IN ('done', 'discarded', 'superseded')" if again else "finished_at IS NULL"
        # nothing left to end: do not write at all - a write that changes nothing still takes the database, and a page is drawn over two connections
        if conn.execute(f"SELECT 1 FROM scan_requests WHERE id = ? AND vehicle_id = ? AND {guard}", (rid, vehicle_id)).fetchone() is None:
            return
        late = "CASE WHEN outcome != '' THEN 'late' ELSE ? END" if again else "?"  # (a result that came after the "no answer": say so)
        conn.execute(
            f"UPDATE scan_requests SET finished_at = ?, reason = {late}, outcome = ? WHERE id = ? AND vehicle_id = ? AND {guard}",
            (_iso(now), reason[:TEXT_MAX], outcome, rid, vehicle_id),
        )
    except Exception:
        log.debug("scan request finish log failed", exc_info=True)


def kind_of(conn: sqlite3.Connection, vehicle_id: int, rid: int | None) -> str:
    """``full`` / ``quick`` / ``clear`` / ``unit`` of a request (``full`` when it is not known)."""
    try:
        row = conn.execute("SELECT kind FROM scan_requests WHERE id = ? AND vehicle_id = ?", (rid, vehicle_id)).fetchone() if rid else None
        return row["kind"] if row else "full"
    except Exception:
        return "full"


def seen_plugin_state(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    """Has a plugin of this car EVER reported ``scan-state`` for a request? Then it is fair to say that one which does not report is not taking the request up."""
    try:
        return (
            conn.execute("SELECT 1 FROM scan_requests WHERE vehicle_id = ? AND picked_up_at IS NOT NULL LIMIT 1", (vehicle_id,)).fetchone()
            is not None
        )
    except Exception:
        return False


def request_context(conn: sqlite3.Connection, vehicle_id: int, rid: int | None) -> dict:
    try:
        row = (
            conn.execute("SELECT car_context FROM scan_requests WHERE id = ? AND vehicle_id = ?", (rid, vehicle_id)).fetchone()
            if rid
            else None
        )
        got = json.loads(row["car_context"]) if row and row["car_context"] else {}
        return got if isinstance(got, dict) else {}
    except Exception:
        return {}


def recent(conn: sqlite3.Connection, vehicle_id: int, limit: int = SHOWN) -> list[dict]:
    """The newest requests, newest first, for the fold of the Diagnosis tab: ``{"id", "at", "kind", "outcome", "reason", "by"}`` (``outcome`` empty while the request is open)."""
    try:
        return [
            {
                "id": r["id"],
                "at": r["requested_at"],
                "kind": r["kind"],
                "outcome": r["outcome"],
                "reason": r["reason"],
                "by": r["requested_by_name"],
            }
            for r in conn.execute(
                "SELECT id, requested_at, kind, outcome, reason, requested_by_name FROM scan_requests WHERE vehicle_id = ? ORDER BY id DESC LIMIT ?",
                (vehicle_id, limit),
            )
        ]
    except Exception:
        return []


KIND_KEYS = {"full": "scx.k.full", "quick": "scx.k.quick", "clear": "scx.k.clear", "unit": "scx.k.unit"}
OUTCOME_KEYS = {o: f"scx.o.{o}" for o in OUTCOMES}


def view(conn: sqlite3.Connection, vehicle_id: int, t, fdatetime, limit: int = SHOWN) -> list[dict]:
    """The fold *Request log* of the Diagnosis tab in words: ``{"at", "kind", "outcome", "tone", "reason", "by"}`` per request, newest first (an open one says *Open*)."""
    tones = {"done": "ok", "": "", "superseded": "", "discarded": "", "withdrawn": "soon"}
    return [
        {
            "at": fdatetime(r["at"]),
            "kind": t(KIND_KEYS.get(r["kind"], "scx.k.full")),
            "outcome": t(OUTCOME_KEYS[r["outcome"]]) if r["outcome"] in OUTCOME_KEYS else t("scx.o.open"),
            "tone": tones.get(r["outcome"], "soon"),
            "reason": reason_text(r["reason"], t) if r["reason"] else "",
            "by": r["by"],
        }
        for r in recent(conn, vehicle_id, limit)
    ]
