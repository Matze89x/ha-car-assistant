"""The window of a control unit on the Diagnosis tab: its number and its rows add up (what it only keeps in memory is listed, marked, and can be cleared),
what a clearing took out of its memory is filed as resolved, with the unit saying that it was not read again while it was not - and a fault that is read again
stands in the unit's list only, not in its archive too."""

import re
from datetime import UTC, datetime, timedelta

from tests.test_diag_connect import _plug
from tests.test_faultcodes import CLEAR_BUTTONS, _install, _put, _scan
from tests.test_vehicle_backup import _restore
from tests.test_web import slug

from carassistant import db, pluginsvc, scans, vehiclebackup

ACTIVE = {"code": "P0420", "status": "static"}
STORED = [{"code": "P0171", "status": "stored"}, {"code": "P0300", "status": "stored"}]


def _unit_window(page: str, unit: str) -> str:
    """The sub-window of one control unit."""
    start = page.index(f'id="unit-{unit}"')
    start = page.rindex("<details", 0, start)
    end = page.find('<details class="sub-card dg-unit', start + 10)
    return page[start : end if end > 0 else page.index("</section>", start)]


def _page(client, vid: int) -> str:
    return client.get(f"/v/{slug(vid)}/security?tab=diagnosis").text


def _rows(window: str) -> list[str]:
    """The codes that have a row of their own in the window (not the ones of the fold *Done / Hidden*)."""
    return re.findall(r'<b class="dg-f-code">([^<]+)</b>', window.split('class="dg-foot"')[0])


def test_the_number_of_a_unit_and_its_rows_add_up(client, monkeypatch):
    vid, _pk, _sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(1, *STORED, ACTIVE))
    window = _unit_window(_page(client, vid), "7E0")
    assert _rows(window) == ["P0420", "P0171", "P0300"], "what is wrong now first, below it what is only stored"
    assert window.count(">Only stored<") == 2 and "3 fault codes in memory" in window and "done or hidden" not in window
    assert 'name="expect" value="3"' in window
    client.post(f"/v/{slug(vid)}/security/codes", data={"action": "done", "unit": "7E0", "code": "P0171"})
    window = _unit_window(_page(client, vid), "7E0")
    assert _rows(window) == ["P0420", "P0300"] and "3 fault codes in memory" in window and "1 of them done or hidden" in window
    with db.tx() as conn:
        got = scans.with_aside(conn, vid, scans.read(conn, vid, 1))[0]
        assert got["n_open"] == 1 and scans.attention(conn, vid)["n"] == 1  # what is only stored is counted nowhere as a fault


def test_a_unit_with_only_stored_entries_is_open_can_be_cleared_and_is_no_alarm(client, monkeypatch):
    vid, pk, sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(2, *STORED))
    _put(vid, _scan(1, *STORED))
    window = _unit_window(_page(client, vid), "7E0")
    assert window.startswith('<details class="sub-card dg-unit dg-clean" id="unit-7E0" open>')
    assert _rows(window) == ["P0171", "P0300"] and "No faults present" not in window
    assert "button/clear_faults" in window and "2 fault codes in memory" in window and 'name="expect" value="2"' in window
    ask = client.get(f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults?unit=7E0&expect=2&fragment=1").text
    assert "Clear the fault memory?" in ask and ">2 codes<" in ask and ask.count('class="wd-code"') == 2 and "data-ok=" in ask
    with db.tx() as conn:
        older = scans.view(conn, vid)["list"][1]["id"]
        assert not scans.has_open(conn, vid) and scans.attention(conn, vid) is None and scans.fresh(conn, vid) == []
        assert scans.with_aside(conn, vid, scans.read(conn, vid, 1))[0]["n_open"] == 0
    earlier = client.get(f"/v/{slug(vid)}/security?tab=diagnosis&scan={older}").text
    assert "button/clear_faults" not in _unit_window(earlier, "7E0")  # an old scan clears nothing
    assert _clear(client, vid, pk, "7E0", 2).status_code == 303
    assert sent[-1][1]["command"] == "clear_faults" and sent[-1][1]["unit"] == "7E0" and sent[-1][1]["expect"] == 2


def test_without_a_link_to_the_plug_a_unit_with_stored_entries_has_no_clear_button(client, monkeypatch):
    vid, _pk, _sent = _plug(client, monkeypatch)
    with db.tx() as conn:
        scans.ask(conn, vid)  # (the diagnosis was begun: its result is shown)
    _put(vid, _scan(0, *STORED))
    page = client.get(f"/v/{slug(vid)}/diagnosis").text
    window = _unit_window(page, "7E0")
    assert _rows(window) == ["P0171", "P0300"] and "button/clear" not in window


def _listed(vid: int) -> tuple[list[str], list[str], list[tuple[str, str]]]:
    """``(codes that are faults now, codes only stored, (kind, code) of the archive)`` of the first unit."""
    with db.tx() as conn:
        u = scans.view(conn, vid)["scan"]["units"][0]
    return [c["code"] for c in u["codes"]], [c["code"] for c in u["stored"]], [(r["kind"], r["code"]) for r in u["aside"]]


def _filed(vid: int) -> list[tuple[str, str]]:
    with db.tx() as conn:
        rows = conn.execute("SELECT kind, code FROM done_codes WHERE vehicle_id = ? ORDER BY id", (vid,)).fetchall()
    return [(r["kind"], r["code"]) for r in rows]


def test_a_cleared_fault_that_is_read_again_comes_back_and_leaves_the_archive(client, monkeypatch):
    for i, status in enumerate(("static", "stored")):
        vid, pk, _sent = _install(client, monkeypatch, CLEAR_BUTTONS)
        _put(vid, _scan(6, ACTIVE))
        _clear(client, vid, pk, "7E0", 1)
        _put(vid, _scan(5))
        assert _listed(vid) == ([], [], [("cleared", "P0420")]), i
        _put(vid, _scan(4, {"code": "P0420", "status": status}))
        assert _listed(vid) == ((["P0420"], [], []) if status == "static" else ([], ["P0420"], []))
        window = _unit_window(_page(client, vid), "7E0")
        assert _rows(window) == ["P0420"] and 'class="dg-foot"' not in window and "Resolved - cleared" not in window
        assert _filed(vid) == [("cleared", "P0420")]  # nothing is thrown away: the line of the earlier scan stays written down
    _put(vid, _scan(3))  # (gone again, without a clearing: only a fault that was one is filed)
    assert _listed(vid) == ([], [], [("cleared", "P0420")])


def test_a_fault_no_longer_read_comes_back_with_a_quick_search_too(client, monkeypatch):
    vid, _pk, _sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(6, ACTIVE, extra=[{"id": "01", "name": "Brakes", "codes": []}]))
    _put(vid, _scan(5, extra=[{"id": "01", "name": "Brakes", "codes": []}]))
    assert _listed(vid) == ([], [], [("gone", "P0420")])
    _put(vid, {**_scan(4, ACTIVE), "partial": True})  # one unit read, the others keep their reading
    assert _listed(vid) == (["P0420"], [], [])
    _put(vid, _scan(3))
    assert _listed(vid)[2] == [("gone", "P0420")]  # once: what happened last, no history


def test_a_fault_that_turns_into_a_stored_one_stands_once(client, monkeypatch):
    vid, _pk, _sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(6, ACTIVE))
    _put(vid, _scan(5, {"code": "P0420", "status": "stored"}))
    assert _listed(vid) == ([], ["P0420"], [])
    with db.tx() as conn:
        conn.execute("DELETE FROM done_codes")  # (a history without written lines: the row is made from the scans, and is left out as well)
    assert _listed(vid) == ([], ["P0420"], [])


def test_a_hidden_fault_stays_hidden_however_often_it_is_read(client, monkeypatch):
    vid, _pk, _sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(6, ACTIVE))
    with db.tx() as conn:
        assert scans.hide(conn, vid, "7E0", "P0420")
    _put(vid, _scan(5))
    for hours, status in ((4, "static"), (3, "stored")):
        _put(vid, _scan(hours, {"code": "P0420", "status": status}))
        active, stored, rows = _listed(vid)
        assert active == [] and stored == [] and ("hidden", "P0420") in rows


def test_a_fault_marked_done_comes_back_when_it_is_read_again_and_leaves_the_archive(client, monkeypatch):
    vid, _pk, _sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(6, ACTIVE, "P0171"))
    with db.tx() as conn:
        assert scans.mark_done(conn, vid, "7E0", "P0420") and scans.mark_done(conn, vid, "7E0", "P0171")
    assert _listed(vid)[:2] == ([], [])
    _put(vid, _scan(5, ACTIVE, {"code": "P0171", "status": "stored"}))
    active, stored, rows = _listed(vid)
    assert active == ["P0420"] and stored == ["P0171"]
    assert rows == []  # they stand in the list again: nothing of them is left in the archive
    page = _page(client, vid)
    assert page.count("Back again") == 1  # the one that is a fault again says so (the one only stored says Only stored)


def _clear(client, vid: int, pk: int, unit: str, expect: int):
    return client.post(f"/v/{slug(vid)}/plugins/{pk}/button/clear_faults", data={"unit": unit, "expect": str(expect), "confirmed": "1"})


def _state(vid: int) -> tuple[dict, list[tuple[str, str]]]:
    """``(the units noted as cleared, (kind, code) of the rows of the lists of the units)``."""
    with db.tx() as conn:
        view = scans.view(conn, vid)
        rows = sorted((r["kind"], r["code"]) for u in view["scan"]["units"] for r in u["aside"]) if view else []
        return scans.cleared(conn, vid), rows


def test_a_cleared_unit_says_so_until_it_is_read_and_what_went_is_resolved(client, monkeypatch):
    vid, pk, sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(2, ACTIVE, "P0171", extra=[{"id": "01", "name": "Brakes", "codes": ["C0035"]}]))
    assert _clear(client, vid, pk, "7E0", 2).status_code == 303 and len(sent) == 1
    pending, rows = _state(vid)
    assert list(pending) == ["7E0"] and rows == []
    with db.tx() as conn:
        scans.discard(conn, vid)  # (the person does not want to wait: the unit still was not read)
    page = _page(client, vid)
    window = _unit_window(page, "7E0")
    assert "Cleared, not read again" in window and "Clearing was sent" in window and "fault codes in memory" not in window
    assert "Cleared, not read again" not in _unit_window(page, "01")
    assert page.count("Cleared, not read again") == 2, "the unit and a chip of the tile of the scan"
    # a report that does not name the unit says nothing about it
    _put(vid, {**_scan(1.5, "C0035", unit="01", name="Brakes"), "partial": True})
    assert list(_state(vid)[0]) == ["7E0"]
    # the unit is read: one code went (also the one only stored), one stays
    _put(vid, {**_scan(0, "P0171"), "partial": True})
    pending, rows = _state(vid)
    assert pending == {} and rows == [("cleared", "P0420")]
    page = _page(client, vid)
    assert "Resolved - cleared" in page and "No longer read" not in page and "Cleared, not read again" not in page
    assert _rows(_unit_window(page, "7E0")) == ["P0171"] and "1 fault code in memory" in page


def test_what_is_only_stored_is_resolved_by_a_clearing_too_and_the_row_can_be_removed(client, monkeypatch):
    vid, pk, _sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(2, ACTIVE, *STORED))
    _clear(client, vid, pk, "7E0", 3)
    _put(vid, _scan(0))
    pending, rows = _state(vid)
    assert pending == {} and rows == [("cleared", "P0171"), ("cleared", "P0300"), ("cleared", "P0420")]
    with db.tx() as conn:
        row = next(r for r in scans.view(conn, vid)["scan"]["units"][0]["aside"] if r["code"] == "P0420")
    client.post(
        f"/v/{slug(vid)}/security/codes",
        data={"action": "delete", "what": "cleared", "unit": "7E0", "code": "P0420", "ts": row["from_ts"]},
    )
    assert _state(vid)[1] == [("cleared", "P0171"), ("cleared", "P0300")]


def test_a_clearing_that_is_refused_or_given_back_leaves_the_unit_as_it_was(client, monkeypatch):
    vid, pk, _sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(2, ACTIVE))
    monkeypatch.setattr(pluginsvc, "call", lambda *_a, **_k: (False, "the car is moving"))
    _clear(client, vid, pk, "7E0", 1)
    assert _state(vid)[0] == {}
    monkeypatch.setattr(pluginsvc, "call", lambda *_a, **_k: (True, ""))
    _clear(client, vid, pk, "7E0", 1)
    with db.tx() as conn:
        assert list(scans.cleared(conn, vid)) == ["7E0"]
        assert scans.withdraw(conn, vid, "clear_faults", "refused")
        assert scans.cleared(conn, vid) == {}
    _clear(client, vid, pk, "7E0", 1)
    with db.tx() as conn:  # (a unit that is never read again is not said to be cleared for ever)
        assert scans.cleared(conn, vid, datetime.now(UTC) + timedelta(days=scans.CLEARED_DAYS + 1)) == {}
    _put(vid, _scan(0))
    assert _state(vid)[1] == [("cleared", "P0420")]


def test_without_a_clearing_a_code_that_is_gone_stays_no_longer_read(env, client):
    from tests.test_web import create_vehicle

    vid = create_vehicle(client)
    _put(vid, _scan(2, ACTIVE))
    _put(vid, _scan(0))
    assert _state(vid)[1] == [("gone", "P0420")]


def test_the_backup_of_a_car_takes_the_cleared_units_and_rows_along(client, monkeypatch):
    vid, pk, _sent = _install(client, monkeypatch, CLEAR_BUTTONS)
    _put(vid, _scan(3, ACTIVE, extra=[{"id": "01", "name": "Brakes", "codes": ["C0035"]}]))
    _clear(client, vid, pk, "7E0", 1)
    _put(vid, {**_scan(1), "partial": True})  # resolved: a row of its own
    _clear(client, vid, pk, "01", 1)  # and one unit that waits to be read
    before = _state(vid)
    assert list(before[0]) == ["01"] and before[1] == [("cleared", "P0420")]
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    assert _restore(client, data).status_code == 303
    with db.tx() as conn:
        copy = conn.execute("SELECT MAX(id) FROM vehicles").fetchone()[0]
    assert copy != vid and _state(copy) == before
