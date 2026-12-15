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
