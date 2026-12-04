"""iCalendar (RFC 5545) of the appointments: ONE appointment with everything the app knows about it (a file for Apple Calendar, Google Calendar, Outlook, a
phone ...), the open appointments of one car or of every car (a file to import), and the same as a calendar to subscribe to (calendar_feed.py).

Only the appointments of cars that have the function *Appointments* switched on go into a file: a function that is off leaves nothing behind. A date is an
all-day event; an appointment that names only a month (stored as the last day of that month) is that last day, with the month said in the text. The words
are those of the app's language, the dates are written the way the people of this installation write them (Settings -> System -> Region)."""

from __future__ import annotations

import re
import sqlite3
import unicodedata
from datetime import UTC, date, datetime, timedelta

from . import config, i18n, modules, regional, trips

MEDIA_TYPE = "text/calendar; charset=utf-8"
ALARMS = (
    "-P13DT15H",
    "-PT15H",
)  # 14 days and 1 day before, at 9:00 (an all-day event starts at 00:00: a plain -P14D would ring at midnight)
REFRESH = "PT6H"  # how often a calendar app that subscribes is asked to look again (it may take longer: that is the app's choice)

_SELECT = (
    "SELECT a.*, v.name AS vehicle_name, v.plate AS plate, v.slug AS slug FROM appointments a JOIN vehicles v ON v.id = a.vehicle_id WHERE {where} "
    "ORDER BY a.due_date, a.id"
)


def _escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r", "").replace("\n", "\\n")


def _fold(line: str) -> str:
    """RFC 5545: lines are folded at 75 octets (never inside a UTF-8 sequence)."""
    raw = line.encode("utf-8")
    if len(raw) <= 75:
        return line
    chunks, current = [], b""
    limit = 75
    for ch in line:
        encoded = ch.encode("utf-8")
        if len(current) + len(encoded) > limit:
            chunks.append(current)
            current, limit = b"", 74  # continuation lines start with a space
        current += encoded
    chunks.append(current)
    return "\r\n ".join(c.decode("utf-8") for c in chunks)


def uid(appointment_id: int) -> str:
    """The same appointment has the same identity in every file, so a calendar app updates its event instead of adding a second one. The Developer app has
    names of its own (two apps in one calendar must not overwrite each other's events)."""
    from .mqtt_ha import instance

    return f"appointment-{appointment_id}@carassistant{'-' + instance() if instance() else ''}"


def filename(row: sqlite3.Row) -> str:
    """A file name the person recognises in the downloads: the title and the day, plain letters only."""
    text = unicodedata.normalize("NFKD", row["title"]).encode("ascii", "ignore").decode().lower()
    slug = re.sub(r"[^a-z0-9]+", "-", text).strip("-")[:40].strip("-") or "appointment"
    return f"{slug}-{row['due_date']}.ics"


def _description(row: sqlite3.Row, t, lang: str) -> str:
    """Everything the app knows about the appointment, one fact per line: the car (with its plate), the kind, the day (or the month), the state, the notes."""
    due = date.fromisoformat(row["due_date"])
    if row["month_only"]:
        names = trips.MONTHS.get(lang, trips.MONTHS["en"])
        when = t("ics.month_only", month=f"{names[due.month - 1]} {due.year}")
    else:
        when = regional.fdate(due)
    car = row["vehicle_name"] + (f" ({row['plate']})" if row["plate"] else "")
    lines = [
        f"{t('ics.car')}: {car}",
        f"{t('f.kind')}: {t('kind.' + row['kind'])}",
        f"{t('ics.due')}: {when}",
        f"{t('ics.status')}: {t('f.done') if row['done'] else t('ics.open')}",
    ]
    if row["notes"]:
        lines += ["", f"{t('f.notes')}:", row["notes"]]
    return "\n".join(lines)


_FREQ = {"day": "DAILY", "week": "WEEKLY", "month": "MONTHLY", "year": "YEARLY"}


def _rrule(row: sqlite3.Row, due: date) -> str | None:
    """The repetition of an open appointment as a rule of the calendar file, so a calendar app shows the dates that follow, too - only where its rule says
    the same as the app's: the planned rhythm (not "from the day it was done"), a day (not a month), and no day of the month that a shorter month lacks."""
    unit = row["repeat_unit"]
    if not unit or unit not in _FREQ or row["done"] or row["month_only"] or row["repeat_from_done"]:
        return None
    if unit in ("month", "year") and due.day > 28:
        return None
    rule = f"FREQ={_FREQ[unit]};INTERVAL={max(1, row['repeat_every'] or 1)}"
    if row["repeat_until"]:
        try:
            rule += f";UNTIL={date.fromisoformat(row['repeat_until']).strftime('%Y%m%d')}"
        except ValueError:
            return None
    return rule


def _event(row: sqlite3.Row, t, lang: str, stamp: str, base: str) -> list[str]:
    due = date.fromisoformat(row["due_date"])
    kind = t("kind." + row["kind"])
    lines = [
        "BEGIN:VEVENT",
        f"UID:{uid(row['id'])}",
        f"DTSTAMP:{stamp}",
        f"DTSTART;VALUE=DATE:{due.strftime('%Y%m%d')}",
        f"DTEND;VALUE=DATE:{(due + timedelta(days=1)).strftime('%Y%m%d')}",  # the end of an all-day event is the day AFTER it
        f"SUMMARY:{_escape(row['vehicle_name'] + ': ' + row['title'])}",
        f"DESCRIPTION:{_escape(_description(row, t, lang))}",
        f"CATEGORIES:{_escape(kind)}",
        "STATUS:CONFIRMED",
        "TRANSP:TRANSPARENT",  # a reminder, not a meeting: it does not make the day "busy"
    ]
    rule = _rrule(row, due)
    if rule:
        lines.insert(5, f"RRULE:{rule}")  # (after DTEND, before the texts)
    if base and row["slug"]:  # only with the address the owner saved for the outside: a way back to the appointment in the app
        lines.append(f"URL:{base}/v/{row['slug']}/e/appointments?edit={row['id']}")
    if not row["done"]:
        for trigger in ALARMS:
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_escape(row['title'])}", f"TRIGGER:{trigger}", "END:VALARM"]
    lines.append("END:VEVENT")
    return lines


def _calendar(events: list[list[str]], name: str | None = None, feed: bool = False) -> bytes:
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Car Assistant//EN", "CALSCALE:GREGORIAN", "METHOD:PUBLISH"]
    if name:
        lines.append(f"X-WR-CALNAME:{_escape(name)}")
    if feed:
        lines += [f"REFRESH-INTERVAL;VALUE=DURATION:{REFRESH}", f"X-PUBLISHED-TTL:{REFRESH}"]
    for event in events:
        lines += event
    lines.append("END:VCALENDAR")
    return ("\r\n".join(_fold(line) for line in lines) + "\r\n").encode("utf-8")


def _events(conn: sqlite3.Connection, rows, t, lang: str) -> list[list[str]]:
    """The events of ``rows``: only those of cars that have the Appointments function on, and never one that cannot be written (a date that is no date)."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    base = config.external_url()
    on: dict[int, bool] = {}
    out = []
    for row in rows:
        if row["vehicle_id"] not in on:
            on[row["vehicle_id"]] = modules.is_enabled(conn, "appointments", row["vehicle_id"])
        if not on[row["vehicle_id"]]:
            continue
        try:
            out.append(_event(row, t, lang, stamp, base))
        except (ValueError, OverflowError, KeyError):  # a broken row must not take the whole calendar down
            continue
    return out


def build(conn: sqlite3.Connection, vehicle_id: int | None = None, *, feed: bool = False) -> bytes:
    """The open appointments of one car (or of every car) that have the function on, as ONE calendar file. ``feed``: for a calendar app that subscribes."""
    lang = config.language()
    t = i18n.translator(lang)
    where, params = "a.done = 0 AND v.archived = 0", ()
    name = t("ics.calendar")
    if vehicle_id is not None:
        where, params = where + " AND a.vehicle_id = ?", (vehicle_id,)
        car = conn.execute("SELECT name FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
        name = f"{name} - {car['name']}" if car else name
    return _calendar(_events(conn, conn.execute(_SELECT.format(where=where), params).fetchall(), t, lang), name, feed)


def one(conn: sqlite3.Connection, vehicle_id: int, appointment_id: int) -> tuple[bytes, str] | None:
    """ONE appointment of a car with everything the app knows about it (done or not), and the name of its file; ``None`` when there is no such appointment
    or its car has the function switched off."""
    rows = conn.execute(_SELECT.format(where="a.id = ? AND a.vehicle_id = ?"), (appointment_id, vehicle_id)).fetchall()
    if not rows:
        return None
    lang = config.language()
    events = _events(conn, rows, i18n.translator(lang), lang)
    return (_calendar(events), filename(rows[0])) if events else None
