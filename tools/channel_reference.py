"""Writes ONE page with every channel of the Plugin API: ``docs/channels.md`` and ``docs/channels.de.md`` (``python tools/channel_reference.py``;
``--check`` only compares, as the test does). The tables come from ``connectors.py`` itself, so the page cannot drift from the code."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

from carassistant import connectors as c  # noqa: E402

SPECIAL = {  # channel -> (type, rule EN, rule DE)
    "measured_at": ("time", "ISO time (`2026-11-20T08:15:00Z`) or seconds since 1970: when the car reported the values of this request. Never older than the stored value wins.", "ISO-Zeit (`2026-11-20T08:15:00Z`) oder Sekunden seit 1970: wann das Auto die Werte dieser Anfrage gemeldet hat. Ein älterer Wert ersetzt nie einen neueren."),
    "odometer_km": ("number", "1 … 2 000 000 km; stored only if higher than the known reading", "1 … 2 000 000 km; wird nur gespeichert, wenn höher als der bekannte Stand"),
    "vin": ("text", "letters and digits, 5 … 20 (spaces and hyphens dropped, upper case). Only compared with the typed-in VIN, never stored from the plugin (`409 vin_mismatch` if it differs)", "Buchstaben und Ziffern, 5 … 20 (Leer- und Bindestriche entfallen, Großbuchstaben). Wird nur mit der eingetippten FIN verglichen, nie vom Plugin gespeichert (`409 vin_mismatch` bei Abweichung)"),
    "position": ("object", "`{lat, lon, street?, place?}`: valid coordinates; street and place optional text up to 120 characters", "`{lat, lon, street?, place?}`: gültige Koordinaten; Straße und Ort optional, Text bis 120 Zeichen"),
    "ignition": ("boolean", "`true` = on (running or ready), `false` = off; send when it changes", "`true` = an (läuft oder fahrbereit), `false` = aus; bei Änderung senden"),
    "locked": ("boolean", "`true` = locked", "`true` = verriegelt"),
    "lights": ("object", "name → `true` on / `false` off / `null` remove; names: " + ", ".join(c.CLOSURE_PARTS["lights"]), "Name → `true` an / `false` aus / `null` entfernen; Namen: " + ", ".join(c.CLOSURE_PARTS["lights"])),
    "doors": ("object", "name → `true` open / `false` closed / `null` remove; names: " + ", ".join(c.CLOSURE_PARTS["doors"]), "Name → `true` offen / `false` zu / `null` entfernen; Namen: " + ", ".join(c.CLOSURE_PARTS["doors"])),
    "windows": ("object", "same as `doors`; names: " + ", ".join(c.CLOSURE_PARTS["windows"]), "wie `doors`; Namen: " + ", ".join(c.CLOSURE_PARTS["windows"])),
    "tyre_pressure_bar": ("object", "wheel (" + "/".join(c.TYRE_WHEELS) + ") → 0 … 8 bar or `null`", "Rad (" + "/".join(c.TYRE_WHEELS) + ") → 0 … 8 bar oder `null`"),
    "warnings": ("object", "code → text / object / `null`; code: lower-case letters, digits, `_` (up to 32); text up to 120 characters; at most 16 codes", "Code → Text / Objekt / `null`; Code: Kleinbuchstaben, Ziffern, `_` (bis 32); Text bis 120 Zeichen; höchstens 16 Codes"),
}

TEXT = {
    "en": {
        "file": "channels.md",
        "lang": "🇬🇧 English · [🇩🇪 Deutsch](channels.de.md)",
        "other": "channels.de.md",
        "title": "All channels on one page",
        "intro": "Every channel (field) of the Plugin API in one place: its type, its limits and how a value must look. Written from the code (`tools/channel_reference.py`); the details of the interface are in the [Plugin API](api.md).",
        "formats": "## Formats, for every channel\n\n- **Numbers** are plain JSON numbers in the base unit written in the name (`_km`, `_c`, `_pct`, `_kw`, `_bar`, `_v`, `_a` ...). A number outside its limits is refused (`422`), never clamped. Decimal commas, unit suffixes and text such as `\"41 km\"` are not numbers: convert before sending (the Jinja conversion of a plugin works on the incoming value `value`).\n- **Booleans** are `true` / `false` (stored as yes / no). `null` means \"nothing known\" and removes the value.\n- **Texts** are short strings; where a list of words is given, only these words are accepted.\n- **Objects** (`doors`, `windows`, `tyre_pressure_bar`, `lights`, `warnings`, `position`) carry several parts of one channel; `null` removes a part.\n- **Time** is ISO 8601 with a zone (`2026-11-20T08:15:00Z`); without a zone UTC is assumed. Each value keeps the time the car reported it (`measured_at`).\n- An unknown channel name is refused (`422 unknown_field`). `GET /api/v1` lists what this Car Assistant accepts in `fields`.",
        "numbers": "## Numbers",
        "bools": "## Yes / no",
        "texts": "## Short texts",
        "specials": "## Times, position, doors, warnings and more",
        "cols": ("Channel", "Limits", "Unit / words"),
        "tcols": ("Channel", "Type", "Rule"),
        "late": "## Late values\n\nA value that arrives late keeps the time it was measured: `measured_at` in `POST /data`, the time `t` of a `batch` (it stamps its data, signals and track), `ts` of every track point and `t` of a chart sample. An older value never overwrites a newer one. Resent entries (`history` of a batch) are taken up to 3 days back; older ones are ignored and counted. A track point or an event of a `batch` that is already stored with the same time and place is not stored twice, so a resend through the batch does not double a drive; drives that are completed by late points become trips with their real times.",
        "own": "## Own channels of a plugin or integration\n\nValues that have no official channel are *own channels* (free signals, `POST /api/v1/vehicles/<id>/signals`). A signal named exactly like a row of your own `items` setting is the raw value of that row and is exempt from rules 1 to 3. A signal named exactly like a channel of one value (`alarm_state`, `ignition`; not `odometer_km`, not `vin`) is no own channel either: it is that channel's value too and is exempt from rules 1 to 3 (when it is not the raw value of a row that is not connected to that channel; see the [Plugin API](api.md)). Rules, from API 1.x on:\n\n1. **The name starts with the plugin:** `<plugin-id>.<name>`, the id in lower case with `-` written `_` (plugin `my-plugin`: `my_plugin.boost`). Letters, digits, `_` and `.`, up to 64 characters.\n2. **An official name is never allowed** as an own channel (`doors`, `odometer_km`, `doors.front_left`, also `my_plugin.odometer_km`): own channels exist only where the official ones have nothing. Groups are allowed after the plugin start (`my_plugin.dsi.oil_pressure`, `my_plugin.obd.rpm`).\n3. **Transition (2026-12-21):** a name without the plugin's start - and an official name - is still TAKEN, but the plugin's log says so with the reason (a name without the start once a day, an official name at most every 10 minutes). Both will be refused (`422`) in a later API version, announced beforehand (changelog).\n4. **Owner:** the plugin that carries the name writes it; everyone else (pages, integrations, Home Assistant) only reads it.\n5. **Removal:** when the plugin or integration is removed from a car, its own channels (their values) are removed with it. A new version of a package that no longer names a channel does not keep it.\n6. Values are text up to 2000 characters, at most 300 own channels per car; numbers and booleans are stored as text and read back as text.\n7. **Every own channel has a name** a person reads, and the package gives it: the name of a row of your `items` setting, or the `label` of a tile or page item that names the channel. The address is `<plugin-id>.<name>` or `<plugin-id>.<group>.<name>`: the group is free and optional (it sorts, `obd`, `dsi`), the name is not. An own row a person adds is only saved with a name; `tools/check_plugin.py` reports a package whose rows cannot be named. The Plugin API still takes a signal without a name - the app then shows the last part of its address.\n8. **State words** are written in the language of the app wherever the value is shown: `open`, `closed`, `on`, `off`, `true`, `false`, `yes`, `no`, `locked`, `unlocked`, `ok`, `low`, `high`, `active`, `inactive`, `standby`, `error`, `charging`, `comfort`, `sport`, `eco`, `auto`, `normal`, `individual`, `dynamic`, `efficiency`, `offroad`. The value itself is stored and read back as sent.",
        "type_num": "number", "type_bool": "boolean", "type_text": "text",
    },
    "de": {
        "file": "channels.de.md",
        "lang": "[🇬🇧 English](channels.md) · 🇩🇪 Deutsch",
        "other": "channels.md",
        "title": "Alle Kanäle auf einer Seite",
        "intro": "Jeder Kanal (jedes Feld) der Plugin-API an einem Ort: Typ, Grenzen und wie ein Wert aussehen muss. Aus dem Code erzeugt (`tools/channel_reference.py`); die Einzelheiten der Schnittstelle stehen in der [Plugin-API](api.de.md).",
        "formats": "## Formate, für jeden Kanal\n\n- **Zahlen** sind einfache JSON-Zahlen in der Basiseinheit, die im Namen steht (`_km`, `_c`, `_pct`, `_kw`, `_bar`, `_v`, `_a` ...). Eine Zahl außerhalb ihrer Grenzen wird abgelehnt (`422`), nie abgeschnitten. Dezimalkommas, Einheiten und Text wie `\"41 km\"` sind keine Zahlen: vorher umrechnen (die Jinja-Umrechnung eines Plugins arbeitet mit dem ankommenden Wert `value`).\n- **Ja/Nein** sind `true` / `false` (gespeichert als ja / nein). `null` heißt „nichts bekannt“ und entfernt den Wert.\n- **Texte** sind kurze Zeichenketten; wo eine Wortliste steht, werden nur diese Wörter angenommen.\n- **Objekte** (`doors`, `windows`, `tyre_pressure_bar`, `lights`, `warnings`, `position`) tragen mehrere Teile eines Kanals; `null` entfernt einen Teil.\n- **Zeit** ist ISO 8601 mit Zone (`2026-11-20T08:15:00Z`); ohne Zone gilt UTC. Jeder Wert behält die Zeit, die das Auto gemeldet hat (`measured_at`).\n- Ein unbekannter Kanalname wird abgelehnt (`422 unknown_field`). `GET /api/v1` nennt in `fields`, was dieses Car Assistant annimmt.",
        "numbers": "## Zahlen",
        "bools": "## Ja / Nein",
        "texts": "## Kurze Texte",
        "specials": "## Zeit, Position, Türen, Warnungen und mehr",
        "cols": ("Kanal", "Grenzen", "Einheit / Wörter"),
        "tcols": ("Kanal", "Typ", "Regel"),
        "late": "## Verspätete Werte\n\nEin Wert, der später ankommt, behält seine Messzeit: `measured_at` in `POST /data`, die Zeit `t` eines `batch` (sie gilt für seine Daten, Signale und die Spur), `ts` jedes Spurpunkts und `t` eines Diagramm-Messwerts. Ein älterer Wert überschreibt nie einen neueren. Nachgereichte Einträge (`history` eines Batches) werden bis zu 3 Tage rückwirkend angenommen, ältere werden übergangen und gezählt. Ein Spurpunkt oder Ereignis eines `batch` mit gleicher Zeit und gleichem Ort wird nicht doppelt gespeichert; so verdoppelt ein erneutes Senden über den Batch keine Fahrt, und Fahrten, die durch späte Punkte vollständig werden, erscheinen mit ihren echten Zeiten.",
        "own": "## Eigene Kanäle eines Plugins oder einer Integration\n\nWerte ohne offiziellen Kanal sind *eigene Kanäle* (freie Signale, `POST /api/v1/vehicles/<id>/signals`). Ein Signal, das genau wie eine Zeile deiner eigenen `items`-Einstellung heißt, ist der Rohwert dieser Zeile und von den Regeln 1 bis 3 ausgenommen. Ein Signal mit genau dem Namen eines Kanals mit nur einem Wert (`alarm_state`, `ignition`; nicht `odometer_km`, nicht `vin`) ist ebenfalls kein eigener Kanal: es ist auch der Wert dieses Kanals und von den Regeln 1 bis 3 ausgenommen (sofern es nicht der Rohwert einer Zeile ist, die nicht mit diesem Kanal verbunden ist; siehe [Plugin-API](api.de.md)). Regeln, ab API 1.x:\n\n1. **Der Name beginnt mit dem Plugin:** `<plugin-id>.<name>`, die Kennung klein geschrieben, `-` als `_` (Plugin `my-plugin`: `my_plugin.boost`). Buchstaben, Ziffern, `_` und `.`, bis 64 Zeichen.\n2. **Ein offizieller Name ist nie erlaubt** als eigener Kanal (`doors`, `odometer_km`, `doors.front_left`, auch `my_plugin.odometer_km`): eigene Kanäle gibt es nur, wo die offiziellen nichts haben. Gruppen sind nach dem Plugin-Anfang erlaubt (`my_plugin.dsi.oeldruck`, `my_plugin.obd.drehzahl`).\n3. **Übergang (21.12.2026):** Ein Name ohne den Anfang des Plugins - und ein offizieller Name - wird noch ANGENOMMEN, das Protokoll des Plugins sagt es aber mit dem Grund (ein Name ohne Anfang einmal am Tag, ein offizieller Name höchstens alle 10 Minuten). Beide werden in einer späteren API-Version mit `422` abgelehnt, vorher angekündigt (Änderungsprotokoll).\n4. **Eigentümer:** Das Plugin, dessen Name vorn steht, schreibt den Kanal; alle anderen (Seiten, Integrationen, Home Assistant) lesen nur.\n5. **Entfernen:** Wird das Plugin oder die Integration von einem Auto entfernt, gehen seine eigenen Kanäle (ihre Werte) mit. Eine neue Version eines Pakets, die einen Kanal nicht mehr nennt, behält ihn nicht.\n6. Werte sind Text bis 2000 Zeichen, höchstens 300 eigene Kanäle je Auto; Zahlen und Ja/Nein werden als Text gespeichert und als Text gelesen.\n7. **Jeder eigene Kanal hat einen Namen**, den ein Mensch liest, und das Paket gibt ihn: der Name einer Zeile deiner `items`-Einstellung oder das `label` einer Kachel bzw. eines Seiten-Eintrags, der den Kanal nennt. Die Adresse ist `<plugin-id>.<name>` oder `<plugin-id>.<gruppe>.<name>`: die Gruppe ist frei und freiwillig (sie sortiert, `obd`, `dsi`), der Name ist es nicht. Eine eigene Zeile, die eine Person anlegt, wird nur mit Namen gespeichert; `tools/check_plugin.py` meldet ein Paket, dessen Zeilen man nicht benennen kann. Die Plugin-API nimmt ein Signal ohne Namen weiterhin an - die App zeigt dann den letzten Teil seiner Adresse.\n8. **Zustandswörter** schreibt die App in ihrer Sprache, wo immer der Wert erscheint: `open`, `closed`, `on`, `off`, `true`, `false`, `yes`, `no`, `locked`, `unlocked`, `ok`, `low`, `high`, `active`, `inactive`, `standby`, `error`, `charging`, `comfort`, `sport`, `eco`, `auto`, `normal`, `individual`, `dynamic`, `efficiency`, `offroad`. Gespeichert und gelesen wird der Wert, wie er gesendet wurde.",
        "type_num": "Zahl", "type_bool": "Ja/Nein", "type_text": "Text",
    },
}


def fmt(n: float) -> str:
    return f"{n:,.0f}".replace(",", " ") if float(n).is_integer() else str(n)


UNITS = {  # channels whose name does not say the unit by itself: (EN, DE)
    "consumption_kwh_100km": ("kWh/100 km", "kWh/100 km"),
    "consumption_l_100km": ("L or kWh/100 km", "L oder kWh/100 km"),
    "air_mass_g_s": ("g/s", "g/s"),
    "engine_rpm": ("rpm", "1/min"),
    "nox_ppm": ("ppm", "ppm"),
    "dpf_pressure_hpa": ("hPa", "hPa"),
    "dpf_regen_l_since": ("L", "L"),
    "dpf_regen_h_since": ("h", "h"),
    "fuel_amount": ("L, kg or kWh", "L, kg oder kWh"),
}


def unit_of(key: str, lang: str = "en") -> str:
    if key in UNITS:
        return UNITS[key][0 if lang == "en" else 1]
    for suffix, unit in (("_km", "km"), ("_kmh", "km/h"), ("_c", "°C"), ("_pct", "%"), ("_kw", "kW"), ("_kwh", "kWh"), ("_v", "V"), ("_a", "A"), ("_bar", "bar"), ("_deg", "°"), ("_g", "g"), ("_days", "d"), ("_minutes", "min")):
        if key.endswith(suffix) or f"{suffix}_" in key:
            return unit
    return ""


def page(lang: str) -> str:
    t = TEXT[lang]
    out = [f"# {t['title']}", "", t["lang"], "", t["intro"], "", t["formats"], "", t["numbers"], "", f"| {t['cols'][0]} | {t['cols'][1]} | {t['cols'][2]} |", "|---|---|---|"]
    for key, (_live, low, high) in sorted(c.NUMBERS.items()):
        out.append(f"| `{key}` | {fmt(low)} … {fmt(high)} | {unit_of(key, lang)} |")
    out += ["", t["bools"], "", f"| {t['cols'][0]} |", "|---|"] + [f"| `{k}` |" for k in sorted(c.BOOLS)]
    out += ["", t["texts"], "", f"| {t['cols'][0]} | {t['cols'][1]} | {t['cols'][2]} |", "|---|---|---|"]
    for key, (_live, longest, words) in sorted(c.TEXTS.items()):
        out.append(f"| `{key}` | ≤ {longest} | {', '.join(f'`{w}`' for w in words) if words else ''} |")
    out += ["", t["specials"], "", f"| {t['tcols'][0]} | {t['tcols'][1]} | {t['tcols'][2]} |", "|---|---|---|"]
    kinds = {"time": "time" if lang == "en" else "Zeit", "number": t["type_num"], "text": t["type_text"], "boolean": t["type_bool"], "object": "object" if lang == "en" else "Objekt"}
    for key in sorted(SPECIAL):
        kind, en, de = SPECIAL[key]
        out.append(f"| `{key}` | {kinds[kind]} | {en if lang == 'en' else de} |")
    out += ["", t["late"], "", t["own"], ""]
    return "\n".join(out)


def main() -> int:
    bad = 0
    for lang in ("en", "de"):
        path = ROOT / "docs" / TEXT[lang]["file"]
        text = page(lang)
        if "--check" in sys.argv:
            bad += path.read_text(encoding="utf-8") != text if path.exists() else 1
        else:
            path.write_text(text, encoding="utf-8")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
