"""A web-app link is ``<address>/app/<car>``. When the saved address is the one Home Assistant itself is opened by, Home Assistant answers it ("App daisy-ii does not
exist"), not this app. People saved it that way before the app refused it - so the app takes such an address out by itself, the moment a page is opened through the
Home Assistant panel (the host and the port come in the headers ``X-Forwarded-Host`` / ``X-Forwarded-Proto`` that the panel adds), and says so once on the System tab.

What counts is the address in full - host AND port: the app's own address on another port of the same host is a different place and stays."""

import pytest
from fastapi.testclient import TestClient
from tests.test_web import create_vehicle

from carassistant import config, db

PW = "correct horse battery"


def _set(address, removed=None):
    with db.tx() as conn:
        db.set_setting(conn, "ext.url", address)
        db.set_setting(conn, "ext.removed_ha", removed)
    config.forget_external()


def _saved():
    with db.tx() as conn:
        return db.get_setting(conn, "ext.url", None), db.get_setting(conn, "ext.removed_ha", None)


INGRESS = "/api/hassio_ingress/abc123_token-x"


def _panel(host, proto="https", path=INGRESS):
    """What the Home Assistant panel adds to every page it passes on: the host and the scheme the browser used, and its own ingress path."""
    return {"X-Forwarded-Host": host, "X-Forwarded-Proto": proto, "X-Ingress-Path": path} if host else {}


# (what was saved, the host the browser used for Home Assistant, the scheme it used) -> is it Home Assistant's own address?
MATRIX = [
    ("https://ha.example.com", "ha.example.com", "https", True),  # the case of the forum: the address of the panel itself
    ("https://HA.Example.COM", "ha.example.com", "https", True),  # (upper and lower case are one name)
    ("https://ha.example.com", "HA.EXAMPLE.COM", "https", True),
    ("https://ha.example.com:443", "ha.example.com", "https", True),  # (443 written or not: the same place)
    ("https://ha.example.com", "ha.example.com:443", "https", True),
    ("https://ha.example.com", "ha.example.com.", "https", True),  # (a dot behind the name)
    ("https://ha.example.com:8123", "ha.example.com:8123", "https", True),  # Home Assistant by its own port
    ("https://ha.example.com:8123", "ha.example.com:8123", "http", True),  # (the same port is the same place, whatever the scheme)
    ("https://[fd00::1]:8123", "[fd00::1]:8123", "https", True),  # an address of the form [IPv6]:port
    ("https://ha.example.com", "ha.example.com", "https, http", True),  # (a chain of proxies: the first one counts)
    ("https://ha.example.com:8321", "ha.example.com", "https", False),  # the app's OWN address: the same host, another port - fine
    (
        "https://ha.example.com",
        "ha.example.com:8123",
        "https",
        False,
    ),  # Home Assistant at :8123, something else at 443: not known to be the same
    ("https://ha.example.com:8321", "ha.example.com:8123", "https", False),
    ("https://car.example.com", "ha.example.com", "https", False),  # an own name for the app
    ("https://ha.example.com", "ha.example.com", "http", False),  # (opened as http: port 80 - the address says 443)
    ("https://ha.example.com", "other.example.com", "https", False),
    ("https://ha.example.com", "", "", False),  # no header: nothing to compare with
    (
        "https://ha.example.com",
        "ha.example.com:notaport",
        "https",
        False,
    ),  # a made-up header is no reason to remove anything - and no error
    ("https://ha.example.com", "ha.example.com:99999", "https", False),
    ("https://ha.example.com", "ha.example.com/evil<script>", "https", False),
    ("https://ha.example.com", "[::1", "https", False),
    ("https://ha.example.com", " ", "https", False),
]


@pytest.mark.parametrize(("saved", "host", "proto", "is_ha"), MATRIX)
def test_a_saved_address_of_home_assistant_itself_is_taken_out_when_a_page_is_opened_through_the_panel(client, saved, host, proto, is_ha):
    create_vehicle(client, name="Daisy II")
    _set(saved)
    page = client.get("/settings/user", headers=_panel(host, proto))
    assert page.status_code == 200
    address, note = _saved()
    if is_ha:
        assert address is None and config.external_url() == "", "the address of Home Assistant was not taken out"
        assert note.lower() == saved.removeprefix("https://").lower(), note  # (the host is kept for the note on the System tab)
    else:
        assert address == saved and config.external_url() == saved and note is None, "an address that is not Home Assistant's was touched"


def test_the_removal_is_told_once_on_the_system_tab_and_the_field_is_empty(client):
    create_vehicle(client, name="Daisy II")
    client.post("/account/create", data={"username": "admin", "password": PW, "password2": PW})
    _set("https://ha.example.com")
    system = client.get("/settings/system", headers=_panel("ha.example.com"))
    page = system.text
    assert "was the address of Home Assistant itself" in page and "(ha.example.com)" in page  # the note names the address that went
    assert "/settings/external-url/ack" in page and "Got it" in page
    assert 'name="host"' in page and 'value=""' in page.split('name="host"')[1].split(">")[0]  # the field of the address is empty now
    again = client.get("/settings/system", headers=_panel("ha.example.com")).text  # the note stays until the person has read it
    assert "was the address of Home Assistant itself" in again
    done = client.post("/settings/external-url/ack", follow_redirects=False)
    assert done.status_code == 303 and _saved() == (None, None)
    assert "was the address of Home Assistant itself" not in client.get("/settings/system", headers=_panel("ha.example.com")).text


def test_the_web_app_card_asks_for_an_own_link_and_offers_no_panel_address(client, monkeypatch):
    from carassistant import ha

    create_vehicle(client, name="Daisy II")
    monkeypatch.setattr(ha, "self_slug", lambda: "5a1e1434_carassistant")
    _set("https://ha.example.com")
    page = client.get("/settings/user", headers=_panel("ha.example.com")).text
    assert "https://ha.example.com/app/" not in page  # the link that led to "App ... does not exist" is gone
    assert (
        "5a1e1434_carassistant" not in page and "Through Home Assistant" not in page
    )  # the panel address on a home screen opens Home Assistant, not the app: not offered
    assert "Own link for each car" in page


def test_saving_an_address_or_an_empty_one_ends_the_note(client):
    create_vehicle(client, name="Daisy II")
    client.post("/account/create", data={"username": "admin", "password": PW, "password2": PW})
    for new, expect in (("car.example.com", "https://car.example.com"), ("", None)):
        _set("https://ha.example.com")
        client.get("/settings/system", headers=_panel("ha.example.com"))
        assert _saved()[1] == "ha.example.com"
        saved = client.post("/settings/external-url", data={"host": new}, headers=_panel("ha.example.com"), follow_redirects=False)
        assert "m=saved" in saved.headers["location"]
        assert _saved() == (expect, None)
        assert "was the address of Home Assistant itself" not in client.get("/settings/system", headers=_panel("ha.example.com")).text


def test_an_own_address_saved_afterwards_stays_and_a_second_visit_changes_nothing(client):
    create_vehicle(client, name="Daisy II")
    client.post("/account/create", data={"username": "admin", "password": PW, "password2": PW})
    _set("https://ha.example.com")
    client.get("/settings/system", headers=_panel("ha.example.com"))
    client.post("/settings/external-url", data={"host": "car.example.com"}, headers=_panel("ha.example.com"))
    for _ in range(3):
        client.get("/settings/user", headers=_panel("ha.example.com"))
        client.get("/", headers=_panel("ha.example.com"))
    assert _saved() == ("https://car.example.com", None) and config.external_url() == "https://car.example.com"


def test_the_address_of_home_assistant_itself_cannot_be_saved_as_the_own_address_of_the_app(client):
    create_vehicle(client, name="Daisy II")
    client.post("/account/create", data={"username": "admin", "password": PW, "password2": PW})
    ha = _panel("ha.example.com")
    for refused in ("ha.example.com", "HA.example.com", "ha.example.com:443", "https://ha.example.com/"):
        answer = client.post("/settings/external-url", data={"host": refused}, headers=ha, follow_redirects=False)
        assert "m=err.ext_is_ha" in answer.headers["location"] and config.external_url() == "", refused  # nothing was saved
    own_port = client.post("/settings/external-url", data={"host": "ha.example.com:8321"}, headers=ha, follow_redirects=False)
    assert (
        "m=saved" in own_port.headers["location"] and config.external_url() == "https://ha.example.com:8321"
    )  # the app's own port of the host: fine
    assert _saved()[1] is None
    again = client.get("/settings/user", headers=ha)  # ... and it is not taken out again
    assert again.status_code == 200 and config.external_url() == "https://ha.example.com:8321"
    other = client.post("/settings/external-url", data={"host": "car.example.com"}, headers=ha, follow_redirects=False)
    assert "m=saved" in other.headers["location"] and config.external_url() == "https://car.example.com"
    client.post("/settings/external-url", data={"host": ""}, headers=ha)  # (removed again)
    nohdr = client.post(
        "/settings/external-url", data={"host": "ha.example.com"}, follow_redirects=False
    )  # no host header: nothing to compare with
    assert "m=saved" in nohdr.headers["location"]


def test_only_a_page_takes_the_address_out_not_a_file_an_icon_or_an_action(client):
    create_vehicle(client, name="Daisy II")
    _set("https://ha.example.com")
    ha = _panel("ha.example.com")
    for path in ("/static/app.css", "/icon/48.png", "/healthz"):
        client.get(path, headers=ha)
        assert _saved()[0] == "https://ha.example.com", path
    client.post("/settings/map", data={"tiles": "0"}, headers=ha)  # an action does not clean (the page it leads to does)
    assert _saved()[0] == "https://ha.example.com"
    client.get("/", headers=ha)
    assert _saved()[0] is None


@pytest.fixture()
def direct(env, monkeypatch):
    """As on a real system: the Home Assistant panel (172.30.32.2) is inside, everybody else comes from outside."""
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)


def _from(host, **kw):
    from carassistant import web

    return TestClient(web.app, client=(host, 5000), follow_redirects=False, **kw)


def test_a_visitor_from_outside_cannot_make_the_app_forget_its_address_with_a_made_up_host_header(direct):
    panel = _from("172.30.32.2")
    panel.post("/account/create", data={"username": "admin", "password": PW, "password2": PW})
    _set("https://car.example.com")
    outside = _from("203.0.113.7", base_url="https://car.example.com", headers={"Origin": "https://car.example.com"})
    assert (
        outside.post("/login", data={"username": "admin", "password": PW, "next": "/"}).status_code == 303
    )  # a signed-in person, from outside ...
    for host in ("car.example.com", "car.example.com:443"):  # ... who sends the header of the saved address
        page = outside.get("/settings/system", headers=_panel(host))
        assert page.status_code == 200
        assert _saved() == ("https://car.example.com", None), "a header from outside changed the saved address"
    unsigned = _from("203.0.113.7").get("/", headers=_panel("car.example.com"))  # and one who is not even signed in
    assert unsigned.status_code in (303, 403) and _saved()[0] == "https://car.example.com"
    from carassistant import web

    request = type("R", (), {"headers": _panel("car.example.com"), "state": type("S", (), {"external": True})()})()
    assert (
        web.ingress_origin(request) is None
        and web.is_home_assistant_address("https://car.example.com", web.ingress_origin(request)) is False
    )  # the panel alone can say it


def test_through_the_panel_the_cleaning_works_on_a_real_system_too(direct):
    panel = _from("172.30.32.2")
    panel.post("/account/create", data={"username": "admin", "password": PW, "password2": PW})
    create_vehicle(panel, name="Daisy II")
    _set("https://ha.example.com")
    assert panel.get("/settings/user", headers=_panel("ha.example.com")).status_code == 200
    assert _saved() == (None, "ha.example.com")
    assert "was the address of Home Assistant itself" in panel.get("/settings/system", headers=_panel("ha.example.com")).text


def test_what_depended_on_the_address_says_it_is_not_set_after_the_removal(client):
    """The calendar address, the web app link and the notifications asked for the saved address - with Home Assistant's own they led to Home Assistant; now they ask
    for an own address, honestly."""
    create_vehicle(client, name="Daisy II")
    client.post("/account/create", data={"username": "admin", "password": PW, "password2": PW})
    client.post("/settings/calendar-feed", data={"enabled": "1"})
    _set("https://ha.example.com")
    before = client.get("/settings/system").text  # (no panel header: nothing is taken out yet)
    assert "ha.example.com/calendar/" in before
    after = client.get("/settings/system", headers=_panel("ha.example.com")).text
    assert "ha.example.com/calendar/" not in after and "ha.example.com/app/" not in after
    assert config.external_url() == ""


def test_the_head_of_every_page_stays_fast_the_check_reads_no_database_for_an_unset_address(client, monkeypatch):
    """The check runs on every page: with no saved address it must not write (and it must not fail on an odd header)."""
    create_vehicle(client, name="Daisy II")
    _set(None)
    writes = []
    real = db.set_setting
    monkeypatch.setattr(db, "set_setting", lambda *a, **k: writes.append(a[1]) or real(*a, **k))
    for host in ("ha.example.com", "", "[::1", "ha.example.com:99999"):
        assert client.get("/settings/user", headers=_panel(host)).status_code == 200
    assert not writes


def test_a_header_without_the_ingress_path_removes_nothing(client):
    """A proxy on the inside that only sends the host of the address it serves (the saved one) is no Home Assistant panel: the path that only the panel adds is missing."""
    create_vehicle(client, name="Daisy II")
    _set("https://car.example.com")
    client.get("/settings/user", headers={"X-Forwarded-Host": "car.example.com", "X-Forwarded-Proto": "https"})
    client.get(
        "/settings/user", headers={"X-Forwarded-Host": "car.example.com", "X-Forwarded-Proto": "https", "X-Ingress-Path": "/somewhere/else"}
    )
    client.get(
        "/settings/user",
        headers={"X-Forwarded-Host": "car.example.com", "X-Forwarded-Proto": "https", "X-Ingress-Path": "/api/hassio_ingress/"},
    )
    assert _saved() == ("https://car.example.com", None)
    client.get(
        "/settings/user", headers=_panel("car.example.com")
    )  # (and with it, the same host IS the address of the panel: that is what the rule says)
    assert _saved()[0] is None


# (a saved address, is it an address of Home Assistant Cloud - Nabu Casa's remote access serves Home Assistant itself, never the port of an app)
NABU = [
    ("https://abcd1234-ef56-7890.ui.nabu.casa", True),
    ("https://ABCD1234.UI.NABU.CASA", True),
    ("https://nabu.casa", True),
    ("https://hooks.nabu.casa", True),
    ("https://abcd1234.ui.nabu.casa:8321", True),
    ("https://nabu.casa.example.com", False),  # a name that only CONTAINS it
    ("https://notnabu.casa", False),  # another domain
    ("https://my-nabu.casa.example.org:8321", False),
    (
        "https://home.example.com",
        False,
    ),  # (a custom domain that points to Nabu Casa cannot be told by its name: it goes when Home Assistant is opened through it)
]


@pytest.mark.parametrize(("saved", "is_nabu"), NABU)
def test_an_address_of_home_assistant_cloud_goes_on_any_visit_through_the_panel_and_no_other_name_does(client, saved, is_nabu):
    create_vehicle(client, name="Daisy II")
    _set(saved)
    client.get(
        "/settings/user", headers=_panel("homeassistant.local:8123", "http")
    )  # opened at home: nothing of this visit is the saved address
    address, note = _saved()
    assert (address is None) == is_nabu, saved
    assert (note is not None) == is_nabu


def test_an_address_of_home_assistant_cloud_stays_without_a_visit_through_the_panel(client):
    create_vehicle(client, name="Daisy II")
    _set("https://abcd1234.ui.nabu.casa")
    client.get("/settings/user")
    client.get("/settings/user", headers={"X-Forwarded-Host": "homeassistant.local:8123"})  # the headers alone are no panel
    assert _saved() == ("https://abcd1234.ui.nabu.casa", None)


def test_a_custom_domain_of_nabu_casa_goes_when_home_assistant_is_opened_through_it(client):
    """home.example.com points (CNAME) to Nabu Casa: it is Home Assistant's address, and the app knows it from the visit - the same rule as for any host."""
    create_vehicle(client, name="Daisy II")
    _set("https://home.example.com")
    client.get("/settings/user", headers=_panel("homeassistant.local:8123", "http"))  # opened at home: nothing known
    assert _saved()[0] == "https://home.example.com"
    client.get("/settings/user", headers=_panel("home.example.com"))  # opened through the custom domain: it IS the address of the panel
    assert _saved() == (None, "home.example.com")


def test_an_address_of_home_assistant_cloud_cannot_be_saved(client):
    create_vehicle(client, name="Daisy II")
    client.post("/account/create", data={"username": "admin", "password": PW, "password2": PW})
    for headers in ({}, _panel("homeassistant.local:8123", "http")):  # (whether or not the page comes through the panel)
        for refused in ("abcd1234.ui.nabu.casa", "https://x.ui.nabu.casa", "nabu.casa"):
            answer = client.post("/settings/external-url", data={"host": refused}, headers=headers, follow_redirects=False)
            assert "m=err.ext_is_ha" in answer.headers["location"] and config.external_url() == "", refused
    fine = client.post("/settings/external-url", data={"host": "nabu.casa.example.com"}, follow_redirects=False)
    assert "m=saved" in fine.headers["location"] and config.external_url() == "https://nabu.casa.example.com"


def test_a_read_that_began_before_a_save_cannot_keep_the_old_address_in_the_cache(client, monkeypatch):
    """The flake of the CI: a second thread read the database BEFORE the address was saved and put its old answer into the cache AFTER it was forgotten -
    then the address looked unset for five seconds."""
    _set("")
    real = config.stored_setting

    def slow(key):
        old = real(key)  # (the read happens first ...)
        _set("https://ha.example.com")  # ... the save and the forget come in between ...
        return old  # ... and the old answer arrives afterwards

    monkeypatch.setattr(config, "stored_setting", slow)
    config.forget_external()
    config.external_url()
    monkeypatch.setattr(config, "stored_setting", real)
    assert config.external_url() == "https://ha.example.com"
