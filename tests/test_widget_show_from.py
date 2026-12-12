"""Home widgets that are there only when there is something to say (the setting *Show*, ``widgets.SHOW_*``), and the time of the last range value."""

import re
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from tests.test_web import create_vehicle, slug

from carassistant import db, i18n, status, widgets

CSS = (Path(__file__).parent.parent / "carassistant/app/carassistant/static/pc-core.css").read_text()


def _slot(html: str, key: str) -> str:
    """The markup of one widget on Home, up to the next one."""
    found = re.search(rf'data-k="{key}".*?(?=<div class="wd-slot |<section|<dialog)', html, re.S)
    assert found, f"no widget {key}"
    return found.group(0)


def test_every_choice_of_show_has_its_rule():
    for w in widgets.REGISTRY:
        for key, choices in w.options:
            if key == "from":
                for choice in choices[1:]:
                    assert f'.wgrid:not(.editing) .wd-slot[data-opt-from="{choice}"]:has(.wd-calm-{choice})' in CSS


def test_appointments_from_a_number_of_days_and_overdue_always(client):
    vid = create_vehicle(client)
    s = slug(vid)
    soon = (date.today() + timedelta(days=20)).isoformat()
    client.post(f"/v/{s}/e/appointments", data={"title": "HU", "due_date": soon, "kind": "inspection"})
    tile = _slot(client.get(f"/v/{s}").text, "appointments")
    assert "wd-calm-d14" in tile and "wd-calm-d7" in tile and "wd-calm-d30" not in tile
    past = (date.today() - timedelta(days=3)).isoformat()
    client.post(f"/v/{s}/e/appointments", data={"title": "Tyres", "due_date": past, "kind": "other"})
    assert "wd-calm-" not in _slot(client.get(f"/v/{s}").text, "appointments")


def test_the_choice_is_saved_per_widget(client):
    vid = create_vehicle(client)
    client.post(f"/v/{slug(vid)}/widgets", data={"k": ["appointments", "fuel"], "opt_appointments_from": "d30", "opt_fuel_from": "p25"})
    with db.tx() as conn:
        lay = {w.key: w for w in widgets.layout(conn, vid)}
    assert lay["appointments"].opts["from"] == "d30" and lay["fuel"].opts["from"] == "p25" and lay["service"].opts["from"] == "always"


def test_time_of_a_value_by_the_calendar():
    t = i18n.translator("de")
    now = datetime.now(UTC).astimezone().replace(hour=15, minute=0)
    at = now.replace(hour=14, minute=42)
    assert status.seen(at, t, now) == "heute, 14:42 Uhr"
    assert status.seen(at - timedelta(days=1), t, now) == "gestern, 14:42 Uhr"
    assert status.seen(at - timedelta(days=3), t, now) == "vor 3 Tagen"
    assert status.seen(None, t, now) == ""
