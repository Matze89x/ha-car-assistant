"""What a row of the Home Assistant plugin said in its old fields (attribute, unit, factor, offset, the words for yes, "above", "invert", the words of the
states) as ONE Jinja expression - the page shows only that. An expression is taken only where it reads the same as the fields did; everything else stays
as it is (and keeps working) until the person writes a correction of their own."""

from __future__ import annotations

from . import habridge, transform

KEPT = ("text", "track")  # no correction of a value: the text a warning shows and the drives of a tracker keep their own field


def _num(number: float) -> str:
    return f"{number:.12g}"


def _words(words) -> str:
    return "[" + ", ".join(repr(habridge._word(w)) for w in words) + "]"


def _number(slot, state: dict, opts: dict, src: str) -> str:
    chosen = str(opts.get("unit") or "auto")
    scale, offset = opts.get("scale"), opts.get("offset")
    if chosen == "auto" and scale is None and offset is None and not opts.get("attribute"):
        return ""  # the unit of the entity is turned into the right one by itself
    if chosen == "auto" and slot.unit and not opts.get("attribute") and (state.get("attributes") or {}).get("unit_of_measurement"):
        raise ValueError("unit")  # (the unit of the entity may be switched in Home Assistant: only the old fields follow it)
    unit = "" if chosen == "raw" else (chosen if chosen != "auto" else "")
    expr = f"{src} | float"
    if unit:
        zero, one, two = (habridge.convert(slot.unit, unit, x, slot.key) for x in (1.0, 2.0, 3.0))
        if None in (zero, one, two) or abs((two - one) - (one - zero)) > 1e-9:
            raise ValueError("unit")  # (not a straight line: miles per gallon)
        factor, shift = one - zero, zero - (one - zero)
        if abs(factor - 1) > 1e-12:
            expr += f" * {_num(factor)}"
        if abs(shift) > 1e-9:
            expr += f" + ({_num(shift)})"
    if (scale is not None and scale != 1) or offset:
        if " + " in expr:
            expr = f"({expr})"
        if scale is not None and scale != 1:
            expr += f" * {_num(scale)}"
        if offset:
            expr += f" + ({_num(offset)})"
    return expr


def _flag(state: dict, opts: dict, src: str) -> str:
    invert = bool(opts.get("invert"))
    said = f" if {src} | word not in ['', 'none', 'unknown', 'unavailable'] else none"  # (an attribute that says nothing is no "no")
    if opts.get("yes"):
        return f"{src} | word {'not in' if invert else 'in'} {_words(opts['yes'])}" + (said if opts.get("attribute") else "")
    if opts.get("above") is not None:
        return f"{src} | float {'<=' if invert else '>'} {_num(opts['above'])}" + (said if opts.get("attribute") else "")
    if not invert:
        return src if opts.get("attribute") else ""
    domain = str(state.get("entity_id") or "").split(".")[0]
    if domain in ("lock", "cover", "climate"):  # these say yes and no in words of their own
        raise ValueError("invert")
    reversed_class = domain == "binary_sensor" and (state.get("attributes") or {}).get("device_class") == "lock"  # "on" = unlocked
    meant = f"{src} | truth" if reversed_class else f"({src} | truth) == false"
    return f"{meant} if ({src} | truth) is not none else none"


def _fault(state: dict, opts: dict, src: str) -> str:
    if not opts.get("invert"):
        return src if opts.get("attribute") else ""
    if str(state.get("entity_id") or "").split(".")[0] not in ("binary_sensor", "switch", "input_boolean"):
        raise ValueError("invert")
    return f"{src} | word not in ['on', 'true', 'yes', '1', 'problem', 'detected']"


def expression(slot, state: dict, opts: dict) -> str:
    if slot.kind == "number" and str(state.get("entity_id") or "").split(".")[0] in ("input_text", "text"):
        raise ValueError("typed")  # (a figure a person types is read with its thousands marks: only the old fields do that)
    src = f"attr['{opts['attribute']}']" if opts.get("attribute") else "value"
    if slot.kind in ("number", "tyre", "coord"):
        return _number(slot, state, opts, src)
    if slot.kind in ("bool", "closure", "warning"):
        return _flag(state, opts, src)
    if slot.kind == "fault":
        return _fault(state, opts, src)
    if slot.kind == "state" and opts.get("words"):
        expr = src
        for name, words in reversed(list(opts["words"].items())):
            expr = f"{name!r} if {src} | word in {_words(words)} else ({expr})"
        return expr
    return src if opts.get("attribute") else ""


def migrated(slot, entity: str, opts: dict, states: dict[str, dict] | None) -> dict:
    """The options of a row with the old fields written as its correction - or as they are, where that cannot be said (or cannot be checked now)."""
    if slot is None or opts.get("jinja") or slot.kind not in habridge.JINJA_KINDS:
        return opts
    state = (states or {}).get(entity)
    if state is None:
        return opts
    try:
        rule = expression(slot, {**state, "entity_id": entity}, opts)
        if not rule or len(rule) > transform.MAX_LENGTH:
            return opts
        transform.check(rule)
    except (ValueError, TypeError, ZeroDivisionError):
        return opts
    new = {k: v for k, v in opts.items() if k in (*KEPT, "name")}
    new["jinja"] = rule
    return new if _reads_the_same(slot, entity, state, opts, new) else opts


# What an entity may say another day. The check at the value of this moment is not enough: "umgedreht" or a yes-word reads alike now and differently later.
PROBES = (
    "on",
    "off",
    "true",
    "false",
    "yes",
    "no",
    "1",
    "0",
    "-3",
    "5",
    "5.0",
    "12.5",
    "1,5",
    "86.010",
    "100",
    "1000000",
    "0042",
    "locked",
    "unlocked",
    "LOCKED",
    "open",
    "opening",
    "closed",
    "closing",
    "home",
    "not_home",
    "charging",
    "waiting",
    "problem",
    "detected",
    "ok",
    "heat",
    "none",
    "unknown",
    "unavailable",
    "",
    "banana",
)
ATTR_PROBES = (
    None,
    True,
    False,
    0,
    1,
    5,
    12.5,
    "0",
    "5",
    "on",
    "off",
    "true",
    "false",
    "locked",
    "0042",
    "none",
    "unknown",
    "unavailable",
    "",
    "banana",
)

ABSENT = object()  # the entity has no such attribute


def _own_values(opts: dict) -> list[str]:
    """The words and limits the person named, and what lies next to them."""
    found = [str(w) for w in opts.get("yes") or ()] + [str(w) for words in (opts.get("words") or {}).values() for w in words]
    found += [w.upper() for w in found] + [w.replace(" ", "-") for w in found]
    if opts.get("above") is not None:
        found += [_num(opts["above"] + step) for step in (-1.0, -0.001, 0.0, 0.001, 1.0)]
    return found


def _reads_the_same(slot, entity: str, state: dict, old: dict, new: dict) -> bool:
    """Does the expression read what the fields read - for every value this entity (or the attribute) may say?"""
    attrs = dict(state.get("attributes") or {})
    values = [state.get("state"), *PROBES, *_own_values(old)]
    attribute = old.get("attribute")
    if attribute:
        found = [attrs.get(attribute), *ATTR_PROBES, *_own_values(old)]
        cases = [
            (value, x) for value in (state.get("state"), "on", "off", "unavailable", "unknown", "5") for x in [*found, ABSENT]
        ]  # (ABSENT: no such attribute)
        cases += [(value, attrs.get(attribute, ABSENT)) for value in values]
    else:
        cases = [(value, ABSENT) for value in values]
    for value, x in cases:
        said = dict(attrs)
        if attribute:
            said.pop(attribute, None)
            if x is not ABSENT:
                said[attribute] = x
        states = {entity: {**state, "state": value, "attributes": said}}
        before, after = (habridge.read(slot, entity, o, states) for o in (old, new))
        if (before.ok, before.value) != (after.ok, after.value) or (slot.kind == "warning" and before.ok and before.text != after.text):
            return False
    return True


def hidden(opts: dict) -> dict[str, str]:
    """Old fields that stay, as the form sends them (hidden: there is nothing to see, saving must not lose them)."""
    out: dict[str, str] = {}
    for name in ("attribute", "unit", "scale", "offset", "above"):
        if opts.get(name) is not None:
            out[name] = str(opts[name])
    if opts.get("invert"):
        out["invert"] = "1"
    if opts.get("yes"):
        out["yes"] = ", ".join(opts["yes"])
    for state, words in (opts.get("words") or {}).items():
        out[f"w_{state}"] = ", ".join(words)
    return out
