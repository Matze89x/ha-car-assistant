"""The diagnosis report (carassistant/diag.py, diagreport.py, docs/diagnosis.md): what is recorded, that nothing private is, the windows, the cost of a switch
that is off, and the pages of the settings."""

import json
import logging
import time
from datetime import UTC, datetime, timedelta

import pytest

from carassistant import config, db, diag, diagreport

SECRETS = {
    "name": "Mein Schatzi",
    "plate": "AB-CD 123",
    "vin": "WVWZZZ1JZXW000001",
    "user": "maria.musterfrau",
    "entity": "device_tracker.zoe_position_nord",
    "setting": "hunter2-correct-battery",
    "mail": "maria@example.com",
    "address": "mycar.example.org",
}


@pytest.fixture(autouse=True)
def _clean_diag():
    def wipe():
        diag.clear()
        diag._seen_logs.clear()
        diag._decided.clear()
        diag._last_trim[0] = float("-inf")
        diag.forget()

    wipe()
    yield
    wipe()


@pytest.fixture()
def recording(env):
    """The diagnosis switched on (a release has it off until a person chooses)."""
    with db.tx() as conn:
        db.set_setting(conn, diag.SETTING, "1")
    diag.forget()
    assert diag.on()
    return env


def _kinds(minutes: int = 60) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for _ts, kind, data in diag.rows_since(minutes):
        out.setdefault(kind, []).append(data)
    return out


def _with_secrets(conn) -> int:
    vid = conn.execute(
        "INSERT INTO vehicles(name, plate, vin, fuel_type) VALUES(?,?,?, 'petrol')", (SECRETS["name"], SECRETS["plate"], SECRETS["vin"])
    ).lastrowid
    conn.execute(
        "INSERT INTO users(username, display_name, created_at) VALUES(?,?, '2026-01-01T00:00:00')", (SECRETS["user"], "Maria Musterfrau")
    )
    conn.execute(
        "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, status, settings, created_at) VALUES(?, 'plugin', 'demo-plugin', ?, 'configured', ?, '2026-01-01T00:00:00')",
        (vid, json.dumps({"version": "1.2.0"}), json.dumps({"password": SECRETS["setting"], "username": SECRETS["mail"]})),
    )
    return vid


# ------------------------------------------------------------------ the switch


def test_a_release_records_nothing_until_a_person_switches_it_on(env, monkeypatch):
    monkeypatch.setenv("CARASSISTANT_BUILD_VERSION", "0.7.10")
    diag.forget()
    assert not diag.default_on() and not diag.on()
    diag.record("log", msg="x")
    with db.tx() as conn:
        conn.execute("SELECT 1")
    assert diag.flush() == 0 and not diag.file_path().exists()


def test_the_developer_add_on_records_by_default_and_a_choice_wins(env, monkeypatch):
    monkeypatch.setenv("CARASSISTANT_BUILD_VERSION", "0.7.10.2")
    diag.forget()
    assert diag.default_on() and diag.on()
    with db.tx() as conn:
        db.set_setting(conn, diag.SETTING, "0")
    diag.forget()
    assert not diag.on()


def test_a_switch_that_is_off_costs_next_to_nothing(env):
    assert not diag.on()
    assert diag.tx_begin() is None and diag.out("source", "https://example.org/x") is diag._NO_OUT
    started = time.perf_counter()
    for _ in range(20000):
        diag.record("req", r="/x")
        diag.tx_begin()
    assert time.perf_counter() - started < 0.5  # (about 0.3 microseconds each, a loose bound for a slow runner)
    assert not diag._queue


# ------------------------------------------------------------------ what is recorded


def test_a_request_is_noted_by_its_route_and_never_by_its_address(recording):
    from fastapi.testclient import TestClient

    from carassistant.asgi import app

    client = TestClient(app, follow_redirects=False)
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Mein Schatzi', 'petrol')").lastrowid
    client.get("/settings/system?secret=hunter2&lat=52.52437")
    client.get(f"/v/{vid}/files?secret=hunter2")
    client.get("/healthz")
    client.get("/static/app.js")
    reqs = _kinds()["req"]
    assert len(reqs) == 2  # (the health check and the files of the app itself are routine)
    one, two = reqs
    assert one["r"] == "/settings/system" and one["m"] == "GET" and one["st"] == 200 and one["k"] == "page"
    assert one["tx"] >= 1 and one["dbms"] >= 0 and one["ms"] > 0 and one["out"] > 1000
    assert two["r"] == "/v/{vid}/files"  # the pattern of the route: the number (or the name) of the car is not in it
    raw = diag.file_path().read_bytes()
    for private in (b"hunter2", b"52.52437", b"secret="):
        assert private not in raw


def test_a_unit_of_work_on_the_database_is_counted_with_its_place_in_the_code(recording):
    def my_unit_of_work():
        with db.tx() as conn:
            conn.execute("INSERT INTO settings(key, value) VALUES('t.x', '1')")

    my_unit_of_work()
    with db.tx() as conn:
        conn.execute("SELECT 1")
    sites = {d["site"]: d for d in _kinds().get("dbsite", [])}
    assert sites["test_diag.my_unit_of_work"]["n"] == 1 and sites["test_diag.my_unit_of_work"]["w"] == 1  # (the caller of ``with db.tx()``)
    assert sites["test_diag.test_a_unit_of_work_on_the_database_is_counted_with_its_place_in_the_code"]["w"] == 0


def test_a_slow_and_a_failed_unit_are_noted_by_themselves(recording, monkeypatch):
    monkeypatch.setattr(diag, "SLOW_TX_MS", 20.0)
    with db.tx() as conn:
        time.sleep(0.05)
        conn.execute("SELECT 1")
    with pytest.raises(RuntimeError), db.tx() as conn:
        conn.execute("SELECT 1")
        raise RuntimeError("the words of this error may hold a name: Mein Schatzi")
    slow = _kinds()["dbtx"]
    assert len(slow) == 2 and slow[0]["ms"] >= 20 and slow[0]["err"] is None
    assert slow[1]["err"] == "RuntimeError"  # the KIND of an error, never what it said
    assert b"Schatzi" not in diag.file_path().read_bytes()


def test_a_locked_database_is_named_as_such(recording):
    import sqlite3

    with pytest.raises(sqlite3.OperationalError), db.tx():
        raise sqlite3.OperationalError("database is locked")
    assert _kinds()["dbtx"][0]["err"] == "OperationalError:locked"


def test_warnings_and_errors_of_the_log_are_kept_once_a_minute(recording):
    tap = diag.LogTap()
    logger = logging.getLogger("carassistant.something")
    logger.addHandler(tap)
    try:
        for _ in range(5):
            logger.warning("The thing 42 broke")
        logger.info("a routine line")
        logging.getLogger("carassistant.plugins").warning("a line that has its own entry")
        try:
            raise ValueError("x")
        except ValueError:
            logger.exception("An error with a traceback")
    finally:
        logger.removeHandler(tap)
    lines = _kinds()["log"]
    assert [d["msg"] for d in lines] == ["The thing 42 broke", "An error with a traceback"]
    assert lines[1]["exc"].startswith("ValueError @ test_diag.")  # where it came from, not what it said


def test_the_lines_of_plugins_are_counted_and_only_their_warnings_keep_the_words(recording):
    from carassistant import connectors

    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Car', 'petrol')").lastrowid
        now = datetime.now(UTC).isoformat(timespec="seconds")
        connectors.write_logs(conn, vid, "demo-plugin", [(now, "info", "poll", "reading 1"), (now, "info", "poll", "reading 2")])
        connectors.write_logs(conn, vid, "demo-plugin", [(now, "error", "login", "the login failed for maria@example.com")])
        connectors.app_log(conn, vid, "demo-plugin", "info", "system", "The service started")
    kinds = _kinds()
    assert [d["n"] for d in kinds["plugn"]] == [2]  # two info lines of the plugin: a number, not their words
    texts = {d["msg"]: d["own"] for d in kinds["plug"]}
    assert texts == {"the login failed for maria@example.com": False, "The service started": True}


def test_the_run_of_the_trips_is_explained_without_a_place(recording):
    from carassistant import trips

    base = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Car', 'petrol')").lastrowid
        for i in range(8):
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh) VALUES(?,?,?,?,40)",
                (vid, (base + timedelta(seconds=30 * i)).isoformat(timespec="seconds"), 52.5243 + i * 0.002, 13.4105),
            )
        for i in range(2):  # a hop of 100 m, twenty minutes later
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh) VALUES(?,?,?,?,40)",
                (vid, (base + timedelta(minutes=30, seconds=30 * i)).isoformat(timespec="seconds"), 52.6 + i * 0.0005, 13.5),
            )
        assert trips.from_track(conn, vid, base + timedelta(hours=1)) == 1
    decisions = _kinds()["trip"]
    assert [d["outcome"] for d in decisions] == ["trip", "left out"]
    assert decisions[0]["pts"] == 8 and decisions[0]["closed"] == "quiet" and decisions[1]["gap"] > 1500
    raw = diag.file_path().read_bytes()
    assert b"52." not in raw and b"13.4" not in raw  # not one coordinate


def test_a_decision_is_noted_once_however_often_the_trips_are_looked_at(recording):
    from carassistant import trips

    base = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Car', 'petrol')").lastrowid
        for i in range(2):
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh) VALUES(?,?,?,?,40)",
                (vid, (base + timedelta(seconds=30 * i)).isoformat(timespec="seconds"), 52.5 + i * 0.0005, 13.4),
            )
        for _ in range(3):
            trips.from_track(conn, vid, base + timedelta(hours=1))
    assert len(_kinds()["trip"]) == 1


def test_a_run_that_never_ends_is_noted_once_an_hour(recording):
    from carassistant import trips

    base = datetime(2026, 12, 3, 9, 0, tzinfo=UTC)
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Car', 'petrol')").lastrowid
        for i in range(
            12
        ):  # a tracker that reports every five minutes while the car goes on: one run of an hour, never quiet for ten minutes
            conn.execute(
                "INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, speed_kmh) VALUES(?,?,?,?,0)",
                (vid, (base + timedelta(minutes=5 * i)).isoformat(timespec="seconds"), 52.5 + 0.009 * i, 13.4),
            )
        now = base + timedelta(minutes=57)
        trips.from_track(conn, vid, now)
        trips.from_track(conn, vid, now + timedelta(minutes=1))
    waiting = _kinds()["trip"]
    assert len(waiting) == 1 and waiting[0]["outcome"] == "waiting" and waiting[0]["span"] == 3300


def test_what_leaves_the_app_is_noted_with_a_mark_for_a_private_host(recording):
    with diag.out("source", "https://raw.githubusercontent.com/x/y/main/index.json") as seen:
        seen.status, seen.nbytes = 200, 1234
    with diag.out("source", "https://mycar.example.org/private/index.json?token=abc") as seen:
        seen.status = 404
    with pytest.raises(ValueError), diag.out("connector", "https://api.example.net/v1/x"):
        raise ValueError("err.src_net")
    out = _kinds()["out"]
    assert out[0]["host"] == "raw.githubusercontent.com" and out[0]["st"] == 200 and out[0]["bytes"] == 1234
    assert out[1]["host"].startswith("host-") and out[2]["host"].startswith("host-") and out[1]["host"] != out[2]["host"]
    assert out[2]["err"] == "ValueError err.src_net"
    raw = diag.file_path().read_bytes()
    assert b"mycar.example.org" not in raw and b"api.example.net" not in raw and b"token=abc" not in raw


def test_the_stages_of_an_update_are_noted(recording):
    from carassistant import updprogress

    run = updprogress.begin(7, ("read", "download", "save"), "tok")
    run.stage("read", 1.0)
    run.stage("download", 0.5, 10, 20)
    run.stage("download", 0.9, 18, 20)  # (the same stage again says nothing new)
    run.finish(True)
    assert [(d["ev"], d["stage"]) for d in _kinds()["upd"]] == [("begin", "read"), ("stage", "download"), ("finish", "download")]


# ------------------------------------------------------------------ the report is clean


def test_the_report_holds_nothing_private(recording):
    with db.tx() as conn:
        vid = _with_secrets(conn)
        from carassistant import connectors

        connectors.write_logs(
            conn,
            vid,
            "demo-plugin",
            [
                (
                    "2026-12-03T10:00:00",
                    "error",
                    "poll",
                    f"login failed for {SECRETS['mail']} at 52.52437, 13.41053 odometer 123456 km code 98765",
                )
            ],
        )
        connectors.app_log(
            conn, vid, "demo-plugin", "warn", "ha", f"{SECRETS['entity']} has no value for {SECRETS['name']} ({SECRETS['plate']})"
        )
        connectors.app_log(conn, vid, "demo-plugin", "warn", "ha", "sensor.some_other_thing_12 and switch.garage_door are not known")
    logger = logging.getLogger("carassistant.something")
    tap = diag.LogTap()
    logger.addHandler(tap)
    try:
        logger.warning(
            "Request to https://%s/api/x?token=abc failed; vin %s; user %s; ip 192.0.2.20; token ca_%s; password %s; Bearer abcdef.ghijkl-123456",
            SECRETS["address"],
            SECRETS["vin"],
            SECRETS["user"],
            "x" * 40,
            SECRETS["setting"],
        )
        logger.warning("fix at 52.52437,13.41053 and /Users/maria/Documents/x and fe80::1ff:fe23:4567:890a and AB CD 1234")
    finally:
        logger.removeHandler(tap)
    text = diagreport.build(60)
    for key, private in SECRETS.items():
        if key != "address":
            assert private not in text, key
    for private in (
        "52.52437",
        "13.41053",
        "192.0.2.20",
        "abcdef.ghijkl",
        "mycar.example.org",
        "/Users/maria",
        "fe80::",
        "xxxxxxxxxxxxxxxxxxxxxxxx",
        "123456",
        "98765",
    ):
        assert private not in text, private
    assert (
        "sensor.some_other_thing_12" not in text and "switch.garage_door" not in text and "<entity>" in text
    )  # (an entity nobody bound is cleaned as well)
    assert "car1" in text and "user1" in text  # a name is never gone without a mark
    assert "demo-plugin 1.2.0" in text  # (the id and the version of a package are not private)
    assert "<url host-" in text and "<setting>" in text  # (the e-mail of the plugin's settings is a name the database knows)
    assert (
        diagreport.Scrub().text("mail to someone@example.org") == "mail to <email>"
    )  # (and any other e-mail address is caught by its shape)


def test_the_words_of_a_plugin_lose_their_numbers_but_the_words_of_the_app_keep_them(recording):
    from carassistant import connectors

    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Car', 'petrol')").lastrowid
        connectors.write_logs(
            conn, vid, "demo-plugin", [("2026-12-03T10:00:00", "error", "poll", "HTTP 401 after 3 tries at 2026-12-03 odometer 54321.7")]
        )
        connectors.app_log(conn, vid, "demo-plugin", "warn", "ha", "The entity answered 404 after 2026 ms")
    text = diagreport.build(60)
    assert "HTTP 401 after 3 tries at # odometer #.#" in text.replace(
        "-12-03", ""
    )  # status codes and small counts stay, long numbers and decimals do not
    assert "The entity answered 404 after 2026 ms" in text


def test_a_report_says_how_long_requests_took_and_what_they_did_on_the_database(recording):
    from fastapi.testclient import TestClient

    from carassistant.asgi import app

    client = TestClient(app, follow_redirects=False)
    for _ in range(3):
        client.get("/settings/system")
    client.get("/nothing-here")
    text = diagreport.build(60)
    assert "== Pages and calls by route (4 requests) ==" in text
    assert "GET /settings/system" in text and "p95 ms" in text
    assert "Requests that failed:" in text and "-> 404" in text
    assert "Version   : " in text and "Window    : the last 1 h" in text


def test_times_are_counted_back_and_no_clock_time_is_in_the_report(recording):
    diag._queue.append((time.time() - 5400, "log", {"lvl": "WARNING", "lg": "carassistant.x", "msg": "old", "exc": None, "rep": 0}))
    text = diagreport.build(180)
    assert "T-01:30:0" in text or "T-01:29:5" in text
    assert not any(token in text for token in ("2026-", "2027-"))  # no date at all


# ------------------------------------------------------------------ the windows and the keeping


def test_a_report_reaches_back_only_as_far_as_the_window(recording):
    now = time.time()
    for age, text in ((600, "ten minutes ago"), (7200, "two hours ago"), (50000, "fourteen hours ago")):
        diag._queue.append((now - age, "log", {"lvl": "WARNING", "lg": "carassistant.x", "msg": text, "exc": None, "rep": 0}))
    assert [d["msg"] for d in _kinds(15)["log"]] == ["ten minutes ago"]
    assert [d["msg"] for d in _kinds(180)["log"]] == ["two hours ago", "ten minutes ago"] or len(_kinds(180)["log"]) == 2
    assert len(_kinds(1440)["log"]) == 3
    assert "fourteen hours ago" not in diagreport.build(720) and "two hours ago" in diagreport.build(720)


def test_an_unknown_window_is_an_hour(recording):
    assert "the last 1 h" in diagreport.build(7)


def _unit_of_work_here():  # (a unit of work on the database from a place of its own: the next flush notes it as an entry of its own)
    with db.tx() as conn:
        db.get_setting(conn, "diag.test")


def _unit_of_work_there():
    with db.tx() as conn:
        db.get_setting(conn, "diag.test")


def test_what_is_older_than_48_hours_and_what_is_too_many_is_dropped(recording, monkeypatch):
    now = time.time()
    monkeypatch.setattr(diag, "MAX_ROWS", 20)
    diag._queue.extend(
        [(now - 60 * 3600, "log", {"msg": "ancient"})] + [(now - 30 + i, "log", {"msg": f"m{i}"}) for i in range(30)]
    )  # (all at once)
    diag.flush()
    # The units of work on the database of other places (and the warning of another thread) come into the file as entries of their own, a different number each
    # time - the CI once counted 22 where 21 had been the most. So the cut is looked at through the entries of this test, and two such entries are made on purpose.
    _unit_of_work_here()
    _unit_of_work_there()
    mine = {"ancient"} | {f"m{i}" for i in range(30)}
    kept = [
        d["msg"] for d in _kinds(70 * 60)["log"] if d.get("msg") in mine
    ]  # (a window of 70 hours: the entry of 60 hours ago would be in it)
    assert "ancient" not in kept  # older than 48 hours: gone ...
    assert 0 < len(kept) <= 20 and "m29" in kept and "m0" not in kept  # ... and of too many only the newest stay


def test_a_broken_file_is_replaced_not_a_reason_to_fail(recording):
    diag.file_path().write_bytes(b"this is not a database at all" * 100)
    diag.record("log", msg="after the break")
    diag.flush()
    assert [d["msg"] for d in _kinds()["log"]] == ["after the break"]


def test_deleting_what_was_recorded_leaves_nothing(recording):
    diag.record("log", msg="x")
    diag.flush()
    assert diag.file_path().exists()
    diag.clear()
    assert not diag.file_path().exists() and diag.stats() == {"rows": 0, "hours": 0.0, "kb": 0}


def test_recording_ten_thousand_entries_is_quick(recording):
    started = time.perf_counter()
    for _i in range(10000):
        diag.record("req", r="/v/{vid}/fuel", m="GET", st=200, ms=12.5, tx=3, dbms=4.1, w=0, out=2048, k="page")
    queued = time.perf_counter() - started
    diag.flush()
    written = time.perf_counter() - started
    assert queued < 1.0 and written < 3.0  # (about 3 microseconds an entry, and 0.1 second for the batch; the bounds are for a slow runner)
    assert (
        len(_kinds()["req"]) == 10000
    )  # (only the requests: a slow unit of work of ANOTHER thread on a busy machine is an entry of its own kind, too)


# ------------------------------------------------------------------ the pages


def test_the_settings_show_the_card_with_the_switch_and_the_windows(recording, client):
    page = client.get("/settings/system").text
    assert 'id="diagnosis"' in page and 'action="/settings/diagnosis"' in page
    assert ">15 min<" in page and ">48 h<" in page and 'formaction="/settings/diagnosis.txt"' in page
    assert "Nothing recorded yet." in page or "entries recorded" in page


def test_the_switch_is_stored_and_takes_effect_at_once(env, client):
    assert client.post("/settings/diagnosis", data={"on": "1", "ajax": "1"}).status_code == 204
    assert diag.on()
    assert client.post("/settings/diagnosis", data={"ajax": "1"}).status_code == 204
    assert not diag.on() and config.stored_setting(diag.SETTING) == "0"


def test_the_report_can_be_looked_at_and_downloaded(recording, client):
    diag.record("log", lvl="WARNING", lg="carassistant.x", msg="A warning to find", exc=None, rep=0)
    page = client.get("/settings/diagnosis?minutes=180")
    assert page.status_code == 200 and "A warning to find" in page.text and "Diagnosis report" in page.text
    assert '<option value="180" selected>' in page.text
    download = client.get("/settings/diagnosis.txt?minutes=180")
    assert download.status_code == 200 and download.headers["content-type"].startswith("text/plain")
    assert "attachment" in download.headers["content-disposition"] and download.headers["cache-control"] == "no-store"
    assert download.text.startswith("Car Assistant - diagnosis report") and "A warning to find" in download.text


def test_the_recording_can_be_deleted_from_the_settings(recording, client):
    diag.record("log", msg="x")
    assert _kinds()["log"]
    assert client.post("/settings/diagnosis/clear").status_code == 303
    assert "log" not in _kinds()  # (what the app did since then - its units of work on the database - is noted again)


def test_only_an_administrator_reaches_the_diagnosis():
    from carassistant import auth_web

    for path in ("/settings/diagnosis", "/settings/diagnosis.txt", "/settings/diagnosis/clear"):
        assert auth_web.admin_only(path)


def test_the_help_link_of_the_card_leads_to_the_page_about_it():
    from carassistant import helplinks

    assert helplinks.url("en", "diagnosis").endswith("/diagnosis.html")
    assert helplinks.url("de", "diagnosis").endswith("/de/diagnosis.html")


def test_a_factory_reset_deletes_what_was_recorded(recording, client):
    diag.record("log", lvl="WARNING", lg="carassistant.x", msg="before the reset", exc=None, rep=0)
    assert _kinds()["log"]
    assert client.post("/settings/reset", data={"confirm": "RESET"}).status_code == 303
    assert "log" not in _kinds()


def test_a_plugin_cannot_put_its_own_words_into_the_level_or_the_source_of_a_line(recording):
    from carassistant import connectors

    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Car', 'petrol')").lastrowid
        connectors.write_logs(
            conn,
            vid,
            "demo-plugin",
            [
                ("2026-12-03T10:00:00", "at home 52.5", "52.52437, 13.41053 Hauptstrasse 12", "x"),
                ("2026-12-03T10:00:01", "info", "poll", "y"),
            ],
        )
    notes = {(d["lvl"], d["src"]) for d in _kinds()["plugn"]}
    assert notes == {("other", "other"), ("info", "poll")}
    raw = diag.file_path().read_bytes().decode("utf-8", "ignore")
    assert "at home" not in raw and "Hauptstrasse" not in raw and "52.5" not in raw
