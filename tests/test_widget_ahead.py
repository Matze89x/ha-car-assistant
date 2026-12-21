"""The tiles look ahead: the AdBlue the car reports (the short name, not the long one of the plan), the next refuel in days and the kilometres of a year."""

import re
import sys
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace

from tests.test_web import create_vehicle, slug

from carassistant import ahead, connectors, db, summary


def test_the_figures_that_look_ahead():
    assert ahead.short_job("Reduktionsmittel (AdBlue®)") == "AdBlue" and ahead.short_job("Oil change") == "Oil change"
    assert ahead.refuel_days(560, 150.0) == 3 and ahead.refuel_days(None, 150.0) is None and ahead.refuel_days(560, None) is None
    assert ahead.km_year(82.0) == 29900 and ahead.km_year(None) is None


def test_the_home_tiles_say_what_is_coming(client):
    vid = create_vehicle(client, "Diesel Car")
    today = date.today()
    with db.tx() as conn:
        for back, km in ((60, 100000), (30, 103000), (0, 106000)):
            conn.execute(
                "INSERT INTO odometer(vehicle_id, date, odometer_km) VALUES(?,?,?)", (vid, (today - timedelta(days=back)).isoformat(), km)
            )
        conn.execute(
            "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, full_tank) VALUES(?,?,?,?,1)", (vid, today.isoformat(), 106000, 40)
        )
        conn.execute(
            "INSERT INTO tasks(vehicle_id, title, interval_km, last_km, last_date) VALUES(?,?,?,?,?)",
            (vid, "Reduktionsmittel (AdBlue®)", 12000, 104000, today.isoformat()),
        )
        for key, value in (("adblue_level_pct", "70"), ("adblue_range_km", "11000"), ("range_km", "560")):
            connectors._store(conn, vid, key, value)
    home = client.get(f"/v/{slug(vid)}").text
    assert (
        "AdBlue 70 %" in home
        and "lasts about 11,000 km" in home
        and "Reduktionsmittel" not in home.split('class="wd-grid"')[-1].split("</main>")[0]
    )
    assert "Next refuel in about 5 days" in home and "a year" in home


def test_an_old_range_says_nothing_about_the_next_refuel():
    now = datetime.now(UTC)
    assert (
        ahead.fresh_range({"range_km": ("560", now)}) == 560 and ahead.fresh_range({"range_km": ("560", now - timedelta(days=5))}) is None
    )


def _tile(html: str, key: str) -> str:
    """The markup of one widget on Home, up to the next one."""
    return re.search(rf'data-k="{key}".*?(?=<div class="wd-slot |<section|<dialog)', html, re.S).group(0)


def test_only_a_job_about_the_fluid_alone_is_called_adblue():
    for title in (
        "AdBlue",
        "Ad Blue",
        "AdBlue nachfüllen",
        "Reduktionsmittel (AdBlue®)",
        "Harnstofflösung auffüllen",
        "AdBlue-Füllstand prüfen",
        "Urea refill",
        "Uzupełnienie płynu AdBlue",
        "Faire l'appoint d'AdBlue",
        "AdBlue 10 L",
    ):
        assert ahead.short_job(title) == "AdBlue", title
    for title in (
        "Replace AdBlue filter",
        "Harnstoffpumpe tauschen",
        "Ölwechsel und AdBlue nachfüllen",
        "AdBlue-Sensor",
        "Czyszczenie wtryskiwacza AdBlue",
        "Head bluetooth update",
        "Bureau",
    ):
        assert ahead.short_job(title) == title, title


def test_a_level_alone_is_not_green_when_the_tank_is_nearly_empty_and_no_number_is_no_figure():
    work = {"shown": [SimpleNamespace(title="AdBlue")]}
    now = datetime.now(UTC)

    def tile(**live):
        return ahead.adblue(work, {k: (v, now) for k, v in live.items()}, 2400)

    assert [tile(adblue_level_pct=v)["tone"] for v in ("3", "12", "70")] == ["over", "soon", ""]
    assert tile(adblue_level_pct="nan") is None and tile(adblue_level_pct="inf", adblue_range_km="x") is None
    assert ahead.fresh_range({"range_km": ("nan", now)}) is None and ahead.fresh_range({"range_km": ("inf", now)}) is None


def test_an_empty_tank_is_today_and_no_refuel_is_foretold_years_ahead():
    assert ahead.refuel_days(0, 40.0) == 0 and ahead.refuel_days(500, 10.0) == 50
    assert ahead.refuel_days(500, 0.05) is None and ahead.refuel_days(-1, 10.0) is None


def _car(client, title, done_at_km, adblue_range="11000"):
    vid = create_vehicle(client, "Diesel Car")
    today = date.today()
    with db.tx() as conn:
        for back, km in ((60, 100000), (0, 106000)):
            conn.execute(
                "INSERT INTO odometer(vehicle_id, date, odometer_km) VALUES(?,?,?)", (vid, (today - timedelta(days=back)).isoformat(), km)
            )
        conn.execute(
            "INSERT INTO tasks(vehicle_id, title, interval_km, last_km, last_date) VALUES(?,?,?,?,?)",
            (vid, title, 30000, done_at_km, today.isoformat()),
        )
        for key, value in (("adblue_level_pct", "70"), ("adblue_range_km", adblue_range)):
            connectors._store(conn, vid, key, value)
    return vid


def test_an_overdue_job_that_only_names_adblue_keeps_its_name_and_colour(client):
    vid = _car(client, "Replace AdBlue filter", 60000)
    tile = _tile(client.get(f"/v/{slug(vid)}").text, "service")
    assert "Replace AdBlue filter" in tile and "st-warn" in tile and "lasts about" not in tile


def test_the_workshop_tile_is_not_calm_while_the_car_says_adblue_is_low(client):
    vid = _car(client, "AdBlue", 106000, adblue_range="500")  # the plan: nothing due for 30,000 km
    tile = _tile(client.get(f"/v/{slug(vid)}").text, "service")
    assert "st-warn" in tile and "wd-calm-" not in tile
    with db.tx() as conn:
        connectors._store(conn, vid, "adblue_range_km", "2000")  # yellow: shown "within 30 / 90 days", not under "overdue only"
    tile = _tile(client.get(f"/v/{slug(vid)}").text, "service")
    assert "st-soon" in tile and "wd-calm-over" in tile and "wd-calm-w" not in tile


def test_the_year_is_a_round_figure_in_miles_too(client):
    vid = _car(client, "Oil change", 106000)
    client.post("/settings/units", data={"units": "us"})
    assert "about 22,700 mi a year" in client.get(f"/v/{slug(vid)}").text  # (36,500 km: 22,680 mi)


def test_no_pace_is_worked_out_for_the_tiles_while_both_are_switched_off(client, monkeypatch):
    vid = _car(client, "Oil change", 106000)
    with db.tx() as conn:
        conn.execute("DELETE FROM tasks")  # (the plan counts its own kilometres at the pace, too)
    client.post(f"/v/{slug(vid)}/widgets", data={"k": ["fuel", "odometer"]})  # both off
    real, asked = summary.km_per_day, []

    def spy(*args, **kwargs):
        asked.append(sys._getframe(1).f_code.co_name)
        return real(*args, **kwargs)

    monkeypatch.setattr(summary, "km_per_day", spy)
    assert client.get(f"/v/{slug(vid)}").status_code == 200
    assert "vehicle_overview" not in asked


def test_the_detailed_level_shows_as_many_rows_as_chosen(client):
    from carassistant import summary

    assert summary.deep_count("auto") == summary.DEEP_DUE and summary.deep_count("all") is None and summary.deep_count("3") == 3
    vid = create_vehicle(client, "Plan Car")
    with db.tx() as conn:
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km) VALUES(?,?,?)", (vid, date.today().isoformat(), 50000))
        for n in range(10):
            conn.execute(
                "INSERT INTO tasks(vehicle_id, title, interval_km, last_km, last_date) VALUES(?,?,?,?,?)",
                (vid, f"Job {n}", 20000 + n * 1000, 45000, date.today().isoformat()),
            )
        three = summary.workshop_outlook(conn, vid, 50000, deep=3)
        every = summary.workshop_outlook(conn, vid, 50000, deep=None)
    assert len(three["deep"]) == 3 and three["deep_more"] == 7 and len(every["deep"]) == 10 and every["deep_more"] == 0
    assert 'name="opt_service_count"' in client.get(f"/v/{slug(vid)}/widgets").text


def test_an_overdue_job_keeps_the_tile_however_few_rows_are_chosen(client):
    from carassistant import summary

    vid = create_vehicle(client, "Late Car")
    old = (date.today() - timedelta(days=900)).isoformat()
    with db.tx() as conn:
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km) VALUES(?,?,?)", (vid, date.today().isoformat(), 50000))
        for n in range(3):
            conn.execute(
                "INSERT INTO tasks(vehicle_id, title, interval_km, last_km, last_date) VALUES(?,?,?,?,?)",
                (vid, f"Soon {n}", 5000, 45100 + n, date.today().isoformat()),
            )
        conn.execute("INSERT INTO tasks(vehicle_id, title, interval_months, last_date) VALUES(?,?,?,?)", (vid, "Long overdue", 12, old))
        got = summary.workshop_outlook(conn, vid, 50000, deep=3)
    assert got["late"] is True and got["days_min"] < 0


def test_a_saved_tile_size_survives_the_new_row_count(client):
    import json

    from carassistant import widgets

    vid = create_vehicle(client, "Sized Car")
    with db.tx() as conn:
        db.set_setting(
            conn, f"home.widgets.{vid}", json.dumps([{"k": "service", "s": "m", "on": True}, {"k": "appointments", "s": "m", "on": True}])
        )
        got = {w.key: w.size for w in widgets.layout(conn, vid)}
    assert got["service"] == "m" and got["appointments"] == "m"


def test_a_car_without_any_source_says_it_once(client):
    vid = create_vehicle(client, "Bare Car")
    page = client.get(f"/v/{slug(vid)}/security").text
    assert page.count("Not reported yet") == 1 and "does not report anything yet" not in page
