"""The editable plan of a reminder (docs/integrations.md, "Reminders and plans"): the person makes the stops of the round and the things to add on the page of
the plan; at a refuel where something is to be added the plan ASKS and stays on that stop until the answer is yes. Nothing of a package runs."""

import json
from datetime import UTC, datetime, timedelta

from carassistant import addons, db, reminders

PKG = {
    "id": "plan-edit",
    "kind": "integration",
    "name": "Plan edit",
    "version": "1",
    "icon": "oil",
    "reminders": [
        {
            "id": "plan",
            "title": "Additive",
            "text_due": "Add it",
            "icon": "oil",
            "plan": {"editable": True, "choices": 4, "steps": 6, "default": [0, 1, 0, 2], "range": 200, "label": "Clean"},
        }
    ],
    "pages": [{"id": "plan", "kind": "plan", "reminder": "plan", "title": "Plan"}],
}


def _car(client):
    client.post("/vehicles", data={"fuel2_type": "", "name": "Plan Car", "fuel_type": "petrol"})
    with db.tx() as conn:
        row = conn.execute("SELECT id, slug FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()
    return row["id"], row["slug"]


def _install(vid, pkg=PKG, stored=None):
    with db.tx() as conn:
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(pkg).encode()))
        conn.execute("UPDATE vehicle_addons SET active = 1, settings = ? WHERE id = ?", (json.dumps(stored or {}), pk))
    return pk


def _status(vid):
    with db.tx() as conn:
        return reminders.status(conn, vid)[0]


def _refuel(vid, day="2030-01-01", odometer=1000):
    with db.tx() as conn:
        conn.execute("INSERT INTO fuel(vehicle_id, date, odometer_km, amount, full_tank) VALUES(?,?,?,?,1)", (vid, day, odometer, 40))


def _save(
    vid,
    stops="0,1,0,2",
    names=("Alpha", "Beta", "", ""),
    amounts=("250", "0,5", "", ""),
    units=("ml", "l", "ml", "ml"),
    on=True,
    range_km=None,
):
    choices = [{"name": n, "amount": a, "unit": u} for n, a, u in zip(names, amounts, units, strict=True)]
    with db.tx() as conn:
        return reminders.plan_save(conn, vid, "plan-edit", "plan", stops=stops, choices=choices, on=on, range_km=range_km)


def _the_future(days=1):
    return (datetime.now(UTC) + timedelta(days=days)).date().isoformat()


def test_the_manifest_of_an_editable_plan_is_cleaned():
    rule = addons.parse_package(json.dumps(PKG).encode())["reminders"][0]
    assert rule["editable"] == {"choices": 4, "steps": 6, "default": [0, 1, 0, 2], "range": 200, "label": "Clean", "l10n": {}}
    assert rule["plan"] == []  # the list form stays empty: the person makes the plan
    odd = {
        **PKG,
        "reminders": [{**PKG["reminders"][0], "plan": {"editable": True, "choices": 9, "steps": 1, "default": [7, "x"], "range": 1}}],
    }
    cleaned = addons.parse_package(json.dumps(odd).encode())["reminders"][0]["editable"]
    assert cleaned["choices"] == 4 and cleaned["steps"] == 2 and cleaned["range"] == 50 and cleaned["default"] == [0, 1, 0, 2]
    off = {**PKG, "reminders": [{**PKG["reminders"][0], "plan": {"editable": False}}]}
    assert not addons.parse_package(json.dumps(off).encode()).get("reminders")  # not editable and no plan at all: no rule
    plain = {**PKG, "reminders": [{**PKG["reminders"][0], "plan": [{"label": "A"}, {"label": "B"}]}]}
    assert len(addons.parse_package(json.dumps(plain).encode())["reminders"][0]["plan"]) == 2  # the old form is as it was


def test_a_new_plan_starts_with_the_default_stops(client):
    vid, _slug = _car(client)
    _install(vid)
    first = _status(vid)
    plan = first["plan"]
    assert first["mode"] == "plan" and plan["editable"] and plan["current"] == 0 and plan["max_steps"] == 6
    assert [s["dose"] for s in plan["steps"]] == [False, True, False, True]  # clean, additive, clean, additive
    assert plan["steps"][1]["label"] == "Additive 1" and plan["steps"][3]["label"] == "Additive 2"  # nobody named them yet
    assert [c["defined"] for c in plan["choices"]] == [False] * 4 and first["due"] is False and plan["ask"] is None
    assert plan["on"] is True and plan["range_km"] == 200.0


def test_a_plain_refuel_moves_on_by_itself_and_an_additive_is_asked_about(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)  # the first look: the count starts now
    assert _save(vid)
    _refuel(vid, _the_future(1), 1200)
    now = _status(vid)  # a clean refuel: the plan went to stop 2, nothing was asked
    assert now["plan"]["current"] == 1 and now["plan"]["ask"] is None and now["title"] == "Alpha (250 ml)" and now["due"] is True
    assert now["plan"]["hist"][0]["dose"] is False and now["plan"]["hist"][0]["odometer"] == 1200 and now["plan"]["hist"][0]["at"]
    _refuel(vid, _the_future(2), 1700)
    asked = _status(vid)  # the refuel with the additive: the plan STAYS on the stop and asks
    assert asked["plan"]["current"] == 1 and asked["plan"]["ask"]["label"] == "Alpha" and asked["due"] is True
    assert asked["text_due"] == "Was it added at the last refuel?" and asked["plan"]["hist"][0]["filled"] is None
    with db.tx() as conn:
        assert reminders.plan_answer(conn, vid, "plan-edit", "plan", True)
    done = _status(vid)
    assert done["plan"]["current"] == 2 and done["plan"]["ask"] is None and done["plan"]["hist"][0]["filled"] is True
    assert done["plan"]["hist"][0]["answered"] and done["due"] is False  # a clean stop is next: nothing to prepare


def test_a_no_keeps_the_plan_on_the_stop_until_a_yes(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="1,0", names=("Alpha", "", "", ""), amounts=("250", "", "", ""))
    _refuel(vid, _the_future(1))
    assert _status(vid)["plan"]["ask"]["label"] == "Alpha"
    with db.tx() as conn:
        reminders.plan_answer(conn, vid, "plan-edit", "plan", False)
    no = _status(vid)
    assert no["plan"]["current"] == 0 and no["plan"]["ask"] is None and no["plan"]["hist"][0]["filled"] is False
    assert no["due"] is True  # the additive is still the next one: the reminder before the next refuel comes again
    _refuel(vid, _the_future(2))
    again = _status(vid)  # asked again at the next refuel, the plan did not skip it
    assert again["plan"]["current"] == 0 and again["plan"]["ask"]["label"] == "Alpha" and len(again["plan"]["hist"]) == 2
    with db.tx() as conn:
        reminders.plan_answer(conn, vid, "plan-edit", "plan", True)
    assert _status(vid)["plan"]["current"] == 1  # only now


def test_a_refuel_before_the_answer_closes_the_open_question_as_not_added(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="1,0", names=("Alpha", "", "", ""), amounts=("250", "", "", ""))
    _refuel(vid, _the_future(1))
    assert _status(vid)["plan"]["ask"]
    _refuel(vid, _the_future(2))  # nobody answered
    hist = _status(vid)["plan"]["hist"]
    assert hist[1]["filled"] is False and hist[0]["filled"] is None and len(hist) == 2


def test_an_answer_with_no_question_open_writes_the_next_stop_down_as_done_now(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="1,0", names=("Alpha", "", "", ""), amounts=("250", "", "", ""))
    with db.tx() as conn:
        assert reminders.plan_answer(conn, vid, "plan-edit", "plan", False)  # no question open and no: nothing happens
    assert _status(vid)["plan"]["hist"] == []
    with db.tx() as conn:
        assert reminders.plan_set(conn, vid, "plan-edit", "plan", advance=True)  # "added now": the old button of the page does the same
    got = _status(vid)
    assert got["plan"]["current"] == 1 and got["plan"]["hist"][0]["label"] == "Alpha" and got["plan"]["hist"][0]["filled"] is True


def test_choosing_another_stop_closes_what_was_asked(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="1,0,1", names=("Alpha", "", "", ""), amounts=("250", "", "", ""))
    _refuel(vid, _the_future(1))
    assert _status(vid)["plan"]["ask"]
    with db.tx() as conn:
        assert reminders.plan_set(conn, vid, "plan-edit", "plan", step=2)
    got = _status(vid)
    assert got["plan"]["current"] == 2 and got["plan"]["ask"] is None and got["plan"]["hist"][0]["filled"] is False


def test_what_the_person_made_is_cleaned_when_it_is_saved(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    long_name = "x" * 80
    assert _save(
        vid,
        stops="1,2,0,3,9,x,1,0",
        names=("  Alpha   plus ", long_name, "", ""),
        amounts=("250,5", "-3", "abc", ""),
        units=("ml", "weird", "l", "ml"),
    )
    plan = _status(vid)["plan"]
    first, second = plan["choices"][0], plan["choices"][1]
    assert first["name"] == "Alpha plus" and first["amount"] == "250.5" and first["unit"] == "ml"
    assert (
        len(second["name"]) == 40 and second["amount"] == "" and second["unit"] == "ml"
    )  # a negative amount and a strange unit are dropped
    # stops: only 0..4, at most 6 (the manifest), and a stop that points at a thing nobody made is a plain refuel
    assert [s["slot"] for s in plan["steps"]] == [1, 2, 0, 0, 1, 0]
    assert plan["choices"][2]["defined"] is False and plan["choices"][3]["defined"] is False


def test_the_position_stays_on_its_number_and_wraps_when_the_round_gets_shorter(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="0,0,0,0,0")
    with db.tx() as conn:
        reminders.plan_set(conn, vid, "plan-edit", "plan", step=4)
    assert _status(vid)["plan"]["current"] == 4
    _save(vid, stops="0,1,0")
    assert _status(vid)["plan"]["current"] == 1  # 4 % 3
    _save(vid, stops="")  # nothing usable: the stops stay as they were
    assert len(_status(vid)["plan"]["steps"]) == 3


def test_a_plan_from_the_old_form_keeps_what_its_settings_held(client):
    vid, _slug = _car(client)
    stored = {
        "additive_1": "Alpha",
        "amount_1": "250 ml",
        "additive_2": "Beta",
        "amount_2": "0,5 l",
        "additive_3": "Gamma",
        "amount_3": "ca. 1 cap",
        "active": "0",
        "range": "300",
    }
    _install(vid, stored=stored)
    plan = _status(vid)["plan"]
    mine = [(c["name"], c["amount"], c["unit"]) for c in plan["choices"]]
    assert mine[:2] == [("Alpha", "250", "ml"), ("Beta", "0.5", "l")]
    assert mine[2] == ("Gamma (ca. 1 cap)", "", "ml")  # an amount in words is not lost
    assert plan["on"] is False and plan["range_km"] == 300.0


def test_a_refuel_long_before_the_plan_began_is_not_a_refuel_of_the_plan(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    _refuel(vid, "2000-01-01")  # an import of old refuels
    got = _status(vid)["plan"]
    assert got["current"] == 0 and got["hist"] == []


def test_the_reminder_waits_for_the_range_and_a_question_does_not(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="1,0", names=("Alpha", "", "", ""), amounts=("250", "", "", ""), range_km="200")
    now = datetime.now(UTC).isoformat()
    with db.tx() as conn:
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'range_km', '450', ?)", (vid, now))
    high = _status(vid)
    assert (
        high["due"] is False and high["plan"]["low"] is False
    )  # plenty of range: nothing to prepare yet, the plan page still says what is next
    with db.tx() as conn:
        conn.execute("UPDATE live SET value = '180' WHERE vehicle_id = ? AND key = 'range_km'", (vid,))
    assert _status(vid)["due"] is True
    with db.tx() as conn:
        conn.execute("UPDATE live SET value = '450' WHERE vehicle_id = ? AND key = 'range_km'", (vid,))
    _refuel(vid, _the_future(1))
    assert _status(vid)["due"] is True  # the question is open whatever the range is


def test_the_reminder_can_be_switched_off(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="1,0", names=("Alpha", "", "", ""), amounts=("250", "", "", ""), on=False)
    off = _status(vid)
    assert off["due"] is False and off["plan"]["on"] is False


def test_a_refuel_written_down_a_few_days_late_still_counts(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    late = (datetime.now(UTC) - timedelta(days=10)).date().isoformat()
    _refuel(vid, late)  # a clean stop: it moves the plan on
    assert _status(vid)["plan"]["current"] == 1


def _today():
    return datetime.now(UTC).date().isoformat()


def _add_refuel(client, slug, odometer):
    client.post(f"/v/{slug}/fuel", data={"date": _today(), "amount": "40", "price_total": "60", "odometer_km": str(odometer)})


def test_the_plan_is_saved_and_answered_through_the_routes(client):
    vid, slug = _car(client)
    _install(vid)
    _status(vid)
    saved = client.post(
        f"/v/{slug}/reminders/plan-edit/plan/plan",
        data={"save": "1", "stops": "1,0,1", "cn1": "Alpha", "ca1": "250", "cu1": "ml", "on": "1", "range": "300"},
        follow_redirects=False,
    )
    assert saved.status_code == 303 and saved.headers["location"].split("?")[0].endswith(f"/v/{slug}/pages/plan-edit")
    plan = _status(vid)["plan"]
    assert [s["slot"] for s in plan["steps"]] == [1, 0, 1] and plan["choices"][0]["name"] == "Alpha" and plan["range_km"] == 300.0
    _add_refuel(client, slug, 51000)  # a refuel at the stop with the additive: the plan asks
    assert _status(vid)["plan"]["ask"]["label"] == "Alpha"
    assert "Was Alpha (250 ml) added?" in client.get(f"/v/{slug}/fuel").text  # on top of the fuel page
    assert 'class="pl-q-btns"' in client.get(f"/v/{slug}/pages/plan-edit").text  # on the page of the plan
    no = client.post(f"/v/{slug}/reminders/plan-edit/plan/plan", data={"answer": "no", "back": "home"}, follow_redirects=False)
    assert no.status_code == 303 and no.headers["location"].split("?")[0].endswith(f"/v/{slug}") and _status(vid)["plan"]["current"] == 0
    _add_refuel(client, slug, 51500)  # asked again at the next refuel
    assert _status(vid)["plan"]["ask"]["label"] == "Alpha"
    yes = client.post(f"/v/{slug}/reminders/plan-edit/plan/plan", data={"answer": "yes", "back": "fuel"}, follow_redirects=False)
    assert (
        yes.status_code == 303
        and yes.headers["location"].split("?")[0].endswith(f"/v/{slug}/fuel")
        and _status(vid)["plan"]["current"] == 1
    )


def test_the_page_of_an_editable_plan_has_the_stops_the_editor_and_the_confirmation(client):
    vid, slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="0,1,0", names=("Alpha", "", "", ""), amounts=("250", "", "", ""))
    page = client.get(f"/v/{slug}/pages/plan-edit").text
    assert "data-plan" in page and page.count('class="pl-tile') == 3 and "data-add-stop" in page and "plan.js" in page
    assert page.count("data-confirm=") >= 3  # the stops that are not next ask before they become the next refuel, and so does "added now"
    assert 'name="cn1"' in page and 'value="Alpha"' in page and 'name="cu4"' in page and 'name="range"' in page and 'name="on"' in page
    assert "How it works" in page and "Refuel stops" in page


def test_the_old_form_of_a_plan_keeps_its_page(client):
    from test_pagemods import PLAN_PKG

    vid, slug = _car(client)
    _install(vid, PLAN_PKG)
    page = client.get(f"/v/{slug}/pages/plan-demo").text
    assert "pl-steps" in page and "data-plan" not in page and "Correct the plan" in page


def test_the_settings_page_of_an_integration_has_its_settings_and_its_uninstall_card(client):
    vid, slug = _car(client)
    pkg = {
        "id": "set-demo",
        "kind": "integration",
        "name": "Settings demo",
        "version": "1",
        "icon": "puzzle",
        "settings": [{"key": "a", "label": "Setting A", "type": "text"}],
        "pages": [{"id": "p", "title": "P", "item": "Entry", "fields": [{"key": "k", "label": "K", "type": "text", "role": "title"}]}],
    }
    pk = _install(vid, pkg)
    page = client.get(f"/v/{slug}/plugins/{pk}/settings").text
    assert "Setting A" in page and "addon-set" in page
    for gone in ("addon-log-set", "Bottom bar"):
        assert gone not in page  # an integration has no log and no place to pin in the bar (the order is in the settings of the navigation)
    assert "addon-danger" in page and "Uninstall" in page  # but it is removed here, too (every package has a settings page)
    assert "/log/" not in client.get(f"/v/{slug}/integrations").text.split("<main", 1)[1]  # no log button on its card either
    assert f"/integrations/{pk}/delete" in client.get(f"/v/{slug}/integrations").text  # ... but the card is where it is uninstalled
    log = client.get(f"/v/{slug}/log/{pk}").text
    assert "#log-set" not in log  # no button to a switch that is not on the settings page


def test_a_plugin_keeps_its_log_its_bar_card_and_its_uninstall_card(client):
    vid, slug = _car(client)
    pkg = {
        "id": "plug-demo",
        "kind": "plugin",
        "name": "Plug demo",
        "version": "1",
        "settings": [{"key": "a", "label": "Setting A", "type": "text"}],
    }
    pk = _install(vid, pkg)
    page = client.get(f"/v/{slug}/plugins/{pk}/settings").text
    assert 'id="log-set"' not in page and "addon-danger" in page
    assert "/log/" in client.get(f"/v/{slug}/plugins").text


def test_with_the_reminder_off_the_plan_asks_nothing_and_moves_on_by_itself(client):
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="1,0", names=("Alpha", "", "", ""), amounts=("250", "", "", ""), on=False)
    _refuel(vid, _the_future(1))
    got = _status(vid)["plan"]
    assert got["ask"] is None and got["current"] == 1 and got["hist"][0]["filled"] is None  # no question, no nagging


def test_each_window_saves_only_its_own_part(client):
    vid, slug = _car(client)
    _install(vid)
    _status(vid)
    _save(vid, stops="1,0,2", names=("Alpha", "Beta", "", ""), amounts=("250", "0,5", "", ""), range_km="200")
    url = f"/v/{slug}/reminders/plan-edit/plan/plan"
    client.post(
        url, data={"save": "1", "part": "rem", "on": "", "range": "300"}
    )  # the reminder window: the stops and the additives are not in it
    plan = _status(vid)["plan"]
    assert plan["on"] is False and plan["range_km"] == 300.0
    assert [s["slot"] for s in plan["steps"]] == [1, 0, 2] and plan["choices"][0]["name"] == "Alpha"
    client.post(url, data={"save": "1", "part": "stops", "stops": "2,0"})  # the stops window
    plan = _status(vid)["plan"]
    assert [s["slot"] for s in plan["steps"]] == [2, 0] and plan["on"] is False and plan["choices"][1]["name"] == "Beta"
    client.post(
        url, data={"save": "1", "part": "adds", "stops": "2,0", "cn1": "Gamma", "ca1": "100", "cu1": "ml"}
    )  # the additives window: additive 2 is gone
    plan = _status(vid)["plan"]
    assert (
        plan["choices"][0]["name"] == "Gamma" and plan["choices"][1]["name"] == "" and [s["slot"] for s in plan["steps"]] == [0, 0]
    )  # (a stop of a thing nobody made is a plain refuel)


def test_the_ring_places_the_stops_clockwise_from_the_top_and_marks_the_next_one():
    steps = [
        {"label": "Clean", "amount": "", "dose": False, "slot": 0},
        {"label": "Alpha", "amount": "250 ml", "dose": True, "slot": 1},
        {"label": "Clean", "amount": "", "dose": False, "slot": 0},
        {"label": "Beta", "amount": "0,5 l", "dose": True, "slot": 2},
    ]
    ring = reminders.plan_ring({"steps": steps, "current": 2})
    nodes = ring["nodes"]
    assert (nodes[0]["x"], nodes[0]["y"]) == (120.0, 28.0)  # the first stop at the top ...
    assert nodes[1]["x"] > 120 and abs(nodes[1]["y"] - 120) < 0.1  # ... the second to the right of the middle (clockwise) ...
    assert nodes[2]["y"] > 120 and nodes[3]["x"] < 120  # ... the third below it, the fourth to the left
    assert [n["state"] for n in nodes] == ["done", "done", "now", "later"] and [n["dose"] for n in nodes] == [False, True, False, True]
    assert nodes[2]["r"] > nodes[3]["r"] and nodes[0]["text"] == "big"  # the next stop is the big one
    assert (
        ring["progress"] == 50.0 and abs(ring["dash"] - ring["circ"] / 2) < 0.2
    )  # half of the round is done: half of the circle gets its line
    assert reminders.plan_ring({"steps": steps, "current": 0})["progress"] == 0.0  # the round has just begun: no line
    many = reminders.plan_ring({"steps": steps * 6, "current": 0})  # 24 stops: the nodes get small and lose their numbers
    assert many["nodes"][1]["r"] <= 8.0 and many["nodes"][1]["text"] == "none"


def test_the_overview_of_the_plan_page_is_a_ring_and_says_before_or_after_the_refuel(client):
    vid, slug = _car(client)
    _install(vid)
    _status(vid)
    assert _save(vid)
    page = client.get(f"/v/{slug}/pages/plan-edit").text
    assert (
        page.count('class="pl-r-node') == 4 and '<div class="pl-ring-c"><b>1</b><small>of 4</small>' in page and "Before the refuel" in page
    )
    assert page.count("pl-r-pulse") == 1 and "pl-r-done" not in page  # nothing done yet in this round: no line along the ring
    _refuel(vid, _the_future(1), 1200)
    _refuel(vid, _the_future(2), 1700)  # the refuel with the additive: the question stands in the overview
    page = client.get(f"/v/{slug}/pages/plan-edit").text
    assert "After the refuel" in page and 'class="pl-q-btns"' in page and "Before the refuel" not in page
    assert '<div class="pl-ring-c"><b>2</b>' in page and "pl-r-done" in page


def test_a_refuel_of_the_second_fuel_does_not_move_a_plan_on_and_asks_nothing(client):
    """A bi-fuel car (petrol and LPG): the additive goes into the petrol tank. A gas refuel is no step of the plan - it neither moves it on nor asks "was it added?"."""
    vid, _slug = _car(client)
    _install(vid)
    _status(vid)  # the first look: the count starts now
    assert _save(vid)  # the round: a plain refuel, Alpha, a plain refuel, Beta
    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET fuel2_type = 'lpg' WHERE id = ?", (vid,))
        for day, km in ((_the_future(1), 1200), (_the_future(2), 1500)):
            conn.execute(
                "INSERT INTO fuel(vehicle_id, date, odometer_km, amount, full_tank, fuel_kind) VALUES(?,?,?,?,1,'second')",
                (vid, day, km, 30),
            )
    gas = _status(vid)
    assert gas["plan"]["current"] == 0 and gas["plan"]["ask"] is None and gas["plan"]["hist"] == []  # two gas refuels: nothing happened
    _refuel(vid, _the_future(3), 1800)  # a PETROL refuel is a step
    petrol = _status(vid)
    assert petrol["plan"]["current"] == 1 and len(petrol["plan"]["hist"]) == 1 and petrol["plan"]["hist"][0]["odometer"] == 1800


def test_who_only_looks_still_reads_the_plan(client, monkeypatch):
    """The three windows of the plan are forms: for who only looks they stay (a page one may only look at hides forms), with nothing to press in them."""
    from carassistant import rights

    vid, slug = _car(client)
    _install(vid)
    _save(vid)
    url = f"/v/{slug}/pages/plan-edit/plan"
    mine = client.get(url).text
    assert mine.count("data-win-edit") == 3 and 'form="plan-set" name="step"' in mine and "data-own-right" not in mine
    monkeypatch.setattr(rights, "view_only", lambda conn, request: True)
    monkeypatch.setattr(rights, "limited_now", lambda: True)
    theirs = client.get(url).text
    assert theirs.count("data-win-form data-own-right") == 3 and "Alpha" in theirs
    assert "data-win-edit" not in theirs and 'form="plan-set" name="step"' not in theirs
    assert theirs.count('<span class="pl-view">') == 4  # every stop of the round is still there


def test_the_reminder_of_a_plan_is_changed_by_an_administrator(client, monkeypatch):
    """Who may change the plan but not the app's reminders gets no Edit on the reminder: the server drops what that window would send."""
    from carassistant import rights

    vid, slug = _car(client)
    _install(vid)
    monkeypatch.setattr(rights, "limited_now", lambda: True)
    assert client.get(f"/v/{slug}/pages/plan-edit/plan").text.count("data-win-edit") == 2
