"""A setting of the type ``items`` (docs/plugins.md, "Items"): a catalogue of rows, each with a switch (No / Yes) and, while it is Yes, a few small fields of its own.

A plugin that offers many things the person may use one by one (a list of readings, a list of checks, ...) writes them as ``catalog`` rows. The settings page draws
one window per row: the name on the left, No / Yes on the right, the fields of the row below while it says Yes. A row may name an ``interface`` of the Plugin API: Yes
takes it for this plugin on this car, No gives it back (``claims.py``, like the menu of the type ``interfaces``). ``custom`` lets the person add rows of their own
(a name and the same fields). Everything is stored as ONE setting - a JSON text - and a service reads it as an object::

    {"volt": {"on": true, "address": "..", "factor": 1.5}, "rpm": {"on": false}, "_custom": [{"id": "my_row", "address": ".."}]}

A row that was switched off carries only ``{"on": false}`` (a decided No); a row that was never decided is not there. The app knows nothing about what a row means.
"""

from __future__ import annotations

import functools
import json
import re
import unicodedata

from markupsafe import Markup, escape

from . import claims, connectors, slugs
from .status import CHANNEL_ICONS

ID = re.compile(r"^[a-z][a-z0-9_]{0,31}$")  # the id of a row (also of an own row the person adds)
FIELD_KEY = re.compile(r"^[a-z][a-z0-9_]{0,23}$")
MAX_FIELDS = 12  # small fields of a row (8 until 2026-12-19, 10 until 2026-12-20; more is additive, an older package keeps working)
MAX_VALUE = 1_000_000  # the stored text of the whole setting (a guard, not a limit on rows)
MAX_SELECT = 16  # choices of a select field
MAX_SEARCH = 300  # entries of the search of a text field
TEXT_DEFAULT, TEXT_MAX = 80, 200  # how long a text field may be (``max_length``)
RESERVED = ("on", "id")  # names a field of a row may not have (the switch, the id of an own row)
CUSTOM = "_custom"  # where the own rows are stored - and the headings of ``headers`` (``"kind": "header"``)
GROUPED = (
    "doors",
    "windows",
    "lights",
    "tyre_pressure_bar",
)  # channels that take several values at once (hidden by ``single`` on the field)
HEADER = "header"
TONES = (
    1,
    6,
    2,
    3,
    4,
    7,
)  # the colours of the headings, in turn: blue, red, green, orange, violet, teal (static/pc-core.css .mi-ic.c1 ...); entries above the first heading are grey
TONE_NONE = 5
ORDER = "_order"  # where the order of a ``sortable`` catalogue is stored: the ids of all its rows
KINDS = (
    "text",
    "number",
    "select",
    "interface",
    "value",
)  # ``interface``: the person picks a field of the Plugin API this row fills (the app lists them all, a held one is greyed out); ``value``: a line the person only
# READS - a label and a text (``default``) until the service writes its own per row (``<setting>.<row>.<field>``, ``write_line``)


# ------------------------------------------------------------------ the manifest


def _num(value) -> float | None:
    return float(value) if isinstance(value, int | float) and not isinstance(value, bool) else None


def clean_fields(raw) -> list[dict]:
    """The small fields of a row (or of an own row): ``key``, ``type`` (text / number / select / interface / value), ``label``, ``placeholder``, ``unit``, ``min`` / ``max`` /
    ``step`` (number), ``options`` (select, at most 16), ``max_length`` (text, 80 by default, 200 at most), ``required``, ``default``, ``l10n``. A ``value`` is no
    input: a line to read (its ``label``, may be empty, and its text - the ``default`` until the service writes one)."""
    from .addons import _l10n, _options, _text, clean_show_if

    out: list[dict] = []
    for item in (raw if isinstance(raw, list) else [])[:MAX_FIELDS]:
        key = item.get("key") if isinstance(item, dict) else None
        if not isinstance(key, str) or not FIELD_KEY.match(key) or key in RESERVED or any(x["key"] == key for x in out):
            continue
        kind = item.get("type") if item.get("type") in KINDS else "text"
        field: dict = {"key": key, "type": kind, "label": _text(item, "label", 40) or (key if kind != "value" else "")}
        if kind == "value" and item.get("at") == "raw":  # written behind the heading of the raw data
            field["at"] = "raw"
        if kind == "value" and item.get("box") is True:  # drawn as a box at the foot of the row
            field["box"] = True
        if kind == "interface" and item.get("single") is True:  # one value per row: the channels that take many are not offered
            field["single"] = True
        if kind == "value" and _text(
            item, "text", 120
        ):  # a line the APP fills: the text with ``{id}`` = the row, or what the field ``unless`` holds
            field["text"] = _text(item, "text", 120)
            if isinstance(item.get("unless"), str) and FIELD_KEY.match(item["unless"]):
                field["unless"] = item["unless"]
        if kind == "select":
            options = _options(item, "options", l10n=True)[:MAX_SELECT]
            if options:
                field["options"] = options
            else:
                field["type"] = kind = "text"
        if kind == "text":
            length = item.get("max_length")
            field["max_length"] = (
                length if isinstance(length, int) and not isinstance(length, bool) and 1 <= length <= TEXT_MAX else TEXT_DEFAULT
            )
            if item.get("hex") is True:  # the field takes hex: a small converter stands in it
                field["hex"] = True
            entries = []  # a search: known values to pick in a window (the field stays free to type)
            for o in (item.get("search") if isinstance(item.get("search"), list) else [])[:MAX_SEARCH]:
                if not (isinstance(o, dict) and _text(o, "value", TEXT_MAX) and len(_text(o, "value", TEXT_MAX)) <= field["max_length"]):
                    continue
                entry = {"value": _text(o, "value", TEXT_MAX), "label": _text(o, "label", 60) or _text(o, "value", TEXT_MAX)}
                if _text(o, "hint", 120):
                    entry["hint"] = _text(o, "hint", 120)
                if _l10n(o.get("l10n"), {"label": 60, "hint": 120}):
                    entry["l10n"] = _l10n(o.get("l10n"), {"label": 60, "hint": 120})
                entries.append(entry)
            if entries:
                field["search"] = entries
        if kind == "number":
            for bound in ("min", "max", "step"):
                if (number := _num(item.get(bound))) is not None:
                    field[bound] = number
        if _text(item, "help", 200):  # a short explanation behind a "?"
            field["help"] = _text(item, "help", 200)
        for name, width in (("placeholder", 80), ("unit", 16)):
            if kind not in ("select", "value") and _text(item, name, width):
                field[name] = _text(item, name, width)
        if (
            item.get("width") == "half" and kind != "value"
        ):  # two such fields side by side in one line (a short field is half wide on its own: text up to 16 characters)
            field["width"] = "half"
        if item.get("required") is True and kind != "value":
            field["required"] = True
        if item.get("once") is True and kind in ("text", "number", "select"):  # written once, then fixed (like a field of a page)
            field["once"] = True
        default = item.get("default")
        if kind == "number" and _num(default) is not None:
            field["default"] = _num(default)
        elif kind == "text" and _text(item, "default", field["max_length"]):
            field["default"] = _text(item, "default", field["max_length"])
        elif kind == "select" and default in {o["value"] for o in field["options"]}:
            field["default"] = default
        elif kind == "value" and _text(item, "default", TEXT_MAX):
            field["default"] = _text(item, "default", TEXT_MAX)
        elif kind == "interface" and default in interface_names():  # a WISH: preselected while that field is free
            field["default"] = default
        if (
            cond := clean_show_if(item.get("show_if"))
        ) and kind != "value":  # shown only while a NEIGHBOUR field of the same row has these values
            field["show_if"] = cond
        limits = {"label": 40, "default": TEXT_MAX} if kind == "value" else {"label": 40, "placeholder": 80, "unit": 16, "help": 200}
        if _l10n(item.get("l10n"), limits):
            field["l10n"] = _l10n(item.get("l10n"), limits)
        out.append(field)
    keys = {x["key"] for x in out}
    for fd in out:  # a condition may name only ANOTHER field of the same row; any other is dropped (the field is then always shown)
        if "show_if" in fd and not _cond_keys(fd["show_if"]) <= keys - {fd["key"]}:
            del fd["show_if"]
    return out


def _cond_keys(cond: dict) -> set[str]:
    return {cond["key"]} if "key" in cond else {k for c in cond.get("all", cond.get("any", [])) for k in _cond_keys(c)}


def holds(cond: dict, got: dict) -> bool:
    """Does the condition of a field (``show_if`` of a field of a row) hold for the values of its row? An empty field is the empty text."""
    if "all" in cond:
        return all(holds(c, got) for c in cond["all"])
    if "any" in cond:
        return any(holds(c, got) for c in cond["any"])
    current = got.get(cond["key"])
    current = "" if current is None else str(current)
    if "equals" in cond:
        return current == cond["equals"]
    if "not" in cond:
        return current != cond["not"]
    if "in" in cond:
        return current in cond["in"]
    if "not_in" in cond:
        return current not in cond["not_in"]
    return True  # ("has" is for a multiselect: a row has none)


def clean_field(f: dict) -> dict:
    """What the setting ``f`` of the type ``items`` adds to its cleaned form: ``catalog`` (the rows) and ``custom`` (own rows). Empty = nothing to show."""
    from .addons import _l10n, _text

    rows: list[dict] = []
    shared = [
        x for x in (f.get("fields") if isinstance(f.get("fields"), list) else []) if isinstance(x, dict)
    ]  # the fields EVERY row has, declared once
    for item in f.get("catalog") if isinstance(f.get("catalog"), list) else []:
        rid = item.get("id") if isinstance(item, dict) else None
        if not isinstance(rid, str) or not ID.match(rid) or any(r["id"] == rid for r in rows):
            continue
        own = [x for x in (item.get("fields") if isinstance(item.get("fields"), list) else []) if isinstance(x, dict)]
        values = (
            item.get("values") if isinstance(item.get("values"), dict) else {}
        )  # per row: the default of a field (its own or a shared one)
        merged = [{**x, "default": values[x.get("key")]} if x.get("key") in values else x for x in (*shared, *own)]
        row: dict = {"id": rid, "label": _text(item, "label", 60) or rid, "fields": clean_fields(merged)}
        base = {
            x["key"]: x for x in clean_fields([*shared, *own])
        }  # a default that does not fit its field (a bad number) leaves the default of the field itself
        for fd in row["fields"]:
            if fd["key"] in values and "default" not in fd and "default" in base.get(fd["key"], {}):
                fd["default"] = base[fd["key"]]["default"]
        for name, width in (("group", 40), ("help", 200)):
            if _text(item, name, width):
                row[name] = _text(item, name, width)
        from . import icons

        if item.get("icon") in icons.ICONS:
            row["icon"] = item["icon"]  # a chip before the name, like in the list of the menu
        if item.get("default") is True:
            row["default"] = True
        if (
            item.get("interface") in connectors.CLAIMABLE and item["interface"] != "measured_at"
        ):  # (a field of the Plugin API: Yes takes it)
            row["interface"] = item["interface"]
        if _l10n(item.get("l10n"), {"label": 60, "help": 200, "group": 40}):
            row["l10n"] = _l10n(item.get("l10n"), {"label": 60, "help": 200, "group": 40})
        from .addons import clean_show_if

        if cond := clean_show_if(item.get("show_if")):  # the row is drawn only while the condition holds; what is stored stays
            row["show_if"] = cond
        rows.append(row)
    out: dict = {"catalog": rows}
    if f.get("label_from_channel") is True:  # the rows are named by the channel their id is, not by the package
        out["label_from_channel"] = True
    if f.get("show_id") is True:  # the line under a small row names the row's id, too
        out["show_id"] = True
    if f.get("sortable") is True and (
        rows or isinstance(f.get("custom"), dict)
    ):  # the person puts the rows in order; stored as ``_order`` (own rows: the order of ``_custom``)
        out["sortable"] = True
    if (
        isinstance(f.get("include"), str) and f["include"]
    ):  # another list is drawn and sorted in this one; ``link_includes`` says whether it can
        out["include"] = f["include"]
    custom = f.get("custom")
    if isinstance(custom, dict):
        limit = custom.get("max_rows")
        out["custom"] = {
            "label": _text(custom, "label", 60),
            **(
                {"name": False} if custom.get("name") is False else {}
            ),  # no name field: the app gives an own row its id itself (row_1, row_2, ...)
            "max_rows": limit if isinstance(limit, int) and not isinstance(limit, bool) and limit >= 1 else 0,  # 0 = as many as wanted
            "fields": [  # (no wish in an own row: the person says what it fills)
                {k: v for k, v in fd.items() if not (k == "default" and fd["type"] == "interface")}
                for fd in clean_fields(custom.get("fields"))
            ],
            **({"l10n": _l10n(custom.get("l10n"), {"label": 60})} if _l10n(custom.get("l10n"), {"label": 60}) else {}),
        }
        from . import icons

        if custom.get("icon") in icons.ICONS:  # one chip for every own row
            out["custom"]["icon"] = custom["icon"]
        heads = f.get("headers")
        if isinstance(heads, dict):  # a second kind of own entry: a heading (only text fields; none given = one field ``title``)
            hf = [{k: v for k, v in fd.items() if k != "once"} for fd in clean_fields(heads.get("fields")) if fd["type"] == "text"] or [
                {"key": "title", "type": "text", "label": "", "required": True, "max_length": 60}
            ]
            out["headers"] = {
                "label": _text(heads, "label", 60),
                "fields": hf,
                **({"l10n": _l10n(heads.get("l10n"), {"label": 60})} if _l10n(heads.get("l10n"), {"label": 60}) else {}),
            }
    return out


def link_includes(fields: list[dict]) -> None:
    """``include`` of a list (docs/plugins.md) is kept only where the two can be drawn as ONE list: the including one holds own rows only and is ``sortable``,
    the included one is a catalogue without own rows, sorting and groups; both stand on the same tab and nothing of them hides (``show_if`` - of the setting or
    of the heading above it). Anywhere else the key is taken away and both lists are drawn on their own. Writes ``include_ids`` (the catalogue's order)."""
    place: dict[str, tuple[int, bool, dict]] = {}  # list -> (its tab, whether it can hide, the field)
    tab, under_section, under_group = 0, False, False
    for f in fields:
        kind = f.get("type")
        if kind == "tab":
            tab, under_section, under_group = tab + 1, False, False
        elif kind == "section":
            under_section, under_group = bool(f.get("show_if")), False
        elif kind == "group":
            under_group = bool(f.get("show_if"))
        elif kind == "items":
            place[f["key"]] = (tab, under_section or under_group or bool(f.get("show_if")), f)
    taken: set[str] = set()
    for f in fields:
        wish = f.pop("include", None)
        f.pop("include_ids", None)
        if f.get("type") != "items" or wish not in place or wish == f["key"] or wish in taken:
            continue
        (tab, hides, _), (other_tab, other_hides, other) = place[f["key"]], place[wish]
        if (
            tab == other_tab
            and not (hides or other_hides)
            and f.get("custom")
            and f.get("sortable")
            and not f.get("catalog")
            and other.get("catalog")
            and not (other.get("custom") or other.get("sortable") or any(r.get("group") for r in other["catalog"]))
        ):
            f["include"], f["include_ids"] = wish, [r["id"] for r in other["catalog"]]
            taken.add(wish)


def joined_fields(fields: list[dict]) -> list[dict]:
    """The fields as a page draws them: a list that another one on the SAME page includes is no field of its own - the including one carries it as ``joined``.
    A fold or a heading that held nothing else goes with it. ``fields`` = what the page draws (all settings, or one step of a set-up)."""
    there = {f["key"]: f for f in fields if f.get("type") == "items"}
    gone = {f["include"] for f in there.values() if f.get("include") in there}
    if not gone:
        return fields
    out = [
        {**f, "joined": there[f["include"]]} if f.get("include") in gone else f
        for f in fields
        if not (f.get("type") == "items" and f["key"] in gone)
    ]
    for head, ends in (("group", ("group", "section", "tab")), ("section", ("section", "tab"))):

        def held(listed: list[dict], at: int, ends=ends) -> bool:
            return at + 1 < len(listed) and listed[at + 1].get("type") not in ends

        had = {f["key"] for n, f in enumerate(fields) if f.get("type") == head and held(fields, n)}
        out = [f for n, f in enumerate(out) if not (f.get("type") == head and f["key"] in had and not held(out, n))]
    return out


def entries(view_: dict, joined: dict | None, raw) -> list[tuple[str, int, dict]]:
    """The rows of a list in the order they are drawn: ``("own", n, row)`` - ``n`` is its place among the OWN rows, the name of its fields - and, for a list
    that includes another one, ``("fixed", 0, row)`` between them as ``_order`` says. A fixed row follows the own row before it; one that is not named in
    ``_order`` stands at the top. It takes the colour of the heading above it."""
    own = (view_.get("custom") or {}).get("rows") or []
    if joined is None:
        return [("own", n, row) for n, row in enumerate(own)]
    value = parse(raw)
    fixed = {row["id"]: row for group in joined["groups"] for row in group["rows"]}
    waiting: dict[str, list[int]] = {}  # id of an own row -> its places (a page drawn again may hold a name twice, or none yet)
    for n, got in enumerate(g for g in value.get(CUSTOM) or [] if isinstance(g, dict)):
        waiting.setdefault(str(got.get("id") or ""), []).append(n)
    after: dict[int, list[str]] = {}  # place of an own row -> the fixed rows that follow it (-1: before the first)
    at, placed = -1, set()
    for entry in value.get(ORDER) or []:
        if not isinstance(entry, str):
            continue
        if entry.startswith("@"):
            if entry[1:] in fixed and entry[1:] not in placed:
                placed.add(entry[1:])
                after.setdefault(at, []).append(entry[1:])
        elif waiting.get(entry):
            at = waiting[entry].pop(0)
    out = [("fixed", 0, fixed[rid]) for rid in [*(r for r in fixed if r not in placed), *after.get(-1, [])]]
    for n, row in enumerate(own):
        out.append(("own", n, row))
        out += [("fixed", 0, fixed[rid]) for rid in after.get(n, [])]
    tone = TONE_NONE
    for i, (kind, n, row) in enumerate(out):
        if kind == "fixed":
            out[i] = (kind, n, {**row, "tone": tone})
        elif row.get("header"):
            tone = row["tone"]
    return out


def _drawn_order(f: dict, form: dict, final: list[tuple[str, str, bool]], before: dict) -> list[str]:
    """``_order`` of a list that includes another one: its own rows by their id and, as ``@<id>``, the rows of the other list, in the order of the page.
    Nothing moved (the other rows first, as their catalogue lists them) = ``[]``, as before. A form without those rows (a step of a set-up) keeps what is stored."""
    key, head = f["key"], f"{f['include']}__"
    if not any(k.startswith(head) and k.endswith("__at") for k in form):
        here = {rid for rid, _, _ in final}
        return [e for e in before.get(ORDER) or [] if isinstance(e, str) and (e.startswith("@") or e in here)]
    own = {int(base[len(key) + 3 : -2]): rid for rid, base, _ in final}  # base = ``<key>__~<n>__``
    drawn: list[str] = []
    seen: set[str | int] = set()
    for k in form:  # (the form's order = the page's)
        if k.startswith(head) and k.endswith("__at"):
            rid = k[len(head) : -len("__at")]
            if rid in f["include_ids"] and rid not in seen:
                seen.add(rid)
                drawn.append(f"@{rid}")
        elif m := re.match(rf"{re.escape(key)}__~(\d+)__", k):
            n = int(m.group(1))
            if n in own and n not in seen:
                seen.add(n)
                drawn.append(own[n])
    untouched = [f"@{rid}" for rid in f["include_ids"]] + [rid for rid, _, _ in final]
    return [] if drawn == untouched else drawn


CATEGORY = {
    "drive": (
        "speed_kmh",
        "speed_limit_kmh",
        "heading_deg",
        "ignition",
        "odometer_km",
        "parking_brake",
        "lights",
        "driver",
        *sorted(c for c in connectors.CLOSURE_CHANNELS if c.startswith("lights.")),
    ),
    "engine": (
        "gearbox_oil_temp_c",
        "clutch_temp_c",
        "gear",
        "engine_rpm",
        "boost_bar",
        "rail_pressure_bar",
        "air_mass_g_s",
        "exhaust_temp_c",
        "nox_ppm",
    ),
    "energy": (
        "range_km",
        "electric_range_km",
        "fuel_amount",
        "fuel_level_pct",
        "adblue_level_pct",
        "adblue_range_km",
        "consumption_kwh_100km",
        "consumption_l_100km",
    ),
    "charge": (
        "battery_pct",
        "battery_12v_v",
        "battery_12v_pct",
        "charging",
        "plugged",
        "charge_current_a",
        "charge_current_limit_a",
        "charge_fault",
        "charge_limit_pct",
        "charge_minutes_left",
        "charge_mode",
        "charge_phases",
        "charge_power_kw",
        "charge_session_kwh",
        "charge_session_minutes",
        "charge_state",
        "charge_temp_c",
        "charge_total_kwh",
        "charge_voltage_v",
    ),
    "temp": ("cabin_temp_c", "outside_temp_c", "target_temp_c", "climate_on", "coolant_temp_c", "oil_temp_c"),
    "service": (
        "dpf_soot_g",
        "dpf_soot_warn_g",
        "dpf_soot_max_g",
        "oil_ash_max_g",
        "dpf_regen_km_since",
        "dpf_regen_h_since",
        "dpf_regen_aborted",
        "oil_ash_g",
        "dpf_temp_before_c",
        "dpf_temp_after_c",
        "dpf_pressure_hpa",
        "dpf_regen_l_since",
        "oil_change_due_days",
        "oil_change_due_km",
        "oil_level_pct",
        "oil_warning",
        "washer_low",
        "coolant_low",
        "brake_fluid_low",
        "brake_pad_warning",
        "additive_level_pct",
        "service_due_days",
        "service_due_km",
        "warnings",
    ),
    "body": ("doors", "windows", "locked", "alarm_state", *sorted(c for c in connectors.CLOSURE_CHANNELS if not c.startswith("lights."))),
    "tyres": ("tyre_pressure_bar", *sorted(connectors.TYRE_CHANNELS)),
    "diag": connectors.DIAG_CHANNELS,
}  # the groups of the list of interfaces (the rest is "info": position, vehicle number); a text ``iface.cat.<group>`` each


_CATEGORY_OF = {name: cat for cat, names in reversed(list(CATEGORY.items())) for name in names}
_CATEGORY_RANK = {cat: i for i, cat in enumerate(CATEGORY)}


def interface_category(name: str) -> str:
    return _CATEGORY_OF.get(name, "info")


@functools.lru_cache(maxsize=32)
def _interface_choices(lang: str, held: tuple[tuple[str, str, int], ...], own_pk: int | None) -> tuple[dict, ...]:
    """Every interface as a choice of a small field, grouped and in the language of the page. Built ONCE for the same language and the same holders: a catalogue
    asks for it in every row, and building it each time made each page of a car with large packages take about a second (0.8.24 and 0.9.0)."""
    from . import i18n
    from .addons import interface_options

    t = i18n.translator(lang)
    options = interface_options(interface_names(), lang, {name: {"name": who, "pk": pk} for name, who, pk in held}, own_pk)
    return tuple(
        {**o, "group": t(f"iface.cat.{interface_category(o['value'])}")}
        for o in sorted(options, key=lambda o: _CATEGORY_RANK.get(interface_category(o["value"]), 99))
    )


def option_tags(options, chosen, t) -> Markup:
    """The ``<option>``s of a channel field of a row, grouped, with the notes static/fields.js reads. Written here and not as a loop in the template: every
    row with a channel field carries the whole list (4,000 options on a page of a hundred rows), and the loop was four tenths of the time of such a page."""
    free, busy = str(escape(t("iface.free"))), str(escape(t("iface.busy")))
    out: list[str] = []
    group = missing = object()
    for o in options:
        if o.get("group") != group:
            if group is not missing:
                out.append("</optgroup>")
            group = o.get("group")
            out.append(f'<optgroup label="{escape(group)}">')
        taken, filled = o.get("taken"), o.get("filled")
        holder = str(escape(t("hab.taken", name=taken))) if taken else ""
        sent = str(escape(t("iface.filled", name=filled))) if filled else ""
        head, tail = _option_parts(str(o["value"]), str(o["label"]), str(o.get("eg", "")), str(group), holder, sent, free, busy)
        out += (head, " selected", tail) if chosen == o["value"] else (head, tail)
    if group is not missing:
        out.append("</optgroup>")
    return Markup("".join(out))  # noqa: S704 - every value of the package in it was escaped above


@functools.lru_cache(maxsize=4096)  # (the same few hundred lines in every row and on every call)
def _option_parts(value: str, label: str, eg: str, group: str, holder: str, sent: str, free: str, busy: str) -> tuple[str, str]:
    """One ``<option>`` in two halves, between which the mark of the chosen one stands. ``holder`` / ``sent`` / ``free`` / ``busy`` come escaped."""
    label = str(escape(label))
    head = f'<option value="{escape(value)}"'
    tail = (
        f'{" disabled" if holder else ""} data-name="{label}" data-eg="{escape(eg)}" data-group="{escape(group)}" data-note="{busy if holder else free}"'
        f' title="{holder}"' + (f' data-by="{sent}"' if sent else "") + f">{label} - {holder or sent or free}</option>"
    )
    return head, tail


def interface_names() -> list[str]:
    """Every field of the Plugin API a row may fill (all it knows, apart from the time of the reading)."""
    return sorted(connectors.CLAIMABLE - {"measured_at"})


def custom_interface_keys(f: dict) -> list[str]:
    """The keys of the small fields of kind ``interface`` of the own rows."""
    return [fd["key"] for fd in (f.get("custom") or {}).get("fields", []) if fd["type"] == "interface"]


def usable(f: dict) -> bool:
    """Is there anything to show? A setting of this type without a row and without own rows is drawn as a plain text field."""
    return bool(f.get("catalog") or f.get("custom"))


def takes_interfaces(f: dict) -> bool:
    return f.get("type") == "items" and (
        any(r.get("interface") or _interface_keys(r) for r in f.get("catalog", [])) or bool(custom_interface_keys(f))
    )


def _interface_keys(row: dict) -> list[str]:
    """The keys of the small fields of kind ``interface`` of a row of the catalogue."""
    return [fd["key"] for fd in row.get("fields", []) if fd["type"] == "interface"]


def _picks(row: dict, got: dict) -> list[str]:
    """What the person picked in those fields of a stored row."""
    return [got[k] for k in _interface_keys(row) if got.get(k) in interface_names()]


def _reserved(f: dict, value: dict) -> dict[str, str]:
    """``{interface: label of the row}`` of everything the rows of the catalogue that are on take: their own ``interface`` and what was picked in them."""
    out: dict[str, str] = {}
    for row in f.get("catalog", []):
        got = value.get(row["id"])
        if isinstance(got, dict) and got.get("on") is True and not row.get("taken"):
            for name in ([row["interface"]] if row.get("interface") else []) + _picks(row, got):
                out.setdefault(name, row["label"])
    return claims.expand(out)


def localize(f: dict, lang: str, held: dict | None = None, own_pk: int | None = None) -> dict:
    """The rows in the language of the page; a row whose interface ANOTHER plugin of the car holds says so (``taken``, ``taken_pk``) and cannot be switched on."""

    held = claims.expand(held, own_pk) if held else held  # (a whole group and its single doors / windows exclude each other)

    def pick(obj: dict, names: tuple[str, ...]) -> dict:
        return {k: v for k, v in ((obj.get("l10n") or {}).get(lang) or {}).items() if k in names}

    def field(fd: dict) -> dict:
        out = {**fd, **pick(fd, ("label", "placeholder", "unit", "default") if fd["type"] == "value" else ("label", "placeholder", "unit"))}
        if (
            fd["type"] == "interface"
        ):  # every interface of the Plugin API: free ones to pick, one another plugin of the car holds says so and is greyed out
            holders = tuple(sorted((name, h["name"], h["pk"]) for name, h in (held or {}).items()))
            out["options"] = [
                dict(o) for o in _interface_choices(lang, holders, own_pk)
            ]  # (grouped; the page adds "Taken by ..." or "available")
        elif fd.get("search"):
            out["search"] = [{**o, **((o.get("l10n") or {}).get(lang) or {})} for o in fd["search"]]
        elif fd.get("options"):
            out["options"] = [{**o, "label": ((o.get("l10n") or {}).get(lang) or {}).get("label", o["label"])} for o in fd["options"]]
        return out

    catalog = []
    for row in f.get("catalog", []):
        done = {**row, **pick(row, ("label", "help", "group")), "fields": [field(fd) for fd in row["fields"]]}
        if f.get("label_from_channel") and row["id"] in connectors.CLAIMABLE:  # the row is named as the channel is in the picker
            from . import i18n
            from .addons import channel_label

            if (named := channel_label(row["id"], i18n.translator(lang))) != row["id"]:
                done["label"] = named
        owner = (held or {}).get(row.get("interface") or "")
        if owner and owner["pk"] != own_pk:
            done["taken"], done["taken_pk"] = owner["name"], owner["pk"]
        catalog.append(done)
    out: dict = {"catalog": catalog}
    if f.get("custom"):
        out["custom"] = {**f["custom"], **pick(f["custom"], ("label",)), "fields": [field(fd) for fd in f["custom"]["fields"]]}
    if f.get("headers"):  # the second button (a heading) and its field in the language of the page, too
        out["headers"] = {**f["headers"], **pick(f["headers"], ("label",)), "fields": [field(fd) for fd in f["headers"]["fields"]]}
    return out


# ------------------------------------------------------------------ the value (one JSON text)


def parse(raw) -> dict:
    """The stored value as an object; anything that is no JSON object is nothing."""
    if isinstance(raw, dict):
        return raw
    try:
        data = json.loads(raw) if isinstance(raw, str) and raw.strip() else {}
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def dump(value: dict) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _number(raw: str) -> int | float | None:
    try:
        number = float(raw.replace(",", "."))
    except ValueError:
        return None
    return int(number) if number == int(number) and abs(number) < 1e15 else number


def _read(fields: list[dict], form: dict, base: str, defaults: bool = True) -> dict:
    """The values of the small fields of one row from the form (``base`` = the start of their names). An empty field takes its ``default``; a number that is no number
    is kept as typed, so the page can show it again and ``problems`` can say what is wrong."""
    out: dict = {}
    for fd in fields:
        if fd["type"] == "value":  # a line to read: nothing comes from the form
            continue
        raw = str(form.get(base + fd["key"]) or "").strip()
        if fd["type"] == "interface" and "default" in fd and base + fd["key"] in form and not raw:
            if defaults:
                out[fd["key"]] = ""  # "Disconnected" chosen on purpose: kept, so the wish does not come back
            continue
        if fd["type"] == "text":
            raw = raw[: fd.get("max_length", TEXT_DEFAULT)]
        if not raw and defaults and "default" in fd:
            raw = str(fd["default"])
        if not raw:
            continue
        if fd["type"] == "number":
            number = _number(raw)
            out[fd["key"]] = raw if number is None else number
        else:
            out[fd["key"]] = raw
    for fd in fields:  # a field that is not shown (its condition does not hold) holds nothing: its value is thrown away
        if fd.get("show_if") and not holds(fd["show_if"], out):
            out.pop(fd["key"], None)
    return out


def _kept(spec: list[dict], got) -> dict:
    """What the service wrote into the display lines (type ``value``) of a row: the form has no input for them, so a save keeps them from the stored value."""
    got = got if isinstance(got, dict) else {}
    return {fd["key"]: got[fd["key"]] for fd in spec if fd["type"] == "value" and isinstance(got.get(fd["key"]), str) and got[fd["key"]]}


def _keeps(fd: dict, stored) -> bool:
    """Is ``stored`` a value written ``once`` that stays: saved, and still one the field allows (an update of the package may drop a choice or narrow a
    range - then it is set again, instead of blocking every save of the page)."""
    return bool(fd.get("once")) and stored not in (None, "") and not _field_problems([{**fd, "show_if": None}], {fd["key"]: stored})


def _fixed(fields: list[dict], before, now: dict) -> dict:
    """The stored values of the fields that are written ``once``: whatever the form says, a value that is saved stays (a field that is not shown holds nothing)."""
    before = before if isinstance(before, dict) else {}
    return {
        fd["key"]: before[fd["key"]]
        for fd in fields
        if _keeps(fd, before.get(fd["key"])) and (not fd.get("show_if") or holds(fd["show_if"], now))
    }


def _own_ids(used: set[str], prefix: str = "row"):
    """``row_1``, ``row_2`` ... (``head_1`` ... for headings) for own rows without a name: always above the highest number in use, so a row that was taken away is not given to a new one at once."""
    n = max([int(m.group(1)) for x in used if (m := re.fullmatch(prefix + r"_(\d+)", x))] or [0])
    while True:
        n += 1
        yield f"{prefix}_{n}"


def _name_id(typed: str) -> str:
    """The id of a name a person typed, the way Home Assistant makes one: small letters, umlauts written out, every other sign ``_``; empty when
    nothing is left. Only for a name that is no id yet - an id that is valid stays as it is (values and history hang on it)."""
    text = unicodedata.normalize("NFKD", typed.strip().translate(slugs._MAP))
    text = "".join(c for c in text if not unicodedata.combining(c))
    made = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    if made and made[0].isdigit():
        made = f"row_{made}"
    return made[:32].rstrip("_")


def _has_names(f: dict) -> bool:
    """Own rows the person names, without a text field ``label`` of the package (that one is the name of the row then)."""
    custom = f.get("custom") or {}
    return custom.get("name") is not False and not any(fd["key"] == "label" for fd in custom.get("fields", []))


def _own_label(form: dict, base: str, rid: str, old: dict | None) -> dict:
    """The name as the person typed it, kept beside the id (``label``); nothing when it says the same as the id."""
    name = str(form[base + "name"] or "").strip()[:60] if base + "name" in form else str((old or {}).get("label") or "")
    return {"label": name} if name and name != rid else {}


def stored_ids(settings: list[dict], values: dict | None) -> set[str]:
    """The ids of the own rows of ALL items settings of a plugin as stored. A conversion and a parked value hang on the id, so no two rows of one plugin
    may be given the same: the save of the settings hands this one set from setting to setting (``from_form``)."""
    return {
        str(r["id"])
        for f in settings
        if f.get("type") == "items"
        for r in parse((values or {}).get(f["key"])).get(CUSTOM) or []
        if isinstance(r, dict) and r.get("id")
    }


def from_form(f: dict, form: dict, old=None, placed: dict | None = None, elsewhere: set[str] | None = None) -> dict:
    """The value of the setting as the form says it: every row of the catalogue (a row that is off is ``{"on": false}``) and, when the package allows own rows, the
    own rows that have an id or any value (``_custom``). ``old`` = the stored value: what the service wrote into the display lines stays, and an own row without a
    name (``custom.name: false``) keeps its id or is given the next free ``row_n``. ``placed`` (an empty dict) is filled with ``{position n: the id the row ends up with}`` -
    the conversion of a row that has no id yet is sent under its position (``row.~n``) and is put to the new id by ``addons_web``. Not checked - ``problems`` says what is wrong."""
    key = f["key"]
    before = parse(old)
    value: dict = {}
    for row in f.get("catalog", []):
        base = f"{key}__{row['id']}__"
        if form.get(base + "on") and not row.get("taken"):
            got = _read(row["fields"], form, base)
            old_row = before.get(row["id"])
            value[row["id"]] = {"on": True, **got, **_fixed(row["fields"], old_row, got), **_kept(row["fields"], old_row)}
        else:
            value[row["id"]] = {"on": False}
    if f.get("sortable"):
        head = f"{key}__"
        ids = [k[len(head) : -len("__at")] for k in form if k.startswith(head) and k.endswith("__at")]  # (the form's order = the page's)
        value[ORDER] = [i for i in dict.fromkeys([*ids, *(before.get(ORDER) or [])]) if i in value]
        value[ORDER] += [r["id"] for r in f.get("catalog", []) if r["id"] not in value[ORDER]]
    custom = f.get("custom")
    if custom:
        named = custom.get("name") is not False
        heads = f.get("headers")
        posted: list[tuple[str, str, bool]] = []  # (id as sent, the name of its fields, is a heading)
        kept_ids = {str(r.get("id")) for r in before.get(CUSTOM) or [] if isinstance(r, dict) and r.get("id")}
        sent = [int(m.group(1)) for k in form if (m := re.match(rf"{re.escape(key)}__~(\d+)__", k))]
        claimed: set[str] = (
            set()
        )  # the rows that came back with their own saved id (by the name of their fields): only they ARE a saved row
        for n in range(min(max(sent, default=-1) + 1, custom["max_rows"] or len(sent))):
            base = f"{key}__~{n}__"
            header = bool(heads) and form.get(base + "kind") == HEADER
            rid = re.sub(r"\s+", "_", str(form.get(base + "id") or "").strip().lower())[:32]
            if named and not header and rid in kept_ids:
                kept_ids.discard(rid)  # ONE row keeps a saved id; another that came back with it (an error page) is new
                claimed.add(base)
            elif named and not header:  # a new row: its id is made from the name (once - a saved row keeps its id)
                typed = str(form.get(base + "name") or form.get(base + "id") or "").strip()
                rid = re.sub(r"\s+", "_", typed.lower())[:32]
                if rid and not ID.match(rid):
                    rid = _name_id(typed) or rid
            if header:
                if _read(heads["fields"], form, base, defaults=False):  # a heading without a title is no heading
                    posted.append((rid, base, True))
            elif rid or _read(
                custom["fields"], form, base, defaults=False
            ):  # a blank row (no name, nothing typed - a default is not typed) is no row
                posted.append((rid, base, False))
        seen = {row["id"] for row in f.get("catalog", [])}
        ids: list[str] = []
        for (
            rid,
            _,
            header,
        ) in posted:  # the id is bookkeeping for a heading and for a row without a name: a valid one that is not taken is kept, every other one is made new
            if header:
                ok = bool(re.fullmatch(r"head_\d+", rid)) and rid not in seen
            elif not named:
                ok = bool(ID.match(rid)) and rid not in seen
                if ok and rid in kept_ids:
                    claimed.add(base)
            else:
                ids.append(rid)  # (a name the person typed: ``problems`` says what is wrong with it)
                continue
            ids.append(rid if ok else "")
            seen.add(rid if ok else "")
        used = seen | set(ids) | {str(r.get("id") or "") for r in before.get(CUSTOM) or [] if isinstance(r, dict)} | (elsewhere or set())
        fresh_row, fresh_head = _own_ids(used), _own_ids(used, "head")
        final = [
            (rid or (next(fresh_head) if header else (next(fresh_row) if not named else "")), base, header)
            for rid, (_, base, header) in zip(ids, posted, strict=True)
        ]
        if elsewhere is not None:
            elsewhere.update(rid for rid, _, _ in final)
        if placed is not None:
            for rid, base, _ in final:
                placed[int(base[len(key) + 3 : -2])] = rid  # base = ``<key>__~<n>__``
        stored = {str(r.get("id")): r for r in before.get(CUSTOM) or [] if isinstance(r, dict)}
        made = []
        for rid, base, header in final:
            spec = (heads if header else custom)["fields"]
            got = _read(spec, form, base)
            made.append(
                {
                    "id": rid,
                    **({"kind": HEADER} if header else {}),
                    **got,
                    **_fixed(spec, stored.get(rid) if base in claimed else None, got),  # (a new row of a name that was saved before is new)
                    **_kept(spec, stored.get(rid)),
                    **({} if header or not _has_names(f) else _own_label(form, base, rid, stored.get(rid))),
                }
            )
        value[CUSTOM] = made
        if f.get("include"):
            value[ORDER] = _drawn_order(f, form, final, before)
    return value


def _field_problems(fields: list[dict], values: dict, stored: dict | None = None) -> dict[str, str]:
    """``stored`` = the same row as saved: a choice the package no longer offers may stay as it is (the page shows it as the old value)."""
    stored = stored or {}
    bad: dict[str, str] = {}
    for fd in fields:
        if fd["type"] == "value":
            continue
        if fd.get("show_if") and not holds(fd["show_if"], values):
            continue  # not shown, so nothing to check
        got = values.get(fd["key"])
        if got in (None, ""):
            if fd.get("required"):
                bad[fd["key"]] = "err.required"
        elif fd["type"] == "number":
            if not isinstance(got, int | float) or isinstance(got, bool) or not (fd.get("min", got) <= got <= fd.get("max", got)):
                bad[fd["key"]] = "err.number"
        elif (
            fd["type"] == "select"
            and got not in {o["value"] for o in fd.get("options", [])}
            and not (fd["key"] in stored and str(got) == str(stored[fd["key"]]))
        ) or (fd["type"] == "interface" and got not in interface_names()):
            bad[fd["key"]] = "err.choice"
    return bad


def _unnamed(spec: list[dict], got: dict) -> bool:
    """An own row that makes a channel of its own (it is set to no official channel) and that the person has not named: every own channel has a name.
    Rows the app names by their id (no ``custom.name: false``) are asked for it by the id already; here it is a package's own text field ``label``."""
    label = next((fd for fd in spec if fd["key"] == "label" and fd["type"] == "text"), None)
    if label is None or not any(fd["type"] in ("value", "interface") for fd in spec):
        return False
    if any(got.get(fd["key"]) for fd in spec if fd["type"] == "interface") or (label.get("show_if") and not holds(label["show_if"], got)):
        return False
    return not str(got.get("label") or "").strip()


def filled_here(f: dict, raw) -> dict[tuple[str, str], str]:
    """``{(row id, interface): label of the row}`` of what the rows of this setting fill: the rows of the catalogue that are on (their own ``interface``
    and what was picked in them) and the picks of the own rows."""
    value = parse(raw)
    out: dict[tuple[str, str], str] = {}
    for row in f.get("catalog", []):
        got = value.get(row["id"])
        if isinstance(got, dict) and got.get("on") is True and not row.get("taken"):
            for name in ([row["interface"]] if row.get("interface") else []) + _picks(row, got):
                out[(row["id"], name)] = str(row.get("label") or row["id"])
    keys = custom_interface_keys(f)
    for got in value.get(CUSTOM) if isinstance(value.get(CUSTOM), list) else []:
        if isinstance(got, dict) and got.get("kind") != HEADER:
            for key in keys:
                if got.get(key) in interface_names():
                    out[(str(got.get("id") or ""), got[key])] = str(got.get("label") or got.get("id") or "")
    return out


def problems(
    f: dict,
    value: dict,
    taken: dict[str, str] | None = None,
    elsewhere: dict[str, str] | None = None,
    before=None,
) -> dict[str, dict[str, str]]:
    """What is wrong with a value: ``{row: {field: i18n key}}`` - ``row`` is the id of a row of the catalogue or ``~n`` (the n-th own row); the field ``_`` is the
    row itself (an interface another plugin holds, ``taken`` as ``interfaces_taken`` gives it). Only rows that are on are looked at. Empty = fine.
    ``elsewhere`` = the interfaces OTHER lists of this plugin fill: a row may not newly take one (what ``before``, the stored value, had already is left
    alone - a package that was set up like that still saves)."""
    bad: dict[str, dict[str, str]] = {}
    used_elsewhere = claims.expand(elsewhere or {})
    had = set(filled_here(f, before))
    saved = parse(before)
    saved_rows = {str(r.get("id")): r for r in saved.get(CUSTOM) or [] if isinstance(r, dict) and r.get("id")}
    used = {
        row["interface"]
        for row in f.get("catalog", [])
        if row.get("interface") and isinstance(value.get(row["id"]), dict) and value[row["id"]].get("on") is True
    }  # what the rows of the catalogue take; no interface is filled twice
    used |= {o for x in used for o in claims.overlapping(x)}

    def check(keys: list[str], got: dict, found: dict, rid: str) -> None:
        for key in keys:  # a picked interface: not one another plugin of the car holds, not one used here already
            if got.get(key) in (taken or {}):
                found[key] = "err.interface_taken"
            elif got.get(key) and (got[key] in used or (got[key] in used_elsewhere and (rid, got[key]) not in had)):
                found[key] = "err.interface_used_here"
            elif got.get(key) and key not in found:
                used.update((got[key], *claims.overlapping(got[key])))

    for row in f.get("catalog", []):
        got = value.get(row["id"])
        if not (isinstance(got, dict) and got.get("on") is True):
            continue
        was = saved.get(row["id"])
        found = _field_problems(row["fields"], got, was if isinstance(was, dict) else None)
        if row.get("interface") and row["interface"] in (taken or {}):
            found["_"] = "err.interface_taken"
        elif row.get("interface") in used_elsewhere and (row["id"], row["interface"]) not in had:
            found["_"] = "err.interface_used_here"
        check(_interface_keys(row), got, found, row["id"])
        if found:
            bad[row["id"]] = found
    custom = f.get("custom")
    if custom:
        seen = {row["id"] for row in f.get("catalog", [])}
        names: set[str] = set()  # the names the person reads: each once, too
        for n, got in enumerate(value.get(CUSTOM) or []):
            if not isinstance(got, dict):
                continue
            if got.get("kind") == HEADER and f.get("headers"):  # a heading: its text fields only, no interface, an id the app made
                found = _field_problems(f["headers"]["fields"], got, saved_rows.get(str(got.get("id") or "")))
                seen.add(str(got.get("id") or ""))
                if found:
                    bad[f"~{n}"] = found
                continue
            found = _field_problems(custom["fields"], got, saved_rows.get(str(got.get("id") or "")))
            check(custom_interface_keys(f), got, found, str(got.get("id") or ""))
            if _unnamed(custom["fields"], got):
                found["label"] = "items.err_name"
            if (
                not ID.match(str(got.get("id") or ""))
                or got["id"] in seen
                or (_has_names(f) and str(got.get("label") or got["id"]).casefold() in names)
            ):
                found["id"] = "err.items_id"
            else:
                seen.add(got["id"])
                names.add(str(got.get("label") or got["id"]).casefold())
            if found:
                bad[f"~{n}"] = found
    return bad


# ------------------------------------------------------------------ interfaces, defaults, the service


MAX_LINE = 200  # characters of what the service writes into a display line


def write_line(f: dict, raw, row_id: str, key: str, text) -> dict | None:
    """The stored value after the service wrote ``text`` into the display line ``key`` (a field of the type ``value``) of the row ``row_id``: a row of the catalogue
    that is on, or an own row. ``None`` = nothing to store - the row is off (it shows no line) or it is an own row that is not there (the person took it away
    while the service was writing). A row of the catalogue or a line the package does not have is a ``ValueError``: a typo in the service must be loud.
    ``text`` None or empty takes the line back to its fixed text (``default``)."""
    value = parse(raw)
    text = "" if text is None else str(text)[:MAX_LINE]
    row = next((r for r in f.get("catalog", []) if r["id"] == row_id), None)
    custom = f.get("custom") or {}
    if row is None and not custom:
        raise ValueError(f"'{f['key']}' has no row '{row_id}'.")
    spec = row["fields"] if row is not None else custom.get("fields", [])
    if not any(fd["key"] == key and fd["type"] == "value" for fd in spec):
        raise ValueError(
            f"{'The row ' + repr(row_id) if row is not None else 'The own rows'} of '{f['key']}' {'has' if row is not None else 'have'} no display line '{key}'."
        )
    if row is not None:
        target = value.get(row_id)
        if not (isinstance(target, dict) and target.get("on") is True):
            return None
    else:
        target = next((r for r in value.get(CUSTOM) or [] if isinstance(r, dict) and r.get("id") == row_id), None)
        if target is None:
            return None
    if text:
        target[key] = text
    else:
        target.pop(key, None)
    return value


def chosen(f: dict, raw) -> list[str]:
    """The interfaces of the rows that are switched on (what the plugin takes on the car), each once, in the order of the catalogue."""
    value = parse(raw)
    names = []
    for row in f.get("catalog", []):
        got = value.get(row["id"])
        if isinstance(got, dict) and got.get("on") is True:
            names += ([row["interface"]] if row.get("interface") else []) + _picks(row, got)
    keys = custom_interface_keys(f)
    for got in (
        value.get(CUSTOM) if isinstance(value.get(CUSTOM), list) else []
    ):  # an own row that picked an interface takes it (the others hold nothing)
        names += [got[k] for k in keys if isinstance(got, dict) and got.get(k) in interface_names()]
    return list(dict.fromkeys(names))


def defaults(f: dict, taken: set[str] | frozenset[str] = frozenset()) -> str | None:
    """What a NEW install starts with: the rows with ``default: true`` are on (with the defaults of their fields) - except a row whose interface another plugin of the car
    holds. None = no row asks for it (nothing is stored; every row shows No)."""
    value: dict = {}
    on = [r for r in f.get("catalog", []) if r.get("default") and r.get("interface") not in taken]
    used = {r["interface"] for r in on if r.get("interface")}
    used |= set(taken) | {o for x in used for o in claims.overlapping(x)}
    for row in on:
        got = _read(row["fields"], {}, "")
        for key in _interface_keys(row):  # a wish that is held or used already stays open
            name = got.get(key)
            if name in used:
                del got[key]
            elif name:
                used.update((name, *claims.overlapping(name)))
        value[row["id"]] = {"on": True, **got}
    return dump(value) if value else None


def view(f: dict, raw, show_problems: bool = False) -> dict:
    """Everything the settings page draws for the setting ``f`` (localized by ``localize``): the rows grouped by their ``group`` (in the order the groups first appear),
    each with its fields and the value to show; the own rows; with ``show_problems`` the fields that are wrong are marked (``error`` = i18n key)."""
    value = parse(raw)
    elsewhere = f.get("elsewhere") or {}  # (the settings page says what other lists of the plugin fill, and what is stored)
    saved = parse(f.get("saved"))
    bad = problems(f, value, elsewhere=elsewhere, before=f.get("saved")) if show_problems else {}
    sent_by = f.get("filled") or {}  # (channel: the other plugin that sends it)
    saved_rows = {str(r.get("id")): r for r in saved.get(CUSTOM) or [] if isinstance(r, dict) and r.get("id")}
    saved_ids = set(saved_rows)  # (each saved row is shown by ONE row of the page)

    def marked(options: list[dict]) -> list[dict]:
        """What another plugin of the car has been sending says so (a hint; the channel stays free to pick)."""
        if not sent_by:
            return options
        return [
            {**o, "filled": sent_by[o["value"]]} if o["value"] in sent_by else o for o in options
        ]  # (on a taken one, too: the rows share one list)

    def fix(shown: list[dict], stored) -> None:
        """A field written ``once`` whose value is saved cannot be changed any more."""
        stored = stored if isinstance(stored, dict) else {}
        for fd in shown:
            if _keeps(fd, stored.get(fd["key"])):
                fd["locked"], fd["value"] = True, str(stored[fd["key"]])

    def own_saved(got: dict, spec: list[dict]) -> dict | None:
        """The stored row behind the own row ``got`` (``{}``: none). ``None``: it only has the NAME of a saved row - a second row of that name, or one added
        anew after that row was taken away, on a page drawn again after a refused save. Nothing of it is fixed, and it stays a new row."""
        rid = str(got.get("id") or "")
        if rid not in saved_ids:
            return {}
        stored = saved_rows.get(rid)
        if stored is None or any(got.get(k) != v for k, v in _fixed(spec, stored, got).items()):
            return None
        return saved_rows.pop(rid)

    def fields(spec: list[dict], got: dict, errors: dict, on: bool) -> list[dict]:
        shown = []
        for fd in spec:
            text = got.get(fd["key"]) if on else fd.get("default")  # a row that is off shows what it would start with
            if fd["type"] == "value" and not (on and text):
                text = fd.get("default")  # a display line: what the service wrote, until then the fixed text
            shown.append({**fd, "value": "" if text is None else str(text), "error": errors.get(fd["key"], "")})
            if fd["type"] == "select" and on and text not in (None, "") and str(text) not in {o["value"] for o in fd.get("options", [])}:
                shown[-1]["old"] = str(text)  # no longer offered: stays chosen until the person picks another
        return shown

    here = {
        **claims.expand(elsewhere),
        **_reserved(f, value),
    }  # the interfaces this plugin itself uses already: every other list shows them greyed out, with the row that has them
    wished = set(here)

    def row_fields(row: dict, got: dict, errors: dict, on: bool) -> list[dict]:
        shown = fields(row["fields"], got, errors, on)
        if on:
            fix(shown, saved.get(row["id"]))
        for fd in shown:
            if fd["type"] != "interface":
                continue
            others = {k: v for k, v in here.items() if k != fd["value"]}
            fd["options"] = marked(
                [{**o, "taken": others[o["value"]]} if o["value"] in others and not o.get("taken") else o for o in fd["options"]]
            )
            if on and fd["key"] in got:
                continue  # what was stored (also "Disconnected")
            wish = fd.get("default", "")
            held = any(o["value"] == wish and o.get("taken") for o in fd["options"])
            fd["value"] = "" if held or wish in wished else wish  # preselected while free: the first row that wishes it gets it
            fd["unstored"] = bool(on and fd["value"])  # shown as chosen, but only the next Save stores it: the page keeps a Save for it
            if fd["value"]:
                wished.update((wish, *claims.overlapping(wish)))
        return shown

    def own_fields(spec: list[dict], got: dict, errors: dict, taken_here: dict[str, str], stored: dict | None = None) -> list[dict]:
        shown = fields(spec, got, errors, True)
        fix(shown, stored)
        for fd in shown:
            if fd["type"] == "interface":
                fd["options"] = marked(
                    [
                        {**o, "taken": taken_here[o["value"]]}
                        if o["value"] in taken_here
                        and not o.get("taken")
                        and o["value"] != fd["value"]  # (its own pick is never greyed out:
                        else o  # a disabled choice is not sent, and the next save would take the channel away from the row)
                        for o in fd["options"]
                        if not fd.get("single")
                        or o["value"] not in GROUPED
                        or o["value"] == fd["value"]  # ``single``: the row sends one value only
                    ]
                )
        return shown

    def filled(item: dict) -> dict:
        """The lines the app fills itself (``text``): there at once, without the service. A row that has no id yet shows none."""
        if not any(fd.get("text") for fd in item["fields"]):
            return item
        held = {fd["key"]: fd.get("value") for fd in item["fields"]}
        rid = str(item.get("id") or "")
        made = [
            {**fd, "value": held.get(fd.get("unless")) or (fd["text"].replace("{id}", rid) if rid else "")} if fd.get("text") else fd
            for fd in item["fields"]
        ]
        return {**item, "fields": made}

    def compact(item: dict) -> dict:
        """A row with a line to read called ``last`` is drawn small: chip, name, that line, switch - its fields fold away. The chip is the icon of the row,
        else the one of the interface it has picked; an own row is named after that interface."""
        item = filled(item)
        if f.get("show_id"):
            line = next((fd for fd in item["fields"] if fd.get("text")), None)  # a line the app fills says it better than the id
            item = {**item, "show_id": (line.get("value") if line else item.get("id")) or ""}
        if not item["fields"] and item.get("icon"):  # nothing to fill in: chip, name, switch
            return {
                **item,
                "compact": True,
                "channel": bool(item.get("interface")),
                "channel_name": item.get("interface", ""),
                "chip": item["icon"],
                "picked": "",
                "last": "",
                "more": [],
                "open": False,
            }
        last = next((fd for fd in item["fields"] if fd["key"] == "last" and fd["type"] == "value"), None)
        boxed = any(fd.get("box") for fd in item["fields"])  # a box at the foot belongs to a folding row, with or without a line ``last``
        if (last is None and not boxed) or not (item.get("icon") or any(fd["type"] == "interface" for fd in item["fields"])):
            return item  # small only where there is something to tell the rows apart: an icon of their own or a picked interface
        iface = next((fd for fd in item["fields"] if fd["type"] == "interface" and fd["value"]), None)
        picked = next((o["label"] for o in iface["options"] if o["value"] == iface["value"]), "") if iface else ""
        return {
            **item,
            "compact": True,
            "channel": bool(item.get("interface") or iface),
            "channel_name": item.get("interface") or (iface["value"] if iface else ""),
            "chip": item.get("icon") or (CHANNEL_ICONS.get(iface["value"]) if iface else "") or "",
            "picked": picked,
            "last": "" if last is None or last["value"] in ("", "–") else last["value"],
            "more": [fd for fd in item["fields"] if fd is not last],
            "open": any(fd["error"] for fd in item["fields"]),
        }

    groups: list[dict] = []
    catalog = [{**r, "tone": n % 7 + 1} for n, r in enumerate(f.get("catalog", []))]  # (a row keeps its colour when it is moved)
    if f.get("sortable") and isinstance(value.get(ORDER), list):  # rows a newer version brought stand at the end
        place = {rid: n for n, rid in enumerate(value[ORDER]) if isinstance(rid, str)}
        catalog = sorted(catalog, key=lambda r: place.get(r["id"], len(place)))
    for row in catalog:
        got = value.get(row["id"]) if isinstance(value.get(row["id"]), dict) else {}
        on = got.get("on") is True and not row.get("taken")
        errors = bad.get(row["id"], {})
        item = {**row, "on": on, "fields": row_fields(row, got, errors, on), "error": errors.get("_", "")}
        name = row.get("group", "")
        block = next((g for g in groups if g["name"] == name), None)
        if block is None:
            block = {"name": name, "rows": []}
            groups.append(block)
        block["rows"].append(compact(item))
    out: dict = {"groups": groups, "custom": None, "sortable": bool(f.get("sortable"))}
    if f.get("label_from_channel"):  # official channels: the heading says how many there are
        out["count"] = len(catalog)
    if f.get("custom"):
        mine = []
        rows = [g for g in (value.get(CUSTOM) if isinstance(value.get(CUSTOM), list) else []) if isinstance(g, dict)]
        keys = custom_interface_keys(f)
        tone, heads = (
            TONE_NONE,
            0,
        )  # the colour follows the heading above: every entry under it has its colour, until the next heading comes
        for n, got in enumerate(rows):
            if isinstance(got, dict) and got.get("kind") == HEADER and f.get("headers"):
                tone = TONES[heads % len(TONES)]
                heads += 1
                mine.append(
                    {
                        "id": str(got.get("id") or ""),
                        "header": True,
                        "tone": tone,
                        "fields": own_fields(f["headers"]["fields"], got, bad.get(f"~{n}", {}), {}),
                        "error": "",
                    }
                )
            elif isinstance(got, dict):
                errors = bad.get(f"~{n}", {})
                others = claims.expand(
                    {r[k]: str(r.get("id") or "") for m, r in enumerate(rows) if m != n for k in keys if r.get(k)}
                )  # what the other own rows picked
                stored = own_saved(got, f["custom"]["fields"])
                mine.append(
                    compact(
                        {
                            "id": "" if stored is None else str(got.get("id") or ""),  # (a new row sends no saved id back)
                            "name": str((got.get("label") if _has_names(f) else "") or got.get("id") or ""),
                            "tone": tone,
                            **({"icon": f["custom"]["icon"]} if f["custom"].get("icon") else {}),
                            "fields": own_fields(f["custom"]["fields"], got, errors, {**others, **here}, stored),
                            "error": errors.get("id", ""),
                        }
                    )
                )
        out["channel_icons"] = sorted({k: v for k, v in CHANNEL_ICONS.items()}.items())  # for the list of channels (static/app.js)
        out["custom"] = {
            **f["custom"],
            "sortable": bool(f.get("sortable")),
            "rows": mine,
            "headers": (
                {**f["headers"], "blank": {"id": "", "header": True, "fields": own_fields(f["headers"]["fields"], {}, {}, {}), "error": ""}}
                if f.get("headers")
                else None
            ),
            "blank": compact(
                {
                    "id": "",
                    **({"icon": f["custom"]["icon"]} if f["custom"].get("icon") else {}),
                    "fields": own_fields(
                        f["custom"]["fields"],
                        # (a choice of a new row stands on its default, as declared - not on the first one, which is what the browser would send)
                        {
                            fd["key"]: fd["default"]
                            for fd in f["custom"]["fields"]
                            if fd["type"] in ("select", "radio") and fd.get("default")
                        },
                        {},
                        {**claims.expand({r[k]: str(r.get("id") or "") for r in rows for k in keys if r.get(k)}), **here},
                    ),
                    "error": "",
                }
            ),
        }
    out["channels"] = any(
        fd.get("type") == "interface" for fd in (f.get("custom") or {}).get("fields") or []
    )  # what the rows are called in the count
    return out
