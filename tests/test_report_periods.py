"""The periods of the cost page: short spans as well as long ones (1 / 3 / 7 days, 1 / 2 weeks, 1 month), the unit in the choice ("7 days", not just 7), the span
kept when the grouping is switched (30 days -> 4 weeks -> 1 month), a number of an old address carried to the nearest choice, and an opening span that fits the
entries of the car (a car that is two months in the book is not shown on six)."""

import re
from datetime import date, timedelta

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import db, fuelstats


def test_every_grouping_offers_short_and_long_spans_and_the_defaults_are_what_they_were():
    assert fuelstats.PERIODS == {"day": (1, 3, 7, 14, 30, 60, 90), "week": (1, 2, 4, 8, 12, 26, 52), "month": (1, 3, 6, 12, 24, 36, 60)}
    assert fuelstats.DEFAULT_COUNT == {"day": 30, "week": 4, "month": 6}  # (the MCP tool and a link without a number)
    assert all(fuelstats.DEFAULT_COUNT[g] in fuelstats.PERIODS[g] for g in fuelstats.PERIODS)


@pytest.mark.parametrize(
    ("count", "group", "to", "want"),
    [
        (30, "day", "week", 4),
        (30, "day", "month", 1),
        (4, "week", "month", 1),
        (4, "week", "day", 30),
        (6, "month", "week", 26),
        (12, "month", "week", 52),
        (6, "month", "day", 90),  # (the longest span of the days: the limit)
        (1, "week", "day", 7),
        (3, "day", "week", 1),
        (1, "day", "month", 1),
        (90, "day", "month", 3),
        (7, "day", "day", 7),
    ],
)
def test_switching_the_grouping_keeps_the_time_span(count, group, to, want):
    assert fuelstats.same_span(count, group, to) == want


def _service(vid: int, when: date) -> None:
    with db.tx() as conn:
        conn.execute("INSERT INTO service(vehicle_id, date, title, cost) VALUES (?, ?, 'Work', 50)", (vid, when.isoformat()))


def test_the_opening_span_fits_the_entries(client):
    vid = create_vehicle(client, "Spans")
    today = date(2026, 12, 3)  # (a fixed day: the count of calendar months must not depend on when the test runs)
    with db.tx() as conn:
        assert fuelstats.default_months(conn, vid, today) == 6  # (no entry: the usual six)
    _service(vid, date(2026, 11, 14))
    with db.tx() as conn:
        assert fuelstats.default_months(conn, vid, today) == 3  # (November and December)
    _service(vid, date(2026, 7, 2))
    with db.tx() as conn:
        assert fuelstats.default_months(conn, vid, today) == 6  # (July ... December: six months)
    _service(vid, date(2026, 6, 30))
    with db.tx() as conn:
        assert fuelstats.default_months(conn, vid, today) == 12  # (seven months: the next choice)
    _service(vid, date(2023, 1, 5))
    with db.tx() as conn:
        assert fuelstats.default_months(conn, vid, today) == 12  # (never more than a year: the longer spans are chosen)


def _selected(page: str) -> str:
    return re.search(r'<option value="\d+" selected>([^<]+)</option>', page).group(1)


def test_the_page_opens_on_the_span_of_the_entries_and_names_the_unit(client):
    vid = create_vehicle(client, "Spans")
    base = f"/v/{slug(vid)}/costs"
    assert _selected(client.get(base).text) == "6 months"
    _service(vid, date.today() - timedelta(days=20))
    page = client.get(base).text
    assert _selected(page) == "3 months"
    options = re.findall(r'<option value="\d+"[^>]*>([^<]+)</option>', page)
    assert options == ["1 month", "3 months", "6 months", "12 months", "24 months", "36 months", "60 months"]
    days = [re.sub(r"\s+", " ", o) for o in re.findall(r'<option value="\d+"[^>]*>([^<]+)</option>', client.get(f"{base}?g=day").text)]
    assert days == ["1 day", "3 days", "7 days", "14 days", "30 days", "60 days", "90 days"]
    assert _selected(client.get(f"{base}?g=day").text) == "30 days"  # (a grouping without a number: its usual span)
    assert _selected(client.get(f"{base}?g=week").text) == "4 weeks"


def test_the_tabs_keep_the_span_and_an_old_address_is_carried_to_the_nearest_choice(client):
    vid = create_vehicle(client, "Spans")
    base = f"/v/{slug(vid)}/costs"
    page = client.get(f"{base}?g=month&n=6").text
    tabs = dict(re.findall(r'href="[^"]*(?:report|costs)\?g=(day|week|month)&amp;n=(\d+)', page.replace("&n=", "&amp;n=")))
    assert tabs == {"day": "90", "week": "26", "month": "6"}  # six months: 26 weeks, as many days as the days offer
    page = client.get(f"{base}?g=day&n=30").text
    tabs = dict(re.findall(r'href="[^"]*(?:report|costs)\?g=(day|week|month)&amp;n=(\d+)', page.replace("&n=", "&amp;n=")))
    assert tabs == {"day": "30", "week": "4", "month": "1"}
    assert _selected(client.get(f"{base}?g=day&n=365").text) == "90 days"  # (an old bookmark: 365 days)
    assert _selected(client.get(f"{base}?g=week&n=5").text) == "4 weeks"
    assert (
        client.get(f"{base}?g=day&n=1").status_code == 200 and client.get(f"{base}?g=week&n=1").status_code == 200
    )  # (the short spans draw)
    assert client.get(f"{base}?g=nonsense&n=abc").status_code == 200
