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
    assert "Step 1 of 6" in first and "Welcome to Car Assistant" in first and "kept at home, inside Home Assistant" in first
    assert "Language and design can be changed any time in the settings." in first
    r = client.post("/setup/language", data={"language": "en"})
    assert r.status_code == 303 and r.headers["location"].endswith("/setup/welcome")  # step 2
    page = client.get("/setup/welcome").text
    assert "Step 2 of 6" in page and "How Car Assistant is laid out" in page
    for place in ("Dashboard", "Security", "Workshop", "Trips", "Fuel", "More"):
        assert f"<b>{place}</b>" in page, place  # the six places of the bar, one line each
    assert page.count('class="card intro-place"') == 6
    assert "Everything belongs to one car" in page and "Nothing goes online by itself" in page and "Switch off what you do not need" in page
    assert 'action="/vehicles/new"' in page and 'href="/setup/language"' in page  # on to the car, back to the language
    assert 'id="tabbar"' not in page and 'class="more-pane"' not in page  # a page of the guide: no navigation
    german = client.post("/setup/language", data={"language": "de"})
    assert german.headers["location"].endswith("/setup/welcome")
    de = client.get("/setup/welcome").text
    assert "Schritt 2 von 6" in de and "So ist Car Assistant aufgebaut" in de and "<b>Werkstatt</b>" in de and "<b>Sicherheit</b>" in de
    client.post("/setup/language", data={"language": "en"})


def test_every_step_of_the_guide_counts_of_five(client):
    _reset_language()
    client.post("/setup/language", data={"language": "en"})
    assert "Step 3 of 6" in client.get("/vehicles/new").text  # the first car (the guide's own page: the first one, no car yet)
    create_vehicle(client, "Guide Car")
    assert "Step 4 of 6" in client.get("/setup/functions").text
    assert "Step 6 of 6" in client.get("/setup/access").text


def test_the_guide_asks_which_connections_and_extras_you_want_and_installs_what_was_chosen(client, monkeypatch):
    """Step 5 offers the packages of the standard source with what they are and for whom; what is switched on is installed for the first car at once."""
    from pathlib import Path

    from carassistant import sources

    monkeypatch.setattr(
        sources, "BUNDLE", Path(sources.__file__).parent / "stdsource"
    )  # (the tests fake their sources: this one reads the copy that came with the app)
    with db.tx() as conn:
        db.set_setting(conn, "stdsource.seen", "")
        sources.seed_bundled(conn)  # the standard source as it came with the app (no connection)
    vid = create_vehicle(client, "Connect Car")
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.access_done'")  # the guide is still going on
    page = client.get("/setup/connect", follow_redirects=False)
    assert page.status_code == 200, page.status_code
    text = page.text
    assert "Step 5 of 6" in text and "What should it connect to?" in text
    for name in ("Home Assistant", "Additive", "Coding"):
        assert name in text, name
    assert "For you if your car, a tracker or a wallbox is already in Home Assistant." in text
    assert 'name="pkg" value="plugin:home-assistant"' in text and 'name="pkg" value="integration:additive"' in text
    assert (
        'value="plugin:home-assistant" checked' not in text and 'value="integration:additive" checked' not in text
    )  # nothing is pre-chosen
    assert 'id="tabbar"' not in text  # a page of the guide: no navigation
    r = client.post(
        "/setup/connect", data={"pkg": ["integration:additive", "plugin:nonsense", "integration:home-assistant"]}, follow_redirects=False
    )
    assert r.status_code == 303 and r.headers["location"].endswith("/setup/access")
    with db.tx() as conn:
        have = {row["addon_id"] for row in conn.execute("SELECT addon_id FROM vehicle_addons WHERE vehicle_id = ?", (vid,))}
    assert (
        "additive" in have and "home-assistant" not in have
    )  # only what was chosen - and only what the guide offered (the wrong kind is refused)
    again = client.get("/setup/connect", follow_redirects=False).text
    assert 'value="integration:additive"' not in again  # what the car has is not offered again
    assert "Choose the Home Assistant entities" not in client.get("/setup/done").text
    r = client.post("/setup/connect", data={"pkg": ["plugin:home-assistant"]}, follow_redirects=False)
    assert r.status_code == 303
    assert "Choose the Home Assistant entities" in client.get("/setup/done").text  # the finish says what to do next with it
