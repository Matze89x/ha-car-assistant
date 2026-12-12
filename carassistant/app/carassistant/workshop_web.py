"""The plugin workshop (workshop.py): the page and the route that draws a piece of it. Only for people who may manage the app; nothing is written."""

from __future__ import annotations

from fastapi import HTTPException, Request
from fastapi.responses import HTMLResponse

from . import config, db, i18n, workshop
from . import icons as icon_set
from .connectors_web import _may_manage
from .web import app, render, templates, vehicle_ctx, vehicle_or_404

EXAMPLE_NAMES = (("minimal", "ws.ex_minimal"), ("tabs", "ws.ex_tabs"), ("items", "ws.ex_items"), ("status", "ws.ex_status"))


@app.get("/v/{vid}/workshop")
def workshop_page(request: Request, vid: int):
    if not _may_manage(request):
        raise HTTPException(403)
    t = i18n.translator(config.language())
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        ctx = vehicle_ctx(conn, vehicle, "integrations")
    first = workshop.example_text("minimal")
    return render(
        request,
        "workshop.html",
        **ctx,
        hide_hero=True,
        examples=[(k, t(label)) for k, label in EXAMPLE_NAMES],
        example_texts={k: workshop.example_text(k) for k, _label in EXAMPLE_NAMES},
        first=first,
        initial=workshop.preview(first, config.language()),
    )


@app.post("/v/{vid}/workshop/preview")
async def workshop_preview(request: Request, vid: int):
    """The text of the editor in, the drawn settings out (a piece of a page; every text escaped by the template)."""
    if not _may_manage(request):
        raise HTTPException(403)
    raw = await request.body()
    if len(raw) > workshop.MAX_TEXT * 4:  # (a text of 100 000 characters is at most 400 000 bytes)
        raise HTTPException(413)
    with db.tx() as conn:
        vehicle_or_404(conn, vid)
    lang = config.language()
    page = templates.get_template("_workshop_preview.html").render(
        r=workshop.preview(raw.decode("utf-8", "replace"), lang),
        _=i18n.translator(lang),
        icons=icon_set.ICONS,
        base=request.state.base if hasattr(request.state, "base") else "",
    )
    return HTMLResponse(page, headers={"Cache-Control": "no-store"})
