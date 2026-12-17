"""The data of the Plugin API per car (traffic.py): counted per call, kept per day, shown per 100 km, never in the way of a call."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from tests.test_connectors import hdr, setup

from carassistant import db, traffic


@pytest.fixture()
def api(env):
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)


@pytest.fixture(autouse=True)
def _nothing_counted_before():
    """The counter is global memory: what an earlier test of the same process counted must not show up here."""
    traffic.forget_pending()
    yield
    traffic.forget_pending()


def _fnum(value, digits=0):
    return f"{value:.{digits}f}"


def test_a_call_of_the_plugin_api_is_counted_for_its_car(api):
    token = setup(api)
    for _ in range(3):
        assert api.post("/api/v1/vehicles/1/scan-state", headers=hdr(token), json={"state": "waiting"}).status_code == 200
    with db.tx() as conn:
        got = traffic.view(conn, 1)
    today = got["today"]
    assert today["calls"] == 3 and today["in"] > 3 * 40 and today["out"] > 3 * 40  # (headers and bodies count)
    assert (
        today["total"] == today["in"] + today["out"]
        and today["km"] == 0
        and today["per100"] is None
        and today["channels"]["api"]["calls"] == 3
    )  # no trip, nothing to divide by
    assert got["days"][-1][1] == {"api": today["total"], "connector": 0} and len(got["days"]) == 14


def test_calls_that_are_no_calls_of_a_car_are_not_counted(api):
    setup(api)
    api.get("/api/v1")
    api.get("/healthz")
    with db.tx() as conn:
        assert traffic.view(conn, 1)["month"]["calls"] == 0


def test_the_data_is_put_in_relation_to_the_kilometres_of_the_trips_and_split_by_channel(api):
    setup(api)
    now = datetime.now(UTC)
    today = now.strftime("%Y-%m-%d")
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(1, ?, 'api', 2000000, 500000, 900)",
            (today,),
        )
        conn.execute(
            "INSERT INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(1, ?, 'connector', 500000, 50000, 10)",
            (today,),
        )
        conn.execute("INSERT INTO trips(vehicle_id, date, distance_km, category) VALUES(1, ?, 250, 'private')", (today,))
        old = (now - timedelta(days=20)).strftime("%Y-%m-%d")
        conn.execute(
            "INSERT INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(1, ?, 'api', 100, 100, 1)", (old,)
        )
        got = traffic.view(conn, 1)
    day = got["today"]
    assert day["km"] == 250 and day["total"] == 3050000 and day["calls"] == 910
    assert (
        round(day["channels"]["api"]["per100"]) == 1000000 and round(day["channels"]["connector"]["per100"]) == 220000
    )  # per 100 km, channel by channel
    assert got["week"]["total"] == 3050000 and got["month"]["total"] == 3050200 and got["month"]["channels"]["api"]["calls"] == 901
    shown = traffic.present(got, _fnum)
    assert (
        shown["today"]["by"]["api"]["per100"] == "977 KB"
        and shown["today"]["by"]["connector"]["total"] == "537 KB"
        and shown["chart"].startswith("<svg")
    )
    assert shown["today"]["total"] == "2.9 MB" and shown["week"]["has_km"] and [c for c, _n in shown["channels"]] == ["api", "connector"]


def test_a_connector_request_is_counted_for_the_car_it_runs_for(api):
    setup(api)
    with traffic.counting(1):
        traffic.note("connector", 4000, 300)
    traffic.note("connector", 999, 999)  # (outside a run: no car, nothing is counted)
    with db.tx() as conn:
        got = traffic.view(conn, 1)["today"]["channels"]["connector"]
    assert got["in"] == 4000 and got["out"] == 300 and got["calls"] == 1


def test_the_numbers_are_written_down_and_old_days_go(api):
    setup(api)
    now = datetime.now(UTC)
    traffic.forget_pending()  # (the pages of the set-up count as the app itself: "nothing new" is what this test starts with)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(1, '2020-01-01', 'api', 1, 1, 1)"
        )
        traffic.flush(conn, now)
        assert (
            conn.execute("SELECT COUNT(*) AS n FROM api_traffic WHERE day = '2020-01-01'").fetchone()["n"] == 1
        )  # (nothing new: no cleaning yet)
    traffic.record(1, 5, 5)
    traffic.record(999, 5, 5)  # (a car that does not exist is dropped)
    with db.tx() as conn:
        traffic.flush(conn, now)
        row = conn.execute(
            "SELECT bytes_in, calls FROM api_traffic WHERE vehicle_id = 1 AND day = ?", (now.strftime("%Y-%m-%d"),)
        ).fetchone()
        assert row["bytes_in"] >= 5 and row["calls"] >= 1
        assert conn.execute("SELECT COUNT(*) AS n FROM api_traffic WHERE day = '2020-01-01'").fetchone()["n"] == 0
        assert conn.execute("SELECT COUNT(*) AS n FROM api_traffic WHERE vehicle_id = 999").fetchone()["n"] == 0


def test_sizes_read_well():
    assert traffic.size_parts(900) == (900.0, "B")
    assert traffic.size_parts(2048) == (2.0, "KB")
    assert traffic.size_parts(3 * 1048576)[1] == "MB" and traffic.size_parts(5 * 1073741824)[1] == "GB"


def test_the_tab_shows_the_data_split_by_channel(api):
    token = setup(api)
    api.post("/api/v1/vehicles/1/scan-state", headers=hdr(token), json={"state": "waiting"})
    page = api.get("/v/1/plugins/traffic")
    assert (
        page.status_code == 200
        and "Data traffic" in page.text
        and "Plugins (Plugin API)" in page.text
        and "Connectors (services)" in page.text
    )
    assert "received" in page.text and "Last 14 days" in page.text and "<svg" in page.text and "No trip in this period" in page.text


def test_the_widget_shows_the_week_per_100_km_once_something_was_counted(api):
    setup(api)
    now = datetime.now(UTC)
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(1, ?, 'api', 2000000, 500000, 900)",
            (now.strftime("%Y-%m-%d"),),
        )
        conn.execute("INSERT INTO trips(vehicle_id, date, distance_km, category) VALUES(1, ?, 250, 'private')", (now.strftime("%Y-%m-%d"),))
        got = traffic.present(traffic.view(conn, 1), _fnum)
    assert got["week"]["per100"] == "977 KB" and got["any"]
    from carassistant import widgets

    assert "traffic" in widgets.BY_KEY and widgets.BY_KEY["traffic"].icon == "swap-vertical"


# ---------------------------------------------------------------- the tab, polished: one writer for sizes, one card with the period switch, plain words


def _en(key, **kw):
    from carassistant import i18n

    return i18n.translator("en")(key, **kw)


def test_sizes_below_1_kb_are_spelled_out_and_the_rest_reads_in_kb_mb_gb():
    fn = _fnum
    assert traffic.size_text(0, fn) == "0 Bytes" and traffic.size_text(1, fn) == "1 Byte" and traffic.size_text(850, fn) == "850 Bytes"
    assert traffic.size_text(1024, fn) == "1 KB" and traffic.size_text(1.5 * 1048576, fn) == "1.5 MB"
    assert traffic.size_text(1023.9, fn) == "1 KB"  # (never "1024 Bytes")
    assert traffic.size_text(850, fn, _en) == "850 Bytes" and traffic.size_text(1, fn, _en) == "1 Byte"
    from carassistant import traffic_view

    assert traffic_view.size_text(0, fn, _en) == "0 Bytes"  # (the window under About writes sizes the same way)


def test_the_period_switch_is_a_query_parameter_and_defaults_to_7_days(api):
    token = setup(api)
    api.post("/api/v1/vehicles/1/scan-state", headers=hdr(token), json={"state": "waiting"})
    page = api.get("/v/1/plugins/traffic")
    assert 'href="?p=today"' in page.text and 'href="?p=30"' in page.text
    assert 'class="on" aria-current="page"><svg' in page.text and traffic.clean_period("x") == "7" and traffic.clean_period("30") == "30"
    for key in ("today", "7", "30"):
        assert api.get(f"/v/1/plugins/traffic?p={key}").text.count('aria-current="page"') >= 2  # (the tab of the page and the period)
    assert api.get("/v/1/plugins/traffic?p=nonsense").status_code == 200


def test_an_empty_period_is_one_calm_line_and_not_rows_of_zeros(api):
    setup(api)
    traffic.forget_pending()
    with db.tx() as conn:
        conn.execute("DELETE FROM api_traffic")
        conn.execute("DELETE FROM traffic_server")
        now = datetime.now(UTC)
        old = (now - timedelta(days=3)).strftime("%Y-%m-%d")
        conn.execute(
            "INSERT INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(1, ?, 'api', 900, 100, 2)", (old,)
        )
        quiet_today = traffic.present(traffic.view(conn, 1), _fnum, _en, "today")
        week = traffic.present(traffic.view(conn, 1), _fnum, _en, "7")
    assert quiet_today["quiet"] and quiet_today["quiet_text"] == "Nothing counted today yet."
    assert not week["quiet"] and week["cur"]["total"] == "1000 Bytes"
    with db.tx() as conn:
        conn.execute("DELETE FROM api_traffic")
        empty = traffic.present(traffic.view(conn, 1), _fnum, _en, "30")
    assert empty["quiet"] and empty["quiet_text"] == "Nothing counted in the last 30 days yet."


def test_the_calls_have_plain_names_and_unknown_ones_keep_the_technical_text():
    assert traffic.call_name("POST /vehicles/{vehicle_id}/data", _en) == ("Send values", "POST /data")
    assert traffic.call_name("GET /vehicles/{vehicle_id}/signals", _en)[0] == "Fetch signals"
    assert traffic.call_name("PUT /vehicles/{vehicle_id}/plugin-settings", _en)[0] == "Save settings"
    assert traffic.call_name("POST /vehicles/{vehicle_id}/track", _en)[0] == "Send track"
    assert traffic.call_name("POST /vehicles/{vehicle_id}/logs", _en)[0] == "Send log"
    assert traffic.call_name("GET /vehicles/{vehicle_id}/events", _en)[0] == "Check for changes"
    assert traffic.call_name("GET /vehicles/{vehicle_id}/something-new", _en) == ("GET /something-new", "")


def test_a_projection_needs_three_full_days_and_is_an_average_times_30():
    days = lambda *v: [(f"2026-01-{n + 1:02d}", {"api": b, "connector": 0}) for n, b in enumerate(v)]  # noqa: E731
    assert traffic.projection(days(5, 5, 100)) is None  # (two full days, today does not count)
    assert traffic.projection(days(0, 0, 0, 5, 7)) is None
    got = traffic.projection(days(0, 1000, 2000, 3000, 999999))
    assert got == (2000 * 30, 3)  # (leading quiet days are not part of the average; today is left out)
    long = days(*([10] * 10), 5)
    assert traffic.projection(long) == (300, 7)  # (the last 7 full days at most)


def test_the_projection_line_and_the_so_far_mark_are_on_the_tab(api):
    setup(api)
    traffic.forget_pending()
    now = datetime.now(UTC)
    with db.tx() as conn:
        conn.execute("DELETE FROM api_traffic")
        for n in range(1, 5):
            day = (now - timedelta(days=n)).strftime("%Y-%m-%d")
            conn.execute(
                "INSERT INTO api_traffic(vehicle_id, day, channel, bytes_in, bytes_out, calls) VALUES(1, ?, 'api', 1000000, 48576, 10)",
                (day,),
            )
        shown = traffic.present(traffic.view(conn, 1), _fnum, _en)
    assert shown["projection"] == "About 30 MB for 30 days at this pace (an estimate from the last 4 days)."
    assert (
        "MB per day" in shown["chart"] and "(so far)" in shown["chart"] and 'class="b1 sofar"' not in shown["chart"]
    )  # (today has no bar yet)
    with db.tx() as conn:
        conn.execute("DELETE FROM api_traffic WHERE day <= ?", ((now - timedelta(days=3)).strftime("%Y-%m-%d"),))
        assert traffic.present(traffic.view(conn, 1), _fnum, _en)["projection"] == ""  # (only 2 days of data)
    from carassistant import charts

    svg = charts.bars_svg([("a", [1.0]), ("b", [2.0])], axis="MB per day", last_note="so far")
    assert 'class="b1"' in svg and 'class="b1 sofar"' in svg and "MB per day" in svg and "b (so far)" in svg


def test_the_calls_card_follows_the_chosen_period(api):
    """By call: today, the last 7 days and the last 30 days show their own calls, not always the last 30."""
    setup(api)
    now = datetime.now(UTC)
    days = {n: (now - timedelta(days=n)).strftime("%Y-%m-%d") for n in (0, 3, 20)}
    with db.tx() as conn:
        for n, route in ((0, "GET /a"), (3, "GET /b"), (20, "GET /c")):
            conn.execute(
                "INSERT INTO api_traffic_route(vehicle_id, day, route, channel, bytes_in, bytes_out, calls) VALUES(1, ?, ?, 'api', 1000, 1000, 5)",
                (days[n], route),
            )
        model = traffic.view(conn, 1, now)

    def routes(period):
        return {r["name"] for r in traffic.present(model, lambda n, d=0: str(n), None, period)["routes"]["top"]}

    assert len(routes("today")) == 1 and len(routes("7")) == 2 and len(routes("30")) == 3
