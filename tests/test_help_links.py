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
        for topic in re.findall(r"help=\([^)]*'([a-z0-9-]+)' if [^)]*else '([a-z0-9-]+)'\)", path.read_text(encoding="utf-8")):
            used.update(topic)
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
