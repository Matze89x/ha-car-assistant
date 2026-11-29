"""The introduction (first-start guide): five steps - language and design, the overview of the six places, the first car, what to use, who may open it - and a finish
with the first steps. Written in both languages; no navigation on any of its pages."""

from tests.test_web import create_vehicle, slug

from carassistant import db, modules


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


def test_every_step_of_the_guide_counts_of_five(client):
    _reset_language()
    client.post("/setup/language", data={"language": "en"})
    assert "Step 3 of 5" in client.get("/vehicles/new").text  # the first car (the guide's own page: the first one, no car yet)
    create_vehicle(client, "Guide Car")
    assert "Step 4 of 5" in client.get("/setup/functions").text
    assert "Step 5 of 5" in client.get("/setup/access").text


def test_the_finish_offers_the_first_steps_that_fit_the_car_and_leads_on(client):
    vid = create_vehicle(client, "Guide Car")
    car = f"/v/{slug(vid)}"
    page = client.get(f"/setup/done?next={car}").text
    assert "All set" in page and "Guide Car" in page and 'id="tabbar"' not in page
    assert (
        f'href="{car}"' in page
        and f'href="{car}/e/fuel#fuel-add"' in page
        and f'href="{car}/e/service"' in page
        and f'href="{car}/plugins"' in page
    )
    assert (
        "Enter the odometer reading" in page
        and "Add your first fill-up" in page
        and "Note your last service" in page
        and "Connect the car" in page
    )
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "fuel", False)
        modules.set_group_vehicle_enabled(conn, vid, "service", False)
    fewer = client.get(f"/setup/done?next={car}").text
    assert (
        "Add your first fill-up" not in fewer and "Note your last service" not in fewer and "Enter the odometer reading" in fewer
    )  # only what is on for the car
    assert 'href="/"' in client.get("/setup/done?next=https://example.com/away").text  # only a path of this app is followed
