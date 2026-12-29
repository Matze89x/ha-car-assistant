"""The warning bar under the car (warnbar.py): only what needs a look, per car switchable, set up on the dashboard."""

import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

from tests.test_web import create_vehicle, slug

from carassistant import db, warnbar


def _live(vid: int, **values) -> None:
    with db.tx() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)",
                (vid, key, str(value), datetime.now(UTC).isoformat(timespec="seconds")),
            )


def _edit(client, s: str, **data):
    """What the editor on the dashboard sends (a switch, the limits of one field)."""
    answer = client.post(f"/v/{s}/warnbar/field", data={k: str(v) for k, v in data.items()})
    assert answer.status_code == 200, answer.text
    return answer.json()


def _stored(vid: int) -> str:
    with db.tx() as conn:
        return db.get_setting(conn, f"warnbar.{vid}", "")


def _input(html: str, key: str) -> str:
    """The text of the limit field ``lim_<key>`` of the window of the editor."""
    return re.search(rf'name="lim_{key}" value="([^"]*)"', html).group(1)


def _chips(html: str) -> list[str]:
    return re.findall(r'class="wchip (?:soon|bad|go)"[^>]*title="([^"]*)"', html)


def test_a_car_with_nothing_to_report_has_no_bar(client):
    vid = create_vehicle(client)
    html = client.get(f"/v/{slug(vid)}").text
    assert 'role="list" data-wbar' not in html  # no bar (the list of all fields in the editor is another element)


def test_the_choices_of_a_car_are_kept_and_kept_in_range(client):
    vid = create_vehicle(client)
    s = slug(vid)
    with db.tx() as conn:
        assert warnbar.load(conn, vid) == {"off": [], "limits": warnbar.DEFAULT_LIMITS}
    _edit(client, s, id="diag", on=0)
    _edit(client, s, id="dpf", on=0)
    assert _edit(client, s, id="hu", lim_hu_days=90)["limits"] == {"hu_days": "90"}
    assert _edit(client, s, id="battery", lim_battery_v="99")["limits"] == {
        "battery_v": "13",
        "battery_pct": "50",
    }  # a limit stays in its range (the field has two)
    assert _edit(client, s, id="oil", lim_oil_pct="abc")["limits"] == {"oil_pct": "25"}  # no number: the default
    with db.tx() as conn:
        got = warnbar.load(conn, vid)
    assert got["off"] == ["diag", "dpf"]
    assert got["limits"] == warnbar.DEFAULT_LIMITS | {"hu_days": 90.0, "battery_v": 13.0}


def test_one_change_leaves_everything_else_exactly_as_it_was(client):
    vid = create_vehicle(client)
    s = slug(vid)
    _edit(client, s, id="diag", on=0)
    _edit(client, s, id="hu", lim_hu_days="90")
    _edit(client, s, id="service", lim_service_days="45", lim_service_km="2000")
    before = json.loads(_stored(vid))

    _edit(client, s, id="oil", lim_oil_pct="30")  # limits only: no field is switched (a missing ``on`` is not "off")
    after = json.loads(_stored(vid))
    assert after == before | {"limits": before["limits"] | {"oil_pct": 30.0}}

    _edit(client, s, id="oil", on=0)  # the switch only: the limits stay
    assert json.loads(_stored(vid))["limits"] == after["limits"] and json.loads(_stored(vid))["off"] == ["diag", "oil"]
    _edit(client, s, id="oil", on=1)
    assert json.loads(_stored(vid)) == after

    _edit(client, s, id="hu", lim_oil_pct="80", lim_appt_days="3")  # a limit of another field is not taken
    assert json.loads(_stored(vid)) == after
    _edit(client, s, id="nothing", on=0, lim_hu_days="1")  # an unknown field changes nothing
    assert json.loads(_stored(vid)) == after


def test_empty_and_impossible_numbers_give_the_default_and_a_comma_counts(client):
    vid = create_vehicle(client)
    s = slug(vid)
    for text in ("", "  ", "nan", "inf", "-inf", "1e999", "12 volts"):
        _edit(client, s, id="battery", lim_battery_v="12,4")
        with db.tx() as conn:
            assert warnbar.load(conn, vid)["limits"]["battery_v"] == 12.4
        assert _edit(client, s, id="battery", lim_battery_v=text)["limits"] == {"battery_v": "11.9", "battery_pct": "50"}, text
        assert json.loads(_stored(vid))["limits"] == {}
    assert _edit(client, s, id="frost", lim_frost_c="-4")["limits"] == {"frost_c": "-4"}
    assert _edit(client, s, id="frost", lim_frost_c="-0,02")["limits"] == {"frost_c": "0"}  # never "-0"


def test_the_limits_are_shown_and_typed_in_the_units_of_the_person(client):
    vid = create_vehicle(client)
    s = slug(vid)
    client.post("/settings/units", data={"units": "us", "currency": "USD"})
    html = client.get(f"/v/{s}").text
    assert "AdBlue: warn at this range (mi)" in html and "Coolant: warn from this temperature (°F)" in html
    assert (_input(html, "adblue_km"), _input(html, "service_km"), _input(html, "coolant_c"), _input(html, "frost_c")) == (
        "1491",
        "621",
        "230",
        "37.4",
    )
    assert _input(html, "hu_days") == "60" and _input(html, "battery_v") == "11.9"  # days and volts are the same everywhere

    # Save without a change: the shown figures are rounded, what is stored stays exactly (nothing is written as a changed limit)
    _edit(client, s, id="adblue", lim_adblue_km="1491")
    _edit(client, s, id="frost", lim_frost_c="37.4")
    assert json.loads(_stored(vid))["limits"] == {}

    assert _edit(client, s, id="adblue", lim_adblue_km="1500")["limits"] == {"adblue_km": "1500"}
    assert _edit(client, s, id="coolant", lim_coolant_c="212")["limits"] == {"coolant_c": "212"}
    assert _edit(client, s, id="frost", lim_frost_c="100")["limits"] == {"frost_c": "50"}  # the range is that of the stored value
    with db.tx() as conn:
        limits = warnbar.load(conn, vid)["limits"]
    assert abs(limits["adblue_km"] - 2414.0) < 0.1 and limits["coolant_c"] == 100 and limits["frost_c"] == 10


def test_a_value_stored_before_the_change_still_shows_and_survives(client):
    """What the card of the settings once wrote (the same JSON): shown in the window of its field, and no other change touches it."""
    vid = create_vehicle(client)
    s = slug(vid)
    old = '{"off":["washer","stale"],"limits":{"hu_days":90.0,"adblue_km":3000.5,"battery_v":12.15},"preview":false}'
    with db.tx() as conn:
        db.set_setting(conn, f"warnbar.{vid}", old)
    html = client.get(f"/v/{s}").text
    assert (_input(html, "hu_days"), _input(html, "adblue_km"), _input(html, "battery_v")) == ("90", "3000", "12.2")
    assert re.search(r'data-field="washer"[^>]*aria-pressed="false"', html)
    _edit(client, s, id="adblue", lim_adblue_km="3000")  # Save with the shown (rounded) figure
    _edit(client, s, id="battery", lim_battery_v="12.2")
    kept = {k: v for k, v in json.loads(old).items() if k != "preview"}  # (the preview of an older version is not stored again)
    assert json.loads(_stored(vid)) == kept
    _edit(client, s, id="oil", lim_oil_pct="40")
    assert json.loads(_stored(vid))["limits"] == {"hu_days": 90.0, "adblue_km": 3000.5, "battery_v": 12.15, "oil_pct": 40.0}
    assert json.loads(_stored(vid))["off"] == ["washer", "stale"]


def test_off_and_limits_travel_with_the_car_backup_and_come_back(client):
    from carassistant import vehiclebackup

    vid = create_vehicle(client)
    s = slug(vid)
    _edit(client, s, id="stale", on=0)
    _edit(client, s, id="service", lim_service_km="2500")
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
        conn.execute("DELETE FROM settings WHERE key = ?", (f"warnbar.{vid}",))
    with db.tx() as conn:
        new = vehiclebackup.restore(conn, data)
    with db.tx() as conn:
        assert warnbar.load(conn, new) == {"off": ["stale"], "limits": warnbar.DEFAULT_LIMITS | {"service_km": 2500.0}}


def test_a_bad_stored_value_does_not_break_the_page(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        db.set_setting(conn, f"warnbar.{vid}", "{not json")
        assert warnbar.load(conn, vid)["off"] == []
        db.set_setting(conn, f"warnbar.{vid}", '{"off": "x", "limits": {"hu_days": true, "nope": 1}, "preview": "yes"}')
        got = warnbar.load(conn, vid)
    assert got == {"off": [], "limits": warnbar.DEFAULT_LIMITS}
    assert client.get(f"/v/{slug(vid)}").status_code == 200


def test_real_values_make_fields_yellow_or_red_and_lead_to_their_page(client):
    vid = create_vehicle(client, fuel="diesel")
    _live(vid, battery_12v_v=11.2, adblue_range_km=500, dpf_regen_aborted=3, oil_level_pct=60)
    html = client.get(f"/v/{slug(vid)}").text
    chips = " | ".join(_chips(html))
    assert "12 V" in chips and "AdBlue" in chips and "Particulate filter" in chips and "Oil" not in chips
    assert 'class="wchip bad"' in html  # 11.2 V is more than 0.4 V under the limit: red
    assert f'href="/v/{slug(vid)}/soot" class="wchip' in html  # the soot filter leads to its page


def test_the_inspection_shows_only_two_months_before_its_date(client):
    vid = create_vehicle(client)
    s = slug(vid)
    later = (datetime.now(UTC) + timedelta(days=200)).date().isoformat()
    soon = (datetime.now(UTC) + timedelta(days=20)).date().isoformat()
    client.post(f"/v/{s}/appointments", data={"title": "HU", "due_date": later, "kind": "inspection"})
    assert "Inspection" not in " ".join(_chips(client.get(f"/v/{s}").text))
    with db.tx() as conn:
        conn.execute("UPDATE appointments SET due_date = ? WHERE vehicle_id = ?", (soon, vid))
    assert any(c.startswith("Inspection") for c in _chips(client.get(f"/v/{s}").text))


def test_a_field_can_be_switched_off_per_car(client):
    vid = create_vehicle(client, fuel="diesel")
    s = slug(vid)
    _live(vid, battery_12v_v=11.2)
    assert any("12 V" in c for c in _chips(client.get(f"/v/{s}").text))
    _edit(client, s, id="battery", on=0)
    assert not any("12 V" in c for c in _chips(client.get(f"/v/{s}").text))
    other = create_vehicle(client, name="Other", fuel="diesel")
    _live(other, battery_12v_v=11.2)
    assert any("12 V" in c for c in _chips(client.get(f"/v/{slug(other)}").text))  # another car keeps its own choice


def test_no_field_shows_made_up_values_even_where_an_older_version_stored_the_preview(client):
    vid = create_vehicle(client, fuel="diesel")
    s = slug(vid)
    with db.tx() as conn:
        db.set_setting(conn, f"warnbar.{vid}", '{"off":[],"limits":{},"preview":true}')
    html = client.get(f"/v/{s}").text
    assert 'role="list" data-wbar' not in html and 'name="preview"' not in html  # a car without data: no bar, no switch
    _edit(client, s, preview=1)  # a page that is still open from before changes nothing
    assert 'role="list" data-wbar' not in client.get(f"/v/{s}").text
    assert json.loads(_stored(vid)) == {"off": [], "limits": {}}


def test_the_warning_bar_is_edited_on_the_dashboard_and_nowhere_else(client):
    vid = create_vehicle(client)
    s = slug(vid)
    html = client.get(f"/settings/car?car={s}").text
    assert 'id="warnbar"' not in html and 'name="lim_hu_days"' not in html and 'name="preview"' not in html
    assert client.post(f"/v/{s}/warnbar", data={"preview": "1"}).status_code in (404, 405)
    html = client.get(f"/v/{s}").text
    assert 'id="wbopt"' in html and all(f'data-field="{i}"' in html for i in warnbar.IDS)  # every field opens its window
    assert all(f'name="lim_{key}"' in html for _, key, *_ in warnbar.LIMITS)  # ... which holds its limits
    assert 'name="preview"' not in html and 'name="on" value="1"' in html
    for fid in ("fuel", "charging", "refuel"):  # their levels are those of the energy of the car: the window says so and links there
        assert re.search(rf'data-field="{fid}"[^>]* data-energy', html)
    assert f'href="/v/{s}/vehicle?mode=form&amp;open=energy"' in html


def test_only_an_alarm_that_has_gone_off_blinks(client):
    vid = create_vehicle(client, fuel="diesel")
    s = slug(vid)
    _live(vid, battery_12v_v=11.2, brake_pad_warning="yes")  # red fields, none of them blinks
    for state in ("armed", "disarmed", "off"):
        _live(vid, alarm_state=state)
        html = client.get(f"/v/{s}").text
        assert 'class="wchip bad"' in html and "data-blink" not in html, state
    _live(vid, alarm_state="triggered")
    html = client.get(f"/v/{s}").text
    blinking = re.findall(r'class="wchip bad" data-blink data-chip="alarm" role="listitem" title="([^"]*)"', html)
    assert blinking == ["Alarm system: Alarm"] and html.count("data-blink") == 1  # ONE field, not the editor's
    _edit(client, s, id="alarm", on=0)
    assert "data-blink" not in client.get(f"/v/{s}").text
    _edit(client, s, id="alarm", on=1)
    assert client.get(f"/v/{s}").text.count("data-blink") == 1


def test_the_blinking_only_moves_for_who_wants_motion_and_never_more_than_three_times_a_second():
    css = (Path(__file__).resolve().parents[1] / "carassistant/app/carassistant/static/pc-core.css").read_text(encoding="utf-8")
    start = css.index(".wbar .wchip[data-blink] {")
    block = css[start : css.index("\n}", start) + 2]
    motion = block.index("@media (prefers-reduced-motion: no-preference)")
    assert (
        "animation" not in block[:motion] and "radial-gradient(circle, rgba(var(--overdue-rgb)" in block[:motion]
    )  # without motion: it stands, red
    assert "animation: wc-alarm" in block[motion:] and "animation: wc-ring" in block[motion:]
    speeds = [float(x) for x in re.findall(r"animation: wc-(?:alarm|ring) ([\d.]+)s", block)]
    assert len(speeds) == 2 and len(set(speeds)) == 1 and 1 / speeds[0] <= 3  # glow and ring run together, at most three times a second
    assert css.count("wc-alarm") == 2 and css.count("wc-ring") == 2  # nothing else flashes with them


def test_the_choices_are_a_setting_of_the_car_that_the_backup_knows():
    from carassistant import vehiclebackup

    assert "warnbar" in vehiclebackup.SETTINGS


def test_the_additive_plan_fills_the_field(client):
    """The integration *Additive* (its plan) fills the field without any channel: an additive to add (go), its question open (soon), nothing to say (no field)."""
    from carassistant import db, i18n, units, warnbar

    client.post("/vehicles", data={"fuel2_type": "", "name": "Plan Car", "fuel_type": "diesel"})
    t = i18n.translator("en")

    def plan(show, dose, ask):
        return [{"addon_id": "additive", "plan": {"on": True, "show": show, "next": {"dose": dose}, "ask": ask}}]

    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()[0]
        live = {}  # nothing delivered: only the plan can fill the field
        for rows in (plan(True, True, None), plan(True, False, {"at": 1}), plan(False, True, None), plan(True, False, None)):
            fields = {f["id"]: f for f in warnbar.all_fields(conn, vid, t, units.of(), lambda v, d=0: str(v), live, rows)}
            assert fields["additive"]["channel"] is True
            assert warnbar.additive_plan(conn, vid, rows) is not None
        assert warnbar.additive_plan(conn, vid, []) is None
        assert (
            warnbar.additive_plan(conn, vid, [{"addon_id": "additive", "plan": "broken"}]) is None
        )  # (a state that is not a plan never breaks the page)


def test_the_ash_of_the_oil_filter_warns_from_nine_tenths_of_its_limit(client):
    """Channels ``oil_ash_g`` / ``oil_ash_max_g``: yellow from 90 % of the limit, red at it, nothing below."""
    from carassistant import db, i18n, units, warnbar

    client.post("/vehicles", data={"fuel2_type": "", "name": "Ash Car", "fuel_type": "diesel"})
    t = i18n.translator("en")
    with db.tx() as conn:
        car = conn.execute("SELECT * FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()

        def tone(ash):
            from datetime import UTC, datetime

            at = datetime.now(UTC)
            live = {"oil_ash_g": (str(ash), at), "oil_ash_max_g": ("40", at)}
            items = warnbar.build(
                conn=conn,
                vehicle=car,
                summary={},
                live=live,
                t=t,
                hero=None,
                second=None,
                scan=None,
                messages_n=0,
                opts={},
                units_=units.of(),
                fnum=lambda v, d=0: str(v),
            )
            return next((i["tone"] for i in items if i["id"] == "dpf"), None)

        assert tone(30) is None and tone(36) == "soon" and tone(40) == "bad"
