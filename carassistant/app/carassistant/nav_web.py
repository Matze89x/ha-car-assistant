"""Pages of the main navigation: "More" (grouped menu), "Security" and the navigation settings."""

from __future__ import annotations

import sqlite3
import time

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

from . import (
    accounts,
    addons,
    appicon,
    auth_web,
    cleanup,
    config,
    db,
    diag,
    diagsession,
    energy,
    events,
    i18n,
    icons,
    messages,
    modules,
    navigation,
    pkginstall,
    pluginsvc,
    regional,
    rights,
    scanlog,
    scans,
    slugs,
    sources,
    status,
    summary,
    units,
)
from .connectors_web import _may_manage
from .mqtt_ha import publisher
from .web import app, fnum, form_dict, go, remove_vehicle, render, vehicle_or_404

# tint of the icon chip per entry
CHIP = {
    "edit": "c1",
    "manual": "c6",
    "files": "c6",
    "papers": "c6",  # the Documents group (the manual and the papers)
    "tires": "c2",
    "counters": "c3",
    "appointments": "c6",
    "service": "c4",
    "tasks": "c3",
    "parts": "c2",
    "mods": "c3",
    "trips": "c1",
    "fuel": "c6",
    "report": "c7",
    "security": "c2",
    "stations": "c1",
    "map": "c7",
    "integrations": "c4",
    "vehicles": "c2",
    "account": "c5",
    "settings": "c5",
    "about": "c7",
}
TABLE = {
    "service": "service",
    "tasks": "tasks",
    "tires": "tires",
    "mods": "mods",
    "parts": "parts",
    "counters": "counters",
    "trips": "trips",
    "fuel": "fuel",
}


def _hint(conn: sqlite3.Connection, vid: int, key: str, t) -> str:
    if key == "appointments":
        row = conn.execute(
            "SELECT due_date FROM appointments WHERE vehicle_id = ? AND done = 0 ORDER BY due_date LIMIT 1", (vid,)
        ).fetchone()
        return row["due_date"][:7] if row else ""
    if key in TABLE:
        n = conn.execute(f"SELECT COUNT(*) AS n FROM {TABLE[key]} WHERE vehicle_id = ?", (vid,)).fetchone()["n"]
        return t("more.entries", n=n) if n else ""
    return ""


TAB_TITLE = {"report": "report.tab_overview", "fixed": "tab.fixed"}  # the other pages are called tab.<key>


def section_tabs(conn: sqlite3.Connection, vid: int | None, current: str | None, t) -> list[dict] | None:
    """The tabs of the bundle that the page ``current`` belongs to (modules.BUNDLES): one for each of its pages that is switched on, with its symbol.
    None for a page that is in no bundle, or whose bundle has only this one page on."""
    name = modules.BUNDLE_OF.get(current or "")
    if vid is None or name is None:
        return None
    pages = modules.bundle_pages(conn, vid, name)
    if len(pages) < 2:
        return None
    base = f"/v/{slugs.slug_of(conn, vid) or vid}"
    return [
        {
            "href": f"{base}{page.path}",
            "title": t(TAB_TITLE.get(page.key, f"tab.{page.key}")),
            "icon": page.icon,
            "on": page.key == current,
            **(
                {"fold": True} if i == 0 and len(pages) >= 3 else {}
            ),  # three or more tabs: on a phone only the open one shows its name (two always fit)
        }
        for i, page in enumerate(pages)
    ]


def bundle_head(current: str | None, t) -> dict | None:
    """The head of a page that belongs to a bundle (``modules.BUNDLES``): the name of the WHOLE group and its symbol - the same on every one of its pages
    (Workshop above Maintenance, Service book, Parts and Modifications), so switching between the tabs changes the tab and not the title. None for any other page."""
    name = modules.BUNDLE_OF.get(current or "")
    if name is None:
        return None
    return {"title": t(modules.BUNDLE_TITLE[name]), "icon": modules.BUNDLE_ICON[name]}


def more_groups(conn: sqlite3.Connection, vid: int | None, t, points: list[set[str]] | None = None) -> list[dict]:
    """The groups of the list of More. A row says ``alert`` when an open point (``navigation.open_points``) sits behind one of its pages - the same dot the
    bar puts on More, now on the row it belongs to (the person sees WHERE the thing is). ``points`` are the open points when they were looked up already."""
    off = modules.disabled(conn, vid)
    flagged = set().union(*(navigation.open_points(conn, vid) if points is None else points)) if vid else set()
    base = f"/v/{slugs.slug_of(conn, vid) or vid}" if vid else ""
    groups: list[dict] = []
    if vid:  # everything in this group belongs to the CURRENT vehicle only; the bar's pages are not repeated here
        # the order of the editor (Integrations -> Management) decides: the first four are the bar, the rest follows here in the same order
        rest = [key for key, _icon in navigation.order(conn, vid)[navigation.MAX_SLOTS :]]
        from . import pagemods

        mods = {
            navigation.X + m["addon_id"]: m
            for m in (pagemods.localize(m, config.language()) for m in pagemods.active_modules(conn, vid))
            if m["kind"] == "integration"  # a plugin never gets a link in More
        }
        in_bar = {key for key, _ic in navigation.slots(conn, vid)}
        items = []
        shown_bundles: set[str] = set()
        # fixed pages AND the pages of running integrations in ONE list, in the order of the editor
        for key in [*rest, *(k for k in mods if k not in rest and k not in in_bar)]:
            if key in mods:
                mod = mods[key]
                items.append(
                    {
                        "href": f"{base}/pages/{mod['addon_id']}",
                        "paths": [f"{base}/pages/{mod['addon_id']}"],
                        "icon": mod["icon"],
                        "chip": CHIP["integrations"],
                        "title": mod["name"],
                        "hint": "",
                    }
                )
                continue
            if key not in modules.BY_KEY or (key != "edit" and key in off):
                continue
            bundle = modules.BUNDLE_OF.get(key)
            pages = modules.bundle_pages(conn, vid, bundle) if bundle else []
            if (
                len(pages) >= 2
            ):  # pages that belong together are ONE link: the bar item when one of them is in the bar (its tabs lead to the others) - else one entry here
                if bundle in shown_bundles:
                    continue
                shown_bundles.add(bundle)
                if any(p.key in in_bar for p in pages):
                    continue
                lead = pages[0]
                items.append(
                    {
                        "href": base + lead.path,
                        "paths": [base + p.path for p in pages],
                        "icon": modules.BUNDLE_ICON[bundle],
                        "chip": CHIP.get(lead.module, "c1"),
                        "title": t(modules.BUNDLE_TITLE[bundle]),
                        "hint": "",
                        "alert": any(p.key in flagged for p in pages),  # one entry for the whole group: a point on any of its pages
                    }
                )
                continue
            items.append(
                {
                    "href": base + modules.BY_KEY[key].path,
                    "paths": [base + modules.BY_KEY[key].path],
                    "icon": icons.MODULE_ICON.get(key, icons.DEFAULT_ICON),
                    "chip": CHIP.get(key, "c1"),
                    "title": t(f"mod.{key}.name"),
                    "hint": _hint(conn, vid, key, t) if key in TABLE or key == "appointments" else "",
                    "alert": key in flagged,
                }
            )
        limited = rights.limited_now()  # (the log and the extensions of a car are for administrators)
        items.append(  # what the plugins write and send: the debug switch and the log of this car (before the extensions)
            {
                "href": f"{base}/log",
                "paths": [f"{base}/log", f"{base}/debug"],
                "icon": "list",
                "chip": "c7",
                "title": t("dbg.title"),
                "hint": "",
            }
        )
        for key, ic, title in (
            ("integrations", "puzzle", "addon.integrations"),
            ("plugins", "plug", "addon.plugins"),
        ):  # the extensions of THIS vehicle (and where to see what they do: logs, traffic)
            items.append(
                {
                    "href": f"{base}/{key}",
                    "paths": [f"{base}/{key}", f"{base}/{key}/add", f"{base}/{key}/sources"],
                    "icon": ic,
                    "chip": CHIP["integrations"],
                    "title": t(title),
                    "hint": "",
                }
            )
        if limited:
            items = [i for i in items if i["href"] not in (f"{base}/log", f"{base}/integrations", f"{base}/plugins")]
        row = conn.execute("SELECT name, plate FROM vehicles WHERE id = ?", (vid,)).fetchone()
        count = len(rights.only_visible(conn, conn.execute("SELECT id FROM vehicles WHERE archived = 0").fetchall()))
        groups.append(
            {
                "title": t("more.g_current"),
                "items": items,
                "current": {
                    "name": row["name"],
                    "plate": row["plate"],
                    "can_switch": count > 1,
                    "href": base + modules.BY_KEY["edit"].path,  # the first entry of the car IS its passport: one fixed two-line card
                    "title": t("mod.edit.name"),
                    "icon": icons.MODULE_ICON.get("edit", icons.DEFAULT_ICON),
                    "chip": CHIP["edit"],
                    "icon_url": f"{base}/icon/128.png?v={appicon.revision(vid)}",
                    "icon_up": f"{base}/icon",
                    "icon_custom": appicon.has_custom(vid),
                    "back": f"{base}/more",
                    "sel": True,
                },
            }
        )
    groups.append(  # what belongs to the server (and the login): no connection to one vehicle
        {
            "title": t("more.g_general"),
            "items": [
                {
                    "href": "/settings/user"
                    if rights.limited_now()
                    else "/settings/car",  # (the car's and the app's are for administrators)
                    "paths": ["/settings", *(f"/settings/{k}" for k in ("car", "user", "design", "region", "system")), "/account"],
                    "icon": "settings",
                    "chip": CHIP["settings"],
                    "title": t("nav.settings"),
                    "hint": "",
                },
                {"href": "/vehicles", "icon": "garage", "chip": CHIP["vehicles"], "title": t("nav.vehicles"), "hint": ""},
                {"href": "/about", "icon": "info", "chip": CHIP["about"], "title": t("about.title"), "hint": ""},
            ],
        }
    )
    return groups


def marked_path(groups: list[dict], path: str, back: str | None) -> str:
    """The place of the side list that stays marked while ``path`` is open: the page itself; else the nearest place above it (``/settings/diagnosis`` ->
    ``/settings``, ``/vehicles/new`` -> ``/vehicles``); else where its Back leads (a page that hangs under another one, like the debug page of a car under
    Plugins). A page that is none of these keeps its own path - nothing is marked then."""
    shown: set[str] = set()
    for group in groups:
        if group.get("current"):
            shown.add(group["current"]["href"])
        for item in group["items"]:
            if "href" in item:
                shown.update(item.get("paths", [item["href"].split("#")[0]]))
    path = path.rstrip("/") or path
    if path in shown:
        return path
    parts = path.split("/")
    while len(parts) > 2:
        parts.pop()
        if "/".join(parts) in shown:
            return "/".join(parts)
    return back if back in shown else path


def _current_vid(conn: sqlite3.Connection) -> int | None:
    cars = rights.only_visible(conn, conn.execute("SELECT id FROM vehicles WHERE archived = 0 ORDER BY name COLLATE NOCASE").fetchall())
    return cars[0]["id"] if cars else None


@app.get("/more")
def more_global(request: Request):
    with db.tx() as conn:
        vid = _current_vid(conn)
        return _more(request, conn, vid)


@app.get("/v/{vid}/more")
def more_vehicle(request: Request, vid: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        return _more(request, conn, vid)


def _more(request: Request, conn: sqlite3.Connection, vid: int | None):
    t = i18n.translator(config.language())
    return render(request, "more.html", groups=more_groups(conn, vid, t), nav_vid=vid, tab=None, v=None, nav="more")


@app.post("/v/{vid}/security/codes")
async def security_codes(request: Request, vid: int):
    """Fault codes put aside: ``done`` / ``undo`` (this occurrence), ``hide`` / ``show`` (for good). Only in the app: the fault memory of the car is not touched."""
    from .web import form_dict, go

    form = await form_dict(request)
    if not (_may_manage(request) or rights.limited(request)):  # (a person told apart: rights.require asked for Security = edit already)
        raise HTTPException(403)
    unit, code, action = form.get("unit", ""), form.get("code", ""), form.get("action", "")
    scan = form.get("scan", "")
    chosen = int(scan) if scan.isdigit() else None
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if action == "delete" and form.get("what") in ("done", "gone", "cleared", "stored", "hidden"):
            entry = form.get("entry", "")
            scans.delete_entry(conn, vid, form["what"], unit, code, int(entry) if entry.isdigit() else 0, form.get("ts", ""))
        elif action == "show":
            scans.unhide(conn, vid, unit, code)
        elif action == "undo" and form.get("entry", "").isdigit():
            scans.undo_done(conn, vid, int(form["entry"]))
        elif not {"done": scans.mark_done, "hide": lambda c, v, u, k, _s: scans.hide(c, v, u, k)}.get(action, lambda *_: False)(
            conn, vid, unit, code, chosen
        ):
            raise HTTPException(404)
    events.changed()
    return go(request, f"/v/{vid}/security?tab=diagnosis" + (f"&scan={chosen}" if form.get("earlier") and chosen else ""))


@app.post("/v/{vid}/security/discard")
async def security_discard(request: Request, vid: int):
    """*Discard*: the person throws away the request (a clearing, a diagnosis) the Diagnosis tab still waits for or doubts. Only in the app: nothing is sent to the car."""
    from .web import form_dict, go

    await form_dict(request)
    if not _may_manage(request):
        raise HTTPException(403)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        scans.discard(conn, vid)
    events.changed()
    return go(request, f"/v/{vid}/security?tab=diagnosis")


def _live_mark(conn: sqlite3.Connection, vid: int) -> str:
    from .web import live_fingerprint

    return live_fingerprint(conn, vid)


@app.get("/v/{vid}/security/diag")
def security_diag(request: Request, vid: int):
    """The mark the Diagnosis tab asks for every second or two while a live connection is open (livepoll.js): it changes with every line and with the data of the car."""
    from .web import live_fingerprint

    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        mark = f"{diagsession.revision(vid)}.{live_fingerprint(conn, vid)}"
    return JSONResponse({"v": mark}, headers={"Cache-Control": "no-store"})


@app.get("/v/{vid}/security")
def security_page(request: Request, vid: int, scan: int | None = None, tab: str | None = None):
    if tab == "diagnosis":
        with db.tx() as conn:
            vehicle = vehicle_or_404(conn, vid)
            own = navigation.has_plug_page(conn, vid)
        if own:  # the car has a live connection to the plug: its diagnosis is a page of its own
            from .web import go

            return go(request, f"/v/{vehicle['slug']}/diagnosis" + (f"?scan={scan}" if scan else ""))
    return _security(request, vid, scan, tab)


@app.get("/v/{vid}/diagnosis")
def diagnosis_page(request: Request, vid: int, scan: int | None = None):
    return _security(request, vid, scan, "diagnosis", own_page=True)


def _security(request: Request, vid: int, scan: int | None, tab: str | None, own_page: bool = False):
    from .web import fnum, vehicle_ctx

    t = i18n.translator(config.language())
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        # the mark is taken BEFORE anything is read: what comes in while the page is drawn then redraws it once more, instead of being missed
        mark = f"{diagsession.revision(vid)}.{_live_mark(conn, vid)}" if own_page else ""
        conn.commit()
        s = summary.vehicle_summary(conn, vehicle)
        live = status.rows(conn, vid)
        view = status.security_view(live, t)
        car_msgs, car_stored = messages.annotate(conn, vid, status.car_messages(live, t), t, live)
        scan_view = scans.view(
            conn, vid, scan
        )  # the newest diagnostic scan a plugin delivered (or the one the person chose), set against the one before
        if scan_view:
            scans.words(scan_view, t, units.of(vehicle), fnum, config.language())
        installed = addons.list_for(conn, vid) if _may_manage(request) else []  # once for all the buttons below (they only read it)
        clear = (
            addons.command_button(conn, vid, "clear_faults", installed=installed) if _may_manage(request) else None
        )  # a plugin that can clear the fault memory of a unit
        scan_btn = (
            (addons.command_button(conn, vid, "scan", "full", installed) or addons.command_button(conn, vid, "scan", installed=installed))
            if _may_manage(request)
            else None
        )  # a plugin that can read the control units: the big button *Start diagnosis* (tab Diagnosis)
        quick_btn = (
            addons.command_button(conn, vid, "scan", "quick", installed) if scan_btn and _may_manage(request) else None
        )  # the same plugin may offer a quick search (the gateway only) next to the full one
        unit_btn = (
            addons.command_button(conn, vid, "scan_unit", installed=installed) if _may_manage(request) else None
        )  # ...and a button on every control unit that reads this one again
        link_btns = (
            {c: addons.command_button(conn, vid, c, installed=installed) for c in (*addons.SESSION, "scan")} if _may_manage(request) else {}
        )  # a plugin that keeps a live connection to the plug (diagsession.py): its tile leads the tab
        connect_btn = link_btns.get("connect")
        if connect_btn:  # everything of the live connection comes from the plugin that connects, never from another one
            mine = [a for a in installed if a["id"] == connect_btn["addon"]]
            link_btns = {c: addons.command_button(conn, vid, c, installed=mine) for c in addons.SESSION}
            link_btns["scan"] = addons.command_button(conn, vid, "scan", "full", mine) or addons.command_button(
                conn, vid, "scan", installed=mine
            )
        if connect_btn:  # the quick search (the gateway only), where the plugin offers it next to the full one
            quick = addons.command_button(conn, vid, "scan", "quick", mine)
            link_btns["quick"] = quick if quick != link_btns["scan"] else None
        link_btns = {
            c: b and {**b, "cmd": c} for c, b in link_btns.items()
        }  # (the script finds a button by what it does: a plugin names its ids freely)
        sess = diagsession.get(vid) if connect_btn else None
        if sess and sess["can"] is not None and sess["state"] == "connected":  # the plugin said what this car can do
            can = sess["can"]
            quick_ids = {b["id"] for a in mine for b in a["m"].get("buttons", []) if b.get("mode") == "quick"}

            def ability(c, b):  # (a plugin with only a quick search: the one read button is the quick one)
                return "quick" if c == "scan" and b and b["button"] in quick_ids else c

            link_btns = {c: b if ability(c, b) not in diagsession.CAN or ability(c, b) in can else None for c, b in link_btns.items()}
            unit_btn = unit_btn if "scan_unit" in can else None
            clear = clear if "clear_faults" in can else None
        linked_ok, clear_all, diag_poll = True, None, None
        if connect_btn:
            linked_ok = bool(sess and sess["state"] == "connected" and not sess["busy"])
            if opened := diagsession.ended(vid):  # once: the request that belonged to the connection ends with it
                note = scans.unanswered(conn, vid)
                if note is not None and note["when"] >= opened:
                    scans.discard(conn, vid)
            if sess and sess["state"] in diagsession.LIVE:
                diag_poll = f"/v/{vehicle['slug']}/security/diag"
        ign = status.ignition(live)  # True / False / None (unknown)
        need, ign_hint = [], False  # what the plugin says stands in the way of *Connect*; the car's own "ignition off", while it is fresh
        if connect_btn:
            plug = next(a["addon_id"] for a in installed if a["id"] == connect_btn["addon"])
            need = diagsession.unmet(vid, plug)
            told = (diagsession.ready(vid, plug) or {}).get("ignition") in ("on", "off")
            ign_hint = not told and status.ignition_off_now(live)
        diag_stage = scans.stage(conn, vid) if scan_btn else None
        conn.commit()  # an unanswered request was ended just now: give the database back before the page is drawn over a second connection
        diag_phase = scans.tab_phase(
            conn, vid, scan_view, scan, bool(scan_btn), diag_stage
        )  # the tab waits for the diagnosis the person begins (scans.phase): until then it shows no fault codes as the state of the car now
        diag_asked = scans.asked(conn, vid)
        said = scans.progress(conn, vid) if diag_phase in ("waiting", "silent") else None
        diag_live = (
            scans.live(said, t, config.language()) if diag_phase in ("waiting", "silent") else None
        )  # what the plugin says while the tab waits: the clock, the control units that appear, why a diagnosis ended
        req_ctx = scanlog.request_context(conn, vid, diag_asked["rid"]) if diag_asked and diag_phase in ("waiting", "silent") else {}
        diag_words = (
            scans.stage_words(
                diag_stage or scans.stage(conn, vid),
                said,
                t,
                regional.fdatetime(diag_asked["ts"]),
                req_ctx,
                scanlog.kind_of(conn, vid, diag_asked["rid"]),
            )
            if diag_asked and diag_phase in ("waiting", "silent")
            else None
        )  # the staged words of the tile: sent / taken up / reading / stalled / never picked up - with the reason
        diag_partial = (
            scans.partial_units(said) if diag_phase == "silent" else None
        )  # what was read before the plugin stopped (shown as incomplete)
        diag_driving = bool(scan_btn) and scanlog.context(conn, vid).get(
            "driving", False
        )  # the car is driving: a full search is best done standing
        car_reports = bool(live)  # the car sends something: then "no messages" is what it says (a car without a live source says nothing)
        has_car = bool(view and (view.get("headline") or view.get("lock"))) or bool(car_msgs) or bool(car_stored) or car_reports
        if connect_btn and linked_ok and diag_phase == "done":
            got = scans.read(conn, vid, 1)
            faulty = [u for u in (got[0]["units"] if got else ()) if u["codes"] and not u.get("kept")]
            if faulty:
                clear_all = {"scan": got[0]["id"], "n": sum(len(u["codes"]) for u in faulty)}
        chosen, tabs = _security_tabs(vehicle["slug"], tab, scan, has_car, bool(scan_view or scan_btn), t)
        own = own_page or navigation.has_plug_page(conn, vid)
        if own_page:
            chosen = "diagnosis"
        if own and tabs:  # the tab stays under Security and leads to the page of its own
            tabs = [
                {**x, "href": x["href"].split("?")[0].removesuffix("/security") + "/diagnosis"} if "tab=diagnosis" in x["href"] else x
                for x in tabs
            ]
        return render(
            request,
            "plug_diagnosis.html" if own_page else "security.html",
            **vehicle_ctx(conn, vehicle, "security"),
            diag_need=need,
            diag_ign_hint=ign_hint,
            diag_page=own_page,
            diag_mark=mark,
            s=s,
            view=view,
            scan_view=scan_view,
            clear=clear,
            may_hide=_may_manage(request) or (rights.limited(request) and rights.allows(conn, request, vid, "security", "edit")),
            may_discard=_may_manage(request),
            car_msgs=car_msgs,
            car_stored=car_stored,
            car_reports=car_reports,
            scan_btn=scan_btn,
            connect_btn=connect_btn,
            link_btns=link_btns,
            sess=sess,
            linked_ok=linked_ok,
            clear_all=clear_all,
            diag_poll=diag_poll,
            quick_btn=quick_btn if quick_btn != scan_btn else None,
            unit_btn=unit_btn,
            ign=ign,
            alarm=status.alarm_state(live),
            alarm_since=status.alarm_since(live, t),
            alarm_age=status.alarm_age(live, t),
            hb=status.parking_brake(live),
            diag_phase=diag_phase,
            diag_asked=diag_asked["ts"] if diag_asked else "",
            diag_kind=diag_asked["kind"] if diag_asked else "",
            diag_why=(scans.withdrawn(conn, vid) or {}).get("reason", "") if diag_asked else "",
            diag_live=diag_live,
            diag_words=diag_words,
            diag_partial=diag_partial,
            diag_driving=diag_driving,
            sec_tab=chosen,  # (``tab`` is the page of the navigation)
            section_tabs=tabs,
        )


SECURITY_TABS = (
    ("overview", "sec.tab_overview", "car-info"),
    ("diagnosis", "scan.tab", "car-wrench"),
)


def _security_tabs(slug: str, tab: str | None, scan: int | None, has_car: bool, has_scan: bool, t) -> tuple[str, list[dict] | None]:
    """The tabs of the Security page - Overview (what the car itself reports, and the tile of the diagnostic scan) and Diagnosis (the scan of its control
    units) - and the one that is open. A car that has only one of the two sources has nothing to sort: no tabs, the page shows what there is (``all``). A
    chosen scan (``?scan=``) is on the Diagnosis tab; an unknown tab (an old link to ``?tab=security`` too) is the Overview."""
    if not (has_car and has_scan):
        return "all", None
    keys = [k for k, _title, _icon in SECURITY_TABS]
    chosen = tab if tab in keys else ("diagnosis" if scan else "overview")
    base = f"/v/{slug}/security"
    return chosen, [
        {"key": k, "href": base if k == "overview" else f"{base}?tab={k}", "title": t(title), "on": k == chosen, "icon": icon, "fold": True}
        for k, title, icon in SECURITY_TABS
    ]


# ------------------------------------------------------------------ account & login (its own page, not part of the settings)


@app.get("/account")
def account_page(request: Request):
    return RedirectResponse(f"{request.state.base}/settings/user", status_code=303)


@app.get("/about")
def about_page(request: Request):
    from . import about, traffic_view

    with db.tx() as conn:
        info = about.collect(conn)
        data = traffic_view.box(conn, fnum, i18n.translator(config.language()), units.of())
    return render(request, "about.html", tab=None, v=None, about=info, data=data)


# ------------------------------------------------------------------ first start: language


def _first_vehicle(conn: sqlite3.Connection):
    return conn.execute("SELECT * FROM vehicles WHERE archived = 0 ORDER BY id LIMIT 1").fetchone()


def _guide_modules() -> list:
    """The functions the guide offers, in the order everything follows (``modules.DEFAULT_ORDER``): the km counters follow the Trips and the station search is a part
    of Fuel - neither is a row of its own."""
    return modules.ordered([m for m in modules.MODULES if m.scope == "vehicle" and not m.core and m.key not in ("counters", "stations")])


def _function_rows(conn: sqlite3.Connection, vehicle_id: int) -> list[dict]:
    """The rows of the page *What do you want to use?* with their switches as the car has them (everything is on until somebody switches it off)."""
    off = modules.vehicle_off(conn, vehicle_id)
    rows = []
    for entry in modules.chooser(_guide_modules()):  # the Workshop is ONE row with ONE switch (all or nothing)
        on = entry["m"].key not in off if entry["group"] is None else modules.group_is_on(off, entry["group"])
        rows.append({**entry, "on": on})
    return rows


def _apply_functions(conn: sqlite3.Connection, vehicle_id: int, keep: set[str], groups: set[str]) -> None:
    """What the page turned on or off (only what it showed: the km counters follow the Trips, the station search stays as it is)."""
    for m in _guide_modules():
        if m.key not in modules.GROUP_OF:
            modules.set_vehicle_enabled(conn, vehicle_id, m.key, m.key in keep)
    for name in modules.GROUP_SWITCH:  # a group is on or off as a whole
        modules.set_group_vehicle_enabled(conn, vehicle_id, name, name in groups)


@app.get("/setup/functions")
def setup_functions_page(request: Request):
    """Step 4 of the first-start guide: which functions does the first car need? Everything is on; switch off what is not needed. At the very bottom the
    extras: everything the sources offer (read when the step opens), all off until you want them."""
    pending = False
    with db.tx() as conn:
        vehicle = _first_vehicle(conn)
        if vehicle is None:
            return RedirectResponse(f"{request.state.base}/vehicles/new", status_code=303)
        pending = _guide_pending(conn)
    return _functions_page(request, vehicle, per_car=False, extras_on=pending)


@app.get("/v/{vid}/setup")
def car_setup_page(request: Request, vid: int):
    """The same step for every further car, right after it was created (what the guide asks for the first one): which functions does it need and which
    extras. There is no way round it - it ends with *Continue*; every choice can be made again under More -> Integrations. The extras are packages:
    only who may manage them (the administrator) sees and adds them, as everywhere else."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        fresh = _fresh_car(conn, vehicle["id"])
    return _functions_page(request, vehicle, per_car=True, extras_on=_may_manage(request), can_cancel=fresh)


def _functions_page(request: Request, vehicle: sqlite3.Row, per_car: bool, extras_on: bool, can_cancel: bool = False):
    """The page *What do you want to use?* (the first car in the guide, every further car after it was created). Its extras are what the sources
    offer THIS moment: they are asked when the page opens; offline, the list that was known before stays and a notice says so."""
    note = _read_sources() if extras_on else None
    with db.tx() as conn:
        rows = _function_rows(conn, vehicle["id"])
        extras = _guide_extras(conn, vehicle["id"]) if extras_on else []
    return render(
        request,
        "setup_functions.html",
        rows=rows,
        extras=extras,
        extras_on=extras_on,
        extras_note=note,
        chips=CHIP,
        vehicle=vehicle,
        per_car=per_car,
        can_cancel=can_cancel,
        tab=None,
        v=None,
    )


FRESH_SECONDS = 2 * 3600  # a car that was made a moment ago is still "in its first step": only then its Cancel takes it away again


def _fresh_car(conn: sqlite3.Connection, vehicle_id: int) -> bool:
    """Was this car made by the form a moment ago and has it not been through its step yet? (``setup.new.<id>`` holds the time it was made.)"""
    raw = db.get_setting(conn, f"setup.new.{vehicle_id}", "") or ""
    return raw.isdigit() and 0 <= time.time() - int(raw) <= FRESH_SECONDS


@app.post("/v/{vid}/setup/cancel")
async def car_setup_cancel(request: Request, vid: int):
    """*Cancel* of the step: the car that was just made is taken away again, with everything of it - as if it had never been made. A car that is not
    in its first step (an older one, or one that went through the step) is never touched: the answer is just its own page."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        fresh = _fresh_car(conn, vehicle["id"])
    if not fresh:
        return go(request, f"/v/{vid}")
    await run_in_threadpool(remove_vehicle, vid)
    events.changed()
    return go(request, "/vehicles")


@app.post("/v/{vid}/setup")
async def car_setup_submit(request: Request, vid: int):
    form = await request.form()
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        _apply_functions(conn, vehicle["id"], set(form.getlist("on")), set(form.getlist("group")))
        conn.execute("DELETE FROM settings WHERE key = ?", (f"setup.new.{vehicle['id']}",))  # the step is passed: the car stays
    events.changed()
    chosen = [str(v) for v in form.getlist("pkg")]
    if chosen and not _may_manage(request):  # packages are the administrator's: the rest of the step is kept, nothing is added
        return go(request, f"/v/{vid}", "acct.need_admin")
    failed = await run_in_threadpool(_install_guide_extras, vehicle["id"], chosen)  # (it may ask the internet)
    events.changed()
    return go(request, f"/v/{vid}", failed or "saved")


@app.post("/setup/functions")
async def setup_functions_submit(request: Request):
    form = await request.form()
    keep = set(form.getlist("on"))
    groups = set(form.getlist("group"))  # the groups with ONE switch (the Workshop)
    chosen = [str(v) for v in form.getlist("pkg")]
    with db.tx() as conn:
        vehicle = _first_vehicle(conn)
        if vehicle is None:
            return go(request, "/vehicles/new")
        _apply_functions(conn, vehicle["id"], keep, groups)
        pending = _guide_pending(conn)
    events.changed()
    if not pending:
        return go(request, "/")
    failed = await run_in_threadpool(
        _install_guide_extras, vehicle["id"], chosen
    )  # (it may ask the internet: not on the thread of the other requests)
    events.changed()
    return go(request, "/setup/access", failed or None)  # then the last step: who may open Car Assistant


# The extras the guide offers at the bottom of the functions: id -> (kind, what it is, for whom, the tint of its symbol, the name in the language of the page - or
# "" for the name the package gives). All of them stay OFF until the person turns them on. Any other package of a source is found under More -> Plugins / Integrations.
GUIDE_EXTRAS = {  # what the guide knows to say about a package of the official source (its own words, who it is for); any other package is shown with what its list says
    "home-assistant": ("plugin", "conn.ha_t", "conn.ha_for", "c2", ""),
    "coding": ("integration", "conn.cod_t", "conn.cod_for", "c3", ""),
    "additive": ("integration", "conn.add_t", "conn.add_for", "c6", "conn.add_n"),
    "emergency": ("integration", "conn.em_t", "conn.em_for", "c1", "conn.em_n"),
    "tuning": ("integration", "conn.tun_t", "conn.tun_for", "c4", ""),
}
FUEL_ONLY = frozenset({"additive"})  # an electric car has no tank: the guide does not offer these to it


def _guide_pending(conn: sqlite3.Connection) -> bool:
    return auth_web.setup_pending(conn) and not accounts.has_users(conn)


def _read_sources() -> str | None:
    """The moment the step opens: every source of the app (the official one and the ones somebody added - sources are for ALL cars) is asked on the internet,
    so the list shows what is offered NOW (a new package, a new version, one for a newer Car Assistant). Without a connection the list that was known before
    stays; the answer is the key of a notice (the first problem), or None."""
    note = None
    with db.tx() as conn:
        for row in conn.execute(
            "SELECT id FROM sources WHERE for_integration = 1 OR for_plugin = 1 ORDER BY is_default DESC, id"
        ).fetchall():
            note = note or sources.refresh(conn, row["id"])
    return note


def _guide_candidates(conn: sqlite3.Connection, vehicle_id: int) -> list:
    """What the sources offer a car: every plugin and integration they list that the car does not have yet, that suits it (no additive for an electric car)
    and that this Car Assistant can run (``min_app``). The same package in two sources is offered once - from the official one when it is there."""
    car = conn.execute("SELECT fuel_type, energy_mode FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
    electric = car is not None and energy.mode(car) == "charge"
    order = {row["id"]: n for n, row in enumerate(conn.execute("SELECT id FROM sources ORDER BY is_default DESC, name COLLATE NOCASE, id"))}
    out, taken = [], set()
    for kind in ("plugin", "integration"):
        for p in sorted(sources.available(conn, kind, vehicle_id), key=lambda r: order.get(r["source_id"], 99)):
            key = (kind, p["pkg_id"])
            if key in taken or p["installed"] or (electric and p["pkg_id"] in FUEL_ONLY) or not sources.app_ok(p["min_app"]):
                continue
            taken.add(key)
            out.append(p)
    return sorted(out, key=lambda r: (r["name"] or "").casefold())


def _guide_extras(conn: sqlite3.Connection, vehicle_id: int) -> list[dict]:
    official = sources.official(conn)
    official_id = official["id"] if official is not None else None
    out = []
    for p in _guide_candidates(conn, vehicle_id):
        known = (
            GUIDE_EXTRAS.get(p["pkg_id"]) if p["source_id"] == official_id else None
        )  # (the guide's own words only for the official source's package)
        known = known if known and known[0] == p["kind"] else None
        out.append(
            {
                "kind": p["kind"],
                "id": p["pkg_id"],
                "name": p["name"],
                "name_key": known[4] if known else "",
                "description": p["description"],
                "icon": p["icon"] or "puzzle",
                "text": known[1] if known else "",
                "who": known[2] if known else "",
                "chip": known[3] if known else f"c{1 + sum(map(ord, p['pkg_id'])) % 6}",
                "source": ""
                if p["source_id"] == official_id
                else p["source_name"],  # (a package of a source somebody added says where it comes from)
            }
        )
    return out


def _install_guide_extras(vehicle_id: int, chosen: list[str]) -> str:
    """Install what was turned on for a car (a plain description of a package: nothing runs). The step says what is switched on is fetched FRESH from the
    source on the internet, so the source is asked first. Without a connection (or at the limit of the source) the list that was known answers, so the
    guide never stops for want of one. Returns the key of a notice (an error, or the hint that packages with their own code wait for an approval), or an empty string."""
    failed = ""
    review = False
    if not chosen:
        return ""
    _read_sources()  # the person switched something on: this is the moment the source is asked again (what the page listed may have changed since)
    with db.tx() as conn:
        wanted = {(p["kind"], p["pkg_id"]): p for p in _guide_candidates(conn, vehicle_id)}
    picks = [
        pick for token in chosen if (pick := wanted.get(tuple(token.partition(":")[::2]))) is not None
    ]  # only what the source offers a car like this
    if not picks:
        return "addon.err_id"
    for pick in picks:
        try:
            with db.tx() as conn:
                manifest = sources.fetch_manifest(conn, pick["source_id"], pick["kind"], pick["pkg_id"], fresh=True)
            if addons.needs_package(
                manifest
            ):  # a package with a service waits for its approval on its own page - never installed from here
                review = True
                continue
            sha = pkginstall.fetch_files(manifest, pick["source_id"], pick["kind"], pick["pkg_id"])
            with db.tx() as conn:
                addons.add(conn, vehicle_id, manifest, pick["source_id"], sha)
        except (sources.SourceError, addons.AddonError):
            failed = "addon.err_id"
    return failed or ("setup.extras_review" if review else "")


@app.get("/setup/language")
def language_page(request: Request):
    from .web import _design_context

    chosen = request.query_params.get("lang", "")
    with db.tx() as conn:
        design = _design_context(conn)
    return render(request, "setup_language.html", tab=None, v=None, force_lang=chosen if chosen in i18n.CATALOGS else "en", **design)


@app.post("/setup/language")
async def language_choose(request: Request):
    form = await form_dict(request)
    lang = form.get("language", "")
    if lang not in i18n.CATALOGS:
        return go(request, "/setup/language", "err.choice")
    with db.tx() as conn:
        db.set_setting(conn, "language", lang)
        db.set_setting(conn, "setup.language", "1")
    return RedirectResponse(f"{request.state.base}/setup/welcome", status_code=303)  # step 2: how Car Assistant is laid out


@app.get("/setup/welcome")
def setup_welcome_page(request: Request):
    """Step 2 of the first-start guide: the six places of the bar and three promises, in the language that was just chosen."""
    return render(request, "setup_welcome.html", tab=None, v=None)


@app.get("/setup/done")
def setup_done_page(request: Request, next: str = "/"):
    """The finish of the first-start guide: the first steps worth taking for the first car (only functions that are on for it)."""
    with db.tx() as conn:
        vehicle = _first_vehicle(conn)
        off = modules.vehicle_off(conn, vehicle["id"]) if vehicle else set()
        ha = (
            conn.execute("SELECT id FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = 'home-assistant'", (vehicle["id"],)).fetchone()
            if vehicle
            else None
        )  # the plugin Home Assistant was chosen in the guide: the next step is to tell it which entities belong to the car
    return render(
        request, "setup_done.html", vehicle=vehicle, off=off, ha=ha["id"] if ha else None, next=auth_web._safe_next(next), tab=None, v=None
    )


# ------------------------------------------------------------------ settings: factory reset

# folders in the data folder that hold data of their own (all of them are made again when needed)
LEFT_BY_RESET = ("backups", "tmp", "import-cache", "cache")


@app.post("/settings/reset")
async def factory_reset(request: Request):
    """Delete ALL data (vehicles, entries, accounts, tokens, settings) and uploaded files; the app starts like new."""
    if not _may_manage(request):
        return go(request, "/settings/system", "acct.need_admin")
    form = await form_dict(request)
    if form.get("confirm", "").strip() != "RESET":
        return go(request, "/settings/system", "err.reset_confirm")
    import shutil

    with db.tx() as conn:
        cars = [r["id"] for r in conn.execute("SELECT id FROM vehicles")]
        conn.execute("PRAGMA foreign_keys = OFF")
        for (name,) in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'").fetchall():
            conn.execute(f'DELETE FROM "{name}"')
        sources.seed_defaults(conn)  # like a fresh install: the standard source is always there first
        sources.seed_bundled(conn)  # ... with the packages that came with this version
    for vid in cars:  # their devices in Home Assistant (with the last position) go too - after the delete, so nothing publishes them again
        publisher.vehicle_deleted(vid)
    publisher.stop()  # the broker settings are gone: connect as a fresh install would
    publisher.start()
    await run_in_threadpool(pluginsvc.forget_all)  # the services stop; their folders (tokens, passwords, data) and the handed-out files go
    folder = config.files_dir()
    for child in folder.iterdir() if folder.is_dir() else []:
        shutil.rmtree(child, ignore_errors=True) if child.is_dir() else child.unlink(missing_ok=True)
    diag.clear()  # what the diagnosis recorded belongs to the data that is gone
    for name in LEFT_BY_RESET:  # data too: the safety copies, uploads and imports that wait, the map pictures of places somebody was at
        shutil.rmtree(config.data_dir() / name, ignore_errors=True)
    await run_in_threadpool(cleanup.compact)  # deleted rows stay readable in the database file until it is written anew
    events.changed()
    return RedirectResponse(f"{request.state.base}/", status_code=303)


# ------------------------------------------------------------------ settings: navigation
