"""Energy view of a vehicle: "fuel" (tank, fill-ups) or "charge" (battery, charging), and when the level counts as low.

The page is for every kind of vehicle. Electric vehicles show charging wording by default, everything else fuel wording;
a vehicle can be switched to the other view (a plug-in hybrid, for example). Only the wording and the units change.
"""

from __future__ import annotations

MODES = ("fuel", "charge")
DEFAULT_WARN_PCT = 25
DEFAULT_CRIT_PCT = 10
DEFAULT_WARN2_PCT = 20  # the second energy (the battery of a plug-in hybrid, the petrol of a range extender): yellow at 20 %, red only where the person sets a level
KINDS = (
    "main",
    "second",
)  # what ``fuel.fuel_kind`` says: the first energy of the car or its second one (a plug-in hybrid: petrol + electricity)


def _get(vehicle, key):
    try:
        return vehicle[key]
    except (KeyError, IndexError):
        return None


def mode(vehicle) -> str:
    """ "fuel" or "charge" for a vehicle row (or anything that behaves like one)."""
    chosen = _get(vehicle, "energy_mode")
    if chosen in MODES:
        return chosen
    return "charge" if _get(vehicle, "fuel_type") == "electric" else "fuel"


def levels(vehicle) -> dict[str, int | None]:
    return {
        "warn_pct": _get(vehicle, "warn_pct") or DEFAULT_WARN_PCT,
        "crit_pct": _get(vehicle, "crit_pct") or DEFAULT_CRIT_PCT,
        "warn_km": _get(vehicle, "warn_range_km"),
        "crit_km": _get(vehicle, "crit_range_km"),
    }


def state(vehicle, pct: float | None, range_km: float | None) -> str:
    """ "ok", "soon" (yellow) or "overdue" (red) from the level in percent and the range, whichever is worse."""
    lv = levels(vehicle)
    worst = 0
    if pct is not None:
        worst = 2 if pct <= lv["crit_pct"] else 1 if pct <= lv["warn_pct"] else 0
    if range_km is not None:
        if lv["crit_km"] and range_km <= lv["crit_km"]:
            worst = 2
        elif lv["warn_km"] and range_km <= lv["warn_km"]:
            worst = max(worst, 1)
    return ("ok", "soon", "overdue")[worst]


def levels2(vehicle) -> dict[str, int | None]:
    """The warning levels of the SECOND energy of a car with two: ``warn_pct`` (yellow, 20 % unless set) and ``crit_pct`` (red, none unless set). The battery of a
    plug-in hybrid is empty on purpose - the car then runs on its fuel - so nothing turns red by itself."""
    return {"warn_pct": _get(vehicle, "warn2_pct") or DEFAULT_WARN2_PCT, "crit_pct": _get(vehicle, "crit2_pct") or None}


def state2(vehicle, pct: float | None) -> str:
    """ "ok", "soon" (yellow) or "overdue" (red) for the level of the second energy in percent."""
    if pct is None:
        return "ok"
    lv = levels2(vehicle)
    if lv["crit_pct"] and pct <= lv["crit_pct"]:
        return "overdue"
    return "soon" if pct <= lv["warn_pct"] else "ok"


def unit_for(fuel_type: str | None) -> str:
    """The base unit of the amounts of one energy: kWh for electricity, kg for natural gas, litres for everything else."""
    return {"electric": "kWh", "cng": "kg"}.get(fuel_type or "", "L")


def kinds(vehicle) -> list[dict]:
    """The energies of a car, the first one first: ``kind`` (``main`` / ``second``, as ``fuel.fuel_kind`` says), ``fuel`` (``petrol`` ... ``electric``), ``electric``
    and ``unit`` (``kWh`` / ``kg`` / ``L``). One entry for a car with one energy, two for a plug-in hybrid, a bi-fuel car or a range extender."""
    out = []
    for kind, key in (("main", "fuel_type"), ("second", "fuel2_type")):
        fuel = _get(vehicle, key)
        if fuel:
            out.append({"kind": kind, "fuel": fuel, "electric": fuel == "electric", "unit": unit_for(fuel)})
    return out or [{"kind": "main", "fuel": "petrol", "electric": False, "unit": "L"}]


def kind_unit(vehicle, kind: str | None) -> str:
    """The unit of the amounts of the energy ``kind`` of this car (anything but ``second`` is the first energy)."""
    return unit_for(_get(vehicle, "fuel2_type") if kind == "second" else _get(vehicle, "fuel_type"))


def electric_kind(vehicle) -> str | None:
    """Which energy of the car is electricity - ``main`` (an electric car, a range extender; an older hybrid, whose charges always went into the one list),
    ``second`` (a plug-in hybrid) - or None for a car that cannot be charged."""
    if _get(vehicle, "fuel2_type") == "electric":
        return "second"
    return "main" if _get(vehicle, "fuel_type") in ("electric", "hybrid") else None


def tank_kind(vehicle) -> str | None:
    """Which energy of the car is in a tank (fuel or gas) - ``main`` (petrol, diesel, gas, a plug-in hybrid), ``second`` (the petrol tank of a range extender) -
    or None for a car that has none (an electric car)."""
    if _get(vehicle, "fuel_type") != "electric":
        return "main"
    second = _get(vehicle, "fuel2_type")
    return "second" if second and second != "electric" else None


def locked(vehicle) -> bool:
    """The energy of the car is decided and cannot be changed any more (``vehicles.energy_locked``): every car that was created with the form that asks for it. A
    car of before that only has the old default ("petrol", no second energy) is open: the person has to decide it. A row without the column counts as open."""
    return bool(_get(vehicle, "energy_locked"))


def on_diesel(vehicle) -> bool:
    """A car that has diesel as one of its energies (AdBlue). An older "hybrid" does not say which fuel it burns: it counts, so that nothing is hidden by mistake."""
    return "diesel" in (_get(vehicle, "fuel_type"), _get(vehicle, "fuel2_type")) or _get(vehicle, "fuel_type") == "hybrid"


def has(vehicle, what: str) -> bool:
    """Does the car have this - ``"tank"`` (fuel or gas in a tank), ``"electric"`` (a battery that is charged from a socket), ``"diesel"`` (AdBlue)? A car whose
    energy is not decided yet has everything: nothing may be hidden from a car whose real energy is not known."""
    if not locked(vehicle):
        return True
    if what == "tank":
        return tank_kind(vehicle) is not None
    if what == "electric":
        return electric_kind(vehicle) is not None
    if what == "diesel":
        return on_diesel(vehicle)
    raise ValueError(what)
