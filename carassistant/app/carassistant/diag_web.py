"""The diagnosis report in the settings of the system (docs/diagnosis.md): the switch, a look at the report, the download, the deletion of what was recorded.

Only an administrator reaches any of it (``auth_web.ADMIN_ONLY``): the report holds the doings of every car of the app, cleaned, but still all of them."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import PlainTextResponse, Response
from starlette.concurrency import run_in_threadpool

from . import db, diag, diagreport
from .connectors_web import _may_manage
from .web import app, form_dict, go, render

BACK = "/settings/system#diagnosis"


def _minutes(request: Request) -> int:
    value = request.query_params.get("minutes", "")
    return int(value) if value.isdigit() and int(value) in diag.WINDOWS else 360


@app.post("/settings/diagnosis")
async def diagnosis_switch(request: Request):
    """The switch of the recording. Switching it off keeps what was recorded until it is deleted or its 48 hours are over."""
    if not _may_manage(request):
        return go(request, BACK, "acct.need_admin")
    form = await form_dict(request)
    with db.tx() as conn:
        db.set_setting(conn, diag.SETTING, "1" if form.get("on") else "0")
    diag.forget()
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, BACK, "saved")


@app.get("/settings/diagnosis")
async def diagnosis_view(request: Request):
    """The report as a page: the person reads what would be downloaded before it is downloaded."""
    if not _may_manage(request):
        return go(request, BACK, "acct.need_admin")
    minutes = _minutes(request)
    text = await run_in_threadpool(diagreport.build, minutes)
    choices = diag.window_choices()
    return render(
        request,
        "diagnosis.html",
        report=text,
        minutes=minutes,
        window_label=dict(choices)[minutes],
        windows=choices,
        back_to="/settings/system",
        tab=None,
        v=None,
    )


@app.get("/settings/diagnosis.txt")
async def diagnosis_download(request: Request):
    """The report as a text file. Built when it is asked for; nothing is kept of it."""
    if not _may_manage(request):
        return go(request, BACK, "acct.need_admin")
    text = await run_in_threadpool(diagreport.build, _minutes(request))
    return PlainTextResponse(
        text,
        headers={"Content-Disposition": 'attachment; filename="car-assistant-diagnosis.txt"', "Cache-Control": "no-store"},
    )


@app.post("/settings/diagnosis/clear")
async def diagnosis_clear(request: Request):
    """Forget everything that was recorded."""
    if not _may_manage(request):
        return go(request, BACK, "acct.need_admin")
    await run_in_threadpool(diag.clear)
    return go(request, BACK, "saved")
