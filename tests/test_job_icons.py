"""A job of the Workshop (Maintenance): the symbol the person gives it in the picker in front of its title, and the switch of its form.

The symbol follows the title by itself (a brake job gets the brake symbol); the picker lets the person choose any symbol about the car, its parts, fluids, electrics
and the tools instead. The switch of the form says what it does - *Activate reminders*, yes / no - and posts the right way round."""

from tests.test_web import create_vehicle, slug

from carassistant import db, icons


def _chip(page: str, title: str) -> str:
    """The head of the card of one job (its symbol, its title)."""
    for chunk in page.split('<article class="card za-card')[1:]:
        if f"<b>{title}</b>" in chunk:
            return chunk[: chunk.index("</header>")]
    raise AssertionError(f"no card for {title}")


def _card(page: str, title: str) -> str:
    for chunk in page.split('<article class="card za-card')[1:]:
        if f"<b>{title}</b>" in chunk:
            return chunk[: chunk.index("</article>")]
    raise AssertionError(f"no card for {title}")


def test_the_picker_in_front_of_the_title_offers_the_symbols_of_the_car_its_parts_and_the_tools(client):
    base = f"/v/{slug(create_vehicle(client))}/maintenance"
    page = client.get(base).text
    assert 'data-pick-open="jp-new"' in page and 'type="hidden" name="icon"' in page  # the chip, the field that is posted
    template = page[page.index('<template id="job-icons">') :]
    template = template[: template.index("</template>")]
    assert template.count('<input type="radio"') == len(icons.JOB_ICONS) + 1  # every symbol, and the automatic one first
    assert template.index('value=""') < template.index(f'value="{icons.JOB_ICONS[0]}"')
    for name in (
        "car-brake-abs", "oil", "engine", "wrench", "hammer-wrench", "tire", "car-battery", "air-conditioner", "fuse", "car-windshield", "car-wash", "gas-station",
        "screwdriver", "pliers", "car-light-high", "airbag", "car-turbocharger", "sticker-check-outline",
    ):  # fmt: skip
        assert f'value="{name}"' in template, name
    assert len(icons.JOB_ICONS) >= 100 and all(name in icons.ICONS for name in icons.JOB_ICONS)  # (a symbol that is offered must exist)
    assert len(set(icons.JOB_ICONS)) == len(icons.JOB_ICONS)  # ... and appears once


def test_a_chosen_symbol_is_kept_and_shown_and_without_one_the_title_decides(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/maintenance"
    assert client.post(base, data={"title": "Oil", "icon": "car-battery"}).status_code == 303  # chosen
    client.post(base, data={"title": "Brake pads"})  # none: the title decides ("brake")
    client.post(base, data={"title": "Roof rack", "icon": "not-a-symbol"})  # not one of the offered: ignored
    with db.tx() as conn:
        stored = {r["title"]: r["icon"] for r in conn.execute("SELECT title, icon FROM tasks WHERE vehicle_id = ?", (vid,))}
    assert stored == {"Oil": "car-battery", "Brake pads": None, "Roof rack": None}
    page = client.get(base).text
    assert f'd="{icons.ICONS["car-battery"]}"' in _chip(page, "Oil")
    assert f'd="{icons.ICONS["car-brake-parking"]}"' in _chip(page, "Brake pads")  # what the title says
    assert f'd="{icons.ICONS["wrench"]}"' in _chip(page, "Roof rack")  # nothing it knows: the wrench
    assert 'name="icon" value="car-battery"' in _card(page, "Oil")  # the edit form of the card starts with the choice
    with db.tx() as conn:
        job = conn.execute("SELECT id FROM tasks WHERE vehicle_id = ? AND title = 'Oil'", (vid,)).fetchone()["id"]
    assert client.post(f"{base}/{job}", data={"title": "Oil", "icon": ""}).status_code == 303  # back to automatic
    with db.tx() as conn:
        assert conn.execute("SELECT icon FROM tasks WHERE id = ?", (job,)).fetchone()["icon"] is None


def test_the_status_tile_lists_a_due_job_with_its_own_symbol(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/maintenance"
    client.post(base, data={"title": "Belt", "interval_months": "12", "last_date": "2000-01-01", "icon": "piston"})
    page = client.get(base).text
    tile = page[page.index('class="sh-list"') :]
    assert f'd="{icons.ICONS["piston"]}"' in tile[: tile.index("</ul>")]  # the due list uses the chosen symbol, not the one of the title


def test_the_reminders_switch_says_what_it_does_and_posts_the_right_way_round(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/maintenance"
    page = client.get(base).text
    assert "Activate reminders" in page and "No reminders" not in page  # a statement the yes / no under it answers
    add = page[page.index('id="task-add"') :]
    switch = add[add.index('name="muted" value="0"') - 20 :]
    assert " checked" in switch[: switch.index(">")]  # a new job reminds - the switch starts ON
    assert add.index('type="hidden" name="muted" value="1"') < add.index(
        'name="muted" value="0"'
    )  # the "no" first, the switch's "yes" after it
    client.post(base, data={"title": "Reminds", "muted": ["1", "0"]})  # the browser with the switch ON: hidden 1, then 0
    client.post(base, data={"title": "Silent", "muted": ["1"]})  # ... with the switch OFF: only the hidden 1
    client.post(base, data={"title": "Plain"})  # (a client that knows nothing of the switch: as before, reminders on)
    with db.tx() as conn:
        muted = {r["title"]: r["muted"] for r in conn.execute("SELECT title, muted FROM tasks WHERE vehicle_id = ?", (vid,))}
    assert muted == {"Reminds": 0, "Silent": 1, "Plain": 0}
    shown = client.get(base).text
    assert "muted-row" in _card_head(shown, "Silent") and "muted-row" not in _card_head(shown, "Reminds")  # a silent job is dimmed
    silent = _card(shown, "Silent")
    assert (
        'name="muted" value="0"' in silent and " checked" not in silent[silent.index('name="muted" value="0"') :].split(">")[0]
    )  # its form: the switch is OFF


def _card_head(page: str, title: str) -> str:
    """The opening tag of the card of one job (its classes)."""
    for chunk in page.split('<article class="card za-card')[1:]:
        if f"<b>{title}</b>" in chunk:
            return chunk[: chunk.index(">")]
    raise AssertionError(f"no card for {title}")


def test_a_job_is_saved_and_edited_inside_the_home_assistant_panel_too(client):
    """Inside Home Assistant the app lives under an ingress path: the forms of a job post to it, and every answer leads back inside it - saving works there, not only at the root."""
    ing = {"X-Ingress-Path": "/api/hassio_ingress/tok"}
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/maintenance"
    page = client.get(base, headers=ing).text
    assert 'action="/api/hassio_ingress/tok/v/' in page  # the form of a new job posts inside the panel
    saved = client.post(base, data={"title": "Roof rack", "icon": "wrench", "muted": ["1", "0"]}, headers=ing, follow_redirects=False)
    assert saved.status_code == 303 and saved.headers["location"].startswith("/api/hassio_ingress/tok/v/")  # and comes back inside it
    with db.tx() as conn:
        job = conn.execute("SELECT id, title FROM tasks WHERE vehicle_id = ?", (vid,)).fetchone()
    assert job["title"] == "Roof rack"
    changed = client.post(f"{base}/{job['id']}", data={"title": "Roof box", "muted": ["1", "0"]}, headers=ing, follow_redirects=False)
    assert changed.status_code == 303 and changed.headers["location"].startswith("/api/hassio_ingress/tok/v/")
    with db.tx() as conn:
        assert conn.execute("SELECT title FROM tasks WHERE id = ?", (job["id"],)).fetchone()["title"] == "Roof box"


def test_the_gear_is_the_same_two_gears_for_every_name():
    assert icons.ICONS["cog"] == icons.ICONS["cogs"] == icons.ICONS["settings"]  # one drawing everywhere
