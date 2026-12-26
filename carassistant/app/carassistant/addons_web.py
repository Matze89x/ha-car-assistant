"""Routes: integrations and plugins of one vehicle (upload, set up, settings, remove)."""

from __future__ import annotations

import contextlib
import html
import json
import re
import sqlite3
import time
from datetime import UTC, datetime

from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from markupsafe import escape
from starlette.concurrency import run_in_threadpool

from . import (
    addons,
    addonurl,
    appupdate,
    assets,
    auth_web,
    changelog,
    config,
    connectors,
    db,
    diagsession,
    events,
    forget,
    glue,
    ha,
    habridge_rows,
    i18n,
    interfaces,
    linkmap_ui,
    linkmap_zoom,
    modules,
    navigation,
    pagemods,
    pkginstall,
    pluginsvc,
    rawdata,
    regional,
    restoresetup,
    rowsio,
    scanlog,
    scans,
    sources,
    startlist,
    status,
    transform,
    updprogress,
)
from . import icons as icon_set
from . import items as item_rows
from . import nav_web as nav_chips
from .connectors_web import _may_manage
from .web import app, fnum, form_dict, go, render, templates, vehicle_ctx, vehicle_or_404

MAX_UPLOAD = addons.MAX_PACKAGE + 1


def _tabs(base: str, current: str, keys: tuple[tuple[str, str, str], ...]) -> list[dict]:
    t = i18n.translator(config.language())
    # the Sources tab is the same page for every vehicle: one server-wide list (path None -> /sources); ``fold``: on a phone only the open tab
    # names itself, the others are their symbol (the bars of the Plugins and Integrations pages are too long for a phone otherwise)
    return [
        {
            "key": k,
            "href": "/sources" if path is None else f"{base}{path}",
            "title": t(title),
            "on": k == current,
            "icon": TAB_ICON.get(k),
            "fold": True,
        }
        for k, path, title in keys
    ]


TAB_ICON = {
    "navigation": "cog",
    "manage": "cog",
    "links": "sitemap",
    "add": "plus",
    "sources": "database",
    "traffic": "swap-vertical",
}  # the symbol in front of each tab
INT_TABS = (("navigation", "", "int.tab_nav"), ("add", "/add", "int.tab_add"), ("sources", "/sources", "int.tab_sources"))
PLUG_TABS = (
    ("manage", "", "plug.tab_manage"),
    ("links", "/connections", "plug.tab_links"),
    ("traffic", "/traffic", "plug.tab_traffic"),
    ("add", "/add", "int.tab_add"),
    ("sources", "/sources", "int.tab_sources"),
)


def _functions(conn, vid: int):
    """The fixed integrations in the same order as the navigation editor (what is switched off follows at the end)."""
    rank = {key: i for i, (key, _icon) in enumerate(navigation.order(conn, vid))}
    mods = [m for m in modules.MODULES if m.scope == "vehicle" and not m.core and m.key not in ("counters", "stations")]
    mods.sort(key=lambda m: rank.get(m.key, len(rank)))
    off = modules.vehicle_off(conn, vid)
    return [(m, m.key not in off) for m in mods]


def _nav_groups(conn, vid: int) -> dict[str, dict]:
    """The groups with ONE switch (the Workshop) for the navigation editor: ``on`` while the group is on for this car."""
    off = modules.vehicle_off(conn, vid)
    out: dict[str, dict] = {}
    for name in modules.GROUP_SWITCH:
        out[name] = {
            "title_key": modules.BUNDLE_TITLE[name],
            "desc_key": modules.GROUP_DESC[name],
            "icon": modules.BUNDLE_ICON[name],
            "on": modules.group_is_on(off, name),
        }
    return out


def _source_ctx(conn, kind: str, vid: int) -> dict:
    rows = sources.listing(conn, kind)
    return {"rows": rows, "kind": kind, "vid": vid, "has_default": any(r["is_default"] for r in rows)}


def _installed_by_name(items: list[dict]) -> list[dict]:
    return sorted(items, key=lambda a: (a["m"].get("name") or "").lower())


def _available_by_name(rows) -> list:
    """The packages of the sources, by name."""
    return sorted(rows, key=lambda p: (p["name"] or "").lower())


def _integrations_page(request: Request, vid: int, tab: str):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        installed = addons.list_for(conn, vid)
        items = _installed_by_name(_with_service([a for a in installed if a["kind"] == "integration"]))
        return render(
            request,
            "vehicle_integrations.html",
            **vehicle_ctx(conn, vehicle, "integrations"),
            hide_hero=True,
            itab=tab,
            section_tabs=_tabs(f"/v/{vehicle['slug']}/integrations", tab, INT_TABS),
            items=items,
            chips=nav_chips.CHIP,
            nav_order=navigation.order(conn, vid),
            nav_extra=navigation.integration_pages(conn, vid),
            nav_kw={navigation.X + a["addon_id"]: addonurl.word(a["kind"]) for a in installed},
            nav_aid={
                navigation.X + a["addon_id"]: a["id"] for a in installed
            },  # the switch of a page in the order: of an integration AND of a plugin that shows a page of its own (a frame)
            picker_icons=icon_set.PICKER_ICONS,
            functions=_functions(conn, vid),
            nav_groups=_nav_groups(conn, vid),
            group_of=modules.GROUP_OF,
            group_icon_default={k: navigation.default_icon(k) for k in modules.GROUP_OF},
            available=_available_by_name(sources.available(conn, "integration", vid)),
            last_read=conn.execute("SELECT MAX(checked_at) FROM sources").fetchone()[0],
            **_source_ctx(conn, "integration", vehicle["id"]),
            have_packages=bool(conn.execute("SELECT 1 FROM source_packages LIMIT 1").fetchone()),
        )


def _hold_service_buttons(a: dict) -> None:
    """A service that nobody approved does not run: what needs it (a button that calls it, a page it serves, its own downloads) is not offered yet -
    the way to the approval (the card's main button) stays. Buttons that open a step of the set-up or a page of the app itself stay."""
    frames = {p["id"] for p in a["m"].get("pages", []) if p.get("kind") == "frame"}
    a["m"] = {
        **a["m"],
        "buttons": [{**b, "shown": False} if (b.get("action") or b.get("page") in frames) else b for b in a["m"].get("buttons", [])],
        "downloads": [{**d, "shown": False} for d in a["m"].get("downloads", [])],
    }


def _with_service(items: list[dict]) -> list[dict]:
    """Plugins with a service get ``svc``: what the card shows (state, approval, routes)."""
    for a in items:
        service = pluginsvc.service_of(a)
        a["svc"] = (
            {
                "state": pluginsvc.state(a["id"], a),
                "approved": pluginsvc.approved(a),
                "routes": service["routes"],
                "started": regional.fdatetime(a.get("svc_started")),
                "error": a.get("svc_error") or "",
            }
            if service
            else None
        )
        if service and not a["svc"]["approved"]:
            _hold_service_buttons(a)
        has_files = bool(
            a["m"].get("files") or a["m"].get("bundles")
        )  # downloads the package brings: shown for approval, handed out once approved
        a["pkgfiles"] = (
            {"approved": pluginsvc.approved(a), "n": len(a["m"].get("files", [])) + len(a["m"].get("bundles", []))} if has_files else None
        )
    return items


def _plugins_page(request: Request, vid: int, tab: str):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        if tab == "links":  # the connection map: its own, light data (no package lists, no sources)
            return render(
                request,
                "vehicle_plugins.html",
                **vehicle_ctx(conn, vehicle, "plugins"),
                hide_hero=True,
                ptab=tab,
                section_tabs=_tabs(f"/v/{vehicle['slug']}/plugins", tab, PLUG_TABS),
                lm=linkmap_ui.build(conn, vid),
                lmz=linkmap_zoom.model(conn, vid),
                can_raw=_may_manage(request),
            )
        if tab == "traffic":  # the data the plugins of the car carry: light, no package lists
            from . import traffic
            from .web import fnum

            return render(
                request,
                "vehicle_plugins.html",
                **vehicle_ctx(conn, vehicle, "plugins"),
                hide_hero=True,
                ptab=tab,
                section_tabs=_tabs(f"/v/{vehicle['slug']}/plugins", tab, PLUG_TABS),
                tr=traffic.present(
                    traffic.view(conn, vid), fnum, i18n.translator(config.language()), traffic.clean_period(request.query_params.get("p"))
                ),
            )
        items = _installed_by_name(_with_service([a for a in addons.list_for(conn, vid) if a["kind"] == "plugin"]))
        scans.mark_readers(conn, vid, items)  # (which plugin reads the control units, which brought a fault list)
        return render(
            request,
            "vehicle_plugins.html",
            **vehicle_ctx(conn, vehicle, "plugins"),
            hide_hero=True,
            ptab=tab,
            section_tabs=_tabs(f"/v/{vehicle['slug']}/plugins", tab, PLUG_TABS),
            items=items,
            chips=nav_chips.CHIP,
            available=_available_by_name(sources.available(conn, "plugin", vid)),
            last_read=conn.execute("SELECT MAX(checked_at) FROM sources").fetchone()[0],
            **_source_ctx(conn, "plugin", vehicle["id"]),
            have_packages=bool(conn.execute("SELECT 1 FROM source_packages LIMIT 1").fetchone()),
        )


ROW_ID = re.compile(r"[A-Za-z0-9_.:-]{1,80}")  # what names a row or a page to a button (nothing else is sent on)


@app.get("/v/{vid}/integrations")
def integrations_navigation(request: Request, vid: int):
    return _integrations_page(request, vid, "navigation")


def _looked_at(kind: str) -> None:
    """The Add tab of a kind is opened: what it offers is no longer news at the foot of the side bar (done before the page is drawn, so the page agrees)."""
    with db.tx() as conn:
        sources.mark_seen(conn, kind)
    appupdate.forget()


@app.get("/v/{vid}/integrations/add")
def integrations_add(request: Request, vid: int):
    _looked_at("integration")
    return _integrations_page(request, vid, "add")


@app.get("/v/{vid}/integrations/sources")
def integrations_sources(request: Request, vid: int):
    return _integrations_page(request, vid, "sources")


@app.get("/v/{vid}/plugins")
def plugins_manage(request: Request, vid: int):
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        startlist.visited(conn, vid, "plugins")  # a row of the Get started list on Home leads here: a visit counts like opening the row
    return _plugins_page(request, vid, "manage")


@app.get("/v/{vid}/plugins/connections")
def plugins_connections(request: Request, vid: int):
    return _plugins_page(request, vid, "links")


@app.get("/v/{vid}/plugins/traffic")
def plugins_traffic(request: Request, vid: int):
    return _plugins_page(request, vid, "traffic")


@app.get("/v/{vid}/plugins/add")
def plugins_add(request: Request, vid: int):
    _looked_at("plugin")
    return _plugins_page(request, vid, "add")


@app.get("/v/{vid}/plugins/sources")
def plugins_sources(request: Request, vid: int):
    return _plugins_page(request, vid, "sources")


def _manage(kind: str, vid: int) -> str:
    """The Manage page of a kind: installed packages live there."""
    return f"/v/{vid}/plugins" if kind == "plugin" else f"/v/{vid}/integrations"


def _where(kind: str, vid: int) -> str:
    """Where a change of an integration / a plugin is shown afterwards."""
    return _manage(kind, vid)


@app.post("/v/{vid}/navigation")
async def vehicle_navigation(request: Request, vid: int):
    """The bar of ONE vehicle: which pages sit in it (the first four), in which order, with which icon."""
    raw = await request.form(max_fields=100_000)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if raw.get("reset"):
            navigation.reset(conn, vid)
        else:
            pairs = list(zip(raw.getlist("m"), raw.getlist("i"), strict=False))
            navigation.save_order(conn, [(str(k), str(i)) for k, i in pairs], vid)
    events.changed()
    if raw.get("ajax"):
        return Response(status_code=204)  # live save from the editor: the page stays where it is
    return go(request, f"/v/{vid}/integrations", "saved")


def _info_of(vid: int, aid: int, query: str) -> str:
    """The page of one package - its settings - under the word of its kind (a package that is not there: the plugins list)."""
    with db.tx() as conn:
        row = conn.execute("SELECT * FROM vehicle_addons WHERE id = ? AND vehicle_id = ?", (aid, vid)).fetchone()
    return addonurl.of(row, vid, f"/settings?{query}" if query else "/settings") if row else f"/v/{vid}/plugins"


def _guard(request: Request, vid: int):
    return None if _may_manage(request) else go(request, f"/v/{vid}/integrations", "acct.need_admin")


@app.post("/v/{vid}/plugins/upload")
@app.post("/v/{vid}/integrations/upload")
async def addons_upload(request: Request, vid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await request.form(max_fields=100_000)
    upload = form.get("package")
    if upload is None or not getattr(upload, "filename", ""):
        return go(request, f"/v/{vid}/integrations", "addon.err_manifest")
    raw = await upload.read(MAX_UPLOAD)
    try:
        manifest = addons.parse_package(raw)
        with db.tx() as conn:
            vehicle_or_404(conn, vid)
            addons.add(conn, vid, manifest)
    except addons.AddonError as exc:
        return go(request, f"/v/{vid}/integrations/add", exc.key)
    events.changed()
    return go(request, _where(manifest["kind"], vid), "addon.uploaded")


@app.get("/v/{vid}/packages/{source_id}/{kind}/{pkg_id}")
def package_page(request: Request, vid: int, source_id: int, kind: str, pkg_id: str):
    """One package of a source: what the index says, plus the manifest read from the source right now (author, settings)."""
    if kind not in sources.KINDS:
        return go(request, f"/v/{vid}/integrations/add", "addon.err_id")  # an unknown kind: the page that exists for sure
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        entry = sources.package(conn, source_id, kind, pkg_id)
        if entry is None:
            return go(request, f"/v/{vehicle['slug']}/{kind}s/add", "addon.err_id")
        installed = any(a["addon_id"] == pkg_id for a in addons.list_for(conn, vid))
        manifest, problem = None, None
        try:
            manifest = sources.fetch_manifest(conn, source_id, kind, pkg_id)
        except sources.SourceError as exc:
            problem = str(exc)
        if manifest:  # the package's own translation (name, description, text, titles of its pages) in the language of the app
            lang = config.language()
            texts = (manifest.get("l10n") or {}).get(lang) or {}
            manifest = {
                **manifest,
                **{k: texts[k] for k in ("name", "description", "docs") if isinstance(texts.get(k), str) and texts[k]},
                "pages": [
                    {
                        **pg,
                        **({"title": own} if isinstance(own := ((pg.get("l10n") or {}).get(lang) or {}).get("title"), str) and own else {}),
                    }
                    for pg in (manifest.get("pages") or [])
                    if isinstance(pg, dict)
                ],
            }
            for part in ("settings", "files", "downloads", "bundles"):  # the texts of what it brings, in the same language
                if manifest.get(part):
                    manifest[part] = [{**one, **((one.get("l10n") or {}).get(lang) or {})} for one in manifest[part]]
            if manifest.get("name"):
                entry = {**dict(entry), "name": manifest["name"]}
        needs_review = bool(manifest) and addons.needs_package(
            manifest
        )  # a service, files or a page of its own: read what it does, then one click
        return render(
            request,
            "package.html",
            **vehicle_ctx(conn, vehicle, f"{kind}s"),
            hide_hero=True,
            entry=entry,
            manifest=manifest,
            problem=problem,
            installed=installed,
            kind=kind,
            needs_review=needs_review,
            does=interfaces.preview({**manifest, "kind": kind}, i18n.translator(config.language())) if manifest else None,
            service=(manifest or {}).get("service"),
            may=_may_manage(request),
        )


def _fetch_service_package(manifest: dict, source_id: int, kind: str, pkg_id: str) -> str | None:
    """A package with a service, files or bundles: fetch its zip from the source, check it and unpack it (nothing runs). Returns the sha256 (pkginstall.py)."""
    return pkginstall.fetch_files(manifest, source_id, kind, pkg_id)


@app.post("/v/{vid}/packages/{source_id}/{kind}/{pkg_id}/install")
def package_install(request: Request, vid: int, source_id: int, kind: str, pkg_id: str):
    if (denied := _guard(request, vid)) is not None:
        return denied
    back = f"/v/{vid}/{kind}s/add"
    try:
        with db.tx() as conn:
            vehicle_or_404(conn, vid)
            manifest = sources.fetch_manifest(conn, source_id, kind, pkg_id, fresh=True)
        sha = _fetch_service_package(manifest, source_id, kind, pkg_id)
        with db.tx() as conn:
            waiting = conn.execute(
                "SELECT 1 FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ? AND status = 'missing'", (vid, pkg_id)
            ).fetchone()
            aid = addons.add(conn, vid, manifest, source_id, sha)
    except sources.SourceError as exc:
        return go(request, back, str(exc))
    except addons.AddonError as exc:
        return go(request, back, exc.key)
    if addons.needs_package(manifest):
        # installing IS the approval (owner's order, 2026-12-20): the review page warned, one click reads, trusts and installs (an administrator only - _guard above)
        with db.tx() as conn:
            addon = addons.get(conn, vid, aid)
            key = pluginsvc.approve(conn, addon)
        events.changed()
        if key:  # for example a route that is already taken: the installed package waits for a look on its own review page
            return go(request, addonurl.of(addon, vid, "/service"), key)
        if pluginsvc.service_of(addon):
            pluginsvc.install_async(aid)
        return go(request, _manage(kind, vid), "svc.approved" if pluginsvc.service_of(addon) else "fil.approved")
    events.changed()
    return go(request, _manage(kind, vid), "addon.installed_off" if waiting else "addon.installed")


@app.post("/v/{vid}/plugins/{aid}/update")
@app.post("/v/{vid}/integrations/{aid}/update")
def addons_update(request: Request, vid: int, aid: int):
    answer = _guard(request, vid)
    if answer is None:
        answer = _update(request, vid, aid)
    if request.headers.get("x-requested-with") == "fetch" and answer.status_code in (302, 303):
        # the update window (static/app.js) stays on its page and shows a bar while this runs; it asks where to go and whether it worked
        run = updprogress.read(aid, updprogress.token_of(request.headers.get("x-update-run")))
        body = {"to": answer.headers["location"], "ok": bool(run and run["ok"])}
        return JSONResponse(body, headers={"Cache-Control": "no-store"})
    return answer


def _update(request: Request, vid: int, aid: int) -> Response:
    """The update of one package, as a redirect to the page that says what came of it. While it runs it tells ``updprogress`` how far it is."""
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        source_id = addon["source_id"]
        if source_id is None:  # installed without a source: a source that offers a NEWER version takes it over
            offer = addons.unlinked_offer(conn, addon)
            if offer is None or not sources.is_newer(offer["version"], addon["m"].get("version", "")):
                return go(request, f"/v/{vid}/integrations", "addon.err_id")
            source_id = offer["source_id"]
    token = updprogress.token_of(request.headers.get("x-update-run"))  # (the window marks its update, so that it hears about this one only)
    run = updprogress.begin(aid, updprogress.plan_for(addons.needs_package(addon["m"]), bool(pluginsvc.service_of(addon))), token)
    worked = False
    try:
        with updprogress.tracking(run):
            run.stage("read")
            with db.tx() as conn:
                manifest = sources.fetch_manifest(conn, source_id, addon["kind"], addon["addon_id"], fresh=True)
            run.replan(
                updprogress.plan_for(addons.needs_package(manifest), bool(manifest.get("service")))
            )  # (the new version may bring other files)
            run.stage("download")
            sha = _fetch_service_package(manifest, source_id, addon["kind"], addon["addon_id"])
            run.stage("save")
            with db.tx() as conn:
                was_approved = pluginsvc.approved(addon)
                addons.update_manifest(conn, addon, manifest, sha, source_id)
                if (
                    sha and was_approved
                ):  # the administrator allowed this package when installing it: an update needs no new approval (owner's order, 2026-12-20; also not for its own styles / code)
                    pluginsvc.approve(conn, addons.get(conn, vid, aid))
            if sha:
                run.stage("restart")
                pluginsvc.restart(addon["id"])  # the new code runs only when the package is approved (pluginsvc.approved)
                pluginsvc.kick()
        worked = True
    except sources.SourceError as exc:
        return go(request, _manage(addon["kind"], vid), str(exc))
    except addons.AddonError as exc:  # (a package that asks for a newer Car Assistant: nothing was changed)
        return go(request, _manage(addon["kind"], vid), exc.key)
    finally:
        run.finish(worked)
    events.changed()
    return go(request, _manage(addon["kind"], vid), "addon.updated")


@app.get("/v/{vid}/plugins/{aid}/update-progress")
@app.get("/v/{vid}/integrations/{aid}/update-progress")
def addons_update_progress(request: Request, vid: int, aid: int):
    """How far the update of this package has come, for the bar of the update window (it asks every moment while the update runs): ``{"pct", "label",
    "detail", "done", "ok"}`` in the language of the page, or ``{"state": "none"}`` while nothing is known (yet). Only for people who may update."""
    if not _may_manage(request):
        return Response(status_code=403)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        if addons.get(conn, vid, aid) is None:
            raise HTTPException(404)
    run = request.query_params.get("run")
    answer = updprogress.describe(
        updprogress.read(aid, updprogress.token_of(run) if run is not None else None), i18n.translator(config.language()), fnum
    )
    return JSONResponse(answer, headers={"Cache-Control": "no-store"})


@app.get("/v/{vid}/plugins/{aid}/changelog")
@app.get("/v/{vid}/integrations/{aid}/changelog")
def addons_changelog(request: Request, vid: int, aid: int):
    """The news of an update, for the window that opens on *Update available*: the changelog of the package, read from its source now (and kept for ten
    minutes, like every file of a source). Only for a package that HAS an update and only for people who may update it. The answer is a piece of a page
    (``_update_log.html``) with every text escaped - never a whole page, never anything of the source as markup."""
    if not _may_manage(request):
        return Response(status_code=403)
    text = None
    state = "error"
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        addon = addons.get(conn, vid, aid)
        if addon is None or addon["missing"] or not addon["has_update"]:
            raise HTTPException(404)
        source_id = addon["source_id"]
        if source_id is None:  # installed without a source: the update comes from the source that offers a newer version
            offer = addons.unlinked_offer(conn, addon)
            source_id = offer["source_id"] if offer else None
        try:
            text = sources.fetch_changelog(conn, source_id, addon["kind"], addon["addon_id"], config.language()) if source_id else None
            state = "ok" if text and text.strip() else "none"
        except sources.SourceError:  # no connection and nothing kept, or the file is too big to be a changelog
            state = "error"
    log: dict = {}
    if state == "ok":
        log = changelog.parse(text, addon["m"].get("version", ""))
        if log["empty"]:
            state = "nothing" if log["structured"] else "none"  # sections per version, but none of them is newer than the installed version
    page = templates.get_template("_update_log.html").render(
        state=state, log=log, _=i18n.translator(config.language()), icons=icon_set.ICONS
    )
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


@app.post("/v/{vid}/plugins/{aid}/link")
@app.post("/v/{vid}/integrations/{aid}/link")
def addons_link(request: Request, vid: int, aid: int):
    """A package installed without a source, and a source offers exactly its version: link it (its next updates come from there). Nothing else changes."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        offer = addons.unlinked_offer(conn, addon) if addon["source_id"] is None and addon["status"] != "missing" else None
        have = addon["m"].get("version", "")
        if offer is None or sources.is_newer(offer["version"], have) or sources.is_newer(have, offer["version"]):
            return go(request, _manage(addon["kind"], vid), "addon.err_id")
        conn.execute("UPDATE vehicle_addons SET source_id = ? WHERE id = ? AND source_id IS NULL", (offer["source_id"], addon["id"]))
    events.changed()
    return go(request, _manage(addon["kind"], vid), "addon.linked")


@app.post("/v/{vid}/plugins/{aid}/active")
@app.post("/v/{vid}/integrations/{aid}/active")
async def addons_active(request: Request, vid: int, aid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        try:
            addons.set_active(
                conn, addon, form.get("active", form.get("enabled")) == "1"
            )  # Start / Stop buttons say "active", the switch in the list "enabled"
        except addons.AddonError as exc:  # it takes an interface another plugin of this car holds
            if form.get("ajax"):
                return Response(status_code=409)
            return go(request, _manage(addon["kind"], vid), exc.key)
    pluginsvc.kick()
    events.changed()
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, _manage(addon["kind"], vid), "saved")


def _token_page(request: Request, token: str, name: str, vid: int, addon: dict | None = None):
    return render(
        request,
        "api_token.html",
        token=token,
        conn_name=name,
        conn_file=((addon or {}).get("m") or {}).get("connection_file"),
        addon_pk=(addon or {}).get("id"),
        addon_kind=(addon or {}).get("kind"),
        nav="integrations",
        base_url=config.external_url() or "",
        back=f"/v/{vid}/plugins",
        vid=vid,
    )


def _settings_page(
    request: Request,
    vid: int,
    addon: dict,
    shown: dict,
    errors: dict,
    status: int = 200,
    hb_typed: dict | None = None,
    hb_errors: dict | None = None,
    hb_taken: dict | None = None,
    hb_slots: frozenset = frozenset(),
    typed_rules: dict[str, str] | None = None,
):
    manage = _may_manage(request)
    states = ha.all_states() if addon["m"].get("bridge") and manage else None  # (a call to Home Assistant: before the database is opened)
    if pluginsvc.service_of(addon) and not pluginsvc.approved(addon):
        _hold_service_buttons(addon)  # the actions on the tab General need the service, too
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        ctx = vehicle_ctx(conn, vehicle, "integrations")
        # the token of a configured plugin can be read again (administrator only): for a new installation that must keep what is in the car
        kept = connectors.remembered(conn, addon.get("token_id")) if addon["status"] == "configured" and _may_manage(request) else ""
        fingerprint = (
            connectors.fingerprint(conn, addon.get("token_id")) if addon.get("token_id") and addon["status"] == "configured" else ""
        )
        others = addons.interfaces_taken(conn, addon)  # (the page asks again while it is open: addons_channels)
        car_files = (
            assets.general_rows(conn, addon, vehicle["slug"], pluginsvc.approved(addon))
            if addon["m"].get("files") or addon["m"].get("bundles")
            else []
        )
    t = i18n.translator(config.language())
    addons.mark_rows_for(addon, vid, shown)
    set_fields = addons.item_rows.joined_fields(addon["m"]["settings"])  # a list drawn inside another one has no place of its own
    set_tabs = addons.settings_tabs(set_fields, frozenset(errors))
    hb = None
    if addon["m"].get("bridge") and manage:
        with db.tx() as conn:
            hb = habridge_rows.page(conn, addon, states, t)
    from . import rawdata, rowsio, transform
    from .status import CHANNEL_SAMPLES  # ``status`` is the HTTP code here

    conv = addon["kind"] == "plugin" and manage
    with db.tx() as conn:
        raw_io = rawdata.channels(conn, vid, addon["id"], t) if addon["kind"] == "plugin" else {}
        if addon["kind"] == "plugin":
            raw_io = {
                **rowsio.display(conn, addon, t),
                **raw_io,
            }  # the rows WITHOUT a channel: their value comes as it was sent, or after their expression
        if not manage:  # what a plugin sent is for who may manage it, as on its Log page
            raw_io = {key: rawdata.without_value(row) for key, row in raw_io.items()}
        conv_rules = transform.read(conn, addon["id"]) if conv else {}
        saved_row_ids = None
        if typed_rules is not None:  # (a refused save: a row that is not stored yet is called after its place - its name may still change)
            from . import items as item_rows

            saved_row_ids = item_rows.stored_ids(addon["m"].get("settings") or [], addon.get("vals"))
        if conv and typed_rules:
            conv_rules = conv_rules | typed_rules  # (a refused save: what was typed stays in its boxes)
    svc = _with_service([dict(addon)])[0].get("svc")
    with db.tx() as conn:
        raw_lines = _raw_lines(conn, vid, addon, manage) if addon["kind"] == "plugin" else []
        raw_stored = bool(addon["kind"] == "plugin" and rawdata.read(conn, addon["id"]))
    response = render(
        request,
        "addon_settings.html",
        raw_lines=raw_lines,
        raw_stored=raw_stored,
        svc=svc,
        svc_state=t(f"svc.state_{svc['state']}") if svc and svc["state"] in SVC_STATES else t("svc.state_stopped"),
        raw_io=raw_io,
        conv_rules=conv_rules,
        saved_row_ids=saved_row_ids,
        conv_on=conv,
        conv_expects=CHANNEL_SAMPLES,
        hb=hb,
        hb_manage=manage,
        hb_errors=hb_errors or {},
        hb_taken=hb_taken or {},
        others=others,
        set_fields=set_fields,
        set_tabs=set_tabs,
        debug_days=connectors.DEBUG_DAYS,
        debug_default=connectors.DEBUG_DEFAULT_DAYS,
        car_files=car_files,
        set_tab_on=next((g["id"] for g in set_tabs if g["err"]), set_tabs[0]["id"] if set_tabs else ""),
        kept_token=kept,
        token_fp=fingerprint,
        status=status,
        **ctx,
        hide_hero=True,
        addon=addon,
        shown=shown,
        errors={k: t(v) for k, v in errors.items()},
        back_to=_manage(addon["kind"], vid),  # Back is the Manage page, always (never an address taken from the link)
    )
    response.body = _share_choices(response.body.decode()).encode()
    response.headers["content-length"] = str(len(response.body))
    return response


_CHOICES = re.compile(r'<(?:(select) [^>]*?data-pick\b[^>]*|(dialog) class="vsw jin-dlg [^"]*")>')  # only where one opens: see ``_choices``
_CHOSEN = re.compile(r'<option value="[^"]*" selected[^>]*>.*?</option>', re.S)
_MARKED = re.compile(r'(<option value="[^"]*")(?: +selected\b)? *')  # an option's start, with or without the mark of the chosen one
_TAKEN = re.compile(  # a channel another row or plugin holds (_addon_fields.html): its value, the attributes up to the note, its name and who has it
    r'(<option value="([^"]*)")(?: +selected\b)? +disabled\b( +data-name="([^"]*)"[^>]*?) +data-note="[^"]*" +title="([^"]*)"( data-by="([^"]*)")?>[^<]*</option>'
)


def _neutral(inner: str, free: str) -> tuple[str, dict[str, str]]:
    """A list with no channel marked as taken, and the marks: ``{value: who holds it}``. Every row marks what the OTHER rows hold, so with the marks in it
    no two lists are alike, and a page with 30 connected rows carried the whole list 30 times (half a megabyte)."""
    taken: dict[str, str] = {}

    def free_again(m):
        taken[html.unescape(m[2])] = html.unescape(m[5])
        # (as a free option of the same channel is written - with "Also filled by ..." where it has one; a text is glued like the page: "12 V")
        return f'{m[1]}{m[3]} data-note="{free}" title=""{m[6] or ""}>{glue.glue(m[4])} - {glue.glue(m[7]) if m[7] else free}</option>'

    plain = _TAKEN.sub(free_again, inner)
    return _MARKED.sub(r"\1 ", plain), taken


SHARED_FROM = 8  # fields with the same choices; below that the page stays as it is


def _choices(page: str) -> list[tuple[int, int, str, str, str]]:
    """Every channel field and conversion window of the page: ``(from, to, its opening tag without ">", "select" / "dialog", what stands in it)``. The end is
    searched as a plain text: a pattern that walks to it sign by sign took a tenth of the time of a big settings page."""
    found, done = [], 0
    for m in _CHOICES.finditer(page):
        if m.start() < done:
            continue
        tag = m[1] or m[2]
        end = page.find(f"</{tag}>", m.end())
        if end < 0:
            break
        done = end + len(tag) + 3
        found.append((m.start(), done, m[0][:-1], tag, page[m.end() : end]))
    return found


def _share_choices(page: str) -> str:
    """The choices of the channel fields and the little windows at the conversion fields are the same in every row: a page with a hundred rows carries
    each of them ONCE (a ``<template>`` at its end), and app.js puts them in when the window is opened. The chosen option stays where it is. What is
    taken stands once at the list (``data-who``); a field names only the channels of it that are free to IT (``data-free``: its own, as a rule)."""
    if "data-pick" not in page and "jin-dlg" not in page:  # (most pages have neither: no search over the whole page for nothing)
        return page
    free = str(escape(i18n.translator(config.language())("iface.free")))
    neutral: dict[str, tuple[str, dict[str, str]]] = {}  # (the same text stands in many fields: read once)
    # list -> its groups: ([how often], number, who holds what). Two lists of a page may name the holder of a channel differently (the row name in its
    # own list, the list's name in the other): their fields then share one list of choices each, not one for both.
    seen: dict[str, list[tuple[list[int], int, dict[str, str]]]] = {}
    groups: list[tuple[str, tuple[list[int], int, dict[str, str]]]] = []
    of_field = []
    found = _choices(page)
    for *_, inner in found:
        if inner not in neutral:
            neutral[inner] = _neutral(inner, free)
        listed, taken = neutral[inner]  # the same list, whatever is chosen or taken in it
        group = next((g for g in seen.setdefault(listed, []) if all(g[2].get(v, h) == h for v, h in taken.items())), None)
        if group is None:
            group = ([0], len(groups), {})
            seen[listed].append(group)
            groups.append((listed, group))
        group[0][0] += 1
        group[2].update(taken)
        of_field.append(group)

    def swap(start: str, tag: str, inner: str, whole: str, group) -> str:
        taken = neutral[inner][1]
        count, key, who = group
        if count[0] < SHARED_FROM:
            return whole
        keep = mark = ""
        if tag == "select":
            chosen = _CHOSEN.search(inner)
            keep = chosen[0] if chosen else inner[: inner.index("</option>") + 9]
            own = " ".join(value for value in who if value not in taken)
            mark = f' data-free="{escape(own)}"' if own else ""
        return f'{start} data-opts="{key}"{mark}>{keep}</{tag}>'

    pieces, done = [], 0
    for (start, end, opening, tag, inner), group in zip(found, of_field, strict=True):
        pieces += (page[done:start], swap(opening, tag, inner, page[start:end], group))
        done = end
    out = "".join(pieces) + page[done:]
    lists = "".join(
        f'<template data-opts-list="{key}"{_who(who)}>{inner}</template>' for inner, (count, key, who) in groups if count[0] >= SHARED_FROM
    )
    end = out.rfind("</main>")  # INSIDE the part softnav.js swaps: a list outside it would stay behind on a page change
    return out[:end] + lists + out[end:] if lists and end >= 0 else page


def _who(who: dict[str, str]) -> str:
    return f' data-who="{escape(json.dumps(who, ensure_ascii=False, separators=(",", ":")))}"' if who else ""


def _vin(vid: int) -> str:
    with db.tx() as conn:
        row = conn.execute("SELECT vin FROM vehicles WHERE id = ?", (vid,)).fetchone()
    return (row["vin"] if row and row["vin"] else "") or ""


def _guide_page(
    request: Request,
    vid: int,
    aid: int,
    step: int = 1,
    token: str = "",
    fresh: bool = False,
    errors: dict | None = None,
    shown: dict | None = None,
    status: int = 200,
    notice: str = "",
):
    """The set-up guide in three fixed steps: 1 check (address, VIN), 2 token and settings, 3 files and instructions.
    The token travels from step to step inside the page only (never stored): it is shown once when new, or typed again and compared with the fingerprint.
    A package with a free ``setup.flow`` is handled by ``setupflow_web`` instead (the older routes of the token and the files land there, too)."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        addon = addons.get(conn, vid, aid)
        if addon is None or not addon["m"].get("setup"):
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        if addon["m"]["setup"].get("flow"):
            from . import setupflow_web

            return setupflow_web.page(
                request,
                vid,
                aid,
                step,
                token,
                fresh=fresh,
                errors=errors,
                shown=shown,
                status=status,
                kind={2: "token", 3: "files"}.get(step, "") if errors or token else "",
            )
        ctx = vehicle_ctx(conn, vehicle, "integrations")
        vin = vehicle["vin"] or ""
        # a token the service made by itself when it first started (the plugin was never set up) is nobody's token yet: the guide offers no
        # "existing token" for it - step 2 starts as if there were none
        known = addon.get("token_id") if addon["status"] == "configured" else None
        fingerprint = connectors.fingerprint(conn, known)
        saved_token = bool(connectors.remembered(conn, known)) and _may_manage(request)
    lang = config.language()
    setup = addon["m"]["setup"]
    tr = i18n.translator(lang)
    own = {s["id"]: ((s.get("l10n") or {}).get(lang) or {}) for s in setup["steps"]}
    by_id = {s["id"]: s for s in setup["steps"]}

    def text_of(sid: str) -> str:
        s = by_id.get(sid)
        return str(addons.render_text(own.get(sid, {}).get("text", s["text"]))) if s and (own.get(sid, {}).get("text") or s["text"]) else ""

    need = {
        "external_https": {"ok": bool(config.external_url()), "value": config.external_url() or "", "link": "/settings/system#external"},
        "vehicle_vin": {"ok": bool(vin), "value": vin, "link": f"/v/{vehicle['slug']}/vehicle?mode=form"},
    }
    names = {
        "external_https": ("guide.need_external_https", "guide.missing_external_https"),
        "vehicle_vin": ("guide.need_vehicle_vin", "guide.missing_vehicle_vin"),
    }
    checks = [{**need[key], "label": tr(names[key][0]), "missing": tr(names[key][1])} for key in setup["requires"]]
    ready = all(c["ok"] for c in checks)
    extra = [
        s for s in setup["steps"] if s.get("page") and s["id"] not in ("check", "token", "files")
    ]  # steps of the plugin: a page of its service
    extra_steps = [
        {
            "id": s["id"],
            "page": s["page"],
            "title": (own.get(s["id"], {}).get("title") or s.get("title") or s["id"]),
            "text": text_of(s["id"]),
        }
        for s in extra
    ]
    step = min(step, 3 + len(extra_steps))
    if not ready:
        step = 1
    offered = pluginsvc.approved(addon)
    rows = {r["name"]: r for r in assets.listing(addon, offered)}
    files_step = by_id.get("files") or {}
    bundle_rows = [
        {**rows[n], "entries": []} for n in files_step.get("bundles", []) if n in rows
    ]  # the technical list of entries belongs on the info page
    only = addons.guide_keys(addon)
    fields = [f for f in addon["m"].get("settings", []) if only is None or f["key"] in only]  # a package may list the settings per step
    values = shown if shown is not None else addon["vals"]
    addons.mark_rows_for(addon, vid, values)
    return render(
        request,
        "addon_guide.html",
        status=status,
        **ctx,
        hide_hero=True,
        addon=addon,
        step=step,
        checks=checks,
        ready=ready,
        token=token,
        fresh=fresh,
        has_token=bool(known),
        fingerprint=fingerprint,
        saved_token=saved_token,
        main_fields=addons.item_rows.joined_fields([f for f in fields if not f.get("advanced")]),
        adv_fields=addons.item_rows.joined_fields([f for f in fields if f.get("advanced")]),
        shown=values,
        errors={k: tr(v) for k, v in (errors or {}).items()},
        notice=notice,
        extra_steps=extra_steps,
        texts={"check": text_of("check"), "token": text_of("token"), "files": text_of("files")},
        bundle_rows=bundle_rows,
        pkg_offered=offered,
        has_file=bool(addon["m"].get("connection_file")),
        file_name=(addon["m"].get("connection_file") or {}).get("name", ""),
        tokenless=not addons.needs_token(addon["m"]),
        token_free=not addons.file_has_secret(addon["m"]),
        back_to=_manage(addon["kind"], vid),
    )


@app.get("/v/{vid}/plugins/{aid}/guide")
@app.get("/v/{vid}/integrations/{aid}/guide")
def addon_guide(request: Request, vid: int, aid: int):
    """The set-up guide of a plugin (its manifest's ``setup``), always from step 1 or the one asked for with ``?step=``."""
    try:
        step = min(12, max(1, int(request.query_params.get("step", "1"))))
    except ValueError:
        step = 1
    return _guide_page(request, vid, aid, step)


@app.post("/v/{vid}/plugins/{aid}/guide/token")
@app.post("/v/{vid}/integrations/{aid}/guide/token")
async def addon_guide_token(request: Request, vid: int, aid: int):
    """A new token inside step 2: shown once, and carried to step 3 for the connection file."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None or addon["kind"] != "plugin" or not addon["m"].get("setup") or addon["m"]["setup"].get("flow"):
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        token = addons.new_token(conn, vid, addon)
    if pluginsvc.service_of(addon):
        pluginsvc.write_token(addon, token)
        await run_in_threadpool(pluginsvc.restart, addon["id"])
    return _guide_page(request, vid, aid, 2, token, fresh=True)


_token_tries: dict[int, list[float]] = {}  # plugin row id -> times of wrong guesses (the last 15 minutes)
TOKEN_TRIES = 5
TOKEN_WINDOW = 15 * 60


def _guide_token_ok(conn, aid: int, addon: dict, candidate: str) -> str:
    """'' when the typed token is the plugin's token, else the error key. Wrong guesses are limited: five in 15 minutes per plugin."""
    import time

    now = time.monotonic()
    tries = [x for x in _token_tries.get(aid, []) if now - x < TOKEN_WINDOW]
    if len(tries) >= TOKEN_TRIES:
        _token_tries[aid] = tries
        return "err.token_rate"
    if not candidate or not connectors.token_matches(conn, addon["token_id"], candidate):
        _token_tries[aid] = [*tries, now]
        return "err.token_mismatch"
    _token_tries.pop(aid, None)
    return ""


@app.post("/v/{vid}/plugins/{aid}/guide/next")
@app.post("/v/{vid}/integrations/{aid}/guide/next")
async def addon_guide_next(request: Request, vid: int, aid: int):
    """'Next' in step 2: the settings are saved (nothing is saved when one is wrong), a token typed for re-use is compared with its fingerprint,
    and step 3 follows with the token carried along."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    carried = (form.get("token") or "").strip()[:200]
    have = (form.get("have_token") or "").strip()[:200]
    adopt = (form.get("adopt_token") or "").strip()[:200]
    mode = (form.get("token_mode") or "").strip()  # the three boxes of step 2: saved | existing | new (empty = older form)
    with db.tx() as conn:
        _a = addons.get(conn, vid, aid)
    if _a is not None and not addons.needs_token(
        _a["m"]
    ):  # a plugin that never reports has no token to choose: only the settings are saved
        carried = have = adopt = mode = ""
    use_saved = bool(form.get("use_saved")) or mode == "saved"
    if mode in ("saved", "new"):
        have = adopt = ""
    elif mode == "existing":
        use_saved = False
    with db.tx() as conn:
        conn.execute("BEGIN IMMEDIATE")  # (the plugin writes its settings, too: nobody writes between reading them and saving them)
        addon = addons.get(conn, vid, aid)
        if addon is None or addon["kind"] != "plugin" or not addon["m"].get("setup") or addon["m"]["setup"].get("flow"):
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        keys = addons.guide_keys(addon)  # None = the package lists no settings per step: the guide shows (and saves) all of them
        errors = addons.check_settings(
            addons.guide_manifest(addon, keys),
            addons.guide_form(addon, form, keys),
            addon["vals"],
            addons.interfaces_taken(conn, addon),
            full=addon["m"],
        )
        if errors:
            conn.rollback()  # (nothing to save: the page is drawn without holding up other writers)
            return _guide_page(
                request,
                vid,
                aid,
                2,
                carried,
                errors=errors,
                shown=addons._guide_values(addon, form, keys) | addons.typed_again(addon["m"], form, errors),
                status=400,
            )
        if (
            adopt and addon.get("token_id") and addon["status"] != "configured"
        ):  # the service's own start-up token: nobody has it, it makes way
            connectors.delete_token(conn, addon["token_id"])
            conn.execute("UPDATE vehicle_addons SET token_id = NULL WHERE id = ?", (addon["id"],))
            addon = addons.get(conn, vid, aid)
        if adopt and not addon.get("token_id"):  # a token that is already on the device: stored as a fingerprint, fixed from now on
            try:
                connectors.adopt_token(conn, addon["m"]["name"], vid, adopt)
            except connectors.ApiError as exc:
                return _guide_page(
                    request,
                    vid,
                    aid,
                    2,
                    carried,
                    errors={"__token": f"err.{exc.code}"},
                    shown=addons._guide_values(addon, form, keys),
                    status=400,
                )
            conn.execute(
                "UPDATE vehicle_addons SET token_id = (SELECT id FROM api_tokens ORDER BY id DESC LIMIT 1) WHERE id = ?", (addon["id"],)
            )
            addon = addons.get(conn, vid, aid)
            carried = adopt
            if addon["m"].get("connection_file"):
                connectors.remember(conn, addon["token_id"], adopt)
            if pluginsvc.service_of(addon):
                pluginsvc.write_token(addon, adopt)
        if use_saved and not have:  # "use the kept token": an administrator only (this route is guarded), only while the option is on
            have = connectors.remembered(conn, addon.get("token_id"))
        if have:
            bad = _guide_token_ok(conn, aid, addon, have)
            if bad:
                return _guide_page(request, vid, aid, 2, carried, errors={"__token": bad}, status=429 if bad == "err.token_rate" else 400)
            carried = have
            if addon["m"].get("connection_file"):
                connectors.remember(
                    conn, addon.get("token_id"), have
                )  # a token that was typed (and fits) is kept from now on, when allowed
            if pluginsvc.service_of(addon):
                pluginsvc.write_token(addon, have)  # (after a restore the service has lost it: this is the one)
        renewed = ""
        if mode == "new":  # "Make a new token": the old one becomes invalid, the new one is shown once and carried to step 3
            renewed = addons.new_token(conn, vid, addon)
            addon = addons.get(conn, vid, aid)
        made = (
            addons.set_up(conn, vid, addon, form, keys) or renewed
        )  # saves the settings; a plugin without a token gets one here (shown once)
    if made and pluginsvc.service_of(addon):
        pluginsvc.write_token(addon, made)
    if pluginsvc.service_of(addon):
        await run_in_threadpool(pluginsvc.restart, addon["id"])  # settings.json is written again at the start
    events.changed()
    return _guide_page(request, vid, aid, 3, made or carried, fresh=bool(made))


@app.post("/v/{vid}/plugins/{aid}/guide/file")
@app.post("/v/{vid}/integrations/{aid}/guide/file")
async def addon_guide_file(request: Request, vid: int, aid: int):
    """The connection file in step 3: the token is compared with the stored fingerprint, then it goes into the file; nothing is stored."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    candidate = (form.get("token") or "").strip()[:200]
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None or addon["kind"] != "plugin" or not addon["m"].get("connection_file"):
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        secret = addons.file_has_secret(addon["m"])
        bad = _guide_token_ok(conn, aid, addon, candidate) if secret else ""
        if bad:
            return _guide_page(request, vid, aid, 3, "", errors={"__token": bad}, status=429 if bad == "err.token_rate" else 400)
        text = addons.connection_file_text(
            addon["m"], addon["vals"], token=candidate if secret else "", vehicle=vid, url=config.external_url() or "", vin=_vin(vid)
        )
        name = addon["m"]["connection_file"]["name"]
    return Response(
        text,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"},
    )


@app.post("/v/{vid}/plugins/{aid}/guide/bundle")
@app.post("/v/{vid}/integrations/{aid}/guide/bundle")
async def addon_guide_bundle(request: Request, vid: int, aid: int):
    """A zip of the package that carries the connection file (``connection_file_to`` of the bundle): built now, with the token of this run (compared
    with the stored fingerprint first); nothing of it is stored. Administrator only, only while the package is approved."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    candidate = (form.get("token") or "").strip()[:200]
    name = (form.get("name") or "")[:60]
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        bundle = next(
            (b for b in (addon["m"].get("bundles", []) if addon else []) if b["name"] == name and b.get("connection_file_to")), None
        )
        if (
            addon is None
            or addon["kind"] != "plugin"
            or not addon["m"].get("connection_file")
            or bundle is None
            or not pluginsvc.approved(addon)
        ):
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        secret = addons.file_has_secret(addon["m"])
        bad = _guide_token_ok(conn, aid, addon, candidate) if secret else ""
        if bad:
            return _guide_page(request, vid, aid, 3, "", errors={"__token": bad}, status=429 if bad == "err.token_rate" else 400)
        text = addons.connection_file_text(
            addon["m"], addon["vals"], token=candidate if secret else "", vehicle=vid, url=config.external_url() or "", vin=_vin(vid)
        )
        data = assets.build_bundle(addon, bundle, text)
        if data is not None:
            assets.record_delivery(conn, addon, name)
    if data is None:
        return go(request, f"/v/{vid}/plugins", "addon.err_id")
    return Response(
        data,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.get("/v/{vid}/plugins/{aid}/get/{name}")
@app.get("/v/{vid}/integrations/{aid}/get/{name}")
def addon_get_file(request: Request, vid: int, aid: int, name: str):
    """A file or a package of the plugin from the tab *General*: handed out through this car's own address, so the app notes what was handed out and
    when (``addon_deliveries``). A package that carries the token is built with the kept token; when the app keeps none, the set-up guide does it.
    Administrator only, only while the package is approved."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    if not addons.FILE_NAME.fullmatch(name):
        raise HTTPException(404)
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None or not pluginsvc.approved(addon):
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        bundle = next((b for b in addon["m"].get("bundles", []) if b["name"] == name), None)
        secret = addons.file_has_secret(addon["m"])
        if bundle is not None and bundle.get("connection_file_to"):
            token = connectors.remembered(conn, addon.get("token_id")) if secret else ""
            if secret and not token:
                return go(request, addonurl.of(addon, vid, "/guide?step=3"), "addon.get_via_guide")
            text = addons.connection_file_text(
                addon["m"], addon["vals"], token=token, vehicle=vid, url=config.external_url() or "", vin=_vin(vid)
            )
            data, ctype = assets.build_bundle(addon, bundle, text), addons.FILE_TYPES[".zip"]
        elif bundle is not None:
            data, ctype = assets.build_bundle(addon, bundle), addons.FILE_TYPES[".zip"]
        else:
            found = assets.read_file(addon, name)
            data, ctype = found if found else (None, "")
        if data is None:
            raise HTTPException(404)
        assets.record_delivery(conn, addon, name)
    return Response(
        data,
        media_type=ctype,
        headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@app.get("/v/{vid}/plugins/{aid}/info")
@app.get("/v/{vid}/integrations/{aid}/info")
def addon_info(request: Request, vid: int, aid: int):
    """The former Info page: everything about a package stands on its settings page, its log below *Log data*."""
    if request.query_params.get("tab") == "logs":
        return _to_log(request, vid, aid)
    query = "&".join(p for p in request.url.query.split("&") if p and not p.startswith("tab="))
    return RedirectResponse(f"{request.state.base}{_info_of(vid, aid, query)}", status_code=303)


SVC_STATES = ("waiting", "installing", "running", "starting", "restarting", "stopped", "error")


def _log_address(addon: dict, vid: int, query: str = "") -> str:
    """The log of one package: a page below *Log data*, named after the package (``/v/<car>/log/<package>``)."""
    return f"/v/{vid}/log/{addon['addon_id']}" + (f"?{query}" if query else "")


def _to_log(request: Request, vid: int, aid: int) -> Response:
    """An older address of a package's log: on to the one below *Log data* (with what stood behind the question mark)."""
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        slug = vehicle_or_404(conn, vid)["slug"]
    query = "&".join(p for p in request.url.query.split("&") if p and p != "tab=logs")
    return RedirectResponse(f"{request.state.base}/v/{slug}/log/{addon['addon_id']}" + (f"?{query}" if query else ""), status_code=303)


@app.get("/v/{vid}/log/{name}")
def addon_logs(request: Request, vid: int, name: str):
    """The log of ONE package, a tab of the page *Log data*: what it and its service noted, newest first - all of it, or only warnings and errors."""
    with db.tx() as conn:
        row = conn.execute("SELECT id FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ?", (vid, name)).fetchone()
    if row is None and not (name.isdigit() and len(name) < 10):
        return go(request, f"/v/{vid}/log")  # (a package that is not there any more: everything)
    return _log_page(request, vid, row["id"] if row else int(name))


@app.get("/v/{vid}/plugins/{aid}/logs")
@app.get("/v/{vid}/integrations/{aid}/logs")
def addon_logs_old(request: Request, vid: int, aid: int):
    return _to_log(request, vid, aid)


@app.get("/v/{vid}/plugins/{aid}/logs.txt")
@app.get("/v/{vid}/integrations/{aid}/logs.txt")
def addon_logs_text(request: Request, vid: int, aid: int):
    """The same log as a plain text file (to read offline or to send along with a bug report); only people who may manage packages."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        rows = conn.execute(
            "SELECT ts, level, source, message FROM vehicle_logs WHERE vehicle_id = ? AND addon_id = ? ORDER BY id DESC LIMIT 1000",
            (vid, addon["addon_id"]),
        ).fetchall()
    text = "\n".join(f"{regional.flog(r['ts'])}  {r['level']:<5}  {r['source'] or ''}  {r['message']}" for r in rows) + "\n"
    name = f"{addon['addon_id']}-log.txt"
    return Response(
        text,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


def _log_tabs(conn: sqlite3.Connection, vid: int) -> list[dict]:
    """The packages that write a log - every plugin, and an integration with code: the tabs of the page *Log data*."""
    return [
        {"id": a["id"], "addon_id": a["addon_id"], "kind": a["kind"], "name": a["m"].get("name") or a["addon_id"]}
        for a in addons.list_for(conn, vid)
        if not a["missing"] and (a["kind"] == "plugin" or a["m"].get("service"))
    ]


def _log_page(request: Request, vid: int, aid: int):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        ctx = vehicle_ctx(conn, vehicle, "integrations")
        pid = addon["addon_id"]
        level = "problems" if request.query_params.get("level") == "problems" else "all"
        lines = conn.execute(
            "SELECT ts, level, source, message FROM vehicle_logs WHERE vehicle_id = ? AND addon_id = ?"
            + (" AND level IN ('warn', 'error')" if level == "problems" else "")
            + " ORDER BY id DESC LIMIT 300",
            (vid, pid),
        ).fetchall()
        problems = conn.execute(
            "SELECT COUNT(*) FROM vehicle_logs WHERE vehicle_id = ? AND addon_id = ? AND level IN ('warn', 'error')", (vid, pid)
        ).fetchone()[0]
        part = request.query_params.get("part") == "log"  # the log window reads itself again every few seconds: only its own lines
        traffic = conn.execute(
            "SELECT ts, kind, method, path, status, bytes, ms, detail, body FROM vehicle_traffic WHERE vehicle_id = ? AND addon_id = ? ORDER BY id DESC LIMIT ?",
            (vid, pid, 1 if part else 150),
        ).fetchall()
        state_rows = [] if part else connectors.read_state(conn, vid, pid)
        may = _may_manage(request)  # what a plugin sent is for who may manage it (like its raw data and the files to download)
        if not may:  # names and times are for everybody who sees the plugin, the values never leave the database for them
            state_rows = [{**r, "value": ""} for r in state_rows]
            traffic = [{**dict(r), "body": ""} for r in traffic]
        keep, keep_days, debug_on = connectors.log_keep(conn, vid), connectors.log_days(conn, vid), connectors.plugin_debug(conn, vid, pid)
        log_count = conn.execute("SELECT COUNT(*) FROM vehicle_logs WHERE vehicle_id = ? AND addon_id = ?", (vid, pid)).fetchone()[0]
        with_svc = _with_service([dict(addon)])[0]
        log_tabs = _log_tabs(conn, vid)
    t_ = i18n.translator(config.language())
    names = {"signals": "dbg.g_signals", "data": "dbg.g_data", "settings": "dbg.g_settings", "rows": "dbg.g_rows"}
    state: list[dict] = []  # [{"title", "rows": [{"name", "value", "ts"}]}] - every group of what the plugin sent, its names in order
    for r in state_rows:
        kind, _s, heading = r["grp"].partition("|")
        title = t_(names[kind]) if kind in names else (t_("dbg.g_page", page=kind.split(":", 1)[1]) if kind.startswith("page:") else kind)
        title += f" · {heading}" if heading else ""
        if not state or state[-1]["title"] != title:
            state.append({"title": title, "rows": []})
        state[-1]["rows"].append(r)
    states = {
        "waiting": "svc.state_waiting",
        "installing": "svc.state_installing",
        "running": "svc.state_running",
        "starting": "svc.state_starting",
        "restarting": "svc.state_restarting",
        "stopped": "svc.state_stopped",
        "error": "svc.state_error",
    }
    svc = with_svc.get("svc")
    info_base = addonurl.of(addon, ctx["v"]["slug"], "/info")
    if part:
        return render(
            request,
            "_addon_log_top.html",
            **ctx,
            addon=addon,
            lines=lines,
            traffic=traffic,
            state=state,
            log_level=level,
            log_problems=problems,
            log_url=f"/v/{ctx['v']['slug']}/log/{pid}",
            log_txt=f"{info_base.rsplit('/', 1)[0]}/logs.txt",
            keep=keep,
            log_count=log_count,
            keep_days=keep_days,
            debug_on=debug_on,
            may=may,
        )
    return render(
        request,
        "log_one.html",
        **ctx,
        log_tabs=log_tabs,
        debug_days=connectors.DEBUG_DAYS,
        debug_default=connectors.DEBUG_DEFAULT_DAYS,
        hide_hero=True,
        addon=addon,
        vid=vid,
        lines=lines,
        log_level=level,
        log_problems=problems,
        log_url=f"/v/{ctx['v']['slug']}/log/{pid}",
        log_txt=f"{info_base.rsplit('/', 1)[0]}/logs.txt",
        traffic=traffic,
        state=state,
        keep_days=keep_days,
        keep=keep,
        debug_on=debug_on,
        may=may,
        svc=svc,
        svc_state=t_(states.get(svc["state"], "svc.state_stopped")) if svc else "",
        back_to=f"/v/{vid}/more",
    )


@app.get("/v/{vid}/plugins/{aid}/interfaces")
@app.get("/v/{vid}/integrations/{aid}/interfaces")
def addon_interfaces(request: Request, vid: int, aid: int):
    """The old address of the interfaces."""
    return RedirectResponse(f"{request.state.base}{_info_of(vid, aid, '')}", status_code=303)


@app.get("/v/{vid}/plugins/{aid}/settings")
@app.get("/v/{vid}/integrations/{aid}/settings")
def addon_settings(request: Request, vid: int, aid: int):
    """The settings of a package as a page of its own (it used to be a pop-up)."""
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        addon = addons.get(conn, vid, aid)
    if addon is None:
        return go(request, f"/v/{vid}/plugins", "addon.err_id")
    return _settings_page(request, vid, addon, addon["vals"], {})


def _raw_lines(conn: sqlite3.Connection, vid: int, addon: dict, can: bool) -> list[dict]:
    """Raw data: per field of the Plugin API the last value the plugin sent and what became of it (rawdata.py). The rows of its settings show
    theirs in their own editor. ``can``: who may manage sees the values, everybody else names and times."""
    from . import items as item_rows
    from . import rawdata, rowsio, transform

    t = i18n.translator(config.language())
    got = rawdata.read(conn, addon["id"])
    io = rawdata.channels(conn, vid, addon["id"], t)
    rules = transform.read(conn, addon["id"])
    lines = []
    shown = sorted(got.items(), key=lambda kv: kv[1].get("at", ""), reverse=True)
    for n, (field, row) in enumerate(shown):
        label = next((x for k in (f"iface.{field}", f"hab.slot.{field}") if (x := t(k)) != k), field)
        made = io.get(field) or {"raw": row["raw"], "out": "–", "state": row["state"]}
        icon = status.CHANNEL_ICONS.get(field, "help-circle-outline")
        editable = field not in ("vin", "position", "warnings")
        mine = {"rule": rules.get(field, ""), "editable": editable}
        lines.append({**row, **made, **mine, "field": field, "label": label, "icon": icon, "tone": n % 7 + 1})
    # nothing twice: a row drawn small (items.view) has raw value, conversion and output in itself; a package that reads entities (``bridge``) shows
    # them in every row. A field with a conversion of its own that no row shows stays - a rule must never be at work where nobody can see it
    there: set[str] = set()
    for setting in addon["m"].get("settings") or []:
        if setting.get("type") == "items":
            view = item_rows.view(setting, (addon.get("vals") or {}).get(setting["key"], ""))
            listed = [r for g in view["groups"] for r in g["rows"]]
            # (a row of the catalogue draws the box only with a channel, not while another plugin holds it and not in a sortable list)
            if not view["sortable"]:
                there |= {r["channel_name"] for r in listed if r.get("compact") and r.get("channel_name") and not r.get("taken")}
            own = (view["custom"] or {}).get("rows") or []
            there |= {r.get("channel_name") or rowsio.key_of(r["id"]) for r in own if r.get("compact") and r.get("id")}
    bridge = bool(addon["m"].get("bridge"))
    shown_rows = rowsio.display(conn, addon, t)
    for row in (
        [] if bridge else [r for r in rowsio.rows(addon) if not r["channel"] and rowsio.key_of(r["id"]) not in there]
    ):  # a row WITHOUT a channel, with what it was sent
        key = rowsio.key_of(row["id"])
        if key in shown_rows or key in rules:
            sent = shown_rows.get(key, {"raw": t("raw.waiting"), "out": "–", "state": "none"})
            mine = {"rule": rules.get(key, ""), "editable": True, "field": key}
            lines.append({**sent, **mine, "label": row["label"], "icon": "swap-horizontal", "tone": len(lines) % 7 + 1})
    lines = [line for line in lines if line["field"] not in there and (line["rule"] or not bridge)]
    if addon["m"].get("raw_data") is False:  # plugin.json "raw_data": false - the package shows its values itself
        lines = [line for line in lines if line["rule"]]
    return lines if can else [rawdata.without_value(line) for line in lines]


@app.get("/v/{vid}/plugins/{aid}/raw")
@app.get("/v/{vid}/integrations/{aid}/raw")
def addon_raw(request: Request, vid: int, aid: int):
    """The former page Raw data: it is a window of the settings page now."""
    return RedirectResponse(f"{request.state.base}{_info_of(vid, aid, '')}", status_code=303)


def _rules_from(form) -> dict[str, str]:
    """The conversions of the page *Raw data*: inputs ``r__<field>``."""
    return {key[3:]: value for key, value in form.items() if key.startswith("r__")}


def _rules_form(form, raw, stored: dict[str, str]) -> dict:
    """``form`` for the conversions: one channel can have a box in two rows (the one not in use is only hidden, the browser sends it too) - of the
    values of one name the one that was changed counts, not the last one."""
    seen: dict[str, list[str]] = {}
    for key, value in raw.multi_items():
        if key.startswith("r__") and isinstance(value, str):
            seen.setdefault(key, []).append(value)
    out = dict(form)
    for key, values in seen.items():
        was = stored.get(key[3:], "")
        out[key] = next((v for v in values if v.strip() != was), values[-1])
    return out


def _row_places(addon: dict, form) -> dict[str, dict[int, str]]:
    """``{setting: {place in the form: id of the row}}`` of the own rows a save sent - the same ids ``clean_settings`` gives (same order)."""
    places: dict[str, dict[int, str]] = {}
    row_ids = item_rows.stored_ids(addon["m"].get("settings") or [], addon.get("vals"))
    for f in addon["m"].get("settings") or []:
        if f.get("type") == "items" and f.get("custom"):
            places[f["key"]] = {}
            item_rows.from_form(f, form, (addon.get("vals") or {}).get(f["key"]), places[f["key"]], row_ids)
    return places


def _rules_redrawn(addon: dict, form, stored: dict[str, str]) -> dict[str, str]:
    """The conversions for the page a REFUSED save shows again: there the box of an own row can be called after the place of the row on the new page
    (``row.~<setting>~<n>``), so what was typed - or else what is stored - is put there, too."""
    typed = _rules_from(form)
    new = rowsio.PREFIX + "~"
    out = {k: v for k, v in typed.items() if not k.startswith(new)}
    seen: set[str] = set()  # an id twice (a name typed again): only its first row is the saved one
    for setting, got in _row_places(addon, form).items():
        for n, (place, rid) in enumerate(sorted(got.items())):
            rid = "" if rid in seen else rid
            seen.add(rid)
            keys = (f"{new}{setting}~{place}", f"{new}{place}", rowsio.key_of(rid) if rid else "")
            value = next((typed[k] for k in keys if k in typed), stored.get(keys[2]) if rid else None)
            if value is not None:
                out[f"{new}{setting}~{n}"] = value
                if rid:
                    out[rowsio.key_of(rid)] = value
    return out


def _rules_placed(addon: dict, form) -> dict[str, str]:
    """``_rules_from`` for a save of the settings: the conversion of a NEW row (no id yet) comes as ``row.~<setting>~<place>`` and goes to the id the row is
    given now. Every setting numbers its rows for itself; ``row.~<place>`` (a page opened before) counts only when ONE setting sent a row at that place."""
    rules = _rules_from(form)
    new = rowsio.PREFIX + "~"
    if not any(k.startswith(new) for k in rules):
        return rules
    places = _row_places(addon, form)
    out: dict[str, str] = {}
    for key, value in rules.items():
        if not key.startswith(new):
            out[key] = value
            continue
        setting, _, place = key[len(new) :].rpartition("~")
        if not place.isdigit():
            continue
        if not setting:
            sent = [name for name, got in places.items() if int(place) in got]
            setting = sent[0] if len(sent) == 1 else ""
        if rid := places.get(setting, {}).get(int(place)):
            out[rowsio.key_of(rid)] = value
    return out


@app.post("/v/{vid}/plugins/{aid}/rules")
@app.post("/v/{vid}/integrations/{aid}/rules")
async def addon_rules(request: Request, vid: int, aid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    from . import transform

    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None or addon["kind"] != "plugin":
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        transform.merge(conn, addon["id"], _rules_from(form))
    return go(request, addonurl.of(addon, vid, "/settings"), "saved")


def _as_sent(raw_text: str):
    """A raw display is JSON: "127.0" is the text the car sent, 127.0 a number - the value is read as it was sent. None when there is none."""
    if not raw_text:
        return None
    try:
        return json.loads(raw_text)
    except ValueError:
        return raw_text


def _converted(field: str, value, rules: dict[str, str]) -> tuple[dict, dict[str, str]]:
    """``transform.apply`` for one field, as the intake runs it. Only when a rule fails on a TEXT is it tried once more with the number the text is (as
    ``rowsio.convert`` does): never before, or hex bytes such as "0050" would be read as fifty."""
    made, left = transform.apply({field: value}, rules)
    if left.get(field, "").startswith("rule:"):
        number = {name: rowsio._plain(v) for name, v in value.items()} if isinstance(value, dict) else rowsio._plain(value)
        if number != value:
            made, left = transform.apply({field: number}, rules)
    return made, left


@app.post("/v/{vid}/plugins/{aid}/rules/trigger")
@app.post("/v/{vid}/integrations/{aid}/rules/trigger")
async def addon_rules_trigger(request: Request, vid: int, aid: int):
    """The trigger of a conversion: what the rule makes of the last raw value goes to its channel NOW, and that raw value counts as received now - as if the
    car had just sent it (owner, 2026-12-22). One door, window or tyre (``doors.front_left``) is read out of its group, under whose name the car sends it, and
    only that one is written. Sent in the background (``ajax``): the answer says what the raw box shows now, the page is not read again."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    field, ajax = str(form.get("field") or ""), bool(form.get("ajax"))
    from . import claims, rawdata, rowsio
    from .regional import fdate, ftime

    t = i18n.translator(config.language())
    key, ok, target = "rules.trigger_none", False, field
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None or addon["kind"] not in ("plugin", "integration"):
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        back = addonurl.of(addon, vid, "/settings")
        rules = transform.read(conn, addon["id"])
        rule = rules.get(field, "")
        row = field.startswith(rowsio.PREFIX)
        parked = None
        if row:  # a row of the user: its raw value is the one the car parked, its target the channel the row has picked
            row_id = field[len(rowsio.PREFIX) :]
            target = next((r["channel"] for r in rowsio.rows(addon) if r["id"] == row_id and r.get("channel")), "")
            parked = rowsio.raw_values(conn, addon).get(row_id)
            rules = {target: rule}
        base, part = connectors.channel_parts(target)  # a single door, window or tyre: the raw data is kept under its group
        kept = rawdata.read(conn, addon["id"]).get(base) or {}
        kept_text = str(kept["raw"]) if kept.get("raw") not in (None, "") else ""
        cut = not row and kept_text.endswith("…")  # (too long to be kept whole: what is left is not what the car sent)
        if cut:
            kept_text = ""
        group = _as_sent(kept_text) if part else None
        group = group if isinstance(group, dict) else {}
        if row:
            raw_text = str(parked["value"]) if parked else ""
            sent = _as_sent(raw_text)
            value = raw_text or None  # the parked text as the row itself reads it
        else:
            sent = value = group.get(part) if part else _as_sent(kept_text)
            raw_text = kept_text if not part else "" if sent is None else json.dumps(sent, ensure_ascii=False)
        made = None
        if not target:
            key = "rules.trigger_nochan"
        elif not rule:
            key = "rules.trigger_none"
        elif value is None and "value" in rule:
            key = "rules.trigger_raw"  # the rule needs the value the car sent, and there is none yet
        else:
            typed = 0 if value is None else value
            out, left = _converted(base, {part: typed} if part else typed, rules)
            if base in left:
                key = "rules.trigger_err" if left[base].startswith("rule:") else "rules.trigger_none"
            else:
                made = out[base]
        if made is not None:
            if value is None:
                sent = made[part] if part else made  # a constant rule: what it made is what the car sent
            record = {base: {**group, part: sent} if part else sent}  # (what was sent for the other doors or wheels stays)
            try:
                result = connectors._take(conn, vid, {base: made}, "trigger", claims.pk_of(conn, vid, addon["addon_id"]))
            except connectors.ApiError as exc:
                if not cut:
                    rawdata.record(conn, addon["id"], record, None, exc.message)
                key = "rules.trigger_err"
            else:
                ok = "stored" in result.values()  # (a channel another plugin holds takes nothing: that is not "done")
                key = "rules.trigger_done" if ok else "rules.trigger_err"
                if not cut and (ok or not part):  # (a door that was not taken must not mark the whole group as ignored)
                    rawdata.record(conn, addon["id"], record, result)
        io = rawdata.channels(conn, vid, addon["id"], t).get(target) or {}
    if ok:
        events.changed()
    if not ajax:
        return go(request, back, key)
    when = t("raw." + io["day"], date=fdate(io.get("date")), time=ftime(io.get("time"))) if io.get("day") else ""
    return JSONResponse(
        {
            "ok": ok,
            "message": t(key),
            "raw": io.get("raw", raw_text),
            "out": io.get("out", "–"),
            "state": io.get("state", ""),
            "when": when,
        }
    )


class _Undo(Exception):
    pass


def _channel_error(vid: int, aid: int, data: dict) -> str:
    """What the Plugin API channel says to ``data``: the real intake, undone again. Empty when it takes it."""
    error = ""
    try:
        with db.tx() as conn:
            addon = addons.get(conn, vid, aid)
            try:
                connectors._take(conn, addon["vehicle_id"], data, "preview", addon["id"])
            except connectors.ApiError as exc:
                error = exc.message
            raise _Undo  # nothing of a preview is kept
    except _Undo:
        pass
    return error


def _row_preview(vid: int, aid: int, field: str, rule: str, t, typed_unit: str | None = None) -> dict:
    row_id = field[len(rowsio.PREFIX) :]
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        sent = rowsio.raw_values(conn, addon).get(row_id) if addon else None
        unit = next((r["unit_text"] for r in rowsio.rows(addon) if r["id"] == row_id), "") if addon else ""
    raw = sent["value"] if sent else None
    if typed_unit is not None:  # the unit as typed in the row, before it is saved
        unit = typed_unit.strip()[:16]
    try:
        transform.check(rule or "value")
    except ValueError as exc:
        return {
            "raw": t("raw.waiting") if raw is None else raw,
            "out": t("rules.error", why=transform.tr(str(exc), t)),
            "ok": False,
            "state": "refused",
        }
    value, error = rowsio.convert(raw, rule)
    if raw is None and value is None and not error:
        return {"raw": t("raw.waiting"), "out": "–", "ok": True, "state": "none"}
    if error:
        return {"raw": raw, "out": t("rules.error", why=transform.tr(error, t)), "ok": False, "state": "refused"}
    if value is None:
        return {"raw": raw, "out": t("rules.skipped"), "ok": True, "state": "ignored"}
    return {
        "raw": t("raw.waiting") if raw is None else raw,
        "out": f"{value}" + (f" {unit}" if unit else ""),
        "ok": True,
        "state": "none" if raw is None else "stored",
    }


@app.get("/v/{vid}/plugins/{aid}/rules/preview")
@app.get("/v/{vid}/integrations/{aid}/rules/preview")
def addon_rules_preview(request: Request, vid: int, aid: int, field: str):
    """What the last raw value of ``field`` becomes with the rules as typed: the real intake, undone again."""
    from . import rawdata, transform

    if not _may_manage(request):
        return JSONResponse({"out": "", "ok": False}, status_code=403)
    rules = transform.clean(_rules_from(request.query_params))
    base, part = connectors.channel_parts(field)  # a single door, window or tyre
    t = i18n.translator(config.language())
    if field.startswith(
        rowsio.PREFIX
    ):  # a row WITHOUT a channel: the raw value the plugin parked as a signal, after the expression as typed
        return _row_preview(vid, aid, field, rules.get(field, ""), t, request.query_params.get("unit"))
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        row = rawdata.read(conn, addon["id"]).get(base) if addon else None
    expects = status.CHANNEL_SAMPLES.get(field, "")
    nothing = {"raw": t("raw.waiting"), "out": t("raw.expects", what=expects) if expects else "–", "ok": True, "state": "none"}
    if row_id := request.query_params.get(
        "row"
    ):  # an own row: what the plugin parked for the row is its raw value, also while a channel is picked
        with db.tx() as conn:
            addon = addons.get(conn, vid, aid)
            parked = rowsio.raw_values(conn, addon).get(row_id) if addon else None
        if parked and not row:
            nothing["raw"] = parked["value"]
    if not row:  # nothing arrived yet: say what the channel takes, and check what can be checked without a value
        rule = rules.get(field, "")
        try:
            transform.check(rule or "value")
            made = transform.one(0, rule, base) if rule and "value" not in rule else None
        except ValueError as exc:
            return {**nothing, "out": t("rules.error", why=transform.tr(str(exc), t)), "ok": False, "state": "refused"}
        if made is None or made is transform.SKIP:
            return nothing
        group = base in ("doors", "windows", "lights", "tyre_pressure_bar")
        value = {part or "front_left": made} if group else made
        error = _channel_error(vid, aid, {base: value})
        if error:
            return {**nothing, "out": t("raw.refused", why=transform.tr_refusal(error, t)), "ok": False, "state": "refused"}
        out = json.dumps(made, ensure_ascii=False).strip('"')
        unit = expects.partition(" ")[2]
        if unit and isinstance(made, (int, float)) and not isinstance(made, bool):
            out = f"{out} {unit}"
        if group and not part:  # a bundle: the expression works on each entry the plugin sends
            out = t("raw.each", value=out)
        return {
            **nothing,
            "out": out,
            "state": "none",
        }  # (not green: nothing is in the channel until a value arrives or the trigger is pressed)
    try:
        value = json.loads(row["raw"])
        if part:
            value = {part: value[part]}
    except (ValueError, KeyError, TypeError):
        return nothing
    raw = json.dumps(value[part], ensure_ascii=False) if part else row["raw"]
    made, skipped = transform.apply({base: value}, rules)
    if skipped:
        why = skipped[base]
        return {
            "raw": raw,
            "out": t("rules.skipped") if why == "rule" else t("rules.error", why=transform.tr(why.removeprefix("rule: "), t)),
            "ok": why == "rule",
        }
    error = _channel_error(vid, aid, made)
    if error:
        return {"raw": raw, "out": t("raw.refused", why=transform.tr_refusal(error, t)), "ok": False}
    shown = made[base][part] if part else made[base]
    out = json.dumps(shown, ensure_ascii=False).strip('"')
    unit = status.CHANNEL_SAMPLES.get(field, "").partition(" ")[2]
    if unit and isinstance(shown, (int, float)) and not isinstance(shown, bool):
        out = f"{out} {unit}"
    return {"raw": raw, "out": out, "ok": True}


@app.get("/v/{vid}/plugins/{aid}/channels")
@app.get("/v/{vid}/integrations/{aid}/channels")
def addons_channels(request: Request, vid: int, aid: int):
    """The channels ANOTHER plugin of the car holds right now: the settings page asks whenever a row or a list of channels opens, so that free and occupied
    are never older than that (static/fields.js). Nothing is changed."""
    if not _may_manage(request):
        return JSONResponse({}, status_code=403)
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return JSONResponse({}, status_code=404)
        taken = addons.interfaces_taken(conn, addon)
    return JSONResponse({"taken": taken}, headers={"Cache-Control": "no-store"})


@app.post("/v/{vid}/plugins/{aid}/setup")
@app.post("/v/{vid}/integrations/{aid}/setup")
async def addons_setup(request: Request, vid: int, aid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    with db.tx() as conn:
        conn.execute("BEGIN IMMEDIATE")  # (the plugin writes its settings, too: nobody writes between reading them and saving them)
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        errors = addons.check_settings(addon["m"], form, addon["vals"], addons.interfaces_taken(conn, addon))
        ruled, stored_rules = form, {}
        if addon["kind"] == "plugin":
            from . import transform

            stored_rules = transform.read(conn, addon["id"])
            ruled = _rules_form(form, await request.form(max_fields=100_000), stored_rules)
        if errors:  # nothing is saved: the page comes back with what was typed and what is wrong
            conn.rollback()  # (the page may ask Home Assistant: not while other writers wait)
            return _settings_page(
                request,
                vid,
                addon,
                addons.clean_settings(addon["m"], form, addon["vals"]) | addons.typed_again(addon["m"], form, errors),
                errors,
                400,
                typed_rules=_rules_redrawn(addon, ruled, stored_rules) if addon["kind"] == "plugin" else None,
            )
        token = addons.set_up(conn, vid, addon, form)
        if addon["kind"] == "plugin":
            transform.merge(conn, addon["id"], _rules_placed(addon, ruled))
    if pluginsvc.service_of(addon):
        if token:
            pluginsvc.write_token(addon, token)  # the same token for the car's file and for the service
            await run_in_threadpool(pluginsvc.restart, addon["id"])
        else:  # (settings.json is written again at the start; the same settings saved again restart nothing)
            await run_in_threadpool(pluginsvc.restart_if_changed, addon["id"])
    events.changed()
    if token:
        return _token_page(request, token, addon["m"]["name"], vid, addon)
    return go(
        request, addonurl.of(addon, vid, "/settings"), "saved"
    )  # the person stays on the settings page (same tab) and reads Saved there


@app.post("/v/{vid}/plugins/{aid}/token")
@app.post("/v/{vid}/integrations/{aid}/token")
async def addons_token(request: Request, vid: int, aid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None or addon["kind"] != "plugin":
            return go(request, f"/v/{vid}/integrations", "addon.err_id")
        token = addons.new_token(conn, vid, addon)
    if pluginsvc.service_of(addon):
        pluginsvc.write_token(addon, token)
        await run_in_threadpool(pluginsvc.restart, addon["id"])  # the service starts again with the new token
    return _token_page(request, token, addon["m"]["name"], vid, addon)


@app.post("/v/{vid}/plugins/{aid}/connection-file")
@app.post("/v/{vid}/integrations/{aid}/connection-file")
async def addons_connection_file(request: Request, vid: int, aid: int):
    """The file a plugin needs (its manifest's ``connection_file``), filled with the token that was just shown and the plugin's settings.
    The token comes from the page that showed it (it is stored only as a fingerprint); nothing is stored here."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    token = (form.get("token") or "").strip()[:200]
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
    if addon is None or addon["kind"] != "plugin" or not addon["m"].get("connection_file") or not token:
        return go(request, f"/v/{vid}/integrations", "addon.err_id")
    text = addons.connection_file_text(addon["m"], addon["vals"], token=token, vehicle=vid, url=config.external_url() or "", vin=_vin(vid))
    name = addon["m"]["connection_file"]["name"]
    return Response(
        text,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store"},
    )


COMMAND_LIMIT, COMMAND_WINDOW = 6, 60.0  # commands per car per minute: a button pressed in a loop does not become a storm towards the car
SEND_LIMIT = 30  # lines typed into the log of the live connection, per car per minute
_command_times: dict[int, list[float]] = {}


def _command_page(request: Request, vid: int, aid: int, bid: str, target: dict | None = None):
    """The question before a command that cannot be taken back lightly (unlock, open the trunk, ...): enforced HERE, not by a dialog of the browser -
    the command runs only from the form of this page (``confirmed``). ``target``: the control unit of a command that needs one (``clear_faults``) with the
    codes the person saw - the question names them and the form carries the unit and their number on."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        addon = addons.get(conn, vid, aid)
        button = next((b for b in addon["m"].get("buttons", []) if b["id"] == bid and b.get("dangerous")), None) if addon else None
        if button is None or (button.get("per_unit") and target is None):
            raise HTTPException(404)
        ctx = vehicle_ctx(conn, vehicle, "integrations")
    session = button.get("command") in addons.SESSION
    back = f"/v/{vid}/security?tab=diagnosis" if target or session else _manage(addon["kind"], vid)
    return render(
        request,
        "addon_command.html",
        **ctx,
        hide_hero=True,
        addon=addon,
        button=button,
        back_to=back,
        target=target,
        confirm=button.get("confirm"),
    )


def _unit_target(vid: int, form: dict, command: str | None = None) -> tuple[str | None, dict | None]:
    """The control unit a ``clear_faults`` is about, from the form of the Security page: ``(None, unit)`` when the unit is in the newest scan and the person saw
    as many codes as it has now, else ``(the key of the reason, None)`` - nothing is sent for a unit the person did not see."""
    unit, expect = str(form.get("unit") or ""), str(form.get("expect") or "")
    if (
        command == "scan_unit"
    ):  # reading one unit again: it must be in the newest scan (a unit nobody saw is not asked for); no codes needed, nothing is cleared
        with db.tx() as conn:
            got = scans.read(conn, vid, 1)
        if not scans.UNIT_ID.fullmatch(unit) or not any(u["id"] == unit for u in (got[0]["units"] if got else ())):
            return "addon.clear_bad", None
        return None, {"id": unit, "n": 0}
    if not scans.UNIT_ID.fullmatch(unit) or not (expect.isascii() and expect.isdigit()):  # ("²" is a digit too, and no number)
        return "addon.clear_bad", None
    with db.tx() as conn:
        target = scans.unit_view(conn, vid, unit, config.language())
    if target is None:
        return "addon.clear_gone", None
    if target["n"] != int(expect):
        return "addon.clear_changed", None
    return None, target


def _help_needs(cmd: str) -> str:
    """Which ability (``diagsession.CAN``) a command of the terminal's help needs; ``""`` = it always works."""
    words = cmd.split()
    if words[0] == "scan":
        return "scan_unit" if len(words) > 1 else "scan"
    if words[0] == "clear":
        return "clear_faults" if len(words) > 1 else "clear_all"
    known = {"quick": "quick", "info": "adapter_info", "readiness": "readiness", "disconnect": "", "help": ""}
    return known.get(words[0], "send")


def _terminal_help(vid: int, say, quick: bool = False, can=None) -> str:
    """The help of the terminal, with the control units of THIS car as the newest scan has them (their number is what one types)."""
    with db.tx() as conn:
        got = scans.read(conn, vid, 1)
        units = scans.Aside(conn, vid).strip(got[0])["units"] if got else []
        pending = scans.cleared(conn, vid)
    rows, fine, example = [], [], ""
    for u in units:  # a line for each unit with faults (its number is what one types), the healthy ones together in one
        n = sum(1 for c in u["codes"] if scans.is_current(c))
        if not n:
            fine.append(u["id"])
            continue
        words = say("dgs.help_unit_cleared") if u["id"] in pending else say("dgs.help_unit_n", n=n)  # (the old number is not the news)
        rows.append(f"={u['id']}|{scans.unit_title(u, config.language())}: " + words)
        example = example or u["id"]
    if fine:
        rows.append(say("dgs.help_unit_ok", ids=" ".join(fine)))
    text = say(
        "dgs.help_text",
        quick=say("dgs.help_quick") if quick else "",
        ex=example or (units[0]["id"] if units else "01"),
        units="\n".join(rows) or say("dgs.help_no_units"),
    )
    if can is None:
        return text

    def fits(row: str) -> bool:  # a command this car cannot do is not offered
        if "|" not in row or row.startswith("="):
            return True
        needs = _help_needs(row.split("|", 1)[0])
        return not needs or needs in can

    return "\n".join(row for row in text.split("\n") if fits(row))


SCANNING = (
    "scan",
    "scan_unit",
    "clear_faults",
    "clear_all",
)  # the commands the Diagnosis tab follows (it waits for the newest scan). ``connect`` is none of them: it reads nothing by itself (scans.begun)


def _all_target(vid: int, form: dict) -> tuple[str | None, dict | None]:
    """What ``clear_all`` is about: every control unit with codes of the scan the person SAW (``scan``: its id, ``expect``: the sum of its codes). A newer scan or
    another sum: nothing is sent. Units only carried over from an earlier reading (``kept``) are not cleared."""
    scan, expect = str(form.get("scan") or ""), str(form.get("expect") or "")
    with db.tx() as conn:
        got = scans.read(conn, vid, 1)
        open_request = scans.phase(conn, vid)
        units = [u for u in (got[0]["units"] if got else ()) if u["codes"] and not u.get("kept")]
        views = [scans.unit_view(conn, vid, u["id"], config.language()) for u in units]
    if not scan.isdigit() or not expect.isdigit():
        return "addon.clear_bad", None
    if not got or int(scan) != got[0]["id"] or open_request not in ("done", "ready") or not views:
        return "addon.clear_changed", None
    total = sum(v["n"] for v in views)
    if total != int(expect):
        return "addon.clear_changed", None
    return None, {"id": "all", "n": total, "scan": got[0]["id"], "units": views}


@app.get("/v/{vid}/plugins/{aid}/button/{bid}")
@app.get("/v/{vid}/integrations/{aid}/button/{bid}")
def addon_command_ask(request: Request, vid: int, aid: int, bid: str):
    """The question before a dangerous command, as a page. ``?unit=&expect=`` name the control unit of a command that needs one (clear_faults); with ``?fragment=1`` only the
    question is answered - the warning window of the Diagnosis tab (app.js) shows it, with a short wait before its button works. Nothing is sent from here: the command runs
    only from the POST that carries ``confirmed``, and that POST checks the unit again (``_unit_target``)."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    if request.query_params.get("fragment") != "1":
        return _command_page(request, vid, aid, bid)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        addon = addons.get(conn, vid, aid)
        button = (
            next(
                (
                    b
                    for b in addon["m"].get("buttons", [])
                    if b["id"] == bid and b.get("dangerous") and (b.get("per_unit") or b.get("command") == "clear_all")
                ),
                None,
            )
            if addon
            else None
        )
    if button is None:
        raise HTTPException(404)
    check = _all_target if button.get("command") == "clear_all" else _unit_target
    bad, target = check(
        vid, dict(request.query_params)
    )  # (a unit the person did not see, or one that changed since: the question says so instead of asking)
    page = templates.get_template("_command_ask.html").render(
        _=i18n.translator(config.language()), icons=icon_set.ICONS, target=target, bad=bad, confirm=button.get("confirm")
    )
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})


@app.post("/v/{vid}/plugins/{aid}/rowswitch")
@app.post("/v/{vid}/integrations/{aid}/rowswitch")
async def addon_rowswitch(request: Request, vid: int, aid: int):
    """The switch on a row of a table page (``row_switch``): turns ONE setting of the package - a yes / no setting - on or off, as saving it on the settings page
    would (the service starts again to read it). Only for people who may manage; the answer is ``{ok, message}``."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    key = str(form.get("setting") or "")
    t = i18n.translator(config.language())
    with db.tx() as conn:
        conn.execute("BEGIN IMMEDIATE")  # (the plugin writes its settings, too: nobody writes between reading them and saving them)
        addon = addons.get(conn, vid, aid)
        field = next((f for f in (addon["m"].get("settings", []) if addon else []) if f["key"] == key and f.get("type") == "bool"), None)
        if addon is None or not addon["active"] or field is None:
            return JSONResponse({"ok": False, "message": t("err.not_found")}, status_code=404)
        addons.set_up(conn, vid, addon, {key: "1"} if form.get("on") else {}, only={key})
    if pluginsvc.service_of(addon):
        await run_in_threadpool(pluginsvc.restart, addon["id"])  # settings.json is written again at the start
    events.changed()
    return JSONResponse({"ok": True, "message": t("msg.saved")})


@app.post("/v/{vid}/plugins/{aid}/button/{bid}")
@app.post("/v/{vid}/integrations/{aid}/button/{bid}")
async def addon_button(request: Request, vid: int, aid: int, bid: str):
    """A free button of a plugin (``buttons`` in its plugin.json) that triggers an action: the app calls the route of the plugin's own service - it is
    never public - and shows what the service answers (done, or the reason it did not work). Only for a running plugin and only for people who may manage."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        button = next((b for b in addon["m"].get("buttons", []) if b["id"] == bid and b.get("action")), None)
        if button is None:
            raise HTTPException(404)
        hidden = not button.get("shown", True)  # its ``when`` does not hold right now: it is not on the page, so it is not run either
        ctx = vehicle_ctx(conn, vehicle, "integrations")
        who = auth_web._acting_user(request, conn)
    back_page = ""  # the page the button sat on (a table row): the answer leads back to it - of this package, or of another one of this car (``back_addon``)
    if ROW_ID.fullmatch(form.get("back") or ""):
        owner = form.get("back_addon") if ROW_ID.fullmatch(form.get("back_addon") or "") else addon["addon_id"]
        with db.tx() as conn:
            found = pagemods.module(conn, vid, owner)
        if found and form["back"] in {p["id"] for p in found["pages"]}:
            back_page = f"/v/{vid}/pages/{owner}/{form['back']}"
    command = button.get("command")
    bad, target = (
        _unit_target(vid, form, command) if button.get("per_unit") and not hidden else (None, None)
    )  # the unit the person chose (clear_faults)
    if command == "clear_all" and not hidden:
        bad, target = _all_target(vid, form)
    session = diagsession.get(vid)
    if command and not hidden and session is not None:  # the person does something: the live connection stays open
        diagsession.acted(vid, addon["addon_id"])
    linked = session is not None and session["state"] == "connected" and session["addon"] == addon["addon_id"]
    live = any(
        b.get("command") == "connect" and b.get("shown", True) for b in addon["m"].get("buttons", [])
    )  # a plugin with a live connection RIGHT NOW (its button is on the page): its jobs run inside it
    needs_link = ("clear_all", "adapter_info", "readiness", "send", *(("clear_faults", "scan_unit") if live else ()))
    if not bad and not hidden and command in needs_link and not linked:
        bad = "addon.not_connected"
    if not bad and not hidden and linked:
        wanted_can = "quick" if command == "scan" and button.get("mode") == "quick" else command
        if wanted_can in diagsession.CAN and session["can"] is not None and wanted_can not in session["can"]:
            bad = "addon.button_when"  # the plugin said that this car cannot do it
    if command and button.get("dangerous") and form.get("confirmed") != "1" and not hidden and not bad:
        return _command_page(request, vid, aid, bid, target)  # nothing is sent before the person has said yes on that page
    if command == "send" and linked and not hidden and (form.get("line") or "").strip().lower() in ("hilfe", "help", "?"):
        say = i18n.translator(config.language())  # the help is written into the log itself; nothing goes to the plug
        diagsession.note(
            vid, "help", _terminal_help(vid, say, any(b.get("mode") == "quick" for b in addon["m"].get("buttons", [])), session["can"])
        )
        return go(request, f"/v/{vid}/security?tab=diagnosis")
    if not bad and not hidden and linked and session["busy"] and command in ("send", "adapter_info", "readiness"):
        bad = "addon.busy"  # nothing else goes to the plug while it reads or clears
    line = diagsession.read_only(form.get("line")) if command == "send" else None
    if command == "send" and not hidden and not bad and line is None:
        if linked:  # said in the terminal itself, where it was typed
            say = i18n.translator(config.language())
            diagsession.note(vid, "warn", say("dgs.typed_no", line=" ".join(str(form.get("line") or "").split())[:40]))
        bad = "dgs.not_allowed"
    limited = False
    if command and not bad and command != "disconnect":  # (letting go of the plug is never refused)
        now = time.monotonic()
        key = (
            (vid, "info") if command in ("adapter_info", "readiness") else (vid, "send") if command == "send" else vid
        )  # (reading the plug's own data takes no room from the others)
        recent = [t for t in _command_times.get(key, []) if now - t < COMMAND_WINDOW]
        limited = len(recent) >= (SEND_LIMIT if command == "send" else COMMAND_LIMIT)
        _command_times[key] = recent if limited else [*recent, now]
    if (
        command in SCANNING and not hidden and not bad
    ):  # a scan reads the control units, a clearing writes to one: with the ignition OFF the car does not answer (and wakes up its bus for nothing)
        with db.tx() as conn:
            off = status.ignition(status.rows(conn, vid)) is False
            car_ctx = scanlog.context(conn, vid)  # the state of the car at the moment of the request, for the request log (never raises)
    else:
        off, car_ctx = False, {}
    level = ""  # what the service says about its answer (``level`` in it): info, warn or error
    pressed = datetime.now(
        UTC
    )  # the moment of the request: what the service reports about the diagnosis from here on belongs to it - also what it says WHILE it answers (scans.progress)
    if hidden:
        ok, message = False, "addon.button_when"
    elif bad:
        ok, message = False, bad
    elif off:
        ok, message = False, "addon.clear_ignition" if command in addons.CLEARING else "addon.scan_ignition"
    elif limited:
        ok, message = False, "addon.button_rate"
    elif not addon["active"] or not pluginsvc.approved(addon):
        ok, message = False, "addon.button_off"
    elif command == "connect" and (
        need := diagsession.unmet(vid, addon["addon_id"])
    ):  # (the plugin said it cannot work now: the grey button)
        ok, message = False, "dgs.need_ignition" if need[0] == "ignition" else "dgs.need_adapter"
    elif command in ("scan", "scan_unit", *addons.CLEARING) and not diagsession.reserve(
        vid, "clear" if command in addons.CLEARING else "scan", addon["addon_id"]
    ):
        ok, message = False, "addon.busy"
    else:
        fresh_link = False
        if command in SCANNING:  # a connection that ended unseen has had its say now: it does not take the request made here with it
            diagsession.ended(vid)
        closing = diagsession.get(vid) if command == "disconnect" else None
        if command == "connect":
            before = diagsession.get(vid)
            fresh_link = diagsession.open_session(vid, addon["addon_id"]) != (before or {}).get("sid")
        if command == "disconnect":
            diagsession.close(vid)
        wiped, noted = [], {}  # the control units a clearing goes to, and what was noted about them before
        if command in addons.CLEARING and target:  # written down BEFORE the call: the new reading may arrive while the plugin still answers
            wiped = [u["id"] for u in target["units"]] if command == "clear_all" else [target["id"]]
            with db.tx() as conn:
                noted = scans.note_clearing(conn, vid, wiped, pressed)
        payload = {"vehicle": vid, "button": bid, "language": config.language()}
        if command:
            payload["command"] = command
        if closing and closing["addon"] == addon["addon_id"] and closing["state"] in diagsession.LIVE:
            payload["session"] = closing["sid"]  # which connection ends (it is closed here already)
        if (
            command
            and (now_open := diagsession.get(vid))
            and now_open["addon"] == addon["addon_id"]
            and now_open["state"] in diagsession.LIVE
        ):
            payload["session"] = now_open["sid"]
            label = i18n.translator(config.language())("dgs.pressed", what=button["label"])
            if command != "send":  # (the typed line itself shows as it goes to the plug)
                diagsession.said(vid, label)
        if command == "send":
            payload["line"] = line
        if command == "clear_all":  # every unit of the scan the person saw, with the number of codes each had
            payload["units"] = [{"unit": u["id"], "expect": u["n"]} for u in target["units"]]
        elif target:  # clear_faults: the control unit and how many codes the person saw - the plugin clears only when its own reading says the same; scan_unit: the unit only
            payload["unit"] = target["id"]
            if command == "clear_faults":
                payload["expect"] = target["n"]
        if ROW_ID.fullmatch(form.get("row") or ""):  # the row of a table the button sat on (``row_buttons``): the plugin says what it means
            payload["row"] = form["row"]
        if button.get("mode"):  # a scan: the quick one (the gateway only) or the full one
            payload["mode"] = button["mode"]
        wanted = float(button.get("timeout", 10.0))
        if command in SCANNING:  # (a quick report may arrive while the plugin still answers the press)
            with db.tx() as conn:
                before_ask = scans.mark(conn, vid)
        who_id = str(who["id"]) if who else "ha"
        if (
            form.get("inline") == "1"
        ):  # a button on a table row: the answer may carry a level (``info`` / ``warn`` / ``error``) for the small message
            ok, message, answer = await run_in_threadpool(  # (the service may take its time: not on the thread that serves every page)
                lambda: pluginsvc.ask(addon["id"], button["action"], payload, vid, who_id, timeout=wanted)
            )
            level = answer.get("level") if answer.get("level") in ("info", "warn", "error") else ""
        else:
            ok, message = await run_in_threadpool(
                lambda: pluginsvc.call(addon["id"], button["action"], payload, vid, who_id, timeout=wanted)
            )
        if not ok and message in ("not running", "no answer"):
            message = "addon.button_down"
        if not ok:  # nothing was taken on: the session is free again, a connection that never began is not shown
            if wiped:
                with db.tx() as conn:
                    scans.forget_clearing(conn, vid, wiped, noted)
            if command == "connect":
                if fresh_link:  # (a connection that was there before stays)
                    diagsession.close(vid)
            elif command in ("scan", "scan_unit", *addons.CLEARING):
                diagsession.release(vid, addon["addon_id"])
    if (
        command in SCANNING and not hidden and not bad
    ):  # the Diagnosis tab now waits for the NEWEST scan (scans.phase) - and the request goes into the log, a refused one too
        by_name = (who["username"] if who else None) or "system"  # (a person's login name, never a token)
        log_kind = {"clear_faults": "clear", "clear_all": "clear", "scan_unit": "unit"}.get(command) or (
            "quick" if button.get("mode") == "quick" else "full"
        )
        with db.tx() as conn:
            scans.phase(
                conn, vid, pressed
            )  # (an earlier request that ran out unseen is written down as it was, before the new one gives it up)
            rid = scanlog.request(
                conn,
                vid,
                log_kind,
                by_name,
                car_ctx,
                ok,
                i18n.translator("en")(message) if (message or "").startswith(("addon.", "dgs.")) else (message or ""),
                pressed,
            )
            if ok:
                scans.ask(conn, vid, "clear" if command in addons.CLEARING else "scan", pressed, rid, before_ask)
                if scans.answered(conn, vid, scans.asked(conn, vid)):  # (it is there already)
                    scanlog.finish(conn, vid, rid, "done", again=True)
    if command and not hidden and not bad:  # the trail: who sent which command to the car, and what came of it (in the log of the plugin)
        by = (who["username"] if who else None) or "Home Assistant"
        reason = (
            i18n.translator("en")(message) if (message or "").startswith(("addon.", "dgs.")) else (message or "")
        )  # (a key of ours says it in words; the log is English)
        outcome = "sent" if ok else f"failed - {reason[:120]}"
        shown_command = f"{command} ({target['id']})" if target else command  # (the unit is no secret: it says WHICH memory was cleared)
        with db.tx() as conn:
            connectors.app_log(
                conn,
                vid,
                addon["addon_id"],
                "warn" if button.get("dangerous") or not ok else "info",
                "app",
                f"command {shown_command} by {by}: {outcome}",
                mirror=f"command {shown_command}: {'sent' if ok else 'failed'}",  # (neither the person nor the text the service answered)
            )
    if command == "disconnect" and not hidden:  # the request that is still open ends with the connection
        with db.tx() as conn:
            if scans.unanswered(conn, vid):  # (what was already read stays on the page)
                scans.discard(conn, vid)
    if ok and command in (*SCANNING, *addons.SESSION) and not hidden and not bad:
        return go(
            request, f"/v/{vid}/security?tab=diagnosis" + (f"#unit-{target['id']}" if target and command != "clear_all" else "")
        )  # (a command for ONE control unit brings the person back to exactly that unit) no page in between: the Diagnosis tab says what happens next (it waits for the answer, scans.phase)
    if (
        form.get("inline") == "1"
    ):  # a button on a row of a table: the answer is a small message, the page stays where it is (app.js reads this)
        say = i18n.translator(config.language())
        text = say(message) if (message or "").startswith(("addon.", "dgs.")) else (message or "")
        return JSONResponse(
            {
                "ok": bool(ok),
                "message": text or say("addon.button_done" if ok else "addon.button_failed"),
                "level": level or ("info" if ok else "error"),
            },
            headers={"Cache-Control": "no-store"},
        )
    return render(
        request,
        "addon_button.html",
        **ctx,
        hide_hero=True,
        addon=addon,
        button=button,
        ok=ok,
        message=message,
        back_to=f"/v/{vid}/security?tab=diagnosis" if command in (*SCANNING, *addons.SESSION) else back_page or _manage(addon["kind"], vid),
    )


@app.post("/v/{vid}/plugins/{aid}/delete")
@app.post("/v/{vid}/integrations/{aid}/delete")
async def addons_delete(request: Request, vid: int, aid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        kind = addon["kind"] if addon else "integration"
        if addon:
            addons.remove(conn, addon)
    if addon and addons.needs_package(addon["m"]):
        await run_in_threadpool(
            pluginsvc.forget, addon
        )  # stops the service and deletes its data, environment, files and (when no other car uses it) its code
    events.changed()
    return go(request, _where(kind, vid), "addon.removed")


@app.get("/v/{vid}/plugins/{aid}/service")
@app.get("/v/{vid}/integrations/{aid}/service")
def service_page(request: Request, vid: int, aid: int):
    """The page where an administrator reads what a package will do (its service) or hand out (its files) and approves it - or takes the approval back."""
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        addon = addons.get(conn, vid, aid)
        if not addon or not addons.needs_package(addon["m"]):
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        service = pluginsvc.service_of(addon)
        addon = _with_service([addon])[0]
        code = []
        if service and addon.get("pkg_sha"):
            base = pluginsvc.pkg_dir(addon["addon_id"], addon["pkg_sha"])
            code = sorted(str(p.relative_to(base)) for p in base.rglob("*") if p.is_file())[:200]
        return render(
            request,
            "service_approve.html",
            **vehicle_ctx(conn, vehicle, "integrations"),
            hide_hero=True,
            addon=addon,
            service=service,
            files=code,
            pkg_files=assets.listing(addon, False, with_hidden=True),
            approved=pluginsvc.approved(addon),
            problems=pluginsvc.check_routes(conn, addon) if service else [],
            # one plain line per holder, however many addresses of it are in the way
            blocked=list(
                {(w["id"], w["car"]) if w else None: w for _, w in (pluginsvc.route_holders(conn, addon) if service else [])}.values()
            ),
            files_gone=restoresetup.files_missing(addon),
            may=_may_manage(request),
        )


@app.post("/v/{vid}/plugins/{aid}/debug")
@app.post("/v/{vid}/integrations/{aid}/debug")
async def addon_debug(request: Request, vid: int, aid: int):
    """The debug button of one plugin (works for a stopped one, too): more is noted for it until it is switched off again."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        days = int(form["days"]) if (form.get("days") or "").isdigit() else connectors.DEBUG_DEFAULT_DAYS
        connectors.set_plugin_debug(conn, vid, addon["addon_id"], form.get("on") == "1", days)
        where = _log_address(addon, vid) if form.get("back") == "logs" else _where(addon["kind"], vid)
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, where, "saved")


@app.post("/v/{vid}/plugins/{aid}/logs/clear")
@app.post("/v/{vid}/integrations/{aid}/logs/clear")
def addon_logs_clear(request: Request, vid: int, aid: int):
    """The bin of the log card: ONLY the log lines of this one plugin. Its data points, its raw data and the values of the car stay."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        connectors.delete_log_lines(conn, vid, addon["addon_id"])
        back = _log_address(addon, vid)
    return go(request, back, "deleted")


@app.post("/v/{vid}/plugins/{aid}/raw/clear")
@app.post("/v/{vid}/integrations/{aid}/raw/clear")
def addon_raw_clear(request: Request, vid: int, aid: int):
    """The bin of the raw data card: ONLY the raw data of this one plugin (what it sent last). The values of the car stay."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        rawdata.clear(conn, addon["id"])
        back = addonurl.of(addon, vid, "/settings")
    return go(request, back, "deleted")


def _download_text(text: str, name: str) -> Response:
    return Response(
        text,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


def _clear_part(request: Request, vid: int, aid: int, what: str):
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        if what == "points":
            connectors.delete_points(conn, vid, addon["addon_id"])
        else:
            connectors.delete_traffic(conn, vid, addon["addon_id"])
        back = _log_address(addon, vid)
    return go(request, back, "deleted")


@app.post("/v/{vid}/plugins/{aid}/points/clear")
@app.post("/v/{vid}/integrations/{aid}/points/clear")
def addon_points_clear(request: Request, vid: int, aid: int):
    """The bin of the data points card: ONLY the data points of this one plugin. Its log, its calls and the values of the car stay."""
    return _clear_part(request, vid, aid, "points")


@app.post("/v/{vid}/plugins/{aid}/traffic/clear")
@app.post("/v/{vid}/integrations/{aid}/traffic/clear")
def addon_traffic_clear(request: Request, vid: int, aid: int):
    """The bin of the traffic card: ONLY the watched calls of this one plugin. Its log, its data points and the values of the car stay."""
    return _clear_part(request, vid, aid, "traffic")


@app.post("/v/{vid}/plugins/{aid}/wipe")
@app.post("/v/{vid}/integrations/{aid}/wipe")
async def addon_wipe(request: Request, vid: int, aid: int):
    """The delete window of the log page: only the ticked parts (forget.PARTS) of this one plugin."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    parts = {part for part in forget.PARTS if form.get(part) == "1"}
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        back = _log_address(addon, vid)
        if not parts:
            return go(request, back, "addon.wipe_none")
        forget.wipe(conn, addon, parts)
    if "settings" in parts and pluginsvc.service_of(addon):
        await run_in_threadpool(pluginsvc.restart, addon["id"])  # settings.json is written again at the start
    events.changed()
    return go(request, back, "deleted")


@app.get("/v/{vid}/plugins/{aid}/points.txt")
@app.get("/v/{vid}/integrations/{aid}/points.txt")
def addon_points_text(request: Request, vid: int, aid: int):
    """The data points of one plugin as a plain text file (every name with its last value); only people who may manage packages."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        rows = connectors.read_state(conn, vid, addon["addon_id"])
    text = "\n".join(f"{regional.flog(r['ts'])}  {r['grp']}  {r['name']}  {r['value']}" for r in rows) + "\n"
    return _download_text(text, f"{addon['addon_id']}-points.txt")


@app.get("/v/{vid}/plugins/{aid}/traffic.txt")
@app.get("/v/{vid}/integrations/{aid}/traffic.txt")
def addon_traffic_text(request: Request, vid: int, aid: int):
    """The watched calls of one plugin as a plain text file; only people who may manage packages."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        rows = conn.execute(
            "SELECT ts, kind, method, path, status, bytes, ms, detail FROM vehicle_traffic WHERE vehicle_id = ? AND addon_id = ? ORDER BY id DESC LIMIT 1000",
            (vid, addon["addon_id"]),
        ).fetchall()
    text = (
        "\n".join(
            f"{regional.flog(r['ts'])}  {r['kind']}  {r['method']} {r['path']}  {r['status']}  {r['bytes']} B  {r['ms']} ms  {r['detail'] or ''}"
            for r in rows
        )
        + "\n"
    )
    return _download_text(text, f"{addon['addon_id']}-traffic.txt")


@app.get("/v/{vid}/plugins/{aid}/raw.txt")
@app.get("/v/{vid}/integrations/{aid}/raw.txt")
def addon_raw_text(request: Request, vid: int, aid: int):
    """The raw data of one plugin (what it sent last, field by field) as a text file, in JSON; only people who may manage packages."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        data = rawdata.read(conn, addon["id"])
    return _download_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", f"{addon['addon_id']}-raw.txt")


@app.post("/v/{vid}/plugins/{aid}/service/approve")
@app.post("/v/{vid}/integrations/{aid}/service/approve")
def service_approve(request: Request, vid: int, aid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        key = pluginsvc.approve(conn, addon)
    if key:
        return go(request, addonurl.of(addon, vid, "/service"), key)
    if pluginsvc.service_of(addon):
        pluginsvc.install_async(aid)
    events.changed()
    return go(request, _where(addon["kind"], vid), "svc.approved" if pluginsvc.service_of(addon) else "fil.approved")


@app.post("/v/{vid}/plugins/{aid}/refetch")
@app.post("/v/{vid}/integrations/{aid}/refetch")
def service_refetch(request: Request, vid: int, aid: int):
    """The files of an installed package are gone (a restore on another system): fetch them again from its source - exactly the package that was installed."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
    if addon is None:
        return go(request, f"/v/{vid}/plugins", "addon.err_id")
    key = restoresetup.refetch(vid, aid)
    if key is None:
        with db.tx() as conn:
            conn.execute("UPDATE vehicle_addons SET svc_error = NULL WHERE id = ?", (aid,))
        if addon["active"] and pluginsvc.service_of(addon) and pluginsvc.approved(addon):
            pluginsvc.install_async(aid)
        events.changed()
        return go(request, _where(addon["kind"], vid), "svc.refetched")
    return go(request, addonurl.of(addon, vid, "/service"), key)


@app.post("/v/{vid}/plugins/{aid}/service/revoke")
@app.post("/v/{vid}/integrations/{aid}/service/revoke")
def service_revoke(request: Request, vid: int, aid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        addon = addons.get(conn, vid, aid)
        if addon is None:
            return go(request, f"/v/{vid}/plugins", "addon.err_id")
        pluginsvc.revoke(conn, addon)
    pluginsvc.stop(addon["id"])
    events.changed()
    return go(request, _where(addon["kind"], vid), "saved")


_ = i18n


@app.post("/v/{vid}/modules/{key}")
async def vehicle_module(request: Request, vid: int, key: str):
    """Show or hide one built-in function for this vehicle only."""
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        try:
            modules.set_vehicle_enabled(conn, vid, key, form.get("enabled") == "1")
        except KeyError:
            return go(request, f"/v/{vehicle['slug']}/integrations", "err.choice")
        slug = vehicle["slug"]
    events.changed()
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, f"/v/{slug}/integrations", "saved")


@app.post("/v/{vid}/modules-group/{name}")
async def vehicle_module_group(request: Request, vid: int, name: str):
    """Show or hide a whole group of built-in functions (the Workshop) for this vehicle: all of them or none."""
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        try:
            modules.set_group_vehicle_enabled(conn, vid, name, form.get("enabled") == "1")
        except KeyError:
            return go(request, f"/v/{vehicle['slug']}/integrations", "err.choice")
        slug = vehicle["slug"]
    events.changed()
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, f"/v/{slug}/integrations", "saved")


# ------------------------------------------------------------------ debug: the one switch towards the vehicle + its log lines


@app.post("/v/{vid}/interval")
async def interval_set(request: Request, vid: int):
    """How often the plugins of a car are asked to report (Settings, Car)."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    with db.tx() as conn:
        slug = vehicle_or_404(conn, vid)["slug"]
        with contextlib.suppress(ValueError):  # not a number: unchanged
            connectors.set_interval(conn, vid, int(form.get("interval") or 0))
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, f"/settings/car?car={slug}#interval", "saved")


@app.get("/v/{vid}/debug")
def debug_old_address(request: Request, vid: int):
    """The old address of the page *Log data*."""
    with db.tx() as conn:
        slug = vehicle_or_404(conn, vid)["slug"]
    query = f"?{request.url.query}" if request.url.query else ""
    return RedirectResponse(f"{request.state.base}/v/{slug}/log{query}", status_code=303)


@app.get("/v/{vid}/log")
def debug_page(request: Request, vid: int):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        plugin = request.query_params.get("plugin", "")
        one = next((a for a in addons.list_for(conn, vid) if a["addon_id"] == plugin), None) if plugin else None
        if one:  # the log of one plugin has its own page
            return RedirectResponse(f"{request.state.base}{f'/v/{vehicle["slug"]}/log/{one["addon_id"]}'}", status_code=303)
        lines = conn.execute(
            "SELECT ts, level, source, message FROM vehicle_logs WHERE vehicle_id = ?"
            + (" AND addon_id = ?" if plugin else "")
            + " ORDER BY id DESC LIMIT 300",
            (vid, plugin) if plugin else (vid,),
        ).fetchall()
        log_tabs = _log_tabs(conn, vid)  # every one, so a plugin without lines still has its tab
        own_tab = {p["addon_id"] for p in log_tabs}
        others = (
            [] if plugin else sorted(own_tab)
        )  # (their calls stand on their own tab; left out BEFORE the limit, so they push nothing out)
        traffic = conn.execute(
            "SELECT ts, kind, method, path, status, bytes, ms, detail, addon_id FROM vehicle_traffic WHERE vehicle_id = ?"
            + (" AND addon_id = ?" if plugin else "")
            + (f" AND COALESCE(addon_id, '') NOT IN ({','.join('?' * len(others))})" if others else "")
            + " ORDER BY id DESC LIMIT 150",
            (vid, plugin) if plugin else (vid, *others),
        ).fetchall()
        may = _may_manage(request)  # as on the log page of a plugin: a guest sees the names of the signals, not what is in them
        signals = connectors.read_signals(conn, vid)
        if not may:
            signals = {name: {**s, "value": ""} for name, s in signals.items()}
        return render(
            request,
            "debug.html",
            **vehicle_ctx(conn, vehicle, "integrations"),
            hide_hero=True,
            debug_on=connectors.debug_enabled(conn, vid),
            lines=lines,
            keep=connectors.log_keep(conn, vid),
            keep_days=connectors.log_days(conn, vid),
            log_count=conn.execute("SELECT COUNT(*) FROM vehicle_logs WHERE vehicle_id = ?", (vid,)).fetchone()[0],
            log_max=connectors.log_keep(conn, vid)
            * max(
                1,
                len(
                    own_tab
                    | {r["addon_id"] for r in conn.execute("SELECT DISTINCT addon_id FROM vehicle_logs WHERE vehicle_id = ?", (vid,))}
                ),
            ),
            log_tabs=log_tabs,
            traffic=traffic,
            plugin=plugin,
            signals=signals,
            may=may,
            event_count=conn.execute("SELECT COUNT(*) FROM vehicle_events WHERE vehicle_id = ?", (vid,)).fetchone()[0],
            track_points=conn.execute("SELECT COUNT(*) FROM vehicle_track WHERE vehicle_id = ?", (vid,)).fetchone()[0],
        )


@app.get("/v/{vid}/addons/{aid}/log")
def addon_log_page(request: Request, vid: int, aid: int):
    """The old address of the log."""
    return _to_log(request, vid, aid)


@app.post("/v/{vid}/debug")
async def debug_switch(request: Request, vid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        connectors.set_debug(conn, vid, form.get("on") == "1")
    events.changed()
    return go(request, f"/v/{vid}/log", "saved")


@app.post("/v/{vid}/log/limits")
async def log_limits(request: Request, vid: int):
    """How many log lines are kept per plugin and for how long - for this car, chosen under Settings, Car."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    form = await form_dict(request)
    with db.tx() as conn:
        slug = vehicle_or_404(conn, vid)["slug"]
        for field, save in (("lines", connectors.set_log_keep), ("days", connectors.set_log_days)):
            if str(form.get(field) or "").isdigit():
                save(conn, vid, int(form[field]))
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, f"/settings/car?car={slug}#log-settings", "saved")


@app.get("/v/{vid}/signals.txt")
def signals_file(request: Request, vid: int):
    """The raw signals of the car as a text file, for who may manage it."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        slug = vehicle_or_404(conn, vid)["slug"]
        got = connectors.read_signals(conn, vid)
    return _download_text("".join(f"{s['updated']}  {name} = {s['value']}\n" for name, s in got.items()), f"{slug}-signals.txt")


@app.post("/v/{vid}/log/signals/clear")
def signals_clear(request: Request, vid: int):
    """Leeren of the card "raw signals of the car": only those. The values of the car stay; a signal comes back when it is sent again."""
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        conn.execute("DELETE FROM vehicle_signals WHERE vehicle_id = ?", (vid,))
    return go(request, f"/v/{vid}/log", "deleted")


@app.post("/v/{vid}/debug/clear")
async def debug_clear(request: Request, vid: int):
    if (denied := _guard(request, vid)) is not None:
        return denied
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        form = await form_dict(request)
        plugin = form.get("plugin") or ""
        connectors.clear_history(conn, vid, plugin)
    return go(request, f"/v/{vid}/log" + (f"?plugin={plugin}" if plugin else ""), "deleted")
