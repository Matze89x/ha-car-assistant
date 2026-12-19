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
    places = ("Dashboard", "Trips", "Security", "Map", "Fuel", "More")  # the six places of the standard bar, in its order
    assert [page.index(f"<b>{place}</b>") for place in places] == sorted(page.index(f"<b>{place}</b>") for place in places)
    assert "Workshop" in page  # (More says where the Workshop is)
    assert page.count('class="card intro-place"') == 6
    assert (
        "Everything belongs to one car" in page
        and "only the daily update check runs by itself" in page
        and "Switch off what you do not need" in page
    )
    assert 'action="/vehicles/new"' in page and 'href="/setup/language"' in page  # on to the car, back to the language
    assert 'id="tabbar"' not in page and 'class="more-pane"' not in page  # a page of the guide: no navigation
    german = client.post("/setup/language", data={"language": "de"})
    assert german.headers["location"].endswith("/setup/welcome")
    de = client.get("/setup/welcome").text
    assert "Schritt 2 von 5" in de and "So ist Car Assistant aufgebaut" in de and "<b>Karte</b>" in de and "<b>Sicherheit</b>" in de
    client.post("/setup/language", data={"language": "en"})


def test_the_first_car_of_the_guide_asks_for_the_basics_and_points_to_the_vehicle_passport(client):
    _reset_language()
    client.post("/setup/language", data={"language": "de"})
    page = client.get("/vehicles/new").text
    assert "Schritt 3 von 5" in page and "Dein Fahrzeug" in page
    assert "Weitere Angaben - freiwillig" not in page and '<details class="card fgroup"' not in page  # no optional groups
    assert "vervollständigst du im Fahrzeugpass (Weiteres → Fahrzeugpass)" in page  # everything else: at the vehicle passport
    client.post("/setup/language", data={"language": "en"})


def test_every_step_of_the_guide_counts_of_five(client):
    _reset_language()
    client.post("/setup/language", data={"language": "en"})
    assert "Step 3 of 5" in client.get("/vehicles/new").text  # the first car (the guide's own page: the first one, no car yet)
    create_vehicle(client, "Guide Car")
    assert "Step 4 of 5" in client.get("/setup/functions").text
    assert "Step 5 of 5" in client.get("/setup/access").text


def test_the_functions_step_has_every_function_on_and_the_three_extras_off_at_the_very_bottom(client, monkeypatch):
    """Step 4: every function is on to begin with (switch off what you do not need); at the very bottom, under *Extras*, stand Home Assistant (a plugin),
    Coding and the additive (integrations) - all OFF, each with what it is for in a few words; what is turned on is installed for the first car at once."""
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
    assert 'name="on" value="tires" checked' in text and 'name="group" value="service" checked' in text  # every function is on ...
    assert (
        'name="group" value="papers" checked' in text and 'value="manual"' not in text
    )  # ... the Documents (the manual with them) are ONE row
    extras = text[text.index(">Extras<") :]
    assert text.index('value="tires"') < text.index(">Extras<")  # the extras stand at the very bottom, under the functions
    for name in ("Home Assistant", "Coding", "Additive"):
        assert name in extras, name
    assert "Home Assistant" in extras and "simply" in extras  # what it does, in a few words: entities come in simply
    assert "For you if your car is already in Home Assistant." in extras
    assert (
        "Plans which refuel gets which additive" in extras and "For you if you put additive in your tank." in extras
    )  # the additive says what it is for
    for pkg in ("plugin:home-assistant", "integration:coding", "integration:additive"):
        assert f'name="pkg" value="{pkg}"' in extras, pkg
        assert f'value="{pkg}" checked' not in extras, pkg  # all OFF
    assert "Additive" not in text[: text.index(">Extras<")]  # (not among the functions: it is an extra)
    assert 'id="tabbar"' not in text  # a page of the guide: no navigation
    r = client.post(
        "/setup/functions",
        data={
            "on": ["service", "fuel"],
            "pkg": ["integration:coding", "plugin:nonsense", "integration:home-assistant", "integration:additive"],
        },
        follow_redirects=False,
    )
    assert r.status_code == 303 and r.headers["location"].endswith("/setup/access")
    with db.tx() as conn:
        have = {row["addon_id"] for row in conn.execute("SELECT addon_id FROM vehicle_addons WHERE vehicle_id = ?", (vid,))}
    assert {
        "coding",
        "additive",
    } <= have and "home-assistant" not in have  # only what was turned on - and only what the guide offered (the wrong kind is refused)
    again = client.get("/setup/functions").text
    assert (
        'value="integration:coding"' not in again and 'value="integration:additive"' not in again
    )  # what the car has is not offered again
    assert "Choose the Home Assistant entities" not in client.get("/setup/done").text
    r = client.post("/setup/functions", data={"on": ["service"], "pkg": ["plugin:home-assistant"]}, follow_redirects=False)
    assert r.status_code == 303
    assert "Choose the Home Assistant entities" in client.get("/setup/done").text  # the finish says what to do next with it
    assert "/setup/connect" not in client.get("/setup/access").text  # (the extra step is gone: the access step goes back to the functions)


def test_every_link_of_the_finish_page_leads_somewhere(client, monkeypatch):
    """The owner pressed the first first step - *Choose the Home Assistant entities* - and got "not found": the link pointed at an address that does not exist.
    The finish page is the last thing of the guide, so EVERY link on it is followed here (the Home Assistant plugin is installed first: its link only shows then)."""
    import re
    from pathlib import Path

    from carassistant import sources

    monkeypatch.setattr(sources, "BUNDLE", Path(sources.__file__).parent / "stdsource")
    with db.tx() as conn:
        db.set_setting(conn, "stdsource.seen", "")
        sources.seed_bundled(conn)
    create_vehicle(client, "Finish Car")
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.access_done'")
    assert (
        client.post("/setup/functions", data={"on": ["fuel"], "group": ["service", "papers"], "pkg": ["plugin:home-assistant"]}).status_code
        == 303
    )
    page = client.get("/setup/done").text
    links = re.findall(r'<a class="card" href="([^"]+)"', page)
    assert len(links) == 5, links  # Home Assistant, odometer, fuel, service, connect
    assert any(
        link.endswith("/settings") and ("/integrations/" in link or "/plugins/" in link) for link in links
    )  # the page of the plugin where its entities are chosen
    for link in links:
        target = link.split("#")[0]
        assert client.get(target).status_code == 200, link


def test_what_is_switched_on_is_read_fresh_from_the_source_and_nothing_is_asked_when_nothing_is_switched_on(client, monkeypatch):
    """The step says an extra "is fetched fresh from the public source on the internet" once it is switched on - and "until then nothing is loaded". So it is: with
    nothing switched on the internet is not asked at all; with an extra switched on the source is read (its list and the package), and the package comes over the
    connection, not from the copy that came with the app."""
    from pathlib import Path
    from urllib.parse import unquote

    from carassistant import sources

    bundle = Path(sources.__file__).parent / "stdsource"
    monkeypatch.setattr(sources, "BUNDLE", bundle)
    with db.tx() as conn:
        db.set_setting(conn, "stdsource.seen", "")
        sources.seed_bundled(conn)
    asked: list[str] = []

    def internet(url, headers, check_host, limit=sources.MAX_FILE):  # (the public repository, played by the copy of the app)
        asked.append(url)
        file = bundle / unquote(url.split("/HEAD/", 1)[1])
        if not file.is_file():
            raise sources.SourceError("err.src_missing")
        data = sources.Body(file.read_bytes())
        data.etag = '"fresh"'
        return data

    monkeypatch.setattr(sources, "_http", internet)
    create_vehicle(client, "Fresh Car")
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.access_done'")
    assert client.post("/setup/functions", data={"on": ["fuel"], "group": ["service", "papers"]}).status_code == 303
    assert asked == []  # nothing switched on: nothing leaves the app
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.access_done'")
    r = client.post("/setup/functions", data={"on": ["fuel"], "group": ["service", "papers"], "pkg": ["integration:coding"]})
    assert r.status_code == 303
    assert asked and all(url.startswith("https://raw.githubusercontent.com/Matze89x/ha-car-assistant-sources/HEAD/") for url in asked), (
        asked
    )
    assert any(url.endswith("/integrations/coding/plugin.json") for url in asked)  # the package itself came over the connection
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM vehicle_addons WHERE addon_id = 'coding'").fetchone()[0] == 1


def test_the_guide_goes_on_without_a_connection_with_the_copy_that_came_with_the_app(client, monkeypatch):
    """No internet: the source cannot be asked, the extra is installed from the copy of the app - the guide never stops for want of a connection."""
    from pathlib import Path

    from carassistant import sources

    monkeypatch.setattr(sources, "BUNDLE", Path(sources.__file__).parent / "stdsource")
    with db.tx() as conn:
        db.set_setting(conn, "stdsource.seen", "")
        sources.seed_bundled(conn)

    def down(url, headers, check_host, limit=sources.MAX_FILE):
        raise sources.SourceError("err.src_net")

    monkeypatch.setattr(sources, "_http", down)
    create_vehicle(client, "Offline Car")
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.access_done'")
    r = client.post(
        "/setup/functions", data={"on": ["fuel"], "group": ["service", "papers"], "pkg": ["integration:coding", "integration:additive"]}
    )
    assert r.status_code == 303 and r.headers["location"].endswith("/setup/access")  # (no error: it went on)
    with db.tx() as conn:
        have = {row["addon_id"] for row in conn.execute("SELECT addon_id FROM vehicle_addons")}
    assert {"coding", "additive"} <= have


def test_the_extras_say_the_same_amount_and_the_explanation_is_short_in_both_languages():
    """The owner: not too long, an equal amount of text for each (also in English)."""
    from carassistant import i18n

    for lang in ("en", "de"):
        t = i18n.translator(lang)
        what = [t(key) for key in ("conn.ha_t", "conn.cod_t", "conn.add_t")]
        whom = [t(key) for key in ("conn.ha_for", "conn.cod_for", "conn.add_for")]
        assert max(map(len, what)) - min(map(len, what)) <= 0.25 * max(map(len, what)), (lang, what)
        assert max(map(len, whom)) - min(map(len, whom)) <= 0.25 * max(map(len, whom)), (lang, whom)
        assert max(map(len, what)) <= 100 and len(t("setup.extras_intro")) <= 190, (
            lang
        )  # (it says what the extras are and that they come fresh from the internet - and nothing more)


def test_the_additive_is_offered_in_german_under_its_own_name_and_not_to_an_electric_car(client, monkeypatch):
    """The additive is an extra of the introduction like the other two: its German name (Additivzusatz) and its explanation stand there; an electric car has no tank,
    so the guide does not offer it - the other two stay."""
    from pathlib import Path

    from carassistant import sources

    monkeypatch.setattr(sources, "BUNDLE", Path(sources.__file__).parent / "stdsource")
    with db.tx() as conn:
        db.set_setting(conn, "stdsource.seen", "")
        sources.seed_bundled(conn)
    create_vehicle(client, "Tank Car")
    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.access_done'")
    client.post("/setup/language", data={"language": "de"})
    de = client.get("/setup/functions").text
    extras = de[de.index(">Extras<") :]
    assert (
        "Additivzusatz" in extras
        and "Plant, welche Tankung welches Additiv bekommt" in extras
        and "Für dich, wenn du Additiv in den Tank gibst." in extras
    )
    assert 'value="integration:additive"' in extras and 'value="integration:additive" checked' not in extras
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET fuel_type = 'electric', energy_mode = 'charge'")
    electric = client.get("/setup/functions").text
    assert 'value="integration:additive"' not in electric  # no tank, no additive
    assert 'value="plugin:home-assistant"' in electric and 'value="integration:coding"' in electric
    client.post("/setup/language", data={"language": "en"})
