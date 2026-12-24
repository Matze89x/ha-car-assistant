"""Routes of the Home Assistant plugin (habridge.py): save the bindings, say what an entity would deliver while the person types, find entities to
choose from. The page itself is the settings page of the plugin (addons_web.py ``_settings_page``). Everything here is for administrators: the
entities of Home Assistant are the system's, not the car's."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from . import addons, addonurl, config, db, events, ha, habridge, habridge_rows, halive, i18n
from . import habridge_slots as cat
from .connectors_web import _may_manage
from .web import app, form_dict, go, render, vehicle_or_404


def _bridge(vid: int, aid: int) -> dict | None:
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
        addon = addons.get(conn, vid, aid)
    return addon if addon is not None and addon["m"].get("bridge") else None


def _refused(request: Request) -> JSONResponse | None:
    return None if _may_manage(request) else JSONResponse({"ok": False, "error": "admin"}, status_code=403)


@app.post("/v/{vid}/plugins/{aid}/bridge")
@app.post("/v/{vid}/integrations/{aid}/bridge")
async def bridge_save(request: Request, vid: int, aid: int):
    """Save the entities the page chose. Nothing is saved while anything is wrong; a plugin that holds an interface the choice needs is named."""
    ajax = request.headers.get("x-requested-with") == "fetch"
    if not _may_manage(request):
        return (
            JSONResponse({"ok": False, "error": "admin"}, status_code=403)
            if ajax
            else go(request, f"/v/{vid}/integrations", "acct.need_admin")
        )
    addon = _bridge(vid, aid)
    if addon is None:
        return go(request, f"/v/{vid}/plugins", "addon.err_id")
    form = await form_dict(request)
    states = await run_in_threadpool(ha.all_states)
    if (
        str(form.get("auto") or "") == "1"
    ):  # the page saves by itself (a switch, a chosen sensor): what is not finished says nothing and waits
        with db.tx() as conn:
            changed = habridge.autosave(conn, addon, form, states)
        if changed:
            habridge.request_run(addon["id"])  # read at once, send everything
            events.changed()
        return JSONResponse({"ok": True, "saved": changed})
    with db.tx() as conn:
        errors, taken = habridge.save(conn, addon, form, states)
    t = i18n.translator(config.language())
    if errors or taken:
        said = {field: t(why) for field, why in errors.items()}
        if ajax:
            return JSONResponse({"ok": False, "errors": said, "taken": taken}, status_code=422)
        typed = habridge.typed_rows(form, addon["m"])
        slots = frozenset(field.split(".")[1] if field.startswith("l.") else field.split(".")[-1] for field in errors if field != "_")
        from . import addons_web  # (loaded by now; importing it at the top would be a circle: addons_web -> web -> this module)

        return addons_web._settings_page(
            request, vid, addon, addon["vals"], {}, 400, hb_typed=typed, hb_errors=said, hb_taken=taken, hb_slots=slots
        )
    habridge.request_run(addon["id"])  # read at once, send everything
    events.changed()
    if ajax:
        return JSONResponse({"ok": True})
    return go(request, addonurl.of(addon, vid, "/settings"), "saved")


@app.post("/v/{vid}/plugins/{aid}/bridge/preview")
@app.post("/v/{vid}/integrations/{aid}/bridge/preview")
async def bridge_preview(request: Request, vid: int, aid: int):
    """What each entity on the page would deliver right now - the answer for the status lines (while typing, and every few seconds)."""
    if (denied := _refused(request)) is not None:
        return denied
    addon = _bridge(vid, aid)
    if addon is None:
        return JSONResponse({"ok": False, "error": "gone"}, status_code=404)
    form = await form_dict(request)
    states = await run_in_threadpool(ha.all_states)
    t = i18n.translator(config.language())
    rows = habridge.preview(form, addon["m"], states, t)
    with db.tx() as conn:
        held = habridge.claims.owners(conn, addon["vehicle_id"])
        trip = habridge.trip_status(conn, addon, habridge.bindings(conn, addon["id"]), states, t)  # (about the plugin as it is saved)
    return JSONResponse(
        {
            "ok": True,
            "ha": states is not None,
            "rows": rows,
            "taken": {f: h["name"] for f, h in held.items() if h["pk"] != addon["id"]},
            "trip": trip,
        }
    )


@app.get("/v/{vid}/plugins/{aid}/bridge/entities")
@app.get("/v/{vid}/integrations/{aid}/bridge/entities")
def bridge_entities(request: Request, vid: int, aid: int, slot: str = "", q: str = "", all: int = 0):
    """The entities of Home Assistant to choose from for one interface: the likeliest first (the right kind, a fitting class or unit, the words typed)."""
    if (denied := _refused(request)) is not None:
        return denied
    addon = _bridge(vid, aid)
    found = cat.BY_KEY.get(slot)
    if addon is None or (slot and found is None):
        return JSONResponse({"ok": False, "error": "gone"}, status_code=404)
    states = ha.all_states()
    if states is None:
        return JSONResponse({"ok": True, "ha": False, "entities": []})
    if found is None:  # a new row: the entity comes before the channel
        return JSONResponse({"ok": True, "ha": True, "entities": habridge_rows.entities(states, q[:80], context=halive.registry())})
    return JSONResponse({"ok": True, "ha": True, "entities": habridge.suggest(found, q[:80], bool(all), states, context=halive.registry())})


@app.get("/v/{vid}/plugins/{aid}/bridge/attributes")
@app.get("/v/{vid}/integrations/{aid}/bridge/attributes")
def bridge_attributes(request: Request, vid: int, aid: int, entity: str = "", q: str = ""):
    """The attributes of ONE entity of Home Assistant that a row can read instead of its state, with what each says now (the list under the field Attribute)."""
    if (denied := _refused(request)) is not None:
        return denied
    if _bridge(vid, aid) is None:
        return JSONResponse({"ok": False, "error": "gone"}, status_code=404)
    states = ha.all_states()
    if states is None:
        return JSONResponse({"ok": True, "ha": False, "attributes": []})
    return JSONResponse({"ok": True, "ha": True, "attributes": habridge.attributes_of(states.get(entity.strip()[:120]), q[:80])})


# ------------------------------------------------------------------ one row at a time (habridge_rows.py)


def _changed(addon: dict) -> None:
    habridge.request_run(addon["id"])  # read at once, send everything
    events.changed()


@app.post("/v/{vid}/plugins/{aid}/bridge/row")
@app.post("/v/{vid}/integrations/{aid}/bridge/row")
async def bridge_row_save(request: Request, vid: int, aid: int):
    if (denied := _refused(request)) is not None:
        return denied
    addon = _bridge(vid, aid)
    if addon is None:
        return JSONResponse({"ok": False, "error": "gone"}, status_code=404)
    form = await form_dict(request)
    states = await run_in_threadpool(ha.all_states)
    with db.tx() as conn:
        key, errors, taken = habridge_rows.save(conn, addon, form, states)
    if errors or taken:
        t = i18n.translator(config.language())
        said = {field: t(why) for field, why in errors.items()}
        if taken:
            said["channel"] = t("hab.taken", name=", ".join(sorted(set(taken.values()))))
        return JSONResponse({"ok": False, "errors": said}, status_code=422)
    _changed(addon)
    return JSONResponse({"ok": True, "row": key})


@app.post("/v/{vid}/plugins/{aid}/bridge/row/delete")
@app.post("/v/{vid}/integrations/{aid}/bridge/row/delete")
async def bridge_row_delete(request: Request, vid: int, aid: int):
    if (denied := _refused(request)) is not None:
        return denied
    addon = _bridge(vid, aid)
    if addon is None:
        return JSONResponse({"ok": False, "error": "gone"}, status_code=404)
    form = await form_dict(request)
    with db.tx() as conn:
        gone = habridge_rows.delete(conn, addon, str(form.get("old") or ""))
    if gone:
        _changed(addon)
    return JSONResponse({"ok": True, "deleted": gone})


@app.post("/v/{vid}/plugins/{aid}/bridge/row/preview")
@app.post("/v/{vid}/integrations/{aid}/bridge/row/preview")
async def bridge_row_preview(request: Request, vid: int, aid: int):
    """What the row being written says right now: the value of the entity, what comes out of it, and what is still missing before it can be saved."""
    if (denied := _refused(request)) is not None:
        return denied
    addon = _bridge(vid, aid)
    if addon is None:
        return JSONResponse({"ok": False, "error": "gone"}, status_code=404)
    form = await form_dict(request)
    states = await run_in_threadpool(habridge.page_states)
    t = i18n.translator(config.language())
    with db.tx() as conn:
        key, binding, errors, taken = habridge_rows.check(conn, addon, form, states)
    entity = str(form.get("entity") or "").strip().lower()
    slot, part = habridge.split(key)
    result = {"level": "idle", "text": "", "from": ""}
    if binding and slot is not None and "entity" not in errors and "jinja" not in errors:
        result = habridge.describe(slot, habridge.read(slot, entity, binding["options"], states, part), t)
    wrong = next((t(errors[f]) for f in ("name", "entity", "jinja", "options", "channel") if f in errors), "")
    if not wrong and taken:
        wrong = t("hab.taken", name=", ".join(sorted(set(taken.values()))))
    return JSONResponse(
        {
            "ok": True,
            "ha": states is not None,
            "raw": habridge_rows.raw_of(entity, str(form.get("attribute") or "").strip(), states),
            "attrs": habridge_rows.attribute_names(entity, states),
            "result": result,
            "wrong": wrong,
        }
    )


@app.get("/v/{vid}/plugins/{aid}/bridge/row/options")
@app.get("/v/{vid}/integrations/{aid}/bridge/row/options")
def bridge_row_options(request: Request, vid: int, aid: int, channel: str = ""):
    """The fields under *More options* for one channel (a new row, or a row that changes its channel)."""
    if (denied := _refused(request)) is not None:
        return denied
    addon = _bridge(vid, aid)
    slot = habridge.split("warnings.x" if channel == habridge_rows.WARNING_NEW else channel)[0]
    if addon is None or slot is None:
        return JSONResponse({"ok": False, "error": "gone"}, status_code=404)
    blank = {"entity": "", "opts": {}, "yes": "", "words": {}}
    return render(request, "_habridge_opts.html", slot=habridge_rows.options_of(slot), row=blank, uid=f"o-{slot.key}")


@app.get("/v/{vid}/plugins/{aid}/bridge/rows")
@app.get("/v/{vid}/integrations/{aid}/bridge/rows")
def bridge_rows_state(request: Request, vid: int, aid: int):
    """What every saved row says right now (the closed rows of the page)."""
    if (denied := _refused(request)) is not None:
        return denied
    addon = _bridge(vid, aid)
    if addon is None:
        return JSONResponse({"ok": False, "error": "gone"}, status_code=404)
    states = habridge.page_states()
    t = i18n.translator(config.language())
    with db.tx() as conn:
        found = {r["key"]: r["status"] for r in habridge_rows.rows(conn, addon, states, t)}
        trip = habridge.trip_status(conn, addon, habridge.bindings(conn, addon["id"]), states, t)
    return JSONResponse({"ok": True, "ha": states is not None, "rows": found, "trip": trip})


@app.post("/v/{vid}/plugins/{aid}/bridge/every")
@app.post("/v/{vid}/integrations/{aid}/bridge/every")
async def bridge_every(request: Request, vid: int, aid: int):
    if (denied := _refused(request)) is not None:
        return denied
    addon = _bridge(vid, aid)
    if addon is None:
        return JSONResponse({"ok": False, "error": "gone"}, status_code=404)
    form = await form_dict(request)
    with db.tx() as conn:
        saved = habridge_rows.interval(conn, addon, str(form.get("every") or ""))
    if saved:
        _changed(addon)
    return JSONResponse({"ok": saved}, status_code=200 if saved else 422)
