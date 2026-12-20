"""Done of a job (Maintenance), at the top of the window of Edit: it writes today as the last completion AND a line into the service book - always, there is no switch (owner's order
2026-12-05: what was done stands in the book) - unless the book has an entry of today that counts for this job already (it names a keyword of the job or carries
its title): then that entry is the line. The cards stand in the order of the tile on top: overdue, soon, the rest - each the one that waits longest first - and the
jobs whose reminders are off last."""

import re
from datetime import date, timedelta

from tests.test_web import create_vehicle, slug

from carassistant import db, summary


def _today() -> str:  # read when it is used, not once at import: a run that crosses midnight must not compare two different days
    return date.today().isoformat()


def _job(vid, title, keywords="", months=12, last_days_ago=None, muted=0):
    last = (date.today() - timedelta(days=last_days_ago)).isoformat() if last_days_ago is not None else None
    with db.tx() as conn:
        return conn.execute(
            "INSERT INTO tasks(vehicle_id, title, keywords, interval_months, last_date, muted) VALUES(?,?,?,?,?,?)",
            (vid, title, keywords, months, last, muted),
        ).lastrowid


def _book(vid):
    with db.tx() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM service WHERE vehicle_id = ? ORDER BY id", (vid,))]


def _done(client, vid, job, **form):
    assert client.post(f"/v/{vid}/maintenance/{job}/done", data=form).status_code == 303


def test_done_writes_the_job_and_a_line_into_the_service_book(client):
    vid = create_vehicle(client)
    oil = _job(vid, "Oil change", keywords="oil")
    _done(client, vid, oil, km="51000")
    with db.tx() as conn:
        job = conn.execute("SELECT * FROM tasks WHERE id = ?", (oil,)).fetchone()
        assert (job["last_date"], job["last_km"]) == (_today(), 51000)  # the job is done ...
        assert summary.task_last(conn, vid, job) == (_today(), 51000)  # ... and the book, which the job reads, says the same
    [line] = _book(vid)  # ... and the book has the line
    assert (line["title"], line["date"], line["odometer_km"]) == ("Oil change", _today(), 51000)
    assert line["cost"] is None and line["workshop"] is None and not line["notes"]  # (what the person adds to the line later)
    assert "Oil change" in client.get(f"/v/{slug(vid)}/service").text


def test_done_without_a_km_takes_the_odometer_for_the_line_too(client):
    vid = create_vehicle(client)  # (a car at 50 000 km)
    job = _job(vid, "Wiper blades")
    _done(client, vid, job)
    with db.tx() as conn:
        assert conn.execute("SELECT last_km FROM tasks WHERE id = ?", (job,)).fetchone()["last_km"] == 50000
    assert [(r["title"], r["odometer_km"]) for r in _book(vid)] == [("Wiper blades", 50000)]


def test_done_always_writes_the_line_there_is_no_switch(client):
    """What was done stands in the book, whatever a post says: an old page (it posted no ``book``, or ``book=0`` with its switch off) gets the line as well."""
    vid = create_vehicle(client)
    oil = _job(vid, "Oil change", keywords="oil")
    brake = _job(vid, "Brake fluid")
    wipers = _job(vid, "Wiper blades")
    _done(client, vid, oil, km="51000", book="0")
    _done(client, vid, brake, km="51000", book="")
    _done(client, vid, wipers, km="51000", book="1")
    assert [r["title"] for r in _book(vid)] == ["Oil change", "Brake fluid", "Wiper blades"]


def test_no_second_line_when_the_book_has_an_entry_of_today_for_the_job(client):
    vid = create_vehicle(client)
    base = f"/v/{vid}/service"
    oil = _job(vid, "Engine oil", keywords="oil, filter")
    client.post(
        base, data={"date": _today(), "title": "Oil + filter service", "workshop": "Example Garage", "cost": "120"}
    )  # the person entered it first
    _done(client, vid, oil, km="51000")
    assert [r["title"] for r in _book(vid)] == ["Oil + filter service"]  # a keyword of the job is in it: that entry is the line
    brake = _job(vid, "Brake fluid")  # no keywords: the same title does it, whatever the case
    client.post(base, data={"date": _today(), "title": "brake FLUID"})
    _done(client, vid, brake, km="51000")
    assert len(_book(vid)) == 2
    wipers = _job(vid, "Wiper blades")  # nothing of today for this one: its line is written ...
    _done(client, vid, wipers, km="51000")
    assert len(_book(vid)) == 3
    _done(client, vid, wipers, km="51000")  # ... once: the second press of the day finds it
    assert [r["title"] for r in _book(vid)] == ["Oil + filter service", "brake FLUID", "Wiper blades"]


def test_an_entry_of_another_day_or_for_another_job_does_not_stand_in(client):
    vid = create_vehicle(client)
    oil = _job(vid, "Engine oil", keywords="oil")
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    client.post(f"/v/{vid}/service", data={"date": yesterday, "title": "Oil change"})  # the same work - but yesterday
    client.post(f"/v/{vid}/service", data={"date": _today(), "title": "Tyre pressure check"})  # today - but another job
    _done(client, vid, oil, km="51000")
    assert [(r["title"], r["date"]) for r in _book(vid)] == [
        ("Oil change", yesterday),
        ("Tyre pressure check", _today()),
        ("Engine oil", _today()),
    ]


def test_done_changes_only_the_job_of_its_own_car(client):
    a, b = create_vehicle(client, "A"), create_vehicle(client, "B")
    oil = _job(a, "Engine oil")
    _done(client, b, oil, km="51000")  # the job belongs to A: nothing of it is done through B
    with db.tx() as conn:
        assert conn.execute("SELECT last_date, last_km FROM tasks WHERE id = ?", (oil,)).fetchone()["last_date"] is None
    assert _book(a) == [] and _book(b) == []


def test_done_stands_once_at_the_top_of_the_window_of_edit(client):
    """Owner's order 2026-12-05: no Done button next to Edit - it said Done twice. The line of the card holds Edit only; its window starts with Done (the odometer and
    ONE button, nothing to switch), then the form of the job."""
    vid = create_vehicle(client)
    oil = _job(vid, "Engine oil", last_days_ago=500)  # (overdue by months: one badge says how long)
    page = client.get(f"/v/{slug(vid)}/maintenance").text
    card = page.split(f'id="job-{oil}"')[1].split("</article>")[0]
    assert "data-za-done" not in card and 'class="za-done"' not in card  # no Done button next to Edit, no second window
    acts = card[card.index('class="za-acts"') : card.index('class="za-edit"')]
    assert "data-za-edit" in acts and acts.count("<button") == 1  # the line of the card holds the Edit button and nothing else
    edit = card[card.index('class="za-edit"') :]
    assert (
        edit.count(f"/maintenance/{oil}/done") == 1 and card.count("<span>Done</span>") == 1
    )  # Done: ONE form, ONE button on the whole card
    done = edit[: edit.index('class="eq-edit tp-form"')]  # (the form of the job comes second)
    assert f"/maintenance/{oil}/done" in done  # Done is on top ...
    assert 'name="km"' in done and done.count("<button") == 1  # ... the odometer and one button ...
    assert 'name="book"' not in done and 'type="checkbox"' not in done  # ... and nothing to switch: the book always gets its line
    assert card.count("days overdue") == 1  # how long it is late: said once (the badge), not again in the line of the due point
    assert "due on" in card  # the point it is due at stays


def test_the_cards_stand_in_the_order_of_the_tile_on_top(client):
    vid = create_vehicle(client)
    fine = _job(vid, "A fine", last_days_ago=10)  # due in ~11 months
    late = _job(vid, "B late", last_days_ago=400)  # ~35 days late
    later = _job(vid, "C later", last_days_ago=500)  # ~135 days late: waits longest
    soon = _job(vid, "D soon", last_days_ago=340)  # due in ~25 days
    near = _job(vid, "F near", last_days_ago=300)  # in order, but due in ~2 months
    off = _job(vid, "E silent", last_days_ago=500, muted=1)  # late, but its reminders are off
    page = client.get(f"/v/{slug(vid)}/maintenance").text
    cards = [int(i) for i in re.findall(r'<article class="card za-card[^"]*" id="job-(\d+)"', page)]
    assert cards == [later, late, soon, near, fine, off]
    tile = [int(i) for i in re.findall(r'href="#job-(\d+)"', page)]
    assert tile == [later, late, soon]  # (the tile on top lists the same jobs in the same order)
