"""What a package says it will do, read from its description: shown before it is installed."""

from __future__ import annotations

from urllib.parse import urlsplit

from . import addons, config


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
