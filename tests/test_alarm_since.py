"""Since when the alarm has been going off: the moment is kept when ``alarm_state`` turns to "triggered", stays while the car keeps reporting it and goes
with the alarm. Said on the Security page, in the Home tile and in the alarm message."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from tests.test_web import create_vehicle, slug

from carassistant import connectors, db, i18n, notify, status, vehiclebackup


def _say(vid, state, at):
    with db.tx() as conn:
        connectors._store(conn, vid, "alarm_state", state, at.strftime("%Y-%m-%dT%H:%M:%SZ"))


def _since(vid):
    with db.tx() as conn:
        row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'alarm_since'", (vid,)).fetchone()
    return row["value"] if row else None


def _words(vid, lang="en"):
    with db.tx() as conn:
        return status.alarm_since(status.rows(conn, vid), i18n.translator(lang))


def test_the_moment_is_the_first_report_of_the_alarm_and_goes_with_it(client):
    vid = create_vehicle(client)
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(minutes=30)
    _say(vid, "armed", start - timedelta(minutes=5))
    assert _since(vid) is None and _words(vid) == ""
    _say(vid, "triggered", start)
    _say(vid, "triggered", start + timedelta(minutes=10))  # it keeps reporting: the moment stays
    assert _since(vid) == start.strftime("%Y-%m-%dT%H:%M:%SZ")
    _say(vid, "disarmed", start + timedelta(minutes=20))
    assert _since(vid) is None and _words(vid) == ""
    _say(vid, "triggered", start + timedelta(minutes=25))  # a second alarm has its own moment
    assert _since(vid) == (start + timedelta(minutes=25)).strftime("%Y-%m-%dT%H:%M:%SZ")


def test_the_words_name_the_day_and_an_alarm_of_unknown_start_says_nothing(client):
    vid = create_vehicle(client)
    local = datetime.now().astimezone().replace(hour=12, minute=0, second=0, microsecond=0)
    for days, start in ((0, "Since today, "), (1, "Since yesterday, "), (5, "Since ")):
        _say(vid, "off", local - timedelta(days=days, minutes=1))
        with db.tx() as conn:
            conn.execute("DELETE FROM live WHERE vehicle_id = ?", (vid,))
        _say(vid, "triggered", (local - timedelta(days=days)).astimezone(UTC))
        words = _words(vid)
        assert words.startswith(start) and "12:00" in words
        assert days < 5 or ("today" not in words and "yesterday" not in words)
        assert _words(vid, "de").startswith("Seit ")
    with db.tx() as conn:  # an alarm that was already stored before this was kept
        conn.execute("DELETE FROM live WHERE vehicle_id = ? AND key = 'alarm_since'", (vid,))
    assert _words(vid) == ""


def test_the_security_page_the_home_tile_and_the_message_say_it(client):
    vid = create_vehicle(client)
    _say(vid, "triggered", datetime.now(UTC) - timedelta(minutes=1))
    words = _words(vid)
    assert words
    assert words in client.get(f"/v/{slug(vid)}/security").text
    assert words in client.get(f"/v/{slug(vid)}").text
    with db.tx() as conn:
        lines, _keys, _pages = notify._alarm_lines(conn, vid, status.rows(conn, vid), "u", datetime.now(UTC), i18n.translator("en"))
    assert lines == [f"The car alarm has gone off. {words}"]


def test_the_moment_comes_back_from_a_backup(client):
    vid = create_vehicle(client)
    start = datetime.now(UTC).replace(microsecond=0) - timedelta(hours=2)
    _say(vid, "triggered", start)
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    with db.tx() as conn:
        new = vehiclebackup.restore(conn, data)
    assert new != vid and _since(new) == start.strftime("%Y-%m-%dT%H:%M:%SZ")
