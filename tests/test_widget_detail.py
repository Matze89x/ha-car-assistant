"""The amount of information of the tiles Security, Workshop, Appointments and Everything due (the widget setting "detail": standard, simple, detailed).
A tile carries every row it can show; the level only hides some of them in the stylesheet - so the setting shows at once, without a new page."""

import html
import json
import re
from datetime import date, timedelta
from pathlib import Path

from tests.test_due_ranking import REF, _appointments, _readings, _task
from tests.test_status import seed
from tests.test_web import create_vehicle, slug

from carassistant import db, summary, widgets

CSS = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "static" / "pc-core.css"
TILES = ("security", "service", "appointments", "attention")


def _slot(page: str, key: str) -> str:
    """The markup of one widget slot of Home."""
    start = page.index(f'data-k="{key}"')
    rest = page[start:]
    end = rest.find('<div class="wd-slot', 10)
    return rest if end < 0 else rest[:end]


def _days(*offsets: int) -> list[str]:
    return [(date.today() + timedelta(days=n)).isoformat() for n in offsets]


def test_four_tiles_offer_the_amount_of_information_and_standard_is_the_default():
    for key in TILES:
        w = widgets.BY_KEY[key]
        assert ("detail", ("normal", "simple", "detailed")) in w.options and w.opts["detail"] == "normal", key
    assert widgets.BY_KEY["attention"].options[0] == ("columns", ("auto", "one", "two"))  # the columns of the list are still there
    assert not widgets.BY_KEY[
        "attention"
    ].on  # the list over everything is for those who want it: the tiles of the pages show the same things
    assert all(widgets.BY_KEY[k].on for k in ("security", "service", "appointments"))


def test_the_level_is_saved_per_tile_and_an_unknown_choice_keeps_the_old_one(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    order = [w.key for w in widgets.REGISTRY]
    form = {"k": order, **{f"on_{k}": "1" for k in order}, "opt_service_detail": "detailed", "opt_security_detail": "simple"}
    client.post(f"{base}/widgets", data=form)
    with db.tx() as conn:
        chosen = {w.key: w.opts["detail"] for w in widgets.layout(conn, vid) if w.key in TILES}
    assert chosen == {"security": "simple", "service": "detailed", "appointments": "normal", "attention": "normal"}
    client.post(f"{base}/widgets", data={**form, "opt_service_detail": "bogus"})
    with db.tx() as conn:
        assert next(w for w in widgets.layout(conn, vid) if w.key == "service").opts["detail"] == "detailed"
    client.post(
        f"{base}/appointments", data={"title": "HU", "due_date": _days(5)[0], "kind": "inspection"}
    )  # tiles show only with something to say
    seed(vid, doors=json.dumps({"front_left": True}))  # (the Security tile with what the car reports)
    page = client.get(base).text
    assert 'data-opt-detail="simple"' in _slot(page, "security") and 'data-opt-detail="normal"' in _slot(
        page, "appointments"
    )  # what the stylesheet goes by


def test_a_tile_saved_before_it_had_a_level_keeps_its_size(client):
    """The levels came to tiles that had a size long before: an older save has no options and must not set the size back."""
    vid = create_vehicle(client)
    with db.tx() as conn:
        db.set_setting(
            conn, f"home.widgets.{vid}", json.dumps([{"k": "security", "s": "m", "on": True}, {"k": "odometer", "s": "s", "on": True}])
        )
        lay = {w.key: w for w in widgets.layout(conn, vid)}
    assert lay["security"].size == "m"  # kept
    assert lay["odometer"].size == "m"  # (a widget whose looks came later still starts from its own size)


def test_the_tile_of_dates_has_up_to_six_rows_and_the_standard_ones_are_the_first(conn, vehicle):
    _appointments(conn, vehicle, *[(f"D{n}", n) for n in (2, 5, 9, 12, 20, 25, 40, 60)], ("Old", -90))
    out = summary.appointment_outlook(conn, vehicle, REF)
    assert len(out["shown"]) == 3 and len(out["deep"]) == summary.DEEP_DUE
    assert [i.title for i in out["deep"]][:3] == [i.title for i in out["shown"]]  # the standard level is the beginning of the detailed one
    assert (
        out["more"] == 5 and out["deep_more"] == 2
    )  # six more come after the first three (five still to come, the old one is late); after six: D40 and D60 ...
    assert out["more_late"] == 1 and out["deep_more_late"] == 1  # ... and the old one is counted as late in both


def test_the_tile_of_the_workshop_has_the_first_jobs_of_the_plan_and_whatever_the_standard_level_shows(conn, vehicle):
    _readings(conn, vehicle, (-100, 14500), (0, 24500))  # 100 km a day
    for n in range(6):  # six jobs in kilometres that are ten to twenty days away, but not near their limit by their state
        _task(conn, vehicle, f"K{n + 1}", km=10000, last_km=16000 + 100 * n)
    _task(conn, vehicle, "Soon", months=12, last_date=summary.add_months(REF + timedelta(days=29), -12).isoformat())
    out = summary.workshop_outlook(conn, vehicle, 24500, REF)
    assert [i.title for i in out["shown"]] == ["K1", "Soon"]
    assert {i.id for i in out["shown"]} <= {
        i.id for i in out["deep"]
    }  # a job that stands lower in the plan than the sixth place is still in the detailed level
    assert [i.title for i in out["deep"]] == ["K1", "K2", "K3", "K4", "K5", "K6", "Soon"] and out["deep_more"] == 0


def test_the_dates_tile_carries_the_rows_of_every_level(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    for n, day in enumerate(_days(2, 5, 9, 12, 20, 25, 40, 60)):
        client.post(f"{base}/appointments", data={"title": f"Date {n}", "due_date": day, "kind": "other"})
    tile = _slot(client.get(base).text, "appointments")
    assert tile.count('class="wd-next"') == 5 and 'class="wd-rows wd-lv3"' in tile  # the detailed level: five more dates as rows
    assert 'wd-s wd-lvn wd-clamp">Then: Date 1<' in tile  # the standard level: one line about what follows
    assert "<i>+2</i>" in tile  # ... and "+ n more" under the six


def test_the_list_over_everything_carries_two_four_and_eight_rows(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    for n in range(10):
        client.post(f"{base}/appointments", data={"title": f"Late {n}", "due_date": _days(-3 - n)[0], "kind": "other"})
    tile = _slot(client.get(base).text, "attention")
    rows = re.findall(r'<li class="wd-li([^"]*)">', tile)
    assert (
        rows == [""] * 2 + [" wd-lv2"] * 2 + [" wd-lv3"] * 4
    )  # two rows in every level, two more from the standard level up, four more in the detailed one
    assert 'wd-more wd-lvs">+8' in tile and 'wd-more wd-lvn">+6' in tile and 'wd-more wd-lv3">+2' in tile  # 10 - 2, 10 - 4, 10 - 8


def test_the_security_tile_in_detail_names_what_is_open_and_the_locking_and_no_date(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    seed(vid, doors=json.dumps({"front_left": True, "rear_left": False}), locked="unlocked")
    client.post(f"{base}/appointments", data={"title": "HU", "due_date": _days(100)[0], "kind": "inspection"})
    tile = _slot(client.get(base).text, "security")
    rows = re.findall(r'<div class="wd-next"><span>([^<]*)</span><b class="([a-z]+)">([^<]*)', tile)
    assert rows == [("Central locking", "soon", "Unlocked"), ("Front left door", "soon", "open")]
    assert 'class="wd-rows wd-lv3"' in tile and 'wd-s wd-lvn wd-clamp">Front left door<' in tile  # standard: what is open, in one line
    assert "Next inspection" not in tile  # the car itself: the date of the inspection is the Appointments tile's
    assert "1 open" in tile


def test_an_inspection_date_never_makes_the_security_tile_not_even_a_late_one(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    client.post(f"{base}/appointments", data={"title": "HU", "due_date": _days(10)[0], "kind": "inspection"})
    client.post(f"{base}/appointments", data={"title": "HU old", "due_date": _days(-4)[0], "kind": "inspection"})
    page = client.get(base).text
    assert 'data-k="security"' not in page  # the car reports nothing: no tile - a date is the Appointments tile's
    assert 'data-k="appointments"' in page


def test_the_stylesheet_hides_each_level_what_it_does_not_show():
    css = CSS.read_text()
    assert '.wd-slot[data-opt-detail="simple"] :is(.wd-lv2, .wd-lv3, .wd-lvn)' in css  # simple: the essentials
    assert (
        '.wd-slot[data-opt-detail="normal"] :is(.wd-lv3, .wd-lvs)' in css
    )  # standard: not the extra rows, not the note of the simple level
    assert '.wd-slot[data-opt-detail="detailed"] :is(.wd-lvn, .wd-lvs)' in css  # detailed: not the notes of the other levels
    assert re.search(r'data-opt-detail="detailed"\] :is\(\.wd-lvn, \.wd-lvs\)\s*\{ display: none; \}', css)


def test_the_labels_of_the_setting_are_in_the_settings_window_and_the_editor(client):
    vid = create_vehicle(client)
    page = client.get(f"/v/{slug(vid)}").text
    labels = json.loads(html.unescape(re.search(r'data-labels="([^"]+)"', page).group(1)))
    assert labels["detail"] == "Amount of information" and labels["detail.simple"] == "Simple" and labels["detail.detailed"] == "Detailed"
    editor = client.get(f"/v/{slug(vid)}/widgets").text
    assert editor.count('name="opt_service_detail"') == 1 and "Amount of information" in editor
