"""A conversion per field for the values a plugin sends: one EXPRESSION in the template language Jinja, as Home Assistant users write it, without the
braces - ``value | float / 1000``, ``value == "X"``, ``true if value == 1 else false``. ``value`` is what the plugin sent.

Safety: only an expression can be written (no loops, no statements); it runs in Jinja's sandbox without any global function, with the filters that could
build huge texts taken away and with limits on repeating; only an administrator can write one. Applied in ``connectors.ingest`` BEFORE the usual checks,
so it can never store anything the Plugin API would not take. An empty result (or ``none``) leaves the field out; so does a mistake in the expression."""

from __future__ import annotations

import json
import math
import re
import sqlite3
from functools import lru_cache

from jinja2 import Undefined
from jinja2.sandbox import ImmutableSandboxedEnvironment

from . import connectors

MAX_LENGTH = 200  # of an expression
MAX_RESULT = 500
TEXT_FIELDS = (
    "vin",
    "alarm_state",
    "charge_state",
    "charge_mode",
    "charge_fault",
    "place",
    "street",
    "driver",
    *connectors.DIAG_CHANNELS,
)  # stay text
FIXED = ("vin", "measured_at", "position", "warnings")  # never converted


class _Env(ImmutableSandboxedEnvironment):
    intercepted_binops = frozenset({"*", "**", "%"})

    def call_binop(self, context, operator, left, right):
        if operator == "**" or (operator == "%" and isinstance(left, str)) or (operator == "*" and not _numbers(left, right)):
            raise ValueError(f"'{operator}' is only for numbers")
        return super().call_binop(context, operator, left, right)


def _numbers(*values) -> bool:
    return all(isinstance(v, (int, float)) for v in values)


def _float(value) -> float:
    number = float(str(value).strip().replace(",", "."))
    if not math.isfinite(number):
        raise ValueError("not a number")
    return number


def _int(value) -> int:
    return int(_float(value))


def _replace(value, old, new) -> str:
    text = str(value)
    if len(text) + text.count(str(old)) * len(str(new)) > MAX_RESULT * 4:
        raise ValueError("the text gets too long")
    return text.replace(str(old), str(new))


def _whole(value) -> int:
    """The data bytes as one number: a number as it is, a text read as hex (``"1A F8"``)."""
    if isinstance(value, str):
        return int(value.replace(" ", "") or "x", 16)
    return _int(value)


def _byte(value, n=0) -> int:
    """The n-th data byte counted from the END (0 = the last one)."""
    return (_whole(value) >> (8 * min(max(int(n), 0), 64))) & 0xFF


def _bit(value, n=0) -> bool:
    """Bit n (0 = the lowest) as yes / no."""
    return bool((_whole(value) >> min(max(int(n), 0), 512)) & 1)


def _signed(value, width=2) -> int:
    """The last ``width`` bytes read as a number with a sign (two's complement)."""
    bits = 8 * min(max(int(width), 1), 8)
    number = _whole(value) & ((1 << bits) - 1)
    return number - (1 << bits) if number >> (bits - 1) else number


def _ascii(value) -> str:
    """The data bytes as readable text."""
    number = _whole(value)
    raw = number.to_bytes(min((number.bit_length() + 7) // 8, MAX_RESULT), "big") if number >= 0 else b""
    return "".join(chr(b) for b in raw if 32 <= b < 127)


def _word(value) -> str:
    """A state as a word: small letters, no spaces or dashes (``"Not home"`` = ``not_home``)."""
    from . import habridge

    return habridge._word(value)


def _truth(value):
    """What a state says as yes / no (``on``, ``open``, ``locked``, ``charging`` ... as Home Assistant and the trackers say it) - or nothing."""
    from . import habridge

    return habridge.WORDS.get(habridge._word(value), (None, None))[1]


@lru_cache(maxsize=1)
def _env() -> _Env:
    env = _Env()
    env.globals.clear()
    for name in ("batch", "center", "format", "indent", "slice", "urlize", "urlencode", "wordwrap", "xmlattr", "pprint"):
        env.filters.pop(name, None)
    env.filters.update({"byte": _byte, "bit": _bit, "signed": _signed, "text": _ascii})  # for the bytes of a control unit
    env.filters.update({"word": _word, "truth": _truth})  # for the states of an entity
    env.filters.update({"float": _float, "int": _int, "replace": _replace})  # unlike Jinja's own: no silent 0 for a text
    return env


@lru_cache(maxsize=512)
def _compiled(text: str):
    """One expression is compiled once (it is read with every delivery and every page); a wrong one raises and is not kept."""
    return _env().compile_expression(text, undefined_to_none=False)


def expression(text: str) -> str:
    """The expression as typed, without braces somebody put around it."""
    text = (text or "").strip()
    if text.startswith("{{") and text.endswith("}}"):
        text = text[2:-2].strip()
    return text[:MAX_LENGTH]


_OWN = (  # the messages of this module (and of the sandbox) that a person reads in the output box: shown in the language of the app
    (re.compile(r"^'(.+)' is only for numbers$"), "conv.err_numbers"),
    (re.compile(r"^not a number$"), "conv.err_nan"),
    (re.compile(r"^the text gets too long$"), "conv.err_long"),
    (re.compile(r"^there is no such name"), "conv.err_name"),
    (re.compile(r"^division by zero$|^float division by zero$"), "conv.err_zero"),
    (re.compile(r"^No filter named '(.+?)'"), "conv.err_filter"),
    (re.compile(r"^unexpected end of template"), "conv.err_end"),
)


def tr(message: str, t) -> str:
    """The message in the language of the app, when it is one of ours; the wording of the expression language itself (a typing mistake) stays as it came."""
    for pattern, key in _OWN:
        found = pattern.search(message.strip())
        if found:
            return t(key, what=found.group(1) if found.groups() else "")
    return message


_REFUSALS = (  # why the intake refuses a value (connectors.py): the API answers in English, a person reads it in the language of the app
    (r"^'locked' must be true \(locked\) or false", "ref.locked"),
    (r"^'(?P<what>.+?)' must be true \(open\), false \(closed\)", "ref.open"),
    (r"^'(?P<what>.+?)' must be true or false\.$", "ref.bool"),
    (r"^'(?P<what>.+?)' must be a number between (?P<low>\S+) and (?P<high>\S+)\.$", "ref.range"),
    (r"^'(?P<what>.+?)' must be a number from (?P<low>\S+) to (?P<high>\S+) \(bar\)", "ref.range"),
    (r"^'(?P<what>.+?)' must be a whole number from (?P<low>\S+) to (?P<high>\S+?)\.$", "ref.whole"),
    (r"^'(?P<what>.+?)' must be a number of kilometres", "ref.number"),
    (r"^'(?P<what>.+?)' may be at most (?P<max>\d+) characters", "ref.long"),
    (r"^'(?P<what>.+?)' may hold at most (?P<max>\d+)", "ref.many"),
    (r"^'(?P<what>.+?)' must be one of:? (?P<list>.+?)\.$", "ref.one_of"),
    (r"^'(?P<what>.+?)' must be 1, 2 or 3", "ref.priority"),
    (r"^'vin' must be text with letters", "ref.vin"),
    (r"^The VIN does not match", "ref.vin_other"),
    (r"^'(?P<what>.+?)' must be an? (?:ISO )?time", "ref.time"),
    (r"^'position' (?:needs lat and lon|must be an object)", "ref.position"),
    (r"^'(?P<what>.+?)' must be a text, number, true/false or null", "ref.simple"),
    (r"^'(?P<what>.+?)' must be a text, an object or null", "ref.warning"),
    (r"^'(?P<what>.+?)' knows (?P<list>.+?) - not (?P<not>.+?)\.$", "ref.keys"),
    (r"^'(?P<what>.+?)' must be (?:a )?text\.$", "ref.text"),
    (r"^'(?P<what>.+?)' must be an object", "ref.object"),
    (r"^'(?P<what>.+?)': the (?:name|code) '(?P<name>.*)' must be lower-case", "ref.name"),
    (r"^Unknown field\(s\): (?P<list>.+?)\. Allowed:", "ref.unknown"),
)


def tr_refusal(message: str, t) -> str:
    """Why a value was refused, in the language of the app; a reason not listed here stays as it came."""
    for pattern, key in _REFUSALS:
        found = re.search(pattern, str(message).strip())
        if found:
            return t(key, **found.groupdict())
    return str(message)


def check(text: str) -> None:
    """Raises ``ValueError`` when the expression itself is wrong (no value needed)."""
    try:
        _env().compile_expression(expression(text))
    except Exception as exc:
        raise ValueError(str(exc)[:120] or type(exc).__name__) from None


def run(text: str, value, attr: dict | None = None):
    """``value`` converted by the expression (``attr``: the attributes of an entity, where the value comes from one); raises ``ValueError`` with a short message."""
    try:
        made = _compiled(expression(text))(value=value, attr=dict(attr or {}))
        if isinstance(made, Undefined):  # an unknown name, or something the sandbox does not give away
            raise ValueError("there is no such name; the value is called 'value'")
        if not isinstance(made, (str, int, float, bool, type(None))):
            made = str(made)
    except Exception as exc:  # whatever a person typed: a message, never a fault of the intake
        raise ValueError(str(exc)[:120] or type(exc).__name__) from None
    return made


SKIP = object()


def one(value, rule: str, field: str = "", attr: dict | None = None):
    """The value after the expression, or ``SKIP``; raises ``ValueError``."""
    if value is None or isinstance(value, (dict, list)) or not rule:
        return value
    made = run(rule, value, attr)
    if made is None:
        return SKIP
    if isinstance(made, str):
        text = made.strip()[:MAX_RESULT]
        if text == "":
            return SKIP
        if field in TEXT_FIELDS:
            return text
        if text.lower() in ("true", "false"):
            return text.lower() == "true"
        try:
            made = _float(text)
        except ValueError:
            return text
    if isinstance(made, float):
        if not math.isfinite(made):
            raise ValueError("not a number")
        made = int(made) if made.is_integer() else round(made, 6)
    return str(made) if field in TEXT_FIELDS else made


def apply(data: dict, rules: dict[str, str]) -> tuple[dict, dict[str, str]]:
    """``(the delivery after the conversions, {field left out: why})``. In an object (doors, tyres ...) the expression works on every member."""
    if not rules or not isinstance(data, dict):
        return data, {}
    out, left = {}, {}
    for field, value in data.items():
        rule = rules.get(field)
        parts = {name: rules.get(f"{field}.{name}") or rule for name in value} if isinstance(value, dict) else {}  # one door, one tyre
        if not (rule or any(parts.values())) or field in FIXED:
            out[field] = value
            continue
        try:
            if isinstance(value, dict):
                members = {name: one(v, parts[name]) for name, v in value.items()}
                made = {name: v for name, v in members.items() if v is not SKIP} or SKIP
            else:
                made = one(value, rule, field)
        except ValueError as exc:
            left[field] = f"rule: {exc}"
            continue
        if made is SKIP:
            left[field] = "rule"
        else:
            out[field] = made
    return out, left


def merge(conn: sqlite3.Connection, addon_pk: int, typed: dict[str, str]) -> None:
    """Takes over what a page showed: an empty field removes its expression, a field the page did not show keeps it."""
    if typed:
        rules = read(conn, addon_pk) | {k: v for k, v in typed.items()}
        save(conn, addon_pk, rules)


def clean(raw) -> dict[str, str]:
    """``{field: expression}`` with only what is there."""
    if not isinstance(raw, dict):
        return {}
    return {
        str(k)[:40]: expression(v) for k, v in raw.items() if isinstance(v, str) and expression(v) and str(k) not in ("", "row.")
    }  # (no rule without a place)


def read(conn: sqlite3.Connection, addon_pk: int | None) -> dict[str, str]:
    if addon_pk is None:
        return {}
    row = conn.execute("SELECT rules FROM vehicle_addons WHERE id = ?", (addon_pk,)).fetchone()
    return parse(row["rules"]) if row else {}


def parse(stored: str | None) -> dict[str, str]:
    """The column ``rules`` of an installed plugin as read from the database."""
    try:
        return clean(json.loads(stored)) if stored else {}
    except ValueError:
        return {}


def save(conn: sqlite3.Connection, addon_pk: int, rules: dict) -> None:
    kept = clean(rules)
    conn.execute("UPDATE vehicle_addons SET rules = ? WHERE id = ?", (json.dumps(kept, ensure_ascii=False) if kept else None, addon_pk))
