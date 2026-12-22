"""An unanswered diagnosis is written down once - and no page waits for the database because of it."""

import time
from datetime import UTC, datetime, timedelta

from carassistant import db, scanlog, scans


def _car(conn):
    return conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Test Car', 'petrol')").lastrowid


def _unanswered(vehicle):
    with db.tx() as conn:
        vid = vehicle(conn)
        old = datetime.now(UTC) - timedelta(days=1)
        rid = scanlog.request(conn, vid, "full", None, {}, True, now=old)
        scans.ask(conn, vid, now=old, rid=rid)
    return vid


def test_an_ended_request_is_not_written_again(client):
    vid = _unanswered(_car)
    with db.tx() as conn:
        assert scans.stage(conn, vid)["phase"] == "silent"
    with db.tx() as conn:
        assert scans.stage(conn, vid)["phase"] == "silent"
        assert not conn.in_transaction  # a second look only reads


def test_the_first_look_releases_the_database_at_once(client):
    vid = _unanswered(_car)
    began = time.monotonic()
    assert client.get(f"/v/{vid}/security?tab=diagnosis").status_code == 200
    assert time.monotonic() - began < 8
