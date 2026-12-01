"""A web-app link is ``<address>/app/<car>``. When the saved address is the one Home Assistant itself is opened by, Home Assistant answers it ("App daisy-ii does not
exist"), not this app: the settings say so (the host comes in the header ``X-Forwarded-Host`` that the Home Assistant panel adds)."""

from tests.test_web import create_vehicle

from carassistant import db

HA = {"X-Forwarded-Host": "ha.example.com"}


def _set(address):
    with db.tx() as conn:
        db.set_setting(conn, "ext.url", address)
    from carassistant import config

    config.forget_external()


def test_the_address_of_home_assistant_itself_is_warned_about_on_both_pages(client):
    create_vehicle(client, name="Daisy II")
    _set("https://ha.example.com")
    for path in ("/settings/system", "/settings/user"):
        page = client.get(path, headers=HA).text
        assert "address of Home Assistant itself" in page, path


def test_another_address_or_no_host_header_is_not_warned_about(client):
    create_vehicle(client, name="Daisy II")
    _set("https://ha.example.com")
    for headers in ({"X-Forwarded-Host": "car.example.com"}, {"X-Forwarded-Host": "ha.example.com:8123"}, {}):
        expected = headers.get("X-Forwarded-Host", "").startswith("ha.example.com")
        for path in ("/settings/system", "/settings/user"):
            assert ("address of Home Assistant itself" in client.get(path, headers=headers).text) == expected, (headers, path)
    _set("https://car.example.com")  # the app's own address: fine
    assert "address of Home Assistant itself" not in client.get("/settings/system", headers=HA).text


def test_a_person_who_uses_the_app_only_through_home_assistant_gets_the_address_of_the_panel_and_the_way_to_an_own_link(
    client, monkeypatch
):
    """No address of their own: the web app card gives the Home Assistant panel (host of the browser + slug of the app) to copy, and says what an own link needs."""
    from carassistant import ha

    create_vehicle(client, name="Daisy II")
    monkeypatch.setattr(ha, "self_slug", lambda: "5a1e1434_carassistant")
    page = client.get("/settings/user", headers={"X-Forwarded-Host": "ha.example.com", "X-Forwarded-Proto": "https"}).text
    assert (
        'value="https://ha.example.com/5a1e1434_carassistant"' in page
        and "Through Home Assistant" in page
        and "Own link for each car" in page
    )
    local = client.get("/settings/user", headers={"X-Forwarded-Host": "homeassistant.local:8123"}).text
    assert 'value="http://homeassistant.local:8123/5a1e1434_carassistant"' in local  # (the address the person used, as it was)
    monkeypatch.setattr(ha, "self_slug", lambda: None)  # the Supervisor does not say: no address to show, the words stay
    unknown = client.get("/settings/user", headers={"X-Forwarded-Host": "ha.example.com"}).text
    assert (
        "5a1e1434" not in unknown and "Through Home Assistant" not in unknown and "Own link for each car" in unknown
    )  # (the block of the panel needs its address)
    assert (
        "evil" not in client.get("/settings/user", headers={"X-Forwarded-Host": "ha.example.com/evil<script>"}).text
    )  # a host header is checked


def test_the_web_app_card_and_the_outside_address_link_to_the_page_of_the_docs_in_the_language_of_the_app(client, monkeypatch):
    from carassistant import config

    create_vehicle(client, name="Daisy II")
    for path in ("/settings/user", "/settings/system"):
        assert "https://matze89x.github.io/ha-car-assistant/web-app.html" in client.get(path).text, path
    monkeypatch.setattr(config, "language", lambda: "de")
    for path in ("/settings/user", "/settings/system"):
        assert "https://matze89x.github.io/ha-car-assistant/de/web-app.html" in client.get(path).text, path


def test_the_address_of_home_assistant_itself_cannot_be_saved_as_the_own_address_of_the_app(client):
    from carassistant import config

    create_vehicle(client, name="Daisy II")
    assert (
        client.post(
            "/account/create", data={"username": "admin", "password": "Correct-Horse-1", "password2": "Correct-Horse-1"}
        ).status_code
        == 303
    )
    ha = {"X-Forwarded-Host": "ha.example.com"}
    refused = client.post("/settings/external-url", data={"host": "ha.example.com"}, headers=ha, follow_redirects=False)
    assert "m=err.ext_is_ha" in refused.headers["location"] and config.external_url() == ""  # nothing was saved
    saved = client.post("/settings/external-url", data={"host": "car.example.com"}, headers=ha, follow_redirects=False)
    assert (
        "m=saved" in saved.headers["location"] and config.external_url() == "https://car.example.com"
    )  # an address of the app itself is fine
    client.post("/settings/external-url", data={"host": ""}, headers=ha)  # (removed again)
    nohdr = client.post(
        "/settings/external-url", data={"host": "ha.example.com"}, follow_redirects=False
    )  # no host header: nothing to compare with
    assert "m=saved" in nohdr.headers["location"]
