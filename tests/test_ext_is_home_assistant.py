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
