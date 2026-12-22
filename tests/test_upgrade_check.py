"""tools/upgrade_check.py must not call a healthy update broken: it looks for the cards the pages have today and knows what an update adds on purpose.
(The check itself needs an older release from git and is run by hand, docs/maintaining.md.)"""

import sqlite3
from pathlib import Path

import upgrade_check

TEMPLATES = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "templates"


def test_the_cards_it_counts_are_the_cards_of_the_pages():
    pages = "\n".join(p.read_text(encoding="utf-8") for p in TEMPLATES.glob("*.html"))
    assert [function for function, _table, _page, card, _batches in upgrade_check.LISTS if card not in pages] == []


def _old_database() -> sqlite3.Connection:
    con = sqlite3.connect(":memory:")
    con.execute("CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT)")
    con.execute("CREATE TABLE user_notify (user_id INTEGER, events TEXT)")
    con.execute("INSERT INTO settings VALUES ('language', 'de')")
    con.execute('INSERT INTO user_notify VALUES (1, \'["service", "warnings"]\')')
    return con


def test_what_an_update_adds_on_purpose_is_no_change_and_anything_else_still_is():
    con = _old_database()
    settings = upgrade_check.table_digest(con, "settings", ["key", "value"])
    notify = upgrade_check.table_digest(con, "user_notify", ["user_id", "events"])
    con.execute("INSERT INTO settings VALUES ('migr.row_rules', '1')")  # a mark of something the start does once
    con.execute("UPDATE user_notify SET events = json_insert(events, '$[#]', 'alarm')")  # migration 110 (SQLite writes it without blanks)
    assert upgrade_check.table_digest(con, "settings", ["key", "value"]) == settings
    assert upgrade_check.table_digest(con, "user_notify", ["user_id", "events"], added="alarm") == notify
    assert upgrade_check.table_digest(con, "user_notify", ["user_id", "events"]) != notify  # not expected (a newer old release): a change
    con.execute('UPDATE user_notify SET events = \'["service","alarm"]\'')  # a choice got lost on the way
    assert upgrade_check.table_digest(con, "user_notify", ["user_id", "events"], added="alarm") != notify
    con.execute("UPDATE settings SET value = 'en' WHERE key = 'language'")
    assert upgrade_check.table_digest(con, "settings", ["key", "value"]) != settings


def test_only_once_marks_count_as_new_settings():
    before = {"language": "de", "migr.items_start": "1"}
    after = {**before, "migr.row_rules": "1", "something.else": "1"}
    assert upgrade_check.new_marks(before, after) == ["migr.row_rules"]
