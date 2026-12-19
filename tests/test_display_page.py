"""The page kind ``display`` of an integration (display.py): named values as ring, bar or number with unit, age and the mark "unverified"."""

import json
from datetime import UTC, datetime, timedelta

from carassistant import addons, db
from test_pagemods import _car, _install

PKG = {
    "id": "display-demo",
    "kind": "integration",
    "name": "Display demo",
    "version": "1",
    "icon": "gauge",
    "pages": [
        {
            "id": "values",
            "kind": "display",
            "title": "Values",
            "items": [
                {
                    "id": "soot",
                    "label": "Soot",
                    "shape": "ring",
                    "signal": "perf.soot",
                    "unit": "g",
                    "max_signal": "perf.soot_max",
                    "warn": 0.8,
                },
                {"id": "boost", "label": "Boost", "shape": "bar", "signal": "perf.boost", "unit": "bar", "max": 2.5, "decimals": 1},
                {"id": "rpm", "label": "Speed", "shape": "number", "signal": "perf.rpm", "unit": "rpm", "unverified": True},
                {"id": "bad", "label": "No source", "shape": "ring"},
                {"id": "bad2", "label": "Bad", "shape": "ring", "signal": "Not A Name"},
            ],
        }
    ],
}


def _signal(vid, name, value, when=None):
    stamp = (when or datetime.now(UTC)).isoformat(timespec="seconds")
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?,?,?,?) "
            "ON CONFLICT(vehicle_id, name) DO UPDATE SET value = excluded.value, updated = excluded.updated",
            (vid, name, value, stamp),
        )


def test_the_manifest_is_cleaned():
    page = addons.parse_package(json.dumps(PKG).encode())["pages"][0]
    assert page["kind"] == "display" and [i["id"] for i in page["items"]] == ["soot", "boost", "rpm"]  # no source / a bad name: dropped
    soot, boost, rpm = page["items"]
    assert soot["max_signal"] == "perf.soot_max" and soot["warn"] == 0.8 and boost["max"] == 2.5 and boost["decimals"] == 1
    assert "max" not in rpm and rpm["unverified"] is True  # a number has no limit
    many = {**PKG, "pages": [{**PKG["pages"][0], "items": [{"id": f"i{n}", "signal": f"s{n}"} for n in range(40)]}]}
    assert len(addons.parse_package(json.dumps(many).encode())["pages"][0]["items"]) == addons.MAX_DISPLAY_ITEMS


def test_the_page_draws_ring_bar_and_number_with_limits_age_and_the_unverified_mark(client):
    vid, slug = _car(client)
    _install(client, vid, PKG)
    html = client.get(f"/v/{slug}/m/display-demo").text
    assert "Noch kein Wert" in html or "No value yet" in html  # nothing delivered yet
    _signal(vid, "perf.soot", "40")
    _signal(vid, "perf.soot_max", "50")  # a limit the car reports: 40 / 50 = 80 %: "soon"
    _signal(vid, "perf.boost", "1.234")
    _signal(vid, "perf.rpm", "2100")
    html = client.get(f"/v/{slug}/m/display-demo").text
    assert 'data-dsp="soot"' in html and 'stroke-dasharray="80.0 100"' in html and "dsp dsp-k-ring soon" in html
    assert "1.2" in html and "dsp dsp-k-bar ok" in html  # two decimals cut to one; 1.234 / 2.5 = 49 %
    assert ("2100" in html and "ungeprüft" in html) or "unverified" in html
    assert "dsp dsp-k-number" in html


def test_a_value_over_its_limit_is_drawn_overdue_and_an_old_one_grey(client):
    vid, slug = _car(client)
    _install(client, vid, PKG)
    _signal(vid, "perf.soot", "70")
    _signal(vid, "perf.soot_max", "50")
    _signal(vid, "perf.boost", "1", datetime.now(UTC) - timedelta(hours=13))
    html = client.get(f"/v/{slug}/m/display-demo").text
    assert "dsp dsp-k-ring overdue" in html and 'stroke-dasharray="100.0 100"' in html  # limited to 0..1
    assert "dsp dsp-k-bar ok stale" in html  # older than 12 hours: still shown, drawn grey
    assert 'data-dsp="boost"' in html


def test_another_car_sees_nothing_of_the_values(client):
    vid, slug = _car(client)
    _install(client, vid, PKG)
    _signal(vid, "perf.rpm", "2100")
    other_vid, other_slug = _car(client)
    _install(client, other_vid, PKG)
    assert "2100" in client.get(f"/v/{slug}/m/display-demo").text
    assert "2100" not in client.get(f"/v/{other_slug}/m/display-demo").text
