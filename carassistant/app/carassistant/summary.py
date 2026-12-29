"""Derived values: current odometer, due dates, maintenance status, per-vehicle summary and attention list."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from itertools import pairwise

from . import modules, rights, trips

SOON_DAYS = 30
CONTRACT_SOON_DAYS = 61  # the end of a contract (an appointment of the kind ``contract``) is coming two months ahead: the time to look for a new one or to give notice
SOON_KM = 1000
LATE_DAYS = 30  # overdue for longer than this: set back behind everything that is coming (see ``due_tier``)
SHOWN_DUE = 3  # what a tile of due things shows at most
DEEP_DUE = 6  # ... and what it shows when the person chose the detailed level (the widget setting "Amount of information")


def deep_count(choice: str) -> int | None:
    """The number of rows of the detailed level a person chose in a tile's settings: ``auto`` = ``DEEP_DUE``, ``all`` = every one (None)."""
    if choice == "all":
        return None
    return int(choice) if choice.isdigit() else DEEP_DUE


DEFAULT_KM_PER_DAY = (
    40.0  # about 14,600 km a year: the pace a job in kilometres is turned into days by while the car's own readings are too few to say
)
RATE_DAYS = 180  # how far back the pace of the car is taken from
RATE_MIN_DAYS = 14  # readings closer together than this say nothing about a pace


def today() -> date:
    return date.today()


def age_years(since: str | None, now: date | None = None) -> float | None:
    """The age of a car in years from the day it was first registered (or built); None without a day that can be read or with one still to come."""
    try:
        start = date.fromisoformat(str(since or "")[:10])
    except ValueError:
        return None
    day = now or today()
    if day < start:
        return None
    years = day.year - start.year - ((day.month, day.day) < (start.month, start.day))  # whole years are reached ON the day
    last, after = add_months(start, 12 * years), add_months(start, 12 * (years + 1))
    return years + (day - last).days / (after - last).days


def add_months(d: date, months: int) -> date:
    month_index = d.month - 1 + months
    year, month = d.year + month_index // 12, month_index % 12 + 1
    # clamp the day (e.g. 31 Jan + 1 month -> 28/29 Feb)
    for day in (d.day, 30, 29, 28):
        try:
            return date(year, month, day)
        except ValueError:
            continue
    raise AssertionError("unreachable")


def current_odometer(conn: sqlite3.Connection, vehicle_id: int) -> int | None:
    """Highest known odometer value across all records (odometer is the most reliable ordering key)."""
    row = conn.execute(
        """
        SELECT MAX(v) AS km FROM (
            SELECT MAX(odometer_km) AS v FROM odometer WHERE vehicle_id = :v
            UNION ALL SELECT MAX(odometer_km) FROM fuel WHERE vehicle_id = :v
            UNION ALL SELECT MAX(odometer_km) FROM service WHERE vehicle_id = :v
            UNION ALL SELECT MAX(odometer_km) FROM mods WHERE vehicle_id = :v
            UNION ALL SELECT MAX(end_km) FROM trips WHERE vehicle_id = :v
        )
        """,
        {"v": vehicle_id},
    ).fetchone()
    return int(row["km"]) if row and row["km"] is not None else None


def recent_odometer(conn: sqlite3.Connection, vehicle_id: int, now: datetime | None = None) -> int | None:
    """The odometer for an entry the app makes by itself (a noticed refuel or charge): the current value only while a reading of the last two
    days stands behind it. An older one is not where the car is now, and a wrong mileage spoils the consumption."""
    now = now or datetime.now(UTC)
    since = (now - timedelta(days=2)).astimezone().date().isoformat()
    seen = conn.execute(
        "SELECT value, ts FROM plugin_state WHERE vehicle_id = ? AND addon_id = '' AND grp = 'odometer' AND name = 'seen'", (vehicle_id,)
    ).fetchone()
    current = current_odometer(conn, vehicle_id)
    fresh = bool(seen and (seen["ts"] or "")[:10] >= since and current is not None and abs(int(seen["value"]) - current) <= 5)
    for sql in (
        "SELECT 1 FROM odometer WHERE vehicle_id = ? AND date >= ?",
        "SELECT 1 FROM fuel WHERE vehicle_id = ? AND odometer_km IS NOT NULL AND date >= ?",
        "SELECT 1 FROM service WHERE vehicle_id = ? AND odometer_km IS NOT NULL AND date >= ?",
        f"SELECT 1 FROM trips WHERE vehicle_id = ? AND end_km IS NOT NULL AND {trips.TRIP_END_DAY} >= ?",
    ):
        fresh = fresh or conn.execute(sql, (vehicle_id, since)).fetchone() is not None
    return current if fresh else None


MAX_JUMP_KM = 100_000  # since the last reading a car does not drive more than this


def outliers(values: list[int]) -> set[int]:
    """The indexes of the values that break an otherwise rising order (``values`` oldest first): everything that is not part of the longest
    non-decreasing run. Where several runs are equally long the most compact one is kept (the smallest span from its first to its last value, then the
    lower numbers), so the typo is found and only the typo: 52000, 520000, 52500 flags the 520000, 52000, 5200, 52500 flags the 5200, and of two
    readings that contradict each other (4300 followed by 4100) the higher is the odd one - it is the one that does harm, it would stay the highest.

    A history that is in order - nearly every car's - has none and costs one pass. Otherwise the run is searched in ``n log n``: for every value the best run
    that ends in a value not higher than it (the longest; of equal length the one that began highest, i.e. the most compact; of those the earliest) is asked of a
    Fenwick tree over the ranks of the values. (The plain search compared every reading with every earlier one: 30 ms for some hundred readings on every view of
    the list and of the overview of a car. ``tests/test_receipt.py`` checks this one against that one on thousands of random lists.)"""
    n = len(values)
    if all(a <= b for a, b in pairwise(values)):
        return set()
    rank = {v: i + 1 for i, v in enumerate(sorted(set(values)))}
    size = len(rank)
    tree: list[tuple[int, int, int] | None] = [None] * (
        size + 1
    )  # per prefix of the ranks: the best (length, start, -index) of a run that ends there
    best_len = [1] * n
    best_start = list(values)
    parent = [-1] * n
    for i, value in enumerate(values):
        best = None
        k = rank[value]
        while k > 0:  # the best run that ends in a value <= this one
            held = tree[k]
            if held is not None and (best is None or held > best):
                best = held
            k -= k & -k
        if best is not None:
            best_len[i], best_start[i], parent[i] = best[0] + 1, best[1], -best[2]
        entry = (best_len[i], best_start[i], -i)
        k = rank[value]
        while k <= size:
            held = tree[k]
            if held is None or entry > held:
                tree[k] = entry
            k += k & -k
    top = max(best_len)
    end = min((i for i in range(n) if best_len[i] == top), key=lambda i: (values[i] - best_start[i], values[i], -i))
    keep: set[int] = set()
    while end != -1:
        keep.add(end)
        end = parent[end]
    return set(range(n)) - keep


ODOMETER_SOURCES = (
    ("odometer", "SELECT id, date, odometer_km AS km, source FROM odometer WHERE vehicle_id = ?"),
    ("fuel", "SELECT id, date, odometer_km AS km, NULL AS source FROM fuel WHERE vehicle_id = ? AND odometer_km IS NOT NULL"),
    ("service", "SELECT id, date, odometer_km AS km, NULL AS source FROM service WHERE vehicle_id = ? AND odometer_km IS NOT NULL"),
    ("mods", "SELECT id, date, odometer_km AS km, NULL AS source FROM mods WHERE vehicle_id = ? AND odometer_km IS NOT NULL"),
    ("trips", f"SELECT id, {trips.TRIP_END_DAY} AS date, end_km AS km, source FROM trips WHERE vehicle_id = ? AND end_km IS NOT NULL"),
)


def odometer_readings(conn: sqlite3.Connection, vehicle_id: int, limit: int = 800) -> list[dict]:
    """Every odometer value of the car in one list, newest first: the plain readings and the ones inside fill-ups, service entries, modifications and
    trips. A reading that does not fit the order of the others (a typo, a click on the wrong number) carries ``odd``: ``lower`` or ``higher``
    than the readings around it."""
    rows: list[dict] = []
    hidden = rights.hidden_modules(conn, vehicle_id)  # (the names of the sources are those of the functions; nothing away from a request)
    for kind, sql in ODOMETER_SOURCES:
        if kind in hidden:
            continue
        # only the newest ``limit`` of each source can be among the newest ``limit`` of all: a car that reports its counter every few minutes has
        # thousands of readings, and this runs for every page that shows the counter
        for r in conn.execute(f"{sql} ORDER BY date DESC, km DESC LIMIT {int(limit)}", (vehicle_id,)):
            rows.append({"kind": kind, "id": r["id"], "date": r["date"], "km": int(r["km"]), "source": r["source"]})
    rows.sort(key=lambda r: (r["date"], r["km"]))
    rows = rows[-limit:]
    bad = outliers([r["km"] for r in rows])
    for i, r in enumerate(rows):
        r["odd"] = ""
        if i in bad:
            before = [x["km"] for j, x in enumerate(rows[:i]) if j not in bad]
            r["odd"] = "lower" if before and r["km"] < max(before) else "higher"
    return list(reversed(rows))


def odometer_months(readings: list[dict], names: list[str]) -> list[dict]:
    """The readings (newest first) in months, the newest month first. Each month has its ``title`` (``names``: the twelve month names), its ``rows``, ``n``
    readings, how many of them are ``odd``, and the kilometres ``driven`` in it: its highest sound reading minus the highest one before it (for the oldest
    month: minus its own lowest). ``pct`` sets that against the busiest month - the bar of the month."""
    order: list[str] = []
    groups: dict[str, list[dict]] = {}
    for r in readings:
        key = str(r["date"])[:7]
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(r)
    top: int | None = None  # the highest sound reading so far, counted from the oldest month on
    months: list[dict] = []
    for key in reversed(order):
        rows = groups[key]
        sound = [r["km"] for r in rows if not r["odd"]]
        driven: int | None = None
        if sound:
            driven = max(max(sound) - (min(sound) if top is None else top), 0)
            top = max(sound) if top is None else max(top, max(sound))
        try:
            title = f"{names[int(key[5:7]) - 1]} {key[:4]}"
        except (ValueError, IndexError):
            title = key
        months.append(
            {"key": key, "title": title, "rows": rows, "n": len(rows), "odd_n": sum(1 for r in rows if r["odd"]), "driven": driven}
        )
    busiest = max((m["driven"] or 0 for m in months), default=0)
    for m in months:
        m["pct"] = max(round(100 * (m["driven"] or 0) / busiest), 3 if m["driven"] else 0) if busiest else 0
    return list(reversed(months))


def odometer_chart(readings: list[dict], names: list[str], width: int = 600, height: int = 72) -> dict | None:
    """The small chart above the list: the odometer over time as an area and a line in a ``width`` x ``height`` box (the sound readings, the highest of a
    day), a vertical mark (``odd``: its x) for every reading that does not fit, and the first and the last month in words. None while there are fewer than
    two days to draw."""
    sound = [r for r in readings if not r["odd"]]
    top_of_day: dict[int, int] = {}
    for r in sound:
        try:
            day = date.fromisoformat(str(r["date"])).toordinal()
        except ValueError:
            continue
        top_of_day[day] = max(top_of_day.get(day, 0), r["km"])
    if len(top_of_day) < 2:
        return None
    days = sorted(top_of_day)
    first, last = days[0], days[-1]
    if len(days) > 160:  # a long history: every n-th day is enough for a line this small (the last one always)
        step = len(days) / 160
        days = sorted({days[int(i * step)] for i in range(160)} | {last})
    lo, hi = min(top_of_day[d] for d in days), max(top_of_day[d] for d in days)
    span, pad = max(hi - lo, 1), 4

    def x_of(day: int) -> float:
        return round((min(max(day, first), last) - first) / (last - first) * width, 1)

    points = [(x_of(d), round(pad + (hi - top_of_day[d]) / span * (height - 2 * pad), 1)) for d in days]
    line = "M" + " L".join(f"{x:g} {y:g}" for x, y in points)
    area = f"{line} L{points[-1][0]:g} {height} L{points[0][0]:g} {height} Z"
    odd: list[float] = []
    for r in readings:
        if r["odd"]:
            try:
                odd.append(x_of(date.fromisoformat(str(r["date"])).toordinal()))
            except ValueError:
                continue

    def word(ordinal: int) -> str:
        d = date.fromordinal(ordinal)
        return f"{names[d.month - 1]} {d.year}"

    return {"w": width, "h": height, "line": line, "area": area, "odd": sorted(set(odd)), "first": word(first), "last": word(last)}


def _read_by_the_app(conn: sqlite3.Connection, vehicle_id: int, name: str) -> bool:
    """Does a plugin the app runs itself - one that reads Home Assistant (``bridge``) or an address (``connector``) - report the odometer of this car?
    Such a plugin has no key, so the key test cannot find it: it is the plugin of this car that carries that name, is on, and still delivers the
    odometer (an entity is chosen for it / its map names ``odometer_km``)."""
    for row in conn.execute(
        "SELECT id, addon_id, manifest FROM vehicle_addons WHERE vehicle_id = ? AND active = 1 "
        "AND (manifest LIKE '%\"bridge\"%' OR manifest LIKE '%\"connector\"%')",  # (the manifest of any other plugin is not even read)
        (vehicle_id,),
    ):
        try:
            manifest = json.loads(row["manifest"])
        except ValueError:
            continue
        if not isinstance(manifest, dict) or str(manifest.get("name") or row["addon_id"])[:56] != name:
            continue  # (the name is cut like the one in the reading: api: + 56 letters)
        if (
            manifest.get("bridge")
            and conn.execute("SELECT 1 FROM ha_bindings WHERE addon_pk = ? AND slot = 'odometer_km'", (row["id"],)).fetchone()
        ):
            return True
        spec = manifest.get("connector")
        if isinstance(spec, dict) and any(isinstance(m, dict) and m.get("field") == "odometer_km" for m in spec.get("map") or ()):
            return True
    return False


def odometer_from_car(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    """True while the latest odometer reading came from the car (a plugin, a Home Assistant entity) and not from a person - **and that source still
    exists**: then the figure is shown, not edited, and the dashboard has no odometer of its own (the widget shows it). A plugin that is removed (its
    key goes with it), or an entity that is no longer set, gives the odometer back to the person; the last reading stays as it was."""
    row = conn.execute("SELECT source FROM odometer WHERE vehicle_id = ? ORDER BY date DESC, id DESC LIMIT 1", (vehicle_id,)).fetchone()
    if not row or row["source"] == "manual":
        return False
    source = row["source"]
    if source.startswith("api:"):  # the name of the key of the plugin, cut to the length the reading keeps (api: + 56)
        keyed = conn.execute(
            "SELECT 1 FROM api_tokens WHERE substr(name, 1, 56) = ? AND (vehicle_id = ? OR vehicle_id IS NULL) LIMIT 1",
            (source[4:], vehicle_id),
        ).fetchone()
        return keyed is not None or _read_by_the_app(conn, vehicle_id, source[4:])
    return (
        source != "ha"
    )  # "ha": a reading of the removed card of Home Assistant entities - nothing reads it any more, so it can be edited; any other source this version does not know: shown, not edited


def add_odometer(conn: sqlite3.Connection, vehicle_id: int, km: int, when: str | None = None, source: str = "manual") -> None:
    conn.execute(
        "INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES(?, ?, ?, ?)",
        (vehicle_id, when or today().isoformat(), km, source),
    )


def record_odometer(conn: sqlite3.Connection, vehicle_id: int, km: int, source: str, day: str | None = None) -> None:
    """Automatic readings (plugin, Home Assistant): one row per day and source holding the day's highest value.

    A car that reports every few seconds therefore adds one row a day, not one per kilometre."""
    day = day or today().isoformat()  # (a reading measured days ago is written on the day it was measured)
    newest = conn.execute("SELECT MAX(date) AS d FROM odometer WHERE vehicle_id = ? AND source = 'manual'", (vehicle_id,)).fetchone()["d"]
    if newest and day < newest:
        day = newest  # (a figure typed by a person stays the newest row: the car's late reading is not written before it)
    row = conn.execute(
        "SELECT id FROM odometer WHERE vehicle_id = ? AND date = ? AND source = ? ORDER BY id DESC LIMIT 1", (vehicle_id, day, source)
    ).fetchone()
    if row:
        conn.execute("UPDATE odometer SET odometer_km = MAX(odometer_km, ?) WHERE id = ?", (km, row["id"]))
    else:
        add_odometer(conn, vehicle_id, km, day, source)


@dataclass
class DueInfo:
    status: str  # ok | soon | overdue | unknown
    days_left: int | None = None
    km_left: int | None = None
    due_date: date | None = None
    due_km: int | None = None


def _status(days_left: int | None, km_left: int | None, soon_days: int = SOON_DAYS) -> str:
    candidates = []
    if days_left is not None:
        candidates.append("overdue" if days_left < 0 else "soon" if days_left <= soon_days else "ok")
    if km_left is not None:
        candidates.append("overdue" if km_left < 0 else "soon" if km_left <= SOON_KM else "ok")
    if not candidates:
        return "unknown"
    for level in ("overdue", "soon", "ok"):
        if level in candidates:
            return level
    return "unknown"


def appointment_due(row: sqlite3.Row, ref: date | None = None) -> DueInfo:
    ref = ref or today()
    due = date.fromisoformat(row["due_date"])
    days = (due - ref).days
    return DueInfo(_status(days, None, CONTRACT_SOON_DAYS if row["kind"] == "contract" else SOON_DAYS), days_left=days, due_date=due)


def service_index(conn: sqlite3.Connection, vehicle_id: int) -> list[tuple[str, int | None, str]]:
    """The service book of one car, newest first, with the lower-case search text of each entry (read once per page)."""
    return [
        (r["date"], r["odometer_km"], f"{r['title']} {r['notes'] or ''}".lower())
        for r in conn.execute(
            "SELECT date, odometer_km, title, notes FROM service WHERE vehicle_id = ? ORDER BY date DESC, id DESC", (vehicle_id,)
        )
    ]


def task_last(
    conn: sqlite3.Connection, vehicle_id: int, task: sqlite3.Row, index: list[tuple[str, int | None, str]] | None = None
) -> tuple[str | None, int | None]:
    """Latest completion: manual ``last_*`` fields or the newest service-book entry that matches a keyword.

    Pass ``index`` (from :func:`service_index`) when checking several tasks of one car, so the book is read once."""
    best_date, best_km = task["last_date"], task["last_km"]
    keywords = [k.strip().lower() for k in (task["keywords"] or "").split(",") if k.strip()]
    if keywords:
        for date_, km, haystack in index if index is not None else service_index(conn, vehicle_id):
            if any(k in haystack for k in keywords):
                if best_date is None or date_ >= best_date:
                    best_date, best_km = date_, km if km is not None else best_km
                break
    return best_date, best_km


def task_in_book(conn: sqlite3.Connection, vehicle_id: int, task: sqlite3.Row, day: str) -> bool:
    """Does the service book already have an entry of ``day`` that counts for this job? It names one of the job's keywords (the way :func:`task_last` reads the
    book) or carries the title of the job. A second line for the same work would only be a copy of it."""
    keywords = [k.strip().lower() for k in (task["keywords"] or "").split(",") if k.strip()]
    title = (task["title"] or "").strip().lower()
    for row in conn.execute("SELECT title, notes FROM service WHERE vehicle_id = ? AND date = ?", (vehicle_id, day)):
        name = (row["title"] or "").strip().lower()
        if (title and name == title) or any(k in f"{name} {(row['notes'] or '').lower()}" for k in keywords):
            return True
    return False


def mark_task_done(conn: sqlite3.Connection, vehicle_id: int, task_id: int, typed_km: int | None = None) -> bool:
    """A job is done: today's date and the odometer (or the km given, in base units) become its last completion - and the service book gets a line for it,
    ALWAYS (owner's order 2026-12-05). Only when the book has an entry of today that counts for this job already (a visit entered first, or the second
    press of the day) is that entry the line and no second one is written. False when the job does not exist for this vehicle."""
    from . import entities

    odo = current_odometer(conn, vehicle_id)
    today_text = today().isoformat()
    conn.execute(
        "UPDATE tasks SET last_date = ?, last_km = COALESCE(?, ?, last_km) WHERE id = ? AND vehicle_id = ?",
        (today_text, typed_km, odo, task_id, vehicle_id),
    )
    job = conn.execute("SELECT * FROM tasks WHERE id = ? AND vehicle_id = ?", (task_id, vehicle_id)).fetchone()
    if job is None:
        return False
    if not task_in_book(conn, vehicle_id, job, today_text):
        entities.insert(  # no cost and no workshop: the person adds them to the line when there are some
            conn,
            entities.SERVICE,
            vehicle_id,
            {"date": today_text, "odometer_km": typed_km if typed_km is not None else odo, "title": job["title"]},
        )
    return True


def task_due(
    conn: sqlite3.Connection,
    vehicle_id: int,
    task: sqlite3.Row,
    odometer: int | None,
    ref: date | None = None,
    index: list[tuple[str, int | None, str]] | None = None,
) -> DueInfo:
    ref = ref or today()
    last_date, last_km = task_last(conn, vehicle_id, task, index)
    return _task_status(task, last_date, last_km, odometer, ref)


def _task_status(task: sqlite3.Row, last_date: str | None, last_km: int | None, odometer: int | None, ref: date) -> DueInfo:
    due_date = due_km = days_left = km_left = None
    if task["interval_months"] and last_date:
        due_date = add_months(date.fromisoformat(last_date), task["interval_months"])
        days_left = (due_date - ref).days
    if task["interval_km"] and last_km is not None:
        due_km = last_km + task["interval_km"]
        if odometer is not None:
            km_left = due_km - odometer
    return DueInfo(_status(days_left, km_left), days_left, km_left, due_date, due_km)


@dataclass
class Attention:
    kind: str  # appointment | task
    severity: str  # soon | overdue
    title: str
    days_left: int | None = None
    km_left: int | None = None
    item_id: int | None = None
    appt_kind: str | None = None  # of an appointment: what it is (inspection, insurance ...)
    due_date: str | None = (
        None  # the day it is due (ISO text) and the odometer reading it is due at: they name THIS occasion - a date that was moved or a job that was done
    )
    due_km: int | None = (
        None  # again is another one, and the reminders remember what they told by it (the number of a row can be used again after it was deleted)
    )


def attention_items(conn: sqlite3.Connection, vehicle_id: int, ref: date | None = None) -> list[Attention]:
    ref = ref or today()
    off = modules.disabled(conn, vehicle_id)  # a function that is switched off raises no hint and costs no query
    odo = current_odometer(conn, vehicle_id)
    items: list[Attention] = []
    if "appointments" not in off:
        for row in conn.execute("SELECT * FROM appointments WHERE vehicle_id = ? AND done = 0", (vehicle_id,)):
            info = appointment_due(row, ref)
            if info.status in ("soon", "overdue"):
                items.append(
                    Attention("appointment", info.status, row["title"], info.days_left, None, row["id"], row["kind"], row["due_date"])
                )
    if "tasks" not in off:
        index = service_index(conn, vehicle_id)
        for row in conn.execute("SELECT * FROM tasks WHERE vehicle_id = ? AND muted = 0", (vehicle_id,)):
            info = task_due(conn, vehicle_id, row, odo, ref, index)
            if info.status in ("soon", "overdue"):
                due = info.due_date.isoformat() if info.due_date else None
                items.append(Attention("task", info.status, row["title"], info.days_left, info.km_left, row["id"], None, due, info.due_km))
    items.sort(key=lambda a: (a.severity != "overdue", a.days_left if a.days_left is not None else 10**6))
    return items


def next_inspection(conn: sqlite3.Connection, vehicle_id: int, ref: date | None = None) -> sqlite3.Row | None:
    """Next open appointment of kind ``inspection`` (TÜV / MOT / HU)."""
    if "appointments" in modules.disabled(conn, vehicle_id):
        return None
    return conn.execute(
        "SELECT * FROM appointments WHERE vehicle_id = ? AND kind = 'inspection' AND done = 0 ORDER BY due_date ASC LIMIT 1",
        (vehicle_id,),
    ).fetchone()


def inspection_estimate(first_reg: str | None, ref: date | None = None, country: str | None = None) -> date | None:
    """Next inspection derived from the first registration by the rule of the country (``inspection.RULES``: Germany first after 3 years, then every 2; Poland 3,
    5, then every year; Great Britain 3, then every year ...). A guide only - an appointment entered by the user always wins. None where the country has no rule."""
    from . import inspection

    return inspection.estimate(first_reg, country, ref or today())


def next_service_km(conn: sqlite3.Connection, vehicle_id: int, odometer: int | None) -> dict | None:
    """The task that is due first by kilometres: ``km_left`` (negative = overdue), its ``title`` and how much of its interval is used (``pct``, 0-100)."""
    if odometer is None or "tasks" in modules.disabled(conn, vehicle_id):
        return None
    index = service_index(conn, vehicle_id)
    best = None
    for task in conn.execute("SELECT * FROM tasks WHERE vehicle_id = ? AND interval_km IS NOT NULL AND interval_km > 0", (vehicle_id,)):
        _, last_km = task_last(conn, vehicle_id, task, index)
        if last_km is None:
            continue
        left = last_km + task["interval_km"] - odometer
        if best is None or left < best["km_left"]:
            used = (odometer - last_km) / task["interval_km"]
            best = {"title": task["title"], "km_left": left, "pct": max(0, min(100, round(used * 100)))}
    return best


@dataclass
class DueItem:
    """One line of a tile of due things (Appointments, Workshop). ``when`` is the number of days until it is due (negative: overdue) - for a job that is
    measured in kilometres the days those kilometres take at the car's pace - so that days and kilometres stand in ONE order."""

    id: int
    title: str
    status: str  # ok | soon | overdue
    when: float
    days_left: int | None = None
    km_left: int | None = None
    due_date: str | None = None  # an appointment: its day
    pct: int | None = None  # a job: how much of its interval is used
    lead: str = "days"  # a job: what limits first - days | km
    month_only: bool = False


def due_tier(item: DueItem) -> int:
    """Where a due thing stands: 0 coming (due within the next ``SOON_DAYS`` days), 1 overdue but not for long, 2 further ahead, 3 overdue for longer than
    ``LATE_DAYS``. What is coming comes first; what has been late for a long time is set back - it is still there, in the last place."""
    if item.status == "overdue" or item.when < 0:
        return 3 if item.when < -LATE_DAYS else 1
    return 0 if item.status == "soon" or item.when <= SOON_DAYS else 2


def due_order(item: DueItem) -> tuple[int, float]:
    tier = due_tier(item)
    return (tier, -item.when if tier == 3 else item.when)  # the soonest first - and of the long-overdue ones the one that is least late


def km_per_day(conn: sqlite3.Connection, vehicle_id: int, ref: date | None = None) -> float | None:
    """How far the car goes in a day: the first and the last reading of the past ``RATE_DAYS`` days (a day counts with its highest reading, a typo that breaks
    the order does not count) set against the days between them. None while those are less than ``RATE_MIN_DAYS`` apart or the car has not moved."""
    ref = ref or today()
    rows = conn.execute(
        f"""
        SELECT date, MAX(km) AS km FROM (
            SELECT date, odometer_km AS km FROM odometer WHERE vehicle_id = :v AND date >= :s
            UNION ALL SELECT date, odometer_km FROM fuel WHERE vehicle_id = :v AND odometer_km IS NOT NULL AND date >= :s
            UNION ALL SELECT date, odometer_km FROM service WHERE vehicle_id = :v AND odometer_km IS NOT NULL AND date >= :s
            UNION ALL SELECT date, odometer_km FROM mods WHERE vehicle_id = :v AND odometer_km IS NOT NULL AND date >= :s
            UNION ALL SELECT {trips.TRIP_END_DAY}, end_km FROM trips WHERE vehicle_id = :v AND end_km IS NOT NULL AND {trips.TRIP_END_DAY} >= :s
        ) GROUP BY date ORDER BY date
        """,
        {"v": vehicle_id, "s": (ref - timedelta(days=RATE_DAYS)).isoformat()},
    ).fetchall()
    days = [(r["date"][:10], int(r["km"])) for r in rows]
    bad = outliers([km for _day, km in days])
    days = [d for i, d in enumerate(days) if i not in bad]
    if len(days) < 2:
        return None
    span = (date.fromisoformat(days[-1][0]) - date.fromisoformat(days[0][0])).days
    driven = days[-1][1] - days[0][1]
    return driven / span if span >= RATE_MIN_DAYS and driven > 0 else None


def days_to_limit(days_left: int | None, km_left: int | None, pace: float | None) -> tuple[float, str] | None:
    """When a job reaches its first limit: the days left or the kilometres left at the pace of the car (:func:`km_per_day`) - whichever comes first - as
    ``(days, "days" | "km")``, so that days and kilometres stand in ONE order. None when nothing can be told."""
    ahead = [(float(days_left), "days")] if days_left is not None else []
    if km_left is not None and pace:
        ahead.append((km_left / pace, "km"))
    return min(ahead) if ahead else None


def rank_attention(conn: sqlite3.Connection, vehicle_id: int, items: list[Attention], ref: date | None = None) -> list[Attention]:
    """The list of what needs attention (Home) in the order of a tile: what is coming first, what was missed a short time ago next, what has been late for a long
    time last (:func:`due_order`) - the list of :func:`attention_items` itself stays the plain one (overdue first) for the reminders and the interfaces."""
    ref = ref or today()
    pace = (km_per_day(conn, vehicle_id, ref) or DEFAULT_KM_PER_DAY) if any(a.km_left is not None for a in items) else None

    def when(a: Attention) -> float:
        lead = days_to_limit(a.days_left, a.km_left, pace)
        return lead[0] if lead else 0.0

    return sorted(items, key=lambda a: due_order(DueItem(a.item_id or 0, a.title, a.severity, when(a))))


def job_pace(conn: sqlite3.Connection, vehicle_id: int, odometer: int | None, ref: date | None = None) -> float | None:
    """The pace to count the kilometres of the jobs of a car in days: its own (:func:`km_per_day`), an ordinary one while it has none - and None when there is
    nothing to count (no odometer reading: no job can tell its kilometres)."""
    if odometer is None:
        return None
    return km_per_day(conn, vehicle_id, ref) or DEFAULT_KM_PER_DAY


def appointment_outlook(conn: sqlite3.Connection, vehicle_id: int, ref: date | None = None, deep: int | None = DEEP_DUE) -> dict:
    """What the Appointments tile shows: the open appointments in the order of :func:`due_order`, at most ``SHOWN_DUE`` of them, and what was left out
    (``more`` further ones, ``more_late`` of them overdue). Only appointments - a job of the Workshop or a message of the car is never in it. ``deep`` (with
    ``deep_more``, ``deep_more_late``) is the same for the detailed level: at most ``DEEP_DUE`` of them."""
    ref = ref or today()
    items = []
    for row in conn.execute("SELECT * FROM appointments WHERE vehicle_id = ? AND done = 0", (vehicle_id,)):
        info = appointment_due(row, ref)
        items.append(
            DueItem(
                row["id"],
                row["title"],
                info.status,
                float(info.days_left or 0),
                info.days_left,
                None,
                row["due_date"],
                month_only=bool(row["month_only"]),
            )
        )
    items.sort(key=due_order)
    rest, deep_rest = items[SHOWN_DUE:], items[deep:] if deep else []
    return {
        "shown": items[:SHOWN_DUE],
        "more": sum(1 for i in rest if i.when >= 0),
        "more_late": sum(1 for i in rest if i.when < 0),
        # the detailed level: the same order, more rows (``shown`` is the beginning of ``deep``)
        "deep": items[:deep],
        "deep_more": sum(1 for i in deep_rest if i.when >= 0),
        "deep_more_late": sum(1 for i in deep_rest if i.when < 0),
    }


def _soonest(items: list) -> dict:
    """Is anything of these overdue, and how near is the next one (days and kilometres)."""
    days = [i.days_left for i in items if i.days_left is not None]
    kms = [i.km_left for i in items if i.km_left is not None]
    return {
        "late": any(i.status == "overdue" for i in items),
        "days_min": min(days) if days else None,
        "kms_min": min(kms) if kms else None,
    }


def workshop_outlook(
    conn: sqlite3.Connection, vehicle_id: int, odometer: int | None, ref: date | None = None, deep: int | None = DEEP_DUE
) -> dict:
    """What the Workshop tile shows: the jobs of the plan (Maintenance), the one that comes first on top and - only when they are near their limit - up to two
    more (``more`` further ones are left out). Days and kilometres stand in one order: a job in kilometres counts at the car's own pace (:func:`km_per_day`).
    A job that has never been done (nothing to measure from) is not in it. ``deep`` is the same for the detailed level: the first :data:`DEEP_DUE` jobs of the
    plan (and what ``shown`` has, too), ``deep_more`` the ones left out."""
    ref = ref or today()
    if "tasks" in modules.disabled(conn, vehicle_id):
        return {"shown": [], "more": 0, "deep": [], "deep_more": 0, "late": False, "days_min": None, "kms_min": None, "rest": _soonest([])}
    tasks = conn.execute("SELECT * FROM tasks WHERE vehicle_id = ? AND muted = 0", (vehicle_id,)).fetchall()
    pace = job_pace(conn, vehicle_id, odometer, ref) if any(t["interval_km"] for t in tasks) else None
    index = service_index(conn, vehicle_id)
    items: list[DueItem] = []
    for task in tasks:
        last_date, last_km = task_last(conn, vehicle_id, task, index)
        info = _task_status(task, last_date, last_km, odometer, ref)
        if info.status == "unknown":
            continue
        limit = days_to_limit(info.days_left, info.km_left, pace)
        if limit is None:
            continue
        when, lead = limit
        used = []
        if info.due_date is not None and last_date:
            total = (info.due_date - date.fromisoformat(last_date)).days
            used.append((total - info.days_left) / total if total > 0 else 1.0)
        if info.due_km is not None and last_km is not None and odometer is not None and task["interval_km"]:
            used.append((odometer - last_km) / task["interval_km"])
        pct = max(0, min(100, round(max(used) * 100))) if used else None
        items.append(DueItem(task["id"], task["title"], info.status, when, info.days_left, info.km_left, None, pct, lead))
    items.sort(key=due_order)
    near = [i for i in items[1:] if i.status != "ok"]
    shown = items[:1] + near[:2]
    # the detailed level: the first jobs of the plan in the same order, near their limit or not - and what the standard level shows, too (a job near its limit can
    # stand further down than the sixth place)
    keep = {i.id for i in shown}
    detailed = [i for n, i in enumerate(items) if deep is None or n < deep or i.id in keep]  # (None = all of them)
    # what the whole plan says, whatever number of rows is shown: is anything overdue, and how near is the next one (the tile hides itself only by these)
    days = [i.days_left for i in items if i.days_left is not None]
    kms = [i.km_left for i in items if i.km_left is not None]
    return {
        "shown": shown,
        "more": max(0, len(near) - 2),
        "deep": detailed,
        "deep_more": len(items) - len(detailed),
        "late": any(i.status == "overdue" for i in items),
        "days_min": min(days) if days else None,
        "kms_min": min(kms) if kms else None,
        "rest": _soonest(items[1:]),  # the same without the first job (for a tile that shows the car's own figure instead of it)
    }


def vehicle_summary(conn: sqlite3.Connection, vehicle: sqlite3.Row, ref: date | None = None) -> dict:
    ref = ref or today()
    vid = vehicle["id"]
    insp = next_inspection(conn, vid)
    insp_info = appointment_due(insp, ref) if insp else None
    attention = attention_items(conn, vid, ref)
    live = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM live WHERE vehicle_id = ?", (vid,))}
    mounted = (
        None
        if "tires" in modules.disabled(conn, vid)
        else conn.execute("SELECT * FROM tires WHERE vehicle_id = ? AND mounted = 1 LIMIT 1", (vid,)).fetchone()
    )
    return {
        "vehicle": vehicle,
        "odometer": current_odometer(conn, vid),
        "inspection": insp,
        "inspection_info": insp_info,
        "attention": rank_attention(conn, vid, attention, ref),
        "overdue": sum(1 for a in attention if a.severity == "overdue"),
        "soon": sum(1 for a in attention if a.severity == "soon"),
        # every kind of due thing has ONE home: the jobs of the plan count under Maintenance, the dates (the inspection too) under Appointments
        "tasks_overdue": sum(1 for a in attention if a.kind == "task" and a.severity == "overdue"),
        "tasks_soon": sum(1 for a in attention if a.kind == "task" and a.severity == "soon"),
        "live": live,
        "tires": mounted,
        "horizon": ref + timedelta(days=SOON_DAYS),
    }
