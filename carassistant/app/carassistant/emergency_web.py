"""Pages of the integration *Breakdown & accident*: the emergency card (page, image, PDF) and the checklists. The pages ``contacts`` and ``records`` are ordinary
pages of the package (``pagemods_web.py``); the pages of the kinds ``emergency`` and ``checklist`` are drawn here, from the data of the car. The engine is in
``emergency.py``. Nothing of it exists for a car that has not installed the integration."""

from __future__ import annotations

from fastapi import HTTPException
from fastapi.responses import Response

from . import addonurl, config, db, emergency, i18n, navigation, pagemods, rights
from .web import Request, app, go, render, vehicle_ctx, vehicle_or_404


def _file_name(vehicle, ext: str) -> str:
    stem = "".join(ch if ch.isalnum() else "-" for ch in (vehicle["plate"] or vehicle["name"] or "car")).strip("-").lower() or "car"
    return f"emergency-card-{stem}.{ext}"


def _page_of_kind(mod: dict | None, page_id: str, kind: str) -> dict | None:
    page = pagemods.page_of(mod, page_id) if mod else None
    return page if page and page.get("kind") == kind else None


def show(request: Request, conn, vehicle, mod: dict, page: dict, tabs: list[dict] | None, manage: list[dict] | tuple = ()):
    """The page of the kind ``emergency`` (the card) or ``checklist`` of an installed integration."""
    lang = config.language()
    t = i18n.translator(lang)
    vid = vehicle["id"]
    chosen = emergency.settings(conn, vid, mod, lang)
    common = {
        **vehicle_ctx(conn, vehicle, navigation.X + mod["addon_id"]),
        "hide_hero": True,
        "mod": mod,
        "page": page,
        "section_tabs": tabs,
        "manage": manage,
        "chosen": chosen,
        "tel": emergency.tel,
        "pages_base": f"/v/{vehicle['slug']}/pages/{mod['addon_id']}",
        "settings_href": addonurl.path("integration", vehicle["slug"], chosen["pk"], "/settings")
        if chosen["pk"] and rights.is_admin(request)
        else "",  # (the settings of an integration are an administrator's)
    }
    if page["kind"] == "emergency":
        return render(
            request,
            "emergency.html",
            **common,
            card=emergency.card(conn, vehicle, mod, t, lang),
            ready=emergency.readiness(conn, vehicle, mod),
            has_contacts_page=any(p["id"] == emergency.CONTACTS for p in mod["pages"]),
        )
    lists = emergency.checklists(conn, vehicle, mod, lang)
    region = emergency.pack(mod, chosen["region"])
    show_key = request.query_params.get("show", "")
    return render(
        request,
        "emergency_checklist.html",
        **common,
        lists=lists,
        current=next((x for x in lists if x["key"] == show_key), lists[0] if lists else None),
        region_name=emergency.say(region["name"], lang),
        region_note=emergency.say(region["note"], lang),
        numbers=[{"label": emergency.say(n.get("label"), lang), "number": str(n.get("number", ""))} for n in region["numbers"]],
        has_records_page=any(p["id"] == "records" for p in mod["pages"]),
        card_page=next((p["id"] for p in mod["pages"] if p.get("kind") == "emergency"), None),
    )


def _ready_card(request: Request, vid: int, addon_id: str, page_id: str):
    """The card as data - or a way back to the page that says what is missing (a card with holes in it is not handed out)."""
    lang = config.language()
    t = i18n.translator(lang)
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        mod = pagemods.module(conn, vid, addon_id)
        if _page_of_kind(mod, page_id, "emergency") is None:
            raise HTTPException(404)
        if not emergency.readiness(conn, vehicle, mod)["ok"]:
            return None, vehicle, go(request, f"/v/{vehicle['slug']}/pages/{addon_id}/{page_id}", "em.err_not_ready")
        return emergency.card(conn, vehicle, mod, t, lang), vehicle, None


@app.get("/v/{vid}/pages/{addon_id}/{page_id}/card.png")
def emergency_png(request: Request, vid: int, addon_id: str, page_id: str):
    card, vehicle, back = _ready_card(request, vid, addon_id, page_id)
    if back is not None:
        return back
    body = emergency.png(card, i18n.translator(config.language()))
    return Response(
        body,
        media_type="image/png",
        headers={"Content-Disposition": f'inline; filename="{_file_name(vehicle, "png")}"', "Cache-Control": "no-store"},
    )


@app.get("/v/{vid}/pages/{addon_id}/{page_id}/card.pdf")
def emergency_pdf(request: Request, vid: int, addon_id: str, page_id: str):
    card, vehicle, back = _ready_card(request, vid, addon_id, page_id)
    if back is not None:
        return back
    try:
        body = emergency.pdf(card, i18n.translator(config.language()))
    except Exception as exc:  # a PDF library or a font that does not work must not become a white page
        raise HTTPException(500, "pdf") from exc
    return Response(
        body,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{_file_name(vehicle, "pdf")}"', "Cache-Control": "no-store"},
    )
