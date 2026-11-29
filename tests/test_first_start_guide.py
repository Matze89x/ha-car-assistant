"""The introduction (first-start guide): five steps - language and design, the overview of the six places, the first car, what to use, who may open it - and a finish
with the first steps. Written in both languages; no navigation on any of its pages."""

from tests.test_web import create_vehicle

from carassistant import db


def _reset_language():
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.language'")


def test_the_guide_opens_with_a_welcome_and_leads_to_an_overview_of_the_six_places(client):
    _reset_language()
    first = client.get("/setup/language").text
    assert "Step 1 of 5" in first and "Welcome to Car Assistant" in first and "kept at home, inside Home Assistant" in first
    assert "Language and design can be changed any time in the settings." in first
    r = client.post("/setup/language", data={"language": "en"})
    assert r.status_code == 303 and r.headers["location"].endswith("/setup/welcome")  # step 2
    page = client.get("/setup/welcome").text
    assert "Step 2 of 5" in page and "How Car Assistant is laid out" in page
    for place in ("Dashboard", "Security", "Workshop", "Trips", "Fuel", "More"):
        assert f"<b>{place}</b>" in page, place  # the six places of the bar, one line each
    assert page.count('class="card intro-place"') == 6
    assert "Everything belongs to one car" in page and "Nothing goes online by itself" in page and "Switch off what you do not need" in page
    assert 'action="/vehicles/new"' in page and 'href="/setup/language"' in page  # on to the car, back to the language
    assert 'id="tabbar"' not in page and 'class="more-pane"' not in page  # a page of the guide: no navigation
    german = client.post("/setup/language", data={"language": "de"})
    assert german.headers["location"].endswith("/setup/welcome")
    de = client.get("/setup/welcome").text
    assert "Schritt 2 von 5" in de and "So ist Car Assistant aufgebaut" in de and "<b>Werkstatt</b>" in de and "<b>Sicherheit</b>" in de
    client.post("/setup/language", data={"language": "en"})


def test_the_first_car_of_the_guide_asks_for_the_basics_and_points_to_the_vehicle_passport(client):
    _reset_language()
    client.post("/setup/language", data={"language": "de"})
    page = client.get("/vehicles/new").text
    assert "Schritt 3 von 5" in page and "Dein Fahrzeug" in page
    assert "Weitere Angaben - freiwillig" not in page and '<details class="card fgroup"' not in page  # no optional groups
    assert "kannst du jederzeit unter Weiteres → Fahrzeugpass vollständig ausfüllen" in page  # everything else: at the vehicle passport
    client.post("/setup/language", data={"language": "en"})


def test_every_step_of_the_guide_counts_of_five(client):
    _reset_language()
    client.post("/setup/language", data={"language": "en"})
    assert "Step 3 of 5" in client.get("/vehicles/new").text  # the first car (the guide's own page: the first one, no car yet)
    create_vehicle(client, "Guide Car")
    assert "Step 4 of 5" in client.get("/setup/functions").text
    assert "Step 5 of 5" in client.get("/setup/access").text


def test_the_functions_step_has_every_function_on_and_the_two_extras_off_at_the_very_bottom(client, monkeypatch):
    """Step 4: every function is on to begin with (switch off what you do not need); at the very bottom, under *Extras*, stand Home Assistant (a plugin)
    and Coding (an integration) - both OFF; what is turned on is installed for the first car at once."""
    from pathlib import Path

    from carassistant import sources

    monkeypatch.setattr(
        sources, "BUNDLE", Path(sources.__file__).parent / "stdsource"
    )  # (the tests fake their sources: this one reads the copy that came with the app)
    with db.tx() as conn:
        db.set_setting(conn, "stdsource.seen", "")
        sources.seed_bundled(conn)  # the standard source as it came with the app (no connection)
    vid = create_vehicle(client, "Extras Car")
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.access_done'")  # the guide is still going on
    text = client.get("/setup/functions").text
    assert "Step 4 of 5" in text and "Everything is on to begin with" in text
    assert 'value="tires" checked' in text and 'value="manual" checked' in text  # every function is on
    extras = text[text.index(">Extras<") :]
    assert text.index('value="tires"') < text.index(">Extras<")  # the extras stand at the very bottom, under the functions
    for name in ("Home Assistant", "Coding"):
        assert name in extras, name
    assert "Additive" not in text  # (it is found under More -> Integrations)
    assert "Home Assistant" in extras and "quite simply" in extras  # what it does, in a few words
    assert "For you if your car, a tracker or a wallbox is already in Home Assistant." in extras
    assert 'name="pkg" value="plugin:home-assistant"' in extras and 'name="pkg" value="integration:coding"' in extras
    assert 'value="plugin:home-assistant" checked' not in extras and 'value="integration:coding" checked' not in extras  # both OFF
    assert 'id="tabbar"' not in text  # a page of the guide: no navigation
    r = client.post(
        "/setup/functions",
        data={"on": ["service", "fuel"], "pkg": ["integration:coding", "plugin:nonsense", "integration:home-assistant"]},
        follow_redirects=False,
    )
    assert r.status_code == 303 and r.headers["location"].endswith("/setup/access")
    with db.tx() as conn:
        have = {row["addon_id"] for row in conn.execute("SELECT addon_id FROM vehicle_addons WHERE vehicle_id = ?", (vid,))}
    assert (
        "coding" in have and "home-assistant" not in have
    )  # only what was turned on - and only what the guide offered (the wrong kind is refused)
    again = client.get("/setup/functions").text
    assert 'value="integration:coding"' not in again  # what the car has is not offered again
    assert "Choose the Home Assistant entities" not in client.get("/setup/done").text
    r = client.post("/setup/functions", data={"on": ["service"], "pkg": ["plugin:home-assistant"]}, follow_redirects=False)
    assert r.status_code == 303
    assert "Choose the Home Assistant entities" in client.get("/setup/done").text  # the finish says what to do next with it
    assert "/setup/connect" not in client.get("/setup/access").text  # (the extra step is gone: the access step goes back to the functions)
