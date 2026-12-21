"""What the dashboard tiles say about what is coming: the AdBlue the car reports (instead of the plan's estimate), the days until the next refuel and the
kilometres of a year at the car's own pace. Nothing here is stored."""

from __future__ import annotations

import math
import re
from datetime import UTC, datetime

from . import status

ADBLUE = re.compile(r"\bad[\s-]?blue|reduktionsmittel|harnstoff(?:[\s-]?lösung)?|reductant|\burea\b", re.I)  # the exhaust fluid of a diesel
# what may stand next to it in a job that is about the fluid ALONE (top it up, check its level) - any other word makes it another job (its filter, its pump,
# an oil change done with it), which keeps its own name
_WITH_IT = (  # English, German, French, Polish
    "add check def diesel exhaust fill fluid l level liquid refill scr solution tank top up",
    "auffüllen befüllen füllen füllstand kontrollieren nachfüllen nachfüllung prüfen stand tanken",
    "appoint contrôle contrôler d de du faire le niveau remplir remplissage réservoir urée vérifier",
    "dolewka kontrola mocznika płyn płynu poziom roztwór sprawdzenie sprawdzić uzupełnić uzupełnienie zbiornik",
)
WITH_IT = frozenset(word for line in _WITH_IT for word in line.split())
REFUEL_AHEAD = 90  # days: further out it is no forecast (a car that hardly moves would "need fuel" in years)


def only_adblue(title: str | None) -> bool:
    """Is this job of the plan the exhaust fluid and nothing else?"""
    rest, found = ADBLUE.subn(" ", title or "")
    return bool(found) and all(word in WITH_IT for word in re.findall(r"[^\W\d_]+", rest.casefold()))


def short_job(title: str) -> str:
    """The name of a job as a tile says it: the exhaust fluid is AdBlue (its long name broke apart in a half-wide tile)."""
    return "AdBlue" if only_adblue(title) else title


def _num(live: status.Live, key: str) -> float | None:
    try:
        value = float(live.get(key, (None, None))[0])
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None  # ("nan" or "inf", from a restored file, is no figure)


def adblue(work: dict | None, live: status.Live, warn_km: float) -> dict | None:
    """For the Workshop tile when the AdBlue job comes first and the car reports its level or range: what the CAR says, with its own colour."""
    if not work or not work.get("shown") or not only_adblue(work["shown"][0].title):
        return None
    pct, km = _num(live, "adblue_level_pct"), _num(live, "adblue_range_km")
    if pct is None and km is None:
        return None
    if km is not None:
        tone = "" if km > warn_km else ("over" if km <= warn_km / 3 else "soon")
    else:  # only the level: the same limits as the warning bar
        tone = "over" if pct <= 5 else "soon" if pct <= 15 else ""
    return {"pct": None if pct is None else max(0, min(100, round(pct))), "km": km, "tone": tone}


def fresh_range(live: status.Live, days: int = 3) -> float | None:
    """The range the car reported, only while it is news: a forecast from a week-old tank would be a wrong one."""
    when = live.get("range_km", (None, None))[1]
    if not when or (datetime.now(UTC) - when).total_seconds() > days * 86400:
        return None
    return _num(live, "range_km")


def refuel_days(range_km: float | None, per_day: float | None) -> int | None:
    """Days until the tank is empty at the car's own pace (0: it is empty); None without either figure or further out than :data:`REFUEL_AHEAD`."""
    if range_km is None or range_km < 0 or not per_day:
        return None
    days = int(range_km / per_day)
    return days if days <= REFUEL_AHEAD else None


def km_year(per_day: float | None) -> int | None:
    """The kilometres of a year at the pace of the last months, to the nearest hundred."""
    return int(round(per_day * 365, -2)) if per_day else None
