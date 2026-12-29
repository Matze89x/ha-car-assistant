"""The further figures of the soot filter's tile (they stand in and under its drawing)."""

from __future__ import annotations

from tests.test_web import create_vehicle, slug

from carassistant import db


def _say(vid: int, **values) -> None:
    with db.tx() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?, ?, ?, '2026-12-23T10:00:00+00:00')",
                (vid, key, str(value)),
            )


def test_the_soot_filter_shows_the_further_figures_only_in_detail(client):  # they stand in and under its drawing
    vid = create_vehicle(client, fuel="diesel")
    _say(vid, dpf_soot_g=12, dpf_temp_before_c=412, dpf_pressure_hpa=31)
    home = client.get(f"/v/{slug(vid)}").text
    block = home[home.index('<div class="dpf-fig wd-lv3') :]  # (the drawing of the filter, detailed level only)
    assert "412 °C" in block and "31 hPa" in block and block.index("412 °C") < block.index("31 hPa")
