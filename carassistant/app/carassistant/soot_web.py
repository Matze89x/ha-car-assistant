"""The page of the soot filter of a DIESEL car (``/v/<car>/soot``, opened by the tile on the dashboard): what the car reports now, what the values mean and the limits
the person wrote into the widget settings. A mirror of what the car says, never a diagnosis (``soot.py``)."""

from __future__ import annotations

from fastapi import Request

from . import cardata, config, db, energy, i18n, soot
from . import status as vehicle_status
from . import widgets as home_widgets
from .web import app, render, vehicle_ctx, vehicle_or_404


@app.get("/v/{vid}/soot")
def soot_page(request: Request, vid: int):
    with db.tx() as conn:
        vehicle = vehicle_or_404(conn, vid)
        layout = home_widgets.layout(conn, vehicle["id"])
        opts = next((w.opts for w in layout if w.key == "dpf"), {})
        live = vehicle_status.rows(conn, vehicle["id"])
        report = soot.report(live, opts, soot.regens(conn, vehicle["id"]))
        report["more"] = cardata.pick(live, i18n.translator(config.language()), soot.MORE)  # (temperatures, pressure, fuel)
        return render(
            request,
            "soot_page.html",
            **vehicle_ctx(conn, vehicle, "more"),
            d=report,
            diesel=energy.has(vehicle, "diesel"),
        )
