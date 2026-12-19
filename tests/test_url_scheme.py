"""One address scheme: /v/<car>/plugins/<id>/... for a plugin, /v/<car>/integrations/<id>/... for an integration, /v/<car>/<list> for the lists of entries and
/v/<car>/pages/<package>/<page> for the pages of a package. Every OLDER address (the wrong word for the kind, /e/..., /m/...) keeps working: it is sent on (307, so a form
and its query stay as they were) to the one right address. The car may be named by its short name or by its number."""

import json

import pytest
from tests.test_addons import MANIFEST
from tests.test_web import create_vehicle, slug

from carassistant import addons, addonurl, db


@pytest.fixture
def both(client):
    client.follow_legacy = False  # these tests look at the redirect itself
    client.keep_package_names = True  # ... and at the addresses as the pages write them
    vid = create_vehicle(client)
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        plug = addons.add(conn, vid, addons.parse_package(json.dumps({**MANIFEST, "id": "url-plug"}).encode()), source, "0" * 64)
        inte = addons.add(
            conn, vid, addons.parse_package(json.dumps({**MANIFEST, "id": "url-int", "kind": "integration"}).encode()), source, "0" * 64
        )
    return vid, plug, inte


def test_the_helper_names_the_word_by_the_kind():
    assert addonurl.word("plugin") == "plugins" and addonurl.word("integration") == "integrations"
    assert addonurl.path("plugin", "car", 4, "/settings") == "/v/car/plugins/4/settings"
    assert addonurl.path("integration", 3, 9) == "/v/3/integrations/9"
    assert addonurl.list_path("plugin", "car") == "/v/car/plugins"


def test_the_package_id_opens_and_the_number_or_the_wrong_word_is_sent_on(client, both):
    vid, plug, inte = both
    car = slug(vid)
    assert client.get(f"/v/{car}/plugins/url-plug/settings").status_code == 200
    assert client.get(f"/v/{car}/integrations/url-int/settings").status_code == 200
    number = client.get(f"/v/{car}/plugins/{plug}/settings?tab=files")  # the number of the package: the older address
    assert number.status_code == 307 and number.headers["location"] == f"/v/{car}/plugins/url-plug/settings?tab=files"
    old = client.get(f"/v/{car}/integrations/{plug}/settings?tab=files")  # a plugin asked for under the old word AND the number
    assert old.status_code == 307 and old.headers["location"] == f"/v/{car}/plugins/url-plug/settings?tab=files"
    wrong = client.get(f"/v/{car}/integrations/url-plug/info")  # ... or under the old word with its id
    assert wrong.status_code == 307 and wrong.headers["location"] == f"/v/{car}/plugins/url-plug/info"
    other = client.get(f"/v/{car}/plugins/{inte}/info")
    assert other.status_code == 307 and other.headers["location"] == f"/v/{car}/integrations/url-int/info"


def test_the_car_by_number_works_too_and_a_form_survives_the_redirect(client, both):
    vid, plug, _ = both
    assert client.get(f"/v/{vid}/plugins/url-plug/settings").status_code == 200
    old = client.post(f"/v/{vid}/integrations/{plug}/settings", data={"x": "1"})
    assert old.status_code == 307 and old.headers["location"] == f"/v/{vid}/plugins/url-plug/settings"  # 307 keeps the method and the form


def test_no_page_of_a_package_shows_its_number_or_the_wrong_word(client, both):
    vid, plug, inte = both
    car = slug(vid)
    for kind_word, name, pk in (("plugins", "url-plug", plug), ("integrations", "url-int", inte)):
        wrong = "integrations" if kind_word == "plugins" else "plugins"
        for tail in ("settings", "info", "info?tab=logs"):
            r = client.get(f"/v/{car}/{kind_word}/{name}/{tail}")
            assert r.status_code == 200, (kind_word, tail)
            assert f"/{wrong}/{pk}/" not in r.text and f"/{wrong}/{name}/" not in r.text, (kind_word, tail)
            assert f"/{kind_word}/{pk}/" not in r.text and f'/{kind_word}/{pk}"' not in r.text, (kind_word, tail)  # the id, not the number
            assert f"/{kind_word}/{name}/" in r.text, (kind_word, tail)
    listing = client.get(f"/v/{car}/plugins").text
    assert "/plugins/url-plug/" in listing and f"/plugins/{plug}/" not in listing


def test_a_name_that_is_not_an_id_of_this_car_is_not_found_and_reserved_words_are_refused(client, both):
    vid, _, _ = both
    assert client.get(f"/v/{slug(vid)}/plugins/nothing-here/settings").status_code == 404
    assert client.get(f"/v/{slug(vid)}/plugins/add").status_code == 200  # the page of its own
    bare = client.get(f"/v/{slug(vid)}/plugins/url-plug")  # the package alone: its info page
    assert bare.status_code == 307 and bare.headers["location"] == f"/v/{slug(vid)}/plugins/url-plug/info"
    for word in addonurl.RESERVED:
        with pytest.raises(addons.AddonError):
            addons.parse_package(json.dumps({**MANIFEST, "id": word}).encode())
    assert addonurl.usable("home-assistant") and not addonurl.usable("12") and not addonurl.usable("add")


def test_a_package_that_is_not_there_stays_a_plain_not_found(client, both):
    vid, _, _ = both
    assert client.get(f"/v/{slug(vid)}/plugins/99999/settings").status_code in (404, 303)


def test_the_first_short_names_lead_to_the_new_ones(client, both):
    vid, _, _ = both
    car = slug(vid)
    assert client.get(f"/v/{car}/e/fuel?kind=second").headers["location"] == f"/v/{car}/fuel?kind=second"
    assert client.get(f"/v/{car}/m/some-package/page").headers["location"] == f"/v/{car}/pages/some-package/page"
    assert client.get(f"/v/{car}/records/trips?tab=analysis").headers["location"] == f"/v/{car}/trips?tab=analysis"
    assert client.get(f"/v/{car}/fuel").status_code in (200, 303)
    assert client.get(f"/v/{car}/trips").status_code in (200, 303)


def test_the_web_app_of_a_car_keeps_its_start_address(client, both):
    vid, _, _ = both
    manifest = client.get(f"/v/{slug(vid)}/manifest.webmanifest").json()
    assert manifest["start_url"].endswith(f"/app/{slug(vid)}") and "/v/" not in manifest["scope"]


def test_the_pages_with_a_clearer_name_keep_their_old_address(client, both):
    vid, _, _ = both
    car = slug(vid)
    for old, new in (("tasks", "maintenance"), ("report", "costs"), ("edit", "vehicle")):
        r = client.get(f"/v/{car}/{old}?tab=x")
        assert r.status_code == 307 and r.headers["location"] == f"/v/{car}/{new}?tab=x", old
        assert client.get(f"/v/{car}/{new}").status_code in (200, 303), new
    assert client.get(f"/v/{car}/e/tasks").headers["location"] == f"/v/{car}/maintenance"  # the very first form
    assert client.get(f"/v/{car}/records/tasks").headers["location"] == f"/v/{car}/maintenance"
    again = client.post(f"/v/{vid}/tasks/5/done")
    assert again.status_code == 307 and again.headers["location"] == f"/v/{vid}/maintenance/5/done"  # a form of the old page still arrives
    assert client.get(f"/v/{car}/tasks-nothing").status_code == 404  # only the name itself is moved


def test_a_list_name_in_the_address_is_the_one_the_page_shows(client, both):
    vid, _, _ = both
    from carassistant import entities

    assert entities.url_name("tasks") == "maintenance" and entities.key_of_url("maintenance") == "tasks"
    assert entities.url_name("fuel") == "fuel" and entities.key_of_url("fuel") == "fuel"
    car = slug(vid)
    html = client.get(f"/v/{car}/maintenance").text
    assert f'action="/v/{car}/maintenance"' in html and "/tasks" not in html.replace("/tasks-", "")


def test_what_a_service_answers_on_its_own_route_is_handed_on_untouched(client, both):
    """The car's /mbb/... (the route of a package's service) is never rewritten: the bytes of the service arrive as they were."""
    import asyncio

    from carassistant import pluginsvc, web

    vid, plug, _ = both
    body = json.dumps({"link": f"/v/{vid}/plugins/{plug}/logs"}).encode()

    async def service(scope, receive, send):
        await send({"type": "http.response.start", "status": 200, "headers": [(b"content-type", b"application/json")]})
        await send({"type": "http.response.body", "body": body})

    async def call(path):
        sent = []

        async def out(m):
            sent.append(m)

        await web.PackageNames(service)({"type": "http", "path": path, "headers": []}, None, out)
        return b"".join(m.get("body", b"") for m in sent)

    with pluginsvc._lock:
        pluginsvc._routes["/mbb-test/"] = {"port": 1, "public": False, "pk": plug, "token_header": ""}
    try:
        assert asyncio.run(call("/mbb-test/jar/mode")) == body  # a service route: untouched
    finally:
        with pluginsvc._lock:
            pluginsvc._routes.pop("/mbb-test/", None)
    assert b"url-plug" in asyncio.run(call("/somewhere/else"))  # a page of the app: the number becomes the package id
