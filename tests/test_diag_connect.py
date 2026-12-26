"""*Connect* opens the live connection and nothing else: it asks for no diagnosis, a car with the ignition off does not block it, and a plugin whose *Connect*
button is not on the page asks for no connection either."""

import json
import re
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

from tests.test_connectors import hdr
from tests.test_faultcodes import _install, _later, _put, _scan
from tests.test_web import slug

from carassistant import addons, connectors, db, diagsession, i18n, scanlog, scans, status, summary, worker

LIVE_BUTTONS = [
    {"id": "connect", "label": "Connect", "action": "/priv/live", "command": "connect"},
    {"id": "scan", "label": "Scan", "action": "/priv/scan", "command": "scan"},
    {"id": "clear", "label": "Clear", "action": "/priv/clear", "command": "clear_faults", "per_unit": True, "dangerous": True},
]


def _plug(client, monkeypatch, buttons=LIVE_BUTTONS):
    vid, pk, sent = _install(client, monkeypatch, buttons)
    diagsession._SESSIONS.pop(vid, None)
    return vid, pk, sent


def _press(client, vid, pk, button, **data):
    return client.post(f"/v/{slug(vid)}/plugins/{pk}/button/{button}", data=data)


def _asked(vid):
    with db.tx() as conn:
        rows = conn.execute("SELECT kind FROM scan_requests WHERE vehicle_id = ?", (vid,)).fetchall()
        return scans.asked(conn, vid), [r["kind"] for r in rows]


def _token(client, vid, pk) -> str:
    page = client.post("/integrations/api/tokens", data={"name": "plug", "vehicle_id": str(vid)}).text
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET token_id = (SELECT MAX(id) FROM api_tokens) WHERE id = ?", (pk,))
    return re.search(r"ca_[A-Za-z0-9_-]{20,}", page).group(0)


def test_connecting_asks_for_no_diagnosis_until_the_plugin_reads(client, monkeypatch):
    vid, pk, sent = _plug(client, monkeypatch)
    token = _token(client, vid, pk)
    _put(vid, _scan(5, "P0420"))
    assert _press(client, vid, pk, "connect").status_code == 303
    assert sent[-1][1]["command"] == "connect" and _asked(vid) == (None, [])

    def say(**more):
        body = {"session": sent[-1][1]["session"], **more}
        answer = client.post(f"/api/v1/vehicles/{vid}/diag-session", headers=hdr(token), content=json.dumps(body))
        assert answer.status_code == 200 and answer.json()["open"] is True

    say(state="connected", busy="")
    assert _asked(vid) == (None, [])  # connected and doing nothing: the last result stays what the tab shows
    say(busy="scan")  # a plugin that reads at once after connecting
    note, rows = _asked(vid)
    assert note["kind"] == "scan" and rows == ["full"]
    say(busy="scan")
    assert _asked(vid)[1] == ["full"]  # said again: still one request
    _put(vid, _scan(0, "P0171"))
    with db.tx() as conn:
        assert scans.stage(conn, vid)["phase"] == "done"


def test_a_car_with_the_ignition_off_can_still_be_connected(client, monkeypatch):
    vid, pk, sent = _plug(client, monkeypatch)
    with db.tx() as conn:
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'ignition', 'off', '2026-01-01T00:00:00+00:00')", (vid,))
    page = client.get(f"/v/{slug(vid)}/diagnosis").text  # (a car with a live connection has a page of its own for it)
    form = re.search(r'<form[^>]*button/connect"[^>]*>.*?</form>', page, re.S).group(0)
    assert "disabled" not in form
    _press(client, vid, pk, "connect")
    assert sent[-1][1]["command"] == "connect"
    _press(client, vid, pk, "scan")
    assert sent[-1][1]["command"] == "connect"  # reading still needs the ignition


def test_a_connect_button_that_is_not_on_the_page_asks_for_no_connection(client, monkeypatch):
    buttons = [{**LIVE_BUTTONS[0], "when": {"token": True}}, *LIVE_BUTTONS[1:]]  # (the plugin has no token: hidden)
    vid, pk, sent = _plug(client, monkeypatch, buttons)
    _put(vid, _scan(1, "P0420"))
    _press(client, vid, pk, "clear", unit="7E0", expect="1", confirmed="1")
    assert sent and sent[-1][1]["command"] == "clear_faults"


def test_the_quick_search_is_posted_to_the_address_that_answers(client, monkeypatch):
    buttons = [
        {"id": "full", "label": "Full", "action": "/priv/scan", "command": "scan", "mode": "full"},
        {"id": "quick", "label": "Quick", "action": "/priv/scan", "command": "scan", "mode": "quick"},
    ]
    vid, pk, _sent = _plug(client, monkeypatch, buttons)
    page = client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text
    assert f"/plugins/{pk}/button/quick" in page and f"/integrations/{pk}/button/" not in page


def test_a_read_after_connect_is_not_booked_on_a_request_that_was_given_up(client, monkeypatch):
    vid, _pk, _sent = _plug(client, monkeypatch)
    with db.tx() as conn:
        rid = scanlog.request(conn, vid, "full", "somebody", {}, True, "", _later(-3 * 24 * 60))
        scans.ask(conn, vid, "scan", _later(-3 * 24 * 60), rid)  # three days ago, never answered
        scans.begun(conn, vid)
    assert _asked(vid)[1] == ["full", "full"]
    with db.tx() as conn:
        assert scans.stage(conn, vid)["phase"] == "waiting"


def test_the_live_connection_fills_the_diagnosis_channels(client, monkeypatch):
    vid, pk, sent = _plug(client, monkeypatch)
    token = _token(client, vid, pk)
    assert _press(client, vid, pk, "connect").status_code == 303
    session = sent[-1][1]["session"]

    def say(**more):
        body = {"session": session, **more}
        return client.post(f"/api/v1/vehicles/{vid}/diag-session", headers=hdr(token), content=json.dumps(body)).json()

    def channels():
        with db.tx() as conn:
            data = connectors.snapshot(conn, vid)["data"]
        return {k.removeprefix("car.diag."): v for k, v in data.items() if k.startswith("car.diag.")}

    assert say(state="connected", adapter={"name": "ELM327 v2.3", "protocol": "CAN 500"})["open"] is True
    assert channels() == {"state": "connected", "adapter": "ELM327 v2.3", "protocol": "CAN 500"}  # (no error: nothing to show)
    say(state="failed", reason="no_car")
    assert channels() == {"state": "failed", "adapter": "ELM327 v2.3", "protocol": "CAN 500", "error": "no_car"}
    # closed here (or the plugin gone silent): the worker's pass says it
    assert _press(client, vid, pk, "connect").status_code == 303
    diagsession.close(vid)
    diagsession.store(vid)
    assert channels() == {"state": "closed", "adapter": "ELM327 v2.3", "protocol": "CAN 500"}
    with db.tx() as conn:  # the plugin goes: what it said about the plug goes with it
        addons.remove(conn, addons.get(conn, vid, pk))
    assert channels() == {}


def test_the_plug_is_no_report_of_the_car_and_nothing_stays_connected(client, monkeypatch):
    vid, pk, _sent = _plug(client, monkeypatch)
    old = {"odometer_km": ("10", "2026-01-01T00:00:00Z")}
    assert status.last_signal({**old, "car.diag.state": ("closed", "2026-12-01T00:00:00Z")}) == "2026-01-01T00:00:00Z"
    assert status.last_signal({"car.diag.state": ("closed", "2026-12-01T00:00:00Z")}) is None

    def state():
        with db.tx() as conn:
            return connectors.snapshot(conn, vid)["data"].get("car.diag.state")

    with db.tx() as conn:
        connectors.ingest(conn, vid, {"car.diag.state": "connected"}, "test")
    worker.run_once({"publish": 1e12, "notify": 1e12}, 0.0)  # the first pass after a start
    assert state() == "closed"

    # a write that fails is tried again
    sid = diagsession.open_session(vid, addons_of(vid, pk))
    real = connectors.ingest
    monkeypatch.setattr(connectors, "ingest", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("locked")))
    diagsession.store(vid)
    assert state() == "closed"
    monkeypatch.setattr(connectors, "ingest", real)
    diagsession.store(vid)
    assert state() == "connecting" and sid


def addons_of(vid, pk) -> str:
    with db.tx() as conn:
        return conn.execute("SELECT addon_id FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()["addon_id"]


def test_a_report_kept_while_offline_is_no_answer_and_one_during_the_press_is(client, monkeypatch):
    vid, pk, _sent = _plug(client, monkeypatch)
    token = _token(client, vid, pk)

    def post(ts, **more):
        body = {"ts": ts, "units": [{"id": "01", "codes": []}], **more}
        return client.post(f"/api/v1/vehicles/{vid}/scan", headers=hdr(token), content=json.dumps(body))

    assert post("2026-05-10T10:00:00Z", odometer_km=52340).status_code == 200
    with db.tx() as conn:
        assert summary.current_odometer(conn, vid) == 52340  # ``odometer_km`` works as in …/data
        scans.ask(conn, vid)
    assert post("2026-05-09T10:00:00Z").json()["result"] == "stored"  # read before the newest one there was
    with db.tx() as conn:
        assert scans.stage(conn, vid)["phase"] == "waiting" and scans.unanswered(conn, vid) is not None
    with db.tx() as conn:
        before = scans.mark(conn, vid)
    assert post("2026-05-11T10:00:00Z").json()["result"] == "stored"  # the report arrives while the press is still answered
    with db.tx() as conn:
        scans.ask(conn, vid, before=before)
        assert scans.stage(conn, vid)["phase"] == "done"


def test_the_reason_shows_while_it_waits_and_only_the_full_search_is_sent_again():
    t = i18n.translator("en")
    waiting = {"phase": "waiting", "stage": "taken_up", "reason": "ignition_off", "elapsed": 20, "quiet": False}
    assert scanlog.reason_text("ignition_off", t) in scans.stage_words(waiting, None, t, "now")["sub"]
    quiet = {"phase": "waiting", "stage": "sent", "reason": "", "elapsed": 90, "quiet": True}
    assert scans.stage_words(quiet, None, t, "now")["again"] is True
    assert scans.stage_words(quiet, None, t, "now", kind="quick")["again"] is False


def _connect_form(client, vid) -> tuple[str, str]:
    """``(the whole page, the form of the button Connect)``."""
    page = client.get(f"/v/{slug(vid)}/diagnosis").text
    return page, re.search(r'<form[^>]*button/connect"[^>]*>.*?</form>', page, re.S).group(0)


def _ready(client, vid, token, body):
    return client.post(f"/api/v1/vehicles/{vid}/diag-ready", headers=hdr(token), content=json.dumps(body))


OFF, NOTHING_THERE = "The ignition is off – please switch it on.", "No OBD device connected – reading is not possible."


def test_connect_is_grey_and_says_why_while_the_plugin_says_it_cannot(client, monkeypatch):
    vid, pk, sent = _plug(client, monkeypatch)
    diagsession._READY.clear()
    token = _token(client, vid, pk)
    page, form = _connect_form(client, vid)  # a plugin that never says anything: as before
    assert "disabled" not in form and 'class="primary"' in form and 'class="dg-hint dg-need"' not in page
    mark = client.get(f"/v/{slug(vid)}/security/diag").json()["v"]
    assert _ready(client, vid, token, {"reachable": False, "ignition": "off"}).json() == {"ok": True}
    assert client.get(f"/v/{slug(vid)}/security/diag").json()["v"] != mark  # the open page is drawn again
    page, form = _connect_form(client, vid)
    assert "disabled" in form and 'class="primary"' not in form
    assert page.count('class="dg-hint dg-need"') == 2 and page.index(OFF) < page.index(NOTHING_THERE)  # one line each
    assert (
        "Not ready yet" in page and "Ready to connect" not in page and "Plug in the plug" not in page
    )  # the tile does not say the opposite
    assert _press(client, vid, pk, "connect", inline="1").json() == {"ok": False, "message": OFF, "level": "error"}
    assert not sent and diagsession.get(vid) is None
    client.post("/settings/language", data={"language": "de"})
    page = _connect_form(client, vid)[0]
    assert "Zündung ist aus – bitte einschalten." in page and "Kein OBD-Gerät verbunden – Auslesen nicht möglich." in page
    client.post("/settings/language", data={"language": "en"})
    _ready(client, vid, token, {"reachable": False, "ignition": "on"})
    page, form = _connect_form(client, vid)
    assert "disabled" in form and NOTHING_THERE in page and OFF not in page
    for fine in ({"reachable": True, "ignition": "on"}, {}, {"ignition": "unknown"}):
        _ready(client, vid, token, fine)  # each word replaces the one before
        page, form = _connect_form(client, vid)
        assert "disabled" not in form and 'class="dg-hint dg-need"' not in page, fine
        assert "Ready to connect" in page and "Not ready yet" not in page, fine
    _press(client, vid, pk, "connect")
    assert sent[-1][1]["command"] == "connect"


def test_a_word_about_connecting_that_is_old_or_not_the_plugins_blocks_nothing(client, monkeypatch):
    vid, pk, _sent = _plug(client, monkeypatch)
    diagsession._READY.clear()
    token = _token(client, vid, pk)
    stale = (datetime.now(UTC) - timedelta(minutes=10)).isoformat(timespec="seconds")
    assert _ready(client, vid, token, {"reachable": False, "ts": stale, "ttl_s": 60}).status_code == 200
    assert "disabled" not in _connect_form(client, vid)[1]
    at = [diagsession.time.monotonic()]
    monkeypatch.setattr(diagsession, "time", SimpleNamespace(monotonic=lambda: at[0]))
    _ready(client, vid, token, {"reachable": False})
    assert "disabled" in _connect_form(client, vid)[1]
    mark = diagsession.revision(vid)
    at[0] += diagsession.READY_S + 1
    assert "disabled" not in _connect_form(client, vid)[1] and diagsession.revision(vid) != mark  # it ran out: the page is drawn again
    _ready(client, vid, token, {"reachable": False, "ttl_s": 1_000_000})
    at[0] += diagsession.READY_MAX_S + 1
    assert "disabled" not in _connect_form(client, vid)[1]  # nothing holds longer than that
    other = client.post("/integrations/api/tokens", data={"name": "other", "vehicle_id": str(vid)}).text
    other = re.search(r"ca_[A-Za-z0-9_-]{20,}", other).group(0)  # a token that belongs to no plugin
    assert _ready(client, vid, other, {"reachable": False}).status_code == 200
    assert "disabled" not in _connect_form(client, vid)[1]
    for bad in ([1], {"reachable": "no"}, {"ignition": "maybe"}, {"ttl_s": -1}, {"ttl_s": True}, {"ts": "yesterday"}, {"ts": 5}):
        assert _ready(client, vid, token, bad).status_code == 422, bad


def test_the_ignition_line_only_stands_while_the_word_of_the_car_is_fresh(client, monkeypatch):
    vid, pk, _sent = _plug(client, monkeypatch)
    diagsession._READY.clear()
    token = _token(client, vid, pk)
    hint, said = 'class="dg-hint dg-need"', "The ignition is off – please switch it on."  # the same red line as the plugin's word

    def car_says(minutes_ago):
        at = (datetime.now(UTC) - timedelta(minutes=minutes_ago)).isoformat(timespec="seconds")
        with db.tx() as conn:
            conn.execute("INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES(?, 'ignition', 'off', ?)", (vid, at))
        return _connect_form(client, vid)[0]

    assert said in car_says(1)
    old = car_says(6)
    assert said not in old and hint not in old
    _ready(client, vid, token, {"ignition": "on"})  # the plugin knows better: the old hint is not shown beside it
    assert said not in car_says(1)
