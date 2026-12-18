"""The optional integration *Tuning* (stage 1: a manifest only) comes with the standard source - and with nothing else: it is not installed on a
car and not switched on until a person adds it (docs/integrations.md)."""

import json
import re
from pathlib import Path

from carassistant import addons, sources

STD = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "stdsource"
PACKAGE = STD / "integrations" / "tuning"
LANGS = ("de", "pl", "fr")
PAGES = ["stages", "parts", "tunes", "measurements", "gearbox", "approvals"]
PRIVATE = re.compile(
    r"\b(audi|bmw|volkswagen|vw|mercedes|porsche|skoda|seat|opel|ford|toyota|honda|cupra|golf|passat|vin)\b|"
    r"@|https?://|www\.|\.com|\.de\b|\.net|/Users/|\b(?=[A-HJ-NPR-Z0-9]*\d)[A-HJ-NPR-Z0-9]{17}\b",
    re.IGNORECASE,
)


def _manifest():
    return addons.parse_package((PACKAGE / "plugin.json").read_bytes())


def _texts(node):
    """Every string of the raw manifest (the strings the app shows or stores)."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for v in node.values():
            yield from _texts(v)
    elif isinstance(node, list):
        for v in node:
            yield from _texts(v)


def test_the_package_reads_with_six_pages_and_only_allowed_field_types():
    m = _manifest()
    assert m["id"] == "tuning" and m["kind"] == "integration" and m["name"] == "Tuning" and m["nav"] is True
    assert [p["id"] for p in m["pages"]] == PAGES
    for page in m["pages"]:
        assert 0 < len(page["fields"]) <= 20, page["id"]
        for f in page["fields"]:
            assert f["type"] in addons.PAGE_FIELD_TYPES, (page["id"], f["key"])
            if f["type"] == "select":
                assert 0 < len(f["options"]) <= 30 and all("," not in o["value"] for o in f["options"])
    assert len(m["docs"]) <= 3000 and "19 StVZO" in m["docs"]
    assert (PACKAGE / "plugin.json").stat().st_size < 90_000
    assert sum(p.stat().st_size for p in PACKAGE.iterdir()) < 100_000


def test_every_page_field_and_choice_speaks_german_polish_and_french():
    m = _manifest()
    assert {lg for lg in LANGS if m["l10n"].get(lg, {}).get("name") and m["l10n"][lg].get("description")} == set(LANGS)
    assert all(m["l10n"][lg].get("docs") and "StVZO" in m["l10n"][lg]["docs"] for lg in LANGS)
    for page in m["pages"]:
        for lg in LANGS:
            assert {"title", "item", "empty"} <= set(page["l10n"][lg]), (page["id"], lg)
        for f in page["fields"]:
            for lg in LANGS:
                assert f["l10n"][lg].get("label"), (page["id"], f["key"], lg)
                if f["help"]:
                    assert f["l10n"][lg].get("help"), (page["id"], f["key"], lg)
                if f["group"]:
                    assert f["l10n"][lg].get("group"), (page["id"], f["key"], lg)
            for o in f.get("options", []):
                assert all(o["l10n"][lg]["label"] for lg in LANGS), (page["id"], f["key"], o["value"])
    for item in m["settings"] + m["reminders"]:
        assert all(item["l10n"].get(lg) for lg in LANGS), item.get("key") or item.get("id")


def test_the_calibration_block_compares_and_the_original_is_written_once():
    fields = {f["key"]: f for p in _manifest()["pages"] if p["id"] == "tunes" for f in p["fields"]}
    assert fields["hex_tuned"]["compare"] == "hex_original" and fields["hex_original"]["once"] is True
    assert fields["hex_original"]["type"] == fields["hex_tuned"]["type"] == "hex"


def test_nothing_private_is_in_the_package_or_its_index_entry():
    raw = json.loads((PACKAGE / "plugin.json").read_text(encoding="utf-8"))
    entry = next(
        p for p in json.loads((STD / "integrations" / "index.json").read_text(encoding="utf-8"))["packages"] if p["id"] == "tuning"
    )
    for text in [*_texts(raw), *_texts(entry), *(p.read_text(encoding="utf-8") for p in PACKAGE.glob("CHANGELOG*.md"))]:
        assert not PRIVATE.search(text), text[:80]
    assert raw["author"] == "Matze89x"


def test_it_is_listed_in_the_standard_source_but_installed_nowhere_by_default():
    index = json.loads((STD / "integrations" / "index.json").read_text(encoding="utf-8"))["packages"]
    entry = next(p for p in index if p["id"] == "tuning")
    assert entry["version"] == str(_manifest()["version"]) and entry["icon"] == _manifest()["icon"]
    assert {"de", "pl", "fr"} <= set(entry["l10n"])
    assert "tuning" not in sources.DEMO_IDS  # (the demo car and a fresh install get only what is listed there)
    assert "tuning" not in (STD / "index.json").read_text(encoding="utf-8")


def test_the_menu_names_an_installed_integration_in_the_language_of_the_page(client):
    """The package's own ``l10n`` name reaches the menu: German shows the German name, not the English one of the manifest."""
    import json

    from tests.test_web import create_vehicle

    from carassistant import addons, config, db, navigation, pagemods

    vid = create_vehicle(client)
    manifest = {
        "id": "named-a",
        "kind": "integration",
        "name": "English name",
        "version": "1",
        "l10n": {"de": {"name": "Deutscher Name"}},
        "pages": [{"id": "p", "title": "P", "fields": [{"key": "a", "label": "A", "type": "text", "required": True}]}],
    }
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        assert pagemods.active_modules(conn, vid)[0]["l10n"]["de"]["name"] == "Deutscher Name"
        names = {v["name"] for v in navigation.integration_pages(conn, vid).values()}
        assert names == ({"Deutscher Name"} if config.language() == "de" else {"English name"})


def test_the_guide_offers_it_as_an_extra_with_its_own_words_in_every_language():
    """At the bottom of the functions of a new car: its own texts (not the bare list text) and a fixed colour, in all four languages."""
    import json
    from pathlib import Path

    from carassistant import i18n, nav_web

    kind, text, who, chip, name = nav_web.GUIDE_EXTRAS["tuning"]
    assert (kind, chip, name) == ("integration", "c4", "")
    for table in (i18n.EN, i18n.DE):
        assert table[text] and table[who]
    for code in ("pl", "fr"):
        loc = json.loads((Path(i18n.__file__).parent / "locales" / f"{code}.json").read_text(encoding="utf-8"))
        assert loc[text] and loc[who]
