"""Routes: the pages of installed integrations (page modules). Everything is per vehicle; a stopped integration has no page."""

from __future__ import annotations

import json
import re
from urllib.parse import urlencode

from fastapi import Request
from fastapi.responses import JSONResponse, RedirectResponse, Response

from . import (
    addons,
    addonurl,
    assets,
    auth_web,
    codingimport,
    config,
    customassets,
    db,
    emergency_web,
    events,
    framehead,
    frametheme,
    i18n,
    icons,
    navigation,
    pagemods,
    rights,
    sources,
)
from .web import app, form_dict, go, render, vehicle_ctx, vehicle_or_404


def _series(raw) -> list[float]:
    """The values of a curve: a list of numbers or of ``[time, value]`` pairs (or the same as JSON text), at most 60, nothing else."""
    import json

    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except ValueError:
            return []
    out: list[float] = []
    for p in raw if isinstance(raw, list) else []:
        v = p[-1] if isinstance(p, list) and p else p
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) < 1e12:
            out.append(round(float(v), 3))
    return out[-60:]


ROWS_PER_PIECE = 50  # rows of a table page that come at once; the rest on a press of *Load more* (nothing is read twice, nothing waits for rows nobody scrolled to)


def _view(page: dict, rows: list[dict], reveal: int | None = None) -> list[dict]:
    """What the template shows per entry: the title, the second line, the other values and the byte comparisons."""
    out = []
    fields = page["fields"]
    hidden = pagemods.secret_keys(page)
    title_keys = [f["key"] for f in fields if f["role"] == "title"] or [fields[0]["key"]]
    sub_keys = [f["key"] for f in fields if f["role"] == "subtitle"]
    choices = {  # the words of a select, in the language of the page (what is stored is the short name of the choice)
        f["key"]: {o["value"]: o["label"] for o in f.get("options", [])} for f in fields if f["type"] == "select"
    }

    def said(d: dict, key: str) -> str:
        value = d.get(key, "")
        return choices[key].get(value, value) if key in choices else value

    for r in rows:
        d = r["data"]
        facts, diffs = [], []
        for f in fields:
            value = d.get(f["key"], "")
            if f["key"] in title_keys or f["key"] in sub_keys:
                continue
            if f["type"] == "hex" and f.get("compare"):
                diffs.append(
                    {
                        "key": f["key"],
                        "old_line": " ".join(
                            c["old"]
                            for c in pagemods.byte_diff(d.get(f["compare"], ""), value or d.get(f["compare"], ""))["cells"]
                            if c["old"]
                        ),
                        "label": f["label"],
                        "old_label": next(x["label"] for x in fields if x["key"] == f["compare"]),
                        "diff": pagemods.byte_diff(
                            d.get(f["compare"], ""), value or d.get(f["compare"], "")
                        ),  # nothing changed yet: now = original
                    }
                )
                continue
            if f["type"] == "hex" and any(x.get("compare") == f["key"] for x in fields):
                continue  # shown inside the comparison of the other field
            if value not in ("", "0") or f["type"] != "bool":
                if f["type"] == "bool":
                    value = "✓"
                elif f["type"] == "select" and value:
                    value = said(d, f["key"])
                if value and f["type"] == "secret":  # the code itself is in the page only after "Show" for this entry
                    facts.append(
                        {"key": f["key"], "label": f["label"], "value": value if reveal == r["id"] else "••••••", "kind": "secret"}
                    )
                elif value:
                    facts.append({"key": f["key"], "label": f["label"], "value": value, "kind": f["type"]})
        out.append(
            {
                "id": r["id"],
                "q": " ".join(str(v) for k, v in d.items() if isinstance(v, str) and k not in hidden).lower()[:3000],
                "changed": sum(len(x["diff"]["changed"]) for x in diffs),
                "data": d,
                "badge": said(d, title_keys[0]) if len(title_keys) > 1 else "",  # a short code in front (an address, a number)
                "title": " · ".join(said(d, k) for k in (title_keys[1:] if len(title_keys) > 1 else title_keys) if d.get(k)) or "–",
                "subtitle": " · ".join(said(d, k) for k in sub_keys if d.get(k)),
                "facts": facts,
                "diffs": diffs,
                "bits_json": d.get("_bits", ""),
                "groups_json": d.get("_groups", ""),
            }
        )
    return out


def _frame_address(request: Request, conn, vehicle, page: dict) -> str:
    """The address of a frame page with what the page may use: language, car, units, design and the ready-made addresses of the design (variables, kit),
    of the head and of the map tiles."""
    from urllib.parse import quote

    from . import themes, units, userprefs

    base = request.state.base
    theme = themes.current(conn)
    me = auth_web._acting_user(request, conn) if rights.personal(request) else None
    mine = userprefs.get(conn, me["id"] if me else None, "design")
    if mine and mine in themes.available():
        theme = mine
    if vehicle["theme"] and vehicle["theme"] in themes.available():
        theme = vehicle["theme"]
    sep = "&" if "?" in page["route"] else "?"
    css = quote(f"{base}/frame-theme.css?theme={theme}", safe="")
    kit = quote(f"{base}/frame-kit.css?theme={theme}", safe="")
    tiles = quote(f"{base}/tiles", safe="")
    key = request.query_params.get(
        "key", ""
    )  # a tile of a display page leads to the big view of ONE value: only a plain series name is handed on
    extra = f"&key={key}" if re.fullmatch(r"[a-z][a-z0-9_.]{0,39}", key) else ""
    return f"{base}{page['route']}{sep}lang={config.language()}&car={vehicle['id']}&units={units.of().system}&theme={theme}&css={css}&kit={kit}&tiles={tiles}{extra}"


def section_tabs(vehicle, mod: dict, page: dict) -> list[dict] | None:
    """The tab bar of an integration with several pages (one page: none). Every tab carries the symbol of its page (or of the integration); on a narrow
    screen the bar then shows the symbols only (``fold``), the name stays in the title and for screen readers."""
    base = f"/v/{vehicle['slug']}/pages/{mod['addon_id']}"
    shown = [p for p in mod["pages"] if not p.get("hidden")]
    if len(shown) < 2:
        return None
    tabs = [
        {"href": f"{base}/{p['id']}", "title": p["title"], "on": p["id"] == page["id"], "icon": p.get("icon") or mod.get("icon") or ""}
        for p in shown
    ]
    tabs[0]["fold"] = True
    return tabs


def bundle_head_of(mod: dict, tabs) -> dict | None:
    """With a tab bar the big title of every page is the name of the integration (the page name stands in its tab)."""
    return {"icon": mod.get("icon") or "puzzle", "title": mod.get("name") or mod["addon_id"]} if tabs else None


def _context(conn, vehicle, mod: dict, page: dict, reveal: int | None = None):
    base = f"/v/{vehicle['slug']}/pages/{mod['addon_id']}"
    tabs = section_tabs(vehicle, mod, page)
    return {
        **vehicle_ctx(conn, vehicle, navigation.X + mod["addon_id"]),
        "hide_hero": True,
        "mod": mod,
        "importers": [{"id": i, **codingimport.IMPORTERS[i]} for i in mod.get("import") or [] if i in codingimport.IMPORTERS],
        "page": page,
        "pm_groups": pagemods.group_fields,
        "base_url": base + "/" + page["id"],
        "section_tabs": tabs,
        "bundle_head": bundle_head_of(mod, tabs),
        "reveal": reveal,
        "view": _view(page, pagemods.rows(conn, vehicle["id"], mod["addon_id"], page["id"], page.get("order")), reveal),
    }


def _cell(field: dict, value) -> str:
    """One value of a table: a choice as its words, a yes / no as a word, the unit behind a number."""
    if field["type"] == "select":
        value = next((o["label"] for o in field.get("options", []) if o["value"] == value), value)
    if field["type"] == "bool" and value not in ("", None):
        return "✓" if str(value).lower() in ("1", "true", "yes", "on") else "–"
    if value in ("", None):
        return ""
    return f"{value} {field['unit']}" if field.get("unit") else str(value)


def _manage_buttons(conn, request: Request, vehicle, page: dict) -> list[dict]:
    """``manage`` of a page: the buttons the PACKAGE puts at its top right - to a page of the app of this car, to the web, or to the settings of a plugin
    of this car (only for who may change them, and only while that plugin is installed)."""
    from .connectors_web import _may_manage

    lang = config.language()
    out = []
    for link in page.get("manage") or []:  # (at most three)
        words = (link.get("l10n") or {}).get(lang) or (link.get("l10n") or {}).get(lang.split("-")[0]) or {}
        button = {"label": words.get("label") or link["label"], "web": False}
        if link.get("url"):
            button.update(href=link["url"], web=True, icon="open-in-new")
        elif link.get("app"):
            button.update(href=f"/v/{vehicle['slug']}/{link['app']}", icon="arrow-right")
        else:
            row = conn.execute(
                "SELECT id, kind, manifest FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ? AND status != 'missing'",
                (vehicle["id"], link["plugin"]),
            ).fetchone()
            if row is None or not _may_manage(request):
                continue
            tail = "/settings" + (f"#tab-{link['tab']}" if link.get("tab") else "")
            button.update(
                href=addonurl.path(row["kind"], vehicle["slug"], row["id"], tail), icon=_tab_icon(row["manifest"], link.get("tab"))
            )
        if link.get("icon") in icons.ICONS:  # (the package's own choice; a name the app does not know keeps the usual one)
            button["icon"] = link["icon"]
        out.append(button)
    return out


def _tab_icon(manifest: str, tab: str | None) -> str:
    """The icon of the settings tab a ``manage`` button opens (without one, or for the whole settings page: the gear)."""
    try:
        fields = json.loads(manifest).get("settings") or []
    except (ValueError, AttributeError):
        fields = []
    return next((f["icon"] for f in fields if tab and f.get("type") == "tab" and f.get("id") == tab and f.get("icon")), "settings")


def _own_package(conn, vid: int, addon_id: str) -> bool:
    """An integration of the person's own: not from the standard source (another source, or a file)."""
    row = conn.execute(
        "SELECT s.url FROM vehicle_addons a LEFT JOIN sources s ON s.id = a.source_id WHERE a.vehicle_id = ? AND a.addon_id = ?",
        (vid, addon_id),
    ).fetchone()
    return row is None or row["url"] != sources.DEFAULT_URL


def _show(request: Request, vid: int, addon_id: str, page_id: str | None, form=None, error=None, edit_id=None, status=200):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        mod = pagemods.module(conn, vid, addon_id)
        page = pagemods.page_of(mod, page_id) if mod else None
        if mod is None or page is None:
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        request.state.no_help = _own_package(conn, vid, addon_id)  # no (?) on the pages of an own integration (the owner, 2026-12)
        if (
            page.get("kind") == "frame"
        ):  # the page of the package IS the page: opened as a whole window with the head of Car Assistant on it
            return RedirectResponse(_frame_address(request, conn, vehicle, page), status_code=303)
        if page.get("kind") in addons.DRAWN_KINDS:  # the emergency card and its checklists: drawn by the app from the data of the car
            return emergency_web.show(
                request, conn, vehicle, mod, page, section_tabs(vehicle, mod, page), _manage_buttons(conn, request, vehicle, page)
            )
        if page.get("kind") == "chart":
            from . import seriesdata

            lang = config.language()
            have = set(seriesdata.names(conn, vid))
            choices = [
                {"key": x["key"], "label": ((x.get("l10n") or {}).get(lang) or {}).get("label") or x["label"]} for x in page["series"]
            ] or [{"key": k, "label": k} for k in sorted(have)]
            key = request.query_params.get("key", "")
            if key not in {c["key"] for c in choices}:
                key = choices[0]["key"] if choices else ""
            return render(
                request,
                "chart_page.html",
                **vehicle_ctx(conn, vehicle, navigation.X + addon_id),
                manage=_manage_buttons(conn, request, vehicle, page),
                hide_hero=True,
                mod=mod,
                page=page,
                section_tabs=(tabs := section_tabs(vehicle, mod, page)),
                bundle_head=bundle_head_of(mod, tabs),
                choices=choices,
                key=key,
                data_url=f"/v/{vehicle['slug']}/pages/{addon_id}/{page['id']}/series.json",
            )
        if page.get("kind") == "table":
            from . import icons

            switch = page.get("row_switch") or {}
            helper = {page.get(k) for k in ("group_by", "group_note", "row_page", "series_field", "icon_field")} | {
                switch.get("field"),
                switch.get("setting_field"),
            }
            helper -= {None, ""}
            cols = [
                f for f in page["fields"] if f["type"] != "secret" and f["key"] not in helper
            ]  # the group is a heading row, the helpers no columns
            icon_key, row_key = page.get("icon_field") or "", page.get("row_key") or ""
            shown = []
            own_pages = {p["id"] for p in mod["pages"]}
            sw_owner, sw_settings = None, set()
            if (
                switch
            ):  # the package whose settings the switches turn (this one, or another one of the car) and which of its settings are switches
                every = addons.list_for(conn, vid)
                sw_owner = (
                    next((a for a in every if a["addon_id"] == switch.get("package")), None)
                    if switch.get("package")
                    else next((a for a in every if a["id"] == mod["pk"]), None)
                )
                if sw_owner and sw_owner["active"]:
                    sw_settings = {f["key"] for f in sw_owner["m"].get("settings", []) if f.get("type") == "bool"}
            for r in pagemods.rows(conn, vid, addon_id, page["id"], page.get("order")):
                key = str(r["data"].get(row_key, "")) if row_key else str(r["id"])
                target = str(r["data"].get(page.get("row_page") or "", "") or "")
                shown.append(
                    {
                        "id": r["id"],
                        "key": key,
                        "actions": bool(
                            key
                        ),  # a row without a key (a heading line of the data) gets no buttons: the plugin could only refuse them
                        "href": f"{request.state.base}/v/{vehicle['slug']}/pages/{addon_id}/{target}" if target in own_pages else "",
                        "series": _series(r["data"].get(page.get("series_field") or "")),
                        "note": str(r["data"].get(page.get("group_note") or "", "") or ""),
                        "switch": (
                            {
                                "setting": str(r["data"].get(switch["setting_field"], "")),
                                "on": str(r["data"].get(switch["field"], "")).lower() in ("1", "true", "yes", "on"),
                            }
                            if switch and str(r["data"].get(switch["setting_field"], "")) in sw_settings
                            else None
                        ),
                        "icon": r["data"].get(icon_key) if r["data"].get(icon_key) in icons.ICONS else "",
                        "cells": [_cell(f, r["data"].get(f["key"], "")) for f in cols],
                        "group": r["data"].get(page.get("group_by") or "", ""),
                    }
                )
            if page.get("group_order"):  # the groups in the order the package named; the others after them, alphabetically
                named = page["group_order"]
                shown.sort(
                    key=lambda r: (
                        named.index(r["group"]) if r["group"] in named else len(named),
                        "" if r["group"] in named else str(r["group"]).lower(),
                    )
                )
            q = (request.query_params.get("q") or "").strip()[:80] if page.get("filter") else ""
            if q:
                shown = [r for r in shown if any(q.lower() in c.lower() for c in r["cells"])]
            sort = request.query_params.get("sort", "") if page.get("sort") else ""
            desc = request.query_params.get("dir") == "desc"
            col_at = next((n for n, c in enumerate(cols) if c["key"] == sort), None)
            if col_at is not None:
                order = list(
                    dict.fromkeys(r["group"] for r in shown)
                )  # the groups keep the order they came in; inside a group the column sorts

                def _by(r, n=col_at):
                    text = r["cells"][n]
                    try:
                        return (0, float(text.split(" ")[0].replace(",", ".")), "")
                    except ValueError:
                        return (1, 0.0, text.lower())

                shown.sort(key=_by, reverse=desc)
                shown.sort(key=lambda r: order.index(r["group"]))
            row_buttons = []
            if page.get("row_buttons") and rights.is_admin(
                request
            ):  # buttons of the package (or of another package of this car), the ones that show right now
                from . import pluginsvc

                every = addons.list_for(conn, vid)
                for ref in page["row_buttons"]:
                    other, _, bid = ref.rpartition(":")
                    owner = (
                        next((a for a in every if a["addon_id"] == other), None)
                        if other
                        else next((a for a in every if a["id"] == mod["pk"]), None)
                    )
                    if (
                        not owner or not owner["active"] or not pluginsvc.approved(owner)
                    ):  # (a service nobody approved does not run: what calls it is not offered)
                        continue
                    btn = next(
                        (b for b in owner["m"].get("buttons", []) if b["id"] == bid and b.get("shown", True) and b.get("action")), None
                    )
                    if btn and not (
                        other and btn.get("command")
                    ):  # (a command towards the car is never borrowed by another package's page)
                        row_buttons.append({**btn, "pk": owner["id"], "kind": owner["kind"]})
            params = (
                request.query_params
            )  # a long table comes in pieces of ROWS_PER_PIECE: the first one with the page, the rest on a press of the button
            part = params.get("part") == "1"
            start = max(0, int(params["start"])) if part and params.get("start", "").isdigit() else 0
            count = ROWS_PER_PIECE if part else min(max(ROWS_PER_PIECE, int(params["n"]) if params.get("n", "").isdigit() else 0), 5000)
            total, piece = len(shown), shown[start : start + count]
            groups, last = [], (shown[start - 1]["group"] if start else object())
            for r in piece:  # a heading row each time the group changes (a piece goes on in the group the one before ended in)
                if page.get("group_by") and r["group"] != last:
                    by = next((f for f in page["fields"] if f["key"] == page["group_by"]), None)  # a choice is headed by its words
                    head = _cell(by, r["group"]) if by and by["type"] == "select" else r["group"]
                    groups.append({"head": head or "-", "note": r["note"]})
                    last = r["group"]
                groups.append(r)
            left = total - (start + len(piece))
            here = f"/v/{vehicle['slug']}/pages/{addon_id}/{page['id']}"
            keep = urlencode({k: params[k] for k in ("q", "sort", "dir") if params.get(k)})
            more = (
                {
                    "left": min(left, ROWS_PER_PIECE),
                    "href": f"{request.state.base}{here}?{keep + '&' if keep else ''}n={start + len(piece) + ROWS_PER_PIECE}",
                    "fetch": f"{request.state.base}{here}?{keep + '&' if keep else ''}part=1&start={start + len(piece)}",
                }
                if left > 0
                else None
            )
            return render(
                request,
                "_table_rows.html" if part else "table_page.html",
                more=more,
                manage=[] if part else _manage_buttons(conn, request, vehicle, page),
                **vehicle_ctx(conn, vehicle, navigation.X + addon_id),
                hide_hero=True,
                mod=mod,
                page=page,
                section_tabs=(tabs := section_tabs(vehicle, mod, page)),
                bundle_head=bundle_head_of(mod, tabs),
                q=q,
                sort=sort if col_at is not None else "",
                desc=desc,
                row_buttons=row_buttons,
                sw=(
                    {
                        "url": f"{request.state.base}/v/{vehicle['slug']}/{sw_owner['kind']}s/{sw_owner['id']}/rowswitch",
                        "ask": switch.get("confirm") or ("" if not switch.get("confirm_off") else "-"),
                    }
                    if switch and sw_owner and sw_settings and rights.is_admin(request)
                    else None
                ),
                has_icons=bool(icon_key),
                cols=cols,
                lines=groups,
                group_by=page.get("group_by") or "",
            )
        if page.get("kind") == "text":
            lang = config.language()
            blocks = [
                {
                    **{k: v for k, v in b.items() if k != "l10n"},
                    **(b.get("l10n", {}).get(lang) or b.get("l10n", {}).get(lang.split("-")[0]) or {}),
                }
                for b in page.get("blocks", [])
            ]
            for b, raw in zip(blocks, page.get("blocks", []), strict=True):  # a link keeps its address when only its words are translated
                if raw.get("link"):
                    b["link"] = {**raw["link"], **(b.get("link") or {})}
            if any(
                b.get("button") for b in blocks
            ):  # a button of the package: the same one as on its tile (it knows whether it shows right now)
                row = next((a for a in addons.list_for(conn, vid) if a["id"] == mod["pk"]), None)
                byid = {b["id"]: b for b in (row["m"].get("buttons", []) if row else []) if b.get("shown", True) and b["id"]}
                blocks = [{**b, "btn": byid.get(b["button"])} if b.get("button") else b for b in blocks]
                blocks = [b for b in blocks if not b.get("button") or b.get("btn")]
            if not rights.is_admin(request):  # (only a button that opens a page stays: the others call the package or its set-up)
                blocks = [b for b in blocks if not b.get("button") or (b.get("btn") or {}).get("page")]
            return render(
                request,
                "text_page.html",
                **vehicle_ctx(conn, vehicle, navigation.X + addon_id),
                manage=_manage_buttons(conn, request, vehicle, page),
                hide_hero=True,
                mod=mod,
                page=page,
                section_tabs=(tabs := section_tabs(vehicle, mod, page)),
                bundle_head=bundle_head_of(mod, tabs),
                blocks=blocks,
            )
        if page.get("kind") == "display":
            from . import display

            lang = config.language()
            lines = display.series(vid, page) if any(i.get("history") for i in page.get("items", [])) else {}
            rows = display.build(conn, vid, page, i18n.translator(lang), lang, lines, addon_id)
            groups = display.groups_of(conn, vid, page, addon_id, lang)
            group = request.query_params.get("g", "")
            if groups:
                group = group if group in {g["id"] for g in groups} else groups[0]["id"]
                rows = [r for r in rows if r["group"] in ("", group)]
            live = display.is_live(conn, vid, page, addon_id)
            return render(
                request,
                "display_page.html",
                **vehicle_ctx(conn, vehicle, navigation.X + addon_id),
                manage=_manage_buttons(conn, request, vehicle, page),
                hide_hero=True,
                mod=mod,
                page=page,
                section_tabs=(tabs := section_tabs(vehicle, mod, page)),
                bundle_head=bundle_head_of(mod, tabs),
                dsp=rows,
                dsp_groups=groups,
                dsp_group=group if groups else "",
                ring=display.RING,
                live=live,
                dsp_warn_hex=display.WARN_HEX,
                dsp_tile_hex=display.TILE_HEX,
                dsp_danger_hex=display.DANGER_HEX,
                stand="" if live else display.stand(rows),
            )
        if page.get("kind") == "plan":
            from . import reminders

            rs = next((r for r in reminders.status(conn, vid) if r["addon_id"] == addon_id and r["id"] == page["reminder"]), None)
            addon = next((a for a in addons.list_for(conn, vid) if a["addon_id"] == addon_id), None)
            ring = reminders.plan_ring(rs["plan"]) if rs and rs["plan"].get("editable") else None
            return render(
                request,
                "plan_page.html",
                **vehicle_ctx(conn, vehicle, navigation.X + addon_id),
                manage=_manage_buttons(conn, request, vehicle, page),
                hide_hero=True,
                mod=mod,
                page=page,
                rs=rs,
                ring=ring,
                addon=addon,
                range_choices=reminders.RANGE_CHOICES,
                base_url=f"/v/{vehicle['slug']}/pages/{addon_id}/{page['id']}",
            )
        raw = "" if rights.limited(request) else request.query_params.get("reveal", "")  # (a stored secret is for administrators)
        ctx = _context(conn, vehicle, mod, page, int(raw) if raw.isdigit() else None)
        ctx["manage"] = _manage_buttons(conn, request, vehicle, page)
    response = render(request, "module_page.html", status=status, form=form or {}, error=error, edit_id=edit_id, **ctx)
    if ctx["reveal"] is not None:
        response.headers["Cache-Control"] = "no-store"  # a page that shows an access code is never kept
    return response


@app.get("/v/{vid}/pages/{addon_id}")
def module_home(request: Request, vid: int, addon_id: str):
    return _show(request, vid, addon_id, None)


@app.get("/v/{vid}/pages/{addon_id}/_pkg/{name}")
def package_asset(request: Request, vid: int, addon_id: str, name: str):
    """``custom.css`` / ``custom.js`` of a package: only for a package that is installed, switched on and APPROVED as it is now (``pagemods`` adds ``custom`` to its
    module only then), only under its own address - the pages of that package link it, no other page does. The style sheet is scoped and cleaned on the way out
    (``customassets``); the script goes out as approved. The address carries the first 16 characters of the checksum: with them right the file is kept for good."""
    if name not in customassets.NAMES:
        return Response(status_code=404)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        mod = pagemods.module(conn, vid, addon_id)
        sha = ((mod or {}).get("custom") or {}).get(name.rsplit(".", 1)[-1], "")
        addon = addons.get(conn, vid, mod["pk"]) if mod and sha else None
    data = assets.read_custom(addon, name) if addon else None
    if data is None:
        return Response(status_code=404, headers={"Cache-Control": "no-store"})
    if name.endswith(".css"):
        body, media = customassets.scope_css(data.decode("utf-8", "replace"), addon_id).encode("utf-8"), "text/css; charset=utf-8"
    else:
        # one scope per run: a page of the package that is opened again later (soft navigation) runs the file again, and a ``const`` at the top would fail the second time
        body, media = b"(function () {\n" + data + b"\n})();\n", "text/javascript; charset=utf-8"
    kept = request.query_params.get("v") == f"{sha[:16]}.{customassets.REVISION}"
    return Response(
        content=body,
        media_type=media,
        headers={"Cache-Control": "private, max-age=31536000, immutable" if kept else "no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.get("/v/{vid}/pages/{addon_id}/{page_id}/series.json")
def chart_series(request: Request, vid: int, addon_id: str, page_id: str):
    """The data of the big chart: ``?key=<series>`` -> ``{"key", "label", "unit", "drives": [{"drive", "points": [[t, v], ...]}]}`` (what a plugin sent, else ``history_route``)."""
    from . import display, seriesdata

    key = request.query_params.get("key", "")
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        mod = pagemods.module(conn, vid, addon_id)
        page = pagemods.page_of(mod, page_id) if mod else None
        if page is None or page.get("kind") != "chart" or not seriesdata.SERIES.match(key):
            return JSONResponse({"error": "not_found"}, status_code=404)
        one = next((s for s in page["series"] if s["key"] == key), None)
        drives = seriesdata.drives(conn, vid, key)
    if not drives and page.get("history_route"):
        drives = display.timed(vid, page["history_route"], key)
        drives = [{**d, "points": d["points"][:: max(1, len(d["points"]) // 1500)]} for d in drives]
    lang = config.language()
    own = ((one or {}).get("l10n") or {}).get(lang) or {}
    return JSONResponse(
        {
            "key": key,
            "label": own.get("label") or (one or {}).get("label") or key,
            "unit": own.get("unit") or (one or {}).get("unit", ""),
            "drives": drives,
        },
        headers={"Cache-Control": "no-store"},
    )


@app.get("/v/{vid}/pages/{addon_id}/{page_id}")
def module_page(request: Request, vid: int, addon_id: str, page_id: str):
    return _show(request, vid, addon_id, page_id)


async def _save(request: Request, vid: int, addon_id: str, page_id: str, row_id: int | None):
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        mod = pagemods.module(conn, vid, addon_id)
        page = pagemods.page_of(mod, page_id) if mod else None
        if mod is None or page is None:
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        if page.get("kind") == "table":  # read only: the plugin writes the entries
            return go(request, f"/v/{vid}/pages/{addon_id}/{page_id}")
        old = None
        if row_id is not None:
            old = pagemods.get(conn, vid, addon_id, row_id)
            if old is None or old["page"] != page_id:
                return go(request, f"/v/{vid}/pages/{addon_id}/{page_id}")
        try:
            if old and form.get("same_as_old"):  # "new = old": a compared field goes back to its original value
                for f in page["fields"]:
                    if f.get("compare"):
                        form[f["key"]] = old["data"].get(f["compare"], "")
            data = pagemods.parse(page, form, old["data"] if old else None, keep_once=False)  # a person may change the original too
            if old:
                pagemods.update(conn, row_id, data)
            else:
                pagemods.add(conn, vid, addon_id, page, data)
        except pagemods.PageError as exc:
            error = exc.args
        else:
            error = None
    if error:
        return _show(request, vid, addon_id, page_id, form=form, error=error, edit_id=row_id, status=400)
    events.changed()
    return go(request, f"/v/{vid}/pages/{addon_id}/{page_id}", "saved")


@app.post("/v/{vid}/pages/{addon_id}/{page_id}/limits")
async def display_limits(request: Request, vid: int, addon_id: str, page_id: str):
    """(Before the route of one entry.) The window *Adjust limits* of a ``display`` page: the person's own empty / full / yellow / red for this car."""
    from . import display

    form = await form_dict(request)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        mod = pagemods.module(conn, vid, addon_id)
        page = pagemods.page_of(mod, page_id) if mod else None
        if page is None or page.get("kind") != "display":
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        error = display.save_limits(conn, vid, addon_id, page, form, display.layout(conn, vid, page, addon_id)[0])
    if error:
        return go(request, f"/v/{vid}/pages/{addon_id}/{page_id}", error)
    events.changed()
    return go(request, f"/v/{vid}/pages/{addon_id}/{page_id}", "saved")


@app.post("/v/{vid}/pages/{addon_id}/{page_id}/order")
async def module_order(request: Request, vid: int, addon_id: str, page_id: str):
    """(Before the route of one entry, which would take "order" for an id.) The entries of a sortable page in the order the person dragged them into (``order=<id>,<id>,...``)."""
    form = await form_dict(request)
    ids = [int(x) for x in str(form.get("order") or "").split(",") if x.strip().isdigit()][:2000]
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if pagemods.module(conn, vid, addon_id):
            pagemods.reorder(conn, vid, addon_id, page_id, ids)
    events.changed()
    return JSONResponse({"ok": True})


@app.post("/v/{vid}/pages/{addon_id}/{page_id}")
async def module_add(request: Request, vid: int, addon_id: str, page_id: str):
    return await _save(request, vid, addon_id, page_id, None)


@app.post("/v/{vid}/pages/{addon_id}/{page_id}/{row_id}")
async def module_edit(request: Request, vid: int, addon_id: str, page_id: str, row_id: int):
    return await _save(request, vid, addon_id, page_id, row_id)


@app.post("/v/{vid}/pages/{addon_id}/{page_id}/{row_id}/delete")
def module_delete(request: Request, vid: int, addon_id: str, page_id: str, row_id: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if pagemods.module(conn, vid, addon_id) and (row := pagemods.get(conn, vid, addon_id, row_id)) and row["page"] == page_id:
            pagemods.delete(conn, row_id)
    events.changed()
    return go(request, f"/v/{vid}/pages/{addon_id}/{page_id}", "deleted")


@app.post("/v/{vid}/reminders/{addon_id}/{rule_id}/done")
async def reminder_done(request: Request, vid: int, addon_id: str, rule_id: str):
    from . import reminders

    form = await form_dict(request)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        reminders.done(conn, vid, addon_id, rule_id)
    events.changed()
    return go(request, f"/v/{vehicle['slug']}/fuel" if form.get("back") == "fuel" else f"/v/{vehicle['slug']}", "saved")


@app.post("/v/{vid}/reminders/{addon_id}/{rule_id}/plan")
async def reminder_plan(request: Request, vid: int, addon_id: str, rule_id: str):
    """Make or correct a plan. ``save`` = the plan the person made (``stops`` as ``0,1,0,2``, the things to add ``cn1``... ``ca1``... ``cu1``..., ``on``,
    ``range``; with ``part`` = ``adds`` / ``stops`` / ``rem`` only that window); ``answer`` = ``yes`` / ``no`` to *was it added?*; ``step`` = the step for the next refuel; ``advance`` = one refuel on; ``mark`` + ``filled`` =
    an entry of the history. ``back`` = where to go afterwards: the page of the plan (the default), ``home`` or ``fuel``."""
    from . import reminders

    form = await form_dict(request)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        if form.get("save"):
            part = form.get("part", "")  # one window of the page saved by itself ("adds", "stops", "rem"), or all of them (no part)
            reminders.plan_save(
                conn,
                vid,
                addon_id,
                rule_id,
                stops=form.get("stops", "") if part in ("", "stops", "adds") else None,
                choices=[{"name": form.get(f"cn{n}"), "amount": form.get(f"ca{n}"), "unit": form.get(f"cu{n}")} for n in range(1, 5)]
                if part in ("", "adds")
                else None,
                # (whether the car reminds, and from when, is a setting of the car: administrators)
                on=(form.get("on") == "1") if part in ("", "rem") and not rights.limited(request) else None,
                range_km=form.get("range") if part in ("", "rem") and not rights.limited(request) else None,
            )
        elif form.get("answer") in ("yes", "no"):
            reminders.plan_answer(conn, vid, addon_id, rule_id, form["answer"] == "yes")
        elif form.get("advance"):
            reminders.plan_set(conn, vid, addon_id, rule_id, advance=True)
        elif form.get("step", "").isdigit():
            reminders.plan_set(conn, vid, addon_id, rule_id, step=int(form["step"]))
        elif form.get("mark", "").isdigit():
            reminders.plan_filled(conn, vid, addon_id, rule_id, int(form["mark"]), form.get("filled") == "1")
        slug = vehicle["slug"]
    back = {"home": f"/v/{slug}", "fuel": f"/v/{slug}/fuel"}.get(form.get("back", ""), f"/v/{slug}/pages/{addon_id}")
    events.changed()
    return go(request, back, "saved")


@app.get("/frame-theme.css")
def frame_theme(theme: str = "default"):
    """The design as CSS variables for a page a package shows inside the app (only for signed-in people, like every page)."""
    return Response(frametheme.tokens(theme), media_type="text/css", headers={"Cache-Control": "no-cache"})


@app.get("/frame-head.css")
def frame_head(theme: str = "default"):
    """The style sheet of the head Car Assistant puts above a page of a package."""
    return Response(framehead.css(theme), media_type="text/css", headers={"Cache-Control": "no-cache"})


@app.get("/frame-kit.css")
def frame_kit(theme: str = "default"):
    """The design variables plus the kit (cards, buttons, fields, chips) a package page can link to look like the app."""
    kit = (frametheme.STATIC / "frame-kit.css").read_text(encoding="utf-8")
    return Response(frametheme.tokens(theme) + kit, media_type="text/css", headers={"Cache-Control": "no-cache"})
