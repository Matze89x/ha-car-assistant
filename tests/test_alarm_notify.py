"""The alarm message: told AT ONCE when the car's alarm system goes off - one message for each alarm, and the next one only after the alarm was over.
On by default for everybody who sets up a way to be told (also the choice for new cars); saved choices get it once by migration 110."""

import json
import sqlite3
from datetime import timedelta
from html.parser import HTMLParser
from pathlib import Path

from tests.test_notify_energy import NOW, _arrange, _Post
from tests.test_user_notify import _admin
from tests.test_web import create_vehicle

from carassistant import connectors, db, ha, notify, push


def test_the_alarm_is_on_by_default_for_a_new_person_and_a_car_without_a_choice(client):
    uid = _admin(client)
    vid = create_vehicle(client, "Default Car")
    with db.tx() as conn:
        assert "alarm" in notify.matrix(conn, uid)["default"]
        car = next(c for c in notify.matrix(conn, uid)["cars"] if c["id"] == vid)
        assert "alarm" in car["events"]


def test_the_alarm_is_offered_only_for_a_car_whose_alarm_system_reports(client):
    _admin(client)
    vid = create_vehicle(client, "Plain Car")
    with db.tx() as conn:
        assert "alarm" not in notify.offered_events(conn, conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone())
        connectors._store(conn, vid, "alarm_state", "armed")
        assert "alarm" in notify.offered_events(conn, conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone())


def test_one_message_when_the_alarm_goes_off_and_the_next_only_after_it_was_over(client, monkeypatch):
    _uid, vid, sent = _arrange(client, monkeypatch, events=("alarm",))
    notify.take_alarm()  # (earlier tests may have left a change waiting)
    notify._recent.clear()  # the same words to the same person within three minutes go out once: the first alarm must not be a repeat
    with db.tx() as conn:
        connectors._store(conn, vid, "alarm_state", "armed")
    assert notify.take_alarm() is True  # a new state: the worker looks at once
    with db.tx() as conn:
        connectors._store(conn, vid, "alarm_state", "armed")  # the same state again: no new check needed
    assert notify.take_alarm() is False
    with db.tx() as conn:
        assert notify.check_alarm(conn, NOW) == 0  # armed: nothing to tell
        connectors._store(conn, vid, "alarm_state", "triggered")
    assert notify.take_alarm() is True
    with db.tx() as conn:
        assert notify.check_alarm(conn, NOW) == 1
        assert notify.check_alarm(conn, NOW + timedelta(minutes=1)) == 0  # still triggered: not again
        connectors._store(conn, vid, "alarm_state", "disarmed")
        assert notify.check_alarm(conn, NOW + timedelta(minutes=2)) == 0  # over
        connectors._store(conn, vid, "alarm_state", "triggered")
    notify._recent.clear()  # the next alarm comes minutes later: the three-minute rule of the same words does not apply
    with db.tx() as conn:
        assert notify.check_alarm(conn, NOW + timedelta(minutes=3)) == 1  # the next alarm is told
    assert len(sent) == 2
    assert all("alarm" in message.lower() for message in sent)


def test_nothing_is_sent_when_the_person_did_not_tick_it(client, monkeypatch):
    _uid, vid, sent = _arrange(client, monkeypatch, events=())
    with db.tx() as conn:
        connectors._store(conn, vid, "alarm_state", "triggered")
        assert notify.check_alarm(conn, NOW) == 0
    assert sent == []


def test_the_migration_gives_every_saved_choice_the_alarm_once():
    sql = (Path(db.SCHEMA_DIR) / "migrations_110.sql").read_text(encoding="utf-8")
    raw = sqlite3.connect(":memory:")
    raw.executescript(
        "CREATE TABLE user_notify (user_id INTEGER PRIMARY KEY, events TEXT NOT NULL DEFAULT '[]');"
        "CREATE TABLE user_notify_vehicle (user_id INTEGER, vehicle_id INTEGER, events TEXT NOT NULL DEFAULT '[]');"
    )
    raw.execute("INSERT INTO user_notify VALUES (1, ?), (2, ?)", ('["maint_due"]', '["alarm","refuel"]'))
    raw.execute("INSERT INTO user_notify_vehicle VALUES (1, 5, ?)", ('["low_energy"]',))
    raw.executescript(sql)
    raw.executescript(sql)  # a second run changes nothing
    events = dict(raw.execute("SELECT user_id, events FROM user_notify").fetchall())
    assert json.loads(events[1]) == ["maint_due", "alarm"]
    assert json.loads(events[2]) == ["alarm", "refuel"]
    assert json.loads(raw.execute("SELECT events FROM user_notify_vehicle").fetchone()[0]) == ["low_energy", "alarm"]


def _phone(uid, name="first"):
    with db.tx() as conn:
        sub = {"endpoint": f"https://push.example.com/{name}-device", "keys": {"p256dh": "p" * 30, "auth": "a" * 16}}
        push.add_device(conn, uid, sub)


def _web_push(monkeypatch) -> list:
    """With a port set the message goes to the phones: the people told are collected."""
    told = []
    monkeypatch.setattr(ha, "network_port", lambda: (True, 8321))
    monkeypatch.setattr(push, "send", lambda conn, user_id, *args: told.append(user_id) or 1)
    notify._recent.clear()
    return told


def test_a_phone_signed_up_and_nothing_touched_gets_the_alarm(client, monkeypatch):
    uid = _admin(client)
    vid = create_vehicle(client, "Phone Only Car")
    told = _web_push(monkeypatch)
    with db.tx() as conn:
        connectors._store(conn, vid, "alarm_state", "triggered")
        assert notify.check_alarm(conn, NOW) == 0  # no phone: nobody to tell
    _phone(uid)
    _phone(uid, "second")
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM user_notify").fetchone()[0] == 0  # the matrix was never touched
        assert notify.prefs(conn, uid, vid)["events"] == ["alarm"]  # what the page shows as on
        assert notify.check_alarm(conn, NOW) == 1
        assert notify.check_alarm(conn, NOW + timedelta(minutes=1)) == 0  # once, as for everybody
    assert told == [uid]


def test_a_saved_choice_without_the_alarm_is_not_told_on_a_phone(client, monkeypatch):
    uid = _admin(client)
    vid = create_vehicle(client, "Switched Off Car")
    told = _web_push(monkeypatch)
    _phone(uid)
    with db.tx() as conn:
        notify.save_matrix(conn, uid, _Post({}))  # everything switched off
        connectors._store(conn, vid, "alarm_state", "triggered")
        assert notify.check_alarm(conn, NOW) == 0
    assert told == []


def test_entering_the_service_leaves_the_alarm_on(client, monkeypatch):
    uid = _admin(client)
    vid = create_vehicle(client, "Service Car")
    sent = []
    monkeypatch.setattr(ha, "network_port", lambda: (True, None))
    monkeypatch.setattr(ha, "call_service", lambda domain, service, data: sent.append(service) or (True, ""))
    notify._recent.clear()
    client.post("/settings/notifications", data={"service": "notify.mobile_app_my_phone"})
    with db.tx() as conn:
        assert "alarm" in notify.matrix(conn, uid)["default"] and notify.prefs(conn, uid, vid)["events"] == ["alarm"]
        connectors._store(conn, vid, "alarm_state", "triggered")
        assert notify.check_alarm(conn, NOW) == 1
    assert sent == ["mobile_app_my_phone"]
    with db.tx() as conn:  # a choice of their own stays as it is when the service is entered again
        notify.save_matrix(conn, uid, _Post({}))
        notify.save_service(conn, uid, "mobile_app_other")
        assert notify.matrix(conn, uid)["default"] == set() and notify.prefs(conn, uid, vid)["events"] == []


class _MatrixForm(HTMLParser):
    """What a browser posts for the matrix: the ticked boxes, the other fields as they stand, the chosen option of every list."""

    def __init__(self, page: str):
        super().__init__()
        self.fields: dict[str, list[str]] = {}
        self.inside, self.select = False, ""
        self.feed(page)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form" and a.get("id") == "nm-form":
            self.inside = True
        if not self.inside:
            return
        if tag == "input" and (a.get("type") not in ("checkbox", "radio") or "checked" in a):
            self.fields.setdefault(a["name"], []).append(a.get("value") or "")
        elif tag == "select":
            self.select = a["name"]
        elif tag == "option" and "selected" in a:
            self.fields.setdefault(self.select, []).append(a.get("value") or "")

    def handle_endtag(self, tag):
        if tag == "form":
            self.inside = False


def test_saving_the_matrix_keeps_the_alarm_of_a_car_that_has_not_reported_it_yet(client):
    uid = _admin(client)
    vid = create_vehicle(client, "Quiet Car")
    form = _MatrixForm(client.get("/settings/user").text).fields
    assert f"ev_{vid}" not in form and form[f"keep_{vid}"] == ["alarm"]  # no switch for it yet: the choice is posted along
    form[f"ev_{vid}"] = ["maint_due"]  # another switch is turned on: the whole form saves
    assert client.post("/settings/notifications/matrix", data=form).status_code == 303
    with db.tx() as conn:
        assert notify.prefs(conn, uid, vid)["events"] == ["maint_due", "alarm"]
        connectors._store(conn, vid, "alarm_state", "armed")  # now the car reports it: the switch is there, and on
        assert "alarm" in notify.matrix(conn, uid)["cars"][0]["offered"]
    form = _MatrixForm(client.get("/settings/user").text).fields
    assert form[f"ev_{vid}"] == ["maint_due", "alarm"] and f"keep_{vid}" not in form  # now its switch posts it ...
    form[f"ev_{vid}"] = ["maint_due"]  # ... and can switch it off
    client.post("/settings/notifications/matrix", data=form)
    with db.tx() as conn:
        assert notify.prefs(conn, uid, vid)["events"] == ["maint_due"]
