"""Ways around the rights per person that a second look found - one test each, so none of them comes back."""

# ruff: noqa: F811  (the fixture ``world`` comes from the tests of the table and is named again by every test that asks for it)
from collections import defaultdict

from fastapi.testclient import TestClient

from test_plan_editable import PKG, _install, _refuel, _save, _status
from test_rights_table import PANEL, get, give, post, world  # noqa: F401  (``world`` is a fixture)

PW = "Correct-Horse-7-Battery"
NEW = "Another-Horse-8-Battery"
SITE = {"Origin": "http://testserver"}


def _switch(value):
    from carassistant import db, rights

    with db.tx() as conn:
        db.set_setting(conn, rights.SWITCH, value)


def _rows(sql, *args):
    from carassistant import db

    with db.tx() as conn:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def _as(uid):
    from carassistant import rights

    rights.use(rights.Who(uid=uid, on=True))


def _away():
    from carassistant import rights

    rights.use(rights.NOBODY)


def test_an_own_password_first_on_the_pages_of_a_service_too(world, monkeypatch):
    from carassistant import pluginsvc, proxy, web

    routes = {"/svc/": {"port": 1, "public": False, "pk": 77, "token_header": ""}}
    monkeypatch.setattr(pluginsvc, "_routes", routes)
    monkeypatch.setattr(proxy, "_forward", lambda *a: (200, [("content-type", "text/plain")], b"ok"))
    monkeypatch.setattr(proxy, "_owner", lambda pk: (world.a, "echo-svc"))
    world.post(
        "/account/create", data={"username": "chief", "password": PW, "password2": PW}, headers=world.boss
    )  # (their own way in first)
    _switch("0")  # (the check of a service asks nothing then: the password still has to be an own one)
    added = world.post("/account/users/add", data={"username": "typed", "password": PW, "outside": "1"}, headers=world.boss)
    assert "user_added" in added.headers["location"], added.headers["location"]
    assert _rows("SELECT must_change FROM users WHERE username = 'typed'") == [{"must_change": 1}]
    out = TestClient(proxy.PluginProxy(web.app), client=("203.0.113.7", 5000), follow_redirects=False)
    assert out.post("/login", data={"username": "typed", "password": PW}, headers=SITE).status_code == 303
    page = out.get("/svc/page", headers={"Accept": "text/html"})
    assert page.status_code == 303 and page.headers["location"] == "/password"
    assert out.post("/svc/unlock", headers={**SITE, "X-Requested-With": "frame"}).status_code == 403


def test_home_assistant_is_asked_also_while_the_switch_is_off(world, monkeypatch):
    from carassistant import hausers, worker

    asked = []
    monkeypatch.setattr(hausers, "refresh", lambda *a, **k: asked.append(1))
    _switch("0")
    worker.run_once(defaultdict(float), 0.0)  # (the guest's account is linked to a person of Home Assistant)
    assert asked


def test_a_second_administrator_never_gets_the_first_ones_account(world, monkeypatch):
    from carassistant import halive, hausers

    second = "c" * 32
    head = {"X-Ingress-Path": PANEL, "X-Remote-User-Id": second}
    world.post("/account/create", data={"username": "chief", "password": PW, "password2": PW}, headers=world.boss)
    linked = _rows("SELECT ha_id FROM users WHERE username = 'chief'")[0]["ha_id"]
    _switch("0")
    people = [*halive.users(), {"id": second, "name": "Second", "username": "second", "admin": True, "owner": False, "active": True}]
    monkeypatch.setattr(halive, "users", lambda *a, **k: people)
    monkeypatch.setattr(hausers, "_asked", 0.0)
    page = world.get("/settings/user", headers=head).text
    assert "/account/create" in page and 'value="second"' in page  # their own card: still to be set up, under their name
    assert "acct-pw-dlg" not in page  # and no way to the first one's password from "their" card
    assert (
        "m=acct_created"
        in world.post("/account/create", data={"username": "second", "password": PW, "password2": PW}, headers=head).headers["location"]
    )
    assert _rows("SELECT username, ha_id FROM users WHERE username IN ('chief', 'second') ORDER BY username") == [
        {"username": "chief", "ha_id": linked},
        {"username": "second", "ha_id": second},
    ]


def test_the_address_of_a_cars_own_web_app_asks_like_the_car(world):
    assert get(world, "/app/alpha-wagon").status_code == 404
    give(world.a, "view")
    assert get(world, "/app/alpha-wagon").status_code == 200
    assert get(world, "/app/bravo-coupe").status_code == 404 and get(world, "/app/no-such-car").status_code == 404
    assert world.get("/app/alpha-wagon", headers=world.boss).status_code == 200


def test_a_paper_of_costs_is_no_file_for_who_may_not_see_the_costs(world):
    from carassistant import db, docfiles, filestore

    with db.tx() as conn:
        docfiles.add(conn, world.a, "Secret Invoice.pdf", b"%PDF-1.4 costs", category="invoice", title="x", mime="application/pdf")
        item = conn.execute("SELECT id, folder_id FROM file_items WHERE vehicle_id = ?", (world.a,)).fetchone()
        folder, number = item["folder_id"], item["id"]
    uid = give(world.a, "edit", costs="hidden")
    listing = get(world, f"/v/{world.a}/files?d={folder}").text
    assert "Secret Invoice" not in listing
    assert get(world, f"/v/{world.a}/files/f/{number}").status_code == 404
    assert b"Secret Invoice" not in get(world, f"/v/{world.a}/files/zip?d={folder}").content
    assert "Secret Invoice" in world.get(f"/v/{world.a}/files?d={folder}", headers=world.boss).text

    give(world.a, "edit", costs="view")
    assert "Secret Invoice" in get(world, f"/v/{world.a}/files?d={folder}").text
    _as(uid)
    try:
        with db.tx() as conn:
            try:
                filestore.delete(conn, world.a, [f"d{folder}"])
            except filestore.FileError as exc:
                assert exc.args[0] == "files.err_costs"
            else:
                raise AssertionError("the folder with a paper of Costs was deleted by who may only look at Costs")
    finally:
        _away()


def test_the_files_page_to_look_at_offers_the_files_and_nothing_else(world):
    from carassistant import db, filestore

    with db.tx() as conn:
        filestore.create_folder(conn, world.a, None, "Holiday")
    give(world.a, "view")
    page = get(world, f"/v/{world.a}/files").text
    assert "Holiday" in page and 'class="card fx-list"' in page and "data-readonly" in page
    for gone in ('id="fx-do-move"', 'draggable="true">', "data-fx-pick", 'id="addcard"', 'data-fx="delete"', 'id="fx-a-rename"'):
        assert gone not in page, gone
    give(world.a, "edit")
    page = get(world, f"/v/{world.a}/files").text
    assert 'id="fx-do-move"' in page and 'data-fx="rename"' in page and "data-readonly" not in page
    for admins in ('data-fx="delete"', 'id="fx-a-delete"'):
        assert admins not in page, admins
    assert 'data-fx="delete"' in world.get(f"/v/{world.a}/files", headers=world.boss).text


def test_money_of_a_hidden_function_is_in_no_total(world):
    from carassistant import db, fuelstats

    with db.tx() as conn:
        conn.execute(
            "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, price_total, full_tank) VALUES(?,'2026-01-05',100,10,77,1)", (world.a,)
        )
        conn.execute("INSERT INTO service(vehicle_id, date, title, cost) VALUES(?,'2026-01-06','Oil',55)", (world.a,))
    uid = give(world.a, "view", fuel="hidden")
    _as(uid)
    try:
        with db.tx() as conn:
            assert [e["cost"] for e in fuelstats.expenses(conn, world.a, "month", 1200)] == [55]
            assert "fuel" not in fuelstats.kinds_of(conn, world.a)
            assert fuelstats.overall(conn, world.a)["total_spent"] is None and fuelstats.month_spent(conn, world.a, "2026-01") == 0
            assert fuelstats.price_series(conn, world.a) == [] and fuelstats.intervals(conn, world.a) == []
    finally:
        _away()
    with db.tx() as conn:
        assert sorted(e["cost"] for e in fuelstats.expenses(conn, world.a, "month", 1200)) == [55, 77]


def test_no_drive_being_recorded_for_who_may_not_see_the_trips(world, monkeypatch):
    from datetime import UTC, datetime

    from carassistant import db, web

    drive = {"since": datetime.now(UTC), "start": (50.0, 8.0), "km": 3.0}
    monkeypatch.setattr(web.trips, "running", lambda *a, **k: drive)
    place = {"lat": 50.0, "lon": 8.0}
    uid = give(world.a, "view", trips="hidden")
    _as(uid)
    try:
        with db.tx() as conn:
            assert web._running_drive(conn, world.a, place) is None
    finally:
        _away()


def test_the_breakdown_card_keeps_what_one_may_not_see(world):
    from carassistant import db, emergency

    with db.tx() as conn:
        conn.execute(
            "INSERT INTO fixed_costs(vehicle_id, title, cost, cost_kind, contract_no, start_date)"
            " VALUES(?, 'Insurance', 1, 'insurance', 'POL-123', '2026-01-01')",
            (world.a,),
        )
        conn.execute("INSERT INTO tires(vehicle_id, name, size, mounted) VALUES(?, 'Summer', '205/55 R16', 1)", (world.a,))
    uid = give(world.a, "view", costs="hidden", tires="hidden")
    _as(uid)
    try:
        with db.tx() as conn:
            assert emergency.policy_number(conn, world.a) == "" and emergency._tyres(conn, world.a) == ""
    finally:
        _away()
    with db.tx() as conn:
        assert emergency.policy_number(conn, world.a) == "POL-123" and emergency._tyres(conn, world.a) == "205/55 R16"


def test_the_buttons_of_a_reminder_follow_the_right_for_its_package(world):
    _install(world.a)
    _save(world.a, stops="0,1", names=("Alpha", "Beta", "", ""))
    _refuel(world.a, "2030-01-01", 1000)  # a plain stop: the round moves on
    _status(world.a)
    _refuel(world.a, "2030-02-01", 2000)  # the stop with the additive: asked
    ask = f"/reminders/{PKG['id']}/plan/plan"
    assert ask in world.get(f"/v/{world.a}/fuel", headers=world.boss).text  # (the question is there)
    give(world.a, "view", fuel="edit")  # a package is to look at unless more is said
    assert ask not in get(world, f"/v/{world.a}/fuel").text
    assert post(world, f"/v/{world.a}{ask}", {"answer": "yes"}).status_code == 403
    give(world.a, "view", **{f"pkg:{PKG['id']}": "edit"})  # the fuel page only to look at, the package to use
    page = get(world, f"/v/{world.a}/fuel").text
    assert ask in page and f'data-own-right action="{PANEL}/v/alpha-wagon{ask}"' in page


def test_the_odometer_under_trips_follows_the_right_for_the_overview(world):
    assert world.post(f"/v/{world.a}/odometer/quick", data={"odometer": "1000"}, headers=world.boss).status_code == 303
    give(world.a, "view", trips="edit")
    page = get(world, f"/v/{world.a}/trips?tab=odometer").text
    assert '/delete" data-confirm' not in page.split('class="odo-hist-card"')[1] and 'class="odo-add"' not in page
    give(world.a, "view", overview="edit")
    page = get(world, f"/v/{world.a}/trips?tab=odometer").text
    assert 'class="odo-add"' in page and "data-own-right" in page.split('class="odo-hist-card"')[1]


def test_what_only_an_administrator_may_do_is_not_offered(world):
    from carassistant import db, docfiles

    with db.tx() as conn:
        paper = docfiles.add(conn, world.a, "Bill.pdf", b"%PDF-1.4 bill", category="invoice", title="Bill", mime="application/pdf")
    give(world.a, "edit")
    assert 'data-autosubmit class="cur-icon-form"' not in get(world, f"/v/{world.a}/more").text
    assert 'data-autosubmit class="cur-icon-form"' in world.get(f"/v/{world.a}/more", headers=world.boss).text
    fuel = get(world, f"/v/{world.a}/fuel").text
    assert "/settings/fuelkey" not in fuel and "/settings/fuel-defaults" not in fuel
    assert 'form="inv-cancel"' not in get(world, f"/v/{world.a}/invoices/{paper}").text
    assert 'form="inv-cancel"' in world.get(f"/v/{world.a}/invoices/{paper}", headers=world.boss).text
    passport = get(world, f"/v/{world.a}/vehicle?mode=form").text
    assert 'name="vin"' in passport and 'name="energy_mode"' not in passport and 'name="warn_pct"' not in passport
    theirs = world.get(f"/v/{world.a}/vehicle?mode=form", headers=world.boss).text
    assert 'name="energy_mode"' in theirs and 'name="warn_pct"' in theirs


def test_the_appointment_a_scan_offers_needs_the_appointments(world):
    form = {"name": "Alpha Wagon", "fuel_type": "petrol", "fuel2_type": "", "reg_inspection": "2031-06"}
    count = "SELECT COUNT(*) AS n FROM appointments WHERE vehicle_id = ?"
    give(world.a, "view", passport="edit")
    assert post(world, f"/v/{world.a}/vehicle", form).status_code == 303
    assert _rows(count, world.a) == [{"n": 0}]
    give(world.a, "view", passport="edit", appointments="edit")
    assert post(world, f"/v/{world.a}/vehicle", form).status_code == 303
    assert _rows(count, world.a) == [{"n": 1}]


def test_who_may_edit_security_puts_fault_codes_aside(world):
    put = {"action": "hide", "unit": "01", "code": "P0001"}
    give(world.a, "view")
    assert post(world, f"/v/{world.a}/security/codes", put).status_code == 403
    give(world.a, "view", security="edit")
    assert post(world, f"/v/{world.a}/security/codes", put).status_code != 403  # (404: the car has no such code)
    assert post(world, f"/v/{world.a}/security/discard").status_code == 403


def test_a_password_that_opens_from_outside_is_not_replaced_without_the_old_one(world):
    uid = give(world.a, "view")
    world.post(f"/account/users/{uid}/password", data={"new": PW}, headers=world.boss)
    world.post(f"/account/users/{uid}/access", data={"outside_shown": "1", "outside": "1"}, headers=world.boss)
    hashed = "SELECT pw_hash AS h FROM users WHERE id = ?"
    before = _rows(hashed, uid)
    assert 'autocomplete="current-password" required' in get(world, "/settings/user").text
    post(world, "/account/password", {"new": NEW, "new2": NEW})
    assert _rows(hashed, uid) == before
    post(world, "/account/password", {"current": PW, "new": NEW, "new2": NEW})
    assert _rows(hashed, uid) != before


def test_an_entry_takes_its_invoice_along_whoever_deletes_it(world):
    from carassistant import db, docfiles

    for costs in ("view", "hidden"):
        with db.tx() as conn:
            row = conn.execute("INSERT INTO service(vehicle_id, date, title) VALUES(?,'2026-01-06','Oil')", (world.a,)).lastrowid
            doc = docfiles.add(
                conn, world.a, f"Old {costs}.pdf", b"%PDF-1.4 " + costs.encode(), category="invoice", title=costs, mime="application/pdf"
            )
            conn.execute("UPDATE documents SET booked_table = 'service', booked_id = ? WHERE id = ?", (row, doc))
        give(world.a, "edit", costs=costs)
        assert post(world, f"/v/{world.a}/service/{row}/delete").status_code == 303, costs
        assert _rows("SELECT COUNT(*) AS n FROM file_items WHERE name LIKE ?", f"%{costs}%") == [{"n": 0}], costs


def test_the_booking_form_is_filled_only_for_who_may_book(world):
    from carassistant import db, docfiles

    with db.tx() as conn:
        doc = docfiles.add(conn, world.a, "Bill.pdf", b"%PDF-1.4 bill", category="invoice", title="Bill", mime="application/pdf")
        read = '{"vendor": "Secret Garage", "amount": 4711.5, "date": "2026-01-08"}'
        conn.execute("UPDATE documents SET extract = ? WHERE id = ?", (read, doc))
    url = f"/v/{world.a}/service?invoice={doc}"
    assert "Secret Garage" in world.get(url, headers=world.boss).text
    for costs in ("hidden", "view"):
        give(world.a, "edit", costs=costs)
        page = get(world, url)
        assert page.status_code == 200 and "Secret Garage" not in page.text and "4711" not in page.text, costs


def test_the_odometer_list_leaves_out_hidden_functions(world):
    from carassistant import db, summary

    with db.tx() as conn:
        conn.execute("INSERT INTO fuel(vehicle_id, date, odometer_km, amount, full_tank) VALUES(?,'2026-01-05',11111,10,1)", (world.a,))
        conn.execute("INSERT INTO service(vehicle_id, date, title, odometer_km) VALUES(?,'2026-01-06','Oil',22222)", (world.a,))
        conn.execute("INSERT INTO odometer(vehicle_id, date, odometer_km, source) VALUES(?,'2026-01-07',33333,'manual')", (world.a,))
    uid = give(world.a, "view", fuel="hidden", service="hidden")
    _as(uid)
    try:
        with db.tx() as conn:
            assert [r["km"] for r in summary.odometer_readings(conn, world.a)] == [33333]
    finally:
        _away()
    with db.tx() as conn:
        assert [r["km"] for r in summary.odometer_readings(conn, world.a)] == [33333, 22222, 11111]


def test_the_card_of_a_car_says_nothing_about_jobs_that_are_hidden(world):
    from carassistant import db

    with db.tx() as conn:
        conn.execute("INSERT INTO tasks(vehicle_id, title) VALUES(?, 'Coolant')", (world.a,))
    give(world.a, "view")
    give(world.b, "view")
    line = "Maintenance"
    seen = get(world, "/vehicles").text.count(f"</svg>{line}</dt>")
    give(world.a, "view", service="hidden")
    assert seen == 1 and get(world, "/vehicles").text.count(f"</svg>{line}</dt>") == 0
