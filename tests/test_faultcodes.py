"""Fault codes in words: the catalog that ships with the app (faultcodes.py), what the Security page makes of it, the message for a NEW code and the command that
clears the fault memory of one control unit (``clear_faults``)."""

import importlib.util
import json
import re
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from tests.test_addons import MANIFEST
from tests.test_commands import SERVICE
from tests.test_connectors import hdr, setup
from tests.test_notify_energy import _Post
from tests.test_user_notify import _admin
from tests.test_web import create_vehicle, slug

from carassistant import addons, addons_web, db, faultcodes, ha, notify, pluginsvc, scans, status, vehiclebackup

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("build_faultcodes_tool", ROOT / "tools" / "build_faultcodes.py")
build_tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_tool)


def _ts(hours_ago: float = 0.0) -> str:
    return (datetime.now(UTC) - timedelta(hours=hours_ago, minutes=1)).isoformat(timespec="seconds")


def _scan(hours_ago: float, *codes, unit="7E0", name="Engine", extra=()) -> dict:
    """A scan with one unit that has the codes (a code is a text or an object) - and more units when given."""
    return {"ts": _ts(hours_ago), "units": [{"id": unit, "name": name, "codes": list(codes)}, *extra]}


# ------------------------------------------------------------------------------------------------------------------------- the catalog


def test_the_catalog_knows_the_generic_codes_in_both_languages():
    en, de = faultcodes.lookup("P0420-11", "en"), faultcodes.lookup("P0420", "de")
    assert (
        en["code"] == "P0420" and en["title"].startswith("Catalyst") and de["title"].startswith("Katalysator")
    )  # found by the first five characters
    assert en["description"] and en["causes"] and en["symptoms"] and {"mil", "emissions_relevant"} <= set(en["flags"])
    assert en["causes"][0]["likelihood"] in ("high", "medium", "low") and en["repair"]["difficulty"]
    assert faultcodes.lookup("P0420", "pl")["title"] == en["title"]  # a language the data does not have falls back to English
    assert (
        faultcodes.lookup("p042011", "de-AT")["title"] == de["title"]
    )  # the shape of a code is read leniently, a regional language is its language
    assert faultcodes.title("U0100", "de") and faultcodes.title("C0035", "en") and faultcodes.title("B0001", "en")


def test_what_is_no_generic_code_is_not_guessed():
    for code in ("P1A2B", "P1A2B-00", "B1A2B-00", "01234", "not a code", "", "P042"):
        assert faultcodes.lookup(code) is None and faultcodes.title(code) == "", code
    assert faultcodes.base("P0420-11") == faultcodes.base("p0420") == "P0420" and faultcodes.base("0420") is None


def test_the_catalog_says_where_it_comes_from():
    info = faultcodes.info()
    assert faultcodes.available() and info["license"] == "CC0-1.0" and "obdex" in info["source"].lower()
    assert int(info["codes"]) >= 9500 and len(info["source_sha256"]) == 64 and "obdex" in info["attribution"]
    assert "OBDex" in (ROOT / "NOTICE.md").read_text(encoding="utf-8")  # and the notice of the third-party data names it


def _item(n: int) -> dict:
    return {
        "code": f"P{n:04X}",
        "title": {"en": f"Title {n}", "de": f"Titel {n}" if n % 2 else ""},
        "description": {"en": f"Description {n}", "de": f"Beschreibung {n}"},
        "common_causes": [{"id": "a", "likelihood": "high", "label": {"en": "Cause A", "de": "Ursache A"}}],
        "symptoms": [{"en": "Symptom", "de": "Symptom de"}],
        "flags": {"mil": n % 3 == 0, "emissions_relevant": False, "drive_cycle_required": False, "limp_mode_possible": True},
        "repair": {"difficulty": "easy", "diy_possible": True, "estimated_cost_eur": [1, 2], "estimated_hours": [0.5, 2]},
    }


def test_the_build_tool_packs_blocks_that_the_catalog_reads_back(tmp_path, monkeypatch):
    items = [_item(n) for n in range(100, 175)]  # three blocks (32 codes each)
    out = tmp_path / "mini.db"
    n = build_tool.build(
        items[::-1], out, {"license": "CC0-1.0", "generated_at": "2026-11-07"}, "f" * 64
    )  # the order of the source does not matter
    assert n == 75
    monkeypatch.setattr(faultcodes, "DB", out)
    monkeypatch.setattr(faultcodes, "_conn", None)
    faultcodes._block.cache_clear()
    try:
        first, last = faultcodes.lookup("P0064", "en"), faultcodes.lookup("P00AE", "de")
        assert first["title"] == "Title 100" and last["title"] == "Title 174" and last["flags"] == ["mil", "limp_mode_possible"]
        assert faultcodes.lookup("P0065", "de")["title"] == "Titel 101"  # (the made-up data has a German title for the odd ones only)
        assert faultcodes.lookup("P0066", "de")["title"] == "Title 102"  # no German title in the data: English
        assert faultcodes.lookup("P0063") is None and faultcodes.lookup("P00AF") is None  # outside what the data has
        assert faultcodes.lookup("P0064", "de")["repair"] == {"difficulty": "easy", "diy": True, "hours": [0.5, 2]}
        assert faultcodes.info()["source_sha256"] == "f" * 64
    finally:
        monkeypatch.undo()
        faultcodes._block.cache_clear()
    assert faultcodes.lookup("P0420") is not None  # the real file again


def test_a_build_without_the_data_file_still_works(monkeypatch, tmp_path):
    monkeypatch.setattr(faultcodes, "DB", tmp_path / "nothing.db")
    monkeypatch.setattr(faultcodes, "_conn", None)
    faultcodes._block.cache_clear()
    try:
        assert faultcodes.lookup("P0420") is None and not faultcodes.available() and faultcodes.info() == {}
        assert scans.headline("P0420", "", "en") == ("P0420", "", None)  # the code, as before the catalog
    finally:
        monkeypatch.undo()
        faultcodes._block.cache_clear()


# ------------------------------------------------------------------------------------------------------------------- the Security page


@pytest.fixture()
def api(env):
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)


def test_the_headline_of_a_code_puts_the_catalog_first_and_what_the_plugin_said_second():
    en = faultcodes.title("P0171", "en")
    assert scans.headline("P0420-11", "", "en")[0] == faultcodes.title("P0420", "en")  # nothing from the plugin: the title
    text, detail, known = scans.headline("P0420-11", "Short circuit to ground", "en")
    assert (
        text == faultcodes.title("P0420", "en") and detail == "Short circuit to ground" and known["code"] == "P0420"
    )  # the fault type is the addition
    said = f"{en} - short to ground"
    assert scans.headline("P0171", said, "de") == (
        said,
        "",
        faultcodes.lookup("P0171", "de"),
    )  # a plugin that says the title already (in any language) keeps its words
    german = f"{faultcodes.title('P0171', 'de')} - Kurzschluss"
    assert scans.headline("P0171", german, "en")[:2] == (german, "")
    assert scans.headline("P0420", "p0420", "en")[0] == faultcodes.title("P0420", "en")  # a "text" that is only the code says nothing
    assert scans.headline("P0171", faultcodes.title("P0171", "en"), "de")[:2] == (
        faultcodes.title("P0171", "de"),
        "",
    )  # exactly the title in another language: the page's own
    assert scans.headline("P1A2B", "Manufacturer fault", "en") == (
        "Manufacturer fault",
        "",
        None,
    )  # no entry: what the plugin says, else the code
    assert scans.headline("P1A2B", "", "en") == ("P1A2B", "", None)


def test_the_security_page_explains_a_code_in_the_language_of_the_page(api):
    token = setup(api)
    body = _scan(
        2,
        {"code": "P0420-11", "text": "Short circuit to ground", "status": "permanent"},
        "P1A2B",
        extra=[{"id": "710", "name": "Gateway", "codes": []}],
    )
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=body).status_code == 200
    page = api.get(f"/v/{slug(1)}/security", follow_redirects=True).text
    assert faultcodes.title("P0420", "en") in page and "Short circuit to ground" in page and "P1A2B" in page
    assert (
        page.count("No description for this code") == 1
    )  # (P1A2B: no entry in the catalog and no words from the plugin - it says so, it does not say its code twice)
    assert (
        page.count('class="rec-more fc-more dg-expl"') == 1
    )  # the details (description, causes, symptoms ...) only where the catalog knows the code
    assert "Possible causes" in page and "Symptoms" in page and "Can light the engine warning lamp" in page
    assert "not a repair manual" not in page  # no hint text over the codes (less is more, the owner): the manual says it
    assert re.search(r"Detail</dt>\s*<dd>Short circuit to ground", page)  # what the plugin added is a fact of the card
    api.post("/settings/language", data={"language": "de"})
    de = api.get(f"/v/{slug(1)}/security", follow_redirects=True).text
    assert faultcodes.title("P0420", "de") in de and "Mögliche Ursachen" in de and "Zusatz" in de and "Short circuit to ground" in de
    assert faultcodes.title("P0420", "en") not in de
    api.post("/settings/language", data={"language": "pl"})
    pl = api.get(f"/v/{slug(1)}/security", follow_redirects=True).text
    assert (
        faultcodes.title("P0420", "en") in pl and "Możliwe przyczyny" in pl
    )  # the data has no Polish: its English, with the words of the page in Polish


def test_one_code_and_one_time_are_said_in_the_singular_in_every_language(api):
    token = setup(api)
    for body in (_scan(2, {"code": "P0300", "count": 1}, {"code": "P0301", "count": 4}), _scan(1, {"code": "P0300"})):
        assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=body).status_code == 200
    for lang, once, many in (
        ("en", "once", "4 times"),
        ("de", "einmal", "4-mal"),
        ("pl", "raz", "4 razy"),
    ):
        api.post("/settings/language", data={"language": lang})
        older = api.get(
            f"/v/{slug(1)}/security?tab=diagnosis&scan=1", follow_redirects=True
        ).text  # the first scan: the frequency of its codes
        assert re.search(rf"<dd>{once}</dd>", older) and re.search(rf"<dd>{many}</dd>", older), lang  # (never '1 times')
        page = api.get(f"/v/{slug(1)}/security?tab=diagnosis", follow_redirects=True).text  # the result: one code in the newest scan
        assert not re.search(r">1 (codes|Codes|kody|kodów)<", page) and "1 fault codes" not in page, lang


def test_the_hint_is_only_there_when_a_code_was_explained(api):
    token = setup(api)
    assert (
        api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(1, "P1A2B")).status_code == 200
    )  # a code of a manufacturer: nothing explained
    assert "not a repair manual" not in api.get(f"/v/{slug(1)}/security", follow_redirects=True).text


def test_a_warning_that_is_only_a_code_gets_the_title_but_a_text_stays(env):  # (env: not the language a test before has left)
    t = lambda key, **kw: key  # noqa: E731
    live = {"warnings": (json.dumps({"p0420": "P0420", "washer_fluid": "Washer fluid low", "p0171": "Lean mixture on the left"}), None)}
    got = {m["code"]: m["text"] for m in status.car_messages(live, t) if m["kind"] == "warning"}
    assert (
        got["p0420"] == faultcodes.title("P0420", "en")
        and got["washer_fluid"] == "Washer fluid low"
        and got["p0171"] == "Lean mixture on the left"
    )


# --------------------------------------------------------------------------------------------------------------------- a NEW fault code


def _put(vid: int, body: dict) -> dict:
    with db.tx() as conn:
        return scans.ingest(conn, vid, body, "test")


def test_only_a_code_that_was_not_in_the_scan_before_is_new(env, client):
    vid = create_vehicle(client)
    assert _put(vid, _scan(30, "P0420-11"))["result"] == "stored"
    with db.tx() as conn:
        assert scans.fresh(conn, vid) == []  # a first scan has nothing to be compared with
    _put(vid, _scan(20, "P0420-11"))
    with db.tx() as conn:
        assert scans.fresh(conn, vid) == []  # still there: not new
    _put(vid, _scan(10, "P0420-11", {"code": "P0171", "text": "Short circuit to ground"}))
    with db.tx() as conn:
        news = scans.fresh(conn, vid, "en")
    assert [(n["unit"], n["code"], n["text"]) for n in news] == [
        ("Engine", "P0171", f"{faultcodes.title('P0171', 'en')} (Short circuit to ground)")
    ]
    _put(vid, _scan(5, "P0171"))  # P0420 went ...
    _put(vid, _scan(1, "P0171", "P0420-11"))  # ... and came back: new again
    with db.tx() as conn:
        assert [n["code"] for n in scans.fresh(conn, vid)] == ["P0420-11"]
        assert scans.fresh(conn, vid, "de")[0]["text"] == faultcodes.title("P0420", "de")
    _put(
        vid, _scan(0.5, "P0171", "P0420-11", extra=[{"id": "7E1", "name": "Gearbox", "codes": ["U0100"]}])
    )  # a unit that is NEW, with a code, is news as well
    with db.tx() as conn:
        assert [(n["unit"], n["code"]) for n in scans.fresh(conn, vid)] == [("Gearbox", "U0100")]


def test_a_scan_that_is_old_is_no_news(env, client):
    vid = create_vehicle(client)
    _put(vid, _scan(100, "P0420"))
    _put(vid, _scan(60, "P0420", "P0171"))
    with db.tx() as conn:
        assert scans.fresh(conn, vid) == []  # two and a half days old: the person who switches the message on now is not told about it
        assert [n["code"] for n in scans.fresh(conn, vid, now=datetime.now(UTC) - timedelta(days=2))] == ["P0171"]


def _arrange(client, monkeypatch, *, events=("car_message",)):
    uid = _admin(client)
    vid = create_vehicle(client, "Fuel Car")
    sent = []
    monkeypatch.setattr(ha, "network_port", lambda: (True, None))
    monkeypatch.setattr(notify.ha, "call_service", lambda d, s, data: sent.append(data["message"]) or (True, ""))
    with db.tx() as conn:
        notify.save_service(conn, uid, "mobile_app_x")
        notify.save_matrix(conn, uid, _Post({f"ev_{vid}": list(events)}))
    return vid, sent


def _check() -> int:
    with db.tx() as conn:
        return notify.check_users(conn, only={"trip_end", "refuel", "car_message"})


def test_a_new_fault_code_is_told_once_with_the_unit_and_the_words_of_the_catalog(env, client, monkeypatch):
    vid, sent = _arrange(client, monkeypatch)
    _put(vid, _scan(3, "P0171"))
    assert _check() == 0 and sent == []  # the first scan is the baseline
    _put(vid, _scan(1, "P0171", {"code": "P0420-11", "text": "Short circuit to ground"}))
    assert _check() == 1
    assert sent == [f"New fault: Engine P0420-11 - {faultcodes.title('P0420', 'en')} (Short circuit to ground)"]
    assert _check() == 0 and len(sent) == 1  # the next check: nothing again
    _put(vid, _scan(0.5, "P0171", "P0420-11"))  # the same codes in the next scan: nothing
    assert _check() == 0 and len(sent) == 1
    _put(vid, _scan(0.2, "P0171", "P0420-11", "U0100"))  # one more code: exactly one more line
    assert _check() == 1 and sent[-1] == f"New fault: Engine U0100 - {faultcodes.title('U0100', 'en')}" and len(sent) == 2


def test_a_code_without_words_is_told_with_its_code_and_many_new_codes_are_counted(env, client, monkeypatch):
    vid, sent = _arrange(client, monkeypatch)
    _put(vid, _scan(3, "P0171"))
    many = [f"P{n:04X}" for n in range(0x300, 0x309)]  # nine codes at once
    _put(vid, _scan(1, "P0171", "P1A2B", *many))
    assert _check() == 1
    lines = sent[0].split("\n")
    assert (
        lines[0] == "New fault: Engine P1A2B" and len(lines) == notify.MAX_FAULT_LINES + 1
    )  # a code nobody can explain: unit and code, nothing guessed
    assert lines[-1] == f"More new fault codes: {10 - notify.MAX_FAULT_LINES}."  # the rest in one line, and never told again
    assert _check() == 0


def test_the_message_is_offered_when_the_car_has_scans_and_goes_out_in_the_language_of_the_app(env, client, monkeypatch):
    vid, sent = _arrange(client, monkeypatch, events=())
    with db.tx() as conn:
        car = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
        assert "car_message" not in notify.offered_events(conn, car)  # a car that never reported anything is not offered it
    _put(vid, _scan(3, "P0171"))
    with db.tx() as conn:
        assert "car_message" in notify.offered_events(conn, car)  # a scan is a report of the car
        uid = conn.execute("SELECT id FROM users").fetchone()["id"]
        notify.save_matrix(conn, uid, _Post({f"ev_{vid}": ["car_message"]}))
    client.post("/settings/language", data={"language": "de"})
    _put(vid, _scan(1, "P0171", "P0420-11"))
    assert _check() == 1 and sent == [
        f"Neuer Fehler: Motorsteuergerät P0420-11 - {faultcodes.title('P0420', 'de')}"
    ]  # (a standard unit name is said in the language of the message: Engine -> Motorsteuergerät)


# ------------------------------------------------------------------------------------------------------------- clearing the fault memory

CLEAR_BUTTONS = [
    {"id": "clear_faults", "label": "Clear faults", "action": "/priv/clear_faults", "command": "clear_faults"},
    {"id": "lock", "label": "Lock", "action": "/priv/lock", "command": "lock"},
]


def test_the_command_needs_a_unit_so_it_has_no_place_on_a_tile_and_takes_none():
    assert addons.COMMANDS["clear_faults"][0] is True and "clear_faults" in addons.PER_UNIT  # asked first, always
    four = [{"id": f"b{i}", "label": f"B{i}", "action": "/priv/x"} for i in range(addons.MAX_BUTTONS)]
    got = addons.clean_buttons([*four, *CLEAR_BUTTONS[:1]], [], SERVICE)
    assert [b["id"] for b in got][-1] == "clear_faults" and len(got) == addons.MAX_BUTTONS + 1  # the three of the tile are all there


SCAN_BUTTONS = [{"id": "scan", "label": "Scan", "action": "/priv/scan", "command": "scan"}, *CLEAR_BUTTONS[:1]]


@pytest.fixture()
def scanner(client, monkeypatch):
    """A plugin of the car that has the button *scan* (and the one for clearing): the Diagnosis tab offers its big start button."""
    return _install(client, monkeypatch, SCAN_BUTTONS)


@pytest.fixture()
def plugin(client, monkeypatch):
    return _install(client, monkeypatch, CLEAR_BUTTONS)


def _install(client, monkeypatch, buttons):
    monkeypatch.setattr(pluginsvc, "approved", lambda addon: True)
    monkeypatch.setattr(pluginsvc, "ready", lambda pk: True)
    addons_web._command_times.clear()
    sent = []
    monkeypatch.setattr(
        pluginsvc, "call", lambda pk, path, payload, vehicle, user="ha", timeout=10.0: sent.append((path, payload)) or (True, "")
    )
    vid = create_vehicle(client)
    manifest = {**MANIFEST, "id": "clear-demo", "service": SERVICE, "buttons": buttons}
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, "0" * 64)
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
    return vid, pk, sent


def _log(vid):
    with db.tx() as conn:
        return [
            (r["level"], r["message"])
            for r in conn.execute("SELECT level, message FROM vehicle_logs WHERE vehicle_id = ? ORDER BY id", (vid,))
        ]


def test_the_security_page_offers_the_clearing_for_each_unit_with_codes_of_the_newest_scan(client, plugin):
    vid, pk, _sent = plugin
    _put(vid, _scan(30, "P0171"))
    _put(
        vid,
        _scan(
            1,
            "P0420-11",
            "P0171",
            extra=[{"id": "710", "name": "Gateway", "codes": []}, {"id": "713", "name": "Unit 713", "codes": ["U0100"]}],
        ),
    )
    page = client.get(f"/v/{slug(vid)}/security").text
    action = f'action="/v/{slug(vid)}/plugins/{pk}/button/clear_faults"'
    assert (
        page.count(action) == 2
        and 'name="unit" value="7E0"' in page
        and 'name="expect" value="2"' in page
        and 'name="unit" value="713"' in page
    )
    assert 'name="unit" value="710"' not in page  # a unit that is clean has nothing to clear
    older = client.get(f"/v/{slug(vid)}/security?scan=1").text
    assert action not in older  # an old scan is no reason to clear what is in the car now
    assert "clear_faults" not in client.get(f"/v/{slug(vid)}/plugins").text  # the tile of the plugin does not carry it (it needs the unit)


def test_without_a_plugin_that_can_clear_nothing_is_offered(client):
    vid = create_vehicle(client)
    _put(vid, _scan(1, "P0171"))
    assert "clear_faults" not in client.get(f"/v/{slug(vid)}/security").text


def test_clearing_is_asked_first_names_the_unit_and_is_sent_with_the_unit_and_the_number(client, scanner):
    vid, pk, sent = scanner  # (a plugin that can scan too: it is the one that can begin a diagnosis, the tab waits for its answer)
    _put(vid, _scan(1, "P0420-11", "P0171"))
    url = f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults"
    ask = client.post(url, data={"unit": "7E0", "expect": "2"})  # without the answer yes: a page with the question
    assert ask.status_code == 200 and sent == [] and _log(vid) == []
    assert 'name="confirmed" value="1"' in ask.text and 'name="unit" value="7E0"' in ask.text and 'name="expect" value="2"' in ask.text
    assert (
        "Engine" in ask.text and "P0420-11" in ask.text and faultcodes.title("P0171", "en") in ask.text and "cannot be undone" in ask.text
    )
    assert client.get(url).status_code == 404  # a command with a unit has no page without one
    done = client.post(url, data={"unit": "7E0", "expect": "2", "confirmed": "1"})
    assert done.status_code == 303 and done.headers["location"].endswith(
        "/security?tab=diagnosis#unit-7E0"
    )  # sent: no page in between, the tab goes on - to exactly that control unit
    assert sent == [
        (
            "/priv/clear_faults",
            {"vehicle": vid, "button": "clear_faults", "language": "en", "command": "clear_faults", "unit": "7E0", "expect": 2},
        )
    ]
    level, message = _log(vid)[-1]
    assert (
        level == "warn" and message.startswith("command clear_faults (7E0) by ") and message.endswith(": sent")
    )  # who, what and where: in the log of the plugin
    tab = client.get(done.headers["location"]).text
    assert (
        "Clear command sent" in tab and "Run diagnosis again" not in tab
    )  # the tab waits for a scan that comes after the clearing (scans.phase)
    with db.tx() as conn:
        assert scans.phase(conn, vid) == "cleared" and scans.asked(conn, vid)["kind"] == "clear"


def test_the_warning_window_gets_its_question_as_a_fragment_and_nothing_is_sent_from_there(client, scanner):
    vid, pk, sent = scanner
    _put(vid, _scan(1, "P0420-11", "P0171", extra=[{"id": "710", "name": "Gateway", "codes": []}]))
    url = f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults"
    ask = client.get(url, params={"unit": "7E0", "expect": "2", "fragment": "1"})
    assert (
        ask.status_code == 200 and ask.headers["cache-control"] == "no-store"
    )  # (what a unit says is only true for the moment: never kept)
    assert "<html" not in ask.text and 'class="cmd-q"' in ask.text  # only the question: the window of the tab builds itself around it
    assert (
        'data-ok="Yes, clear it"' in ask.text and 'data-wait="3"' in ask.text and 'data-cancel-label="Cancel"' in ask.text
    )  # its two buttons, the yes after a wait
    assert "Engine" in ask.text and "P0420-11" in ask.text and faultcodes.title("P0171", "en") in ask.text and "2 codes" in ask.text
    assert ask.text.count("<li>") == 5 and "cannot be undone" in ask.text  # the warning to stand, and what happens in four lines
    assert "Only clear while the car is standing." in ask.text
    assert sent == [] and _log(vid) == []  # a question sends nothing
    for params, words in (
        ({"unit": "7E0", "expect": "1"}, "number of fault codes changed"),  # the unit has other codes than the page showed
        ({"unit": "710", "expect": "0"}, "no fault codes for this control unit"),  # a clean unit: nothing to clear
        ({"unit": "7E9", "expect": "2"}, "no fault codes for this control unit"),
        ({"unit": "../x", "expect": "2"}, "not valid"),
    ):
        said = client.get(url, params={**params, "fragment": "1"})
        assert said.status_code == 200 and words in said.text and "data-ok" not in said.text and "cmd-list" not in said.text, (
            params
        )  # it says why, there is no yes
    de = client.post("/settings/language", data={"language": "de"}) and client.get(
        url, params={"unit": "7E0", "expect": "2", "fragment": "1"}
    )
    assert 'data-ok="Ja, wirklich löschen"' in de.text and "Fehlerspeicher löschen?" in de.text and "Motorsteuergerät" in de.text
    assert (
        client.get(f"/v/{slug(vid)}/plugins/{pk}/button/scan", params={"fragment": "1"}).status_code == 404
    )  # only a command that asks has such a question
    assert (
        client.get(f"/v/{slug(vid)}/plugins/{pk}/button/nothing", params={"fragment": "1", "unit": "7E0", "expect": "2"}).status_code == 404
    )
    assert sent == [] and _log(vid) == []


def test_what_a_plugin_writes_into_the_question_arrives_as_text_never_as_markup(client, scanner):
    """The window of the tab puts the question into the page with ``innerHTML`` (app.js): the name of the unit and the words of its codes come from a plugin,
    so the fragment - and the page of the server for people without scripting - must carry them escaped, whatever they hold."""
    vid, pk, sent = scanner
    evil = '<img src=x onerror="alert(1)">'
    _put(vid, _scan(1, {"code": "P1A2B-00", "text": evil}, "P0420-11", name=f'<b id="pwn">{evil}</b>'))
    url = f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults"
    answers = {
        "fragment": client.get(url, params={"unit": "7E0", "expect": "2", "fragment": "1"}),
        "page": client.post(url, data={"unit": "7E0", "expect": "2"}),  # (a form without scripting: the server asks on a page of its own)
    }
    for how, said in answers.items():
        assert said.status_code == 200 and "cmd-q" in said.text, how
        assert "&lt;b id=&#34;pwn&#34;&gt;" in said.text, how  # the markup shows as the letters it is made of
        assert '<b id="pwn">' not in said.text and "<img src=x" not in said.text, how  # (not a tag of theirs in the page)
    assert sent == []  # (a question only)


def test_a_person_who_may_not_manage_gets_no_question(client, scanner, monkeypatch):
    vid, pk, sent = scanner
    _put(vid, _scan(1, "P0420-11"))
    monkeypatch.setattr(addons_web, "_may_manage", lambda request: False)
    url = f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults"
    got = client.get(url, params={"unit": "7E0", "expect": "1", "fragment": "1"})
    assert got.status_code in (303, 403) and "cmd-q" not in got.text and sent == []


@pytest.mark.parametrize(
    ("data", "words"),
    [
        ({"unit": "7E0", "expect": "1"}, "number of fault codes changed"),  # the person saw another number than the newest scan has
        ({"unit": "7E9", "expect": "2"}, "no fault codes for this control unit"),  # a unit the newest scan does not have
        ({"unit": "710", "expect": "0"}, "no fault codes for this control unit"),  # a clean unit: nothing to clear
        ({"unit": "../x", "expect": "2"}, "not valid"),
        ({"unit": "7E0", "expect": "many"}, "not valid"),
        ({"expect": "2"}, "not valid"),
    ],
)
def test_nothing_is_sent_for_a_unit_the_person_did_not_see(client, plugin, data, words):
    vid, pk, sent = plugin
    _put(vid, _scan(1, "P0420-11", "P0171", extra=[{"id": "710", "name": "Gateway", "codes": []}]))
    done = client.post(f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults", data={**data, "confirmed": "1"})
    assert done.status_code == 200 and words in done.text and sent == [] and _log(vid) == []


def test_the_app_warns_to_stand_but_never_refuses_a_clearing_for_a_car_that_may_be_moving(client, plugin):
    """A drive stays "running" for minutes after the car stopped, and clearing was refused while the car stood: the app says it in the question only."""
    vid, pk, sent = plugin
    _put(vid, _scan(1, "P0420-11"))
    with db.tx() as conn:
        for key, value in (("ignition", "on"), ("speed_kmh", "80")):
            conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,datetime('now') || '+00:00')", (vid, key, value))
    done = client.post(
        f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults", data={"unit": "7E0", "expect": "1", "confirmed": "1"}, follow_redirects=False
    )
    assert done.status_code == 303 and len(sent) == 1
    assert _log(vid)[-1][1].endswith(": sent")


def test_clearing_is_refused_while_the_ignition_is_off_and_a_storm_is_stopped(client, plugin):
    vid, pk, sent = plugin
    _put(vid, _scan(1, "P0420-11"))
    url = f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults"
    form = {"unit": "7E0", "expect": "1", "confirmed": "1"}
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)", (vid, "ignition", "off", "2026-12-06T10:00:00+00:00")
        )
    off = client.post(url, data=form)
    assert (
        off.status_code == 200 and sent == [] and "ignition is off" in off.text and "clear the fault memory" in off.text
    )  # nothing goes to the car
    with db.tx() as conn:
        conn.execute("UPDATE live SET value = 'on' WHERE vehicle_id = ? AND key = 'ignition'", (vid,))
    for _ in range(addons_web.COMMAND_LIMIT + 2):
        client.post(url, data=form)
    assert (
        len(sent) == addons_web.COMMAND_LIMIT - 1
    )  # the same limit as every command (the refused press counted, too): the car is not flooded


def test_a_guest_from_outside_may_not_clear(client, plugin, monkeypatch):
    vid, pk, sent = plugin
    _put(vid, _scan(1, "P0420-11"))
    monkeypatch.setattr(addons_web, "_may_manage", lambda request: False)
    done = client.post(f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults", data={"unit": "7E0", "expect": "1", "confirmed": "1"})
    assert sent == [] and done.status_code in (303, 403)


# ------------------------------------------------------------------------------------------------------------ the Home tile and the dot


def _tile(client, vid: int) -> str:
    from tests.test_widget_detail import _slot

    page = client.get(f"/v/{slug(vid)}").text
    return _slot(page, "security") if 'data-k="security"' in page else ""  # (the tile is not on Home while it has nothing to say)


def test_the_security_tile_and_the_dot_on_its_tab_follow_the_codes_of_the_newest_scan(client):
    from tests.test_nav_alerts import add_open_door

    from carassistant import navigation

    vid = create_vehicle(client)
    assert "fault codes" not in _tile(client, vid)
    _put(vid, _scan(100, "P0420", "P0171"))  # the first scan: nothing to compare with
    tile = _tile(client, vid)
    assert "2 fault codes" in tile and "st-soon" in tile and "wd-lv2" not in tile  # no row: it would say the same
    with db.tx() as conn:
        assert navigation.alerts(conn, vid) == {"security"}  # the dot
        assert scans.attention(conn, vid)["new"] == 0 and scans.attention(conn, vid)["before"] is False
    _put(vid, _scan(50, "P0420", "P0171", "U0100"))
    tile = _tile(client, vid)
    assert "3 fault codes" in tile and "wd-lv2" not in tile  # the number of open codes and nothing else
    add_open_door(vid)  # the open codes stay the figure, an open door does not push them away
    tile = _tile(client, vid)
    assert "3 fault codes" in tile and "1 open" not in tile
    with db.tx() as conn:
        scans.hide(conn, vid, "7E0", "P0420")
        scans.mark_done(conn, vid, "7E0", "P0171")
    assert "1 fault code" in _tile(client, vid)  # hidden and done do not count
    with db.tx() as conn:
        scans.unhide(conn, vid, "7E0", "P0420")
    _put(vid, _scan(2, "P0420", {"code": "P0171", "status": "permanent"}))  # a permanent code: red
    assert "st-warn" in _tile(client, vid)


def test_a_clean_or_an_old_scan_or_a_switched_off_page_says_nothing_on_the_tile_and_the_tab(client):
    from carassistant import navigation

    vid = create_vehicle(client)
    _put(vid, _scan(24 * 40, "P0420"))  # older than the days the codes ask for a look
    with db.tx() as conn:
        assert scans.attention(conn, vid) is None and not scans.has_open(conn, vid)
        assert "security" not in navigation.alerts(conn, vid)
    assert "fault codes" not in _tile(client, vid)
    _put(vid, _scan(24 * 29, "P0420"))  # a day younger: counts
    with db.tx() as conn:
        assert scans.has_open(conn, vid)
    _put(vid, _scan(1))  # a clean scan is the newest: nothing to ask for
    with db.tx() as conn:
        assert scans.attention(conn, vid) is None
    _put(vid, _scan(0.5, "P0420"))
    assert "1 fault code" in _tile(client, vid) and "1 fault codes" not in _tile(client, vid)
    assert client.post(f"/v/{slug(vid)}/modules/security", data={"enabled": "0"}).status_code in (200, 303)
    assert "fault code" not in _tile(client, vid)
    with db.tx() as conn:
        assert "security" not in navigation.alerts(conn, vid)  # the page is off: no tab dot for it


def test_a_control_unit_says_who_it_is_and_what_the_plugin_read_from_it(api):
    token = setup(api)
    body = _scan(1, "P0420")
    body["units"][0]["info"] = {
        "part_number": "EX-17",
        "model": "EX-ECM 4",
        "my_extra_fact": "yes",
        "software": "SW 0042",
        "odx": "EX_ECM_V2",
    }
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=body).status_code == 200
    page = api.get(f"/v/{slug(1)}/security", follow_redirects=True).text
    start = page.index('class="sub-card dg-unit"')
    unit = page[start : page.index("</dl>", start)]  # the band of the unit and its data
    assert "Engine" in unit and "<small>7E0</small>" in unit  # the name, the ID beside it
    labels = re.findall(r"<dt>([^<]*)</dt><dd[^>]*>([^<]*)</dd>", unit)
    assert labels == [("Part number", "EX-17"), ("Software", "SW 0042")]  # only what a unit is looked up by; the rest is kept, not shown
    api.post("/settings/language", data={"language": "de"})
    de = api.get(f"/v/{slug(1)}/security", follow_redirects=True).text
    assert re.search(r"<dt>Teilenummer</dt><dd[^>]*>EX-17</dd>", de)
    other = _scan(0.5, "P0420")  # a unit that gives nothing: no data under its band
    api.post("/settings/language", data={"language": "en"})
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=other).status_code == 200
    bare = api.get(f"/v/{slug(1)}/security", follow_redirects=True).text
    assert 'class="sub-card dg-unit"' in bare and "<dt>Part number</dt>" not in bare


# ------------------------------------------------------------------------------------------------------------------ the tabs of the page


def _tab_keys(page: str) -> list[str]:
    """The tabs of the page, in order (the ones of the page head)."""
    return re.findall(r'<a href="[^"]*/security(?:\?tab=([a-z]+))?" class="[^"]*"[^>]*title="(?:Overview|Security|Diagnosis)"', page)


def test_a_code_nobody_describes_is_not_written_twice_on_the_overview(client):
    from tests.test_nav_alerts import add_open_door

    vid = create_vehicle(client)
    add_open_door(vid)
    _put(vid, _scan(1, "B1630-02"))
    page = client.get(f"/v/{slug(vid)}/security").text
    codes = page[page.index('class="sh-codes"') : page.index("</ul>", page.index('class="sh-codes"'))]
    assert codes.count("B1630-02") == 1 and "No description" in codes


def test_the_security_page_has_overview_and_diagnosis_when_the_car_reports_and_was_scanned(client):
    from tests.test_nav_alerts import add_open_door

    vid = create_vehicle(client)
    add_open_door(vid)
    _put(vid, _scan(30, "P0171"))
    _put(vid, _scan(1, "P0420", "P0171"))
    base = f"/v/{slug(vid)}/security"
    ov = client.get(base).text
    assert _tab_keys(ov) == ["", "diagnosis"] and 'aria-current="page"' in ov
    assert (
        ov.count("sec-pair") >= 1 and ov.count('class="sh-open sh-tap"') == 1 and ">Details<" not in ov
    )  # the car and the scan, the scan tappable as a whole - no "Details" written in it (owner)
    assert ">P0420<" in ov and "dg-unit" not in ov and "Front left door" in ov  # the codes are named, their windows are the tab's
    assert "2 fault codes" in ov
    assert "Front left door · open" not in ov and 'vd-group-h">Doors<' not in ov  # no list of every door one by one (the tile says it)
    old = client.get(f"{base}?tab=security").text  # an old link to the tab that is gone: the Overview
    assert "sh-cockpit" in old and "sec-pair" in old
    diag = client.get(f"{base}?tab=diagnosis").text
    assert "P0420" in diag and "dg-unit" in diag and "sec-pair" not in diag and "Front left door" not in diag
    scan_id = 1
    assert "dg-unit" in client.get(f"{base}?scan={scan_id}").text  # a chosen scan is on the Diagnosis tab
    assert (
        _tab_keys(client.get(f"{base}?tab=nonsense").text) == ["", "diagnosis"] and "dg-unit" not in client.get(f"{base}?tab=nonsense").text
    )


def test_a_car_with_only_one_source_has_no_tabs_the_page_shows_what_there_is(client):
    from tests.test_nav_alerts import add_open_door

    only_scan = create_vehicle(client, "Scanned")
    _put(only_scan, _scan(1, "P0420"))
    page = client.get(f"/v/{slug(only_scan)}/security").text
    assert _tab_keys(page) == [] and "P0420" in page
    only_car = create_vehicle(client, "Reporting")
    add_open_door(only_car)
    page = client.get(f"/v/{slug(only_car)}/security").text
    assert _tab_keys(page) == [] and "Front left door · open" not in page  # no list of every door one by one


def _start_button(page: str, action: str) -> str:
    """The button that starts the diagnosis, as written in the page (its tag up to the closing tag)."""
    return page.split(action)[1].split("</button>")[0]


def _in_its_slot(page: str, action: str) -> bool:
    """The tile with the start button keeps it in the slot ``act`` (``.sh-do``) - after the picture and the words, never inside them.
    (It need not be the first tile: the car from above stands on top of the page, also when the car reports nothing.)"""
    tile = next((t.split("</section>")[0] for t in page.split('<section class="card sh')[1:] if action in t.split("</section>")[0]), "")
    before, _, slot = tile.partition('class="sh-do"')
    return bool(slot) and action in slot and action not in before and 'class="sh-main"' in before


def test_the_diagnosis_tab_offers_a_start_button_and_the_steps_of_a_plugin_that_can_scan(client, scanner):
    vid, pk, sent = scanner
    page = client.get(f"/v/{slug(vid)}/security").text  # no scan yet, no report of the car: the page itself
    action = f'action="/v/{slug(vid)}/plugins/{pk}/button/scan"'
    assert page.count(action) == 1 and 'class="sh-act"' in page and "Start diagnosis" in page
    assert _in_its_slot(
        page, action
    )  # (the button has a place of its own in the tile - not in the column of the words, where its word does not fit on a phone)
    assert (
        page.count('class="dg-step"') == 4 and "Switch the ignition on" in page and "After the repair" in page
    )  # (step 4: this plugin can clear)
    assert "dg-steps-4" in page and page.index("How it works") < page.index(
        "Start diagnosis"
    )  # the steps stand on top, the tile with its button under them
    assert "disabled" not in _start_button(page, action)  # the ignition is not known to be off
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)", (vid, "ignition", "off", "2026-12-06T10:00:00+00:00")
        )
    off = client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text  # (the car reports something now: the page has its tabs)
    assert (
        "disabled" in _start_button(off, action) and "Ignition is off" in off and "The ignition is off – please switch it on." in off
    )  # the button waits and says why
    with db.tx() as conn:
        conn.execute("UPDATE live SET value = 'on' WHERE vehicle_id = ? AND key = 'ignition'", (vid,))
    on = client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text
    assert "Ignition is on" in on and "disabled" not in _start_button(on, action)
    pressed = client.post(f"/v/{slug(vid)}/plugins/{pk}/button/scan", data={})
    assert pressed.status_code == 303 and sent[-1][1]["command"] == "scan"
    assert pressed.headers["location"].endswith(
        f"/v/{slug(vid)}/security?tab=diagnosis"
    )  # no page in between: the answer is the tab itself


def test_the_steps_stand_on_top_until_a_diagnosis_was_done_and_the_overview_invites_a_first_one(client, scanner):
    from tests.test_nav_alerts import add_open_door

    vid, pk, _sent = scanner
    add_open_door(vid)
    base = f"/v/{slug(vid)}/security"
    action = f'action="/v/{slug(vid)}/plugins/{pk}/button/scan"'
    ov = client.get(base).text  # no scan yet: the car reports, the plugin can scan -> tabs, the Overview invites
    assert _tab_keys(ov) == ["", "diagnosis"] and "No diagnosis yet" in ov and "Start diagnosis" in ov
    assert "How it works" not in ov and 'class="sh-act"' not in ov  # (the steps and the button live on the tab of the diagnosis)
    first = client.get(f"{base}?tab=diagnosis").text
    steps = first.split("How it works")[1].split("</section>")[0]
    assert 'class="dg-steps' in steps and "<details" not in steps and "<summary" not in steps  # open at the very top: nothing to fold
    assert first.index("How it works") < first.index(action)
    _put(vid, _scan(1, "P0420"))  # a scan that came from somewhere else: nobody began a diagnosis here
    ready = client.get(f"{base}?tab=diagnosis").text
    assert (
        "How it works" in ready and "Ready for the diagnosis" in ready and "P0420" not in ready
    )  # (not passed off as the state of the car now)
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/button/scan", data={}).status_code == 303  # the person begins one ...
    waiting = client.get(f"{base}?tab=diagnosis").text
    assert (
        "Request sent" in waiting and "How it works" not in waiting and "P0420" not in waiting and action not in waiting
    )  # ... it runs: nothing else stands there
    _put(vid, _scan(0.0, "P0420"))  # the answer of the car
    done = client.get(f"{base}?tab=diagnosis").text
    assert "P0420" in done and "Run diagnosis again" in done and done.count(action) == 1
    assert _in_its_slot(done, action)  # (with a result, too: the tile of the scan keeps the button in the same place)
    assert "How it works" not in done  # the steps have done their work: they are gone, there is no fold to open them


def test_without_a_plugin_that_can_scan_there_is_no_start_button(client):
    vid = create_vehicle(client)
    _put(vid, _scan(1, "P0420"))
    page = client.get(f"/v/{slug(vid)}/security").text
    assert 'class="sh-act"' not in page and "Start diagnosis" not in page and "How it works" not in page


# ------------------------------------------------------------------------------------------------------ a diagnosis is what the person begins


def _later(minutes: float) -> datetime:
    return datetime.now(UTC) + timedelta(minutes=minutes)


def test_the_tab_waits_for_a_scan_that_is_stored_after_the_request(env, client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        assert scans.phase(conn, vid) == "none" and scans.asked(conn, vid) is None  # nothing was ever read
    _put(vid, _scan(5, "P0420"))
    with db.tx() as conn:
        assert scans.phase(conn, vid) == "ready"  # a scan is there, nobody asked for one
        scans.ask(conn, vid)
        note = scans.asked(conn, vid)
        assert note["kind"] == "scan" and note["after"] == 1 and scans.phase(conn, vid) == "waiting"  # the scan that is there is no answer
        assert scans.phase(conn, vid, now=_later(scans.WAIT_MINUTES - 1)) == "waiting"
        assert scans.phase(conn, vid, now=_later(scans.WAIT_MINUTES + 1)) == "silent"  # the car did not answer in time
    _put(vid, _scan(0.2, "P0420"))  # a scan that is STORED after the request is the answer - the clock of the plugin does not matter
    with db.tx() as conn:
        assert scans.phase(conn, vid) == "done" and scans.phase(conn, vid, now=_later(600)) == "done"
        scans.ask(conn, vid, "clear")
        assert scans.asked(conn, vid)["kind"] == "clear" and scans.phase(conn, vid) == "cleared"
        assert scans.phase(conn, vid, now=_later(60)) == "cleared"  # it says what to do next, whenever the person comes ...
        assert (
            scans.phase(conn, vid, now=_later(600)) == "unconfirmed"
        )  # ... but after six hours without a report nothing is confirmed any more
    _put(vid, _scan(0.1, "P0171"))
    with db.tx() as conn:
        assert scans.phase(conn, vid) == "done"
        db.set_setting(conn, f"{scans.ASKED}.{vid}", "not a note")  # a note that cannot be read is no note
        assert scans.asked(conn, vid) is None and scans.phase(conn, vid) == "ready"
        db.set_setting(
            conn, f"{scans.ASKED}.{vid}", "2026-12-06T10:00:00|1"
        )  # (a note without its kind is a scan, and a time without a zone is ours)
        assert scans.asked(conn, vid)["kind"] == "scan" and scans.asked(conn, vid)["when"].tzinfo is not None


def test_the_page_is_made_for_the_person_who_can_begin_a_diagnosis_or_for_the_one_who_only_reads(env, client):
    vid = create_vehicle(client)
    _put(vid, _scan(30, "P0420"))
    _put(vid, _scan(20, "P0171"))
    with db.tx() as conn:
        shown = scans.view(conn, vid)
        assert scans.tab_phase(conn, vid, shown, None, True) == "ready"  # a plugin that reads: the tab waits for the person
        assert scans.tab_phase(conn, vid, shown, None, False) == "done"  # nobody can begin one: the newest scan as it is
        assert scans.tab_phase(conn, vid, None, None, False) == "none"
        old = scans.view(conn, vid, selected=shown["list"][1]["id"])
        assert scans.tab_phase(conn, vid, old, old["scan"]["id"], True) == "earlier"  # chosen from the list: shown as it was
        scans.ask(conn, vid)
    _put(vid, _scan(0.1, "P0171"))
    with db.tx() as conn:
        shown = scans.view(conn, vid)
        assert scans.tab_phase(conn, vid, shown, None, True) == "done"
        chosen = scans.view(conn, vid, selected=shown["list"][0]["id"])
        assert scans.tab_phase(conn, vid, chosen, chosen["scan"]["id"], True) == "done"  # the result itself, opened by its own link
        old = scans.view(conn, vid, selected=shown["list"][1]["id"])
        assert scans.tab_phase(conn, vid, old, old["scan"]["id"], True) == "earlier"


def test_the_tab_before_during_and_after_a_diagnosis(client, scanner):
    vid, pk, _sent = scanner
    _put(vid, _scan(30, "P0420"))
    _put(vid, _scan(20, "P0171", "U0100", extra=[{"id": "710", "name": "Gateway", "codes": []}]))
    base = f"/v/{slug(vid)}/security?tab=diagnosis"
    action = f'action="/v/{slug(vid)}/plugins/{pk}/button/scan"'
    ready = client.get(base).text
    assert (
        "Ready for the diagnosis" in ready and "dg-unit" not in ready and "P0171" not in ready
    )  # the scans there are history, not the state of the car now
    assert (
        ready.count("<li><a ") == 1 and ready.count(action) == 1
    )  # one way to the last result (no list of whole scans), the way to a new diagnosis too
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/button/scan", data={}).status_code == 303
    waiting = client.get(base).text
    assert "Request sent" in waiting and "sh-spin" in waiting and action not in waiting and 'class="dg-hist"' not in waiting
    assert "dg-unit" not in waiting and "How it works" not in waiting  # the ring turns, nothing else stands there
    with db.tx() as conn:
        scans.ask(conn, vid, "scan", now=_later(-(scans.WAIT_MINUTES + 1)))  # (the request is older than the wait)
    silent = client.get(base).text
    assert (
        "No answer from the car" in silent and action in silent and "How it works" in silent
    )  # the button is back, with the steps above it
    answer = _scan(0.1, "P0171", "U0100", extra=[{"id": "710", "name": "Gateway", "codes": []}])
    answer["values"] = {"battery_12v_v": 12.4}
    _put(vid, answer)
    done = client.get(base).text
    assert (
        done.count('class="sub-card dg-unit') == 2 and "Control units" in done and "Values at the time of the scan" not in done
    )  # 7E0 with codes, 710 clean
    assert done.index("P0171") < done.index("Gateway")  # the unit with faults first
    assert done.count("data-cmd-dialog") == 1  # the one unit with codes can be cleared; a clean one has nothing to clear
    assert "<li><a " not in done  # (no list of whole scans under a result)
    older = client.get(base + "&scan=1").text
    assert (
        "Read out on" in older and "Earlier diagnosis" in older and "data-cmd-dialog" not in older and "How it works" not in older
    )  # an old scan has no button of today


def test_a_refused_command_does_not_start_the_wait_and_a_sent_one_does(client, scanner):
    vid, pk, sent = scanner
    _put(vid, _scan(5, "P0420"))
    url = f"/v/{slug(vid)}/plugins/{pk}/button/scan"
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)", (vid, "ignition", "off", "2026-12-06T10:00:00+00:00")
        )
    refused = client.post(url, data={})
    assert refused.status_code == 200 and "ignition is off" in refused.text and sent == []
    with db.tx() as conn:
        assert scans.asked(conn, vid) is None and scans.phase(conn, vid) == "ready"  # nothing went out, so nothing is waited for
        conn.execute("UPDATE live SET value = 'on' WHERE vehicle_id = ? AND key = 'ignition'", (vid,))
    assert client.post(url, data={}).status_code == 303
    with db.tx() as conn:
        assert scans.asked(conn, vid)["kind"] == "scan" and scans.phase(conn, vid) == "waiting"


def test_the_page_poll_notices_the_end_of_a_wait_and_the_answer(client, scanner):
    vid, _pk, _sent = scanner
    _put(vid, _scan(5, "P0420"))

    def mark() -> str:
        return client.get(f"/v/{vid}/live-state").json()["v"]

    before = mark()
    with db.tx() as conn:
        scans.ask(conn, vid)
    waiting = mark()
    assert waiting != before  # asked: the page of the tab changes (the ring)
    with db.tx() as conn:
        scans.ask(conn, vid, "scan", now=_later(-(scans.WAIT_MINUTES + 1)))
    assert mark() not in (before, waiting)  # the wait ran out: the page says that the car did not answer
    _put(vid, _scan(0.1, "P0420"))
    assert mark() not in (before, waiting)  # the answer came


# ------------------------------------------------------------------------------------------------------ the plugin says how far the diagnosis is


def test_a_plugin_tells_how_far_the_diagnosis_is(api):
    token = setup(api)
    assert "scan-state" in api.get("/api/v1", headers=hdr(token)).json()["features"]
    url = "/api/v1/vehicles/1/scan-state"
    assert api.post(url, json={"state": "waiting"}).status_code == 401  # a token, like for every other call
    sent = {"state": "waiting", "expected_in_s": 72, "interval_s": 120, "since": "2026-12-10T10:00:00Z"}
    ok = api.post(url, headers=hdr(token), json=sent)
    assert ok.status_code == 200 and ok.json() == {"ok": True}
    assert api.post(url, headers=hdr(token), json={}).status_code == 200  # (every key is optional)
    assert api.post("/api/v1/vehicles/2/scan-state", headers=hdr(token), json={}).status_code == 403  # the token belongs to one car
    assert api.post(url, headers=hdr(token), content=b"{nope").status_code == 400
    assert api.post(url, headers=hdr(token), json=["state"]).status_code == 422  # a list is no state
    assert api.post(url, headers=hdr(token), json={"units": [{"id": "01"}] * 3000}).status_code == 413  # (news of the moment, not a report)


def test_what_a_plugin_says_is_cleaned_and_is_never_an_error():
    assert scans.clean_state({}) == {"state": "reading"}  # nothing known: it runs
    assert scans.clean_state({"state": "flying"})["state"] == "reading"
    said = scans.clean_state(
        {
            "state": "waiting",
            "expected_in_s": 72,
            "overdue": True,
            "phase": "dtc",
            "n": "3 / 11",
            "since": "2026-12-10T10:00:00Z",  # (what the app does not use is left out)
            "interval_s": 120,
            "units": [
                {"id": "7E0", "name": "Engine", "state": "read", "codes": 2},
                {"id": "7E1", "name": "  Transmission  ", "state": "reading"},
                {"id": "7E2", "codes": 0},
                {"id": "7E3", "state": "flying"},
                {"id": "7E0", "name": "twice"},
                {"id": "no good!", "name": "bad id"},
                "not an object",
            ],
        }
    )
    assert said == {
        "state": "waiting",
        "left": 72,
        "overdue": True,
        "step": "dtc",
        "n": "3/11",
        "beat": 120,  # (``interval_s`` says how often the plugin speaks: the stall limit takes it)
        "units": [
            {"id": "7E0", "name": "Engine", "codes": 2, "state": "read"},
            {"id": "7E1", "name": "Transmission", "state": "reading"},
            {"id": "7E2", "codes": 0, "state": "read"},  # (a count and no word: it was read)
            {"id": "7E3", "state": "reading"},
        ],
    }
    for wrong in (99999, "72", True, -1):
        assert "left" not in scans.clean_state({"expected_in_s": wrong})
    assert (
        scans.clean_state({"n": 3})["n"] == "3"
        and "n" not in scans.clean_state({"n": "many"})
        and "n" not in scans.clean_state({"n": True})
    )
    assert "overdue" not in scans.clean_state({"overdue": "yes"}) and "step" not in scans.clean_state({"phase": "all"})
    assert len(scans.clean_state({"units": [{"id": f"U{i}"} for i in range(100)]})["units"]) == scans.MAX_UNITS
    assert scans.clean_state({"units": [{"id": "01", "name": "x" * 200}]})["units"][0]["name"] == "x" * 60


def test_what_a_plugin_says_counts_only_for_the_diagnosis_that_was_begun(env, client):
    vid = create_vehicle(client)
    _put(vid, _scan(5, "P0420"))
    with db.tx() as conn:
        scans.put_state(conn, vid, {"state": "reading"}, now=_later(-5))  # (nobody had asked yet)
        assert scans.progress(conn, vid) is None
        scans.ask(conn, vid, "scan", now=_later(-1))
        assert scans.progress(conn, vid) is None  # a word from before the request belongs to an older diagnosis
        scans.put_state(conn, vid, {"state": "waiting", "expected_in_s": 72})
        said = scans.progress(conn, vid)
        assert said["state"] == "waiting" and scans.phase(conn, vid) == "waiting"
        at = datetime.fromisoformat(said["at"])
        assert scans.clock(said, now=at + timedelta(seconds=30)) == 42  # the clock runs from the moment the word ARRIVED ...
        assert scans.clock(said, now=at + timedelta(seconds=500)) == 0  # ... and never below nought
        assert scans.clock({"state": "waiting", "at": said["at"]}) is None and scans.clock(said | {"state": "reading"}) is None
        scans.put_state(conn, vid, {"state": "waiting", "expected_in_s": 72, "overdue": True})
        assert scans.clock(scans.progress(conn, vid)) == 0  # the contact did not come: no figure to count down
        for ended in scans.ENDED:  # the plugin says that nothing will come: the wait is over at once, the page says why
            scans.put_state(conn, vid, {"state": ended})
            assert scans.phase(conn, vid) == "silent" and scans.progress(conn, vid)["state"] == ended
        scans.put_state(conn, vid, {"state": "reading"})
        assert scans.phase(conn, vid) == "waiting"  # (the last word counts: the car came back)
        assert scans.phase(conn, vid, now=_later(scans.WAIT_MINUTES + 1)) == "silent"  # the wait still runs out
        scans.ask(conn, vid, "clear")
        assert scans.progress(conn, vid) is None  # the clearing of a fault memory has its way of its own
        db.set_setting(conn, f"{scans.STATE}.{vid}", "not a state")
        scans.ask(conn, vid, "scan")
        assert scans.progress(conn, vid) is None and scans.phase(conn, vid) == "waiting"  # what cannot be read is no word


def test_the_tab_shows_what_the_plugin_says_while_it_waits(client, scanner):
    vid, pk, _sent = scanner
    _put(vid, _scan(30, "P0420"))
    base = f"/v/{slug(vid)}/security?tab=diagnosis"
    action = f'action="/v/{slug(vid)}/plugins/{pk}/button/scan"'
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/button/scan", data={}).status_code == 303

    def mark() -> str:
        return client.get(f"/v/{vid}/live-state").json()["v"]

    plain = client.get(base).text
    assert "Request sent" in plain and "dg-clock" not in plain and "dg-now" not in plain  # a plugin that says nothing: as before
    before = mark()
    with db.tx() as conn:
        scans.put_state(conn, vid, {"state": "waiting", "expected_in_s": 90})
    clock = client.get(base).text
    shown = re.search(r'<b class="dg-clock" data-clock="(\d+)">(\d+):(\d\d)</b>', clock)
    assert (
        shown and 88 <= int(shown[1]) <= 90 and int(shown[2]) * 60 + int(shown[3]) == int(shown[1])
    )  # the figure and its words say the same
    assert "Waiting for the car" in clock and "Diagnosis running" not in clock and "sh-spin" in clock and action not in clock
    assert mark() != before  # (the page of the tab changes with every word of the plugin)
    with db.tx() as conn:
        scans.put_state(conn, vid, {"state": "waiting", "expected_in_s": 90, "overdue": True})
    assert 'data-clock="0">…</b>' in client.get(base).text  # overdue: dots, no figure
    with db.tx() as conn:
        scans.put_state(
            conn,
            vid,
            {
                "state": "reading",
                "phase": "dtc",
                "n": "1/3",
                "units": [
                    {"id": "7E0", "name": "Engine", "state": "read", "codes": 4},
                    {"id": "7E1", "name": "Transmission", "state": "reading"},
                    {"id": "7E2", "name": "Brakes", "state": "failed"},
                    {"id": "7E3", "name": "Climate", "state": "read", "codes": 0},
                ],
            },
        )
    reading = client.get(base).text
    assert "Diagnosis running" in reading and "Reading fault codes · 1/3" in reading and "dg-clock" not in reading
    assert "Control units found so far" in reading and reading.count('class="dg-row"') == 4  # (the four units)
    assert "4 codes" in reading and "Reading ..." in reading and "No answer" in reading and "Clean" in reading
    assert (
        reading.index("Engine") < reading.index("Transmission") < reading.index("Brakes") < reading.index("Climate")
    )  # as the plugin found them
    for words, said in (
        ("No contact to the car", "no_contact"),
        ("The car did not accept the diagnosis", "refused"),
        ("The diagnosis was interrupted", "aborted"),
        ("The diagnosis was cancelled", "cancelled"),
    ):
        with db.tx() as conn:
            scans.put_state(conn, vid, {"state": said})
        ended = client.get(base).text
        assert words in ended and action in ended and "How it works" in ended and "Diagnosis running" not in ended and "dg-now" not in ended
    client.post("/settings/language", data={"language": "de"})
    with db.tx() as conn:
        scans.put_state(conn, vid, {"state": "waiting", "expected_in_s": 60})
    de = client.get(base).text
    assert "Warte auf das Auto" in de and "bei seinem nächsten Kontakt" in de and "Waiting for the car" not in de


def test_a_word_the_service_says_while_it_answers_the_button_counts(client, scanner, monkeypatch):
    vid, pk, _sent = scanner

    def call(pk_, path, payload, vehicle, user="ha", timeout=10.0):
        with db.tx() as conn:  # (the service gets the start and says at once that it waits for the car - before it has answered the app)
            scans.put_state(conn, vehicle, {"state": "waiting", "expected_in_s": 45})
        return True, ""

    monkeypatch.setattr(pluginsvc, "call", call)
    _put(vid, _scan(5, "P0420"))
    assert client.post(f"/v/{slug(vid)}/plugins/{pk}/button/scan", data={}).status_code == 303
    with db.tx() as conn:
        assert scans.progress(conn, vid)["state"] == "waiting"  # it came BEFORE the app wrote the request down - and belongs to it


def test_the_news_of_a_diagnosis_goes_with_the_car_and_is_not_backed_up():
    # (tests/test_nothing_left_behind.py wipes exactly the keys of these two lists when a car is deleted - and the next car gets the number again)
    assert {scans.ASKED, scans.STATE} <= set(vehiclebackup.SETTINGS_SKIPPED) and not {scans.ASKED, scans.STATE} & set(
        vehiclebackup.SETTINGS
    )


# ------------------------------------------------------------------------------------------------------ a request that is given back, runs out, or is discarded


def test_a_plugin_gives_the_open_clearing_back_and_the_tab_says_so_and_asks_to_read_again(client, scanner):
    api = client
    vid, _pk, _sent = scanner
    token = setup(api)
    url = "/api/v1/vehicles/1/scan-state"
    assert "scan-withdraw" in api.get("/api/v1", headers=hdr(token)).json()["features"]
    with db.tx() as conn:
        scans.ask(conn, 1, "clear")
        assert scans.phase(conn, 1) == "cleared"
    assert api.post(url, headers=hdr(token), json={"withdraw": "scan"}).json() == {"ok": True}  # (nothing open of that kind: ignored)
    with db.tx() as conn:
        assert scans.phase(conn, 1) == "cleared"
    for junk in ({"withdraw": "nonsense"}, {"withdraw": 7}, {"withdraw": ["all"]}):
        assert api.post(url, headers=hdr(token), json=junk).json() == {"ok": True}
    with db.tx() as conn:
        assert scans.phase(conn, 1) == "cleared"  # (a word nobody knows changes nothing)
    ok = api.post(url, headers=hdr(token), json={"withdraw": "clear_faults", "reason": "ignition off"})
    assert ok.status_code == 200 and ok.json() == {"ok": True}
    with db.tx() as conn:
        assert scans.phase(conn, 1) == "withdrawn" and scans.withdrawn(conn, 1) == {"reason": "ignition off"}
    page = api.get(f"/v/{slug(vid)}/security?tab=diagnosis").text
    assert "Clear command not carried out" in page and "ignition off" in page and "not confirmed yet" not in page and "Discard" in page


def test_a_request_that_was_answered_cannot_be_given_back_and_a_new_request_is_a_new_one(api):
    token = setup(api)
    url = "/api/v1/vehicles/1/scan-state"
    with db.tx() as conn:
        scans.ask(conn, 1, "scan")
    _put(1, _scan(0.1, "P0420"))  # the answer came
    api.post(url, headers=hdr(token), json={"withdraw": "all"})
    with db.tx() as conn:
        assert scans.phase(conn, 1) == "done" and scans.withdrawn(conn, 1) is None  # (a result is never taken back)
        scans.ask(conn, 1, "clear")
    api.post(url, headers=hdr(token), json={"withdraw": "all", "reason": "x" * 500})
    with db.tx() as conn:
        assert scans.phase(conn, 1) == "withdrawn" and len(scans.withdrawn(conn, 1)["reason"]) == 120
        scans.ask(conn, 1, "clear", now=datetime.now(UTC) + timedelta(seconds=5))
        assert scans.phase(conn, 1) == "cleared"  # (what was given back belongs to the request before)


def test_a_clearing_nobody_confirms_ends_after_six_hours_and_can_be_discarded(client, scanner):
    vid, _pk, sent = scanner
    with db.tx() as conn:
        scans.ask(conn, vid, "clear", now=_later(-(60 * scans.CLEAR_WAIT_HOURS - 5)))
        assert scans.phase(conn, vid) == "cleared"
    page = client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text
    assert "Clear command sent" in page and "Discard" in page  # (the person may throw it away at once)
    with db.tx() as conn:
        scans.ask(conn, vid, "clear", now=_later(-(60 * scans.CLEAR_WAIT_HOURS + 5)))
        assert scans.phase(conn, vid) == "unconfirmed"
    page = client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text
    assert "No confirmation received" in page and "Discard" in page and "/security/discard" in page and "Start diagnosis" in page
    gone = client.post(f"/v/{vid}/security/discard", data={})
    assert gone.status_code in (302, 303) and sent == []  # (nothing is sent to the car)
    with db.tx() as conn:
        assert scans.asked(conn, vid) is None and scans.phase(conn, vid) in ("none", "ready")
    assert "Discard" not in client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text


def test_a_person_without_the_right_to_manage_cannot_discard(client, scanner, monkeypatch):
    from carassistant import nav_web

    vid, _pk, _sent = scanner
    with db.tx() as conn:
        scans.ask(conn, vid, "clear")
    monkeypatch.setattr(nav_web, "_may_manage", lambda request: False)
    assert client.post(f"/v/{vid}/security/discard", data={}).status_code == 403
    with db.tx() as conn:
        assert scans.asked(conn, vid) is not None
    assert "Discard" not in client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text
