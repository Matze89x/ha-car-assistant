"""Every package that comes with the app (the standard source, ``stdsource/``) has a changelog in English AND German, and the newest section of each is the version
of the package. The update window of a package tells people what is new since the version they have installed (docs/sources.md): a new ``version`` in a
``plugin.json`` brings its section in the same commit (docs/maintaining.md) - and this test is what notices when it does not."""

import json
from pathlib import Path

import pytest

from carassistant import changelog, config, db, sources

BUNDLE = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "stdsource"
PACKAGES = sorted(p.parent for p in BUNDLE.glob("*/*/plugin.json"))


def test_the_standard_source_has_packages_to_look_at():
    assert {p.name for p in PACKAGES} >= {
        "additive",
        "coding",
        "demo-connector",
        "home-assistant",
    }  # (a rename of the folder would make the test below look at nothing)


@pytest.mark.parametrize("name", ["CHANGELOG.md", "CHANGELOG.de.md"])
@pytest.mark.parametrize("folder", PACKAGES, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_every_package_has_a_changelog_whose_newest_section_is_its_version(folder, name):
    version = str(json.loads((folder / "plugin.json").read_text(encoding="utf-8"))["version"])
    file = folder / name
    assert file.is_file(), f"{folder.name}: {name} is missing - write the section for version {version} (docs/maintaining.md)"
    found = changelog.versions(file.read_text(encoding="utf-8"))
    assert found, f"{folder.name}/{name}: no sections per version (## {version} - <date>)"
    assert found[0] == version, f"{folder.name}/{name}: the newest section is {found[0]}, the package is at {version}"
    assert not changelog.parse(file.read_text(encoding="utf-8"), "0")["empty"]  # a person on an older version sees something


def test_the_update_window_of_a_package_from_the_app_shows_what_is_new_in_the_language_of_the_page(client, monkeypatch):
    """The whole way with the real files of the copy that came with the app and not one request to the net: a person who has an older version of *Coding*
    installed opens the window of the update and reads what is new - in German when the page is German - and nothing of what they have already."""
    monkeypatch.setattr(sources, "BUNDLE", BUNDLE)  # (the tests normally read only what they fake)

    def no_net(*args, **kwargs):
        raise sources.SourceError("err.src_net")

    monkeypatch.setattr(sources, "_http", no_net)
    client.post("/vehicles", data={"fuel2_type": "", "name": "Changelog Car", "fuel_type": "petrol"})
    with db.tx() as conn:
        sources.seed_bundled(conn)
        sid = conn.execute("SELECT id FROM sources WHERE is_default = 1").fetchone()[0]
        vid = conn.execute("SELECT id FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()["id"]
    client.post(f"/v/{vid}/packages/{sid}/integration/coding/install")
    with db.tx() as conn:
        row = conn.execute("SELECT id, manifest FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = 'coding'", (vid,)).fetchone()
        pk = row["id"]
        manifest = json.loads(row["manifest"])
        installed = manifest["version"]
        manifest["version"] = "5"  # a person who installed it before version 6 (and the later ones)
        conn.execute("UPDATE vehicle_addons SET manifest = ? WHERE id = ?", (json.dumps(manifest), pk))
    assert installed == json.loads((BUNDLE / "integrations" / "coding" / "plugin.json").read_text(encoding="utf-8"))["version"]
    english = client.get(f"/v/{vid}/integrations/{pk}/changelog").text
    assert "factory coding" in english and "access code" not in english  # version 6 and later are news, version 5 is what they have
    assert "Import" in english
    monkeypatch.setattr(config, "language", lambda: "de")
    german = client.get(f"/v/{vid}/integrations/{pk}/changelog").text
    assert "Werks-Codierung" in german and "Zugangscode" not in german
