"""Zoom: the pages stay at 100 % until a person allows it (Settings -> User -> Personal settings, the switch *Allow zooming*).

Locked means: the viewport tag says so (Android), the page carries ``data-nozoom`` (app.css stops pinch and double tap, ``embed.js`` stops the two-finger gesture that the
iPhone does not leave to the tag). With a port people sign in and the choice is their own (key ``zoom``); without one (or without a sign-in) it is ONE setting for
everybody (``ui.zoom``) - the way the design and the touch feedback work. The sign-in page is never locked: nobody who needs the zoom may be shut out there."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from carassistant import accounts, db, ha, userprefs

STATIC = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "static"


def _owner():
    with db.tx() as conn:
        return accounts.admin_id(conn) or accounts.create_user(conn, "owner", "a-long-pass-123", "Owner", True)


def _locked(page: str) -> bool:
    return "user-scalable=no" in page and "maximum-scale=1" in page and "minimum-scale=1" in page and 'data-nozoom="1"' in page


def _free(page: str) -> bool:
    return "user-scalable" not in page and "maximum-scale" not in page and "data-nozoom" not in page


def _prefs_card(page: str) -> str:
    return page[page.index('id="prefs"') : page.index('id="webapp"')]


@pytest.fixture()
def port(monkeypatch):
    """A host port is mapped: people sign in over it, and what is personal is theirs."""
    monkeypatch.setattr(ha, "network_port", lambda: (True, 8321))


@pytest.fixture()
def ext(env, monkeypatch):
    """Direct access from outside (not signed in): dev mode off."""
    monkeypatch.delenv("CARASSISTANT_DEV", raising=False)
    from carassistant import web

    return TestClient(web.app, base_url="https://car.example.com", follow_redirects=False)


def test_a_page_stays_at_100_percent_until_someone_allows_zoom(client, port):
    _owner()
    for path in ("/", "/settings/user"):
        assert _locked(client.get(path).text), path


def test_the_switch_is_the_persons_own_and_the_page_follows(client, port):
    uid = _owner()
    card = _prefs_card(client.get("/settings/user").text)
    assert (
        'name="zoom"' in card and 'name="zoom_set"' in card and 'name="zoom" value="1" checked' not in card
    )  # the switch is there - and off
    client.post("/settings/prefs", data={"zoom_set": "1", "zoom": "1"})
    with db.tx() as conn:
        assert userprefs.get(conn, uid, "zoom") == "1" and userprefs.zoom_allowed(conn, uid)
        assert db.get_setting(conn, userprefs.ZOOM_SETTING) is None  # the system's own choice is untouched
    page = client.get("/settings/user").text
    assert _free(page) and 'name="zoom" value="1" checked' in _prefs_card(page) and _free(client.get("/").text)
    client.post("/settings/prefs", data={"zoom_set": "1"})  # switched off again (an unticked switch sends nothing)
    with db.tx() as conn:
        assert userprefs.get(conn, uid, "zoom") == "0" and not userprefs.zoom_allowed(conn, uid)
    assert _locked(client.get("/settings/user").text)


def test_a_form_without_the_switch_leaves_the_zoom_alone(client, port):
    uid = _owner()
    client.post("/settings/prefs", data={"zoom_set": "1", "zoom": "1"})
    client.post("/settings/prefs", data={"nav": "waze", "page_size": "25"})  # another caller of the same address: no switch in it
    with db.tx() as conn:
        assert userprefs.get(conn, uid, "zoom") == "1" and userprefs.get(conn, uid, "nav") == "waze"


def test_a_person_who_chose_beats_the_system(client, port):
    uid = _owner()
    with db.tx() as conn:
        db.set_setting(conn, userprefs.ZOOM_SETTING, "1")  # the system allows it ...
        assert userprefs.zoom_allowed(conn, uid)
    assert _free(client.get("/settings/user").text)
    client.post("/settings/prefs", data={"zoom_set": "1"})  # ... and this person switches it off for themselves
    with db.tx() as conn:
        assert not userprefs.zoom_allowed(conn, uid) and userprefs.zoom_allowed(
            conn, None
        )  # (nobody in particular still follows the system)
    assert _locked(client.get("/settings/user").text)


def test_without_a_login_the_zoom_is_one_setting_for_everyone(client):
    client.post("/settings/prefs", data={"zoom_set": "1", "zoom": "1"})
    with db.tx() as conn:
        assert db.get_setting(conn, userprefs.ZOOM_SETTING) == "1" and userprefs.zoom_allowed(conn, None)
    assert _free(client.get("/settings/user").text)
    client.post("/settings/prefs", data={"zoom_set": "1"})
    with db.tx() as conn:
        assert db.get_setting(conn, userprefs.ZOOM_SETTING) is None and not userprefs.zoom_allowed(conn, None)
    assert _locked(client.get("/settings/user").text)


def test_without_a_port_it_is_the_systems_even_when_an_account_exists(client):
    uid = _owner()  # (the panel of Home Assistant only: nobody signs in, so nothing is anybody's own)
    client.post("/settings/prefs", data={"zoom_set": "1", "zoom": "1"})
    with db.tx() as conn:
        assert userprefs.get(conn, uid, "zoom") is None and db.get_setting(conn, userprefs.ZOOM_SETTING) == "1"
    assert _free(client.get("/settings/user").text)


def test_the_sign_in_page_can_always_be_zoomed(ext):
    _owner()
    page = ext.get("/login").text
    assert 'name="viewport"' in page and _free(page)


def test_the_lock_is_in_the_style_the_script_and_the_instant_page_change():
    css = (STATIC / "app.css").read_text(encoding="utf-8")
    assert "body[data-nozoom]" in css and "touch-action: pan-x pan-y" in css
    embed = (STATIC / "embed.js").read_text(encoding="utf-8")
    # BEFORE the block that takes the listeners of the document away at every instant page change - after it the lock would be gone after the first click
    assert 0 < embed.index('"gesturestart"') < embed.index("window.__ca = {")
    nav = (STATIC / "softnav.js").read_text(encoding="utf-8")
    assert '"data-nozoom"' in nav and 'meta[name="viewport"]' in nav  # the next page brings its state along
