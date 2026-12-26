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
    html = client.get(f"/v/{slug}/pages/display-demo").text
    assert "Noch kein Wert" in html or "No value yet" in html  # nothing delivered yet
    _signal(vid, "perf.soot", "40")
    _signal(vid, "perf.soot_max", "50")  # a limit the car reports: 40 / 50 = 80 %: "soon"
    _signal(vid, "perf.boost", "1.234")
    _signal(vid, "perf.rpm", "2100")
    html = client.get(f"/v/{slug}/pages/display-demo").text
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
    html = client.get(f"/v/{slug}/pages/display-demo").text
    assert "dsp dsp-k-ring overdue" in html and 'stroke-dasharray="100.0 100"' in html  # limited to 0..1
    assert "dsp dsp-k-bar ok stale" in html  # older than 12 hours: still shown, drawn grey
    assert 'data-dsp="boost"' in html


def test_another_car_sees_nothing_of_the_values(client):
    vid, slug = _car(client)
    _install(client, vid, PKG)
    _signal(vid, "perf.rpm", "2100")
    other_vid, other_slug = _car(client)
    _install(client, other_vid, PKG)
    assert "2100" in client.get(f"/v/{slug}/pages/display-demo").text
    assert "2100" not in client.get(f"/v/{other_slug}/pages/display-demo").text


def test_page_keys_icon_live_range_routes_and_item_range_are_cleaned():
    page = {
        **PKG["pages"][0],
        "icon": "gauge",
        "live": {"signal": "power.clamp15"},
        "history_route": "/jarlog/history.json",
        "items_route": "http://evil/x",  # not a path: dropped
        "items": [{"id": "a", "signal": "s.a", "shape": "ring", "min": 10, "max": 90, "warn": 0.5, "danger": 0.8, "history": "perf.rpm"}],
    }
    got = addons.parse_package(json.dumps({**PKG, "pages": [page]}).encode())["pages"][0]
    assert got["icon"] == "gauge" and got["live"] == {"signal": "power.clamp15"}
    assert "range" not in got
    assert got["history_route"] == "/jarlog/history.json" and "items_route" not in got
    item = got["items"][0]
    assert (item["min"], item["max"], item["warn"], item["danger"], item["history"]) == (10, 90, 0.5, 0.8, "perf.rpm")


def test_min_and_danger_set_the_fill_and_the_colour(client):
    vid = _car(client)[0]
    page = {
        "id": "v",
        "kind": "display",
        "title": "V",
        "items": [{"id": "a", "label": "A", "shape": "bar", "signal": "t.a", "min": 50, "max": 150, "warn": 0.5, "danger": 0.8}],
    }
    from carassistant import display, i18n

    _signal(vid, "t.a", "100")
    with db.tx() as conn:
        row = display.build(conn, vid, addons._display_page(page), i18n.translator("en"), "en")[0]
    assert row["pct"] == 50.0 and row["state"] == "soon"
    _signal(vid, "t.a", "135")
    with db.tx() as conn:
        row = display.build(conn, vid, addons._display_page(page), i18n.translator("en"), "en")[0]
    assert row["state"] == "overdue" and row["when"]


def test_live_needs_a_true_fresh_signal_and_the_choice_falls_back_to_the_default(client):
    vid = _car(client)[0]
    from carassistant import display

    page = {"live": {"signal": "power.clamp15"}}
    with db.tx() as conn:
        assert display.is_live(conn, vid, page) is False
    _signal(vid, "power.clamp15", "true")
    with db.tx() as conn:
        assert display.is_live(conn, vid, page) is True
    _signal(vid, "power.clamp15", "true", datetime.now(UTC) - timedelta(minutes=10))
    with db.tx() as conn:
        assert display.is_live(conn, vid, page) is False


def test_the_drives_are_read_from_the_service_thinned_and_drawn_with_cut_marks(client, monkeypatch):
    from carassistant import display, pluginsvc

    asked = []

    def fake(vehicle_id, path, query="", **kw):
        asked.append((path, query))
        return {
            "drives": [
                {"samples": [[i, {"perf.rpm": float(i), "x": "no"}] for i in range(500)]},
                {"samples": [[0, {"perf.rpm": 7.0}], [1, {"perf.rpm": 9.0}]]},
            ]
        }

    monkeypatch.setattr(pluginsvc, "fetch_json", fake)
    display._cache.clear()
    page = {"history_route": "/jarlog/history.json"}
    got = display.series(1, page)
    assert asked == [("/jarlog/history.json", "")] and [len(d) for d in got["perf.rpm"]] == [120, 2] and "x" not in got
    svg = display.line_svg(got["perf.rpm"])
    assert "dsp-cut" in svg and svg.count("M") >= 3  # one cut between the two drives
    assert "dsp-cut" not in display.line_svg([[1.0, 2.0, 3.0]])  # one drive: no cut mark
    assert display.series(1, {}) == {}  # no route: nothing is asked


def test_the_common_time_stands_once_and_a_different_one_stays_on_its_item():
    from carassistant import display

    rows = [
        {"when": "19.12.2026 14:05", "text": "1"},
        {"when": "19.12.2026 14:05", "text": "2"},
        {"when": "18.12.2026 09:00", "text": "3"},
        {"when": "", "text": None},
    ]
    assert display.stand(rows) == "19.12.2026 14:05"
    assert [r["own"] for r in rows] == ["", "", "18.12.2026 09:00", ""]
    assert display.stand([{"when": "", "text": None}]) == ""


def test_a_tile_may_lead_to_a_page_of_the_package_at_one_value():
    items = [
        {"id": "a", "signal": "s.a", "link": {"page": "verlauf", "key": "perf.rpm"}},
        {"id": "b", "signal": "s.b", "link": {"page": "Bad Page"}},  # not a page id: no link
        {"id": "c", "signal": "s.c", "link": {"page": "scan", "key": "Not A Key"}},  # a key that is no series name is left out
    ]
    got = addons.parse_package(json.dumps({**PKG, "pages": [{**PKG["pages"][0], "items": items}]}).encode())["pages"][0]["items"]
    assert got[0]["link"] == {"page": "verlauf", "key": "perf.rpm"} and "link" not in got[1] and got[2]["link"] == {"page": "scan"}


def test_a_page_may_ask_for_one_two_or_three_columns():
    for asked, kept in ((1, 1), (2, 2), (3, 3), (4, None), (True, None), ("2", None)):
        got = addons.parse_package(json.dumps({**PKG, "pages": [{**PKG["pages"][0], "columns": asked}]}).encode())["pages"][0]
        assert got.get("columns") == kept


def test_the_example_integration_of_the_docs_is_read_by_the_app():
    from pathlib import Path

    raw = (Path(__file__).resolve().parents[1] / "docs/examples/example-values/plugin.json").read_bytes()
    pages = addons.parse_package(raw)["pages"]
    assert [p["id"] for p in pages] == ["overview", "more"] and all(p["kind"] == "display" for p in pages)
    assert pages[0]["columns"] == 2 and pages[0]["live"] == {"data": "ignition"} and len(pages[0]["items"]) == 3
    assert pages[0]["items"][1]["min"] == 40 and pages[0]["items"][1]["danger"] == 0.9


def test_the_checker_says_what_the_app_drops_on_a_display_page(tmp_path):
    import sys
    from pathlib import Path

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import check_plugin

    folder = tmp_path / "bad"
    folder.mkdir()
    page = {
        "id": "a",
        "kind": "display",
        "title": "A",
        "clomuns": 2,
        "items": [
            {
                "id": "x",
                "shape": "ring",
                "signal": "s.x",
                "warm": 0.5,
                "warn": 0.9,
                "danger": 0.5,
                "min": 100,
                "max": 50,
                "history": True,
                "link": {"page": "zzz", "key": "k"},
            },
            {"id": "y", "shape": "number", "signal": "s.y", "warn": 0.5},
        ],
    }
    (folder / "plugin.json").write_text(json.dumps({**PKG, "id": "bad", "pages": [page]}))
    notes = " | ".join(check_plugin.check(folder)[1])
    for part in (
        "'clomuns'",
        "'warm'",
        "'min' (100)",
        "'danger' (0.5)",
        "'history' draws nothing",
        "link.page 'zzz'",
        "a number has no ring or bar",
    ):
        assert part in notes, part
    ok = check_plugin.check(Path(__file__).resolve().parents[1] / "docs/examples/example-values")[1]
    assert not [n for n in ok if "page '" in n]  # the example of the docs is clean


def test_the_example_with_a_service_is_read_and_its_checker_notes_are_only_about_files():
    import sys
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "tools"))
    import check_plugin

    folder = root / "docs/examples/example-history"
    got = addons.parse_package((folder / "plugin.json").read_bytes())
    values = got["pages"][0]
    assert values["history_route"] == "/example/history.json" and values["items"][0]["link"] == {"page": "big", "key": "example.speed"}
    assert got["pages"][1]["kind"] == "chart" and got["service"]["routes"][0]["prefix"] == "/example/"
    errors, notes = check_plugin.check(folder)
    assert not errors and not [n for n in notes if "page '" in n]


def test_a_service_is_asked_at_most_every_fifteen_seconds_and_never_on_a_public_route(monkeypatch):
    from carassistant import display, pluginsvc

    calls = []
    monkeypatch.setattr(pluginsvc, "fetch_json", lambda vid, path, *a, **k: calls.append(path) or {"drives": []})
    display._cache.clear()
    for _ in range(3):
        display.series(7, {"history_route": "/x/h.json"})
    assert calls == ["/x/h.json"]
    monkeypatch.undo()
    monkeypatch.setattr(pluginsvc, "route_for", lambda path: {"pk": 1, "port": 1, "public": True})
    assert pluginsvc.fetch_json(7, "/open/h.json") is None  # a public route is never read for a page


def test_the_person_sets_own_limits_per_tile_and_can_go_back_to_the_package(client):
    vid, slug = _car(client)
    _install(client, vid, PKG)
    _signal(vid, "perf.boost", "1.0")
    url = f"/v/{slug}/pages/display-demo/values"
    html = client.get(url).text
    assert (
        'name="item" value="boost"' in html and "dsp-edit" not in html and 'name="item" value="rpm"' not in html
    )  # a tile of its own, none for a number
    for form in (
        {"hi": "abc"},
        {"warn": "150"},
        {"lo": "5", "hi": "3"},
        {"warn": "80", "danger": "50"},
    ):  # refused with a word, nothing is stored
        client.post(f"{url}/limits", data={"item": "boost", **form}, follow_redirects=False)
        with db.tx() as conn:
            assert db.get_setting(conn, f"display.limits.{vid}") is None
    client.post(f"{url}/limits", data={"item": "boost", "hi": "2", "warn": "40", "danger": "75"}, follow_redirects=False)
    for bad in ({"color": "pink"}, {"cwarn": "red"}, {"cdanger": "#12345"}):  # only the offered colours and a plain #rrggbb
        client.post(f"{url}/limits", data={"item": "soot", **bad}, follow_redirects=False)
    client.post(
        f"{url}/limits",
        data={"item": "soot", "hi": "9", "color": "teal", "cwarn": "#aabbcc", "cwarn_default": "#f59e0b"},
        follow_redirects=False,
    )  # a second tile keeps its own
    assert '; --dsp-col: var(--pal-teal); --dsp-warn: #aabbcc"' in client.get(url).text  # (after --v, the value for styles and code)
    from carassistant import display, i18n

    with db.tx() as conn:
        assert display.limits_of(conn, vid, "display-demo", "values") == {
            "boost": {"hi": 2.0, "warn": 0.4, "danger": 0.75},
            "soot": {"hi": 9.0, "color": "teal", "cwarn": "#aabbcc"},
        }
        page = next(p for p in addons.get(conn, vid, _pk(conn, vid))["m"]["pages"] if p["id"] == "values")
        row = next(r for r in display.build(conn, vid, page, i18n.translator("en"), "en", None, "display-demo") if r["id"] == "boost")
    assert row["pct"] == 50.0 and row["state"] == "soon" and row["limited"] is True  # 1.0 of 2.0; yellow from 40 %
    client.post(f"{url}/limits", data={"item": "boost", "reset": "1"}, follow_redirects=False)
    with db.tx() as conn:
        assert display.limits_of(conn, vid, "display-demo", "values") == {
            "soot": {"hi": 9.0, "color": "teal", "cwarn": "#aabbcc"}
        }  # only that tile went back
    client.post(f"{url}/limits", data={"item": "soot", "reset": "1"}, follow_redirects=False)
    with db.tx() as conn:
        assert db.get_setting(conn, f"display.limits.{vid}") is None


def _pk(conn, vid):
    return conn.execute("SELECT id FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = 'display-demo'", (vid,)).fetchone()["id"]


def test_a_tile_may_open_a_page_of_the_app_and_ten_pages_and_a_text_page_are_read():
    from carassistant import addons, display

    page = addons._display_page(
        {
            "id": "p",
            "kind": "display",
            "items": [
                {"id": "a", "label": "A", "shape": "number", "signal": "x.y", "link": {"app": "security"}},
                {"id": "b", "label": "B", "shape": "number", "signal": "x.z", "link": {"app": "nowhere"}},
            ],
        }
    )
    assert page["items"][0]["link"] == {"app": "security"} and "link" not in page["items"][1]
    assert (
        display._link_path({"app": "trips"}, "m") == "trips"
        and display._link_path({"page": "big", "key": "k.v"}, "m") == "pages/m/big?key=k.v"
    )
    pages = addons.clean_pages([{"id": f"p{i}", "kind": "text", "title": "T", "blocks": [{"p": "x"}]} for i in range(12)])
    assert len(pages) == 10
    got = addons._text_page(
        {
            "id": "man",
            "title": "Manual",
            "blocks": [
                {"h": "Start", "l10n": {"de": {"h": "Anfang"}}},
                {"p": "<b>Hello</b>", "l10n": {"de": {"p": "Hallo"}}},
                {"list": ["one", "", "two"]},
                {"nothing": 1},
                "text",
            ],
        }
    )
    assert [next(iter(b)) for b in got["blocks"]] == ["h", "p", "list"] and got["blocks"][0]["l10n"] == {"de": {"h": "Anfang"}}
    assert got["blocks"][2]["list"] == ["one", "two"] and got["blocks"][1]["p"] == "<b>Hello</b>"  # kept as text: the page escapes it


def test_a_text_page_is_drawn_in_the_language_of_the_app_and_html_stays_text(client):
    vid, slug = _car(client)
    pkg = {
        "id": "text-demo", "kind": "integration", "name": "Text demo", "version": "1", "icon": "book-open-variant",
        "pages": [{"id": "man", "kind": "text", "title": "Manual", "blocks": [{"h": "Start", "l10n": {"de": {"h": "Anfang"}}}, {"p": "<script>x</script> text"}, {"list": ["one", "two"]}]}],
    }  # fmt: skip
    _install(client, vid, pkg)
    html = client.get(f"/v/{slug}/pages/text-demo/man").text
    assert (
        "<script>x</script>" not in html and "&lt;script&gt;" in html and ("Anfang" in html or "Start" in html) and "<li>two</li>" in html
    )


def test_a_table_page_shows_what_the_plugin_wrote_with_group_rows_and_is_read_only(client):
    vid, slug = _car(client)
    pkg = {
        "id": "table-demo", "kind": "integration", "name": "Table demo", "version": "1", "icon": "table",
        "pages": [{"id": "units", "kind": "table", "title": "Units", "group_by": "group", "fields": [
            {"key": "group", "label": "Group", "type": "text"}, {"key": "name", "label": "Name", "type": "text"},
            {"key": "volt", "label": "Voltage", "type": "number", "unit": "V"}]}],
    }  # fmt: skip
    _install(client, vid, pkg)
    from carassistant import db, pagemods

    with db.tx() as conn:
        page = pagemods.page_of(pagemods.module(conn, vid, "table-demo"), "units")
        assert page["kind"] == "table" and page["group_by"] == "group" and page["fields"][2]["unit"] == "V"
        pagemods.api_write(
            conn,
            vid,
            "table-demo",
            page,
            {
                "rows": [
                    {"values": {"group": "Engine", "name": "A", "volt": "12.5"}},
                    {"values": {"group": "Engine", "name": "B"}},
                    {"values": {"group": "Gearbox", "name": "C"}},
                ]
            },
        )
    html = client.get(f"/v/{slug}/pages/table-demo/units").text
    assert html.count("tbl-group") == 2 and "12.5 V" in html and "<th>Voltage</th>" in html
    body = html[html.index("<tbody>") :]
    assert (
        html.count("<th>") == 2 and body.count("<td ") == 2 * 3
    )  # the group is a heading row only: as many cells as heads (name, voltage)
    assert client.post(f"/v/{slug}/pages/table-demo/units", data={"name": "X"}, follow_redirects=False).status_code in (303, 302)
    with db.tx() as conn:
        assert len(pagemods.rows(conn, vid, "table-demo", "units")) == 3  # nothing added from the page


def test_a_plugin_sends_values_over_time_and_the_chart_page_serves_them_by_drive(client):
    import time

    from carassistant import connectors, seriesdata

    vid, slug = _car(client)
    pkg = {
        "id": "chart-demo", "kind": "integration", "name": "Chart demo", "version": "1", "icon": "chart-line",
        "pages": [{"id": "big", "kind": "chart", "title": "Big", "series": [{"key": "engine.temp", "label": "Temperature", "unit": "°C", "l10n": {"de": {"label": "Temperatur"}}}]}],
    }  # fmt: skip
    _install(client, vid, pkg)
    with db.tx() as conn:
        token = connectors.create_token(conn, "Plugin", vid)
    h = {"Authorization": f"Bearer {token}"}
    now = int(time.time())
    samples = [{"series": "engine.temp", "t": now - 600 + i, "v": 80 + i % 7, "drive": 1} for i in range(30)] + [
        {"series": "engine.temp", "t": now - 100 + i, "v": 90 + i % 3, "drive": 2} for i in range(10)
    ]
    bad = [
        {"series": "Bad Name", "t": now, "v": 1},
        {"series": "x", "t": 5, "v": 1},
        {"series": "x", "t": now, "v": "a"},
        {"series": "x", "t": now, "v": float("inf")},
    ]
    got = client.post(f"/api/v1/vehicles/{vid}/series", json={"samples": samples + bad[:3]}, headers=h)
    assert got.status_code == 200 and got.json()["stored"] == 40
    assert client.post(f"/api/v1/vehicles/{vid}/series", json={"nope": 1}, headers=h).status_code == 422
    assert client.post(f"/api/v1/vehicles/{vid}/series", json={"samples": []}).status_code in (401, 403)
    got = client.get(f"/v/{slug}/pages/chart-demo/big/series.json?key=engine.temp").json()
    assert got["label"] in ("Temperature", "Temperatur") and got["unit"] == "°C" and [len(d["points"]) for d in got["drives"]] == [30, 10]
    assert client.get(f"/v/{slug}/pages/chart-demo/big/series.json?key=Bad").status_code == 404
    html = client.get(f"/v/{slug}/pages/chart-demo/big?key=engine.temp").text
    assert 'id="chart"' in html and 'data-key="engine.temp"' in html
    with db.tx() as conn:  # thinned for the browser, newest kept
        for i in range(3000):
            conn.execute("INSERT OR REPLACE INTO series_samples VALUES(?,?,?,?,?)", (vid, "big.one", now - 5000 + i, float(i), 1))
        pts = seriesdata.drives(conn, vid, "big.one")
    assert len(pts[0]["points"]) <= seriesdata.POINTS + 1 and pts[0]["points"][-1][1] == 2999.0


def test_a_display_page_with_inner_tabs_from_groups_and_from_the_rows_of_a_page(client):
    from carassistant import display, pagemods

    vid, slug = _car(client)
    pkg = {
        "id": "grp-demo", "kind": "integration", "name": "Groups", "version": "1", "icon": "gauge",
        "pages": [
            {"id": "obd", "kind": "display", "title": "OBD", "groups": [{"id": "engine", "title": "Engine", "l10n": {"de": {"title": "Motor"}}}], "rows_page": "values",
             "items": [{"id": "rpm", "label": "RPM", "shape": "number", "signal": "perf.rpm", "group": "engine"}]},
            {"id": "values", "title": "Values", "fields": [{"key": "key", "label": "Key", "type": "text"}, {"key": "group", "label": "G", "type": "text"},
             {"key": "group_title", "label": "T", "type": "text"}, {"key": "label", "label": "L", "type": "text"}, {"key": "value", "label": "V", "type": "text"},
             {"key": "unit", "label": "U", "type": "text"}, {"key": "max", "label": "M", "type": "text"}]},
        ],
    }  # fmt: skip
    _install(client, vid, pkg)
    _signal(vid, "perf.rpm", "1949")
    with db.tx() as conn:
        page = pagemods.page_of(pagemods.module(conn, vid, "grp-demo"), "values")
        pagemods.api_write(conn, vid, "grp-demo", page, {"rows": [
            {"values": {"key": "boost", "group": "turbo", "group_title": "Turbo", "label": "Boost", "value": "1.24", "unit": "bar", "max": "2"}},
            {"values": {"key": "gear", "group": "gearbox", "group_title": "Gearbox", "label": "Gear", "value": "4"}},
            {"values": {"key": "temp", "group": "turbo", "label": "Charge air", "value": "61", "unit": "C"}}]})  # fmt: skip
        got = display.groups_of(conn, vid, addons.get(conn, vid, _pk_of(conn, vid, "grp-demo"))["m"]["pages"][0], "grp-demo", "de")
    assert [g["title"] for g in got] == ["Motor", "Turbo", "Gearbox"]  # the package's own first, then the order of the rows
    base = f"/v/{slug}/pages/grp-demo/obd"
    html = client.get(base).text
    assert (
        'id="dsp-groups"' in html and 'data-g="turbo"' in html and 'data-g=""' not in html and "1949" in html and "1.24" not in html
    )  # the first tab
    turbo = client.get(base + "?g=turbo").text
    body = turbo[turbo.index("dsp-root") :]
    turbo = client.get(base + "?g=turbo").text
    assert "1.24" in body and "Charge air" in body and "1949" not in body and "Gear" not in body
    assert (
        "Gear" in client.get(base + "?g=gearbox").text and "1949" in client.get(base + "?g=nonsense").text
    )  # an unknown group = the first


def _pk_of(conn, vid, addon):
    return conn.execute("SELECT id FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ?", (vid, addon)).fetchone()["id"]


def test_a_hidden_helper_page_is_not_a_tab_but_still_takes_rows(client):
    from carassistant import pagemods

    vid, slug = _car(client)
    pkg = {
        "id": "hid-demo", "kind": "integration", "name": "Hidden", "version": "1", "icon": "gauge",
        "pages": [{"id": "src", "hidden": True, "title": "Source", "fields": [{"key": "name", "label": "N", "type": "text"}]},
                  {"id": "a", "kind": "text", "title": "Alpha", "blocks": [{"p": "x"}]}, {"id": "b", "kind": "text", "title": "Beta", "blocks": [{"p": "y"}]}],
    }  # fmt: skip
    _install(client, vid, pkg)
    html = client.get(f"/v/{slug}/pages/hid-demo").text  # the first page that is shown
    assert "Alpha" in html and "Beta" in html and "Source" not in html
    assert (
        "<h1><svg" in html and "<span>Hidden</span></h1>" in html
    )  # with a tab bar the big title is the integration, the page name stands in its tab
    tabs = html[html.index('<nav class="seg-tabs') :].split("</nav>")[0]
    assert (
        tabs.count("<svg") == 2 and "pair" in tabs and "fold" not in tabs
    )  # a symbol in every tab; two tabs keep their words and weigh the same
    with db.tx() as conn:
        page = pagemods.page_of(pagemods.module(conn, vid, "hid-demo"), "src")
        assert page["hidden"] is True
        pagemods.api_write(conn, vid, "hid-demo", page, {"rows": [{"values": {"name": "k"}}]})
        assert len(pagemods.rows(conn, vid, "hid-demo", "src")) == 1


def test_the_own_colour_of_a_tile_wins_over_a_swatch_until_a_swatch_is_chosen(client):
    from carassistant import display

    items = [{"id": "x", "shape": "ring", "label": "X"}]
    page = {"id": "p", "items": items}

    def save(form):
        with db.tx() as conn:
            display.save_limits(conn, 1, "addon", page, {"item": "x", **form}, items)
            return display.limits_of(conn, 1, "addon", "p").get("x", {})

    assert save({"ccolor": "#112233", "ccolor_was": ""}) == {"ccolor": "#112233"}  # the mixer was touched
    assert display._colour_style({"ccolor": "#112233", "color": "blue"}).startswith("--dsp-col: #112233")
    assert save({"ccolor": "#112233", "ccolor_was": "#112233"}) == {"ccolor": "#112233"}  # nothing touched: it stays
    assert save({"ccolor": "#112233", "ccolor_was": "#112233", "color": "teal"}) == {"color": "teal"}  # a swatch takes it away
    assert save({"ccolor": "red", "ccolor_was": ""}) == {"color": "teal"}  # not a colour: refused, the saved one stays
    assert save({"creset": "1", "ccolor": "#445566", "ccolor_was": ""}) == {}  # reset: the primary colour again


def test_a_row_says_how_its_tile_is_coloured(client):
    from carassistant import display, pagemods

    vid, _slug = _car(client)
    pkg = {
        "id": "col-demo", "kind": "integration", "name": "Colours", "version": "1", "icon": "gauge",
        "pages": [
            {"id": "obd", "kind": "display", "title": "OBD", "rows_page": "values", "color_field": "level"},
            {"id": "values", "title": "Values", "fields": [{"key": "key", "label": "Key", "type": "text"}, {"key": "label", "label": "L", "type": "text"},
             {"key": "value", "label": "V", "type": "text"}, {"key": "max", "label": "M", "type": "text"}, {"key": "level", "label": "Level", "type": "text"}]},
        ],
    }  # fmt: skip
    _install(client, vid, pkg)
    with db.tx() as conn:
        page = pagemods.page_of(pagemods.module(conn, vid, "col-demo"), "values")
        pagemods.api_write(conn, vid, "col-demo", page, {"rows": [
            {"values": {"key": "dpf", "label": "DPF soot", "value": "62", "max": "100", "level": "warn"}},
            {"values": {"key": "oil", "label": "Oil", "value": "10", "max": "100", "level": "danger"}},
            {"values": {"key": "fine", "label": "Fine", "value": "20", "max": "100", "level": "bogus"}}]})  # fmt: skip
        mod = pagemods.module(conn, vid, "col-demo")
        shown = pagemods.page_of(mod, "obd")
        assert shown["color_field"] == "level"
        items, _groups = display.layout(conn, vid, shown, "col-demo")
        states = {i["id"]: i.get("level") for i in items}
    assert states == {"dpf": "warn", "oil": "danger", "fine": None}  # a word the app does not know colours nothing
