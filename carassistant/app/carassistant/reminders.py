"""Reminders of integrations: "do something again after N kilometres" or "after N refuels" - optional, off until the integration runs.

The rule comes from the integration's manifest (``reminders``), the numbers from its settings. The app counts: kilometres from the odometer,
refuels from the fuel entries. "Done" starts the count again. Nothing of a package is executed.
"""

from __future__ import annotations

import json
import math
import re
import sqlite3
from datetime import UTC, date, datetime, timedelta

from . import i18n, rights, summary

STATE_PAGE = "_state"

# A refuel of a bi-fuel car (petrol and LPG / CNG) that was the SECOND fuel is no refuel of the first: a plan, or a count "after N refuels", is about the tank an additive
# goes into, so a gas refuel neither moves it on nor asks the question (fuel_kind: NULL or 'main' = the first fuel).
FIRST_FUEL = "COALESCE(fuel_kind, 'main') = 'main'"


def _state_row(conn: sqlite3.Connection, vehicle_id: int, addon_id: str) -> tuple[int | None, dict]:
    r = conn.execute(
        "SELECT id, data FROM module_rows WHERE vehicle_id = ? AND addon_id = ? AND page = ?", (vehicle_id, addon_id, STATE_PAGE)
    ).fetchone()
    if not r:
        return None, {}
    try:
        return r["id"], json.loads(r["data"] or "{}")
    except ValueError:
        return r["id"], {}


def _save_state(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, row_id: int | None, state: dict) -> int:
    if row_id is None:
        return conn.execute(
            "INSERT INTO module_rows(vehicle_id, addon_id, page, sort, data, created_at) VALUES(?,?,?,?,?,?)",
            (vehicle_id, addon_id, STATE_PAGE, 0, json.dumps(state), datetime.now(UTC).isoformat(timespec="seconds")),
        ).lastrowid
    conn.execute("UPDATE module_rows SET data = ? WHERE id = ?", (json.dumps(state), row_id))
    return row_id


def _baseline(conn: sqlite3.Connection, vehicle_id: int) -> dict:
    return {
        "km": summary.current_odometer(conn, vehicle_id) or 0,
        "fuel_id": conn.execute("SELECT COALESCE(MAX(id), 0) FROM fuel WHERE vehicle_id = ?", (vehicle_id,)).fetchone()[0],
        "since": datetime.now(UTC).date().isoformat(),  # a refuel dated before this (an import of old ones) is not a refuel of the plan
    }


def _number(value, default: float) -> float:
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return default


def running(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None) -> list[dict]:
    """Reminder rules of the running packages (integrations and plugins alike) of this vehicle, each with its settings (defaults filled in) and the translations."""
    from . import addons, config

    lang = config.language()
    out = []
    for a in addons.list_for(conn, vehicle_id) if installed is None else installed:
        if not a["active"] or a["missing"]:
            continue
        for rule in a["m"].get("reminders", []):
            texts = (rule.get("l10n") or {}).get(lang) or {}
            out.append(
                {
                    **rule,
                    **{k: v for k, v in texts.items() if k in ("title", "text_due")},
                    "lang": lang,
                    "addon_id": a["addon_id"],
                    "vals": a["vals"],
                    "name": a["m"]["name"],
                }
            )
    return out


def status(conn: sqlite3.Connection, vehicle_id: int, installed: list[dict] | None = None) -> list[dict]:
    """Where each reminder stands: ``{key, title, icon, due, mode, left, every, text_due}``; ``left`` is in kilometres or refuels (negative = past due)."""
    rules = running(conn, vehicle_id, installed)
    if hidden := rights.hidden_packages(conn, vehicle_id):
        rules = [r for r in rules if r["addon_id"] not in hidden]
    if not rules:
        return []
    odometer = summary.current_odometer(conn, vehicle_id)
    out = []
    states: dict[str, tuple[int | None, dict]] = {}
    for rule in rules:
        addon_id = rule["addon_id"]
        if addon_id not in states:
            states[addon_id] = _state_row(conn, vehicle_id, addon_id)
        row_id, state = states[addon_id]
        mine = state.get(rule["id"])
        if not isinstance(mine, dict):  # first look: the count starts now
            mine = state[rule["id"]] = _baseline(conn, vehicle_id)
            states[addon_id] = (_save_state(conn, vehicle_id, addon_id, row_id, state), state)
        vals = rule["vals"]
        if rule.get("plan") or rule.get("editable"):
            out.append(_plan_status(conn, vehicle_id, rule, states, odometer))
            continue
        mode = vals.get(rule["mode_setting"]) if rule["mode_setting"] else ("km" if rule["km_setting"] else "refuels")
        if mode not in ("km", "refuels"):
            mode = "km" if rule["km_setting"] else "refuels"
        if mode == "km" and rule["km_setting"]:
            every = max(1.0, _number(vals.get(rule["km_setting"]), 1000.0))
            left = every - (odometer - mine["km"]) if odometer is not None else None
        elif rule["refuels_setting"]:
            every = max(1.0, _number(vals.get(rule["refuels_setting"]), 2.0))
            n = conn.execute(
                f"SELECT COUNT(*) FROM fuel WHERE vehicle_id = ? AND id > ? AND {FIRST_FUEL}", (vehicle_id, mine["fuel_id"])
            ).fetchone()[0]
            left, mode = every - n, "refuels"
        else:
            continue
        out.append(
            {
                "key": f"{addon_id}-{rule['id']}",
                "addon_id": addon_id,
                "id": rule["id"],
                "title": rule["title"],
                "icon": rule["icon"],
                "text_due": rule["text_due"],
                "mode": mode,
                "every": every,
                "left": left,
                "due": left is not None and left <= 0,
            }
        )
    return out


def done(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, rule_id: str) -> bool:
    """The reminder was acted on: the count starts again from today's odometer and the latest refuel."""
    if not any(r["addon_id"] == addon_id and r["id"] == rule_id for r in running(conn, vehicle_id)):
        return False
    rule = _rule(conn, vehicle_id, addon_id, rule_id)
    if rule is not None and rule.get("editable"):  # a plan that asks: "done" is the answer "yes, it was added"
        return plan_answer(conn, vehicle_id, addon_id, rule_id, True)
    if rule is not None:  # a plan of the old form: "done" says the latest dose was really added
        row_id, state = _state_row(conn, vehicle_id, addon_id)
        hist = (state.get(rule_id) or {}).get("hist") or []
        if hist and hist[0].get("dose"):
            hist[0]["filled"] = True
            _save_state(conn, vehicle_id, addon_id, row_id, state)
        return True
    row_id, state = _state_row(conn, vehicle_id, addon_id)
    state[rule_id] = _baseline(conn, vehicle_id)
    _save_state(conn, vehicle_id, addon_id, row_id, state)
    return True


# ------------------------------------------------------------------ plans: a rotation with one step per refuel
#
# Two forms. The OLD one is a short list in the manifest (``plan: [...]``): the steps and the names of the additives are fixed by the package and its
# settings. The EDITABLE one (``plan: {"editable": true, ...}``, docs/integrations.md) belongs to the person: the stops of the round (a plain refuel, or one
# of up to four things to add, each with a name and an amount), whether the reminder is on and the range under which it shows are made on the page of the
# plan and kept in the state of the reminder (``module_rows``, with the position and the history - so they are part of every backup of the car).

MAX_HIST = 40
UNITS = ("ml", "l")
RANGE_CHOICES = (100, 150, 200, 250, 300, 400, 500)  # what the page offers as the range (km) under which the reminder shows
AMOUNT = re.compile(r"^\s*(\d{1,5}(?:[.,]\d{1,2})?)\s*(ml|cl|l|ltr|liter|litre)?\s*$", re.IGNORECASE)
NAME_MAX = 40
OFF_WORDS = ("0", "false", "", "off", "no")


def _fmt_amount(number: float) -> str:
    return f"{round(number, 2):g}"


def _amount_from_text(text: str) -> tuple[str, str] | None:
    """What an old plan kept as free text (``250 ml``, ``0,5 l``) as an amount and a unit - or None when it is not an amount."""
    found = AMOUNT.match(text or "")
    if not found:
        return None
    number, unit = float(found.group(1).replace(",", ".")), (found.group(2) or "ml").lower()
    if unit == "cl":
        number, unit = number * 10, "ml"
    elif unit != "ml":
        unit = "l"
    return _fmt_amount(number), unit


def _shown(amount: str, lang: str | None) -> str:
    """An amount as the language writes it (a comma in German): it is kept with a point and shown the way the person reads it."""
    return i18n.decimal_text(amount, lang or "en")


def _clean_amount(raw, unit: str) -> str:
    """An amount typed on the page: a positive number (a comma is allowed), not absurd for its unit - or nothing."""
    try:
        number = float(str(raw if raw is not None else "").strip().replace(",", "."))
    except ValueError:
        return ""
    if not number > 0 or number > (100000 if unit == "ml" else 1000):
        return ""
    return _fmt_amount(number)


def _clean_choice(raw) -> dict:
    raw = raw if isinstance(raw, dict) else {}
    unit = raw.get("unit") if raw.get("unit") in UNITS else "ml"
    return {"name": " ".join(str(raw.get("name") or "").split())[:NAME_MAX], "amount": _clean_amount(raw.get("amount"), unit), "unit": unit}


def _defined(choice: dict) -> bool:
    """A thing to add counts as made when it has a name or an amount; a stop that points at one nobody made is a plain refuel."""
    return bool(choice["name"] or choice["amount"])


def _is_on(rule: dict, mine: dict | None = None) -> bool:
    if rule.get("editable") and mine is not None and "on" in mine:
        return bool(mine["on"])
    key = rule.get("active_setting")
    if not key:
        return True
    return str(rule["vals"].get(key, "1")).lower() not in OFF_WORDS


def _seed_choices(rule: dict) -> list[dict]:
    """The things to add of a plan that comes from the old form (names and amounts in the settings of the package) keep what the person had typed."""
    out = []
    for n in range(1, rule["editable"]["choices"] + 1):
        name = str(rule["vals"].get(f"additive_{n}", "") or "").strip()
        text = str(rule["vals"].get(f"amount_{n}", "") or "").strip()
        found = _amount_from_text(text) if text else None
        if text and found is None:
            name = f"{name} ({text})".strip()  # an amount in words is not lost: it goes behind the name
        out.append(_clean_choice({"name": name, "amount": found[0] if found else "", "unit": found[1] if found else "ml"}))
    return out


def _fix_state(rule: dict, mine: dict) -> bool:
    """An editable plan: what the state must hold (the stops, the things to add, on / off, the range) - made from the manifest and from the settings an
    old version kept when it is not there yet, and brought into shape when it is not right. Returns True when something changed."""
    cfg = rule["editable"]
    before = json.dumps(mine, sort_keys=True)
    if not isinstance(mine.get("choices"), list):
        mine["choices"] = _seed_choices(rule)
    choices = [_clean_choice(c) for c in mine["choices"]][: cfg["choices"]]
    choices += [_clean_choice({}) for _ in range(cfg["choices"] - len(choices))]
    mine["choices"] = choices
    raw = mine.get("stops") if isinstance(mine.get("stops"), list) else []
    stops = [x for x in raw if isinstance(x, int) and not isinstance(x, bool) and 0 <= x <= cfg["choices"]][: cfg["steps"]]
    mine["stops"] = stops or list(cfg["default"])
    if "on" not in mine:
        mine["on"] = str(rule["vals"].get("active", "1")).lower() not in OFF_WORDS  # (what an old version kept as its setting)
    if "range_km" not in mine:
        mine["range_km"] = max(0.0, _number(rule["vals"].get("range"), float(cfg["range"])))
    mine.setdefault("hist", [])
    step = mine.get("step") if isinstance(mine.get("step"), int) else 0
    mine["step"] = step % len(mine["stops"])
    return json.dumps(mine, sort_keys=True) != before


def _clean_label(rule: dict) -> str:
    cfg = rule["editable"]
    return ((cfg.get("l10n") or {}).get(rule.get("lang", "")) or {}).get("label") or cfg["label"]


def _step_text(rule: dict, i: int, mine: dict | None = None) -> tuple[str, str, bool]:
    """(label, amount, is_dose) of step ``i``: a fixed label, or the name (and amount) the person typed."""
    if rule.get("editable"):
        stops = (mine or {}).get("stops") or rule["editable"]["default"]
        slot = stops[i % len(stops)]
        if not slot:
            return _clean_label(rule), "", False
        from . import i18n

        made = (mine or {}).get("choices") or []
        choice = made[slot - 1] if slot <= len(made) else _clean_choice({})  # (a thing nobody named yet is still one: "Additive 1")
        name = choice["name"] or i18n.translator(rule.get("lang") or "en")("plan.additive_n", n=slot)
        return name, (f"{_shown(choice['amount'], rule.get('lang'))} {choice['unit']}" if choice["amount"] else ""), True
    step = rule["plan"][i % len(rule["plan"])]
    texts = (step.get("l10n") or {}).get(rule.get("lang", "")) or {}
    vals = rule["vals"]
    if step["setting"]:
        name = str(vals.get(step["setting"], "") or "").strip()
        amount = str(vals.get(step["amount_setting"], "") or "").strip() if step["amount_setting"] else ""
        return (name or texts.get("label") or step["label"] or "–"), amount, True
    return texts.get("label") or step["label"], "", False


def _length(rule: dict, mine: dict) -> int:
    return len(mine["stops"]) if rule.get("editable") else len(rule["plan"])


LATE_DAYS = 45  # a refuel dated up to this many days before the plan began still counts (written down late); older ones are an import


def _days_before(day: str, days: int) -> str:
    try:
        return (date.fromisoformat(day) - timedelta(days=days)).isoformat()
    except ValueError:
        return day


def _entry(day: str, label: str, amount: str, dose: bool, odometer=None, fuel_id=None) -> dict:
    """One line of the history: when it happened (the day of the refuel) and when the app wrote it down, what was planned, the odometer at that refuel
    - everything a list of the car's history by day, week and month (and the costs) needs. ``filled``: None = not asked / not answered yet."""
    return {
        "date": day,
        "at": datetime.now(UTC).isoformat(timespec="seconds"),
        "label": label,
        "amount": amount,
        "dose": dose,
        "filled": None,
        "odometer": odometer,
        "fuel_id": fuel_id,
    }


def _sync_plan(conn: sqlite3.Connection, vehicle_id: int, rule: dict, mine: dict) -> bool:
    """Every refuel since the last look takes one step of the plan: it lands in the history and the plan moves on. Returns True when changed.

    An editable plan ASKS at a refuel where something is to be added: the plan stays on that stop (and asks again at the next refuel) until the person
    answers *added* - only then it goes on. A plain refuel moves it on by itself."""
    changed = False
    asks = bool(rule.get("editable")) and _is_on(rule, mine)  # with the reminder switched off the plan asks nothing: it moves on by itself
    mine.setdefault("step", 0)
    mine.setdefault("hist", [])
    for fuel in conn.execute(
        f"SELECT id, date, odometer_km FROM fuel WHERE vehicle_id = ? AND id > ? AND {FIRST_FUEL} ORDER BY id",
        (vehicle_id, mine["fuel_id"]),
    ):
        mine["fuel_id"] = fuel["id"]
        changed = True
        if asks and mine.get("since") and (fuel["date"] or "") < _days_before(mine["since"], LATE_DAYS):
            continue  # long before the plan began (an import of old refuels); one written down a few days late still counts
        label, amount, dose = _step_text(rule, mine["step"], mine)
        if asks and mine.get("ask") and mine["hist"]:
            mine["hist"][0]["filled"] = False  # the last question was never answered: another refuel came, it did not happen
        mine["hist"].insert(0, _entry(fuel["date"], label, amount, dose, fuel["odometer_km"], fuel["id"]))
        if asks and dose:
            mine["ask"] = True  # the answer is awaited, the plan does not move
        else:
            mine["ask"] = False
            mine["step"] = (mine["step"] + 1) % _length(rule, mine)
    del mine["hist"][MAX_HIST:]
    return changed


def _live_range(conn: sqlite3.Connection, vehicle_id: int) -> float | None:
    live = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'range_km'", (vehicle_id,)).fetchone()
    try:
        return float(str(live["value"]).split()[0]) if live else None
    except (ValueError, IndexError):
        return None


def _plan_status(conn: sqlite3.Connection, vehicle_id: int, rule: dict, states: dict, odometer) -> dict:
    addon_id = rule["addon_id"]
    row_id, state = states[addon_id]
    mine = state[rule["id"]]
    changed = _fix_state(rule, mine) if rule.get("editable") else False
    if _sync_plan(conn, vehicle_id, rule, mine) or changed:
        states[addon_id] = (_save_state(conn, vehicle_id, addon_id, row_id, state), state)
    label, amount, dose = _step_text(rule, mine["step"], mine)
    on = _is_on(rule, mine)
    limit = (
        max(0.0, float(mine["range_km"]))
        if rule.get("editable")
        else (_number(rule["vals"].get(rule["range_setting"]), 0.0) if rule.get("range_setting") else 0.0)
    )
    now_range = _live_range(conn, vehicle_id)
    known = bool(limit) and now_range is not None  # is there a range to measure against the limit?
    low = (now_range < limit) if known else True  # without a range reading the reminder is not held back
    n = _length(rule, mine)
    steps = []
    for i in range(n):
        text = _step_text(rule, i, mine)
        slot = mine["stops"][i] if rule.get("editable") and text[2] else 0
        steps.append({"label": text[0], "amount": text[1], "dose": text[2], "slot": slot})
    asking = bool(rule.get("editable") and on and mine.get("ask") and mine["hist"])
    plan = {
        "steps": steps,
        "current": mine["step"],
        "hist": mine["hist"],
        "on": on,
        "kind_title": rule["title"],
        "editable": bool(rule.get("editable")),
        "range_km": limit,
        "range_now": now_range,
        "low": low,
        # Home: the widget of the plan shows only when there is something to say - the question is open, an additive is to be had ready (range low or not
        # known), or the range is low and the next refuel needs nothing ("nothing to add", calm); otherwise it waits out of sight
        "show": bool(rule.get("editable") and on and (asking or (dose and low) or (not dose and known and low))),
        "next": {"label": label, "amount": amount, "dose": dose},
        "last": mine["hist"][0] if mine["hist"] else None,
        "ask": mine["hist"][0] if asking else None,  # the refuel the answer "was it added?" is awaited for
    }
    if rule.get("editable"):
        cfg = rule["editable"]
        plan.update(
            {
                "max_steps": cfg["steps"],
                "choices": [
                    {**c, "slot": k, "defined": _defined(c), "amount_shown": _shown(c["amount"], rule.get("lang"))}
                    for k, c in enumerate(mine["choices"], 1)
                ],
                "default_range": cfg["range"],
            }
        )
    text_due = rule["text_due"]
    if asking:
        from . import i18n

        text_due = i18n.translator(rule.get("lang") or "en")("plan.ask_short")
    return {
        "key": f"{addon_id}-{rule['id']}",
        "addon_id": addon_id,
        "id": rule["id"],
        "title": f"{label} ({amount})" if amount else label,
        "icon": rule["icon"],
        "text_due": text_due,
        "mode": "plan",
        "every": n,
        "left": None,
        "due": bool(asking or (dose and on and low)),
        "plan": plan,
    }


def plan_ring(plan: dict) -> dict:
    """The round of an editable plan as a ring, for the overview on its page: where every stop sits on the circle (clockwise from the top), how big it is
    and what state it has (done in this round / the next one / still to come), and how far the round has come. Plain numbers, so the page draws it as an
    SVG without a script; with many stops the nodes get smaller and lose their numbers."""
    steps = plan["steps"]
    n = max(1, len(steps))
    cur = plan["current"] % n
    mid, radius = 120.0, 92.0
    circ = 2 * math.pi * radius
    node = max(8.0, min(20.0, 0.32 * circ / n))  # a node is about a third of the room between two stops: at most 20, at least 8
    nodes = []
    for i, step in enumerate(steps):
        angle = -math.pi / 2 + 2 * math.pi * i / n
        x, y = mid + radius * math.cos(angle), mid + radius * math.sin(angle)
        r = node + (4.0 if i == cur else 0.0)
        k = 0.45 * r  # the check mark of a stop that is done
        nodes.append(
            {
                "n": i + 1,
                "x": round(x, 1),
                "y": round(y, 1),
                "r": round(r, 1),
                "state": "done" if i < cur else ("now" if i == cur else "later"),
                "dose": bool(step["dose"]),
                "text": "big"
                if node >= 15
                else ("mid" if node >= 11 else "none"),  # the size of the number inside; the smallest nodes carry none
                "check": f"M{x - k:.1f} {y + 0.05 * k:.1f} L{x - 0.2 * k:.1f} {y + 0.8 * k:.1f} L{x + k:.1f} {y - 0.7 * k:.1f}",
            }
        )
    return {
        "size": 2 * mid,
        "mid": mid,
        "radius": radius,
        "nodes": nodes,
        "progress": round(100.0 * cur / n, 2),  # how much of the round is done, in percent (0: nothing to draw)
        "dash": round(
            circ * cur / n, 1
        ),  # the same as a length of the circle, and the whole circle: the dash array of the line along what is done
        "circ": round(circ, 1),
    }


def _rule(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, rule_id: str) -> dict | None:
    return next(
        (r for r in running(conn, vehicle_id) if r["addon_id"] == addon_id and r["id"] == rule_id and (r.get("plan") or r.get("editable"))),
        None,
    )


def _mine(conn: sqlite3.Connection, vehicle_id: int, rule: dict, state: dict) -> dict:
    """The state of one plan, ready to change: the count baseline when it was never looked at, and in shape for an editable plan."""
    mine = state.get(rule["id"]) if isinstance(state.get(rule["id"]), dict) else _baseline(conn, vehicle_id)
    mine.setdefault("step", 0)
    mine.setdefault("hist", [])
    if rule.get("editable"):
        _fix_state(rule, mine)
    return mine


def plan_set(
    conn: sqlite3.Connection, vehicle_id: int, addon_id: str, rule_id: str, step: int | None = None, advance: bool = False
) -> bool:
    """Correct the plan by hand: choose the step that comes at the next refuel, or move one step on (a refuel the app did not see)."""
    rule = _rule(conn, vehicle_id, addon_id, rule_id)
    if rule is None:
        return False
    if advance and rule.get("editable"):  # a plan that asks: one step on IS the answer "yes" (see plan_answer)
        return plan_answer(conn, vehicle_id, addon_id, rule_id, True)
    row_id, state = _state_row(conn, vehicle_id, addon_id)
    mine = _mine(conn, vehicle_id, rule, state)
    n = _length(rule, mine)
    if advance:
        label, amount, dose = _step_text(rule, mine["step"], mine)
        mine["hist"].insert(0, _entry(datetime.now(UTC).date().isoformat(), label, amount, dose))
        del mine["hist"][MAX_HIST:]
        mine["step"] = (mine["step"] + 1) % n
    elif step is not None and 0 <= step < n:
        if mine.get("ask") and mine["hist"]:
            mine["hist"][0]["filled"] = False  # the person chose another stop on purpose: what was asked is closed as "not added"
        mine["ask"] = False
        mine["step"] = step
    state[rule_id] = mine
    _save_state(conn, vehicle_id, addon_id, row_id, state)
    return True


def plan_answer(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, rule_id: str, added: bool) -> bool:
    """The answer to *was it added?* (an editable plan). Yes: the line of the history is marked added (with the time of the answer) and the plan goes on to
    the next stop. No: the line says not added and the plan STAYS on this stop - it asks again at the next reminder and the next refuel, however often.
    Without a question open, *yes* writes the stop that is next into the history as done now (added at home, a refuel the app did not see) and goes on."""
    rule = _rule(conn, vehicle_id, addon_id, rule_id)
    if rule is None or not rule.get("editable"):
        return False
    row_id, state = _state_row(conn, vehicle_id, addon_id)
    mine = _mine(conn, vehicle_id, rule, state)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    if mine.get("ask") and mine["hist"]:
        mine["hist"][0]["filled"] = bool(added)
        mine["hist"][0]["answered"] = now
        mine["ask"] = False
        if added:
            mine["step"] = (mine["step"] + 1) % _length(rule, mine)
    elif added:
        label, amount, dose = _step_text(rule, mine["step"], mine)
        entry = _entry(datetime.now(UTC).date().isoformat(), label, amount, dose, summary.current_odometer(conn, vehicle_id))
        entry["filled"] = True if dose else None
        entry["answered"] = now
        mine["hist"].insert(0, entry)
        del mine["hist"][MAX_HIST:]
        mine["step"] = (mine["step"] + 1) % _length(rule, mine)
    state[rule_id] = mine
    _save_state(conn, vehicle_id, addon_id, row_id, state)
    return True


def plan_save(
    conn: sqlite3.Connection,
    vehicle_id: int,
    addon_id: str,
    rule_id: str,
    *,
    stops: str | list | None = None,
    choices: list[dict] | None = None,
    on: bool | None = None,
    range_km: str | float | None = None,
) -> bool:
    """The person made (a part of) the plan (an editable plan only). Each window of the page saves by itself, so every part may be left out and then stays as
    it was: the stops of the round (``"0,1,0,2"``: 0 = a plain refuel, 1... = that thing to add), the things to add, whether the reminder is on and the range
    it shows under. A stop that points at a thing nobody made becomes a plain refuel; the position stays on its number (and wraps when the round became
    shorter)."""
    rule = _rule(conn, vehicle_id, addon_id, rule_id)
    if rule is None or not rule.get("editable"):
        return False
    cfg = rule["editable"]
    row_id, state = _state_row(conn, vehicle_id, addon_id)
    mine = _mine(conn, vehicle_id, rule, state)
    if choices is not None:
        made = [_clean_choice(c) for c in choices][: cfg["choices"]]
        made += [_clean_choice({}) for _ in range(cfg["choices"] - len(made))]
    else:
        made = mine["choices"]
    if stops is not None:
        numbers = (
            [int(x) for x in str(stops).split(",") if x.strip().isdigit()]
            if isinstance(stops, str)
            else [x for x in stops if isinstance(x, int)]
        )
        numbers = [x for x in numbers if 0 <= x <= cfg["choices"]][: cfg["steps"]]
    else:
        numbers = list(mine["stops"])  # (only the things to add changed: the stops are looked at again against them)
    if numbers:
        mine["stops"] = [x if x == 0 or _defined(made[x - 1]) else 0 for x in numbers]
    mine["choices"] = made
    if on is not None:
        mine["on"] = bool(on)
    if range_km not in (None, ""):
        mine["range_km"] = max(0.0, min(5000.0, _number(range_km, mine["range_km"])))
    mine["step"] %= len(mine["stops"])
    state[rule_id] = mine
    _save_state(conn, vehicle_id, addon_id, row_id, state)
    return True


def plan_filled(conn: sqlite3.Connection, vehicle_id: int, addon_id: str, rule_id: str, index: int, filled: bool) -> bool:
    """Mark an entry of the history as 'added' or 'not added'. On a plan that asks, *added* on the newest line that was not (or not yet) answered with a yes
    is the answer yes - the plan goes on."""
    rule = _rule(conn, vehicle_id, addon_id, rule_id)
    if rule is None:
        return False
    row_id, state = _state_row(conn, vehicle_id, addon_id)
    if not isinstance(state.get(rule_id), dict) or not 0 <= index < len(state[rule_id].get("hist", [])):
        return False
    mine = _mine(conn, vehicle_id, rule, state)
    entry = mine["hist"][index]
    if rule.get("editable") and index == 0 and filled and entry.get("dose") and entry.get("filled") is not True:
        mine["ask"] = False
        entry["answered"] = datetime.now(UTC).isoformat(timespec="seconds")
        mine["step"] = (mine["step"] + 1) % _length(rule, mine)
    entry["filled"] = bool(filled)
    _save_state(conn, vehicle_id, addon_id, row_id, state)
    return True
