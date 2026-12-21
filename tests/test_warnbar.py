"""The warning bar under the car (warnbar.py): only what needs a look, per car switchable, a preview with made-up values that never writes data."""

from datetime import UTC, datetime, timedelta

from tests.test_web import create_vehicle, slug

from carassistant import db, warnbar


def _live(vid: int, **values) -> None:
    with db.tx() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)",
                (vid, key, str(value), datetime.now(UTC).isoformat(timespec="seconds")),
            )


def _chips(html: str) -> list[str]:
    import re

    return re.findall(r'class="wchip (?:soon|bad|go)"[^>]*title="([^"]*)"', html)


def test_a_car_with_nothing_to_report_has_no_bar(client):
    vid = create_vehicle(client)
    html = client.get(f"/v/{slug(vid)}").text
    assert 'role="list" data-wbar' not in html  # no bar (the list of all fields in the editor is another element)


def test_the_choices_of_a_car_are_kept_and_kept_in_range(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        assert warnbar.load(conn, vid) == {"off": [], "limits": warnbar.DEFAULT_LIMITS, "preview": False}
        warnbar.save(conn, vid, {"on_diag": "1", "lim_hu_days": "90", "lim_battery_v": "99", "lim_oil_pct": "abc", "preview": "1"})
        got = warnbar.load(conn, vid)
    assert "diag" not in got["off"] and "hu" in got["off"] and "dpf" in got["off"]  # a field without its switch is off
    assert got["limits"]["hu_days"] == 90 and got["limits"]["battery_v"] == 13.0  # a limit stays in its range
    assert got["limits"]["oil_pct"] == warnbar.DEFAULT_LIMITS["oil_pct"] and got["preview"] is True  # no number: the default stays


def test_a_bad_stored_value_does_not_break_the_page(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        db.set_setting(conn, f"warnbar.{vid}", "{not json")
        assert warnbar.load(conn, vid)["off"] == []
        db.set_setting(conn, f"warnbar.{vid}", '{"off": "x", "limits": {"hu_days": true, "nope": 1}, "preview": "yes"}')
        got = warnbar.load(conn, vid)
    assert got["limits"] == warnbar.DEFAULT_LIMITS and got["preview"] is False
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
    form = {f"on_{i}": "1" for i in warnbar.IDS if i != "battery"}
    assert client.post(f"/v/{s}/warnbar", data=form).status_code in (200, 303)
    assert not any("12 V" in c for c in _chips(client.get(f"/v/{s}").text))
    other = create_vehicle(client, name="Other", fuel="diesel")
    _live(other, battery_12v_v=11.2)
    assert any("12 V" in c for c in _chips(client.get(f"/v/{slug(other)}").text))  # another car keeps its own choice


def test_the_preview_shows_every_field_and_writes_no_data(client):
    vid = create_vehicle(client, fuel="diesel")
    s = slug(vid)
    with db.tx() as conn:
        before = conn.execute("SELECT COUNT(*) FROM live WHERE vehicle_id = ?", (vid,)).fetchone()[0]
    form = {f"on_{i}": "1" for i in warnbar.IDS} | {"preview": "1"}
    client.post(f"/v/{s}/warnbar", data=form)
    html = client.get(f"/v/{s}").text
    assert len(_chips(html)) == len(warnbar.IDS) and 'role="list" data-wbar' in html  # many fields: only the icons
    assert 'class="wchip bad"' in html and 'class="wchip soon"' in html
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM live WHERE vehicle_id = ?", (vid,)).fetchone()[0] == before
    client.post(f"/v/{s}/warnbar", data={f"on_{i}": "1" for i in warnbar.IDS})  # preview off again
    assert 'role="list" data-wbar' not in client.get(f"/v/{s}").text


def test_the_settings_of_the_car_tab_show_the_card(client):
    vid = create_vehicle(client)
    html = client.get(f"/settings/car?car={slug(vid)}").text
    assert 'id="warnbar"' in html and 'name="lim_hu_days"' in html and 'name="preview"' in html
    assert all(f'name="on_{i}"' in html for i in warnbar.IDS)


def test_the_choices_travel_with_the_car_backup():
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
