"""The line under a page title: the name of the car - and where no car belongs to the page, ONE short sentence (or the person's name on a personal page)."""

import re

from carassistant import db


def _main_head(html: str) -> str:
    """The header of the page itself (not the More list that stands beside it)."""
    main = html[html.index("<main") :]
    start = main.index('<div class="page-head')
    return main[start : start + 2500]


def test_pages_without_a_car_say_what_they_are_for(client):
    for path, word in (("/vehicles", "cars at a glance"), ("/about", "Version, links"), ("/vehicles/new", "A name is enough")):
        head = _main_head(client.get(path).text)
        assert 'class="ph-s ph-about"' in head, path
        assert word in head, path
    head = _main_head(client.get("/settings/system").text)
    assert "ph-about" in head and "whole app" in head


def test_the_user_page_names_the_person(client):
    html = client.get("/settings/user").text
    head = _main_head(html)
    assert "ph-about" in head
    assert "Personal page of" in head or "Your personal page" in head  # with an account: its name stands in it


def test_a_page_of_a_car_keeps_the_car_name(client):
    client.post("/vehicles", data={"fuel2_type": "", "name": "Name Line Car", "fuel_type": "petrol"})
    with db.tx() as conn:
        slug = conn.execute("SELECT slug FROM vehicles WHERE name = 'Name Line Car'").fetchone()["slug"]
    head = _main_head(client.get(f"/v/{slug}/files").text)
    assert "data-car" in head and "Name Line Car" in head
    assert "ph-about" not in head


def test_the_restore_is_one_button_over_the_whole_width_not_a_card(client):
    html = client.get("/vehicles").text
    assert re.search(r'<details class="vrestore" id="vrestore">\s*<summary class="ghost-btn">', html)
    assert 'class="card add-card" id="vrestore"' not in html
