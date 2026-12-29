"""The data of the zoomable connection map: EVERY channel of the Plugin API - also the ones nobody uses yet - and what flows through the others.

The older map drew plugins, one hub and the places where the information lands. This one adds the middle: the *channels* (each field a plugin may
send, each interface it may call). A channel nobody uses is **open** (drawn hollow: it could be connected); a channel a plugin uses shows who, in which
direction, how often and how long ago. The channels sit in groups, one group per place where they land (an area of the app or an integration).

Everything is built from the aggregated state that linkmap.py keeps (one query, never the signals themselves); the signals, their raw values and
their small history are only loaded when somebody opens a channel, a plugin or a group (``detail``).
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import UTC, datetime

from . import claims, config, connectors, i18n, icons, items, linkmap, linkmap_names, linkmap_ui, regional

# every data field a plugin may send (POST /data): English, German, unit (the other languages: ``field_label``)
FIELDS: dict[str, tuple[str, str, str]] = {
    "odometer_km": ("Odometer", "Kilometerstand", "km"),
    "vin": ("Vehicle identification number", "Fahrzeug-Identnummer", ""),
    "position": ("Position", "Position", "lat, lon"),
    "ignition": ("Ignition", "Zündung", ""),
    "doors": ("Doors", "Türen", ""),
    "windows": ("Windows", "Fenster", ""),
    "lights": ("Lights", "Licht", ""),
    "locked": ("Locking", "Verriegelung", ""),
    "warnings": ("Warnings", "Warnmeldungen", ""),
    "tyre_pressure_bar": ("Tyre pressure", "Reifendruck", "bar"),
    "charging": ("Charging", "Lädt", ""),
    "plugged": ("Plugged in", "Angesteckt", ""),
    "climate_on": ("Climate on", "Klimatisierung an", ""),
    "parking_brake": ("Parking brake", "Handbremse", ""),
    "alarm_state": ("Alarm system", "Alarmanlage", ""),
    "oil_warning": ("Oil warning", "Ölwarnung", ""),
    "fuel_level_pct": ("Fuel level", "Tankfüllung", "%"),
    "fuel_amount": ("Fuel amount", "Kraftstoffmenge", "L"),
    "range_km": ("Range", "Reichweite", "km"),
    "electric_range_km": ("Electric range", "Elektrische Reichweite", "km"),
    "consumption_kwh_100km": ("Electric consumption", "Stromverbrauch", "kWh/100 km"),
    "speed_kmh": ("Speed", "Geschwindigkeit", "km/h"),
    "speed_limit_kmh": ("Speed limit", "Tempolimit", "km/h"),
    "heading_deg": ("Heading", "Fahrtrichtung", "°"),
    "outside_temp_c": ("Outside temperature", "Außentemperatur", "°C"),
    "cabin_temp_c": ("Cabin temperature", "Innentemperatur", "°C"),
    "target_temp_c": ("Target temperature", "Solltemperatur", "°C"),
    "coolant_temp_c": ("Coolant temperature", "Kühlmitteltemperatur", "°C"),
    "oil_temp_c": ("Oil temperature", "Öltemperatur", "°C"),
    "gearbox_oil_temp_c": ("Gearbox oil temperature", "Getriebeöltemperatur", "°C"),
    "clutch_temp_c": ("Clutch temperature", "Kupplungstemperatur", "°C"),
    "gear": ("Gear", "Gang", ""),
    "engine_rpm": ("Engine speed", "Drehzahl", "rpm"),
    "boost_bar": ("Boost pressure", "Ladedruck", "bar"),
    "rail_pressure_bar": ("Fuel rail pressure", "Raildruck", "bar"),
    "air_mass_g_s": ("Air mass flow", "Luftmasse", "g/s"),
    "exhaust_temp_c": ("Exhaust gas temperature", "Abgastemperatur", "°C"),
    "nox_ppm": ("Nitrogen oxides (NOx)", "Stickoxide (NOx)", "ppm"),
    "battery_12v_v": ("12 V battery", "12-V-Batterie", "V"),
    "battery_12v_pct": ("12 V battery charge level", "12-V-Batterie Ladezustand", "%"),
    "battery_pct": ("Battery", "Batterie", "%"),
    "charge_power_kw": ("Charging power", "Ladeleistung", "kW"),
    "charge_limit_pct": ("Charge limit", "Ladegrenze", "%"),
    "charge_minutes_left": ("Charging time left", "Restladezeit", "min"),
    "charge_state": ("Wallbox state", "Zustand der Wallbox", ""),
    "charge_session_kwh": ("Energy of this charge", "Energie dieser Ladung", "kWh"),
    "charge_session_minutes": ("Duration of this charge", "Dauer dieser Ladung", "min"),
    "charge_voltage_v": ("Charging voltage", "Ladespannung", "V"),
    "charge_current_a": ("Charging current", "Ladestrom", "A"),
    "charge_phases": ("Charging phases", "Ladephasen", ""),
    "charge_current_limit_a": ("Current limit", "Strombegrenzung", "A"),
    "charge_total_kwh": ("Wallbox counter", "Zähler der Wallbox", "kWh"),
    "charge_temp_c": ("Wallbox temperature", "Temperatur der Wallbox", "°C"),
    "charge_mode": ("Charging mode", "Lademodus", ""),
    "car.diag.state": ("Connection to the plug", "Verbindung zum Stecker", ""),
    "car.diag.adapter": ("Diagnostic plug", "Diagnose-Stecker", ""),
    "car.diag.address": ("Address of the plug", "Adresse des Steckers", ""),
    "car.diag.firmware": ("Firmware of the plug", "Firmware des Steckers", ""),
    "car.diag.protocol": ("Protocol", "Protokoll", ""),
    "car.diag.error": ("Last error of the diagnosis", "Letzter Fehler der Diagnose", ""),
    "charge_fault": ("Wallbox fault", "Störung der Wallbox", ""),
    "consumption_l_100km": ("Consumption", "Verbrauch", "L/100 km"),
    "service_due_days": ("Days to service", "Tage bis zum Service", "days"),
    "service_due_km": ("Distance to service", "Strecke bis zum Service", "km"),
    "oil_change_due_days": ("Days to oil change", "Tage bis zum Ölwechsel", "days"),
    "oil_change_due_km": ("Distance to oil change", "Strecke bis zum Ölwechsel", "km"),
    "oil_level_pct": ("Oil level", "Ölstand", "%"),
    "washer_low": ("Washer fluid low", "Waschwasser niedrig", ""),
    "brake_pad_warning": ("Brake pads worn", "Bremsbeläge verschlissen", ""),
    "coolant_low": ("Coolant low", "Kühlmittel niedrig", ""),
    "brake_fluid_low": ("Brake fluid low", "Bremsflüssigkeit niedrig", ""),
    "additive_level_pct": ("Additive level", "Additiv-Stand", "%"),
    "adblue_level_pct": ("AdBlue level", "AdBlue-Stand", "%"),
    "adblue_range_km": ("AdBlue range", "AdBlue-Reichweite", "km"),
    "dpf_soot_g": ("Soot in the filter", "Ruß im Filter", "g"),
    "dpf_regen_km_since": ("Regeneration: km ago", "Regeneration: km her", "km"),
    "dpf_regen_h_since": ("Regeneration: hours ago", "Regeneration: Std. her", "h"),
    "dpf_regen_aborted": ("Interrupted regenerations", "Abgebrochene Regenerationen", ""),
    "oil_ash_g": ("Oil ash in the filter", "Ölasche im Filter", "g"),
    "dpf_soot_warn_g": ("Soot limit: regenerates while driving", "Rußgrenze: regeneriert während der Fahrt", "g"),
    "dpf_soot_max_g": ("Soot limit: workshop regeneration", "Rußgrenze: Werkstatt-Regeneration", "g"),
    "oil_ash_max_g": ("Ash limit of the filter", "Aschegrenze des Filters", "g"),
    "dpf_temp_before_c": ("Temperature before the soot filter", "Temperatur vor dem Partikelfilter", "°C"),
    "dpf_temp_after_c": ("Temperature after the soot filter", "Temperatur nach dem Partikelfilter", "°C"),
    "dpf_pressure_hpa": ("Pressure difference at the soot filter", "Differenzdruck am Partikelfilter", "hPa"),
    "dpf_regen_l_since": ("Fuel since regeneration", "Kraftstoff seit Regeneration", "L"),
    "place": ("Place (town)", "Ort", ""),
    "street": ("Street", "Straße", ""),
    "driver": ("Driver", "Fahrer", ""),
}

# the interfaces: key -> (area, directions, English label, German label, English explanation, German explanation)
INTERFACES: dict[str, tuple[str, tuple[str, ...], str, str, str, str]] = {
    "data": (
        "dashboard", ("get",), "Read the data", "Daten lesen",
        "GET /data: the plugin reads what the app knows about the car (the same values the dashboard shows).",
        "GET /data: Das Plugin liest, was die App über das Auto weiß (dieselben Werte wie im Dashboard).",
    ),
    "events": (
        "dashboard", ("set", "get"), "Events", "Ereignisse",
        "POST /events: messages of the car (an alarm, a charging end ...) that the app turns into notifications; GET /events reads what is there.",
        "POST /events: Meldungen des Autos (ein Alarm, Ladeende ...), die die App zu Benachrichtigungen macht; GET /events liest, was da ist.",
    ),
    "track": (
        "trips", ("set", "get"), "Track", "Fahrspur",
        "POST /track: positions with time while the car drives - the app makes a trip of them (distance, duration, speed, route); GET /track reads them back.",
        "POST /track: Positionen mit Zeit während der Fahrt - die App macht daraus eine Fahrt (Strecke, Dauer, Tempo, Route); GET /track liest sie zurück.",
    ),
    "trip-summary": (
        "trips", ("set",), "Trip summary", "Fahrt-Zusammenfassung",
        "POST /trip-summary: what the trip computer of the car says about a finished trip (consumption, average speed, duration); it is attached to the trip that ended then and whose length fits.",
        "POST /trip-summary: was der Bordcomputer über eine beendete Fahrt sagt (Verbrauch, Durchschnittstempo, Dauer); sie wird an die Fahrt gehängt, die damals endete und deren Länge passt.",
    ),
    "refuel": (
        "energy", ("set",), "Refuel", "Tankung",
        "POST /refuel: a fill-up the plugin saw (amount, price, place); it becomes an entry of the fuel log - without an amount an unfinished entry.",
        "POST /refuel: eine Tankung, die das Plugin gesehen hat (Menge, Preis, Ort); sie wird ein Eintrag im Tanklog - ohne Menge ein unfertiger Eintrag.",
    ),
    "scan": (
        "security", ("set", "get"), "Diagnostic scan", "Diagnose-Scan",
        "POST /scan: the report of a scan of the control units (their fault codes, a few live values); the app keeps it and compares it with the scan before. GET /scans reads them back.",
        "POST /scan: der Bericht eines Scans der Steuergeräte (ihre Fehlercodes, einige Live-Werte); die App hebt ihn auf und vergleicht ihn mit dem Scan davor. GET /scans liest sie zurück.",
    ),
    "signals": (
        "signals", ("get",), "Read free signals", "Freie Signale lesen",
        "GET /signals: the plugin reads the free values it stored before.",
        "GET /signals: Das Plugin liest die freien Werte, die es vorher abgelegt hat.",
    ),
    "rows": (
        "signals", ("set", "get"), "Raw values of rows", "Rohwerte der Zeilen",
        "POST /rows: the raw values of the plugin's own rows; the app keeps them per row and converts them. GET /rows reads the rows back.",
        "POST /rows: die Rohwerte der eigenen Zeilen des Plugins; die App hält sie je Zeile und rechnet sie um. GET /rows liest die Zeilen zurück.",
    ),
    "signals.*": (
        "signals", ("set",), "Free signals", "Freie Signale",
        "POST /signals: values only this car has (any name): the app keeps them and shows them on the Debug page.",
        "POST /signals: Werte, die nur dieses Auto hat (beliebiger Name): Die App behält sie und zeigt sie auf der Debug-Seite.",
    ),
    "logs": (
        "logs", ("set",), "Log lines", "Log-Zeilen",
        "POST /logs: the log of the plugin, shown under More, Log data, on its tab.",
        "POST /logs: das Protokoll des Plugins, gezeigt unter Weiteres, Logdaten, auf seinem Reiter.",
    ),
    "plugin-settings": (
        "control", ("set", "get"), "Settings of the plugin", "Einstellungen des Plugins",
        "GET / PUT /plugin-settings: the plugin reads its settings and may change the ones marked as writable.",
        "GET / PUT /plugin-settings: Das Plugin liest seine Einstellungen und darf die als schreibbar markierten ändern.",
    ),
    "control": (
        "control", ("get",), "What the app asks", "Was die App verlangt",
        "GET /control: what the app asks of the plugin (the debug switch, how long to wait between reports).",
        "GET /control: Was die App vom Plugin verlangt (der Debug-Schalter, wie lange es zwischen Meldungen warten soll).",
    ),
    "vehicles": (
        "control", ("get",), "List of vehicles", "Liste der Fahrzeuge",
        "GET /vehicles: the cars this plugin may use.",
        "GET /vehicles: die Autos, die dieses Plugin nutzen darf.",
    ),
}  # fmt: skip

AREA_ORDER = [a[0] for a in linkmap.AREAS]


def field_label(key: str, t) -> str:
    """The name of a field on the map in the language of the app: English and German from ``FIELDS``, any other as the channel is named everywhere."""
    language = config.language()
    english, german = FIELDS.get(key, (key, key, ""))[:2]
    if language in ("en", "de"):
        return german if language == "de" else english
    from . import addons

    name = linkmap_names.FIELDS.get(language, {}).get(key) or addons.channel_label(key, t)
    return english if name == key else name


def interface_words(key: str) -> tuple[str, str]:
    """``(label, explanation)`` of an interface in the language of the app (English where it has none)."""
    _area, _dirs, en, de, ex_en, ex_de = INTERFACES[key]
    if config.language() == "de":
        return de, ex_de
    return linkmap_names.INTERFACES.get(config.language(), {}).get(key) or (en, ex_en)


def channel_of(area: str, name: str, own: set[str] | frozenset = frozenset()) -> str:
    """The channel a recorded signal belongs to (the key of the catalogue): a field, an interface, the free signals or a page of an integration."""
    if area.startswith("int:"):
        return f"{area}/{name}"
    if name.startswith("signals."):
        return name if name in own else "signals.*"  # (every own channel the car holds has a place of its own)
    return name


def _channel(key: str, area: str, kind: str, label: str, dirs: tuple[str, ...], explain: str, unit: str = "", bounds: str = "") -> dict:
    return {
        "key": key, "area": area, "kind": kind, "label": label, "dirs": list(dirs), "explain": explain, "unit": unit, "range": bounds,
        "users": [], "state": "open", "last": None, "hits": 0,
    }  # fmt: skip


def own_channels(conn: sqlite3.Connection, vehicle_id: int, t) -> list[dict]:
    """One channel for every own (free) channel the car holds, called like the row of a plugin that sends it when the person named that row."""
    named: dict[str, str] = {}
    for r in conn.execute("SELECT manifest, settings FROM vehicle_addons WHERE vehicle_id = ?", (vehicle_id,)):
        try:
            manifest, values = json.loads(r["manifest"]), json.loads(r["settings"] or "{}")
        except ValueError:
            continue
        for setting in manifest.get("settings", []):
            if setting.get("type") == "items":
                for row in items.parse(values.get(setting["key"])).get(items.CUSTOM) or []:
                    if isinstance(row, dict) and row.get("id") and row.get("label"):
                        named[str(row["id"])] = str(row["label"])
    return [
        _channel(f"signals.{r['name']}", "signals", "own", named.get(r["name"], r["name"]), ("set",), t("lmz.own", name=r["name"]))
        for r in conn.execute("SELECT name FROM vehicle_signals WHERE vehicle_id = ? ORDER BY name", (vehicle_id,))
    ]


def catalogue(conn: sqlite3.Connection, vehicle_id: int) -> list[dict]:
    """Every channel of the Plugin API for this car: the data fields, the interfaces and the pages of the installed integrations."""
    t = i18n.translator(config.language())
    out: list[dict] = []
    for key in sorted(connectors.KNOWN - {"measured_at"}, key=lambda k: (AREA_ORDER.index(linkmap.AREA_OF_KEY.get(k, "dashboard")), k)):
        area = linkmap.AREA_OF_KEY.get(key, "dashboard")
        unit = FIELDS[key][2] if key in FIELDS else ""
        bounds = ""
        if key in connectors.NUMBERS:
            _live, lo, hi = connectors.NUMBERS[key]
            bounds = f"{lo} … {hi}"
        elif key in connectors.BOOLS:
            bounds = f"{t('notify.yes')} / {t('notify.no')}"
        label = field_label(key, t)
        explain = t(
            "lmz.field",
            label=label,
            unit=(f" ({unit})" if unit else ""),
            area=t(f"lm.area_{area}"),
            range=(t("lmz.range", range=bounds) if bounds else ""),
        )
        out.append(_channel(key, area, "field", label, ("set",), explain, unit, bounds))
    own = own_channels(conn, vehicle_id, t)
    for key, (area, dirs, *_words) in INTERFACES.items():
        if key == "signals.*" and own:  # (the own channels themselves stand in its place)
            continue
        label, explain = interface_words(key)
        out.append(_channel(key, area, "interface", label, dirs, explain))
    for r in conn.execute("SELECT addon_id, manifest FROM vehicle_addons WHERE vehicle_id = ? AND kind = 'integration'", (vehicle_id,)):
        try:
            manifest = json.loads(r["manifest"])
        except ValueError:
            continue
        for page in manifest.get("pages") or []:
            if not isinstance(page, dict) or not page.get("id") or page.get("kind") == "frame":
                continue
            title = page.get("title")
            title = (
                (title.get(config.language()) or title.get("en") or next(iter(title.values()), ""))
                if isinstance(title, dict)
                else (title or page["id"])
            )
            out.append(
                _channel(f"int:{r['addon_id']}/{page['id']}", f"int:{r['addon_id']}", "page", str(title), ("set", "get"), t("lm.ex_int"))
            )
    return out + own


def model(conn: sqlite3.Connection, vehicle_id: int) -> dict:
    """The whole zoomable map of one car: ``plugins``, ``groups`` (the places, each with its channels) and ``edges`` (plugin - channel)."""
    t = i18n.translator(config.language())
    base = linkmap_ui.build(conn, vehicle_id)
    channels = catalogue(conn, vehicle_id)
    by_key = {c["key"]: c for c in channels}
    known = {p["id"] for p in base["plugins"]}
    own = {c["key"] for c in channels if c["kind"] == "own"}
    edges: dict[tuple[str, str, str], dict] = {}
    for r in conn.execute(
        "SELECT addon_id, direction, name, area, SUM(hits) AS hits, MAX(last_ts) AS last_ts, COUNT(*) AS n FROM signal_state WHERE vehicle_id = ? "
        "GROUP BY addon_id, direction, name, area",
        (vehicle_id,),
    ):
        if r["addon_id"] not in known:
            continue
        key = channel_of(r["area"], r["name"], own)
        ch = by_key.get(key)
        if ch is None:  # a name the catalogue does not know (a newer API): drawn in the group of its area
            ch = by_key[key] = _channel(
                key,
                r["area"],
                "extra",
                r["name"],
                (r["direction"],),
                t(f"lm.ex_{r['area']}") if not r["area"].startswith("int:") else t("lm.ex_int"),
            )
            channels.append(ch)
        if r["direction"] not in ch["dirs"]:
            ch["dirs"].append(r["direction"])
        edge = edges.setdefault(
            (r["addon_id"], key, r["direction"]),
            {"plugin": r["addon_id"], "channel": key, "dir": r["direction"], "hits": 0, "last": None, "n": 0},
        )
        edge["hits"] += r["hits"] or 0
        edge["n"] += r["n"]
        if r["last_ts"] and (not edge["last"] or r["last_ts"] > edge["last"]):
            edge["last"] = r["last_ts"]
    # what a plugin has taken (the interface menu, the bindings of the bridge, ``claims``) is connected even before the first value came: a line
    # without traffic (state "none"), so the map shows what is wired and the rest stays open
    id_of = {p["pk"]: p["id"] for p in base["plugins"]}
    for field, who in claims.owners(conn, vehicle_id).items():
        plugin = id_of.get(who["pk"])
        ch = by_key.get(channel_of(linkmap.AREA_OF_KEY.get(field, "dashboard"), field))
        if plugin is None or ch is None or ch["kind"] != "field":
            continue
        edges.setdefault(
            (plugin, ch["key"], "set"), {"plugin": plugin, "channel": ch["key"], "dir": "set", "hits": 0, "last": None, "n": 0}
        )
    names = {p["id"]: p["name"] for p in base["plugins"]}
    for edge in edges.values():
        edge["state"] = linkmap.activity(edge["last"])
        edge["ago"] = linkmap_ui.ago(edge["last"], t)
        ch = by_key[edge["channel"]]
        ch["users"].append(
            {
                "plugin": edge["plugin"],
                "name": names.get(edge["plugin"], edge["plugin"]),
                "dir": edge["dir"],
                "state": edge["state"],
                "ago": edge["ago"],
                "hits": edge["hits"],
            }
        )
        ch["hits"] += edge["hits"]
        if edge["last"] and (not ch["last"] or edge["last"] > ch["last"]):
            ch["last"] = edge["last"]
    for ch in channels:
        ch["state"] = linkmap.activity(ch["last"]) if ch["users"] else "open"
        ch["ago"] = linkmap_ui.ago(ch["last"], t) if ch["last"] else (t("lmz.row_nodata") if ch["users"] else "")
        ch["users"].sort(key=lambda u: (u["name"].lower(), u["dir"]))
    groups = []
    areas = {a["key"]: a for a in base["areas"]}
    integration_names = {a["key"]: a["name"] for a in base["areas"] if a.get("integration")}
    keys = [k for k in AREA_ORDER if any(c["area"] == k for c in channels)]
    keys += sorted({c["area"] for c in channels if c["area"].startswith("int:")} | set(integration_names))
    if "signals" in keys:  # the own channels stand at the very bottom, below the integrations
        keys = [k for k in keys if k != "signals"] + ["signals"]
    meta = {k: (ic, chip) for k, ic, chip in linkmap.AREAS}
    for key in keys:
        mine = [c for c in channels if c["area"] == key]
        used = [c for c in mine if c["users"]]
        info = areas.get(key) or {}
        integration = key.startswith("int:")
        last = max((c["last"] for c in used if c["last"]), default=None)
        groups.append(
            {
                "area": key,
                "name": info.get("name") or integration_names.get(key) or t(f"lm.area_{key}"),
                "icon": info.get("icon") or meta.get(key, ("puzzle", "c4"))[0],
                "chip": info.get("chip") or meta.get(key, ("puzzle", "c4"))[1],
                "integration": integration,
                "explain": t("lm.ex_int") if integration else t(f"lm.ex_{key}"),
                "ha": bool(info.get("ha")) if info else linkmap_ui._ha_goes(key),
                "state": linkmap.activity(last) if used else "open",
                "n_open": len(mine) - len(used),
                "n_used": len(used),
                "channels": mine,
            }
        )
    body = {
        "plugins": base["plugins"],
        "groups": groups,
        "edges": sorted(edges.values(), key=lambda e: (e["plugin"], e["channel"], e["dir"])),
        "n_open": sum(g["n_open"] for g in groups),
        "n_used": sum(g["n_used"] for g in groups),
        "generated": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    names_used = {p["icon"] for p in body["plugins"]} | {g["icon"] for g in groups} | {"swap"}
    body["icons"] = {n: icons.ICONS.get(n) or icons.ICONS["puzzle"] for n in names_used}  # the paths the map draws (24 x 24)
    body["version"] = hashlib.sha1(
        json.dumps(
            {
                "p": [(p["id"], p["active"]) for p in body["plugins"]],
                "c": [(c["key"], tuple(c["dirs"])) for g in groups for c in g["channels"]],
                "e": [(e["plugin"], e["channel"], e["dir"]) for e in body["edges"]],
            }
        ).encode(),
        usedforsecurity=False,
    ).hexdigest()[:12]
    return body


def light(body: dict) -> dict:
    """What the page refreshes every few seconds: states and times only (a changed ``version`` reloads the page)."""
    return {
        "version": body["version"],
        "plugins": [{"id": p["id"], "meta": p["meta"], "state": p["state"]} for p in body["plugins"]],
        "channels": [
            {"key": c["key"], "state": c["state"], "ago": c["ago"], "hits": c["hits"]} for g in body["groups"] for c in g["channels"]
        ],
        "edges": [{"plugin": e["plugin"], "channel": e["channel"], "dir": e["dir"], "state": e["state"]} for e in body["edges"]],
    }


def detail(conn: sqlite3.Connection, vehicle_id: int, kind: str, ident: str, sub: str, raw_ok: bool) -> dict:
    """Everything about one selection - a channel, a plugin, a group (area / integration) or the line of one plugin and channel: the connections, the
    signals with their last value, the raw value (for those who may see it) and the small history with dates."""
    t = i18n.translator(config.language())
    body = model(conn, vehicle_id)
    names = {p["id"]: p["name"] for p in body["plugins"]}
    by_key = {c["key"]: c for g in body["groups"] for c in g["channels"]}
    group_of = {c["key"]: g for g in body["groups"] for c in g["channels"]}
    own = {k for k, c in by_key.items() if c["kind"] == "own"}
    rows = [
        dict(r)
        for r in conn.execute(
            "SELECT addon_id, direction, name, area, hits, last_ts, last_value FROM signal_state WHERE vehicle_id = ? ORDER BY last_ts DESC, name",
            (vehicle_id,),
        )
        if r["addon_id"] in names
    ]

    def wanted(r: dict) -> bool:
        key = channel_of(r["area"], r["name"], own)
        if kind == "channel":
            return key == ident and (not sub or r["addon_id"] == sub)
        if kind == "plugin":
            return r["addon_id"] == ident and (not sub or key == sub)
        if kind == "group":
            return r["area"] == ident
        return False

    picked = [r for r in rows if wanted(r)]
    title, explain, extra = "", "", []
    if kind == "channel" and ident in by_key:
        ch = by_key[ident]
        title, explain = ch["label"], ch["explain"]
        g = group_of[ident]
        extra = [t("lmz.lands_in", area=g["name"])] + ([t("lm.ha_yes")] if g["ha"] else [])
        extra.append(t("lmz.dirs_" + "_".join(sorted(ch["dirs"]))))
        if not ch["users"]:
            extra.append(t("lmz.open_text"))
        elif all(u["state"] == "none" for u in ch["users"]):
            extra.append(t("lmz.claimed_text"))
    elif kind == "plugin" and ident in names:
        plugin = next(p for p in body["plugins"] if p["id"] == ident)
        title, explain = plugin["name"], t("lmz.plugin_text", meta=plugin["meta"])
        if sub and sub in by_key:
            title = f"{plugin['name']} - {by_key[sub]['label']}"
            explain = by_key[sub]["explain"]
    elif kind == "group":
        g = next((g for g in body["groups"] if g["area"] == ident), None)
        if g:
            title, explain = g["name"], g["explain"]
            extra = [t("lmz.group_counts", used=g["n_used"], open=g["n_open"])] + ([t("lm.ha_yes")] if g["ha"] else [])
    connections = [
        {
            "plugin": e["plugin"], "plugin_name": names.get(e["plugin"], e["plugin"]), "channel": e["channel"], "channel_label": by_key[e["channel"]]["label"],
            "dir": e["dir"], "hits": e["hits"], "state": e["state"], "ago": e["ago"], "when": regional.fdatetime(e["last"]) if e["last"] else "",
        }
        for e in body["edges"]
        if (kind == "channel" and e["channel"] == ident) or (kind == "plugin" and e["plugin"] == ident) or (kind == "group" and by_key[e["channel"]]["area"] == ident)
    ]  # fmt: skip
    signals = []
    for r in picked[: linkmap.MAX_PER_CALL]:
        history = [
            {"ts": h["ts"], "when": regional.fdatetime(h["ts"]), "ago": linkmap_ui.ago(h["ts"], t), "value": h["value"] if raw_ok else None}
            for h in linkmap.history_of(conn, vehicle_id, r["addon_id"], r["direction"], r["name"])
        ]
        signals.append(
            {
                "plugin": r["addon_id"], "plugin_name": names.get(r["addon_id"], r["addon_id"]), "dir": r["direction"], "name": r["name"], "area": r["area"],
                "channel": channel_of(r["area"], r["name"], own), "hits": r["hits"], "ts": r["last_ts"], "when": regional.fdatetime(r["last_ts"]) if r["last_ts"] else "",
                "ago": linkmap_ui.ago(r["last_ts"], t), "has_value": r["last_value"] is not None,
                "value": r["last_value"] if raw_ok else None, "history": history,
            }
        )  # fmt: skip
    return {
        "kind": kind, "id": ident, "title": title, "explain": explain, "extra": extra, "connections": connections, "signals": signals,
        "more": max(0, len(picked) - linkmap.MAX_PER_CALL), "raw": raw_ok,
    }  # fmt: skip
