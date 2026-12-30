"""The calendar export: ONE appointment with everything the app knows about it, the open appointments of a car or of all cars, and the calendar to subscribe to
(a secret address, off until an administrator switches it on). Everything is offered only while the function *Appointments* is on."""

import re

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import accounts, calendar_feed, calendar_ics, config, db, modules, regional, vault

HOST = "https://car.example.com"


def _unfold(raw: bytes) -> str:
    text = raw.decode("utf-8")
    assert text.endswith("\r\n") and "\n" not in text.replace("\r\n", "")  # every line ends CRLF, nothing else breaks a line
    assert all(len(line.encode("utf-8")) <= 75 for line in text.split("\r\n"))  # folded at 75 octets
    return text.replace("\r\n ", "")


def _props(text: str, name: str) -> list[str]:
    """The values of the property ``name`` (parameters such as ``;VALUE=DATE`` ignored), in the order of the file."""
    return [line.split(":", 1)[1] for line in text.split("\r\n") if re.match(rf"^{name}[:;]", line)]


def _balanced(text: str) -> None:
    stack = []
    for line in text.split("\r\n"):
        if line.startswith("BEGIN:"):
            stack.append(line[6:])
        elif line.startswith("END:"):
            assert stack and stack.pop() == line[4:], line
    assert not stack


def _appointment(client, vid, title="Roadworthiness test", due="2027-05-20", **extra):
    data = {"title": title, "due_date": due, "kind": "inspection", **extra}
    assert client.post(f"/v/{vid}/appointments", data=data).status_code == 303
    with db.tx() as conn:
        return conn.execute("SELECT MAX(id) FROM appointments WHERE vehicle_id = ?", (vid,)).fetchone()[0]


def _admin(client=None):
    with db.tx() as conn:
        accounts.create_user(conn, "owner", "correct horse battery staple", admin=True)
    if client is not None:
        create_vehicle(client, "Admin Car")  # (the card of the calendar exists while a car has the Appointments on)


# ------------------------------------------------------------------ one appointment


def test_one_appointment_carries_everything_the_app_knows(client):
    vid = create_vehicle(client, "My Car")
    rid = _appointment(client, vid, notes="Bring the papers, spare key; ask about the brakes")
    r = client.get(f"/v/{vid}/appointments/{rid}/calendar.ics")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/calendar")
    assert r.headers["content-disposition"] == 'attachment; filename="roadworthiness-test-2027-05-20.ics"'
    text = _unfold(r.content)
    _balanced(text)
    assert _props(text, "UID") == [f"appointment-{rid}@carassistant"]
    assert _props(text, "DTSTART") == ["20270520"] and _props(text, "DTEND") == ["20270521"]  # an all-day event ends on the day AFTER it
    assert _props(text, "SUMMARY") == ["My Car: Roadworthiness test"]
    assert _props(text, "STATUS") == ["CONFIRMED"] and _props(text, "TRANSP") == ["TRANSPARENT"]
    description = _props(text, "DESCRIPTION")[0]  # (the first one: the alarms have a text of their own)
    for fact in (
        "Car: My Car (B-XY 1)",
        "Type: Inspection (TÜV / MOT)",
        f"Due: {regional.fdate('2027-05-20')}",
        "Status: Open",
        "Notes:\\nBring the papers\\, spare key\\; ask about the brakes",
    ):
        assert fact in description
    assert _props(text, "CATEGORIES") == ["Inspection (TÜV / MOT)"]
    assert text.count("BEGIN:VALARM") == 2 and _props(text, "TRIGGER") == ["-P13DT15H", "-PT15H"]  # 14 days and a day before, at 9:00
    assert (
        "METHOD:PUBLISH" in text and "X-WR-CALNAME" not in text and "REFRESH-INTERVAL" not in text
    )  # (a single event is no calendar to follow)


def test_a_month_without_a_day_is_the_last_day_and_says_so(client):
    vid = create_vehicle(client)
    rid = _appointment(client, vid, title="TÜV", due="2027-03")
    text = _unfold(client.get(f"/v/{vid}/appointments/{rid}/calendar.ics").content)
    assert _props(text, "DTSTART") == ["20270331"] and _props(text, "DTEND") == ["20270401"]
    assert "Due: March 2027 (no exact day)" in _props(text, "DESCRIPTION")[0]


def test_a_done_appointment_is_exported_without_alarms(client):
    vid = create_vehicle(client)
    rid = _appointment(client, vid, done="1")
    text = _unfold(client.get(f"/v/{vid}/appointments/{rid}/calendar.ics").content)
    assert "Status: Done" in _props(text, "DESCRIPTION")[0] and "VALARM" not in text  # nothing left to remind of


def test_the_words_follow_the_language_and_the_dates_the_region(client):
    vid = create_vehicle(client)
    rid = _appointment(client, vid, due="2027-12-31", notes="x")
    with db.tx() as conn:
        db.set_setting(conn, "language", "de")
        db.set_setting(conn, regional.DATE_SETTING, "ymd_dash")
    config.forget_settings()
    description = _props(_unfold(client.get(f"/v/{vid}/appointments/{rid}/calendar.ics").content), "DESCRIPTION")[0]
    assert "Auto: " in description and "Art: TÜV / HU" in description and "Fällig: 2027-12-31" in description and "Notizen:" in description


def test_a_title_with_an_umlaut_gets_a_plain_file_name(conn, vehicle):
    conn.execute("INSERT INTO appointments(vehicle_id, title, due_date) VALUES(?, ?, '2027-01-05')", (vehicle, "Ölwechsel & Überprüfung!"))
    rid = conn.execute("SELECT MAX(id) FROM appointments").fetchone()[0]
    data, name = calendar_ics.one(conn, vehicle, rid)
    assert name == "olwechsel-uberprufung-2027-01-05.ics" and name.isascii()
    assert "Ölwechsel & Überprüfung!" in _unfold(data)  # the title itself stays as it is


def test_the_developer_app_has_identities_of_its_own(client, monkeypatch):
    monkeypatch.setenv("CARASSISTANT_INSTANCE", "dev")
    vid = create_vehicle(client)
    rid = _appointment(client, vid)
    text = _unfold(client.get(f"/v/{vid}/appointments/{rid}/calendar.ics").content)
    assert _props(text, "UID") == [f"appointment-{rid}@carassistant-dev"]  # two apps in one calendar must not overwrite each other's events


def test_a_link_back_only_with_a_saved_external_address(client, monkeypatch):
    vid = create_vehicle(client, "My Car")
    rid = _appointment(client, vid)
    assert "URL:" not in _unfold(client.get(f"/v/{vid}/appointments/{rid}/calendar.ics").content)
    monkeypatch.setattr(config, "external_url", lambda: HOST)
    text = _unfold(client.get(f"/v/{vid}/appointments/{rid}/calendar.ics").content)
    assert _props(text, "URL") == [f"{HOST}/v/{slug(vid)}/appointments?edit={rid}"]


def test_an_unknown_appointment_or_another_cars_is_a_404(client):
    one, two = create_vehicle(client, "One"), create_vehicle(client, "Two")
    rid = _appointment(client, one)
    assert client.get(f"/v/{two}/appointments/{rid}/calendar.ics").status_code == 404  # it belongs to the other car
    assert client.get(f"/v/{one}/appointments/99999/calendar.ics").status_code == 404


def test_a_broken_date_does_not_take_the_calendar_down(conn, vehicle):
    conn.execute("INSERT INTO appointments(vehicle_id, title, due_date) VALUES(?, 'Fine', '2027-01-05')", (vehicle,))
    conn.execute("INSERT INTO appointments(vehicle_id, title, due_date) VALUES(?, 'Broken', 'soon')", (vehicle,))
    text = _unfold(calendar_ics.build(conn))
    assert text.count("BEGIN:VEVENT") == 1 and "Fine" in text and "Broken" not in text


# ------------------------------------------------------------------ the function is off: nothing is offered


def test_every_row_offers_its_file_and_a_car_without_the_function_offers_nothing(client):
    one, two = create_vehicle(client, "One"), create_vehicle(client, "Two")
    first, second = _appointment(client, one, title="Alpha"), _appointment(client, two, title="Beta")
    page = client.get(f"/v/{slug(one)}/appointments").text
    assert f'href="/v/{slug(one)}/appointments/{first}/calendar.ics"' in page and 'aria-label="Add to calendar"' in page
    with db.tx() as conn:
        db.set_setting(conn, f"modules.off.{two}", "appointments")  # the second car switches the function off
    assert client.get(f"/v/{two}/appointments/{second}/calendar.ics").status_code == 404
    assert client.get(f"/v/{two}/calendar.ics").status_code == 404
    everything = _unfold(client.get("/calendar.ics").content)
    assert "One: Alpha" in everything and "Beta" not in everything  # the list of all cars leaves the second one out
    with db.tx() as conn:
        assert calendar_ics.one(conn, two, second) is None


def test_the_function_off_in_every_car_removes_the_files_and_the_calendar(client):
    _admin()
    vid, other = create_vehicle(client), create_vehicle(client, "Other")
    rid = _appointment(client, vid)
    with db.tx() as conn:
        calendar_feed.switch(conn, True)
        secret = calendar_feed.token(conn)
    assert client.get(f"/calendar/{secret}.ics").status_code == 200
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "appointments", False)
    assert client.get(f"/calendar/{secret}.ics").status_code == 200  # (the other car still has it)
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, other, "appointments", False)
    assert client.get(f"/v/{vid}/appointments/{rid}/calendar.ics").status_code == 404
    assert client.get(f"/calendar/{secret}.ics").status_code == 404  # the secret is right, the function is off
    page = client.get("/settings/system").text
    assert 'id="calendar"' not in page and "Calendar to subscribe to" not in page  # no card for something that is not there


# ------------------------------------------------------------------ the calendar to subscribe to


def test_the_calendar_is_off_until_it_is_switched_on(client, monkeypatch):
    _admin(client)
    monkeypatch.setattr(config, "external_url", lambda: HOST)
    assert client.get("/calendar/anything.ics").status_code == 404
    page = client.get("/settings/system").text
    assert 'id="calendar"' in page and "Offer a calendar to subscribe to" in page and "/calendar/" not in page  # the switch, no address yet
    with db.tx() as conn:
        assert db.get_setting(conn, calendar_feed.SETTING) is None and not calendar_feed.enabled(conn)


def test_switching_on_makes_a_sealed_secret_and_an_address(client, monkeypatch):
    _admin(client)
    monkeypatch.setattr(config, "external_url", lambda: HOST)
    assert client.post("/settings/calendar-feed", data={"enabled": "1"}).status_code == 303
    with db.tx() as conn:
        stored = db.get_setting(conn, calendar_feed.SETTING)
        secret = calendar_feed.token(conn)
    assert stored.startswith(vault.PREFIX) and secret not in stored  # never in the clear: it travels in the secrets block of a backup
    assert len(secret) >= 32
    page = client.get("/settings/system").text
    assert f"{HOST}/calendar/{secret}.ics" in page
    assert client.post("/settings/calendar-feed", data={"enabled": "1"}).status_code == 303  # a switch that is on keeps its address
    with db.tx() as conn:
        assert calendar_feed.token(conn) == secret


def test_without_an_external_address_there_is_nothing_to_copy(client):
    _admin(client)
    client.post("/settings/calendar-feed", data={"enabled": "1"})
    page = client.get("/settings/system").text
    assert "/calendar/" not in page and "Nothing outside your home network can reach this app yet" in page and 'href="#external"' in page


def test_the_feed_gives_the_open_appointments_of_the_cars_that_have_the_function_on(client, monkeypatch):
    _admin()
    monkeypatch.setattr(config, "external_url", lambda: HOST)
    one, two, three = create_vehicle(client, "One"), create_vehicle(client, "Two"), create_vehicle(client, "Three")
    _appointment(client, one, title="Alpha")
    _appointment(client, one, title="Done one", done="1")
    _appointment(client, two, title="Beta")
    _appointment(client, three, title="Gamma")
    with db.tx() as conn:
        db.set_setting(conn, f"modules.off.{three}", "appointments")
        calendar_feed.switch(conn, True)
        secret = calendar_feed.token(conn)
    r = client.get(f"/calendar/{secret}.ics")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/calendar") and r.headers["cache-control"] == "no-store"
    text = _unfold(r.content)
    _balanced(text)
    assert _props(text, "SUMMARY") == ["One: Alpha", "Two: Beta"]  # no completed one, nothing of the car that has the function off
    assert (
        "REFRESH-INTERVAL;VALUE=DURATION:PT6H" in text
        and "X-PUBLISHED-TTL:PT6H" in text
        and "X-WR-CALNAME:Car Assistant appointments" in text
    )
    assert client.head(f"/calendar/{secret}.ics").status_code == 200
    mine = _unfold(client.get(f"/calendar/{secret}/{slug(one)}.ics").content)  # one car by its name
    assert _props(mine, "SUMMARY") == ["One: Alpha"] and "X-WR-CALNAME:Car Assistant appointments - One" in mine
    assert client.get(f"/calendar/{secret}/{slug(three)}.ics").status_code == 404  # the function is off there
    assert client.get(f"/calendar/{secret}/nobody.ics").status_code == 404
    page = client.get("/settings/system").text
    assert f"{HOST}/calendar/{secret}/{slug(one)}.ics" in page and f"{HOST}/calendar/{secret}/{slug(three)}.ics" not in page


@pytest.mark.parametrize("wrong", ["", "x", "not-the-secret-at-all-not-the-secret-at-all", "ä" * 40])
def test_a_wrong_secret_is_a_plain_404(client, wrong):
    _admin()
    with db.tx() as conn:
        calendar_feed.switch(conn, True)
    r = client.get(f"/calendar/{wrong}.ics" if wrong else "/calendar/.ics")
    assert r.status_code == 404 and "text/calendar" not in r.headers.get("content-type", "") and "BEGIN" not in r.text


def test_a_new_address_ends_the_old_one(client):
    _admin(client)
    with db.tx() as conn:
        calendar_feed.switch(conn, True)
        old = calendar_feed.token(conn)
    assert client.get(f"/calendar/{old}.ics").status_code == 200
    assert client.post("/settings/calendar-feed/renew").status_code == 303
    with db.tx() as conn:
        new = calendar_feed.token(conn)
    assert new != old and client.get(f"/calendar/{old}.ics").status_code == 404 and client.get(f"/calendar/{new}.ics").status_code == 200


def test_switching_off_ends_it_for_good(client):
    _admin()
    with db.tx() as conn:
        calendar_feed.switch(conn, True)
        secret = calendar_feed.token(conn)
    client.post("/settings/calendar-feed", data={})  # (a switch that is off sends nothing)
    assert client.get(f"/calendar/{secret}.ics").status_code == 404
    with db.tx() as conn:
        assert db.get_setting(conn, calendar_feed.SETTING) is None
        calendar_feed.switch(conn, True)  # on again: a NEW secret, the old address stays dead
        assert calendar_feed.token(conn) != secret
    assert client.get(f"/calendar/{secret}.ics").status_code == 404


def test_without_a_user_direct_access_is_locked_and_so_is_the_feed(client):
    with db.tx() as conn:
        db.set_setting(conn, calendar_feed.SETTING, vault.encrypt("a-secret-that-is-long-enough-1234567"))
    assert (
        client.get("/calendar/a-secret-that-is-long-enough-1234567.ics").status_code == 404
    )  # nobody can sign in: the app is locked for the outside
    _admin(client)
    assert client.get("/calendar/a-secret-that-is-long-enough-1234567.ics").status_code == 200


def test_the_feed_needs_no_login_but_the_pages_and_the_switch_do(client, monkeypatch):
    """Direct access (not the Home Assistant panel): a calendar app has no session, so the secret is its credential - everything else still asks for one."""
    _admin(client)
    with db.tx() as conn:
        calendar_feed.switch(conn, True)
        secret = calendar_feed.token(conn)
    monkeypatch.delenv("CARASSISTANT_DEV")  # the guard now treats this request as one from outside
    assert client.get(f"/calendar/{secret}.ics").status_code == 200
    assert client.get("/calendar.ics").status_code == 303  # the file of all cars asks for a login
    assert client.post("/settings/calendar-feed", data={"enabled": "1"}).status_code in (303, 401, 403)
    with db.tx() as conn:
        assert calendar_feed.token(conn) == secret  # (nothing was changed without a login)


def test_the_switch_belongs_to_the_administrators():
    from carassistant import auth_web

    assert auth_web.admin_only("/settings/calendar-feed") and auth_web.admin_only("/settings/calendar-feed/renew")


def test_the_secret_is_never_in_the_clear_in_a_backup(client, tmp_path):
    """A backup file is carried around. The secret of the calendar is sealed with the key of this system (which is not in the file); with a passphrase it
    travels in the secrets block instead and comes back with the restore."""
    import io
    import sqlite3
    import zipfile

    from carassistant import backup, backupsecrets

    _admin()
    with db.tx() as conn:
        calendar_feed.switch(conn, True)
        secret = calendar_feed.token(conn)

    def database_of(blob: bytes) -> bytes:
        with zipfile.ZipFile(io.BytesIO(blob)) as zf:
            return zf.read("carassistant.db")

    def row_of(raw: bytes):
        copy = tmp_path / "copy.db"
        copy.write_bytes(raw)
        row = sqlite3.connect(copy).execute("SELECT value FROM settings WHERE key = ?", (calendar_feed.SETTING,)).fetchone()
        return row[0] if row else None

    plain = database_of(backup.create())
    assert secret.encode() not in plain and row_of(plain).startswith(vault.PREFIX)  # sealed: unreadable without this system's key
    blob = backup.create(passphrase="a long passphrase for a test")
    sealed = database_of(blob)
    assert secret.encode() not in sealed and row_of(sealed) is None  # gone from the database copy ...
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        held = backupsecrets.unseal(zf.read(backupsecrets.NAME), "a long passphrase for a test")
    assert held["settings"][calendar_feed.SETTING] == secret  # ... and in the block that only the passphrase opens


def _direct(monkeypatch, user_id):
    """A client from outside (not the Home Assistant panel), signed in as the user."""
    from fastapi.testclient import TestClient

    from carassistant import auth_web, web

    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    with db.tx() as conn:
        token = accounts.create_session(conn, user_id)
    client = TestClient(web.app, base_url=HOST, follow_redirects=False, headers={"Origin": HOST})
    client.cookies.set(auth_web.COOKIE, token)
    return client


def test_only_an_administrator_sees_the_secret_address(env, monkeypatch):
    with db.tx() as conn:
        admin = accounts.create_user(conn, "owner", "correct horse battery staple", admin=True)
        member = accounts.create_user(conn, "member", "another long passphrase here", admin=False)
        conn.execute(
            "INSERT INTO vehicles(name, fuel_type, slug) VALUES('Admin Car', 'petrol', 'admin-car')"
        )  # (the card exists while a car has the Appointments on)
        calendar_feed.switch(conn, True)
        secret = calendar_feed.token(conn)
        db.set_setting(conn, "ext.url", HOST)
        db.set_setting(conn, "rights.on", "1")  # (roles exist only with rights per person)
    config.forget_external()
    owner = _direct(monkeypatch, admin)
    page = owner.get("/settings/system").text
    assert f"{HOST}/calendar/{secret}.ics" in page
    plain = _direct(monkeypatch, member)
    page = plain.get("/settings/system")
    assert secret not in page.text and 'id="calendar"' not in page.text  # a member sees no card and no address
    assert plain.post("/settings/calendar-feed", data={}).status_code == 403
    assert plain.post("/settings/calendar-feed/renew").status_code == 403
    with db.tx() as conn:
        assert calendar_feed.token(conn) == secret  # (nothing changed)
