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

from carassistant import addons, addons_web, db, faultcodes, ha, notify, pluginsvc, scans, status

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
        page.count('class="rec-more fc-more"') == 1
    )  # the details (description, causes, symptoms ...) only where the catalog knows the code
    assert "Possible causes" in page and "Symptoms" in page and "Can light the engine warning lamp" in page
    assert page.count("not a repair manual") == 1  # ONE hint under the codes, not one per card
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
    for lang, once, many, one_code in (
        ("en", "once", "4 times", "1 code"),
        ("de", "einmal", "4-mal", "1 Code"),
        ("pl", "raz", "4 razy", "1 kod"),
    ):
        api.post("/settings/language", data={"language": lang})
        older = api.get(
            f"/v/{slug(1)}/security?tab=diagnosis&scan=1", follow_redirects=True
        ).text  # the first scan: the frequency of its codes
        assert re.search(rf"<dd>{once}</dd>", older) and re.search(rf"<dd>{many}</dd>", older), lang  # (never '1 times')
        page = api.get(f"/v/{slug(1)}/security?tab=diagnosis", follow_redirects=True).text  # the list of scans: how many codes each had
        assert re.search(rf'class="badge[^"]*">{one_code}</span>', page), lang  # (never '1 codes')


def test_the_hint_is_only_there_when_a_code_was_explained(api):
    token = setup(api)
    assert (
        api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(1, "P1A2B")).status_code == 200
    )  # a code of a manufacturer: nothing explained
    assert "not a repair manual" not in api.get(f"/v/{slug(1)}/security", follow_redirects=True).text


def test_a_warning_that_is_only_a_code_gets_the_title_but_a_text_stays():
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
    assert _check() == 1 and sent == [f"Neuer Fehler: Engine P0420-11 - {faultcodes.title('P0420', 'de')}"]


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
    action = f'action="/v/{slug(vid)}/integrations/{pk}/button/clear_faults"'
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


def test_clearing_is_asked_first_names_the_unit_and_is_sent_with_the_unit_and_the_number(client, plugin):
    vid, pk, sent = plugin
    _put(vid, _scan(1, "P0420-11", "P0171"))
    url = f"/v/{slug(vid)}/integrations/{pk}/button/clear_faults"
    ask = client.post(url, data={"unit": "7E0", "expect": "2"})  # without the answer yes: a page with the question
    assert ask.status_code == 200 and sent == [] and _log(vid) == []
    assert 'name="confirmed" value="1"' in ask.text and 'name="unit" value="7E0"' in ask.text and 'name="expect" value="2"' in ask.text
    assert (
        "Engine" in ask.text and "P0420-11" in ask.text and faultcodes.title("P0171", "en") in ask.text and "cannot be undone" in ask.text
    )
    assert client.get(url).status_code == 404  # a command with a unit has no page without one
    done = client.post(url, data={"unit": "7E0", "expect": "2", "confirmed": "1"})
    assert done.status_code == 200 and "addon-status ok" in done.text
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
    assert f'href="/v/{slug(vid)}/security"' in done.text  # back to the page the person came from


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
    done = client.post(f"/v/{slug(vid)}/integrations/{pk}/button/clear_faults", data={**data, "confirmed": "1"})
    assert done.status_code == 200 and words in done.text and sent == [] and _log(vid) == []


def test_clearing_is_refused_while_the_ignition_is_off_and_a_storm_is_stopped(client, plugin):
    vid, pk, sent = plugin
    _put(vid, _scan(1, "P0420-11"))
    url = f"/v/{slug(vid)}/integrations/{pk}/button/clear_faults"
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
    done = client.post(f"/v/{slug(vid)}/integrations/{pk}/button/clear_faults", data={"unit": "7E0", "expect": "1", "confirmed": "1"})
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
    assert "3 fault codes" in tile and re.search(r'wd-lv2"><span>Diagnostic scan</span><b class="soon">1 new<', tile)
    _put(vid, _scan(20, "P0420", "P0171", "U0100"))
    assert re.search(r'wd-lv2"><span>Diagnostic scan</span><b class="soon">3 still there<', _tile(client, vid))  # nothing new: still there
    add_open_door(vid)  # what is open comes first, the codes get their row
    tile = _tile(client, vid)
    assert "1 open" in tile and re.search(r'wd-lv2"><span>Diagnostic scan</span><b class="soon">3 fault codes<', tile)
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
    unit = page[page.index('class="card dg-unit"') : page.index('class="rec-grid"', page.index('class="card dg-unit"'))]
    assert "Engine" in unit and "Control unit ID" in unit and ">7E0<" in unit and "1 fault code" in unit
    labels = re.findall(r"<dt>([^<]*)</dt><dd>([^<]*)</dd>", unit)
    assert labels == [
        ("Model", "EX-ECM 4"),
        ("Part number", "EX-17"),
        ("Software", "SW 0042"),
        ("System file (ODX)", "EX_ECM_V2"),
        ("My extra fact", "yes"),
    ]  # the known ones in order, any other as written
    api.post("/settings/language", data={"language": "de"})
    de = api.get(f"/v/{slug(1)}/security", follow_redirects=True).text
    assert "Steuergerät-ID" in de and "<dt>Teilenummer</dt><dd>EX-17</dd>" in de
    other = _scan(0.5, "P0420")  # a unit that gives nothing: its header is its name and ID only
    api.post("/settings/language", data={"language": "en"})
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=other).status_code == 200
    bare = api.get(f"/v/{slug(1)}/security", follow_redirects=True).text
    assert "dg-unit-facts" not in bare


# ------------------------------------------------------------------------------------------------------------------ the tabs of the page


def _tab_keys(page: str) -> list[str]:
    """The tabs of the page, in order (the ones of the page head)."""
    return re.findall(r'<a href="[^"]*/security(?:\?tab=([a-z]+))?" class="[^"]*"[^>]*title="(?:Overview|Security|Diagnosis)"', page)


def test_the_security_page_has_overview_security_and_diagnosis_when_the_car_reports_and_was_scanned(client):
    from tests.test_nav_alerts import add_open_door

    vid = create_vehicle(client)
    add_open_door(vid)
    _put(vid, _scan(30, "P0171"))
    _put(vid, _scan(1, "P0420", "P0171"))
    base = f"/v/{slug(vid)}/security"
    ov = client.get(base).text
    assert _tab_keys(ov) == ["", "security", "diagnosis"] and 'aria-current="page"' in ov
    assert ov.count("sec-pair") >= 1 and ov.count('class="sh-open"') == 2  # the two big tiles, each with its way to the tab
    assert "P0420" not in ov and "dg-unit" not in ov and "Front left door" in ov  # the codes are not on the Overview
    assert "2 fault codes" in ov
    sec = client.get(f"{base}?tab=security").text
    assert "Front left door · open" in sec and 'class="vd-group-h">Doors<' in sec  # every door one by one (the car reports no windows)
    assert "P0420" not in sec and "dg-unit" not in sec
    diag = client.get(f"{base}?tab=diagnosis").text
    assert "P0420" in diag and "dg-unit" in diag and "sec-pair" not in diag and "Front left door" not in diag
    scan_id = 1
    assert "dg-unit" in client.get(f"{base}?scan={scan_id}").text  # a chosen scan is on the Diagnosis tab
    assert (
        _tab_keys(client.get(f"{base}?tab=nonsense").text) == ["", "security", "diagnosis"]
        and "dg-unit" not in client.get(f"{base}?tab=nonsense").text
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
    assert _tab_keys(page) == [] and "Front left door · open" in page  # every door one by one


def test_the_diagnosis_tab_offers_a_big_start_button_and_the_steps_of_a_plugin_that_can_scan(client, scanner):
    vid, pk, sent = scanner
    page = client.get(f"/v/{slug(vid)}/security").text  # no scan yet, no report of the car: the page itself
    action = f'action="/v/{slug(vid)}/integrations/{pk}/button/scan"'
    assert page.count(action) == 1 and 'class="primary big"' in page and "Start diagnosis" in page
    assert (
        page.count('class="dg-step"') == 4 and "Switch the ignition on" in page and "After the repair" in page
    )  # (step 4: this plugin can clear)
    assert "disabled" not in page.split('class="primary big"')[1].split("</button>")[0]  # the ignition is not known to be off
    with db.tx() as conn:
        conn.execute(
            "INSERT INTO live(vehicle_id, key, value, updated) VALUES(?,?,?,?)", (vid, "ignition", "off", "2026-12-06T10:00:00+00:00")
        )
    off = client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text  # (the car reports something now: the page has its tabs)
    assert (
        'class="primary big" disabled' in off and "Ignition is off" in off and "Switch it on, then scan again" in off
    )  # the button waits and says why
    with db.tx() as conn:
        conn.execute("UPDATE live SET value = 'on' WHERE vehicle_id = ? AND key = 'ignition'", (vid,))
    on = client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text
    assert "Ignition is on" in on and "disabled" not in on.split('class="primary big"')[1].split("</button>")[0]
    pressed = client.post(f"/v/{slug(vid)}/integrations/{pk}/button/scan", data={})
    assert pressed.status_code == 200 and sent[-1][1]["command"] == "scan"
    assert f'href="/v/{slug(vid)}/security?tab=diagnosis"' in pressed.text  # the answer leads back to the tab


def test_with_scans_the_steps_are_one_tap_away_and_the_overview_invites_a_first_diagnosis(client, scanner):
    from tests.test_nav_alerts import add_open_door

    vid, pk, _sent = scanner
    add_open_door(vid)
    ov = client.get(f"/v/{slug(vid)}/security").text  # no scan yet: the car reports, the plugin can scan -> tabs, the Overview invites
    assert _tab_keys(ov) == ["", "security", "diagnosis"] and "No diagnosis yet" in ov and "Start diagnosis" in ov and "dg-start" not in ov
    assert "dg-start" in client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text
    _put(vid, _scan(1, "P0420"))
    diag = client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text
    assert (
        'class="rec-more fc-more"><summary>' in diag.split("dg-start")[1] and "How it works" in diag
    )  # the steps fold away once there is a scan
    assert diag.count(f'action="/v/{slug(vid)}/integrations/{pk}/button/scan"') == 1


def test_without_a_plugin_that_can_scan_there_is_no_start_button(client):
    vid = create_vehicle(client)
    _put(vid, _scan(1, "P0420"))
    page = client.get(f"/v/{slug(vid)}/security").text
    assert "dg-start" not in page and "Start diagnosis" not in page
