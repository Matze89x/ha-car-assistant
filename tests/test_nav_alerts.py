"""Alert dots on the tabs: a page with an open point (overdue / due soon) gets a dot, Home never does. Every kind of point has its own page: a job of the plan
the Workshop, a date the Appointments (the inspection too: no date belongs to Security) and what the car reports Security.
The list of More puts the same dot on the ROW of every page that carries an open point (owner's order 2026-12-05: the dot on More said that something is
open, but not where)."""

import json
import re
from datetime import UTC, datetime

from tests.test_refuel_complete import _noticed
from tests.test_web import create_vehicle, slug

from carassistant import db, navigation


def alert_tabs(html: str) -> set[str]:
    bar = html.split('id="tabbar"')[1].split("</nav>")[0]
    return set(re.findall(r'href="([^"]+)" class="tab[^"]*" data-alert="1"', bar))


ROW = re.compile(r'<a class="mi[^"]*" href="([^"]+)"( data-alert="1")?>')


def more_rows(html: str, side: bool = False) -> dict[str, bool]:
    """The rows of the list of More - on the page More itself, or (``side``) in the side list that stands beside a page under More on a wide screen: href -> carries the dot."""
    chunk = html.split('class="more-pane"')[1].split("</aside>")[0] if side else html.split('class="more-main"')[1].split("</main>")[0]
    return {m.group(1): bool(m.group(2)) for m in ROW.finditer(chunk)}


def row_with(rows: dict[str, bool], *endings: str) -> bool:
    """Does the ONE row whose address ends with one of ``endings`` carry the dot? (the Workshop is one row for its four pages; its address is the first page's)"""
    hits = [href for href in rows if href.endswith(endings)]
    assert len(hits) == 1, (endings, list(rows))
    return rows[hits[0]]


def set_bar(client, vid: int, keys: list[str]) -> None:
    """The order of the pages of a car (the first four are the bar): the tests say which pages they look at instead of leaning on the standard order."""
    assert client.post(f"/v/{slug(vid)}/navigation", data={"m": keys, "i": [""] * len(keys)}).status_code == 303


def add_appointment(vid: int, due: str = "2000-01-01", kind: str = "inspection") -> None:
    with db.tx() as conn:
        conn.execute("INSERT INTO appointments(vehicle_id, title, due_date, kind) VALUES(?, 'HU', ?, ?)", (vid, due, kind))


def add_open_door(vid: int) -> None:
    """What the car itself reports on Security: a door that is open."""
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'doors', ?, ?)",
            (vid, json.dumps({"front_left": True}), datetime.now(UTC).isoformat(timespec="seconds")),
        )


def add_overdue_task(vid: int) -> None:
    with db.tx() as conn:
        conn.execute("DELETE FROM tasks WHERE vehicle_id = ?", (vid,))
        conn.execute("INSERT INTO tasks(vehicle_id, title, interval_months, last_date) VALUES(?, 'Oil', 12, '2000-01-01')", (vid,))


def test_no_dots_without_open_points(client):
    vid = create_vehicle(client)
    html = client.get(f"/v/{slug(vid)}").text
    assert alert_tabs(html) == set()
    assert 'data-alert="1"' not in html


def test_an_open_inspection_marks_the_appointments_and_not_security_home_or_service(client):
    vid = create_vehicle(client)
    add_appointment(
        vid
    )  # the inspection is a date like every other: Appointments (a page of More in the standard order) - Security stays quiet
    for path in (f"/v/{slug(vid)}", f"/v/{slug(vid)}/fuel", f"/v/{slug(vid)}/more"):  # the dot is on every page of the vehicle
        assert alert_tabs(client.get(path).text) == {f"/v/{slug(vid)}/more"}, path


def test_due_maintenance_marks_the_workshop_and_not_security(client):
    vid = create_vehicle(client)
    set_bar(client, vid, ["security", "service", "trips", "fuel"])  # (both in the bar)
    add_overdue_task(vid)
    assert alert_tabs(client.get(f"/v/{slug(vid)}").text) == {
        f"/v/{slug(vid)}/maintenance"
    }  # the item of the Workshop (it opens on Maintenance)


def test_a_date_marks_the_appointments_and_not_security(client):
    vid = create_vehicle(client)
    set_bar(client, vid, ["security", "appointments", "trips", "fuel"])
    add_appointment(vid, kind="other")  # a first aid kit, an insurance ...: a date, nothing of safety
    assert alert_tabs(client.get(f"/v/{slug(vid)}").text) == {f"/v/{slug(vid)}/appointments"}


def test_more_gets_the_dot_when_the_page_sits_in_more(client):
    vid = create_vehicle(client)
    add_open_door(vid)  # what the car reports: Security
    order = ["service", "trips", "fuel", "tires", "security"]  # security is pushed out of the bar
    assert client.post(f"/v/{slug(vid)}/navigation", data={"m": order, "i": [""] * len(order)}).status_code == 303
    assert alert_tabs(client.get(f"/v/{slug(vid)}").text) == {f"/v/{slug(vid)}/more"}
    client.post(f"/v/{slug(vid)}/navigation", data={"reset": "1"})  # back to the standard order: Security is in the bar again
    assert alert_tabs(client.get(f"/v/{slug(vid)}").text) == {f"/v/{slug(vid)}/security"}


def test_disabled_module_raises_no_dot(client):
    vid = create_vehicle(client)
    set_bar(client, vid, ["security", "appointments", "trips", "fuel"])  # (the page that takes the point over is in the bar)
    add_appointment(vid)
    client.post(f"/v/{slug(vid)}/modules/security", data={"enabled": "0"})
    assert alert_tabs(client.get(f"/v/{slug(vid)}").text) == {
        f"/v/{slug(vid)}/appointments"
    }  # the next page that carries the point takes over
    client.post(f"/v/{slug(vid)}/modules/appointments", data={"enabled": "0"})
    assert alert_tabs(client.get(f"/v/{slug(vid)}").text) == set()  # nothing left that could show it


def test_alerts_function(client):
    vid = create_vehicle(client)
    add_appointment(vid, kind="service")
    with db.tx() as conn:
        assert navigation.alerts(conn, vid) == {"appointments"}  # a date of any other kind: its own page only
        assert navigation.alerts(conn, None) == set()
    add_appointment(vid, kind="inspection")
    with db.tx() as conn:
        assert navigation.alerts(conn, vid) == {"appointments"}  # the inspection too: no date is Security's
    add_open_door(vid)
    with db.tx() as conn:
        assert navigation.alerts(conn, vid) == {"security", "appointments"}  # what the car reports is
    add_overdue_task(vid)
    with db.tx() as conn:
        assert navigation.alerts(conn, vid) == {"security", "appointments", "service", "tasks"}


def test_dot_is_announced_to_screen_readers(client):
    vid = create_vehicle(client)
    add_appointment(vid)
    html = client.get(f"/v/{slug(vid)}").text
    assert "needs attention" in html.split('id="tabbar"')[1].split("</nav>")[0]


def test_the_rows_of_more_show_where_the_open_point_is(client):
    vid = create_vehicle(client)
    add_appointment(vid, kind="other")  # a date: the page Appointments
    add_overdue_task(vid)  # a job of the plan: the Workshop
    html = client.get(f"/v/{slug(vid)}/more").text
    assert alert_tabs(html) == {f"/v/{slug(vid)}/more"}  # the bar: the dot says "something is open in here" ...
    rows = more_rows(html)
    assert row_with(rows, "/appointments") is True  # ... and the list says WHERE
    assert row_with(rows, "/service", "/maintenance") is True  # the Workshop is ONE row for its four pages
    assert row_with(rows, "/tires") is False  # nothing is open behind the others
    assert sum(rows.values()) == 2, rows
    assert "needs attention" in html.split('class="more-main"')[1].split("</main>")[0]


def test_a_row_without_an_open_point_has_no_dot_and_says_nothing(client):
    vid = create_vehicle(client)
    html = client.get(f"/v/{slug(vid)}/more").text
    rows = more_rows(html)
    assert rows and not any(rows.values())
    assert 'data-alert="1"' not in html
    assert "needs attention" not in html.split('class="more-main"')[1].split("</main>")[0]


def test_only_the_row_of_the_page_that_carries_the_point_gets_the_dot(client):
    vid = create_vehicle(client)
    add_overdue_task(vid)
    rows = more_rows(client.get(f"/v/{slug(vid)}/more").text)
    assert row_with(rows, "/service", "/maintenance") is True
    assert row_with(rows, "/appointments") is False  # a job of the plan is not an appointment
    assert sum(rows.values()) == 1, rows


def test_each_point_has_one_page_and_the_row_of_a_page_in_more_says_so(client):
    vid = create_vehicle(client)
    add_open_door(vid)  # the car reports an open door: Security, which is in the bar ...
    add_appointment(vid)  # ... and an inspection date: Appointments, a page of More
    html = client.get(f"/v/{slug(vid)}/more").text
    assert alert_tabs(html) == {f"/v/{slug(vid)}/security", f"/v/{slug(vid)}/more"}
    assert row_with(more_rows(html), "/appointments") is True  # the row of Appointments says that its page has something open


def test_a_page_that_is_in_the_bar_has_no_row_and_no_second_dot(client):
    vid = create_vehicle(client)
    set_bar(client, vid, ["appointments", "trips", "fuel", "map", "service", "tires", "security"])  # Appointments sits in the bar now
    add_appointment(vid, kind="other")
    html = client.get(f"/v/{slug(vid)}/more").text
    assert alert_tabs(html) == {f"/v/{slug(vid)}/appointments"}
    # the bar item carries the dot; More does not repeat the page
    assert not any(href.endswith("/appointments") for href in more_rows(html))


def test_the_workshop_in_the_bar_has_no_row_in_more_and_the_dot_stays_on_its_tab(client):
    vid = create_vehicle(client)
    # Maintenance (a page of the Workshop) in the bar: the group is ONE entry, and it is there
    set_bar(client, vid, ["security", "tasks", "trips", "fuel"])
    add_overdue_task(vid)
    html = client.get(f"/v/{slug(vid)}/more").text
    assert alert_tabs(html) == {f"/v/{slug(vid)}/maintenance"}
    # its tabs lead to the other pages: no second entry in More
    assert not any(href.endswith(("/service", "/maintenance")) for href in more_rows(html))


def test_the_security_row_gets_the_dot_when_security_sits_in_more(client):
    vid = create_vehicle(client)
    add_open_door(vid)  # the car reports: Security
    add_appointment(vid)  # a date: Appointments
    order = ["service", "trips", "fuel", "tires", "security"]  # Security is pushed out of the bar
    assert client.post(f"/v/{slug(vid)}/navigation", data={"m": order, "i": [""] * len(order)}).status_code == 303
    html = client.get(f"/v/{slug(vid)}/more").text
    assert alert_tabs(html) == {f"/v/{slug(vid)}/more"}
    rows = more_rows(html)
    assert row_with(rows, "/security") is True
    assert row_with(rows, "/appointments") is True


def test_the_side_list_beside_a_page_under_more_carries_the_dots_too(client):
    vid = create_vehicle(client)
    add_appointment(vid, kind="other")
    add_overdue_task(vid)
    html = client.get(f"/v/{slug(vid)}/tires").text  # a page that sits in More: on a wide screen the list of More stands beside it
    rows = more_rows(html, side=True)
    assert row_with(rows, "/appointments") is True
    assert row_with(rows, "/service", "/maintenance") is True
    assert row_with(rows, "/tires") is False


def test_a_module_that_is_switched_off_leaves_no_row_and_no_dot(client):
    vid = create_vehicle(client)
    add_appointment(vid, kind="other")
    client.post(f"/v/{slug(vid)}/modules/appointments", data={"enabled": "0"})
    html = client.get(f"/v/{slug(vid)}/more").text
    assert not any(href.endswith("/appointments") for href in more_rows(html))
    assert 'data-alert="1"' not in html


def test_a_refuel_that_waits_for_its_receipt_marks_the_fuel_tab(client):
    vid, row = _noticed(client)
    set_bar(client, vid, ["security", "appointments", "trips", "fuel"])
    fuel = f"/v/{slug(vid)}/fuel"
    assert alert_tabs(client.get(f"/v/{slug(vid)}").text) == {fuel}
    with db.tx() as conn:
        conn.execute("UPDATE fuel SET amount = 30, price_total = 50, auto_open = 0 WHERE id = ?", (row["id"],))
    assert alert_tabs(client.get(f"/v/{slug(vid)}").text) == set()  # completed: the dot goes
    with db.tx() as conn:
        conn.execute(
            "UPDATE fuel SET amount = NULL, price_total = NULL, auto_open = 1, auto_at = '2000-01-01T10:00' WHERE id = ?", (row["id"],)
        )
        assert navigation.alerts(conn, vid) == set()  # long ago: the reminder has lapsed, and the dot with it


def test_no_fuel_dot_for_what_the_tab_cannot_show_or_the_person_cannot_complete(client, monkeypatch):
    from carassistant import rights

    vid, row = _noticed(client)
    with db.tx() as conn:
        assert "fuel" in navigation.alerts(conn, vid)
        conn.execute("UPDATE fuel SET fuel_kind = 'second' WHERE id = ?", (row["id"],))
        assert "fuel" not in navigation.alerts(conn, vid)  # the other energy: its card is on the other tab
        conn.execute("UPDATE fuel SET fuel_kind = NULL WHERE id = ?", (row["id"],))
        monkeypatch.setattr(rights, "may_now", lambda conn, vid, area, level: level == "view")
        assert "fuel" not in navigation.alerts(conn, vid)  # who only looks has nothing to do there


def test_the_dot_goes_when_the_refuel_was_added_by_hand(client):
    vid, row = _noticed(client)
    client.post(f"/v/{slug(vid)}/fuel", data={"date": row["date"], "odometer_km": "50002", "amount": "40", "price_total": "68"})
    with db.tx() as conn:
        assert "fuel" not in navigation.alerts(conn, vid)


def _open_charge(conn, vid: int, **over) -> int:
    """A noticed charge as ``charge_detect`` adds it: no amount yet, the car where it stood."""
    row = {
        "vehicle_id": vid,
        "date": datetime.now().date().isoformat(),
        "odometer_km": 50000,
        "auto_open": 1,
        "auto_kind": "charge",
        "auto_at": datetime.now().strftime("%Y-%m-%dT%H:%M"),
        **over,
    }
    cur = conn.execute(f"INSERT INTO fuel({', '.join(row)}) VALUES({', '.join('?' * len(row))})", list(row.values()))
    return cur.lastrowid


def test_a_second_noticed_charge_of_the_day_does_not_take_the_first_reminder_along(client):
    from carassistant import refuel_detect

    vid = create_vehicle(client, "Plug Car", fuel="electric")
    with db.tx() as conn:
        first, second = _open_charge(conn, vid), _open_charge(conn, vid)
    today = datetime.now().date().isoformat()
    client.post(f"/v/{slug(vid)}/fuel/{second}", data={"date": today, "odometer_km": "50000", "amount": "24", "price_total": "12"})
    with db.tx() as conn:
        assert [item["id"] for item in refuel_detect.todo(conn, vid)] == [first]
        _open_charge(conn, vid, auto_open=0, amount=10, price_total=3, odometer_km=50004)  # at home: noticed and complete at once
        assert [item["id"] for item in refuel_detect.todo(conn, vid)] == [first]


def test_the_card_of_the_fuel_tab_is_there_behind_newer_charges(client):
    vid = create_vehicle(client, "Hybrid Car", fuel="petrol", second="electric")
    with db.tx() as conn:
        petrol = _open_charge(conn, vid, auto_kind="tank", fuel_kind=None)
        for _ in range(3):
            _open_charge(conn, vid, fuel_kind="second")
        assert "fuel" in navigation.alerts(conn, vid)
    assert f"edit={petrol}" in client.get(f"/v/{slug(vid)}/fuel").text
