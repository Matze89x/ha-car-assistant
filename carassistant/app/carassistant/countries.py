"""The country of the installation - ONE server-bound choice (Settings -> System -> Region) that more than one function follows: the rule of the periodic
inspection (``inspection.py``), the region of the emergency card (``emergency.py``).

Left on *automatic* it is the country of Home Assistant; without Home Assistant the country a language belongs to (German -> Germany, Polish -> Poland; English
belongs to several countries: none). The person may choose a country, or *another country* (``NONE``: no function guesses from it).
"""

from __future__ import annotations

import re

SETTING = "region.country"  # absent = automatic; a country code (``PL``); ``NONE`` = "another country: nothing is guessed"
NONE = "none"
LANGUAGE_COUNTRY = {"de": "DE", "pl": "PL"}  # a language that belongs to ONE country
CODE = re.compile(r"[A-Z]{2}")


def detected() -> str:
    """The country the app finds by itself: that of Home Assistant, else that of the language. '' = none."""
    from . import config, ha

    if ha.available():
        found = ha.country()
        if CODE.fullmatch(found or ""):
            return found
    return LANGUAGE_COUNTRY.get(config.language(), "")


def chosen() -> str:
    """What the person chose: ``""`` (automatic), a country code, or ``NONE``."""
    from . import config

    value = (config.stored_setting(SETTING) or "").strip()
    return value if value == NONE or CODE.fullmatch(value) else ""


def current() -> str:
    """The country the functions follow: the chosen one, else the detected one. '' = none."""
    value = chosen()
    if value == NONE:
        return ""
    return value or detected()
