"""The (?) behind a heading (templates/_macros.html ``help_link``, helplinks.py): it opens the matching place of the manual in a NEW window, in the language of the
system. Every topic names a page and an anchor per language; the test reads the pages of the manual and checks that each anchor is a heading of it - so a
renamed heading of the manual says which (?) would lead nowhere - and that every topic the templates ask for exists and every topic is used."""

import re
from pathlib import Path

import pytest

from carassistant import helplinks, links

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "carassistant" / "app" / "carassistant" / "templates"
DOCS = ROOT / "docs"


def _slug(heading: str) -> str:
    """The anchor the documentation site (and GitHub) makes of a heading: lower case, no punctuation, every space a hyphen."""
    text = re.sub(r"[`*]", "", heading).lower()
    return re.sub(r"[^\w\- ]", "", text).strip().replace(" ", "-")


def _anchors(page: str, lang: str) -> set[str]:
    path = DOCS / (f"{page}.md" if lang == "en" else f"{page}.{lang}.md")
    return {_slug(m.group(2)) for m in re.finditer(r"^(#{1,6}) (.+?)\s*$", path.read_text(encoding="utf-8"), re.M)}


def test_every_topic_names_an_existing_page_and_an_anchor_in_every_language_of_the_manual():
    languages = ("en", *links.DOCS_LANGUAGES)
    for topic, (page, anchors) in helplinks.TOPICS.items():
        for lang in languages:
            path = DOCS / (f"{page}.md" if lang == "en" else f"{page}.{lang}.md")
            assert path.is_file(), (topic, lang, path)
            if anchors is not None:
                assert anchors.get(lang), f"{topic}: no anchor for the language {lang}"
                assert anchors[lang] in _anchors(page, lang), f"{topic}: {anchors[lang]!r} is no heading of {path.name}"
        if anchors is not None:
            assert set(anchors) <= set(languages), (
                topic,
                set(anchors) - set(languages),
            )  # (an anchor of a language that has no pages would never be used)


def test_the_address_follows_the_language_and_a_language_without_pages_reads_the_english_ones():
    assert helplinks.url("en", "backup-copy") == f"{links.SITE_URL}backup.html#the-copy-from-before-an-update"
    assert helplinks.url("de", "backup-copy") == f"{links.SITE_URL}de/backup.html#die-kopie-von-vor-einem-update"
    assert helplinks.url("fr", "backup-copy") == helplinks.url("en", "backup-copy")  # (no French pages: the English place)
    assert helplinks.url("de", "mcp") == f"{links.SITE_URL}de/mcp.html"  # (a topic without an anchor: the start of the page)
    with pytest.raises(KeyError):
        helplinks.url("en", "no-such-topic")


def test_every_topic_the_templates_ask_for_exists_and_every_topic_is_used():
    used = set()
    for path in TEMPLATES.rglob("*.html"):
        if path.name == "_macros.html":  # (the definition: its comment names an example)
            continue
        for topic in re.findall(r"help=\(?'([a-z0-9-]+)'", path.read_text(encoding="utf-8")):
            used.add(topic)
        for topic in re.findall(
            r"help_link\('([a-z0-9-]+)'\)", path.read_text(encoding="utf-8")
        ):  # (the (?) behind the title of a card: {{ help_link('topic') }})
            used.add(topic)
        for topic in re.findall(r"help=\([^)]*'([a-z0-9-]+)' if [^)]*else '([a-z0-9-]+)'\)", path.read_text(encoding="utf-8")):
            used.update(topic)
        for block in re.findall(r"help_of = \{([^}]*)\}", path.read_text(encoding="utf-8")):  # (entity.html: a page of each kind of entry)
            used.update(re.findall(r": '([a-z0-9-]+)'", block))
    assert used <= set(helplinks.TOPICS), used - set(helplinks.TOPICS)
    assert set(helplinks.TOPICS) <= used, f"topics no heading asks for: {set(helplinks.TOPICS) - used}"


def test_the_slug_is_the_one_of_the_documentation_site():
    """The same algorithm as the site's (mkdocs.yml: pymdownx.slugs.slugify, case lower), checked over every heading of the manual - when it is installed."""
    slugs = pytest.importorskip("pymdownx.slugs")
    site = slugs.slugify(case="lower")
    for page in sorted(DOCS.glob("*.md")):
        for m in re.finditer(r"^(#{1,6}) (.+?)\s*$", page.read_text(encoding="utf-8"), re.M):
            assert _slug(m.group(2)) == site(re.sub(r"[`*]", "", m.group(2)), "-"), (page.name, m.group(2))


def test_the_heading_shows_a_question_mark_that_opens_the_manual_in_a_new_window_in_the_language_of_the_system(client):
    page = client.get("/settings/system").text
    links_found = re.findall(
        r'<a class="help-link" href="([^"]+)" target="_blank" rel="noopener noreferrer" title="([^"]+)" aria-label="([^"]+)">', page
    )
    assert links_found, "no (?) on the System tab"
    assert all(
        href.startswith(links.SITE_URL) and "/de/" not in href for href, _t, _a in links_found
    )  # (English system: the English pages)
    assert {"backup-system", "web-address"} <= set(helplinks.TOPICS)
    assert any(href.endswith("#2-system-backup-everything") for href, _t, _a in links_found)
    assert all(
        t == a and "new window" in t for _h, t, a in links_found
    )  # (the name of the symbol says what it does and that it opens a window)
    assert client.post("/settings/language", data={"language": "de"}).status_code == 303
    german = client.get("/settings/system").text
    found = re.findall(r'<a class="help-link" href="([^"]+)"', german)
    assert found and all(href.startswith(f"{links.SITE_URL}de/") for href in found)
    assert any(href.endswith("#2-system-sicherung-alles") for href in found)
    assert "neuen Fenster" in german


# The title of a page: a (?) behind it that leads to the section of the guide about that page - in English and, with the system language, in German.
PAGES = [
    ("e/fuel", "fuel", "tanken"),
    ("e/trips", "trips", "fahrten"),
    ("report", "costs", "kostensicht"),
    ("e/fixed", "fixed-costs", "fixkosten"),
    ("e/tires", "tyres", "reifen"),
    ("edit", "vehicle-data", "fahrzeugdaten"),
    ("more", "navigation", "navigation"),
    ("e/service", "workshop", "werkstatt"),
    ("e/tasks", "workshop", "werkstatt"),
    ("e/parts", "workshop", "werkstatt"),
    ("e/mods", "workshop", "werkstatt"),
    ("e/appointments", "appointments", "termine"),
]


def _title_links(page: str) -> list[str]:
    """The (?) buttons of the page head (the round button at its right end; not the small ones behind the headings of a card)."""
    head = page[page.index('<div class="page-head">') :]
    head = head[: head.index('<div class="notice-slot"')] if '<div class="notice-slot"' in head else head[:4000]
    return re.findall(r'<a class="icon-btn help-btn" href="([^"]+)"', head)


def test_the_title_of_a_page_has_a_question_mark_to_its_section_of_the_guide(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Helped")
    for path, anchor_en, _anchor_de in PAGES:
        found = _title_links(client.get(f"/v/{slug(vid)}/{path}").text)
        assert found == [f"{links.SITE_URL}guide.html#{anchor_en}"], (path, found)
    files = _title_links(client.get(f"/v/{slug(vid)}/files").text)
    assert files == [f"{links.SITE_URL}files.html"], files  # (a page of its own in the manual: its start)
    assert client.post("/settings/language", data={"language": "de"}).status_code == 303
    for path, _en, anchor_de in PAGES:
        found = _title_links(client.get(f"/v/{slug(vid)}/{path}").text)
        assert found == [f"{links.SITE_URL}de/guide.html#{anchor_de}"], (path, found)  # the language of the system, the German pages


def test_the_button_is_a_quiet_round_button_in_the_page_head_and_has_a_name(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Helped")
    page = client.get(f"/v/{slug(vid)}/report").text
    assert "<span>Costs</span></h1>" in page  # the title stays what it was: the button is not part of the heading
    button = re.search(r'<a class="icon-btn help-btn"[^>]*>', page).group(0)
    assert 'target="_blank"' in button and 'rel="noopener noreferrer"' in button
    assert 'title="Help: opens the matching place of the manual in a new window"' in button and 'aria-label="Help: opens' in button
    css = client.get("/static/pc-core.css").text
    assert ".icon-btn.help-btn { color: var(--dim); background: transparent;" in css  # (a light button: no glass, a grey symbol)


def test_the_pages_without_a_car_have_one_as_well(client):
    for tab, anchor in (("car", "settings-of-a-car"), ("user", "the-three-levels"), ("system", "the-system-tab-card-by-card")):
        assert _title_links(client.get(f"/settings/{tab}").text) == [f"{links.SITE_URL}guide.html#{anchor}"], tab
    assert client.post("/settings/language", data={"language": "de"}).status_code == 303
    for tab, anchor in (("car", "einstellungen-eines-autos"), ("system", "der-reiter-system-karte-für-karte")):
        assert _title_links(client.get(f"/settings/{tab}").text) == [f"{links.SITE_URL}de/guide.html#{anchor}"], tab


def test_the_question_mark_is_the_first_of_the_buttons_of_the_page_head_not_the_last(client):
    """The actions of a page (upload, new folder ...) keep the right edge; the (?) stands in front of them, where it is not in the way."""
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Helped")
    page = client.get(f"/v/{slug(vid)}/files").text
    actions = page[page.index('<div class="actions">') :]
    actions = actions[: actions.index('<div class="notice-slot"')] if '<div class="notice-slot"' in actions else actions[:4000]
    assert actions.index('class="icon-btn help-btn"') < min(
        i for i in (actions.find("<form"), actions.find("<label"), actions.find('<a class="button')) if i > 0
    )
