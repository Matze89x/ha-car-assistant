"""Before an update that CHANGES an existing database, a whole copy of it is kept next to it (db._keep_copy, data/backups/pre-update-*.db): a migration
that went through but turned the data into something wrong is then not the end of it. The copy never stands in the way of the start (no room on the disk,
any other trouble: the update goes on), only the two newest copies are kept, and the Backup card of the settings offers the newest one for download."""

import sqlite3
from collections import namedtuple

from carassistant import config, db


def _later(monkeypatch, *scripts):
    """The app of the next release: more migrations than the database has."""
    monkeypatch.setattr(db, "MIGRATIONS", [*db.MIGRATIONS, *scripts])


def _read(path, sql):
    conn = sqlite3.connect(path)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def test_a_new_database_has_nothing_to_lose_and_gets_no_copy(env):
    assert db.update_copies() == []  # (the fixture migrated an empty data folder)
    assert db.migrate() == len(db.MIGRATIONS) and db.update_copies() == []  # an update that has nothing to apply: no copy either


def test_an_update_that_changes_the_database_keeps_a_copy_of_what_it_started_from(env, monkeypatch):
    with db.tx() as conn:
        db.set_setting(conn, "probe", "before")
    before = len(db.MIGRATIONS)
    _later(
        monkeypatch, "UPDATE settings SET value = 'wrong' WHERE key = 'probe';"
    )  # a migration that goes through but does the wrong thing
    assert db.migrate() == before + 1
    (copy,) = db.update_copies()
    assert _read(config.db_path(), "SELECT value FROM settings WHERE key = 'probe'") == [("wrong",)]
    assert _read(copy, "SELECT value FROM settings WHERE key = 'probe'") == [("before",)]  # what the update started from
    assert _read(copy, "PRAGMA user_version") == [(before,)] and db.copy_info(copy)["schema"] == before
    assert _read(copy, "PRAGMA integrity_check") == [("ok",)]


def test_a_migration_that_fails_still_leaves_the_copy_and_the_database_as_it_was(env, monkeypatch):
    import pytest

    with db.tx() as conn:
        db.set_setting(conn, "probe", "before")
    _later(monkeypatch, "UPDATE settings SET value = 'half' WHERE key = 'probe';\nINSERT INTO no_such_table VALUES (1);")
    with pytest.raises(sqlite3.OperationalError):
        db.migrate()
    assert _read(config.db_path(), "SELECT value FROM settings WHERE key = 'probe'") == [("before",)]
    assert len(db.update_copies()) == 1


def test_only_the_two_newest_copies_are_kept(env, monkeypatch):
    for step in range(3):
        _later(monkeypatch, f"CREATE TABLE step_{step}(x INTEGER);")
        db.migrate()
    kept = db.update_copies()
    assert len(kept) == db.KEEP_COPIES == 2
    assert [db.copy_info(p)["schema"] for p in kept] == [
        len(db.MIGRATIONS) - 1,
        len(db.MIGRATIONS) - 2,
    ]  # the newest first; the oldest is gone


def test_no_room_on_the_disk_means_no_copy_but_the_update_goes_on(env, monkeypatch):
    Usage = namedtuple("Usage", "total used free")
    monkeypatch.setattr(db.shutil, "disk_usage", lambda _path: Usage(100, 100, 0))
    _later(monkeypatch, "CREATE TABLE after_update(x INTEGER);")
    assert db.migrate() == len(db.MIGRATIONS)
    assert db.update_copies() == [] and _read(config.db_path(), "SELECT name FROM sqlite_master WHERE name = 'after_update'")


def test_a_copy_that_cannot_be_made_never_stops_the_update_and_leaves_nothing_half_written(env, monkeypatch):
    def broken(*_args, **_kwargs):
        raise OSError("the disk went away")

    monkeypatch.setattr(db.os, "replace", broken)
    _later(monkeypatch, "CREATE TABLE after_update(x INTEGER);")
    assert db.migrate() == len(db.MIGRATIONS)
    folder = db.copies_dir()
    assert db.update_copies() == [] and not list(folder.glob("*.part"))
    assert _read(config.db_path(), "SELECT name FROM sqlite_master WHERE name = 'after_update'")


def test_a_part_left_by_a_power_cut_is_cleaned_at_the_next_update(env, monkeypatch):
    db.copies_dir().mkdir(parents=True, exist_ok=True)
    left = db.copies_dir() / "pre-update-20260101-000000-s1.part"
    left.write_bytes(b"half")
    _later(monkeypatch, "CREATE TABLE after_update(x INTEGER);")
    db.migrate()
    assert not left.exists() and len(db.update_copies()) == 1


def test_the_settings_offer_the_newest_copy_for_download(client, monkeypatch):
    page = client.get("/settings/system").text
    assert "/settings/pre-update.db" not in page  # nothing to offer yet
    assert client.get("/settings/pre-update.db").status_code == 303  # (and nothing to download)
    with db.tx() as conn:
        db.set_setting(conn, "probe", "before")
    before = len(db.MIGRATIONS)
    _later(monkeypatch, "CREATE TABLE after_update(x INTEGER);")
    db.migrate()
    page = client.get("/settings/system").text
    assert 'href="/settings/pre-update.db"' in page and f"schema {before}" in page
    answer = client.get("/settings/pre-update.db")
    assert answer.status_code == 200 and answer.headers["cache-control"] == "no-store"
    assert f"schema{before}.db" in answer.headers["content-disposition"]
    assert answer.content[:15] == b"SQLite format 3"
