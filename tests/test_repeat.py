"""The rule of a repeating appointment (repeat.py): the next date after one that is done, the dates that follow an open one, and how the rule is said in words.
Pure: no database, no page."""

from datetime import date

import pytest

from carassistant import i18n, repeat

D = date


def nxt(due, unit, every=1, today=None, **kw):
    return repeat.next_date(due, unit, every, today=today or due, **kw)


def test_days_and_weeks_count_exactly():
    assert repeat.add(D(2026, 12, 4), "day", 3) == D(2026, 12, 7)
    assert repeat.add(D(2026, 12, 4), "week", 2) == D(2026, 12, 18)
    assert repeat.add(D(2026, 12, 30), "day", 3) == D(2027, 1, 2)  # over the end of a year


def test_months_and_years_keep_the_day_and_cut_back_to_a_shorter_month():
    assert repeat.add(D(2026, 1, 15), "month", 1) == D(2026, 2, 15)
    assert repeat.add(D(2026, 1, 31), "month", 1) == D(2026, 2, 28)  # no 31 February: the last day
    assert repeat.add(D(2028, 1, 31), "month", 1) == D(2028, 2, 29)  # ... of a leap year
    assert repeat.add(D(2026, 11, 30), "month", 3) == D(2027, 2, 28)
    assert repeat.add(D(2026, 12, 31), "month", 2) == D(2027, 2, 28)  # over a year
    assert repeat.add(D(2024, 2, 29), "year", 1) == D(2025, 2, 28)
    assert repeat.add(D(2024, 2, 29), "year", 4) == D(2028, 2, 29)
    # the series began on the 31st: a longer month goes back to it
    assert repeat.add(D(2026, 1, 28), "month", 1, anchor_day=31) == D(2026, 2, 28)
    assert repeat.add(D(2026, 2, 28), "month", 1, anchor_day=31) == D(2026, 3, 31)


def test_the_end_of_the_calendar_is_no_date_instead_of_a_crash():
    assert repeat.add(D(9999, 12, 31), "day", 1) is None
    assert repeat.add(D(9999, 12, 1), "month", 1) is None
    assert repeat.add(D(9999, 6, 1), "year", 1) is None


def test_month_end():
    assert repeat.month_end(D(2026, 2, 3)) == D(2026, 2, 28) and repeat.month_end(D(2028, 2, 3)) == D(2028, 2, 29)


def test_the_planned_rhythm_stays_when_it_is_done_on_time_early_or_late():
    saturday = D(2026, 12, 5)
    assert nxt(saturday, "week", today=D(2026, 12, 5)) == D(2026, 12, 12)  # done on the day
    assert nxt(saturday, "week", today=D(2026, 12, 3)) == D(2026, 12, 12)  # done early: the rhythm stays (every Saturday)
    assert nxt(saturday, "week", today=D(2026, 12, 7)) == D(2026, 12, 12)  # a little late
    assert nxt(saturday, "week", 2, today=D(2026, 12, 5)) == D(2026, 12, 19)  # every other week


def test_a_series_that_is_behind_does_not_pile_up_it_continues_after_today():
    saturday = D(2026, 11, 7)
    assert nxt(saturday, "week", today=D(2026, 11, 28)) == D(2026, 12, 5)  # three weeks late: the first Saturday after today
    # done on a day that is itself a Saturday of the rhythm: the one after
    assert nxt(saturday, "week", today=D(2026, 12, 5)) == D(2026, 12, 12)
    assert nxt(D(2026, 1, 1), "day", today=D(2026, 12, 4)) == D(2026, 12, 5)  # a daily one that is a year behind
    assert nxt(D(2026, 1, 31), "month", today=D(2026, 5, 10), anchor_day=31) == D(2026, 5, 31)
    assert nxt(D(2024, 3, 1), "year", today=D(2026, 12, 4)) == D(2027, 3, 1)


def test_counted_from_the_day_it_was_done():
    assert nxt(D(2026, 12, 5), "week", today=D(2026, 12, 9), from_done=True) == D(2026, 12, 16)
    assert nxt(D(2026, 1, 1), "month", 3, today=D(2026, 12, 4), from_done=True) == D(2027, 3, 4)
    assert nxt(D(2026, 12, 5), "day", 10, today=D(2026, 12, 4), from_done=True) == D(2026, 12, 14)  # done early: ten days from TODAY


def test_a_month_only_appointment_stays_at_the_end_of_its_month():
    assert nxt(D(2026, 12, 31), "month", today=D(2026, 12, 20), month_only=True) == D(2027, 1, 31)
    assert nxt(D(2027, 1, 31), "month", today=D(2027, 1, 20), month_only=True, anchor_day=31) == D(2027, 2, 28)
    assert nxt(D(2026, 12, 31), "year", today=D(2026, 12, 20), month_only=True) == D(2027, 12, 31)
    assert nxt(D(2026, 6, 30), "month", today=D(2026, 12, 4), month_only=True) == D(2026, 12, 31)  # behind: the first month end after today
    assert nxt(D(2026, 12, 31), "month", today=D(2026, 12, 20), month_only=True, from_done=True) == D(2027, 1, 31)
    assert nxt(D(2026, 12, 31), "week", month_only=True) is None  # a month has no day to count weeks from
    assert nxt(D(2026, 12, 31), "day", month_only=True) is None


def test_the_end_of_a_series():
    assert nxt(D(2026, 12, 5), "week", until=D(2026, 12, 12)) == D(2026, 12, 12)  # the end date itself is still in
    assert nxt(D(2026, 12, 5), "week", until=D(2026, 12, 11)) is None
    assert nxt(D(2026, 12, 5), "week", until=D(2026, 12, 4)) is None
    assert nxt(D(2026, 12, 5), "week", today=D(2026, 12, 20), until=D(2026, 12, 18)) is None  # the dates it missed are not made up


@pytest.mark.parametrize("unit, every", [("hour", 1), ("", 1), ("week", 0), ("week", -2)])
def test_a_rule_that_cannot_be_followed_ends_the_series(unit, every):
    assert nxt(D(2026, 12, 5), unit, every) is None


def test_dotted_dates_follow_the_open_appointment_inside_the_window():
    found = repeat.occurrences(D(2026, 12, 5), "week", 1, start=D(2026, 12, 14), end=D(2027, 1, 10))
    assert found == [D(2026, 12, 19), D(2026, 12, 26), D(2027, 1, 2), D(2027, 1, 9)]  # (12 December is before the window)
    assert repeat.occurrences(D(2026, 12, 5), "week", 2, start=D(2026, 12, 1), end=D(2027, 1, 31)) == [
        D(2026, 12, 19),
        D(2027, 1, 2),
        D(2027, 1, 16),
        D(2027, 1, 30),
    ]
    assert repeat.occurrences(D(2026, 12, 5), "day", 10, start=D(2026, 12, 1), end=D(2026, 12, 31)) == [D(2026, 12, 15), D(2026, 12, 25)]
    # nothing before or on the date of the appointment itself
    assert repeat.occurrences(D(2026, 12, 5), "week", 1, start=D(2026, 11, 1), end=D(2026, 12, 5)) == []


def test_dotted_dates_for_months_years_ends_and_limits():
    assert repeat.occurrences(D(2026, 1, 31), "month", 1, start=D(2026, 2, 1), end=D(2026, 4, 30), anchor_day=31) == [
        D(2026, 2, 28),
        D(2026, 3, 31),
        D(2026, 4, 30),
    ]
    assert repeat.occurrences(D(2026, 12, 5), "year", 1, start=D(2026, 12, 1), end=D(2029, 1, 1)) == [D(2027, 12, 5), D(2028, 12, 5)]
    assert repeat.occurrences(D(2026, 12, 5), "week", 1, start=D(2026, 12, 1), end=D(2027, 3, 1), until=D(2026, 12, 20)) == [
        D(2026, 12, 12),
        D(2026, 12, 19),
    ]
    assert len(repeat.occurrences(D(2026, 12, 5), "day", 1, start=D(2026, 12, 1), end=D(2030, 1, 1), limit=5)) == 5  # a daily rule is cut
    assert repeat.occurrences(D(2026, 12, 31), "month", 1, start=D(2027, 1, 1), end=D(2027, 3, 31), month_only=True) == [
        D(2027, 1, 31),
        D(2027, 2, 28),
        D(2027, 3, 31),
    ]
    assert repeat.occurrences(D(2026, 12, 31), "week", 1, start=D(2027, 1, 1), end=D(2027, 3, 31), month_only=True) == []
    assert repeat.occurrences(D(2026, 12, 5), "hour", 1, start=D(2026, 12, 1), end=D(2027, 1, 1)) == []
    # a window far behind the open appointment is reached without counting step by step
    assert repeat.occurrences(D(1990, 1, 1), "day", 1, start=D(2026, 12, 1), end=D(2026, 12, 3)) == [
        D(2026, 12, 1),
        D(2026, 12, 2),
        D(2026, 12, 3),
    ]


def test_the_rule_in_words_in_both_languages():
    en, de = i18n.translator("en"), i18n.translator("de")

    def row(unit, every=None, until=None):
        return {"repeat_unit": unit, "repeat_every": every, "repeat_until": until}

    def fdate(value):
        return str(value)

    assert repeat.says(row(None), en, fdate) == ""  # it does not repeat
    assert repeat.says(row("week", 1), en, fdate) == "Every week" and repeat.says(row("week", 1), de, fdate) == "Jede Woche"
    assert repeat.says(row("week", None), en, fdate) == "Every week"  # no number = every one
    assert repeat.says(row("day", 1), en, fdate) == "Every day" and repeat.says(row("day", 1), de, fdate) == "Jeden Tag"
    assert repeat.says(row("week", 2), en, fdate) == "Every 2 weeks" and repeat.says(row("week", 2), de, fdate) == "Alle 2 Wochen"
    assert repeat.says(row("month", 3), en, fdate) == "Every 3 months" and repeat.says(row("month", 3), de, fdate) == "Alle 3 Monate"
    assert repeat.says(row("month", 1), de, fdate) == "Jeden Monat" and repeat.says(row("year", 1), de, fdate) == "Jedes Jahr"
    assert repeat.says(row("year", 2, "2030-01-31"), en, fdate) == "Every 2 years, until 2030-01-31"
    assert repeat.says(row("year", 2, "2030-01-31"), de, fdate) == "Alle 2 Jahre, bis 2030-01-31"


def test_every_unit_has_its_words_in_the_form_and_in_the_list():
    for catalog in (i18n.EN, i18n.DE):
        for unit in repeat.UNITS:
            assert catalog[f"repeat_unit.{unit}"] and catalog[f"rep.u_{unit}"]
            assert catalog[f"rep.every_{unit}"] and "{n}" in catalog[f"rep.every_{unit}_n"]
