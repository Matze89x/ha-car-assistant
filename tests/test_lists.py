"""A list loads 10 cards at a time (the person may choose 25, 50 or 100): 5 was too small - every screen asked for another batch - and a stored 5 is 10 now."""

import sqlite3

from tests.test_web import create_vehicle, slug

from carassistant import db, lists, userprefs


def test_a_batch_is_ten_cards_to_begin_with_and_five_is_gone():
    assert lists.SIZES == (10, 25, 50, 100) and lists.DEFAULT == 10
    assert lists.clean(5) is None and lists.clean("10") == 10 and lists.clean("100") == 100 and lists.clean("7") is None


def test_whoever_had_chosen_five_gets_ten(client):
    with db.tx() as conn:
        assert lists.current_choice(conn, None) == 10  # nothing chosen
        db.set_setting(conn, lists.SETTING, "5")  # the system's old choice
        assert lists.current_choice(conn, None) == 10
        db.set_setting(conn, lists.SETTING, "25")
        assert lists.current_choice(conn, None) == 25  # a choice that is still one stays
    page = client.get("/settings/user").text
    assert '<option value="5"' not in page and '<option value="10"' in page and '<option value="25" selected' in page


def test_the_update_writes_the_ten_over_a_stored_five():
    sql = (db.SCHEMA_DIR / "migrations_71.sql").read_text(encoding="utf-8")
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        "CREATE TABLE settings (key TEXT PRIMARY KEY, value TEXT);"
        "CREATE TABLE user_prefs (user_id INTEGER, key TEXT, value TEXT);"
        "INSERT INTO settings VALUES ('ui.page_size', '5'), ('ui.theme', 'light');"
        "INSERT INTO user_prefs VALUES (1, 'page_size', '5'), (2, 'page_size', '50'), (3, 'design', '5');"
    )
    conn.executescript(sql)
    assert dict(conn.execute("SELECT key, value FROM settings").fetchall()) == {"ui.page_size": "10", "ui.theme": "light"}
    assert conn.execute("SELECT user_id, key, value FROM user_prefs ORDER BY user_id").fetchall() == [
        (1, "page_size", "10"),
        (2, "page_size", "50"),
        (3, "design", "5"),  # (only the batch size is touched)
    ]


def test_a_list_hands_out_ten_cards_and_points_to_the_next_batch(client):
    vid = create_vehicle(client, "Ten Car")
    with db.tx() as conn:
        for i in range(25):
            conn.execute(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_total) VALUES(?, ?, ?, 40, 70)",
                (vid, f"2026-01-{i + 1:02d}", 1000 + i),
            )
    page = client.get(f"/v/{slug(vid)}/e/fuel").text
    assert page.count('<article class="rec') == 10  # ten cards
    assert 'data-more="' in page and 'data-into=".rec-grid"' in page and 'data-total="25"' in page
    last = client.get(
        f"/v/{slug(vid)}/e/fuel?page=3"
    ).text  # the last batch: the pager still names its list (the script needs it for the count)
    assert 'data-into=".rec-grid"' in last and 'data-more="' not in last
    assert userprefs.KEYS and "page_size" in userprefs.KEYS
