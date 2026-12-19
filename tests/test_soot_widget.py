"""The soot filter tile of a diesel (soot.py, templates/widgets/dpf.html): only for a diesel, only with a value, and a colour only from the limits the PERSON wrote in."""

from datetime import UTC, datetime

from tests.test_web import create_vehicle, slug

from carassistant import db, soot, widgets


def _live(**values) -> dict:
    now = datetime.now(UTC)
    return {key: (str(value), now) for key, value in values.items()}


def test_no_limit_of_its_own_no_colour_no_bar():
    got = soot.report(_live(dpf_soot_g=15.8, dpf_regen_km_since=169.7), {})
    assert got["ready"] and got["tone"] == "" and got["fill"] is None and got["soot"] == 15.8


def test_the_limits_of_the_person_set_the_tone():
    opts = {"soot_warn": "15", "soot_red": "30"}
    assert soot.report(_live(dpf_soot_g=9), opts)["tone"] == "ok"
    assert soot.report(_live(dpf_soot_g=15), opts)["tone"] == "soon"
    assert soot.report(_live(dpf_soot_g=31), opts)["tone"] == "overdue"
    assert (
        soot.report(_live(dpf_soot_g=15), {"soot_warn": "30", "soot_red": "15"})["tone"] == "soon"
    )  # a swapped pair is read the right way round
    only_red = soot.report(_live(dpf_soot_g=20), {"soot_red": "40"})
    assert only_red["tone"] == "ok" and 49 < only_red["fill"] < 51


def test_the_ash_limit():
    got = soot.report(_live(oil_ash_g=70), {"ash_max": "80"})
    assert got["ash_tone"] == "soon" and soot.report(_live(oil_ash_g=4.7), {"ash_max": "80"})["ash_tone"] == "ok"
    assert soot.report(_live(oil_ash_g=4.7), {})["ash_tone"] == ""


def test_nothing_without_a_value():
    assert soot.report({}, {"soot_warn": "15"})["ready"] is False


def test_only_a_diesel_is_offered_the_tile(client):
    diesel = create_vehicle(client, fuel="diesel")
    petrol = create_vehicle(client, fuel="petrol", name="Petrol car")
    with db.tx() as conn:
        assert "dpf" in {w.key for w in widgets.registry(conn, diesel)}
        assert "dpf" not in {w.key for w in widgets.registry(conn, petrol)}


def test_the_tile_shows_the_figures_and_the_limits(client):
    vid = create_vehicle(client, fuel="diesel")
    s = slug(vid)
    client.post(
        f"/v/{s}/widgets",
        data={"k": ["dpf"], "on_dpf": "1", "opt_dpf_soot_warn": "15", "opt_dpf_soot_red": "30", "opt_dpf_detail": "detailed"},
    )
    with db.tx() as conn:
        for key, value in (("dpf_soot_g", "15.8"), ("dpf_regen_km_since", "169.7"), ("dpf_regen_h_since", "3.6"), ("oil_ash_g", "4.7")):
            conn.execute(
                "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)",
                (vid, key, value, datetime.now(UTC).isoformat(timespec="seconds")),
            )
    html = client.get(f"/v/{s}").text
    assert "15,8" in html or "15.8" in html
    assert "st-soon" in html
    assert "4,7" in html or "4.7" in html


def test_the_soot_filter_page_shows_the_values_the_meaning_and_the_limits(client):
    """The tile opens a page: what the car reports now, what the values mean, the limits of the person (none of the app's own)."""
    vid = create_vehicle(client, "Diesel")
    page = client.get(f"/v/{slug(vid)}/soot")
    assert page.status_code == 200 and "does not report any value" in page.text  # nothing reported yet
    assert "What the values mean" in page.text and "Your limits" in page.text and "never a diagnosis" in page.text
    now = datetime.now(UTC).isoformat()
    with db.tx() as conn:
        for key, value in (("dpf_soot_g", "15.8"), ("dpf_regen_km_since", "170"), ("dpf_regen_aborted", "2"), ("oil_ash_g", "4.7")):
            conn.execute("INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES (?, ?, ?, ?)", (vid, key, value, now))
    page = client.get(f"/v/{slug(vid)}/soot").text
    assert "15.8 g" in page and "Interrupted regenerations" in page and "4.7 g" in page and "does not report" not in page
    assert 'href="/v/' in client.get(f"/v/{slug(vid)}").text and "/soot" in client.get(f"/v/{slug(vid)}").text  # the tile links to the page


def test_the_scale_has_zones_and_a_mark_where_the_soot_is_now():
    got = soot.report(_live(dpf_soot_g=0.2, oil_ash_g=40), {"soot_warn": "40", "soot_red": "60", "ash_max": "80"})
    assert (
        got["scale"]["warn_at"] == 53.3 and got["scale"]["red_at"] == 80.0 and got["scale"]["mark"] == 1.5
    )  # the mark never sits outside the bar
    assert got["ash_fill"] == 50.0
    assert soot.report(_live(dpf_soot_g=99), {"soot_red": "60"})["scale"]["mark"] == 98.5  # far above the limit: the mark stays inside
    assert soot.report(_live(dpf_soot_g=5), {})["scale"] is None  # no limits of the person: no scale, no colour


def test_the_page_joins_a_figure_and_its_unit_with_a_no_break_space(client):
    client.keep_nbsp = True
    vid = create_vehicle(client, "Diesel")
    now = datetime.now(UTC).isoformat()
    with db.tx() as conn:
        conn.execute("INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES (?, 'dpf_soot_g', '15.8', ?)", (vid, now))
    assert "15.8\u00a0g" in client.get(f"/v/{slug(vid)}/soot").text


def test_the_battery_tile_turns_yellow_below_11_9_volts():
    from carassistant import battery12

    assert battery12.report(_live(battery_12v_v=12.6))["tone"] == "ok"
    low = battery12.report(_live(battery_12v_v=11.8))
    assert low["tone"] == "soon" and 0 < low["mark"] < low["warn_at"]
    assert battery12.report(_live(battery_12v_v=11.9))["tone"] == "ok"  # exactly the limit is still fine
    assert battery12.report({})["ready"] is False and battery12.report(_live(battery_12v_v="x"))["ready"] is False


def test_limits_the_car_reports_win_over_the_persons_own_one_by_one():
    got = soot.report(
        _live(dpf_soot_g=45, dpf_soot_warn_g=40, dpf_soot_max_g=50, oil_ash_max_g=80, oil_ash_g=8),
        {"soot_warn": "15", "soot_red": "30", "ash_max": "40"},
    )
    assert got["from_car"] and got["warn"] == 40 and got["red"] == 50 and got["ash_max"] == 80 and got["tone"] == "soon"
    part = soot.report(_live(dpf_soot_g=45, dpf_soot_warn_g=40), {"soot_red": "60"})  # the car gives one, the person the other
    assert part["warn"] == 40 and part["red"] == 60 and part["from_car"]
    alone = soot.report(_live(dpf_soot_g=45), {"soot_warn": "15"})
    assert alone["warn"] == 15 and not alone["from_car"]  # nothing from the car: the person's figures, as before
