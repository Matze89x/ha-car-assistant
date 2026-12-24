"""The page of the Home Assistant plugin as a list of rows: a person adds a row, gives it a name, chooses an entity of Home Assistant, sees what it says,
corrects it with a Jinja expression if needed and chooses the channel of the car it fills. A row IS a binding of habridge.py (``ha_bindings``: the channel is
its ``slot``, name and expression stand in its options), so bindings saved before are rows without anything being moved."""

from __future__ import annotations

from . import addons, claims, connectors, habridge, habridge_jinja, status
from . import habridge_slots as cat

WARNING_NEW = "warnings.+"  # one more warning: its code on the official channel is made of the name of the row


def _car(conn, vehicle_id: int):
    return conn.execute("SELECT fuel_type, fuel2_type, energy_locked FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()


def label(key: str, t) -> str:
    """What a channel (a row key of habridge) is called."""
    if key == WARNING_NEW:
        return t("hab.slot.warnings")
    slot, part = habridge.split(key)
    if slot is None:
        return key
    name = t(f"hab.slot.{slot.key}")
    if not part:
        return name
    return f"{name}: {t(f'hab.name.{part}') if t.has(f'hab.name.{part}') else part}"


def channels(conn, addon: dict, bound: dict[str, dict], t) -> list[dict]:
    """The channels a row of this car may fill, by group: ``[{"name", "options": [{"key", "label", "used", "taken"}]}]``. ``used``: the row that fills it,
    ``taken``: the other plugin of the car that holds it."""
    held = claims.owners(conn, addon["vehicle_id"])
    car = _car(conn, addon["vehicle_id"])
    shown = habridge.offered(addon["m"])
    out = []
    for group in cat.groups({s.group for s in shown}):
        options = []
        for slot in group["slots"]:
            if slot not in shown or not habridge.relevant(slot, car, bound):
                continue
            owner = held.get(slot.field)
            taken = owner["name"] if owner and owner["pk"] != addon["id"] else ""
            if slot.kind in cat.LIST_KINDS:
                parts = list(cat.CLOSURE_NAMES.get(slot.key, ()))
                parts += [name for key in bound if (found := habridge.split(key))[0] is slot and (name := found[1]) not in parts]
                keys = [f"{slot.key}.{part}" for part in parts]
                if slot.kind == "warning":
                    keys.append(WARNING_NEW)
            else:
                keys = [slot.key]
            for k in keys:
                options.append(
                    {
                        "key": k,
                        "label": label(k, t),
                        "used": k if k in bound else "",
                        "by": (bound[k]["options"].get("name") or label(k, t)) if k in bound else "",
                        "taken": t("hab.taken", name=taken) if taken else "",
                        "eg": status.CHANNEL_SAMPLES.get(k) or status.CHANNEL_SAMPLES.get(slot.field, ""),
                        "icon": status.CHANNEL_ICONS.get(k) or status.CHANNEL_ICONS.get(slot.field) or group["icon"],
                    }
                )
        if options:
            out.append({"name": t(habridge._group_key(group["id"], car)), "options": options})
    return out


def options_of(slot: cat.Slot | None) -> dict | None:
    """What the fields under *More options* depend on."""
    if slot is None:
        return None
    return {
        "key": slot.key,
        "kind": slot.kind,
        "units": habridge.UNIT_CHOICES.get(slot.unit, ()),
        "flag": slot.kind in ("bool", "closure", "warning"),
        "command": slot.kind == "command",
        "state": slot.kind == "state",
        "states": connectors.CHARGE_STATES if slot.kind == "state" else (),
        "fault": slot.kind == "fault",
        "number": slot.kind in ("number", "tyre", "coord"),
        "jinja": slot.kind in habridge.JINJA_KINDS,
    }


def raw_of(entity: str, attribute: str, states: dict[str, dict] | None) -> str:
    """The value of an entity as Home Assistant says it, with its unit."""
    state = (states or {}).get(entity)
    if state is None:
        return ""
    attrs = state.get("attributes") or {}
    if attribute:
        return str(attrs.get(attribute, ""))[:80]
    return f"{str(state.get('state'))[:80]} {str(attrs.get('unit_of_measurement') or '')[:16]}".strip()


def attribute_names(entity: str, states: dict[str, dict] | None) -> list[str]:
    """What ``attr['...']`` can read of an entity."""
    attrs = ((states or {}).get(entity) or {}).get("attributes") or {}
    return [a for a in sorted(attrs) if a not in habridge.NOT_AN_ATTRIBUTE and habridge.ATTRIBUTE.fullmatch(a)][:40]


def view(conn, addon: dict, key: str, binding: dict, states: dict[str, dict] | None, t) -> dict:
    """One row as the page draws it."""
    slot, part = habridge.split(key)
    opts, entity = binding["options"], binding["entity"]
    opts = habridge_jinja.migrated(slot, entity, opts, states)  # (saved with the row the next time; it reads the same)
    reading = habridge.read(slot, entity, opts, states, part) if slot is not None else None
    state = (states or {}).get(entity) or {}
    yes = opts.get("yes", "")
    words = opts.get("words") if isinstance(opts.get("words"), dict) else {}
    return {
        "key": key,
        "name": opts.get("name") or label(key, t),
        "channel": label(key, t),
        "entity": entity,
        "friendly": str((state.get("attributes") or {}).get("friendly_name") or "") or entity,
        "jinja": opts.get("jinja", ""),
        "slot": options_of(slot),
        "opts": opts,
        "keep": habridge_jinja.hidden(opts),
        "attrs": attribute_names(entity, states),
        "yes": ", ".join(yes) if isinstance(yes, list) else str(yes),
        "words": {n: (", ".join(w) if isinstance(w, list) else str(w)) for n, w in words.items()},
        "raw": raw_of(entity, opts.get("attribute", ""), states),
        "status": habridge.describe(slot, reading, t) if slot is not None else {"level": "bad", "text": key, "from": ""},
    }


def rows(conn, addon: dict, states: dict[str, dict] | None, t) -> list[dict]:
    return [view(conn, addon, key, binding, states, t) for key, binding in habridge.bindings(conn, addon["id"]).items()]


_PLAIN = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})  # (the code of an own warning is shown: "tuer", not "t_r")


def _key_of(form: dict, old: str, bound: dict[str, dict]) -> str:
    """The row key the form means: the channel; a warning of its own gets its code from the name."""
    channel = str(form.get("channel") or "")
    if channel != WARNING_NEW:
        return channel
    stem = habridge.re.sub(r"[^a-z0-9_]+", "_", habridge._row_name(form.get("name")).translate(_PLAIN)).strip("_")
    stem = (stem if stem[:1].isalpha() else f"w_{stem}").strip("_")[:28]
    key, n = f"warnings.{stem}", 1
    while key in bound and key != old:
        n += 1
        key = f"warnings.{stem}_{n}"
    return key


def check(conn, addon: dict, form: dict, states: dict[str, dict] | None) -> tuple[str, dict, dict[str, str], dict[str, str]]:
    """What a row the page sent would be: ``(row key, binding, {field: i18n key of what is wrong}, {interface: plugin that holds it})``. ``old`` is the row
    key it was saved under (empty for a new one)."""
    bound = habridge.bindings(conn, addon["id"])
    old = str(form.get("old") or "")
    errors: dict[str, str] = {}
    name = " ".join(str(form.get("name") or "").split())[: habridge.MAX_NAME]
    if not name:
        errors["name"] = "hab.err_row_name"
    entity = str(form.get("entity") or "").strip().lower()
    if not habridge.ENTITY.fullmatch(entity):
        errors["entity"] = "hab.err_entity"
    elif states is None:  # an unchanged entity is no news; a new one waits until Home Assistant says it is there
        if bound.get(old, {}).get("entity") != entity:
            errors["entity"] = "hab.no_ha"
    elif entity not in states:
        errors["entity"] = "hab.err_missing"
    key = _key_of(form, old, bound)
    slot, part = habridge.split(key)
    if (
        slot is None
        or slot not in habridge.offered(addon["m"])
        or (slot.kind in cat.LIST_KINDS) != bool(part)
        or (part and not connectors.CLOSURE_NAME.fullmatch(part))
    ):
        errors["channel"] = "hab.err_channel"
        return key, {}, errors, {}
    if (
        slot.kind == "closure" and part not in cat.CLOSURE_NAMES[slot.key] and key != old
    ):  # only the official parts; an older row keeps its own
        errors["channel"] = "hab.err_channel"
        return key, {}, errors, {}
    if key != old and key in bound:
        errors["channel"] = "hab.err_used"
    others = {k: v for k, v in bound.items() if k != old}
    if len(others) >= habridge.MAX_BOUND or sum(1 for k in others if habridge.split(k)[0] is slot) >= cat.MAX_ROWS:
        errors["channel"] = "hab.err_many"
    options, why = habridge.parse_options(form, "", slot)
    if why:
        errors["options"] = why
    rule = str(form.get("jinja") or "").strip() if slot.kind in habridge.JINJA_KINDS else ""
    if rule:
        rule = habridge.transform.expression(rule)
        try:
            habridge.transform.check(rule)
        except ValueError:
            errors["jinja"] = "hab.err_jinja"
    options = {**options, "name": name, **({"jinja": rule} if rule else {})}
    taken = claims.conflicts(conn, addon["vehicle_id"], addon["id"], habridge.fields_bound({key: {}}))
    return key, {"entity": entity, "options": options}, errors, taken


def save(conn, addon: dict, form: dict, states: dict[str, dict] | None) -> tuple[str, dict[str, str], dict[str, str]]:
    """Save one row. ``(row key, errors, taken)``; with anything in the last two nothing is saved. The row keeps its place in the list."""
    key, binding, errors, taken = check(conn, addon, form, states)
    if errors or taken:
        return key, errors, taken
    old = str(form.get("old") or "")
    out: dict[str, dict] = {}
    for k, v in habridge.bindings(conn, addon["id"]).items():
        if k == old:
            out[key] = binding
        elif k != key:
            out[k] = v
    out.setdefault(key, binding)
    habridge._store(conn, addon, out)
    return key, {}, {}


def delete(conn, addon: dict, key: str) -> bool:
    bound = habridge.bindings(conn, addon["id"])
    if bound.pop(key, None) is None:
        return False
    habridge._store(conn, addon, bound)
    return True


def interval(conn, addon: dict, every: str) -> bool:
    """How often Home Assistant is asked (the setting ``every`` of the package)."""
    if not any(f["key"] == "every" for f in addon["m"].get("settings", [])):
        return False
    sub = addons.guide_manifest(addon, {"every"})
    if addons.check_settings(sub, addons.guide_form(addon, {"every": every}, {"every"}), addon["vals"]).get("every"):
        return False
    addons.save_flow_values(conn, addon, {"every": every}, {"every"})
    return True


def page(conn, addon: dict, states: dict[str, dict] | None, t) -> dict:
    """Everything the page draws."""
    bound = habridge.bindings(conn, addon["id"])
    every = next((f for f in addon["m"].get("settings", []) if f["key"] == "every"), None)
    position = bound.get("position")
    return {
        "rows": rows(conn, addon, states, t),
        "channels": channels(conn, addon, bound, t),
        "trip": habridge.trip_status(conn, addon, bound, states, t) if position else None,
        "ha": states is not None,
        "every": every,
        "every_now": str((addon.get("vals") or {}).get("every") or (every or {}).get("default") or ""),
        "live": habridge.live(),
        "seconds": habridge.interval(addon),
    }


def entities(states: dict[str, dict], query: str, context: dict[str, dict] | None = None, limit: int = 60) -> list[dict]:
    """The entities of Home Assistant to choose from while no channel is chosen yet: by name, the typed words in name, id, device or area."""
    words = query.strip().lower().split()
    out = []
    for entity_id in sorted(states):
        state = states[entity_id]
        attrs = state.get("attributes") or {}
        name = str(attrs.get("friendly_name") or "")
        where = (context or {}).get(entity_id) or {}
        haystack = f"{entity_id} {name} {where.get('device', '')} {where.get('area', '')}".lower()
        if any(w not in haystack for w in words):
            continue
        out.append(
            {
                "id": entity_id,
                "name": name,
                "state": str(state.get("state"))[:40],
                "unit": str(attrs.get("unit_of_measurement") or "")[:16],
                "device": where.get("device", "")[:60],
                "area": where.get("area", "")[:60],
            }
        )
        if len(out) >= limit:
            break
    return out
