"""The (?) buttons: a small question mark behind a heading that opens the matching place of the manual - in a new window, in the language of the system.

The manual is the documentation website (links.py): one page per topic, one heading per place. A topic here names the page and, per language, the anchor of the
heading (the name of the heading as the site makes it: lower case, spaces as hyphens, no punctuation - the test ``tests/test_help_links.py`` reads every page
and checks that each anchor is there, in every language that has pages of its own). So a heading of the manual cannot be renamed without the test saying which
(?) would lead nowhere. A language without pages of its own opens the English ones, with the English anchor.

``None`` instead of the anchors: the start of the page. The app only LINKS there (a plain link somebody has to click); it fetches nothing.
"""

from __future__ import annotations

from . import links

TOPICS: dict[str, tuple[str, dict[str, str] | None]] = {
    "backup-vehicle": ("backup", {"en": "1-vehicle-backup-one-car", "de": "1-fahrzeug-sicherung-ein-auto"}),
    "backup-system": ("backup", {"en": "2-system-backup-everything", "de": "2-system-sicherung-alles"}),
    "backup-copy": ("backup", {"en": "the-copy-from-before-an-update", "de": "die-kopie-von-vor-einem-update"}),
    "web-port": ("web-app", {"en": "step-1---a-port-for-the-app", "de": "schritt-1--ein-port-für-die-app"}),
    "web-address": (
        "web-app",
        {
            "en": "2-an-address-of-your-own-links-to-a-page-notifications",
            "de": "2-eine-eigene-adresse-links-auf-eine-seite-benachrichtigungen",
        },
    ),
    "web-app-car": ("guide", {"en": "a-web-app-per-car", "de": "eine-web-app-je-auto"}),
    "notifications": ("guide", {"en": "notifications", "de": "benachrichtigungen"}),
    "mcp": ("mcp", None),
    "fuel-sources": ("fuel-providers", None),
    "charge-sources": ("charge-providers", {"en": "sources", "de": "quellen"}),
}


def url(lang: str, topic: str) -> str:
    """The address of the place of the manual for ``topic`` in ``lang`` (an unknown topic is a mistake in the code: ``KeyError``)."""
    page, anchors = TOPICS[topic]
    base = links.docs_url(lang, page)
    if not anchors:
        return base
    anchor = anchors.get(lang) if lang in links.DOCS_LANGUAGES else None
    return f"{base}#{anchor or anchors['en']}"
