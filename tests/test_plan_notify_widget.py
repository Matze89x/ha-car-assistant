"""The message and the widget of a plan you make yourself (docs/integrations.md, "Reminders and plans"): the message has its own switch and its own range per
person and car (like the low tank), the question *was it added?* is told again every few days until it is answered, an additive that is next is told ONCE
when the range falls under the value; the widget on Home shows only while it has something to say and stands first until it is moved."""

import re
from datetime import UTC, datetime, timedelta

from tests.test_plan_editable import _car, _install, _refuel, _save, _status, _the_future
from tests.test_user_notify import _admin, _set

from carassistant import db, ha, notify, reminders, widgets

ADDON, RULE = "plan-edit", "plan"


def _range(vid, km):
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'range_km', ?, ?) "
            "ON CONFLICT(vehicle_id, key) DO UPDATE SET value = excluded.value, updated = excluded.updated",
            (vid, str(km), datetime.now(UTC).isoformat()),
        )


def _ready_car(client, stops="1,0", range_km="200"):
    """A car with the plan running; the first stop (by default) is an additive."""
    vid, slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops=stops, names=("Alpha", "", "", ""), amounts=("250", "", "", ""), range_km=range_km)
    return vid, slug


def _listen(monkeypatch):
    sent = []
    monkeypatch.setattr(ha, "call_service", lambda domain, service, payload: (sent.append(payload["message"]) or True, ""))
    return sent


def _check(now):
    notify._recent.clear()  # (the same words to the same person within minutes go out once: not what these tests are about)
    with db.tx() as conn:
        return notify.check_users(conn, now)


# ---------------------------------------------------------------- the switch and the range of the message


def test_a_plan_you_make_yourself_has_a_message_of_its_own_and_the_generic_one_stays_out(client):
    _admin(client)
    vid, _slug = _ready_car(client)
    with db.tx() as conn:
        car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        offered = notify.offered_events(conn, car)
    assert "plan" in offered and "reminder" not in offered  # the plan is not one of the plain reminders
    page = client.get("/settings/user").text
    assert f'name="ev_{vid}" value="plan"' in page and f'name="pk_{vid}"' in page  # the switch and, under it, the range
    assert 'name="ev_new" value="plan"' in page and 'name="pk_new"' in page


def test_the_range_of_the_message_is_kept_per_person_and_car_in_the_units_shown(client):
    uid = _admin(client)
    vid, _slug = _ready_car(client)
    client.post("/settings/notifications/matrix", data={f"ev_{vid}": ["plan"], f"pk_{vid}": "150", "pk_new": "0"})
    with db.tx() as conn:
        matrix = notify.matrix(conn, uid)
        car = matrix["cars"][0]
        assert (
            car["plan_km"] == 150 and car["plan_km_ph"] == 200
        )  # (the grey number says what an empty field means: the range of the plan itself)
        assert matrix["plan_km"] == 0 and notify.plan_threshold(conn, uid, {"id": vid}) == 150
    client.post("/settings/notifications/matrix", data={f"ev_{vid}": ["plan"], f"pk_{vid}": "", "pk_new": ""})
    with db.tx() as conn:
        assert (
            notify.plan_threshold(conn, uid, {"id": vid}) is None and notify.matrix(conn, uid)["plan_km"] is None
        )  # empty = the plan's own
    client.post("/settings/notifications/matrix", data={f"ev_{vid}": ["plan"], f"pk_{vid}": "999999"})
    with db.tx() as conn:
        assert notify.plan_threshold(conn, uid, {"id": vid}) == notify.PLAN_KM_MAX  # held to a sensible value
    client.post("/settings/notifications/matrix", data={f"ev_{vid}": ["plan"], f"pk_{vid}": "abc"})
    with db.tx() as conn:
        assert notify.plan_threshold(conn, uid, {"id": vid}) is None  # not a number: the plan's own


def test_a_car_that_came_later_starts_with_the_choice_for_new_cars(client):
    uid = _admin(client)
    client.post("/settings/notifications/matrix", data={"pk_new": "120"})  # the choice for new cars ...
    vid, _slug = _ready_car(client)  # ... a car that is added afterwards has no row of its own yet
    with db.tx() as conn:
        assert notify.plan_threshold(conn, uid, {"id": vid}) == 120


# ---------------------------------------------------------------- what is told, and when


def test_the_question_is_told_again_every_few_days_until_it_is_answered(client, monkeypatch):
    uid = _admin(client)
    vid, _slug = _ready_car(client)
    sent = _listen(monkeypatch)
    with db.tx() as conn:
        _set(conn, uid, "mobile_app_phone", ["plan"], vid)
    _refuel(vid, _the_future(1))  # a refuel at the stop with the additive: the plan asks
    now = datetime.now(UTC)
    assert _check(now) == 1 and "Alpha" in sent[0] and "added" in sent[0]
    assert _check(now + timedelta(days=1)) == 0  # told already
    assert _check(now + timedelta(days=4)) == 1  # not answered: asked again
    with db.tx() as conn:
        assert reminders.plan_answer(conn, vid, ADDON, RULE, True)
    assert _check(now + timedelta(days=8)) == 0  # answered: nothing more


def test_an_additive_that_is_next_is_told_once_when_the_range_falls_under_the_value(client, monkeypatch):
    uid = _admin(client)
    vid, _slug = _ready_car(client, range_km="200")
    sent = _listen(monkeypatch)
    with db.tx() as conn:
        _set(conn, uid, "mobile_app_phone", ["plan"], vid)
    now = datetime.now(UTC)
    _range(vid, 300)
    assert _check(now) == 0 and sent == []  # plenty of range: nothing to prepare yet
    _range(vid, 150)
    assert _check(now) == 1 and "Alpha" in sent[0] and "250 ml" in sent[0] and "150" in sent[0]
    assert _check(now + timedelta(days=10)) == 0  # told ONCE for this refuel, however long the range stays low
    # a refuel with the additive, the answer yes, and the plan comes round to the additive again: that is another occasion
    _refuel(vid, _the_future(1))
    _status(vid)  # (the plan sees the refuel and asks)
    with db.tx() as conn:
        assert reminders.plan_answer(conn, vid, ADDON, RULE, True)
        assert reminders.plan_set(conn, vid, ADDON, RULE, step=0)
    assert _check(now + timedelta(days=11)) == 1 and "Alpha" in sent[-1]


def test_a_range_of_the_persons_own_decides_instead_of_the_plans(client):
    uid = _admin(client)
    t = notify.i18n.translator("en")
    now = datetime.now(UTC)
    # (range now, the person's own value, is it told?) - the plan itself shows under 200
    for reach, own, told in [(300, "400", True), (300, "100", False), (300, "0", True), (150, "100", False), (150, "", True)]:
        vid, _slug = _ready_car(client, range_km="200")
        _range(vid, reach)
        client.post("/settings/notifications/matrix", data={f"ev_{vid}": ["plan"], f"pk_{vid}": own})
        with db.tx() as conn:
            vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
            lines, _keys, pages = notify._lines_for(conn, vehicle, {"plan"}, now, f"u{uid}", t, uid)
        assert bool(lines) is told, (reach, own, lines)
        if told:
            assert pages == {f"/pages/{ADDON}"}  # a tap opens the page of the plan


def test_the_generic_message_of_a_reminder_does_not_carry_a_plan_you_make_yourself(client, monkeypatch):
    uid = _admin(client)
    vid, _slug = _ready_car(client)
    sent = _listen(monkeypatch)
    _range(vid, 100)  # an additive is next and the range is low: the plan is due
    assert _status(vid)["due"] is True
    with db.tx() as conn:
        _set(conn, uid, "mobile_app_phone", ["reminder"], vid)  # the switch of the plain reminders
    assert _check(datetime.now(UTC)) == 0 and sent == []
    with db.tx() as conn:
        _set(conn, uid, "mobile_app_phone", ["plan"], vid)
    assert _check(datetime.now(UTC)) == 1


def test_with_the_reminder_off_nothing_is_told(client, monkeypatch):
    uid = _admin(client)
    vid, _slug = _ready_car(client)
    sent = _listen(monkeypatch)
    _save(vid, stops="1,0", names=("Alpha", "", "", ""), amounts=("250", "", "", ""), on=False)
    _range(vid, 100)
    with db.tx() as conn:
        _set(conn, uid, "mobile_app_phone", ["plan"], vid)
    assert _check(datetime.now(UTC)) == 0 and sent == []


# ---------------------------------------------------------------- the widget on Home


def _plan_slot(page):
    """The classes of the plan widget's own place on Home (other tiles may wait out of sight, too: the car data of a car that only reports its range)."""
    return re.search(rf'<div class="(wd-slot[^"]*)" data-k="x-{ADDON}-{RULE}"', page).group(1)


def test_the_widget_waits_out_of_sight_and_shows_when_there_is_something_to_say(client):
    vid, slug = _ready_car(client, stops="0,1", range_km="200")  # the first stop is a plain refuel: nothing to add next
    _range(vid, 450)
    page = client.get(f"/v/{slug}").text
    assert "data-wd-idle" in page and 'class="wd-slot m idle"' in page  # a place for the layout editor, no tile
    assert "wd-plan" not in page
    _range(vid, 150)  # low range, nothing to add: calm
    page = client.get(f"/v/{slug}").text
    assert "wd-plan calm" in page and "idle" not in _plan_slot(page) and "nothing to add" in page.lower()
    _save(vid, stops="1,0", names=("Alpha", "", "", ""), amounts=("250", "", "", ""), range_km="200")
    _range(vid, 450)
    assert "idle" in _plan_slot(client.get(f"/v/{slug}").text)  # an additive is next but the range is high: still out of sight
    _range(vid, 150)
    page = client.get(f"/v/{slug}").text
    assert "wd-plan" in page and "wd-plan calm" not in page and "Alpha (250 ml)" in page  # an additive to have ready: it stands out
    _refuel(vid, _the_future(1))  # the refuel with the additive: the question, answered right in the widget
    page = client.get(f"/v/{slug}").text
    assert "wd-plan ask" in page and 'name="answer" value="yes"' in page and "wd-ask" in page


def test_the_widget_of_a_plan_stands_first_and_wide_until_it_is_moved(client):
    vid, _slug = _ready_car(client)
    with db.tx() as conn:
        first = widgets.layout(conn, vid)[0]
    assert first.key == f"x-{ADDON}-{RULE}" and first.size == "m" and first.top
    with db.tx() as conn:  # once the person arranged the layout, it keeps its place
        keys = [w.key for w in widgets.layout(conn, vid)]
        keys.append(keys.pop(0))
        widgets.save(conn, vid, keys, {}, set(keys))
        assert widgets.layout(conn, vid)[-1].key == f"x-{ADDON}-{RULE}"


def test_the_plan_widget_is_listed_for_moving_even_when_it_has_nothing_to_say(client):
    vid, slug = _ready_car(client, stops="0,1")
    _range(vid, 450)
    page = client.get(f"/v/{slug}").text
    assert f'data-k="x-{ADDON}-{RULE}"' in page  # in the grid (hidden by the style until the layout is edited), so the editor can move it
    assert ".wgrid.editing .wd-slot.idle" in client.get("/static/pc-core.css").text


# ---------------------------------------------------------------- the page


def test_the_page_has_the_info_in_its_header_and_three_windows(client):
    _vid, slug = _ready_car(client)
    page = client.get(f"/v/{slug}/pages/{ADDON}").text
    assert 'data-open="plan-info"' in page and '<dialog id="plan-info"' in page  # the (i) at the top right opens "How it works"
    assert page.count("<li>") >= 4 and "pl-howto" not in page  # (no card of its own any more)
    for cls in ("pl-adds", "pl-plan", "pl-rem"):
        assert f'class="card pl-win {cls}"' in page, cls
    assert (
        page.index("pl-adds") < page.index("card pl-win pl-plan") < page.index("pl-rem")
    )  # the additives first, then the stops that use them, then the reminder
    assert (
        page.count('class="form-bar pl-bar"') == 3 and page.count("data-win-edit") == 3
    )  # each window has its own Edit and its own Save and f"{slug}/reminders/{ADDON}/{RULE}/plan" in page
    assert "/settings/user#notifications" in page  # the way to the message and its range
    assert "Notifications" in page


def test_the_old_form_of_a_plan_has_no_info_window(client):
    from test_pagemods import PLAN_PKG

    vid, slug = _car(client)
    _install(vid, PLAN_PKG)
    page = client.get(f"/v/{slug}/pages/plan-demo").text
    assert "plan-info" not in page and "pl-steps" in page
