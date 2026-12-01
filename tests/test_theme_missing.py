"""A design whose file is gone (a design of your own that was deleted, one that only an older version had) never breaks a page: the app is dark and red again
(themes.available lists the files that are there, so every place that asks falls back to the standard design)."""

import shutil

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import db, i18n, themes


@pytest.fixture()
def own_designs(tmp_path, monkeypatch):
    """A folder of designs with a fixed one called ``sunset`` - the file can be taken away again."""
    folder = tmp_path / "themes"
    shutil.copytree(themes.THEMES_DIR, folder)
    monkeypatch.setattr(themes, "THEMES_DIR", folder)
    return folder


def _page(client, path):
    got = client.get(path)
    assert got.status_code == 200, path
    return got.text


def test_a_fixed_design_is_offered_without_a_colour_to_choose(client, own_designs):
    assert "sunset" in themes.available() and not themes.is_custom(
        "sunset"
    )  # (the colour wheel belongs to the designs that take YOUR colour)
    with db.tx() as conn:
        db.set_setting(conn, themes.SETTING, "sunset")
    page = _page(client, "/settings/system")
    assert 'value="sunset"' in page and 'data-theme="sunset"' in page and "/static/themes/sunset.css" in page
    assert (
        'id="accent-pick"' in page and 'id="accent-pick" data-preview' in page and "hidden" in page.split('id="accent-pick"')[1][:260]
    )  # the colour card stays closed


def test_the_standard_design_comes_back_when_the_file_of_the_chosen_one_is_gone(client, own_designs):
    vid = create_vehicle(client)
    with db.tx() as conn:
        db.set_setting(conn, themes.SETTING, "sunset")  # the system's design ...
        conn.execute("UPDATE vehicles SET theme = 'sunset' WHERE id = ?", (vid,))  # ... and a car's own
    assert 'data-theme="sunset"' in _page(client, f"/v/{slug(vid)}")
    (own_designs / "sunset.css").unlink()  # the file is gone
    for path in (
        f"/v/{slug(vid)}",
        f"/v/{slug(vid)}/more",
        "/settings/system",
        "/settings/car",
        f"/v/{slug(vid)}/e/fuel",
        "/vehicles",
    ):
        page = _page(client, path)
        assert 'data-theme="sunset"' not in page and "sunset.css" not in page, path
    system = _page(client, "/settings/system")
    assert (
        'value="sunset"' not in system and 'name="theme" value=""' not in system.split("theme-pick")[0]
    )  # (no radio for what is not there)
    with db.tx() as conn:
        assert (
            themes.current(conn) == themes.DEFAULT and themes.meta("sunset") == themes.DARK_META
        )  # dark, as the browser's own colour, too


def test_a_hidden_design_is_found_by_five_taps_on_the_logo_and_not_before(client, own_designs):
    assert "sunset" in themes.HIDDEN
    page = _page(client, "/settings/system")
    assert 'value="sunset"' not in page  # nobody has found it: it is not in the choice
    about = _page(client, "/about")
    assert 'data-egg="/about/egg"' in about and 'data-egg-key="sunset"' in about and "/static/egg.js" in about  # the logo is the egg
    assert client.post("/about/egg", data={"key": "default"}).status_code == 404  # only a hidden design can be found
    assert client.post("/about/egg", data={"key": "nothing"}).status_code == 404
    found = client.post("/about/egg", data={"key": "sunset"})
    assert (
        found.status_code == 200 and found.json()["ok"] and i18n.translator("en")("theme.sunset") in found.json()["text"]
    )  # (it says the name the person will see)
    assert 'value="sunset"' in _page(client, "/settings/system")  # now it is in the choice, for good
    with db.tx() as conn:
        assert themes.offered(conn).count("sunset") == 1 and themes.unlocked(conn) == {"sunset"}


def test_a_hidden_design_that_is_in_use_stays_in_the_choice(client, own_designs):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET theme = 'sunset' WHERE id = ?", (vid,))  # (a restored backup, a car that had it)
        assert "sunset" in themes.offered(conn)
