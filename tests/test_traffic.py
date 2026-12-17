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
