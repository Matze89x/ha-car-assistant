"""A tap on a notification leads to the thing it is about: the card of a refuel to complete, one trip, the page of the topic - and a web push needs no saved
address for that (it carries the path of the app itself)."""

import logging
from datetime import UTC, datetime
from pathlib import Path

from tests.test_plan_editable import _install, _save, _status
from tests.test_refuel_complete import _noticed, _trip
from tests.test_web import create_vehicle, slug

from carassistant import accounts, config, connectors, db, ha, i18n, notify, push, worker


def _lines(conn, vid, events):
    vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
    lines, _keys, pages = notify._lines_for(conn, vehicle, set(events), datetime.now(UTC), "u1", i18n.translator("en"))
    return vehicle, lines, pages


def test_one_refuel_to_complete_leads_to_its_card_and_several_to_the_list(client):
    vid, row = _noticed(client)
    with db.tx() as conn:
        vehicle, lines, pages = _lines(conn, vid, {"refuel"})
    assert "Tap to scan the receipt" in lines[0]
    assert notify.link_path(vehicle, pages) == f"/v/{slug(vid)}/fuel?edit={row['id']}#fuel-{row['id']}"
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO fuel(vehicle_id, date, auto_kind, auto_rise, auto_at, auto_open) VALUES(?, ?, 'tank', 40, ?, 1)",
            (vid, row["date"], row["auto_at"]),
        )
        vehicle, lines, pages = _lines(conn, vid, {"refuel"})
    assert len(lines) == 2 and notify.link_path(vehicle, pages) == f"/v/{slug(vid)}/fuel"


def test_one_trip_leads_to_its_page_several_to_the_list_and_a_mixed_message_to_the_car(client):
    vid, _row = _noticed(client, "Trip Car")
    day = datetime.now().strftime("%Y-%m-%d")
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, distance_km, end_place, source) VALUES(?,?,?,?,5,'Town','track')",
            (vid, day, "08:00", "08:20"),
        )
        trip_id = conn.execute("SELECT MAX(id) FROM trips").fetchone()[0]
        vehicle, _text, pages = _lines(conn, vid, {"trip_end"})
        assert notify.link_path(vehicle, pages) == f"/v/{slug(vid)}/trips/{trip_id}"
        _vehicle, _l, mixed = _lines(conn, vid, {"trip_end", "refuel"})
        assert len(mixed) == 2 and notify.link_path(vehicle, mixed) == f"/v/{slug(vid)}"  # two topics: the car
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_time, end_time, distance_km, end_place, source) VALUES(?,?,?,?,5,'Town','track')",
            (vid, day, "09:00", "09:20"),
        )
        _vehicle, _l, several = _lines(conn, vid, {"trip_end"})
        assert notify.link_path(vehicle, several) == f"/v/{slug(vid)}/trips"


def test_open_doors_and_car_messages_lead_to_the_page_that_shows_them(client, monkeypatch):
    from carassistant import status

    vid = create_vehicle(client, "Door Car")
    monkeypatch.setattr(status, "open_closures", lambda live: ["front_left"])
    with db.tx() as conn:
        vehicle, lines, pages = _lines(conn, vid, {"open_closure"})
    assert lines and notify.link_path(vehicle, pages) == f"/v/{slug(vid)}/security"


def _person(conn, vid, events, service="mobile_app_phone"):
    uid = accounts.create_user(conn, "owner", "Correct-Horse-Battery-9", admin=True)
    notify.save_service(conn, uid, service)
    conn.execute("INSERT INTO user_notify_vehicle(user_id, vehicle_id, events, enabled) VALUES(?,?,?,1)", (uid, vid, events))
    return uid


def test_a_web_push_carries_the_path_even_when_no_address_is_saved(client, monkeypatch):
    vid, row = _noticed(client, "Push Car")
    sent = []
    monkeypatch.setattr(notify, "push_mode", lambda: True)
    monkeypatch.setattr(push, "devices", lambda conn, uid: [{"id": 1}])
    monkeypatch.setattr(push, "send", lambda conn, uid, title, body, url="", vehicle_id=None: sent.append((title, body, url)) or 1)
    with db.tx() as conn:
        _person(conn, vid, '["refuel"]')
        assert config.external_url() == ""  # nothing saved under Settings > System
        assert notify.check_users(conn, only={"refuel"}) == 1
    title, body, url = sent[0]
    assert title == "Push Car" and "Tap to scan the receipt" in body
    assert (
        url == f"/v/{slug(vid)}/fuel?edit={row['id']}#fuel-{row['id']}"
    )  # a path of the app itself: the same origin as the worker that shows it


def test_a_noticed_refuel_and_the_question_about_the_additive_come_in_one_message(client, monkeypatch):
    vid = create_vehicle(client, "Plan Car")
    _install(vid)
    _status(vid)  # the plan counts from now
    assert _save(vid, stops="1,0")  # the first stop has something to add
    with db.tx() as conn:
        connectors._store(conn, vid, "fuel_level", "20")
        connectors._store(conn, vid, "fuel_level", "95")
        row = conn.execute("SELECT id FROM fuel WHERE vehicle_id = ?", (vid,)).fetchone()
    sent = []
    monkeypatch.setattr(notify, "push_mode", lambda: True)
    monkeypatch.setattr(push, "devices", lambda conn, uid: [{"id": 1}])
    monkeypatch.setattr(push, "send", lambda conn, uid, title, body, url="", vehicle_id=None: sent.append((body, url)) or 1)
    with db.tx() as conn:
        _person(conn, vid, '["refuel", "plan"]')
        assert notify.check_users(conn, only=notify.AT_ONCE) == 1
    [(body, url)] = sent
    first, second = body.split("\n")
    assert "Tap to scan the receipt" in first and second == "Was Alpha (250 ml) added?"  # the refuel, then what belongs to it
    assert url == f"/v/{slug(vid)}/fuel?edit={row['id']}#fuel-{row['id']}"  # the card: the question stands on that page too
    assert "Was Alpha (250 ml) added?" in client.get(f"/v/{slug(vid)}/fuel").text


def test_right_after_a_refuel_the_old_range_does_not_call_for_the_additive_of_the_next_one(client, monkeypatch):
    vid = create_vehicle(client, "Plan Car")
    _install(vid)
    _status(vid)
    assert _save(vid, stops="0,1")  # this refuel is a plain one, the next gets the additive
    with db.tx() as conn:
        connectors._store(conn, vid, "range_km", "60")  # the range from before the fill: it arrives anew a little later
        connectors._store(conn, vid, "fuel_level", "20")
        connectors._store(conn, vid, "fuel_level", "95")
    sent = []
    monkeypatch.setattr(notify, "push_mode", lambda: True)
    monkeypatch.setattr(push, "devices", lambda conn, uid: [{"id": 1}])
    monkeypatch.setattr(push, "send", lambda conn, uid, title, body, url="", vehicle_id=None: sent.append(body) or 1)
    with db.tx() as conn:
        _person(conn, vid, '["refuel", "plan"]')
        assert notify.check_users(conn, only=notify.AT_ONCE) == 1
        assert len(sent[0].split("\n")) == 1 and "Tap to scan the receipt" in sent[0]  # the refuel alone
        assert notify.check_users(conn) == 1  # the regular check says what to have ready - it was not used up
    assert "Have it ready for the next refuel" in sent[1] and "60 km" in sent[1]


def test_the_worker_tells_the_additive_together_with_the_refuel(client, monkeypatch):
    asked = []
    monkeypatch.setattr(notify, "check_users", lambda conn, **kw: asked.append(kw.get("only")) or 0)
    notify.event_now()
    worker.run_once({"publish": 0.0, "notify": 0.0}, 0.0)
    assert any(only and {"refuel", "plan", "trip_end"} <= only for only in asked)


def test_the_home_assistant_app_gets_the_full_address_of_the_card(client, monkeypatch):
    vid, row = _noticed(client, "Mobile Car")
    sent = []
    monkeypatch.setattr(ha, "call_service", lambda d, s, p: (sent.append(p) or True, ""))
    with db.tx() as conn:
        db.set_setting(conn, "ext.url", "https://car.example.com")
    config.forget_external()  # (the setting is saved: the next look finds it)
    with db.tx() as conn:
        _person(conn, vid, '["refuel"]')
        assert notify.check_users(conn, only={"refuel"}) == 1
    assert sent[0]["data"]["url"] == f"https://car.example.com/v/{slug(vid)}/fuel?edit={row['id']}#fuel-{row['id']}"


def test_the_service_worker_takes_the_open_window_there_or_opens_the_page():
    text = (Path(config.__file__).parent / "static" / "sw.js").read_text(encoding="utf-8")
    assert "new URL(" in text and "self.registration.scope" in text  # a path is resolved against the app's own address
    assert text.index(".navigate(") < text.index("openWindow(")  # first the open window, then (no window, or it refuses) a new one
    assert "catch" in text  # a window that refuses must not end the tap without a page
    assert _trip is not None  # (the helper of the other tests is shared)


def test_the_question_is_not_tied_to_the_card_of_the_other_energy(client):
    vid = create_vehicle(client, "Plan Car")
    _install(vid)
    _status(vid)
    assert _save(vid, stops="1,0")
    with db.tx() as conn:
        connectors._store(conn, vid, "fuel_level", "20")
        connectors._store(conn, vid, "fuel_level", "95")
    _status(vid)  # the question is open
    with db.tx() as conn:
        conn.execute("UPDATE fuel SET fuel_kind = 'second' WHERE vehicle_id = ?", (vid,))
        vehicle, lines, pages = _lines(conn, vid, {"refuel", "plan"})
    assert len(lines) == 2 and notify.link_path(vehicle, pages) == f"/v/{slug(vid)}"  # the overview: it shows the question


def _car_log(conn, vid):
    """The lines of the app in the log of the car (*More -> Log data -> Everything*)."""
    return [
        (r["level"], r["message"])
        for r in conn.execute("SELECT level, message FROM vehicle_logs WHERE vehicle_id = ? AND addon_id IS NULL ORDER BY id", (vid,))
    ]


def test_each_message_stands_in_the_log_of_the_car_with_devices_result_words_and_place(client, monkeypatch, caplog):
    import pywebpush

    monkeypatch.setattr(logging.getLogger("carassistant"), "level", logging.DEBUG)
    logging.getLogger("carassistant").manager._clear_cache()
    vid = create_vehicle(client, "Far Car")
    monkeypatch.setattr(notify, "push_mode", lambda: True)

    def webpush(subscription_info, **kw):
        if subscription_info["endpoint"].endswith("/dead"):
            raise OSError("no network")

    monkeypatch.setattr(pywebpush, "webpush", webpush)
    with db.tx() as conn:
        uid = _person(conn, vid, '["trip_end"]')
        for end, label in (("ok", "iPhone"), ("dead", "Mac")):
            conn.execute(
                "INSERT INTO push_devices(user_id, endpoint, p256dh, auth, label, created_at) VALUES(?,?,?,?,?,'2026-11-27')",
                (uid, f"https://push.example.com/{end}", "k", "a", label),
            )
        day = datetime.now(UTC).date().isoformat()
        conn.execute(
            "INSERT INTO trips(vehicle_id, date, end_time, distance_km, end_place, source) VALUES(?,?,?,12,?,'auto')",
            (vid, day, "10:00", "Secretville"),
        )
        assert notify.check_users(conn, only={"trip_end"}) == 1
        assert conn.execute("SELECT COUNT(*) FROM notify_log").fetchone()[0] == 0  # nothing kept out of sight
        [(level, line)] = _car_log(conn, vid)
    assert level == "info" and line.startswith(f"Notification SENT · trip · user {uid} · iPhone owner #")
    assert "accepted, Mac owner #" in line and "FAILED (OSError)" in line
    assert "Far Car: Trip finished" in line and "Secretville" in line and f"opens /v/{slug(vid)}/trips/" in line
    said = " ".join(r.getMessage() for r in caplog.records)  # the log of the add-on holds problems, not messages
    assert "Secretville" not in said and "Trip finished" not in said
    assert "Secretville" in client.get(f"/v/{slug(vid)}/log").text


def test_a_failed_message_and_a_noticed_refuel_are_in_the_log_of_the_car(client, monkeypatch):
    vid, _row = _noticed(client, "Log Car")
    monkeypatch.setattr(notify, "push_mode", lambda: True)
    monkeypatch.setattr(push, "devices", lambda conn, uid: [{"id": 1}])
    monkeypatch.setattr(push, "send", lambda conn, uid, title, body, url="", vehicle_id=None: 0)
    with db.tx() as conn:
        assert _car_log(conn, vid) == [("info", "A refuel was noticed: an entry waits for its receipt.")]
        uid = _person(conn, vid, '["refuel"]')
        assert notify.check_users(conn, only=notify.AT_ONCE) == 0
        warned, detail = _car_log(conn, vid)[1:]
    assert warned == ("warn", f"Notification NOT SENT · refuel · user {uid} · no device")  # (warnings reach the diagnosis report: no words)
    assert detail[0] == "info" and "Tap to scan the receipt" in detail[1]
