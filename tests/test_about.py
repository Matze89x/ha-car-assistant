from carassistant import about
from conftest import demo_car


def test_about_page_lists_vehicles_and_plugins(client):
    demo_car(client)
    page = client.get("/about")
    assert page.status_code == 200
    assert "Demo connector" in page.text
    assert "Matze89x" in page.text
    assert "about-stat" in page.text


def test_about_in_more_list(client):
    assert "/about" in client.get("/more").text


def test_human_size(monkeypatch):
    from carassistant import config

    monkeypatch.setattr(config, "language", lambda: "en")
    assert about.human(512) == "512 B"
    assert about.human(2048) == "2.0 KB"


def test_long_lists_are_paged(client, env):
    from carassistant import db, lists

    demo_car(client)
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles ORDER BY id LIMIT 1").fetchone()[0]
        for i in range(lists.size() * 2 + 5):
            conn.execute("INSERT INTO parts(vehicle_id, name, date) VALUES(?, ?, '2020-01-01')", (vid, f"Part {i}"))
    first = client.get(f"/v/{vid}/e/parts")
    second = client.get(f"/v/{vid}/e/parts?page=2")
    huge = client.get(f"/v/{vid}/e/parts?page=999")
    assert first.status_code == second.status_code == huge.status_code == 200
    assert "page=2" in first.text and "pager" in first.text
    assert first.text.count('<article class="rec') <= lists.size()
    assert huge.text.count('<article class="rec') > 0  # out-of-range page falls back to the last one
    assert 'data-more="' in first.text and "data-more=" not in huge.text  # scroll loading: next batch address, none on the last page


def test_route_svg_thins_huge_tracks_quickly():
    import time

    from carassistant import charts

    points = [(50 + i * 1e-5, 8 + i * 1e-5) for i in range(60000)]
    start = time.perf_counter()
    svg = charts.route_svg(points)
    assert time.perf_counter() - start < 1.0
    assert svg.count("L") <= charts.MAX_ROUTE_POINTS + 2
    assert 'class="end"' in svg


def test_about_and_charging_wording_in_german(client, env):
    from carassistant import db

    demo_car(client, electric=True)
    with db.tx() as conn:
        db.set_setting(conn, "language", "de")
    page = client.get("/about").text
    assert "Über" in page and "Installiert je Fahrzeug" in page and "Kaffee spendieren" in page
    assert "about." not in page  # no untranslated key shows


def test_the_files_are_paged_too(client):
    from carassistant import db, lists

    demo_car(client)
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles ORDER BY id LIMIT 1").fetchone()[0]
        for i in range(lists.size() + 3):
            conn.execute("INSERT INTO file_items(vehicle_id, name, size) VALUES(?, ?, 10)", (vid, f"Paged {i:03d}.txt"))
    page = client.get(f"/v/{vid}/files").text
    assert page.count('class="fx-row') == lists.size() and 'data-into="#fx-rows"' in page


def test_sizes_use_the_decimal_comma_in_german(monkeypatch):
    from carassistant import about, config

    monkeypatch.setattr(config, "language", lambda: "de")
    assert about.human(2048) == "2,0 KB" and about.human(512) == "512 B"
    monkeypatch.setattr(config, "language", lambda: "en")
    assert about.human(2048) == "2.0 KB"


def test_the_about_page_uses_the_empty_states_and_the_note_and_action_row_of_the_design(client):
    """The owner: the closing card looked "doof" (the info symbol far from its centred sentence, the button under it) and "no vehicle yet" was a hint in a card.
    The note and its button are ONE row (the note at the left, the button at the right); an empty list is the empty state of the design."""
    import re

    page = client.get("/about").text
    assert (
        '<div class="empty-state">' in page and "No vehicles yet." in page
    )  # the empty state: the symbol, ONE sentence (in the one window of what is installed)
    assert not re.search(r'class="empty-state"><p class="hint"', page)  # (not a hint)
    row = re.search(r'<div class="note-act">(.*?)</div>', page, re.S)
    assert row, "the note and the button are not one row"
    inside = row.group(1)
    assert inside.index('class="hint"') < inside.index('class="button"')  # the note first (left), the button after it (right)
    assert "A free hobby project" in inside and "Buy me a coffee" in inside
    assert 'href="https://t.me/ha_car_assistant"' in page and "Telegram chat" in page  # the community chat is linked
    demo_car(client)
    with_car = client.get("/about").text
    assert (
        'class="empty-state"' in with_car or "about-row" in with_car
    )  # a car without anything installed says so with the compact empty state, not a hint
    assert "1 entries" not in with_car and "1 Einträge" not in with_car  # (one entry is "1 entry")


def test_the_version_chip_is_left_out_when_there_is_no_version(client, monkeypatch):
    """The pictures of the guide are made with a version of nothing (``tools/demo_server.py``): the chip is gone, not an empty "v"."""
    from carassistant import about

    page = client.get("/about").text
    assert 'class="badge ok">v' in page  # the number this installation has
    real = about.collect

    def without_version(conn):
        return {**real(conn), "version": "", "stage": ""}

    monkeypatch.setattr(about, "collect", without_version)
    page = client.get("/about").text
    assert 'class="badge ok">v' not in page and "GitHub" in page  # the other chips stay
