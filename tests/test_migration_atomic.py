"""A migration is applied whole or not at all: a script that fails half way leaves the database exactly as it was (its schema number, too), so the version
before can still open it and the next start does not stumble over what the half script left."""

import sqlite3

import pytest

from carassistant import config, db


def _state():
    conn = sqlite3.connect(config.db_path())
    try:
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        tables = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        return version, tables
    finally:
        conn.close()


def test_a_migration_that_fails_half_way_changes_nothing_and_the_next_start_works(env, monkeypatch):
    version, tables = _state()
    assert version == len(db.MIGRATIONS)
    broken = "CREATE TABLE half_done(x INTEGER);\nINSERT INTO half_done VALUES (1);\nINSERT INTO no_such_table VALUES (2);"
    monkeypatch.setattr(db, "MIGRATIONS", [*db.MIGRATIONS, broken])
    with pytest.raises(sqlite3.OperationalError):
        db.migrate()
    assert _state() == (version, tables)  # not the table, not the row, not the schema number
    # the repaired migration (the next release) applies cleanly on the same database
    monkeypatch.setattr(db, "MIGRATIONS", [*db.MIGRATIONS[:-1], "CREATE TABLE half_done(x INTEGER);\nINSERT INTO half_done VALUES (1);"])
    assert db.migrate() == version + 1
    after_version, after_tables = _state()
    assert after_version == version + 1 and after_tables == tables | {"half_done"}


def test_a_migration_whose_last_line_is_a_comment_without_a_semicolon_still_applies(env, monkeypatch):
    version, _tables = _state()
    monkeypatch.setattr(db, "MIGRATIONS", [*db.MIGRATIONS, "CREATE TABLE tail_ok(x INTEGER)  -- no semicolon, no newline"])
    assert db.migrate() == version + 1 and "tail_ok" in _state()[1]
