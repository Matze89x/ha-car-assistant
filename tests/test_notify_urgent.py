"""A person may have their messages sent as urgent (a resting phone holds an ordinary web push back and shows it late) and the message about a finished drive says
when it ended."""

from datetime import UTC, datetime

from tests.test_web import create_vehicle

from carassistant import accounts, backup, db, i18n, notify, push


def _person(name="owner", admin=True):
    with db.tx() as conn:
        return accounts.create_user(conn, name, "correct horse battery staple", admin=admin)


def _phone(conn, uid):
    conn.execute(
        "INSERT INTO push_devices(user_id, endpoint, p256dh, auth, label, created_at) VALUES(?,?,?,?,?,?)",
        (uid, f"https://push.example.com/phone-{uid}", "x" * 20, "y" * 10, "phone", "now"),
    )


def _sent_headers(monkeypatch, uid):
    """The headers of each web push that goes out to this person now."""
    import pywebpush

    seen = []
    monkeypatch.setattr(pywebpush, "webpush", lambda subscription_info, **kw: seen.append(kw["headers"]))
    with db.tx() as conn:
        assert push.send(conn, uid, "Car", "Text") == 1
    return seen


def test_messages_are_urgent_only_for_the_person_who_switched_it_on(client, monkeypatch):
    uid = _person()
    with db.tx() as conn:
        _phone(conn, uid)
    assert _sent_headers(monkeypatch, uid) == [{}]  # as before
    assert client.post("/settings/notifications/urgent", data={"urgent": "1"}).status_code == 303
    assert _sent_headers(monkeypatch, uid) == [{"Urgency": "high"}]
    with db.tx() as conn:  # nothing else changed: what a person without a line had stays on
        assert notify.prefs(conn, uid)["events"] == list(notify.DEFAULT_EVENTS)
        assert notify.matrix(conn, uid)["general"] == set()
    assert client.post("/settings/notifications/urgent", data={"ajax": "1"}).status_code == 204  # the switch off sends no field
    assert _sent_headers(monkeypatch, uid) == [{}]


def test_the_switch_is_on_the_user_page_with_a_port(client, monkeypatch):
    uid = _person()
    monkeypatch.setattr(notify, "push_mode", lambda: True)
    monkeypatch.setattr("carassistant.ha.network_port", lambda: (True, 8099))
    monkeypatch.setattr(
        "carassistant.config.external_url", lambda: "https://car.example.com"
    )  # with a port the card needs the saved address
    with db.tx() as conn:
        _phone(conn, uid)
    page = client.get("/settings/user").text
    assert 'name="urgent"' in page and "/settings/notifications/urgent" in page


def test_the_message_of_a_drive_says_when_it_ended(client):
    vid = create_vehicle(client, "Trip Car")
    day = datetime.now().strftime("%Y-%m-%d")
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, distance_km, end_place, source) VALUES(?,?,?,?,1.2,'','track')",
            (vid, day, "10:05", "10:23"),
        )
        vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        lines, _keys, _pages = notify._lines_for(conn, vehicle, {"trip_end"}, datetime.now(UTC), "ha", i18n.translator("en"))
        assert lines == ["Trip finished at 10:23: 1 km"]
        conn.execute("UPDATE trips SET end_time = ''")
        lines, _keys, _pages = notify._lines_for(conn, vehicle, {"trip_end"}, datetime.now(UTC), "ha", i18n.translator("en"))
        assert lines == ["Trip finished: 1 km"]  # no time known: as before


def test_the_switch_comes_back_from_the_system_backup(client):
    uid = _person()
    with db.tx() as conn:
        notify.save_urgent(conn, uid, True)
    raw = backup.create()
    with db.tx() as conn:
        notify.save_urgent(conn, uid, False)
    backup.restore(raw)
    with db.tx() as conn:
        assert notify.is_urgent(conn, uid)
