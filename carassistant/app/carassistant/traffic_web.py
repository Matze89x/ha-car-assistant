"""The window *Data traffic* under About (``/about/data``): the data of everything that passes the app - every plugin, every car, the app itself - and the request log.

Reading is for everybody who may open About; the switch of the request log and its deletion are for administrators (``auth_web.ADMIN_ONLY``). Nothing here leaves the app."""

from __future__ import annotations

from fastapi import Request
from fastapi.responses import Response

from . import config, db, i18n, traffic, traffic_view, units
from .web import app, fnum, form_dict, go, render


def _may_manage(request: Request) -> bool:
    from .connectors_web import _may_manage as may  # (late: this module is loaded while connectors_web may still be loading)

    return may(request)


BACK = "/about"
URL = "/about/data"


def _int(value: object, default: int = 1) -> int:
    text = str(value or "")
    return int(text) if text.isdigit() and len(text) < 7 else default


def tabs_for(tab: str, period: str, t) -> list[dict]:
    """The tab bar of the window (the shape of ``nav_web.section_tabs``): the period stays when a tab is changed."""
    return [
        {"key": k, "href": f"{URL}?tab={k}&p={period}", "title": t(title), "on": k == tab, "icon": icon, "fold": True}
        for k, icon, title in traffic_view.TABS
    ]


@app.get(URL)
def data_window(request: Request):
    q = request.query_params
    tab = q.get("tab", "overview")
    period = traffic_view.clean_period(q.get("p"))
    t = i18n.translator(config.language())
    with db.tx() as conn:
        model = traffic_view.window(
            conn, tab, period, _int(q.get("page")), fnum, t, units.of(), plugin=(q.get("plugin") or "")[:80], status=q.get("status", "")
        )
    return render(
        request,
        "about_data.html",
        tab=None,
        v=None,
        back_to=BACK,
        section_tabs=tabs_for(model["tab"], period, t),
        periods=PERIOD_WORDS,
        can_manage=_may_manage(request),
        statuses=list(traffic_view.STATUS_WORDS.items()),
        m=model,
    )


PERIOD_WORDS = (("day", "abt.p_day"), ("7", "abt.p_7"), ("30", "abt.p_30"), ("month", "abt.p_month"))


@app.post(URL + "/log")
async def log_switch(request: Request):
    """The switch of the request log (a server setting, on until it is switched off). What was logged stays until it is deleted or its 3 days are over."""
    if not _may_manage(request):
        return go(request, URL + "?tab=requests", "acct.need_admin")
    form = await form_dict(request)
    with db.tx() as conn:
        db.set_setting(conn, traffic.LOG_SETTING, "1" if form.get("on") else "0")
    if form.get("ajax"):
        return Response(status_code=204)
    return go(request, URL + "?tab=requests", "saved")


@app.post(URL + "/log/clear")
async def log_clear(request: Request):
    """Delete the request log (the counters stay)."""
    if not _may_manage(request):
        return go(request, URL + "?tab=requests", "acct.need_admin")
    with db.tx() as conn:
        traffic.clear_log(conn)
    return go(request, URL + "?tab=requests", "abt.cleared")
