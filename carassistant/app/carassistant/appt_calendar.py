"""The calendar of the appointments page (templates/_appointments_calendar.html): a month as a grid of days (weeks begin on Monday), the appointments on
their days - those that are given by the month only stand apart above the grid - and the appointments of one chosen day. Plain data for the template;
nothing is stored."""

from __future__ import annotations

import calendar
import sqlite3
from datetime import date, timedelta

from . import summary, trips

MIN_YEAR, MAX_YEAR = 1900, 2100  # what a link may ask for (anything else shows this month)


def _month(raw: str | None, today: date) -> date:
    """The first day of the month that was asked for (``YYYY-MM``); this month when there is none or it is nonsense."""
    try:
        first = date(int(str(raw)[:4]), int(str(raw)[5:7]), 1)
    except (ValueError, TypeError):
        return today.replace(day=1)
    return first if MIN_YEAR <= first.year <= MAX_YEAR else today.replace(day=1)


def _shift(first: date, months: int) -> str:
    index = first.year * 12 + first.month - 1 + months
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def build(
    conn: sqlite3.Connection, vehicle_id: int, month_raw: str | None, day_raw: str | None, lang: str, t, today: date | None = None
) -> dict:
    """The month ``month_raw`` (``YYYY-MM``; this one when empty) of the appointments of one car: ``weeks`` (rows of seven days, each with its appointments and
    whether it is today / in the month), ``month_items`` (the appointments that name only this month), ``day`` (the appointments of the chosen day, when
    ``day_raw`` is one of the days of the grid) and the links to the months before and after. ``t`` is the translator for the names of the weekdays."""
    today = today or summary.today()
    first = _month(month_raw, today)
    last = date(first.year, first.month, calendar.monthrange(first.year, first.month)[1])
    start = first - timedelta(days=first.weekday())  # the grid begins on the Monday of the first week ...
    end = last + timedelta(days=6 - last.weekday())  # ... and ends on the Sunday of the last
    on_day: dict[str, list[dict]] = {}
    by_month: list[dict] = []
    for row in conn.execute(
        "SELECT id, kind, title, due_date, month_only, done FROM appointments WHERE vehicle_id = ? AND due_date BETWEEN ? AND ? ORDER BY due_date, id",
        (vehicle_id, start.isoformat(), end.isoformat()),
    ):
        status = "done" if row["done"] else summary.appointment_due(row, today).status  # done / overdue / soon / ok
        item = {"id": row["id"], "kind": row["kind"], "title": row["title"], "status": status}
        if row["month_only"]:  # stored as the last day of its month: it belongs to no day of the grid
            if first <= date.fromisoformat(row["due_date"]) <= last:
                by_month.append(item)
        else:
            on_day.setdefault(row["due_date"], []).append(item)
    days = []
    day = start
    while day <= end:
        iso = day.isoformat()
        days.append({"iso": iso, "n": day.day, "in_month": day.month == first.month, "today": day == today, "items": on_day.get(iso, [])})
        day += timedelta(days=1)
    weekdays = [t(f"cal.wd{i}") for i in range(1, 8)]
    chosen = None
    try:
        picked = date.fromisoformat(str(day_raw)) if day_raw else None
    except ValueError:
        picked = None
    if picked is not None and start <= picked <= end:
        chosen = {"iso": picked.isoformat(), "weekday": weekdays[picked.weekday()], "items": on_day.get(picked.isoformat(), [])}
    names = trips.MONTHS.get(lang, trips.MONTHS["en"])
    return {
        "title": f"{names[first.month - 1]} {first.year}",
        "month": f"{first.year:04d}-{first.month:02d}",
        "prev": _shift(first, -1),
        "next": _shift(first, 1),
        "now": first == today.replace(day=1),
        "weekdays": weekdays,
        "weeks": [days[i : i + 7] for i in range(0, len(days), 7)],
        "month_items": by_month,
        "day": chosen,
    }
