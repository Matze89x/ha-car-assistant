"""Repeating appointments (``appointments.repeat_*``): the rule, the next date and the dates that follow it.

A repeating appointment is a REMINDER, not a series of a calendar: only the next occurrence is a row of its own. When that row is marked done the app makes
the next one (same title, kind, notes and rule, the date named by :func:`next_date`); the rows that are done stay as the history. Everything that reads the open
rows - Home, the list, the notifications, the file for a calendar app - keeps working as it did. The calendar of the page draws the dates that FOLLOW the open
row (:func:`occurrences`) so a person sees what is coming; they are computed, never stored.

The rule is *every n days / weeks / months / years*. Months and years keep the day of the month of the FIRST appointment of the series (the anchor day) and use
the last day of a month that is shorter (the 31st: 28 February, 31 March); an appointment that names only a month stays at the last day of its month. The next
date is counted from the PLANNED date (the rhythm stays: every Saturday) or, with ``from_done``, from the day it was done. A series that is behind does not
pile up: the next date is the first one after today.

Pure functions, no database: the glue lives in ``entities.py`` (the hook after a save) and ``appt_calendar.py`` (the dotted dates)."""

from __future__ import annotations

import calendar
from datetime import date, timedelta

UNITS = ("day", "week", "month", "year")
MAX_EVERY = 99  # "every 99 weeks" is already a rule nobody needs; above it a typo is more likely than a wish
STEPS = 20000  # what one search may count (a daily rule that is a century behind is 36500); the end of the calendar stops it anyway
_STEP_DAYS = {"day": 1, "week": 7}
_PERIOD_DAYS = {"day": 1, "week": 7, "month": 30, "year": 365}


def period_days(unit: str, every: int) -> int | None:
    """About how many days lie between two dates of a rule (a month counts 30 days, a year 365); ``None`` for a rule that is none. For what only needs to know
    whether the next date is near - the reminders: a message long before a date that comes every week would only say what the last one said."""
    return _PERIOD_DAYS[unit] * every if unit in _PERIOD_DAYS and every >= 1 else None


def _last_day(year: int, month: int) -> int:
    return calendar.monthrange(year, month)[1]


def month_end(day: date) -> date:
    """The last day of the month of ``day`` (how an appointment that names only a month is stored)."""
    return day.replace(day=_last_day(day.year, day.month))


def add(base: date, unit: str, n: int, anchor_day: int | None = None) -> date | None:
    """``base`` plus ``n`` units; ``None`` beyond the end of the calendar (the year 9999). Months and years land on ``anchor_day`` (the day of ``base`` when
    there is none), cut back to the last day of a shorter month."""
    try:
        if unit in _STEP_DAYS:
            return base + timedelta(days=n * _STEP_DAYS[unit])
        index = base.year * 12 + base.month - 1 + n * (12 if unit == "year" else 1)
        year, month = index // 12, index % 12 + 1
        return date(year, month, min(anchor_day or base.day, _last_day(year, month)))
    except (ValueError, OverflowError):
        return None


def _place(day: date | None, month_only: bool) -> date | None:
    return month_end(day) if day is not None and month_only else day


def next_date(
    due: date,
    unit: str,
    every: int,
    *,
    today: date,
    from_done: bool = False,
    month_only: bool = False,
    anchor_day: int | None = None,
    until: date | None = None,
) -> date | None:
    """The date of the occurrence after ``due`` when ``due`` is marked done today: counted from ``today`` (``from_done``) or from the planned rhythm, and never
    on or before today. ``None``: the series ends (after ``until``, at the end of the calendar, or a rule that cannot be followed)."""
    if unit not in UNITS or every < 1 or (month_only and unit in _STEP_DAYS):
        return None  # a repetition by days or weeks needs a day; an appointment of a month only cannot have one
    if from_done:
        found = _place(add(today, unit, every), month_only)
    elif unit in _STEP_DAYS:
        step = every * _STEP_DAYS[unit]
        k = max(1, (today - due).days // step + 1)  # the first k with due + k * step after today, without counting week by week
        found = add(due, unit, k * every)
    else:
        k, found = 1, _place(add(due, unit, every, anchor_day), month_only)
        while found is not None and found <= today and k < STEPS:
            k += 1
            found = _place(add(due, unit, k * every, anchor_day), month_only)
    if found is None or (until is not None and found > until):
        return None
    return found


def occurrences(
    due: date,
    unit: str,
    every: int,
    *,
    start: date,
    end: date,
    month_only: bool = False,
    anchor_day: int | None = None,
    until: date | None = None,
    limit: int = 70,
) -> list[date]:
    """The planned dates after ``due`` that lie in ``start`` .. ``end`` (at most ``limit``), for the dotted days of the calendar. Only the planned rhythm:
    a rule that counts from the day it was done has no future that can be told."""
    if unit not in UNITS or every < 1 or (month_only and unit in _STEP_DAYS):
        return []
    found: list[date] = []
    if unit in _STEP_DAYS:
        step = every * _STEP_DAYS[unit]
        k = max(1, (start - due).days // step)  # the first one near the window; the walk starts there
        while len(found) < limit:
            day = add(due, unit, k * every)
            if day is None or day > end or (until is not None and day > until):
                break
            if day >= start:
                found.append(day)
            k += 1
        return found
    for k in range(1, STEPS):
        day = _place(add(due, unit, k * every, anchor_day), month_only)
        if day is None or day > end or (until is not None and day > until) or len(found) >= limit:
            break
        if day >= start:
            found.append(day)
    return found


def label(unit: str, every: int) -> tuple[str, dict]:
    """The key of the text that says the rule ("Every week", "Every 2 weeks") and its parameters."""
    return (f"rep.every_{unit}" if every == 1 else f"rep.every_{unit}_n"), {"n": every}


def says(row, t, fdate) -> str:
    """The rule of an appointment row in words, with its end ("Every 2 weeks, until 01.03.2027"); empty when it does not repeat. ``t`` is the translator,
    ``fdate`` writes a date the way the installation does."""
    if not row["repeat_unit"]:
        return ""
    key, params = label(row["repeat_unit"], row["repeat_every"] or 1)
    text = t(key, **params)
    if row["repeat_until"]:
        text += ", " + t("rep.until", date=fdate(row["repeat_until"]))
    return text
