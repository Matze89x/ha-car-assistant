"""The request log of the Diagnosis tab (scanlog.py), the staged wait (scans.stage), the driving hint, *Send again*, partial results and the optional additions of
``scan-state`` (``reason``, ``progress``, ``heartbeat``)."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from tests.test_connectors import hdr, setup
from tests.test_faultcodes import SCAN_BUTTONS, _install, _later, _put, _scan
from tests.test_web import slug

from carassistant import db, scanlog, scans, vehiclebackup


@pytest.fixture()
def scanner(client, monkeypatch):
    """A plugin of the car with the button *scan*: the Diagnosis tab offers its start button."""
    return _install(client, monkeypatch, SCAN_BUTTONS)


@pytest.fixture()
def api(env):
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)


BOTH = [
    {"id": "full", "label": "Full", "action": "/priv/scan", "command": "scan", "mode": "full"},
    {"id": "quick", "label": "Quick", "action": "/priv/scan", "command": "scan", "mode": "quick"},
]


def _rows(vid: int) -> list[dict]:
    with db.tx() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM scan_requests WHERE vehicle_id = ? ORDER BY id", (vid,))]


def _live(vid: int, **values) -> None:
    with db.tx() as conn:
        for key, value in values.items():
            conn.execute(
                "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?) ON CONFLICT(vehicle_id, key) DO UPDATE SET value = excluded.value, updated = excluded.updated",
                (vid, key, str(value), datetime.now(UTC).isoformat(timespec="seconds")),
            )


def _press(client, vid, pk, button="scan"):
    from carassistant import addons_web

    addons_web._command_times.clear()  # (the rate limit of six commands a minute is not what is tested here)
    return client.post(f"/v/{slug(vid)}/integrations/{pk}/button/{button}", data={})


def _stage(vid: int, minutes: float = 0) -> dict:
    with db.tx() as conn:
        return scans.stage(conn, vid, _later(minutes) if minutes else None)


def _say(vid: int, word: dict, minutes: float = 0) -> None:
    with db.tx() as conn:
        scans.put_state(conn, vid, word, now=_later(minutes) if minutes else None)


# ---------------------------------------------------------------------------------------------------------------- the log: its lifecycle


def test_a_request_is_logged_with_who_the_car_and_how_it_ended(client, scanner):
    vid, pk, _sent = scanner
    _live(vid, ignition="on", speed_kmh=0)
    assert _press(client, vid, pk).status_code == 303
    (row,) = _rows(vid)
    ctx = json.loads(row["car_context"])
    assert row["kind"] == "full" and row["requested_by_name"] == "system" and row["accepted_at"] and row["service_status"] == "ok"
    assert ctx["ign"] == "on" and ctx["speed_kmh"] == 0 and ctx["trip"] is False and ctx["driving"] is False and "live_age_s" in ctx
    assert row["picked_up_at"] is None and row["outcome"] == "" and row["finished_at"] is None
    _say(vid, {"state": "reading", "phase": "dtc", "n": "1/3", "progress": {"done": 1, "total": 3}, "token": "never kept"})
    (row,) = _rows(vid)
    last = json.loads(row["last_state"])
    assert row["picked_up_at"] and row["last_state_at"] and last["state"] == "reading" and last["progress"] == {"done": 1, "total": 3}
    assert "token" not in row["last_state"]
    _put(vid, _scan(0.1, "P0420"))  # the scan after the request is the result
    (row,) = _rows(vid)
    assert row["outcome"] == "done" and row["finished_at"] and row["reason"] == ""


def test_every_end_has_its_outcome_and_a_late_result_turns_silence_into_done(client, scanner):
    vid, pk, _sent = scanner
    _press(client, vid, pk)  # (1) nothing ever comes: a plugin that never reports its state, ten minutes
    assert _stage(vid, scans.WAIT_MINUTES + 1)["phase"] == "silent"
    assert [(r["outcome"], r["reason"]) for r in _rows(vid)] == [("silent_never_picked_up", "no_sign")]
    _press(client, vid, pk)  # (2) taken up, then it falls silent
    _say(vid, {"state": "reading"})
    assert _stage(vid, 4)["stage"] == "stalled"
    assert _rows(vid)[-1]["outcome"] == "silent_stalled"
    _press(client, vid, pk)  # (3) the plugin gives it back
    with db.tx() as conn:
        scans.put_state(conn, vid, {"withdraw": "scan", "reason": "ignition went off"})
    assert (_rows(vid)[-1]["outcome"], _rows(vid)[-1]["reason"]) == ("withdrawn", "ignition went off")
    _press(client, vid, pk)  # (4) the person throws it away
    assert client.post(f"/v/{vid}/security/discard", data={}).status_code == 303
    assert _rows(vid)[-1]["outcome"] == "discarded"
    _press(client, vid, pk)  # (5) a clearing nobody confirms
    with db.tx() as conn:
        scans.ask(conn, vid, "clear", rid=_rows(vid)[-1]["id"], now=_later(-60 * 7))
        assert scans.phase(conn, vid) == "unconfirmed"
    assert _rows(vid)[-1]["outcome"] == "unconfirmed"
    _press(client, vid, pk)  # (6) the plugin says that nothing will come
    _say(vid, {"state": "no_contact"})
    assert _stage(vid)["phase"] == "silent" and _rows(vid)[-1]["outcome"] == "error" and _rows(vid)[-1]["reason"] == "no_contact"
    _put(vid, _scan(0.1, "P0420"))  # (6, late) ... and a scan comes after all
    assert (_rows(vid)[-1]["outcome"], _rows(vid)[-1]["reason"]) == ("done", "late")
    with db.tx() as conn:
        db.set_setting(
            conn, f"{scans.STATE}.{vid}", None
        )  # (a word of the request before, from the same second, would count for the next one)
    _press(client, vid, pk)  # (7) a new press while one is open: the old one is superseded
    _press(client, vid, pk)
    assert [(r["outcome"], r["reason"]) for r in _rows(vid)][-2:] == [("superseded", ""), ("", "")]


def test_a_refused_press_is_logged_as_an_error_and_a_hidden_one_is_not(client, scanner):
    vid, pk, sent = scanner
    _live(vid, ignition="off")
    assert _press(client, vid, pk).status_code == 200 and sent == []
    (row,) = _rows(vid)
    assert row["outcome"] == "error" and "ignition is off" in row["reason"] and row["accepted_at"] is None and row["finished_at"]
    with db.tx() as conn:
        assert scans.asked(conn, vid) is None  # (nothing is waited for)
    assert _press(client, vid, pk, "nope").status_code == 404 and len(_rows(vid)) == 1


def test_the_log_never_raises_and_keeps_90_days_and_200_rows(client, scanner):
    vid, _pk, _sent = scanner
    with db.tx() as conn:
        conn.execute("DROP TABLE scan_requests")  # (the worst case: the table is gone)
        assert scanlog.request(conn, vid, "full", "x", {}, True) is None
        scanlog.state(conn, vid, 1, {"state": "reading"})
        scanlog.finish(conn, vid, 1, "done")
        assert scanlog.recent(conn, vid) == [] and scanlog.kind_of(conn, vid, 1) == "full" and not scanlog.seen_plugin_state(conn, vid)
        assert scanlog.context(conn, 99999)["ign"] is None
        conn.execute(
            "CREATE TABLE scan_requests (id INTEGER PRIMARY KEY AUTOINCREMENT, vehicle_id INTEGER, requested_at TEXT, kind TEXT, requested_by_name TEXT, car_context TEXT,"
            " accepted_at TEXT, service_status TEXT, picked_up_at TEXT, last_state TEXT, last_state_at TEXT, finished_at TEXT, outcome TEXT, reason TEXT)"
        )
    with db.tx() as conn:
        old = (datetime.now(UTC) - timedelta(days=91)).isoformat(timespec="seconds")
        conn.execute("INSERT INTO scan_requests(vehicle_id, requested_at, kind) VALUES(?,?,?)", (vid, old, "full"))
        for _ in range(scanlog.KEEP_ROWS + 20):
            conn.execute(
                "INSERT INTO scan_requests(vehicle_id, requested_at, kind) VALUES(?,?,?)", (vid, datetime.now(UTC).isoformat(), "full")
            )
        scanlog.request(conn, vid, "full", None, {}, True)
    rows = _rows(vid)
    assert len(rows) == scanlog.KEEP_ROWS and all(r["requested_at"] != old for r in rows)


def test_the_log_is_part_of_the_backup_of_the_car(client, scanner):
    vid, pk, _sent = scanner
    _press(client, vid, pk)
    assert "scan_requests" in vehiclebackup.LISTS and "scan_requests" in vehiclebackup.PART_TABLES["history"]
    with db.tx() as conn:
        import io
        import zipfile

        data = json.loads(zipfile.ZipFile(io.BytesIO(vehiclebackup.export(conn, vid))).read("vehicle.json"))
    assert [r["kind"] for r in data["tables"]["scan_requests"]] == ["full"]


# ---------------------------------------------------------------------------------------------------------------- the staged wait


def test_a_plugin_that_is_still_reading_is_never_shown_as_no_answer(client, scanner):
    vid, pk, _sent = scanner
    _press(client, vid, pk)
    assert _stage(vid)["stage"] == "sent" and not _stage(vid)["quiet"]
    _say(vid, {"state": "reading", "phase": "dtc"}, minutes=10.5)  # the old ordering bug: minute ten beat the progress
    here = _stage(vid, 11)
    assert here["phase"] == "waiting" and here["stage"] == "reading"
    _say(vid, {"state": "reading"}, minutes=29)
    assert _stage(vid, 29.5)["phase"] == "waiting"  # (it keeps reporting: waited for)
    assert _stage(vid, 31)["stage"] == "too_slow"  # ... up to the cap


def test_every_stage_from_sent_to_never_picked_up(client, scanner):
    vid, pk, _sent = scanner
    _press(client, vid, pk)
    with db.tx() as conn:
        scans.ask(conn, vid, "scan", now=_later(-30), rid=_rows(vid)[0]["id"])  # (a request of half an hour ago)
    _say(vid, {"state": "waiting", "expected_in_s": 90}, minutes=-0.5)  # (the plugin reports: from now on silence is a sign)
    _put(vid, _scan(0.1, "P0420"))
    _press(client, vid, pk)  # a second request of a plugin that has reported before
    assert _stage(vid, 0.2)["stage"] == "sent" and not _stage(vid, 0.2)["quiet"]
    quiet = _stage(vid, scans.SENT_QUIET_S / 60 + 0.1)
    assert quiet["stage"] == "sent" and quiet["quiet"] and quiet["phase"] == "waiting"
    assert _stage(vid, 2.9)["phase"] == "waiting"
    never = _stage(vid, scans.PICKUP_S / 60 + 0.1)
    assert (never["phase"], never["stage"], never["reason"]) == ("silent", "never_picked_up", "never_picked_up")
    _say(vid, {"state": "waiting"})
    assert _stage(vid)["stage"] == "taken_up"
    _say(vid, {"state": "reading", "progress": {"done": 4, "total": 20}})
    here = _stage(vid)
    assert here["stage"] == "reading" and here["progress"] == {"done": 4, "total": 20}
    assert _stage(vid, 2.5)["phase"] == "waiting" and _stage(vid, 3.5)["stage"] == "stalled"  # three minutes without a word
    _say(vid, {"state": "reading", "heartbeat": 300})  # a plugin that announced a slow beat is given its time
    assert _stage(vid, 9)["phase"] == "waiting" and _stage(vid, 11)["stage"] == "stalled"
    _say(vid, {"state": "waiting", "expected_in_s": 600})  # ... and one that said when the car will be in touch
    assert _stage(vid, 12)["phase"] == "waiting" and _stage(vid, 14)["stage"] == "stalled"
    _say(vid, {"state": "refused", "reason": "adapter_busy"})
    assert (_stage(vid)["stage"], _stage(vid)["reason"]) == ("ended", "adapter_busy")


def test_a_quick_search_is_waited_for_ten_minutes_at_most(client, monkeypatch):
    vid, _pk, _sent = _install(client, monkeypatch, BOTH)
    _press(client, vid, _pk, "quick")
    assert _rows(vid)[0]["kind"] == "quick"
    _say(vid, {"state": "reading"}, minutes=9)
    assert _stage(vid, 9.5)["phase"] == "waiting" and _stage(vid, 10.5)["stage"] == "too_slow"


def test_the_clearing_and_the_other_phases_keep_their_words(client, scanner):
    vid, _pk, _sent = scanner
    assert _stage(vid)["phase"] == "none"
    _put(vid, _scan(1, "P0420"))
    assert _stage(vid)["phase"] == "ready"
    with db.tx() as conn:
        scans.ask(conn, vid, "clear")
    assert _stage(vid)["phase"] == "cleared" and _stage(vid, 60 * 7)["phase"] == "unconfirmed"
    with db.tx() as conn:
        scans.ask(conn, vid, "scan")
    _put(vid, _scan(0.1, "P0171"))
    assert _stage(vid)["phase"] == "done"


def test_the_tile_says_each_stage_in_words_with_the_reason(client, scanner):
    vid, pk, _sent = scanner
    base = f"/v/{slug(vid)}/security?tab=diagnosis"
    _put(vid, _scan(5, "P0420"))
    _press(client, vid, pk)
    assert "Request sent" in client.get(base).text
    _say(vid, {"state": "waiting"})
    assert "Waiting for the car" in client.get(base).text  # (taken up: the clock tile of the plugin that waits for the car)
    _say(vid, {"state": "reading", "phase": "dtc", "n": "3/11", "progress": {"done": 3, "total": 20}})
    page = client.get(base).text
    assert "Diagnosis running" in page and "Reading fault codes · 3/11" in page and "3 of 20 control units" in page
    # the plugin falls silent (the request is moved back in time): stalled, with the reason and the button again
    with db.tx() as conn:
        note = scans.asked(conn, vid)
        scans.ask(conn, vid, "scan", now=_later(-6), rid=note["rid"])
        row = json.loads(db.get_setting(conn, f"{scans.STATE}.{vid}"))
        row["at"] = (_later(-4)).isoformat(timespec="seconds")
        db.set_setting(conn, f"{scans.STATE}.{vid}", json.dumps(row))
    stalled = client.get(base).text
    assert "The plugin stopped reporting" in stalled and "Send again" in stalled and "How it works" in stalled
    _say(vid, {"state": "aborted", "reason": "adapter_busy"})
    ended = client.get(base).text
    assert "The diagnosis was interrupted" in ended and "the adapter is busy" in ended
    _say(vid, {"state": "refused", "reason": "x_unknown_code"})
    assert "x_unknown_code" in client.get(base).text  # (a code nobody knows is shown as it is)


def test_a_plugin_that_never_took_it_up_is_told_honestly(client, scanner):
    vid, pk, _sent = scanner
    base = f"/v/{slug(vid)}/security?tab=diagnosis"
    _press(client, vid, pk)
    with db.tx() as conn:
        scans.ask(conn, vid, "scan", now=_later(-30), rid=_rows(vid)[0]["id"])
    _say(vid, {"state": "reading"}, minutes=-10)
    _put(vid, _scan(0.1, "P0420"))
    _press(client, vid, pk)
    with db.tx() as conn:
        scans.ask(conn, vid, "scan", now=_later(-4), rid=_rows(vid)[-1]["id"])
    page = client.get(base).text
    assert "Not taken up" in page and "has not asked for it yet" in page and "Send again" in page


def test_the_page_poll_notices_each_stage(client, scanner):
    vid, pk, _sent = scanner
    _press(client, vid, pk)

    def mark() -> str:
        return client.get(f"/v/{vid}/live-state").json()["v"]

    first = mark()
    _say(vid, {"state": "waiting"})
    second = mark()
    _say(vid, {"state": "reading"})
    assert len({first, second, mark()}) == 3


# ---------------------------------------------------------------------------------------------------------------- the driving hint


def test_the_driving_hint_shows_before_and_after_pressing_and_never_blocks(client, monkeypatch):
    vid, pk, sent = _install(client, monkeypatch, BOTH)
    base = f"/v/{slug(vid)}/security?tab=diagnosis"
    _put(vid, _scan(5, "P0420"))
    assert "best done standing" not in client.get(base).text  # nothing known about the car: no hint
    _live(vid, speed_kmh=80)
    assert "best done standing" not in client.get(base).text  # the ignition is unknown: no hint
    _live(vid, ignition="on", speed_kmh=0)
    assert "best done standing" not in client.get(base).text  # it stands with the ignition on: that is how a diagnosis is done
    _live(vid, speed_kmh=80)
    before = client.get(base).text
    assert "best done standing" in before and "Quick search" in before
    assert _press(client, vid, pk, "full").status_code == 303 and len(sent) == 1  # (never blocked)
    row = _rows(vid)[0]
    assert json.loads(row["car_context"])["driving"] is True and json.loads(row["car_context"])["speed_kmh"] == 80
    after = client.get(base).text
    assert "The car was driving when the full search was started" in after
    _live(vid, speed_kmh=0)
    _press(client, vid, pk, "quick")  # a quick search while driving needs no hint afterwards
    assert "The car was driving when the full search" not in client.get(base).text


def test_a_running_trip_counts_as_driving_and_the_ignition_off_does_not(env):
    assert scanlog.driving(True, None, True, None) and scanlog.driving(True, 5.0, False, 3) and scanlog.driving(True, None, False, 4)
    assert (
        not scanlog.driving(None, 80.0, True, 3) and not scanlog.driving(False, 80.0, True, 3) and not scanlog.driving(True, 0.0, False, 3)
    )
    assert not scanlog.driving(True, None, False, None)


# ---------------------------------------------------------------------------------------------------------------- send again, partial results, the log fold


def test_send_again_is_a_new_request_and_the_old_one_stays_in_the_log(client, scanner):
    vid, pk, sent = scanner
    base = f"/v/{slug(vid)}/security?tab=diagnosis"
    _press(client, vid, pk)
    with db.tx() as conn:
        scans.ask(conn, vid, "scan", now=_later(-11), rid=_rows(vid)[0]["id"])
    page = client.get(base).text
    assert "No answer from the car" in page and "Send again" in page
    assert f'action="/v/{slug(vid)}/integrations/{pk}/button/scan"' in page
    assert _press(client, vid, pk).status_code == 303 and len(sent) == 2
    first, second = _rows(vid)
    assert first["outcome"] == "silent_never_picked_up" and second["outcome"] == "" and second["id"] > first["id"]
    assert _stage(vid)["stage"] == "sent"


def test_what_was_read_before_the_plugin_stopped_is_shown_as_incomplete(client, scanner):
    vid, pk, _sent = scanner
    base = f"/v/{slug(vid)}/security?tab=diagnosis"
    _press(client, vid, pk)
    units = [
        {"id": "7E0", "name": "Engine", "state": "read", "codes": 2},
        {"id": "7E1", "name": "Brakes", "state": "read", "codes": 0},
        {"id": "7E2", "name": "Airbag", "state": "reading"},
    ]
    _say(vid, {"state": "reading", "units": units})
    _say(vid, {"state": "aborted"})  # (an end that brings no units keeps what was read)
    page = client.get(base).text
    assert "Read so far - incomplete" in page and "2 of 3 control units were read" in page and "not saved" in page
    assert "Engine" in page and "2 codes" in page
    with db.tx() as conn:
        assert scans.read(conn, vid, 5) == []  # it is no scan
        assert scans.partial_units(None) is None and scans.partial_units({"units": [{"state": "reading"}]}) is None
    _put(vid, _scan(0.1, "P0420"))
    assert "Read so far - incomplete" not in client.get(base).text  # the real result replaces it


def test_a_stalled_tile_names_what_was_read(client, scanner):
    vid, pk, _sent = scanner
    _press(client, vid, pk)
    _say(vid, {"state": "reading", "units": [{"id": "7E0", "name": "Engine", "state": "read", "codes": 1}]})
    with db.tx() as conn:
        words = scans.stage_words(scans.stage(conn, vid, _later(5)), scans.progress(conn, vid), lambda k, **kw: f"{k}:{kw}", "then")
    assert words["resend"] and "scx.stalled_read" in words["sub"]


def test_the_request_log_fold_is_collapsed_and_only_for_those_who_may_manage(client, scanner, monkeypatch):
    from carassistant import nav_web

    vid, pk, _sent = scanner
    base = f"/v/{slug(vid)}/security?tab=diagnosis"
    _put(vid, _scan(5, "P0420"))
    assert "Request log" not in client.get(base).text  # nothing asked yet
    _press(client, vid, pk)
    for _ in range(12):
        with db.tx() as conn:
            scanlog.request(conn, vid, "quick", "ann", {}, False, "refused for a test")
    page = client.get(base).text
    fold = page.split('class="sub-card dg-rlog"')[1].split("</details>")[0]
    assert "Request log" in page and 'class="sub-card dg-rlog" open' not in page  # collapsed
    assert fold.count('class="dg-row"') == scanlog.SHOWN and "Quick search" in fold and "Error" in fold and "refused for a test" in fold
    assert "Full search" not in fold  # (the oldest rows are not in the last ten)
    monkeypatch.setattr(nav_web, "_may_manage", lambda request: False)
    assert "Request log" not in client.get(base).text


def test_the_discard_and_the_log_follow_the_403_rule_that_exists(client, scanner, monkeypatch):
    from carassistant import nav_web

    vid, pk, _sent = scanner
    _press(client, vid, pk)
    monkeypatch.setattr(nav_web, "_may_manage", lambda request: False)
    assert client.post(f"/v/{vid}/security/discard", data={}).status_code == 403
    assert _rows(vid)[0]["outcome"] == ""  # (nothing changed)


# ---------------------------------------------------------------------------------------------------------------- the optional words of the plugin


def test_the_optional_additions_are_cleaned_and_unknown_keys_are_ignored():
    said = scans.clean_state(
        {"state": "reading", "reason": "adapter_busy", "progress": {"done": 7, "total": 20}, "heartbeat": 10, "new_thing": [1]}
    )
    assert said == {"state": "reading", "reason": "adapter_busy", "progress": {"done": 7, "total": 20}, "beat": 10}
    assert scans.clean_state({"progress": {"done": 30, "total": 20}})["progress"] == {"done": 20, "total": 20}
    for wrong in (
        {"progress": {"done": "x", "total": 3}},
        {"progress": {"done": 1}},
        {"progress": 5},
        {"reason": "Not A Code!"},
        {"reason": 5},
        {"heartbeat": True},
        {"heartbeat": 0},
        {"heartbeat": 99999},
    ):
        assert not ({"progress", "reason", "beat"} & set(scans.clean_state(wrong))), wrong
    assert scans.clean_state({"interval_s": 120})["beat"] == 120


def test_the_api_announces_the_additions_and_accepts_them(api):
    token = setup(api)
    assert "scan-progress" in api.get("/api/v1", headers=hdr(token)).json()["features"]
    url = "/api/v1/vehicles/1/scan-state"
    ok = api.post(
        url, headers=hdr(token), json={"state": "reading", "reason": "adapter_busy", "progress": {"done": 1, "total": 2}, "heartbeat": 5}
    )
    assert ok.status_code == 200 and ok.json() == {"ok": True}
    assert api.post(url, headers=hdr(token), json={"state": "reading", "progress": "garbage", "future": {}}).status_code == 200
    assert api.post(url, headers=hdr(token), json=["x"]).status_code == 422  # (as before)
