"""The line under a page title: the name of the car - and where no car belongs to the page, ONE short sentence (or the person's name on a personal page)."""

import re
from pathlib import Path

from carassistant import db

TEMPLATES = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "templates"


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


def _page_head_calls(text: str) -> list[list[str]]:
    """The arguments of every ``page_head(...)`` in a template, split at the commas of the call itself (a string or a bracket keeps its commas)."""
    calls = []
    for found in re.finditer(r"page_head\(", text):
        depth, quote, args, current = 1, "", [], ""
        for i in range(found.end(), len(text)):
            ch = text[i]
            if quote:
                quote = "" if ch == quote and text[i - 1] != "\\" else quote
            elif ch in "'\"":
                quote = ch
            elif ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
                if not depth:
                    break
            elif ch == "," and depth == 1:
                args.append(current.strip())
                current = ""
                continue
            current += ch
        calls.append([*args, current.strip()])
    return calls


def test_no_page_hands_the_name_of_the_car_to_the_page_head_by_hand():
    """The line under the title is the car's name WITH the sign to change the car beside it (from two cars on): the default of ``page_head`` makes both. A page that passed
    ``v.name`` as the line itself got the name and no sign - the Coding page and six more had none while every other page had it. The line is passed only where it says something else."""
    by_hand = []
    for path in sorted(TEMPLATES.rglob("*.html")):
        for args in _page_head_calls(path.read_text(encoding="utf-8")):
            third = args[2] if len(args) > 2 and not re.match(r"\w+\s*=", args[2]) else ""  # (the line may stand third ...)
            line = next((a.split("=", 1)[1] for a in args if a.startswith("sub=")), third)  # ... or be named
            if line.replace(" ", "") in ("v.name", "v['name']", 'v["name"]'):
                by_hand.append(path.name)
    assert not by_hand, f"these pages pass the name of the car to page_head themselves (leave the line out): {by_hand}"


def test_the_pages_that_passed_the_car_name_by_hand_now_show_the_sign_to_change_the_car(client):
    for name in ("Sign Car", "Other Car"):  # (the sign is there only where there is a car to change to)
        client.post("/vehicles", data={"fuel2_type": "", "name": name, "fuel_type": "petrol"})
    with db.tx() as conn:
        slug = conn.execute("SELECT slug FROM vehicles WHERE name = 'Sign Car'").fetchone()["slug"]
    for path in ("media", "widgets"):
        head = _main_head(client.get(f"/v/{slug}/{path}").text)
        line = head.split('class="ph-s" data-car>', 1)[1].split("</div>")[0]
        assert line.startswith("Sign Car") and 'class="cur-switch"' in line, path


def _header_of(html: str) -> str:
    """The whole page header of the page itself: from its opening to the slot of the notices (the More list beside it is not in it)."""
    main = html[html.index("<main") :]
    return main[: main.index("notice-slot")]


def test_the_restore_of_a_car_is_a_light_icon_in_the_header_of_the_vehicles_page(client):
    """Vehicles: the Restore stands in the page header - a plain light action (no `primary`, no `labelled`: a round upload icon on a phone AND a tablet, its word from 1100 px
    through `.lbl`), left of the red Add (the main action is last); nothing is left at the bottom. The window it opens stays: a file, the passphrase only when the file has secrets."""
    for cars in (0, 1):  # the welcome state of a fresh install has it, too
        if cars:
            client.post("/vehicles", data={"fuel2_type": "", "name": "Restore Car", "fuel_type": "petrol"})
        html = client.get("/vehicles").text
        head = _header_of(html)
        button = re.search(r'<button type="button" class="button" data-open="vrestore-dlg"[^>]*>(.*?)</button>', head, flags=re.S)
        assert button, "a plain light header action"
        assert 'aria-label="Restore from a backup"' in button.group(0) and 'title="Restore from a backup"' in button.group(0)
        assert '<span class="lbl">Restore from a backup</span>' in button.group(1)
        assert ('class="button primary" href="/vehicles/new"' in head) == bool(cars)
        if cars:
            assert head.index("vrestore-dlg") < head.index('class="button primary"'), "the main action (Add) stands last"
        assert 'class="vrestore"' not in html and 'class="card add-card" id="vrestore"' not in html  # no second button at the bottom
        window = html.split('<dialog id="vrestore-dlg"')[1].split("</dialog>")[0]
        assert 'name="backup"' in window and 'name="passphrase"' not in window


def test_the_page_add_vehicle_keeps_the_restore_as_one_button_over_the_whole_width_not_a_card(client):
    html = client.get("/vehicles/new").text
    assert re.search(r'<div class="vrestore">\s*<button type="button" class="ghost-btn" data-open="vrestore-dlg"', html)
    assert 'class="card add-card" id="vrestore"' not in html
    assert (
        '<dialog id="vrestore-dlg"' in html and 'name="passphrase"' not in html.split('<dialog id="vrestore-dlg"')[1].split("</dialog>")[0]
    )  # a window; the passphrase is asked only when the file has secrets


def test_the_car_chooser_has_a_light_button_to_manage_the_vehicles(client):
    """Choosing a car (two or more cars, the start page): at the top right a light button - not the red one - leads to the page Vehicles; that page itself has the red Add."""
    for name in ("One", "Two"):
        client.post("/vehicles", data={"fuel2_type": "", "name": name, "fuel_type": "petrol"})
    page = client.get("/").text
    head = page.split("<main>")[1].split("notice-slot")[0]
    assert (
        'href="/vehicles"' in head and 'class="button labelled"' in head and "primary" not in head
    )  # `labelled`: it carries its word on a tablet too, not only from 1100 px
    assert 'class="button primary" href="/vehicles/new"' in client.get("/vehicles").text
