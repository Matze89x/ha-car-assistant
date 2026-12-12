"""Poland: the official highest price of fuel at a station (``obwieszczenie`` of the Minister of Energy in the Monitor Polski).

The law of 2026 lets the minister set, for some days at a time, the price no station may ask more than. The notices are public and come from the
official API of the Sejm (no key, nothing of the person is sent); the newest one is read from its PDF. It is NOT the price of one station.
Off until it is switched on (System -> online). The zloty are also shown in euro (the average rate of the National Bank of Poland).
Whether the car is in Poland is told from its last position with a simplified outline of the country - nobody is asked for that; within a
kilometre or two of the border it can be wrong.
"""

from __future__ import annotations

import io
import json
import logging
import re
import sqlite3
import threading
import time
from dataclasses import replace
from datetime import date, timedelta

import requests

from . import db

log = logging.getLogger(__name__)

API = "https://api.sejm.gov.pl/eli/acts"
RATE_URL = "https://api.nbp.pl/api/exchangerates/rates/a/eur/?format=json"
USER_AGENT = "ha-car-assistant"
SWITCH = "pl.maxprice"
CACHE = "pl.maxprice.data"
FRESH_SECONDS = 3 * 3600
MAX_AGE_DAYS = 5  # an older notice is not shown: the rule may have ended
MAX_PDF = 2_000_000
PRODUCTS = (("e95", r"benzyny silnikowej bezołowiowej 95"), ("e98", r"benzyny silnikowej bezołowiowej 98"), ("diesel", r"oleju napędowego"))
_busy = threading.Lock()

# the outline of Poland, simplified: (latitude, longitude) clockwise from the western end of the coast; finest along Oder and Neisse
OUTLINE = (
    (53.93, 14.22), (54.02, 14.75), (54.19, 15.55), (54.45, 16.40), (54.60, 16.90), (54.78, 17.55), (54.85, 18.35), (54.62, 18.85),
    (54.40, 18.70), (54.37, 19.20), (54.46, 19.64), (54.36, 19.80), (54.42, 20.40), (54.34, 21.50), (54.33, 22.00), (54.36, 22.79),
    (54.30, 23.18), (54.15, 23.49), (53.94, 23.52), (53.60, 23.72), (53.10, 23.93), (52.70, 23.93), (52.45, 23.35), (52.25, 23.18),
    (52.08, 23.66), (51.60, 23.56), (51.50, 23.63), (51.00, 24.05), (50.83, 24.15), (50.40, 24.04), (50.15, 23.55), (49.80, 23.00),
    (49.55, 22.69), (49.35, 22.73), (49.00, 22.86), (49.09, 22.56), (49.40, 21.95), (49.43, 21.20), (49.37, 20.90), (49.30, 20.30),
    (49.18, 20.07), (49.22, 19.80), (49.40, 19.75), (49.60, 19.50), (49.52, 18.97), (49.50, 18.84), (49.68, 18.80), (49.75, 18.62),
    (49.92, 18.55), (50.00, 18.28), (49.98, 18.04), (50.10, 17.90), (50.17, 17.75), (50.32, 17.72), (50.30, 17.40), (50.45, 16.90),
    (50.22, 16.98), (50.10, 16.70), (50.40, 16.40), (50.45, 16.22), (50.66, 16.00), (50.73, 15.70), (50.80, 15.37), (50.99, 15.27),
    (50.87, 14.82), (51.01, 14.975), (51.10, 15.00), (51.155, 14.998), (51.27, 15.04), (51.36, 14.97), (51.45, 14.745), (51.55, 14.73),
    (51.67, 14.75), (51.82, 14.66), (51.95, 14.72), (52.07, 14.755), (52.25, 14.70), (52.35, 14.555), (52.50, 14.62), (52.59, 14.645),
    (52.70, 14.44), (52.84, 14.14), (53.00, 14.27), (53.26, 14.42), (53.50, 14.42), (53.70, 14.28), (53.86, 14.22),
)  # fmt: skip


def in_poland(lat: float, lon: float) -> bool:
    """Is the spot inside the outline (even-odd rule)."""
    inside = False
    for (la1, lo1), (la2, lo2) in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1], strict=True):
        if (la1 > lat) != (la2 > lat) and lon < lo1 + (lat - la1) * (lo2 - lo1) / (la2 - la1):
            inside = not inside
    return inside


def parse(text: str) -> dict[str, float]:
    """The prices with tax (zł per litre) out of the text of a notice; a product that is not found is left out."""
    flat = " ".join(text.split())
    out = {}
    for key, name in PRODUCTS:
        hit = re.search(name + r".{0,200}?powiększona o podatek od towarów i usług wynosi (\d{1,2},\d{2}) zł", flat)
        if hit:
            out[key] = float(hit.group(1).replace(",", "."))
    return out


def enabled(conn: sqlite3.Connection) -> bool:
    return db.get_setting(conn, SWITCH, "") == "1"


def cached(conn: sqlite3.Connection) -> dict | None:
    try:
        data = json.loads(db.get_setting(conn, CACHE, "") or "")
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _get(url: str, **params) -> requests.Response:
    r = requests.get(url, params=params or None, headers={"User-Agent": USER_AGENT}, timeout=12)
    r.raise_for_status()
    return r


def fetch() -> dict | None:
    """The newest notice and the rate of the euro, else None."""
    from pypdf import PdfReader

    try:
        item = _get(
            f"{API}/search", publisher="MP", year=date.today().year, title="maksymalnej ceny paliw", limit=1,
            sortBy="announcementDate", sortDir="desc",
        ).json()["items"][0]  # fmt: skip
        pdf = _get(f"{API}/MP/{int(item['year'])}/{int(item['pos'])}/text.pdf").content
        if len(pdf) > MAX_PDF:
            return None
        prices = parse("\n".join(page.extract_text() or "" for page in PdfReader(io.BytesIO(pdf)).pages[:3]))
        if not prices:
            return None
        out = {"date": str(item["announcementDate"])[:10], "prices": prices, "eur": None, "at": time.time()}
    except Exception as exc:  # the network, a changed answer, an unreadable file: nothing is shown, the next try is later
        log.warning("Polish maximum price: %s", type(exc).__name__)
        return None
    try:
        out["eur"] = float(_get(RATE_URL).json()["rates"][0]["mid"])
    except Exception as exc:  # without a rate the zloty stand alone
        log.warning("Polish maximum price, rate: %s", type(exc).__name__)
    return out


def rate(code: str, day: str) -> float | None:
    """How many zloty one unit of ``code`` cost on ``day`` (the last rate of the National Bank of Poland up to then), else None."""
    try:
        end = min(date.fromisoformat(day), date.today())
        url = f"https://api.nbp.pl/api/exchangerates/rates/a/{code.lower()}/{end - timedelta(days=10)}/{end}/?format=json"
        return float(_get(url).json()["rates"][-1]["mid"]) or None
    except Exception as exc:  # no network, an unknown currency, a date without a rate
        log.warning("Exchange rate: %s", type(exc).__name__)
        return None


def offers_zloty(conn: sqlite3.Connection, code: str) -> bool:
    """May an amount be typed in zloty: switched on, and the app counts in another money."""
    return enabled(conn) and code.upper() != "PLN"


def car_in_poland(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'position'", (vehicle_id,)).fetchone()
    try:
        return in_poland(*(float(x) for x in row["value"].split(",")))
    except (TypeError, ValueError, AttributeError):
        return False


def mark_stations(conn: sqlite3.Connection, vehicle, search: dict | None) -> dict | None:
    """Give every station of a search that stands in Poland and has no price of its own the highest price (``station.cap``); returns what the
    footnote says, None when no station got one."""
    if not search or search.get("electric") or not search.get("results"):
        return None
    found = info(conn, vehicle, anywhere=True)
    if not found:
        return None
    wanted = "diesel" if search.get("fuel") == "diesel" else "e95"
    cap = next((r for r in found["rows"] if r["key"] == wanted), None)
    if not cap:
        return None
    marked = [replace(s, cap=cap) if not s.price and in_poland(s.lat, s.lon) else s for s in search["results"]]
    search["results"] = marked
    return found if any(s.cap for s in marked) else None


def refresh() -> None:
    """Ask once and keep the answer (a failed try keeps the old one and waits an hour)."""
    if not _busy.acquire(blocking=False):
        return
    try:
        data = fetch()
        with db.tx() as conn:
            if data is None:
                data = {**(cached(conn) or {}), "at": time.time() - FRESH_SECONDS + 3600}
            db.set_setting(conn, CACHE, json.dumps(data))
    finally:
        _busy.release()


def kick() -> None:
    threading.Thread(target=refresh, daemon=True).start()


def info(conn: sqlite3.Connection, vehicle, home_country: str = "", today: date | None = None, anywhere: bool = False) -> dict | None:
    """(``anywhere``: without asking where the car is - for a list of stations, each of which has its own place.)

    What a page of this car shows, else None: switched on, the car takes petrol or diesel, it is in Poland (without a position: the installation
    is) and the newest notice is recent. A stale answer is asked anew in the background."""
    if not enabled(conn):
        return None
    fuels = {v for v in (vehicle["fuel_type"], vehicle["fuel2_type"]) if v in ("petrol", "diesel")}
    if not fuels:
        return None
    row = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'position'", (vehicle["id"],)).fetchone()
    try:
        lat, lon = (float(x) for x in row["value"].split(","))
        here = in_poland(lat, lon)
    except (TypeError, ValueError, AttributeError):
        here = home_country.upper() == "PL"
    if not (here or anywhere):
        return None
    data = cached(conn)
    if data is None or time.time() - data.get("at", 0) > FRESH_SECONDS:
        kick()
    if not data or not data.get("prices"):
        return None
    day = date.fromisoformat(data["date"])
    if (today or date.today()) - day > timedelta(days=MAX_AGE_DAYS):
        return None
    wanted = [k for k in ("e95", "e98", "diesel") if ("diesel" if k == "diesel" else "petrol") in fuels]
    rate = data.get("eur")
    rows = [{"key": k, "zl": data["prices"][k], "eur": data["prices"][k] / rate if rate else None} for k in wanted if k in data["prices"]]
    return {"date": day, "rows": rows} if rows else None
