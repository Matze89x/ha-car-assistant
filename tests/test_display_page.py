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
    assert pages[0]["columns"] == 2 and pages[0]["live"] == {"signal": "example.ignition"} and len(pages[0]["items"]) == 3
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
    assert got["pages"][1]["kind"] == "frame" and got["service"]["routes"][0]["prefix"] == "/example/"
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


def test_the_person_sets_own_limits_for_this_car_and_can_go_back_to_the_package(client):
    vid, slug = _car(client)
    _install(client, vid, PKG)
    _signal(vid, "perf.boost", "1.0")
    url = f"/v/{slug}/m/display-demo/values"
    assert "pct" not in client.get(url).text  # (the page draws)
    # empty = package; a bad share and a wrong order are refused with a word, nothing is stored
    for form in (
        {"hi_boost": "abc"},
        {"warn_boost": "150"},
        {"lo_boost": "5", "hi_boost": "3"},
        {"warn_boost": "80", "danger_boost": "50"},
    ):
        client.post(f"{url}/limits", data=form, follow_redirects=False)
        with db.tx() as conn:
            assert db.get_setting(conn, f"display.limits.{vid}") is None
    client.post(f"{url}/limits", data={"hi_boost": "2", "warn_boost": "40", "danger_boost": "75"}, follow_redirects=False)
    from carassistant import display, i18n

    with db.tx() as conn:
        assert display.limits_of(conn, vid, "display-demo", "values") == {"boost": {"hi": 2.0, "warn": 0.4, "danger": 0.75}}
        page = next(p for p in addons.get(conn, vid, _pk(conn, vid))["m"]["pages"] if p["id"] == "values")
        row = next(r for r in display.build(conn, vid, page, i18n.translator("en"), "en", None, "display-demo") if r["id"] == "boost")
    assert row["pct"] == 50.0 and row["state"] == "soon" and row["limited"] is True  # 1.0 of 2.0; yellow from 40 %
    assert 'name="hi_boost" value="2.0"' in client.get(url).text
    client.post(f"{url}/limits", data={"reset": "1"}, follow_redirects=False)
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
        display._link_path({"app": "trips"}, "m") == "e/trips"
        and display._link_path({"page": "big", "key": "k.v"}, "m") == "m/m/big?key=k.v"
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
    html = client.get(f"/v/{slug}/m/text-demo/man").text
    assert (
        "<script>x</script>" not in html and "&lt;script&gt;" in html and ("Anfang" in html or "Start" in html) and "<li>two</li>" in html
    )
