"""The messages of the car, with their history (docs/api.md, ``warnings``).

A plugin says ``code -> text`` ("P0420": "Catalyst efficiency below threshold") while the car says it, and takes the code back when the car does. That is the state of
NOW (``live.warnings``) - but a mechanic wants what the fault memory of a diagnostic tool gives: since when the message is there, how often it came back, at which
odometer reading, and whether it is there for good or comes and goes. The app writes that down itself: every report that touches the messages passes through
``sync``, and a message that went stays as a *stored* one. A plugin that knows more says it in the object form (``status``, ``count``, ``first``, ``odometer_km``,
``priority``) and what it says wins. The words are those of a diagnostic tool: *permanent* (there now and never gone), *sporadic* (comes and goes), *pending*,
*stored* (gone again)."""

from __future__ import annotations

import json
import sqlite3
from datetime import UTC, datetime

from . import regional, status, summary, units

KEEP_STORED = 30  # messages that are gone are kept for the history - the newest ones
SHOWN_STORED = 10  # ... and this many are shown
# what a plugin may call the status of a message, and what the page makes of it
ALIASES = {
    "static": "static",
    "permanent": "static",
    "confirmed": "static",
    "active": "static",
    "sporadic": "sporadic",
    "intermittent": "sporadic",
    "pending": "pending",
    "stored": "stored",
    "history": "stored",
    "inactive": "stored",
}
TONE = {"static": "overdue", "sporadic": "soon", "pending": "soon", "stored": ""}  # the colour of the badge (the classes of ``.badge``)


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _detail(raw: str | None) -> dict:
    try:
        data = json.loads(raw or "")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def sync(
    conn: sqlite3.Connection, vehicle_id: int, current: dict[str, str], details: dict[str, dict] | None = None, at: str | None = None
) -> None:
    """The messages of the car are now ``current`` (``code -> text``): a code that is new starts its history, one that was gone and is back counts another
    occurrence, one that is gone is marked as gone (it stays as a stored one). ``details``: what the plugin said besides the text, per code. ``at``: when the car
    reported it (else now)."""
    stamp = at or _now()
    odometer = summary.current_odometer(conn, vehicle_id)
    rows = {r["code"]: r for r in conn.execute("SELECT * FROM vehicle_messages WHERE vehicle_id = ?", (vehicle_id,))}
    for code, text in current.items():
        extra = (details or {}).get(code) or {}
        row = rows.get(code)
        if row is None:
            conn.execute(
                "INSERT INTO vehicle_messages(vehicle_id, code, text, first_seen, since, last_seen, odometer_km, detail) VALUES(?,?,?,?,?,?,?,?)",
                (vehicle_id, code, text, stamp, stamp, stamp, odometer, json.dumps(extra, sort_keys=True) if extra else None),
            )
            continue
        merged = {**_detail(row["detail"]), **extra}
        when = max(stamp, row["last_seen"] or "")  # a time never goes backwards
        detail = json.dumps(merged, sort_keys=True) if merged else None
        if row["cleared_at"]:  # it is back: another occurrence
            conn.execute(
                "UPDATE vehicle_messages SET text = ?, since = ?, last_seen = ?, cleared_at = NULL, occurrences = occurrences + 1, odometer_km = ?, detail = ? "
                "WHERE vehicle_id = ? AND code = ?",
                (text, when, when, odometer, detail, vehicle_id, code),
            )
        else:
            conn.execute(
                "UPDATE vehicle_messages SET text = ?, last_seen = ?, detail = ? WHERE vehicle_id = ? AND code = ?",
                (text, when, detail, vehicle_id, code),
            )
    for code, row in rows.items():
        if code not in current and not row["cleared_at"]:
            conn.execute(
                "UPDATE vehicle_messages SET cleared_at = ? WHERE vehicle_id = ? AND code = ?",
                (max(stamp, row["last_seen"] or ""), vehicle_id, code),
            )
    for row in conn.execute(
        "SELECT code FROM vehicle_messages WHERE vehicle_id = ? AND cleared_at IS NOT NULL ORDER BY cleared_at DESC LIMIT -1 OFFSET ?",
        (vehicle_id, KEEP_STORED),
    ).fetchall():
        conn.execute("DELETE FROM vehicle_messages WHERE vehicle_id = ? AND code = ?", (vehicle_id, row["code"]))


def status_of(active: bool, occurrences: int, detail: dict) -> str:
    """The status of a message: what the plugin says, else what the history says - there now and never gone is *permanent*, one that comes and goes (it has come up
    more than once) is *sporadic*, one that is gone is *stored*."""
    given = ALIASES.get(str(detail.get("status") or "").lower())
    if given:
        return given
    if occurrences >= 2:
        return "sporadic"
    return "static" if active else "stored"


def _describe(row: sqlite3.Row, t, active: bool) -> dict:
    """What the page shows about one message besides its text: the status as a badge, and the facts under the text (since when, how often, at which reading)."""
    detail = _detail(row["detail"])
    count = detail.get("count") or row["occurrences"]
    state = status_of(active, count, detail)
    lead = t("vm.since", when=regional.fdatetime(row["since"])) if active else t("vm.last", when=regional.fdatetime(row["last_seen"]))
    bits: list[str] = [lead]  # the short line of a widget: since when (or when last)
    facts: list[tuple[str, str]] = []  # the facts of the card: label and value
    if status.is_fault_code(row["code"]):
        facts.append(
            (t("vm.f.code"), row["code"].upper())
        )  # a plugin names a code in lower case (the interface takes nothing else); a diagnostic tool writes P0420
    if count >= 2:
        bits.append(t("vm.times", n=count))
        facts.append((t("vm.f.count"), t("vm.n_times", n=count)))
    km = detail.get("odometer_km") if detail.get("odometer_km") is not None else row["odometer_km"]
    if km is not None:
        bits.append(t("vm.at_km", km=units.of().dist_str(km)))
        facts.append((t("f.odometer"), units.of().dist_str(km)))
    first = detail.get("first")
    if first and regional.fdatetime(first) != regional.fdatetime(row["since"]):
        bits.append(t("vm.first", when=regional.fdatetime(first)))
        facts.append((t("vm.f.first"), regional.fdatetime(first)))
    if detail.get("priority"):
        facts.append((t("vm.f.priority"), str(detail["priority"])))
    return {
        "status": state,
        "badge": t(f"vm.st.{state}"),
        "tone": TONE[state],
        "meta": bits,
        "lead": lead,
        "facts": facts,
        "occurrences": count,
    }


def annotate(conn: sqlite3.Connection, vehicle_id: int, car_msgs: list[dict], t, live: status.Live) -> tuple[list[dict], list[dict]]:
    """The messages of the car for a page: each message that is there now with its status and facts, and the stored ones (gone again) after them. A message
    that was there before the history began (an older version, a restored backup) starts its history now, at the time its report is dated."""
    current = {m["code"]: m["text"] for m in car_msgs if m.get("kind") == "warning"}
    known = {r["code"] for r in conn.execute("SELECT code FROM vehicle_messages WHERE vehicle_id = ?", (vehicle_id,))}
    updated = live.get("warnings", (None, None))[1]
    started = updated.isoformat(timespec="seconds") if isinstance(updated, datetime) else _now()
    odometer = summary.current_odometer(conn, vehicle_id)
    for code, text in current.items():
        if code not in known:
            conn.execute(
                "INSERT INTO vehicle_messages(vehicle_id, code, text, first_seen, since, last_seen, odometer_km) VALUES(?,?,?,?,?,?,?)",
                (vehicle_id, code, text, started, started, started, odometer),
            )
    rows = {r["code"]: r for r in conn.execute("SELECT * FROM vehicle_messages WHERE vehicle_id = ?", (vehicle_id,))}
    for message in car_msgs:
        row = rows.get(message["code"]) if message.get("kind") == "warning" else None
        if row is not None and not row["cleared_at"]:
            message.update(_describe(row, t, True))
    gone = sorted((r for r in rows.values() if r["cleared_at"]), key=lambda r: r["cleared_at"], reverse=True)[:SHOWN_STORED]
    stored = [
        {
            "code": r["code"],
            "text": r["text"],
            "severity": "soon",
            "kind": "warning",
            "show_code": status.is_fault_code(r["code"]),
            **_describe(r, t, False),
        }
        for r in gone
    ]
    return car_msgs, stored
