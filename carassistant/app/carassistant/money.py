"""Money of the country the car stands in: which currency is spent there and what it is worth in the app's own.

The country is told from the car's last position with simplified outlines (``countries_money.json``, made from the public-domain map of
Natural Earth) - nobody is asked for it; within a few kilometres of a border it can be wrong, so the currency can always be chosen by hand.
The rates are the average rates of the National Bank of Poland (one request per date, the date is all that is sent). Both only while the
permission to load from the internet is given (plprices.enabled).
"""

from __future__ import annotations

import json
import logging
import sqlite3
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import requests

from . import plprices, units

log = logging.getLogger(__name__)

RATES_URL = "https://api.nbp.pl/api/exchangerates/tables/a"
COAST = 0.15  # degrees: how far outside an outline a spot still belongs to it
FIRST = ("EUR", "GBP", "USD", "CHF", "PLN", "CZK")  # the order of the list after the local and the own money
# the countries the app serves, with their money (the outlines of countries_money.json are made from the same list)
LANDS = {
    iso: code
    for code, isos in {
        "EUR": "AT BE BG HR CY EE FI FR DE GR IE IT LV LT LU MT NL PT SK SI ES ME XK AD MC SM VA",
        "USD": "US PR", "GBP": "GB IM JE GG", "CHF": "CH LI", "PLN": "PL", "CZK": "CZ", "SEK": "SE", "NOK": "NO",
        "DKK": "DK FO GL", "HUF": "HU", "RON": "RO", "TRY": "TR", "CAD": "CA", "AUD": "AU", "NZD": "NZ", "JPY": "JP",
    }.items()
    for iso in isos.split()
}  # fmt: skip
# where the prices of a country's source can be looked at
SOURCE_URLS = {
    "DE": "https://creativecommons.tankerkoenig.de",
    "AT": "https://www.spritpreisrechner.at",
    "FR": "https://data.economie.gouv.fr/explore/dataset/prix-des-carburants-en-france-flux-instantane-v2/",
    "PL": "https://api.sejm.gov.pl",
    "GB": "https://www.gov.uk/guidance/access-fuel-price-data",
}
# (price per litre, total) as they look in the money - the examples in the empty fields
EXAMPLES = {
    "EUR": ("1.679", "70"), "USD": ("0.95", "45"), "GBP": ("1.429", "60"), "CHF": ("1.789", "75"), "PLN": ("6.59", "300"),
    "CZK": ("36.9", "1500"), "SEK": ("17.49", "750"), "NOK": ("21.59", "900"), "DKK": ("14.29", "600"), "HUF": ("599", "25000"),
    "RON": ("7.49", "320"), "TRY": ("52.5", "2200"), "CAD": ("1.55", "65"), "AUD": ("1.85", "80"), "NZD": ("2.65", "110"),
    "JPY": ("175", "7000"),
}  # fmt: skip


@lru_cache(maxsize=1)
def _outlines() -> list[tuple[str, tuple[float, float, float, float], list[float]]]:
    data = json.loads((Path(__file__).parent / "countries_money.json").read_text(encoding="utf-8"))
    return [(code, (min(r[0::2]), min(r[1::2]), max(r[0::2]), max(r[1::2])), r) for code, rings in data.items() for r in rings]


def at(lat: float, lon: float) -> str | None:
    """The currency spent at a spot; None where the app knows none."""
    if plprices.in_poland(lat, lon):  # (the finer outline of Poland decides along its borders)
        return "PLN"
    for code, (west, south, east, north), ring in _outlines():
        if not (west <= lon <= east and south <= lat <= north):
            continue
        inside = False
        x1, y1 = ring[-2], ring[-1]
        for i in range(0, len(ring), 2):
            x2, y2 = ring[i], ring[i + 1]
            if (y1 > lat) != (y2 > lat) and lon < x1 + (lat - y1) * (x2 - x1) / (y2 - y1):
                inside = not inside
            x1, y1 = x2, y2
        if inside:
            return None if code == "PLN" else code
    # the simplified coast cuts off harbour towns: the nearest outline within about 15 km still counts
    near = min(
        ((x - lon) ** 2 + (y - lat) ** 2, code) for code, _box, ring in _outlines() for x, y in zip(ring[0::2], ring[1::2], strict=True)
    )
    return near[1] if near[0] <= COAST**2 and near[1] != "PLN" else None


def of_car(conn: sqlite3.Connection, vehicle_id: int) -> str | None:
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'position'", (vehicle_id,)).fetchone()
    try:
        return at(*(float(x) for x in row["value"].split(",")))
    except (TypeError, ValueError, AttributeError):
        return None


def label(code: str) -> str:
    """The symbol, or the code where several currencies share the symbol (kr, $)."""
    symbol = units.CURRENCY[code][0]
    return code if sum(1 for _c, s, _a in units.CURRENCIES if s == symbol) > 1 else symbol


def choices(home: str, local: str | None) -> list[dict]:
    """What a price field offers: the own money (value ""), then the local one and all others."""
    codes = [home, *([local] if local else []), *FIRST, *(c for c, _s, _a in units.CURRENCIES)]
    return [
        {"code": c, "value": "" if c == home else c, "label": label(c), "price": EXAMPLES[c][0], "total": EXAMPLES[c][1]}
        for c in dict.fromkeys(codes)
    ]


def table(day: str) -> dict[str, float] | None:
    """What one unit of each currency cost in zloty on ``day`` (the last table up to then), else None."""
    try:
        end = min(date.fromisoformat(day), date.today())
        url = f"{RATES_URL}/{end - timedelta(days=10)}/{end}/"
        r = requests.get(url, params={"format": "json"}, headers={"User-Agent": plprices.USER_AGENT}, timeout=12)
        r.raise_for_status()
        return {"PLN": 1.0, **{x["code"]: float(x["mid"]) for x in r.json()[-1]["rates"]}}
    except Exception as exc:  # no network, a date without a table
        log.warning("Exchange rates: %s", type(exc).__name__)
        return None


def rate(home: str, paid: str, day: str) -> float | None:
    """What one unit of ``paid`` was worth in ``home`` on ``day``, else None."""
    found = table(day)
    if not found or not found.get(paid) or not found.get(home):
        return None
    return found[paid] / found[home]
