"""A design whose file is gone (a design of your own that was deleted, one that only an older version had) never breaks a page: the app is dark and red again
(themes.available lists the files that are there, so every place that asks falls back to the standard design)."""

import shutil

import pytest
from tests.test_web import create_vehicle, slug

from carassistant import db, i18n, themes


@pytest.fixture()
def own_designs(tmp_path, monkeypatch):
    """A folder of designs with a fixed one called ``neon`` - the file can be taken away again."""
    folder = tmp_path / "themes"
    shutil.copytree(themes.THEMES_DIR, folder)
    monkeypatch.setattr(themes, "THEMES_DIR", folder)
    return folder


def _page(client, path):
    got = client.get(path)
    assert got.status_code == 200, path
    return got.text


def test_a_fixed_design_is_offered_without_a_colour_to_choose(client, own_designs):
    assert "neon" in themes.available() and not themes.is_custom("neon")  # (the colour wheel belongs to the designs that take YOUR colour)
    with db.tx() as conn:
        db.set_setting(conn, themes.SETTING, "neon")
    page = _page(client, "/settings/system")
    assert 'value="neon"' in page and 'data-theme="neon"' in page and "/static/themes/neon.css" in page
    assert (
        'id="accent-pick"' in page and 'id="accent-pick" data-preview' in page and "hidden" in page.split('id="accent-pick"')[1][:260]
    )  # the colour card stays closed


def test_the_standard_design_comes_back_when_the_file_of_the_chosen_one_is_gone(client, own_designs):
    vid = create_vehicle(client)
    with db.tx() as conn:
        db.set_setting(conn, themes.SETTING, "neon")  # the system's design ...
        conn.execute("UPDATE vehicles SET theme = 'neon' WHERE id = ?", (vid,))  # ... and a car's own
    assert 'data-theme="neon"' in _page(client, f"/v/{slug(vid)}")
    (own_designs / "neon.css").unlink()  # the file is gone
    for path in (
        f"/v/{slug(vid)}",
        f"/v/{slug(vid)}/more",
        "/settings/system",
        "/settings/car",
        f"/v/{slug(vid)}/e/fuel",
        "/vehicles",
    ):
        page = _page(client, path)
        assert 'data-theme="neon"' not in page and "neon.css" not in page, path
    system = _page(client, "/settings/system")
    assert 'value="neon"' not in system and 'name="theme" value=""' not in system.split("theme-pick")[0]  # (no radio for what is not there)
    with db.tx() as conn:
        assert themes.current(conn) == themes.DEFAULT and themes.meta("neon") == themes.DARK_META  # dark, as the browser's own colour, too


def test_a_hidden_design_is_found_by_five_taps_on_the_logo_and_not_before(client, own_designs):
    assert "neon" in themes.HIDDEN
    page = _page(client, "/settings/system")
    assert 'value="neon"' not in page  # nobody has found it: it is not in the choice
    about = _page(client, "/about")
    assert 'data-egg="/about/egg"' in about and 'data-egg-key="neon"' in about and "/static/egg.js" in about  # the logo is the egg
    assert client.post("/about/egg", data={"key": "default"}).status_code == 404  # only a hidden design can be found
    assert client.post("/about/egg", data={"key": "nothing"}).status_code == 404
    found = client.post("/about/egg", data={"key": "neon"})
    assert (
        found.status_code == 200 and found.json()["ok"] and i18n.translator("en")("theme.neon") in found.json()["text"]
    )  # (it says the name the person will see)
    assert 'value="neon"' in _page(client, "/settings/system")  # now it is in the choice, for good
    with db.tx() as conn:
        assert themes.offered(conn).count("neon") == 1 and themes.unlocked(conn) == {"neon"}


def test_a_hidden_design_that_is_in_use_stays_in_the_choice(client, own_designs):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET theme = 'neon' WHERE id = ?", (vid,))  # (a restored backup, a car that had it)
        assert "neon" in themes.offered(conn)
