"""The page *Interfaces* of a plugin or integration: every interface it offers or uses, in one place - what it says about itself (``interfaces`` and
``docs`` of its plugin.json) next to what it really did (``plugin_usage``: addresses and field names, never values). So anyone can see where
an interface is reached and which other package could use it."""

from __future__ import annotations

import re
import sqlite3
from urllib.parse import urlsplit

from . import addons, assets, config, i18n, pluginsvc, regional


def _norm(path: str, vehicle_id: int) -> str:
    """An address without the car's number, so a declared and a seen address compare equal."""
    path = path.replace("<id>", "{id}").replace("{vehicle}", "{id}")
    return re.sub(rf"/vehicles/{vehicle_id}(?=/|$)", "/vehicles/{id}", path)


def preview(m: dict, t) -> dict:
    """What a package says it will do, read from its description alone (nothing of it runs): shown BEFORE it is installed. Four groups of rows
    (``name``, ``path``, ``fields``, ``note``): ``sends`` (to the app), ``reads`` (from the app), ``offers`` (addresses, pages, actions its service
    answers) and ``brings`` (files, the token, settings it may change itself). ``t`` is the translator of the page."""
    rows: dict[str, list[dict]] = {"sends": [], "reads": [], "offers": [], "brings": []}

    def add(group: str, name: str, path: str = "", fields=None, note: str = "") -> None:
        rows[group].append({"name": name, "path": path, "fields": list(fields or []), "note": note})

    for item in m.get("interfaces", []):  # what the package says about itself (in the language of the app when it brings it)
        own = (item.get("l10n") or {}).get(config.language()) or {}
        add(
            item["direction"],
            own.get("name") or item["name"],
            item.get("path", ""),
            item.get("fields"),
            own.get("note") or item.get("note", ""),
        )
    shown = [x["data"] for x in m.get("tiles", []) if x.get("data")]
    if shown:
        add("sends", t("pkg.row_tiles"), "", shown, t("pkg.note_tiles"))
    service = m.get("service") or {}
    for route in service.get("routes", []):
        if route.get("token_header"):
            note = t("svc.public_token", header=route["token_header"])
        else:
            note = t("svc.public") if route.get("public") else t("svc.local")
        add("offers", t("pkg.row_route"), route["prefix"], None, note)
    for page in m.get("pages", []):
        if page.get("kind") == "frame":
            add("offers", t("pkg.row_page", title=page["title"]), page["route"], None, t("pkg.note_frame"))
        else:
            add("offers", t("pkg.row_page", title=page["title"]), "", [f["key"] for f in page.get("fields", [])])
    nav = (m.get("capabilities") or {}).get("navigate")
    if nav:
        add("offers", t("pkg.row_navigate"), nav["path"], None, t("pkg.note_navigate"))
    for button in m.get("buttons", []):
        if button.get("action"):
            add("offers", t("pkg.row_action", label=button["label"]), button["action"], None, t("pkg.note_action"))
    for step in (m.get("setup") or {}).get("flow", []):
        if step["type"] == "check":
            add("offers", t("pkg.row_check", title=step.get("title") or step["id"]), step.get("action", ""), None, t("pkg.note_check"))
        elif step["type"] == "download":
            add("offers", t("pkg.row_make", title=step.get("title") or step["id"]), step.get("action", ""), None, t("pkg.note_make"))
        elif (
            step["type"] == "oauth"
        ):  # who the person logs in at, and who the tokens are exchanged with (the app does that, not the plugin)
            hosts = (
                urlsplit(step["oauth"].get("authorize_url") or step["oauth"]["device_url"]).hostname or "",
                urlsplit(step["oauth"]["token_url"]).hostname or "",
            )
            add("brings", t("pkg.row_login", host=hosts[0]), "", None, t("pkg.note_login", token_host=hosts[1]))
    connector = m.get("connector")
    if connector:  # the APP reads these addresses itself (connector.py): named before anything is installed
        hosts = sorted({urlsplit(r["url"]).hostname or "" for r in connector["requests"]})
        fields = sorted({e["field"] for e in connector["map"] if e["field"] != "measured_at"})
        add(
            "sends",
            t("pkg.row_connector", hosts=", ".join(hosts), minutes=max(1, connector["every"] // 60)),
            "",
            fields,
            t("pkg.note_connector"),
        )
    if m.get("bridge"):  # the APP reads entities of Home Assistant (habridge.py); which ones, the administrator chooses
        from . import habridge

        add("sends", t("pkg.row_bridge"), "", sorted({slot.field for slot in habridge.offered(m) if slot.field}), t("pkg.note_bridge"))
    if m.get("claims"):  # fields of the Plugin API the plugin takes for itself (claims.py)
        add("sends", t("pkg.row_claims"), "", m["claims"], t("pkg.note_claims"))
    for setting in m.get(
        "settings", []
    ):  # a menu of interfaces (type ``interfaces``): the person chooses, and only what is ticked is taken
        if setting.get("offers") and not m.get("bridge"):
            add("sends", t("pkg.row_choice"), "", setting["offers"], t("pkg.note_choice"))
    for d in m.get("downloads", []):
        add("brings", t("pkg.row_download", label=d["label"]), d["path"], None, d.get("note", ""))
    for f in m.get("files", []):
        add(
            "brings",
            t("pkg.row_file", label=f["label"]),
            f["name"],
            None,
            " · ".join(x for x in (f.get("version", ""), f.get("note", "")) if x),
        )
    for b in m.get("bundles", []):
        add(
            "brings",
            t("pkg.row_bundle", label=b["label"]),
            b["name"],
            None,
            " · ".join(
                x
                for x in (
                    b.get("version", ""),
                    b.get("note", ""),
                    t("pkg.note_bundle_cfg" if b.get("connection_file_to") else "pkg.note_bundle", n=len(b.get("entries", []))),
                )
                if x
            ),
        )
    if m.get("connection_file"):
        add("brings", t("pkg.row_connfile"), m["connection_file"]["name"], None, t("pkg.note_connfile"))
    writes = [f["key"] for f in m.get("settings", []) if f.get("service_writable") or f.get("type") == "value"]
    if writes:
        add("brings", t("pkg.row_writes"), "", writes)
    is_plugin = m.get("kind", "plugin") == "plugin"
    if is_plugin and addons.needs_token(m):
        add("brings", t("pkg.row_token"), "", None, t("pkg.note_token"))
    return {
        "rows": rows,
        "has_any": any(rows.values()),
        # the package says so itself: an empty list of interfaces = it sends nothing and reads nothing
        "declared_none": m.get("interfaces") == [] and not (rows["sends"] or rows["reads"] or rows["offers"]),
        "no_token": is_plugin and not addons.needs_token(m),
    }


def view(conn: sqlite3.Connection, vehicle_id: int, addon: dict, base_url: str) -> dict:
    """Everything for the page, as plain data: ``sends`` / ``reads`` / ``offers`` (each a list of rows), the ``settings`` and the ``docs`` text."""
    m = addon["m"]
    t = i18n.translator(config.language())
    seen = [dict(r) for r in conn.execute(
        "SELECT method, endpoint, fields, hits, last_seen FROM plugin_usage WHERE vehicle_id = ? AND addon_id = ? ORDER BY endpoint, method",
        (vehicle_id, addon["addon_id"]),
    )]  # fmt: skip
    used = {(r["method"], _norm(r["endpoint"], vehicle_id)): r for r in seen}
    # (method, address) of the seen calls that a declared interface stands for: they are not listed a second time
    matched: set[tuple[str, str]] = set()

    def find(direction: str, key: str):
        """What was seen of a declared interface: the time of the newest call, the number of all of them and the names of the fields they carried. A
        plugin sends with POST (or PUT) and reads with GET; an offered address is called with any method. Every call that the declaration covers counts
        as declared (it is not listed again below)."""
        if not key:
            return None
        methods = {"sends": ("POST", "PUT"), "reads": ("GET",)}.get(direction)
        hits = [r for (method, endpoint), r in used.items() if endpoint == key and (methods is None or method in methods)]
        if not hits:
            return None
        matched.update((r["method"], key) for r in hits)
        names = dict.fromkeys(x for r in hits for x in (r["fields"] or "").split(", ") if x)
        return {**max(hits, key=lambda r: r["last_seen"]), "hits": sum(r["hits"] for r in hits), "fields": ", ".join(names)}

    rows: dict[str, list[dict]] = {"sends": [], "reads": [], "offers": []}
    for item in m.get("interfaces", []):
        key = _norm(item["path"], vehicle_id) if item["path"] else ""
        hit = find(item["direction"], key)
        said = {f.split("[")[0] for f in item.get("fields", [])}
        # fields that were really sent, but are not in the description of the package
        extra = [f for f in (hit["fields"].split(", ") if hit else []) if f and f not in said]
        own = (item.get("l10n") or {}).get(config.language()) or {}
        rows[item["direction"]].append(
            {
                **item,
                **({"name": own["name"]} if own.get("name") else {}),
                **({"note": own["note"]} if own.get("note") else {}),
                "declared": True,
                "seen": regional.fdatetime(hit["last_seen"]) if hit else "",
                "hits": hit["hits"] if hit else 0,
                **({"extra": extra} if extra else {}),
            }
        )
    service = m.get("service") or {}
    for route in service.get("routes", []):
        hit = find("offers", route["prefix"])
        rows["offers"].append(
            {
                "direction": "offers",
                "name": t("ifc.row_route"),
                "path": (base_url.rstrip("/") if base_url else "https://<address>") + route["prefix"],
                "note": (t("svc.public_token", header=route["token_header"]) if route.get("token_header") else t("svc.public"))
                if route["public"]
                else t("svc.local"),
                "declared": True,
                "auto": True,
                "seen": regional.fdatetime(hit["last_seen"]) if hit else "",
                "hits": hit["hits"] if hit else 0,
            }
        )
    for page in m.get("pages", []):
        if page.get("kind") == "frame":  # a page of the plugin's own service has no entries to read or write
            continue
        rows["offers"].append(
            {
                "direction": "offers",
                "name": t("pkg.row_page", title=page["title"]),
                "path": f"/api/v1/vehicles/{{id}}/modules/{addon['addon_id']}/{page['id']}",
                "note": t("ifc.note_page"),
                "fields": [f["key"] for f in page["fields"]],
                "declared": True,
                "auto": True,
            }
        )
    for r in seen:
        key = _norm(r["endpoint"], vehicle_id)
        if (r["method"], key) in matched:
            continue
        direction = "offers" if not key.startswith("/api/") else ("reads" if r["method"] == "GET" else "sends")
        rows[direction].append(
            {
                "direction": direction,
                "name": r["method"] + " " + key,
                "path": key,
                "fields": [x for x in r["fields"].split(", ") if x],
                "note": "",
                "declared": False,
                "seen": regional.fdatetime(r["last_seen"]),
                "hits": r["hits"],
            }
        )
    for d in m.get("downloads", []):
        rows["offers"].append(
            {
                "direction": "offers",
                "name": t("pkg.row_download", label=d["label"]),
                "path": d["path"],
                "note": d["note"],
                "declared": True,
                "auto": True,
                "download": True,
            }
        )
    if m.get("connection_file"):
        rows["offers"].append(
            {
                "direction": "offers",
                "name": t("pkg.row_connfile"),
                "path": m["connection_file"]["name"],
                "note": t("ifc.note_connfile"),
                "declared": True,
                "auto": True,
            }
        )
    offered = pluginsvc.approved(addon)
    return {
        "rows": rows,
        "docs": m.get("docs", ""),
        "docs_parts": assets.docs_parts(addon, offered),
        "files": assets.listing(addon, offered),
        "files_offered": offered,
        "settings": [f for f in m.get("settings", []) if f["type"] not in addons.NO_VALUE],
        "service": bool(service),
        "downloads": m.get("downloads", []),
        "has_any": any(rows.values()),
    }
