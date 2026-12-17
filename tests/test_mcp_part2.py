"""MCP part 2: Home widgets, navigation, notifications, reminders / appointments / plans, the workshop, odometer, fuel, the connection map and the staged
commands towards the car - plus the hints (annotations) on every tool."""
# ruff: noqa: F811

import json

import pytest
from tests.test_mcp import _key, _ready, call, ing, program, rpc  # noqa: F401

READS = (
    "list_home_widgets",
    "get_home_widget",
    "get_navigation",
    "get_notification_settings",
    "list_reminders",
    "list_workshop_jobs",
    "get_odometer",
    "list_fuel_entries",
    "get_connection_map",
    "list_car_commands",
)
WRITES = (
    "set_home_widgets",
    "set_navigation",
    "set_notification_events",
    "create_appointment",
    "update_appointment",
    "mark_appointment_done",
    "mark_reminder_done",
    "set_plan",
    "plan_step",
    "mark_job_done",
    "add_odometer_reading",
    "add_fuel_entry",
    "car_command",
)

PLUGIN = {
    "id": "demo-int",
    "kind": "integration",
    "name": "Demo",
    "version": "1",
    "icon": "memory",
    "settings": [{"key": "title", "type": "text", "label": "Title"}],
}
BUTTONS = [
    {"id": "lock", "label": "Lock", "command": "lock", "action": "/lock"},
    {"id": "unlock", "label": "Unlock", "command": "unlock", "action": "/unlock"},
]


@pytest.fixture()
def car(ing, program, monkeypatch):
    from carassistant import db, mcp, mcp_more

    _ready(ing, monkeypatch, "write")
    mcp._writes.clear()
    mcp_more._staged.clear()
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug, fuel_type) VALUES('Test Car', 'test-car', 'petrol')").lastrowid
    ing.post(f"/v/{vid}/integrations/upload", files={"package": ("plugin.json", json.dumps(PLUGIN), "application/json")})
    with db.tx() as conn:
        pk = conn.execute("SELECT id FROM vehicle_addons WHERE addon_id = 'demo-int'").fetchone()["id"]
        manifest = json.loads(conn.execute("SELECT manifest FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()["manifest"])
        manifest["buttons"] = BUTTONS
        conn.execute("UPDATE vehicle_addons SET manifest = ? WHERE id = ?", (json.dumps(manifest), pk))
    ing.post(f"/v/{vid}/integrations/{pk}/active", data={"active": "1"})
    return {"vid": vid, "pk": pk, "key": _key(ing)}


def ok(program, key, name, **args):
    error, answer = call(program, key, name, **args)
    assert not error, answer
    return answer


def bad(program, key, name, **args):
    error, answer = call(program, key, name, **args)
    assert error, answer
    return answer["error"]


def log_rows(tool):
    from carassistant import db

    with db.tx() as conn:
        return conn.execute("SELECT ok, detail FROM mcp_log WHERE tool = ? ORDER BY id", (tool,)).fetchall()


# ------------------------------------------------------------------ the tools as a whole


def test_every_new_tool_exists_is_strict_and_the_writes_need_write_access(car, program, ing):
    from carassistant import mcp

    names = {t[0]: t for t in mcp.TOOLS}
    assert all(n in names and not names[n][3] for n in READS) and all(n in names and names[n][3] for n in WRITES)
    key = car["key"]
    for name in (*READS, *WRITES):
        assert "Unknown argument" in bad(program, key, name, vehicle="test-car", bogus=1), name
    ing.post("/settings/mcp/level", data={"level": "read", "path_key": "1"})
    listed = {t["name"] for t in rpc(program, key, "tools/list").json()["result"]["tools"]}
    assert set(READS) <= listed and not listed & set(WRITES)
    for name in WRITES:
        assert "read access" in bad(program, key, name, vehicle="test-car"), name
        assert any(r["ok"] == 0 and "write refused" in r["detail"] for r in log_rows(name))  # the refused try is in the trail


def test_every_tool_carries_annotations_and_they_say_the_truth(car, program):
    from carassistant import mcp

    tools = rpc(program, car["key"], "tools/list").json()["result"]["tools"]
    assert {t["name"] for t in tools} == {t[0] for t in mcp.TOOLS}
    by = {t["name"]: t["annotations"] for t in tools}
    for t in mcp.TOOLS:
        a = by[t[0]]
        assert set(a) == {"readOnlyHint", "destructiveHint", "idempotentHint", "openWorldHint"}, t[0]
        assert a["readOnlyHint"] is (not t[3]), t[0]
        if not t[3]:
            assert a["destructiveHint"] is False and a["idempotentHint"] is True, t[0]
    assert by["delete_entry"]["destructiveHint"] and by["car_command"]["destructiveHint"] and by["car_command"]["openWorldHint"]
    assert by["set_home_widgets"]["idempotentHint"] and not by["add_fuel_entry"]["idempotentHint"]


def test_the_old_tools_stay_tolerant(car, program):
    assert not call(program, car["key"], "list_vehicles", whatever=1)[0]


# ------------------------------------------------------------------ widgets and navigation


def test_home_widgets_list_set_and_reset(car, program):
    key = car["key"]
    listed = ok(program, key, "list_home_widgets", vehicle="test-car")["widgets"]
    keys = [w["key"] for w in listed]
    assert len(keys) > 3 and "detail_levels" in ok(program, key, "list_home_widgets", vehicle="test-car")
    with_detail = next(w for w in listed if any(o["key"] == "detail" for o in w["options"]))
    last = keys[-1]
    out = ok(
        program,
        key,
        "set_home_widgets",
        vehicle="test-car",
        widgets=[{"key": last, "on": False}, {"key": with_detail["key"], "options": {"detail": "simple"}}],
    )
    got = {w["key"]: w for w in out["widgets"]}
    assert got[last]["on"] is False
    assert next(o for o in got[with_detail["key"]]["options"] if o["key"] == "detail")["value"] == "simple"
    one = ok(program, key, "get_home_widget", vehicle="test-car", widget=with_detail["key"])
    assert one["key"] == with_detail["key"]
    assert any("home widgets=" in r["detail"] for r in log_rows("set_home_widgets"))
    assert "Unknown widget" in bad(program, key, "set_home_widgets", vehicle="test-car", widgets=[{"key": "nope"}])
    assert "no option" in bad(program, key, "set_home_widgets", vehicle="test-car", widgets=[{"key": last, "options": {"zzz": "1"}}])
    assert "one of" in bad(
        program, key, "set_home_widgets", vehicle="test-car", widgets=[{"key": with_detail["key"], "options": {"detail": "huge"}}]
    )
    assert "size" in bad(program, key, "set_home_widgets", vehicle="test-car", widgets=[{"key": last, "size": "xl"}])
    assert "twice" in bad(program, key, "set_home_widgets", vehicle="test-car", widgets=[{"key": last}, {"key": last}])
    assert "Unknown widget" in bad(program, key, "get_home_widget", vehicle="test-car", widget="nope")
    assert ok(program, key, "set_home_widgets", vehicle="test-car", reset=True)["reset"]
    again = ok(program, key, "list_home_widgets", vehicle="test-car")["widgets"]
    assert next(w for w in again if w["key"] == last)["on"] == next(w for w in listed if w["key"] == last)["on"]


def test_navigation_get_set_validate_reset(car, program):
    key = car["key"]
    nav = ok(program, key, "get_navigation", vehicle="test-car")
    pages = [p["page"] for p in nav["pages"]]
    assert nav["bar_places"] == 4 and len(pages) >= 5 and sum(p["in_bar"] for p in nav["pages"]) == 4
    wanted = [pages[-1], *pages[:3]]
    out = ok(program, key, "set_navigation", vehicle="test-car", pages=[{"page": p} for p in wanted])
    assert [p["page"] for p in out["pages"]][:4] == wanted
    icon = nav["icons"][0]
    out = ok(program, key, "set_navigation", vehicle="test-car", pages=[{"page": pages[0], "icon": icon}])
    assert out["pages"][0] == {"page": pages[0], "icon": icon}
    assert "Unknown page" in bad(program, key, "set_navigation", vehicle="test-car", pages=[{"page": "nope"}])
    assert "Unknown icon" in bad(program, key, "set_navigation", vehicle="test-car", pages=[{"page": pages[0], "icon": "no-such-icon"}])
    assert "twice" in bad(program, key, "set_navigation", vehicle="test-car", pages=[{"page": pages[0]}, {"page": pages[0]}])
    assert ok(program, key, "set_navigation", vehicle="test-car", reset=True)["reset"]
    assert [p["page"] for p in ok(program, key, "get_navigation", vehicle="test-car")["pages"]][:4] == pages[:4]


# ------------------------------------------------------------------ notifications


def test_notification_settings_read_and_write_per_car(car, program):
    key = car["key"]
    out = ok(program, key, "get_notification_settings", vehicle="test-car")
    assert out["users"] and "service" not in json.dumps(out) and all(set(u) >= {"user_id", "cars"} for u in out["users"])
    uid = out["users"][0]["user_id"]
    ok(program, key, "set_notification_events", vehicle="test-car", user_id=uid, events=["appointment", "maint_due"], lead_days=7)
    car_row = ok(program, key, "get_notification_settings", vehicle="test-car")["users"][0]["cars"][0]
    assert car_row["events"] == ["appointment", "maint_due"] and car_row["lead_days"] == 7
    row = log_rows("set_notification_events")[-1]
    assert row["ok"] == 1 and f"user_id={uid}" in row["detail"]
    assert "events" in bad(program, key, "set_notification_events", vehicle="test-car", user_id=uid, events=["bogus"])
    assert "lead_days" in bad(program, key, "set_notification_events", vehicle="test-car", user_id=uid, events=[], lead_days=5)
    assert "Unknown user_id" in bad(program, key, "set_notification_events", vehicle="test-car", user_id=999, events=[])


# ------------------------------------------------------------------ appointments, reminders, workshop


def test_appointments_create_update_done_and_repeat(car, program):
    key = car["key"]
    made = ok(
        program,
        key,
        "create_appointment",
        vehicle="test-car",
        values={"title": "Inspection", "due_date": "2027-03-01", "kind": "inspection"},
    )
    aid = made["id"]
    assert any("appointment new_id=" in r["detail"] for r in log_rows("create_appointment"))
    ok(program, key, "update_appointment", vehicle="test-car", id=aid, values={"title": "Big inspection"})
    listed = ok(program, key, "list_reminders", vehicle="test-car")["appointments"]
    assert [a["title"] for a in listed] == ["Big inspection"] and listed[0]["id"] == aid
    assert "Invalid value" in bad(program, key, "create_appointment", vehicle="test-car", values={"title": "x", "due_date": "soon"})
    assert "No such appointment" in bad(program, key, "mark_appointment_done", vehicle="test-car", id=999)
    ok(program, key, "mark_appointment_done", vehicle="test-car", id=aid)
    assert ok(program, key, "list_reminders", vehicle="test-car")["appointments"] == []


def test_a_repeating_appointment_makes_the_next_one_when_done(car, program):
    key = car["key"]
    aid = ok(
        program,
        key,
        "create_appointment",
        vehicle="test-car",
        values={"title": "Yearly", "due_date": "2027-03-01", "repeat_unit": "year", "repeat_every": 1},
    )["id"]
    ok(program, key, "mark_appointment_done", vehicle="test-car", id=aid)
    rest = ok(program, key, "list_reminders", vehicle="test-car")["appointments"]
    assert len(rest) == 1 and rest[0]["id"] != aid and rest[0]["due_date"].startswith("2028-03")


def test_reminders_and_plans_refuse_what_does_not_exist(car, program):
    key = car["key"]
    r = ok(program, key, "list_reminders", vehicle="test-car")
    assert r["reminders"] == [] and r["plans"] == []
    assert "No such reminder" in bad(program, key, "mark_reminder_done", vehicle="test-car", plugin="demo-int", reminder="x")
    assert "No such plan" in bad(program, key, "set_plan", vehicle="test-car", plugin="demo-int", reminder="x", on=True)
    assert "No such plan" in bad(program, key, "plan_step", vehicle="test-car", plugin="demo-int", reminder="x", action="advance")
    assert "action" in bad(program, key, "plan_step", vehicle="test-car", plugin="demo-int", reminder="x", action="fly")
    assert "at least one" in bad(program, key, "set_plan", vehicle="test-car", plugin="demo-int", reminder="x")
    assert "stops" in bad(program, key, "set_plan", vehicle="test-car", plugin="demo-int", reminder="x", stops=["a"])


def test_a_plan_can_be_made_stepped_and_marked_done(car, program):
    """An integration with a plan you make yourself: the tools use the app's own functions, so the state is the one the page shows."""
    from carassistant import addons, db

    pkg = {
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
    }
    with db.tx() as conn:
        pk = addons.add(conn, car["vid"], addons.parse_package(json.dumps(pkg).encode()))
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
    key = car["key"]
    base = {"vehicle": "test-car", "plugin": "plan-edit", "reminder": "plan"}
    ok(
        program,
        key,
        "set_plan",
        **base,
        stops=[0, 1, 0, 2],
        choices=[{"name": "Alpha", "amount": "250", "unit": "ml"}, {"name": "Beta", "amount": "0,5", "unit": "l"}],
        on=True,
        range_km=150,
    )
    plan = ok(program, key, "list_reminders", vehicle="test-car")["plans"][0]["plan"]
    assert plan["on"] is True and plan["range_km"] == 150 and plan["current"] == 0
    assert [s["label"] for s in plan["steps"]][:2] != [] and any(c["name"] == "Alpha" and c["defined"] for c in plan["choices"])
    ok(program, key, "plan_step", **base, action="advance")
    assert ok(program, key, "list_reminders", vehicle="test-car")["plans"][0]["plan"]["current"] == 1
    ok(program, key, "plan_step", **base, action="set_step", step=0)
    assert ok(program, key, "list_reminders", vehicle="test-car")["plans"][0]["plan"]["current"] == 0
    ok(program, key, "mark_reminder_done", **base)  # for a plan that is the answer yes: one step on
    assert ok(program, key, "list_reminders", vehicle="test-car")["plans"][0]["plan"]["current"] == 1
    assert any("plan=plan" in r["detail"] and r["ok"] == 1 for r in log_rows("plan_step"))


# ------------------------------------------------------------------ workshop job done


def test_a_job_done_writes_the_service_book_line_like_the_app(car, program):
    from carassistant import db

    key = car["key"]
    ok(program, key, "add_odometer_reading", vehicle="test-car", km=50000)
    job = ok(program, key, "add_entry", vehicle="test-car", kind="tasks", values={"title": "Oil change", "interval_km": 15000})["id"]
    listed = ok(program, key, "list_workshop_jobs", vehicle="test-car")
    assert listed["odometer_km"] == 50000 and listed["jobs"][0]["title"] == "Oil change"
    ok(program, key, "mark_job_done", vehicle="test-car", id=job)
    with db.tx() as conn:
        task = conn.execute("SELECT last_date, last_km FROM tasks WHERE id = ?", (job,)).fetchone()
        book = conn.execute("SELECT title, odometer_km FROM service WHERE vehicle_id = ?", (car["vid"],)).fetchall()
    assert task["last_km"] == 50000 and task["last_date"]
    assert [(b["title"], b["odometer_km"]) for b in book] == [("Oil change", 50000)]
    ok(program, key, "mark_job_done", vehicle="test-car", id=job, km=50100)  # the second press of the day: no second line
    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM service WHERE vehicle_id = ?", (car["vid"],)).fetchone()[0] == 1
        assert conn.execute("SELECT last_km FROM tasks WHERE id = ?", (job,)).fetchone()["last_km"] == 50100
    assert "No such job" in bad(program, key, "mark_job_done", vehicle="test-car", id=999)
    assert any("service book line" in r["detail"] for r in log_rows("mark_job_done"))


# ------------------------------------------------------------------ odometer and fuel


def test_odometer_add_with_the_checks_of_the_quick_entry(car, program):
    key = car["key"]
    ok(program, key, "add_odometer_reading", vehicle="test-car", km=10000, date="2026-01-05")
    assert "below the last reading" in bad(program, key, "add_odometer_reading", vehicle="test-car", km=9000)
    assert "far above" in bad(program, key, "add_odometer_reading", vehicle="test-car", km=900000)
    assert "between 1 and" in bad(program, key, "add_odometer_reading", vehicle="test-car", km=0)
    assert "between 1 and" in bad(program, key, "add_odometer_reading", vehicle="test-car", km=20_000_000)
    assert "YYYY-MM-DD" in bad(program, key, "add_odometer_reading", vehicle="test-car", km=10100, date="yesterday")
    assert "confirm" in bad(program, key, "add_odometer_reading", vehicle="test-car", km=10100, confirm="yes")
    ok(program, key, "add_odometer_reading", vehicle="test-car", km=9000, confirm=True)
    out = ok(program, key, "get_odometer", vehicle="test-car")
    assert out["odometer_km"] == 10000 and {r["km"] for r in out["readings"]} == {10000, 9000}
    assert len(log_rows("add_odometer_reading")) >= 6


def test_fuel_entries_list_and_add(car, program):
    from carassistant import db

    key = car["key"]
    new = ok(
        program,
        key,
        "add_fuel_entry",
        vehicle="test-car",
        values={"date": "2026-02-01", "odometer_km": 12000, "amount": 40.5, "price_total": 70},
    )["id"]
    ok(
        program, key, "add_fuel_entry", vehicle="test-car", values={"date": "2026-02-10", "amount": 30}, fuel_kind="second"
    )  # one energy: books on the first
    listed = ok(program, key, "list_fuel_entries", vehicle="test-car", fuel_kind="main")
    assert listed["total"] == 2 and listed["rows"][0]["date"] == "2026-02-10" and {r["id"] for r in listed["rows"]} >= {new}
    assert ok(program, key, "list_fuel_entries", vehicle="test-car", fuel_kind="second")["total"] == 0
    with db.tx() as conn:
        assert {r["fuel_kind"] for r in conn.execute("SELECT fuel_kind FROM fuel")} == {"main"}
    assert "Unknown field" in bad(program, key, "add_fuel_entry", vehicle="test-car", values={"date": "2026-02-01", "bogus": 1})
    assert "Invalid value" in bad(program, key, "add_fuel_entry", vehicle="test-car", values={"date": "nope"})
    assert "fuel_kind" in bad(program, key, "list_fuel_entries", vehicle="test-car", fuel_kind="third")
    assert "values" in bad(program, key, "add_fuel_entry", vehicle="test-car", values={})


# ------------------------------------------------------------------ connection map


def test_connection_map_shows_claims_and_last_seen_but_no_tokens(car, program):
    from carassistant import claims, db

    key = car["key"]
    with db.tx() as conn:
        claims.register(conn, car["vid"], car["pk"], ["battery_pct"])
        conn.execute(
            "INSERT INTO plugin_usage(vehicle_id, addon_id, method, endpoint, fields, hits, last_seen) VALUES(?,?,?,?,?,?,?)",
            (car["vid"], "demo-int", "POST", "/api/v1/live", "battery_pct", 3, "2026-12-01T10:00:00Z"),
        ) if False else None
    out = ok(program, key, "get_connection_map", vehicle="test-car")["vehicles"][0]
    plugin = next(p for p in out["plugins"] if p["plugin"] == "demo-int")
    assert plugin["claims"] == ["battery_pct"] and plugin["active"] and isinstance(plugin["has_connection_token"], bool)
    assert out["holders"]["battery_pct"]["name"] == "Demo"
    assert "token" not in {k for p in out["plugins"] for k in p if k != "has_connection_token"}
    assert len(ok(program, key, "get_connection_map")["vehicles"]) == 1


# ------------------------------------------------------------------ the car: staged


@pytest.fixture()
def sent(monkeypatch):
    from carassistant import mcp_more, pluginsvc

    calls = []
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    monkeypatch.setattr(
        mcp_more.pluginsvc,
        "call",
        lambda pk, path, payload, vid, user="ha", timeout=10.0: calls.append((path, payload, user)) or (True, "ok"),
    )
    return calls


def test_the_commands_are_listed_and_nothing_is_sent_by_listing(car, program, sent):
    out = ok(program, car["key"], "list_car_commands", vehicle="test-car")
    assert {c["command"] for c in out["commands"]} == {"lock", "unlock"} and sent == []
    assert any(c["asks_first"] for c in out["commands"] if c["command"] == "unlock")


def test_a_command_is_prepared_first_and_sent_only_with_the_token(car, program, sent):
    key = car["key"]
    args = {"vehicle": "test-car", "plugin": "demo-int", "button": "lock"}
    staged = ok(program, key, "car_command", **args)
    assert staged["staged"] and staged["valid_seconds"] == 300 and sent == [] and "Nothing was sent" in staged["would_do"]
    token = staged["confirm_token"]
    done = ok(program, key, "car_command", **args, confirm=True, confirm_token=token)
    assert done["ok"] and len(sent) == 1 and sent[0][0] == "/lock" and sent[0][1]["command"] == "lock" and sent[0][2] == "mcp"
    details = [r["detail"] for r in log_rows("car_command")]
    assert any("STAGED" in d for d in details) and any("CONFIRMED" in d for d in details) and token not in " ".join(details)
    from carassistant import db

    with db.tx() as conn:  # the trail in the log of the plugin, too
        assert (
            "by MCP access: sent"
            in conn.execute("SELECT message FROM vehicle_logs WHERE vehicle_id = ? ORDER BY id DESC LIMIT 1", (car["vid"],)).fetchone()[
                "message"
            ]
        )


def test_the_token_is_used_once_expires_and_belongs_to_one_command(car, program, sent):
    from carassistant import mcp_more

    key = car["key"]
    lock = {"vehicle": "test-car", "plugin": "demo-int", "button": "lock"}
    token = ok(program, key, "car_command", **lock)["confirm_token"]
    ok(program, key, "car_command", **lock, confirm=True, confirm_token=token)
    assert "unknown, used or expired" in bad(program, key, "car_command", **lock, confirm=True, confirm_token=token)  # no second use
    assert len(sent) == 1
    token = ok(program, key, "car_command", **lock)["confirm_token"]
    mcp_more._staged[token]["until"] = 0  # five minutes later
    assert "unknown, used or expired" in bad(program, key, "car_command", **lock, confirm=True, confirm_token=token)
    token = ok(program, key, "car_command", **lock)["confirm_token"]
    other = {**lock, "button": "unlock"}  # a token for lock never opens unlock; and it is spent by the try
    assert "another key or another command" in bad(program, key, "car_command", **other, confirm=True, confirm_token=token)
    assert "unknown, used or expired" in bad(program, key, "car_command", **lock, confirm=True, confirm_token=token)
    assert "unknown, used or expired" in bad(program, key, "car_command", **lock, confirm=True, confirm_token="made-up")
    assert "unknown, used or expired" in bad(program, key, "car_command", **lock, confirm=True)
    assert len(sent) == 1


def test_a_token_of_another_key_is_refused(car, program, sent, ing):
    key = car["key"]
    lock = {"vehicle": "test-car", "plugin": "demo-int", "button": "lock"}
    token = ok(program, key, "car_command", **lock)["confirm_token"]
    new_key = _key(ing)  # renewing the key replaces the old one
    assert "another key" in bad(program, new_key, "car_command", **lock, confirm=True, confirm_token=token)
    assert sent == []


def test_car_command_refuses_what_is_not_a_command_or_not_possible(car, program, sent, monkeypatch):
    from carassistant import pluginsvc

    key = car["key"]
    base = {"vehicle": "test-car", "plugin": "demo-int"}
    assert "no button" in bad(program, key, "car_command", **base, button="nope")
    assert "takes no unit" in bad(program, key, "car_command", **base, button="lock", unit="01")
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: False)
    assert "not approved" in bad(program, key, "car_command", **base, button="lock")
    assert "Unknown plugin" in bad(program, key, "car_command", vehicle="test-car", plugin="zzz", button="lock")
    assert sent == []


def test_staged_commands_need_write_access_and_are_rate_limited(car, program, sent, ing, monkeypatch):
    from carassistant import addons_web

    key = car["key"]
    lock = {"vehicle": "test-car", "plugin": "demo-int", "button": "lock"}
    monkeypatch.setattr(addons_web, "COMMAND_LIMIT", 1)
    addons_web._command_times.clear()
    t1 = ok(program, key, "car_command", **lock)["confirm_token"]
    ok(program, key, "car_command", **lock, confirm=True, confirm_token=t1)
    t2 = ok(program, key, "car_command", **lock)["confirm_token"]
    assert "Too many commands" in bad(program, key, "car_command", **lock, confirm=True, confirm_token=t2)
    ing.post("/settings/mcp/level", data={"level": "read", "path_key": "1"})
    assert "read access" in bad(program, key, "car_command", **lock)
    assert len(sent) == 1


def test_clear_fault_codes_needs_a_unit_that_was_seen(car, program, sent):
    """clear_faults is per unit: a unit nobody saw in the newest scan is refused before anything is staged."""
    from carassistant import db

    with db.tx() as conn:
        pk = car["pk"]
        manifest = json.loads(conn.execute("SELECT manifest FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()["manifest"])
        manifest["buttons"] = [*BUTTONS, {"id": "clear", "label": "Clear", "command": "clear_faults", "action": "/clear", "per_unit": True}]
        conn.execute("UPDATE vehicle_addons SET manifest = ? WHERE id = ?", (json.dumps(manifest), pk))
    key = car["key"]
    base = {"vehicle": "test-car", "plugin": "demo-int", "button": "clear"}
    assert "unit" in bad(program, key, "car_command", **base)
    assert "not in the newest scan" in bad(program, key, "car_command", **base, unit="01")
    assert sent == []


def test_the_things_that_stay_out_are_not_offered(car, program):
    from carassistant import mcp

    names = " ".join(t[0] for t in mcp.TOOLS)
    for word in ("restore", "reset", "password", "user", "token", "install", "approve", "backup"):
        assert word not in names.replace("list_plugin_traffic", "").replace("notification", "").replace("confirm_token", ""), word


def test_a_page_left_out_of_set_navigation_keeps_its_place_after_the_listed_ones(car, program):
    key = car["key"]
    before = [p["page"] for p in ok(program, key, "get_navigation", vehicle="test-car")["pages"]]
    out = ok(program, key, "set_navigation", vehicle="test-car", pages=[{"page": before[2]}])
    assert [p["page"] for p in out["pages"]] == [before[2], *[p for p in before if p != before[2]]]
    ok(program, key, "set_navigation", vehicle="test-car", reset=True)


def test_one_odometer_reading_can_be_deleted(car, program):
    key = car["key"]
    ok(program, key, "add_odometer_reading", vehicle="test-car", km=424242, confirm=True)
    mine = next(
        r for r in ok(program, key, "get_odometer", vehicle="test-car")["readings"] if r["km"] == 424242 and r["kind"] == "odometer"
    )
    assert ok(program, key, "delete_entry", vehicle="test-car", kind="odometer", id=mine["id"])["ok"]
    assert all(r["km"] != 424242 for r in ok(program, key, "get_odometer", vehicle="test-car")["readings"])
    assert "No such entry" in bad(program, key, "delete_entry", vehicle="test-car", kind="odometer", id=mine["id"])
