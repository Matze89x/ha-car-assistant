"""The catalog holds no text that nothing asks for.

A text nobody shows is weight (every install loads both languages) and a trap (a translator spends time on it, an edit "fixes" a text that never appears).
A key counts as used when its name stands in the code, a template, a script, a SQL file or a tool - or when a name is built from a piece (``"cal.wd" + n``,
``f"door.{side}"``) that the key starts with, or when ``CHARGE_KEYS`` and the like name it inside ``i18n.py``.

Failing here means: use the text, or delete it (from ``EN`` and ``DE``).
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

from carassistant import entities, i18n

APP = Path(i18n.__file__).parent
TOOLS = Path(__file__).resolve().parents[1] / "tools"


# Texts that nothing asks for by name in the code - but whose name may be put together in a way the search cannot see (the doors and windows of a car, the
# fields of a form ...). Not proven dead, so they stay until someone shows each one is not used; the list may only get shorter (see the second test).
UNPROVEN = frozenset(
    {
        "account.hint",
        "account.me",
        "addon.by",
        "addon.none",
        "addon.offered",
        "addon.turn_off",
        "addon.turn_on",
        "api.create",
        "api.docs",
        "api.hint",
        "api.last_used",
        "api.name",
        "api.title",
        "api.vehicle",
        "bind.hint",
        "bind.title",
        "btn.upload",
        "dbg.menu",
        "dbg.open",
        "dbg.short",
        "dbg.turn_off",
        "dbg.turn_on",
        "docs.file",
        "docs.open",
        "docs.size",
        "door.front_left",
        "door.front_right",
        "door.hood",
        "door.rear_left",
        "door.rear_right",
        "door.trunk",
        "eq.empty",
        "eq.found",
        "eq.summary",
        "f.dot",
        "f.mounted",
        "fil.hint",
        "info.author",
        "info.homepage",
        "info.service",
        "info.title",
        "list.total",
        "lmz.intro",
        "lmz.last_value",
        "lmz.reset",
        "mcp.log",
        "mcp.used",
        "media.full",
        "media.live",
        "media.manage",
        "media.photos",
        "media.videos",
        "more.g_service",
        "nav.empty",
        "nav.fixed",
        "nav.services",
        "notify.car",
        "notify.events",
        "pe.widgets",
        "pk.update",
        "plan.last",
        "plate.add",
        "report.spent",
        "set.design",
        "set.region",
        "settings.about",
        "settings.external_url",
        "settings.notify",
        "settings.status",
        "settings.system",
        "settings.vehicles",
        "sort.name",
        "sort.new",
        "sort.recent",
        "sort.source",
        "sort.status",
        "sort.title",
        "svc.started",
        "sys.server",
        "sys.tools",
        "tile.range",
        "tile.tires",
        "tr.front",
        "tr.normal",
        "tr.rear",
        "tr.same",
        "vb.hint",
        "vb.title",
        "vehicle.manage",
        "window.front_left",
        "window.front_right",
        "window.rear_left",
        "window.rear_right",
        "window.sunroof",
        "zone.closed",
        "zone.open",
    }
)


def _sources() -> str:
    parts = []
    for pattern in ("*.py", "*.html", "*.js", "*.sql", "*.json", "*.txt"):
        for path in APP.rglob(pattern):
            if path.name != "i18n.py" and "locales" not in path.parts:
                parts.append(path.read_text(encoding="utf-8", errors="ignore"))
    parts += [p.read_text(encoding="utf-8", errors="ignore") for p in TOOLS.glob("*.py")]
    source = (APP / "i18n.py").read_text(
        encoding="utf-8"
    )  # what i18n.py says outside its two big dictionaries (the maps that point at keys)
    big = {
        n.lineno: n.end_lineno
        for n in ast.parse(source).body
        if isinstance(n, ast.Assign | ast.AnnAssign)
        and any(getattr(t, "id", "") in ("EN", "DE") for t in (n.targets if isinstance(n, ast.Assign) else [n.target]))
    }
    parts.append("\n".join(line for i, line in enumerate(source.splitlines(), 1) if not any(a <= i <= b for a, b in big.items())))
    return "\n".join(parts)


def _pieces(blob: str) -> set[str]:
    """The starts of names that are put together: ``"a.b." + x``, ``f"a.b.{x}"``, ``"a.wd" + str(n)``, ``"a.%s" % x``."""
    pieces = set(re.findall(r"""f?["']([A-Za-z_0-9.\-]*[._\-])(?:\{|["']\s*(?:\+|~|%)|%s|["']\s*\.format)""", blob))
    pieces |= set(re.findall(r"""["']([A-Za-z_0-9.\-]*[._\-])["']\s*(?:\+|~)""", blob))
    pieces |= set(re.findall(r"""f?["']([A-Za-z][A-Za-z_0-9.\-]{2,})(?:\{[^}]*\}|["']\s*(?:\+|~)|%[sd])""", blob))
    return {p for p in pieces if len(p) >= 3}


def _entity_texts() -> set[str]:
    """The texts the entity table asks for by itself: titles, labels, hints and ``<field>.<choice>`` of every choice."""
    used = {"confirm.delete", "f.lat", "f.lon", "f.bind_odometer", "f.bind_fuel_level", "f.bind_range", "f.bind_tracker"}
    for entity in entities.ENTITIES.values():
        used |= {entity.title, *(f.label for f in entity.fields)}
        if entity.empty_hint:
            used.add(entity.empty_hint)
        for field in entity.fields:
            used |= {f"{field.name}.{choice}" for choice in field.choices}
    return used


def test_every_text_of_the_catalog_is_asked_for_by_something():
    blob = _sources()
    pieces = _pieces(blob)
    by_the_table = _entity_texts()
    unused = []
    for key in i18n.EN:
        base = re.sub(r"_(zero|one|other)$", "", key)  # a count's variants are asked for by the key without its ending
        if base in blob or key in blob or key in by_the_table or any(key.startswith(p) for p in pieces):
            continue
        unused.append(key)
    new = [key for key in unused if key not in UNPROVEN]
    assert not new, f"{len(new)} texts that nothing asks for (use them or delete them from EN and DE): {new[:40]}"
    now_used = sorted(UNPROVEN - set(unused))
    assert not now_used, f"these are asked for now - take them off the list UNPROVEN: {now_used}"
