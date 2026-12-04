"""Every kind of due thing has ONE home on Home: a date is a thing of the Appointments tile (the inspection also of the Security tile, the one date that is a matter
of safety), a job of the plan a thing of the Workshop tile - never of all three (a first aid kit that was 55 days overdue once stood in every one of them)."""

import re
from datetime import date, timedelta

from tests.test_web import create_vehicle, slug

from carassistant import db, summary


def _slot(page: str, key: str) -> str:
    """The HTML of one tile of Home (up to the next one)."""
    start = page.index(f'data-k="{key}"')
    ends = [
        i
        for i in (
            page.find('data-k="', start + 1),
            page.find('<section class="wd-start"', start),
            page.find('<a class="wd wd-addtile"', start),
        )
        if i != -1
    ]
    return page[start : min(ends)]


def _date(vid: int, title: str, days: int, kind: str = "other") -> None:
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO appointments(vehicle_id, title, due_date, kind) VALUES(?, ?, ?, ?)",
            (vid, title, (date.today() + timedelta(days=days)).isoformat(), kind),
        )


def _job(vid: int, title: str, due_in: int) -> int:
    """A job of the plan (every 12 months) that falls due in ``due_in`` days; returns the days it really is away (a leap day may move it by one)."""
    last = summary.add_months(date.today() + timedelta(days=due_in), -12)
    with db.tx() as conn:
        conn.execute("INSERT INTO tasks(vehicle_id, title, interval_months, last_date) VALUES(?, ?, 12, ?)", (vid, title, last.isoformat()))
    return (summary.add_months(last, 12) - date.today()).days


def test_a_date_that_is_overdue_is_in_the_appointments_tile_and_nowhere_else(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    _date(vid, "First aid kit", -55)
    page = client.get(base).text
    tile = _slot(page, "appointments")
    assert "First aid kit" in tile and 'class="wd-count overdue"' in tile and "<b>55</b>" in tile and "days overdue" in tile
    assert 'data-k="service"' not in page  # no job of the plan, no visit: the Workshop has nothing to say
    assert (
        'data-k="security"' not in page and "1 open" not in page
    )  # nothing the car reports and no inspection: the Security tile is not there
    assert "1 overdue" not in page  # and no count anywhere calls it a job
    security = client.get(f"{base}/security").text
    assert "First aid kit" not in security and "No inspection is due." in security  # the Security page lists the inspection only
    assert "First aid kit" in client.get(f"{base}/e/appointments").text  # its home


def test_the_inspection_is_a_matter_of_safety_and_counts_in_the_security_tile_too(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    _date(vid, "Main inspection", 10, "inspection")
    _date(vid, "Insurance", 5, "insurance")  # a date, but of no concern to the Security page
    page = client.get(base).text
    security = _slot(page, "security")
    assert "1 open" in security and "Next inspection" in security
    assert "Main inspection" in client.get(f"{base}/security").text and "Insurance" not in client.get(f"{base}/security").text
    assert "Main inspection" in _slot(page, "appointments") or "Insurance" in _slot(
        page, "appointments"
    )  # (and both are dates of the Appointments)
    assert 'data-k="service"' not in page


def test_the_workshop_tile_shows_what_is_coming_of_the_plan_and_no_date(client):
    vid = create_vehicle(client)
    first = _job(vid, "Oil change", 10)
    second = _job(vid, "Wipers", 20)
    _job(vid, "Brake fluid", 25)
    _job(vid, "Cabin filter", 28)
    _date(vid, "First aid kit", -55)
    work = _slot(client.get(f"/v/{slug(vid)}").text, "service")
    assert '<div class="wd-v">Oil change</div>' in work and f"in {first} days" in work and "Workshop" in work
    rows = re.findall(r'<div class="wd-next wd-lv2"><span>(.*?)</span><b class="(\w+)">([^<]*)', work)  # the rows of the standard level
    assert [r[0] for r in rows] == ["Wipers", "Brake fluid"] and rows[0][
        2
    ] == f"in {second} days"  # the first and two more that are near - not all
    assert '<i class="wd-lvn">+1</i>' in work  # one more is left out
    assert re.findall(r'<div class="wd-next wd-lv3"><span>(.*?)</span>', work) == ["Cabin filter"]  # the detailed level has it, too
    assert "First aid kit" not in work


def test_the_workshop_tile_takes_its_colour_from_what_it_names_first_and_links_to_the_inspections(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    _job(vid, "Wipers", -5)  # only a job that was just missed: the tile is red ...
    work = _slot(client.get(base).text, "service")
    assert "st-warn" in work and '<div class="wd-v">Wipers</div>' in work and f'href="{base}/e/tasks"' in work
    _job(
        vid, "Oil change", 10
    )  # ... a job that is coming takes the first place and the colour; the one that was missed is a red line under it
    work = _slot(client.get(base).text, "service")
    assert "st-soon" in work and '<div class="wd-v">Oil change</div>' in work
    assert re.findall(r'<div class="wd-next wd-lv2"><span>(.*?)</span><b class="(\w+)">([^<]*)', work) == [
        ("Wipers", "overdue", "5 days overdue")
    ]


def test_the_workshop_tile_without_a_plan_names_the_last_visit(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("INSERT INTO service(vehicle_id, date, title) VALUES(?, ?, 'Brake pads')", (vid, date.today().isoformat()))
    work = _slot(client.get(f"/v/{slug(vid)}").text, "service")
    assert "Brake pads" in work and "last:" in work and f'href="/v/{slug(vid)}/e/service"' in work


def test_the_appointments_tile_shows_what_is_coming_first_and_three_at_most(client):
    vid = create_vehicle(client)
    for title, n in (("First aid kit", -55), ("Tax", 200), ("Insurance", 120), ("Inspection", 12), ("Tyres", -4), ("Old", -80)):
        _date(vid, title, n)
    tile = _slot(client.get(f"/v/{slug(vid)}").text, "appointments")
    assert (
        'class="wd-count soon"' in tile and "<b>12</b>" in tile and '<div class="wd-v">Inspection</div>' in tile
    )  # what is coming: on top
    rows = re.findall(
        r'<div class="wd-next wd-(?:lv2|lvn)"><span>(.*?)</span><b class="(\w+)">([^<]*)', tile
    )  # what the standard level shows
    assert rows == [
        ("Tyres", "overdue", "4 days overdue"),
        ("Insurance", "ok", "in 120 days"),
        ("2 overdue", "overdue", "!"),
    ]  # just missed, further ahead
    assert '<i class="wd-lvn">+1</i>' in tile  # one more to come is left out; the two that have been late for long are one line
    assert re.findall(r'<div class="wd-next wd-lv3"><span>(.*?)</span>', tile) == [
        "Tax",
        "First aid kit",
        "Old",
    ]  # (the detailed level has them, too)


def test_the_attention_list_follows_the_same_order_and_every_row_leads_to_its_own_page(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    _date(vid, "First aid kit", -55)
    _date(vid, "Insurance", 9)
    _job(vid, "Wipers", 3)
    tile = _slot(client.get(base).text, "attention")
    assert tile.index("Wipers") < tile.index("Insurance") < tile.index("First aid kit")  # coming first, late for long last
    assert (
        'class="wd st-' not in tile.split(">")[0] and f'href="{base}/e/appointments"' in tile and f'href="{base}/e/tasks#job-' in tile
    )  # rows are links, the tile is none


def test_the_count_of_jobs_in_the_hero_chip_and_the_list_of_cars_counts_the_plan_only(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    _job(vid, "Oil change", 10)
    _date(vid, "First aid kit", -55)
    home, cars = client.get(base).text, client.get("/vehicles").text
    assert "1 due soon" in home and "1 overdue" not in home  # the kit is no job: it is not counted among the jobs
    assert "1 due soon" in cars and "1 overdue" not in cars
    _job(vid, "Wipers", -5)
    assert "1 overdue" in client.get(base).text and "1 overdue" in client.get("/vehicles").text
