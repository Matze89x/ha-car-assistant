"""The tile *Engine and gearbox* of Home (``cardata.powertrain``) and the further figures of the soot filter's tile: only what the car reports, the most wanted
first, more of it with more detail."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from tests.test_web import create_vehicle, slug

from carassistant import cardata, config, db, i18n, widgets


def _say(vid: int, **values) -> None:
    with db.tx() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?, ?, ?, '2026-12-23T10:00:00+00:00')",
                (vid, key, str(value)),
            )


def test_the_rows_come_in_their_order_and_in_three_levels(monkeypatch):
    monkeypatch.setattr(config, "language", lambda: "en")
    live = {k: (v, None) for k, v in (("exhaust_temp_c", "310"), ("gear", "-1"), ("gearbox_oil_temp_c", "68"), ("engine_rpm", "1830"))}
    rows = cardata.powertrain(live, i18n.translator("en"))
    assert [(r["id"], r["value"], r["level"]) for r in rows] == [
        ("gearbox_oil_temp_c", "68 °C", 1),
        ("gear", "R", 1),
        ("engine_rpm", "1830 rpm", 2),
        ("exhaust_temp_c", "310 °C", 2),
    ]
    assert cardata.powertrain({"speed_kmh": ("50", None)}, i18n.translator("en")) == []
    off = cardata.powertrain({**live, "ignition": ("off", None)}, i18n.translator("en"))  # parked: no gear and no engine speed
    assert [r["id"] for r in off] == ["gearbox_oil_temp_c", "exhaust_temp_c"]
    long_ago = datetime.now(UTC) - timedelta(days=3)  # silent for days: its last gear and engine speed are not shown either
    silent = cardata.powertrain({k: (v, long_ago) for k, (v, _) in {**live, "ignition": ("on", None)}.items()}, i18n.translator("en"))
    assert [r["id"] for r in silent] == ["gearbox_oil_temp_c", "exhaust_temp_c"]


def test_the_tile_is_there_only_with_a_value(client):
    vid = create_vehicle(client)
    assert widgets.BY_KEY["powertrain"].options == widgets.LEVELS
    home = client.get(f"/v/{slug(vid)}").text
    assert "Engine and gearbox" not in home
    _say(vid, gearbox_oil_temp_c=68, gear=4)
    home = client.get(f"/v/{slug(vid)}").text
    assert "Engine and gearbox" in home and "Gearbox oil</span>" in home and "68 °C" in home


def test_the_soot_filter_shows_the_further_figures_only_in_detail(client):  # they stand in and under its drawing
    vid = create_vehicle(client, fuel="diesel")
    _say(vid, dpf_soot_g=12, dpf_temp_before_c=412, dpf_pressure_hpa=31)
    home = client.get(f"/v/{slug(vid)}").text
    block = home[home.index('<div class="dpf-fig wd-lv3') :]  # (the drawing of the filter, detailed level only)
    assert "412 °C" in block and "31 hPa" in block and block.index("412 °C") < block.index("31 hPa")
