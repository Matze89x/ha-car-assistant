"""Every page shows the number the installation REALLY has. The Developer add-on counts further (0.7.1.7) than the release its source is made for (0.7.0): the number is
the version of the add-on, which its Dockerfile hands over (CARASSISTANT_BUILD_VERSION = BUILD_VERSION of Home Assistant) - on a phone the About page is the only place it
can be read. What a plugin reads from the API stays the version of the source (the compatibility promise)."""

import json
import sys
from pathlib import Path

import pytest
from tests.test_web import create_vehicle

from carassistant import __version__, config, connectors, db, framehead, mqtt_ha

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


@pytest.fixture()
def add_on(monkeypatch):
    """The Developer add-on as Home Assistant built it."""
    monkeypatch.setenv("CARASSISTANT_BUILD_VERSION", "0.7.1.7")


def test_the_number_is_the_one_of_the_add_on_when_it_says_one_and_the_sources_otherwise(monkeypatch):
    monkeypatch.delenv("CARASSISTANT_BUILD_VERSION", raising=False)
    assert config.app_version() == __version__  # the released app, a run on a computer
    monkeypatch.setenv("CARASSISTANT_BUILD_VERSION", "0.7.1.7")
    assert config.app_version() == "0.7.1.7"
    monkeypatch.setenv("CARASSISTANT_BUILD_VERSION", " 0.8.2 ")
    assert config.app_version() == "0.8.2"
    for junk in (
        "",
        "latest",
        "0",
        "0.7.1.7.1",
        "v0.7.1",
        "0.7.1-beta",
        "0.7.x",
        "<b>0.7.1</b>",
    ):  # not a number: the sources' own, never text into a page
        monkeypatch.setenv("CARASSISTANT_BUILD_VERSION", junk)
        assert config.app_version() == __version__, junk


def test_the_about_page_the_system_settings_and_the_side_bar_show_the_complete_number(client, add_on):
    create_vehicle(client)
    about = client.get("/about").text
    assert '<span class="badge ok">v0.7.1.7 Beta</span>' in about and f"v{__version__} Beta" not in about
    system = client.get("/settings/system").text
    assert "<b>0.7.1.7</b>" in system
    page = client.get("/vehicles").text
    assert (
        '<span class="sb-ver">v0.7.1.7</span>' in page
    )  # (the side bar of a wide screen; a phone has no side bar: the About page is where it reads)


def test_without_an_add_on_the_pages_show_the_version_of_the_source(client, monkeypatch):
    monkeypatch.delenv("CARASSISTANT_BUILD_VERSION", raising=False)
    assert f'<span class="badge ok">v{__version__} Beta</span>' in client.get("/about").text


def test_the_foot_of_a_plugin_page_and_the_devices_of_home_assistant_say_it_too(add_on):
    foot = framehead.footer({"lang": "en", "slug": "my-car", "list": "plugins"}, "")
    assert '<span class="ca-ver">v0.7.1.7</span>' in foot
    assert mqtt_ha._origin()["sw_version"] == "0.7.1.7"


def test_what_a_plugin_reads_from_the_api_stays_the_version_of_the_source(client, add_on):
    vid = create_vehicle(client)
    with db.tx() as conn:
        token = connectors.create_token(conn, "Plugin", vid)
    root = client.get("/api/v1", headers={"Authorization": f"Bearer {token}"}).json()
    assert root["version"] == __version__  # (three numbers, as it always was: a plugin may compare them)


def test_both_dockerfiles_hand_the_version_of_the_add_on_to_the_app():
    import release

    line = "ENV CARASSISTANT_BUILD_VERSION=${BUILD_VERSION}"
    for name in ("carassistant/Dockerfile", f"{release.DEV_DIR}/Dockerfile"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert line in text and text.index("ARG BUILD_VERSION") < text.index(line), name  # (the argument is known before it is used)
    assert release.problems(json.loads((ROOT / "release.json").read_text(encoding="utf-8"))) == []
