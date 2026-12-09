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
    "backup-vehicle": (
        "backup",
        {"en": "1-vehicle-backup-one-car", "de": "1-fahrzeug-sicherung-ein-auto", "pl": "1-kopia-pojazdu-jedno-auto"},
    ),
    "backup-system": ("backup", {"en": "2-system-backup-everything", "de": "2-system-sicherung-alles", "pl": "2-kopia-systemu-wszystko"}),
    "backup-copy": (
        "backup",
        {"en": "the-copy-from-before-an-update", "de": "die-kopie-von-vor-einem-update", "pl": "kopia-sprzed-aktualizacji"},
    ),
    "web-port": (
        "web-app",
        {"en": "step-1---a-port-for-the-app", "de": "schritt-1--ein-port-für-die-app", "pl": "krok-1--port-dla-aplikacji"},
    ),
    "web-address": (
        "web-app",
        {
            "en": "2-an-address-of-your-own-links-to-a-page-notifications",
            "de": "2-eine-eigene-adresse-links-auf-eine-seite-benachrichtigungen",
            "pl": "2-własny-adres-linki-do-strony-powiadomienia",
        },
    ),
    "web-app-car": (
        "guide",
        {"en": "a-web-app-per-car", "de": "eine-web-app-je-auto", "pl": "aplikacja-internetowa-dla-każdego-samochodu"},
    ),
    "notifications": ("guide", {"en": "notifications", "de": "benachrichtigungen", "pl": "powiadomienia"}),
    "mcp": ("mcp", None),
    "fuel-sources": ("fuel-providers", None),
    "charge-sources": ("charge-providers", {"en": "sources", "de": "quellen", "pl": "źródła"}),
    # behind the title of a page (page_head(..., help=...)): the section of the guide about that page
    "energy-locked": (
        "guide",
        {"en": "the-energy-of-a-car-is-fixed", "de": "die-energie-eines-autos-ist-festgelegt", "pl": "energia-samochodu-jest-ustalona"},
    ),
    "fuel": ("guide", {"en": "fuel", "de": "tanken", "pl": "paliwo"}),
    "trips": ("guide", {"en": "trips", "de": "fahrten", "pl": "przejazdy"}),
    "security": ("guide", {"en": "security", "de": "sicherheit", "pl": "bezpieczeństwo"}),
    "emergency": ("guide", {"en": "breakdown-and-accident", "de": "panne-und-unfall", "pl": "awaria-i-wypadek"}),
    "costs": ("guide", {"en": "costs", "de": "kosten", "pl": "koszty"}),
    "fixed-costs": ("guide", {"en": "fixed-costs", "de": "fixkosten", "pl": "koszty-stałe"}),
    "tyres": ("guide", {"en": "tyres", "de": "reifen", "pl": "opony"}),
    "map": ("guide", {"en": "map", "de": "karte", "pl": "mapa"}),
    "vehicle-data": ("guide", {"en": "vehicle-data", "de": "fahrzeugdaten", "pl": "dane-pojazdu"}),
    "navigation": ("guide", {"en": "navigation", "de": "navigation", "pl": "nawigacja"}),
    "settings-car": ("guide", {"en": "settings-of-a-car", "de": "einstellungen-eines-autos", "pl": "ustawienia-samochodu"}),
    "car-icon": ("guide", {"en": "the-icon-of-a-car", "de": "das-icon-eines-autos", "pl": "ikona-samochodu"}),
    "car-media": ("guide", {"en": "photo-and-video-of-a-car", "de": "foto-und-video-eines-autos", "pl": "zdjęcie-i-wideo-samochodu"}),
    "car-backup": (
        "guide",
        {"en": "back-up-and-manage-a-car", "de": "ein-auto-sichern-und-verwalten", "pl": "kopia-zapasowa-i-zarządzanie-samochodem"},
    ),
    "settings-levels": ("guide", {"en": "the-three-levels", "de": "die-drei-ebenen", "pl": "trzy-poziomy"}),
    "dashboard": ("guide", {"en": "dashboard", "de": "dashboard", "pl": "pulpit"}),
    "first-start": ("guide", {"en": "first-start", "de": "erster-start", "pl": "pierwszy-start"}),
    "odometer": ("guide", {"en": "odometer", "de": "kilometerstand", "pl": "przebieg"}),
    "workshop": ("guide", {"en": "workshop", "de": "werkstatt", "pl": "warsztat"}),
    "appointments": ("guide", {"en": "appointments", "de": "termine", "pl": "terminy"}),
    "fuel-import": (
        "guide",
        {
            "en": "bring-in-fill-ups-from-another-app",
            "de": "tankungen-aus-einer-anderen-app-holen",
            "pl": "wprowadź-tankowania-z-innej-aplikacji",
        },
    ),
    "additive-plan": ("guide", {"en": "additive-plan", "de": "additiv-plan", "pl": "plan-dodatków"}),
    # the account and the sign-in (Settings -> User)
    "account": (
        "guide",
        {"en": "sign-in-passkeys-and-passcode", "de": "anmeldung-passkeys-und-passcode", "pl": "logowanie-klucze-dostępu-i-kod-blokady"},
    ),
    "account-name": ("guide", {"en": "name-and-password", "de": "name-und-passwort", "pl": "nazwa-i-hasło"}),
    "account-passkeys": ("guide", {"en": "passkeys", "de": "passkeys", "pl": "klucze-dostępu"}),
    "account-passcode": ("guide", {"en": "passcode", "de": "passcode", "pl": "kod-blokady"}),
    "account-users": (
        "guide",
        {"en": "users-and-the-administrator", "de": "benutzer-und-der-administrator", "pl": "użytkownicy-i-administrator"},
    ),
    "account-blocked": ("guide", {"en": "blocked-sign-ins", "de": "gesperrte-anmeldungen", "pl": "zablokowane-logowania"}),
    # the cards of the System tab, one place of the guide each
    "sys-tab": (
        "guide",
        {"en": "the-system-tab-card-by-card", "de": "der-reiter-system-karte-für-karte", "pl": "karta-system-karta-po-karcie"},
    ),
    "sys-tiles": ("guide", {"en": "the-tiles-on-top", "de": "die-kacheln-oben", "pl": "kafelki-na-górze"}),
    "region": ("guide", {"en": "region", "de": "region", "pl": "region"}),
    "sys-updates": ("guide", {"en": "updates", "de": "updates", "pl": "aktualizacje"}),
    "mqtt": ("guide", {"en": "sensors-in-home-assistant", "de": "sensoren-in-home-assistant", "pl": "czujniki-w-home-assistant"}),
    "outside-access": ("web-app", None),
    "calendar-feed": (
        "guide",
        {
            "en": "a-calendar-that-updates-itself",
            "de": "ein-kalender-der-sich-selbst-aktualisiert",
            "pl": "kalendarz-który-aktualizuje-się-sam",
        },
    ),
    "nav-app": ("guide", {"en": "navigation-app", "de": "navigations-app", "pl": "aplikacja-nawigacyjna"}),
    "sys-online": ("guide", {"en": "online-services", "de": "online-dienste", "pl": "usługi-online"}),
    "sys-reset": ("guide", {"en": "reinstall-the-system", "de": "neuinstallation-des-systems", "pl": "zainstaluj-system-od-nowa"}),
    # what a message tells and when
    "notify-level": ("guide", {"en": "low-tank-or-battery", "de": "tank-oder-batterie-wird-knapp", "pl": "niski-zbiornik-albo-bateria"}),
    "notify-plan": ("guide", {"en": "refuel-plan", "de": "tankplan", "pl": "plan-tankowania"}),
    "notify-when": ("guide", {"en": "when-you-are-told", "de": "wann-du-bescheid-bekommst", "pl": "kiedy-cię-powiadamiamy"}),
    # pages of a car that had no (?) yet
    "invoices": ("guide", {"en": "invoices", "de": "rechnungen", "pl": "faktury"}),
    "manual": ("guide", {"en": "manual", "de": "handbuch", "pl": "instrukcja"}),
    "archive-delete": ("guide", {"en": "archive-and-delete", "de": "archivieren-und-löschen", "pl": "archiwizacja-i-usuwanie"}),
    "registration-scan": (
        "guide",
        {"en": "scan-the-registration-certificate", "de": "fahrzeugschein-scannen", "pl": "zeskanuj-dowód-rejestracyjny"},
    ),
    "vehicle-boxes": ("guide", {"en": "the-boxes-of-the-form", "de": "die-boxen-des-formulars", "pl": "pola-formularza"}),
    "coding": ("guide", {"en": "coding-control-units", "de": "coding-steuergeräte", "pl": "kodowanie-sterowniki"}),
    # connecting a car - the simple way (docs/connect.md)
    "connect": ("connect", None),
    "connect-ha": (
        "connect",
        {"en": "way-1-the-home-assistant-plugin", "de": "weg-1-das-home-assistant-plugin", "pl": "sposób-1-wtyczka-home-assistant"},
    ),
    "connect-source": (
        "connect",
        {"en": "way-2-a-plugin-from-a-source", "de": "weg-2-ein-plugin-aus-einer-quelle", "pl": "sposób-2-wtyczka-ze-źródła"},
    ),
    "connect-own": (
        "connect",
        {"en": "way-3-your-own-box-or-script", "de": "weg-3-eigene-box-oder-eigenes-skript", "pl": "sposób-3-własne-urządzenie-lub-skrypt"},
    ),
    "api": ("api", None),
    "logs": ("logs", None),
    "diagnosis": ("diagnosis", None),
    "plugins-service": ("plugins", {"en": "plugins-with-a-service", "de": "plugins-mit-dienst", "pl": "wtyczki-z-usługą"}),
    "integration-pages": (
        "integrations",
        {"en": "pages-an-integration-without-code", "de": "seiten-eine-integration-ohne-code", "pl": "strony-integracja-bez-kodu"},
    ),
    "files": ("files", None),
    "integrations": ("integrations", None),
    "plugins": ("plugins", None),
    "sources": ("sources", None),
    # the last two rows of the Get started list on Home (startlist.py): the user guide and the page for plugin authors with an AI assistant
    "user-guide": ("guide", None),
    # the notice for a browser that is too old (templates/base.html, static/embed.js): the table of the browsers on the install page
    "browser": ("install", {"en": "system-requirements", "de": "systemvoraussetzungen", "pl": "wymagania-systemowe"}),
    "plugin-ai": ("plugin-ai", None),
}


def url(lang: str, topic: str) -> str:
    """The address of the place of the manual for ``topic`` in ``lang`` (an unknown topic is a mistake in the code: ``KeyError``)."""
    page, anchors = TOPICS[topic]
    base = links.docs_url(lang, page)
    if not anchors:
        return base
    anchor = anchors.get(lang) if lang in links.DOCS_LANGUAGES else None
    return f"{base}#{anchor or anchors['en']}"
