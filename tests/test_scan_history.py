"""The archive of a control unit: ONE row for each fault that is not there any more - no history is collected; a fault that is read again leaves it and stands in
the list, marked as back. And the API says what a person put aside."""

from datetime import UTC, datetime, timedelta

from carassistant import db, scans


def _report(n, codes):
    ts = (datetime.now(UTC) - timedelta(hours=10 - n)).isoformat(timespec="seconds")
    return {"ts": ts, "units": [{"id": "01", "name": "Engine", "codes": [{"code": c, "status": "pending"} for c in codes]}]}


def _past(conn):
    return [r["code"] for r in conn.execute("SELECT code FROM done_codes WHERE kind = 'past'").fetchall()]


def _car(conn):
    conn.execute("INSERT INTO vehicles(id, slug, name) VALUES(1, 'car', 'Car')")


def test_a_fault_stands_in_the_list_or_once_in_the_archive_never_twice_and_no_history_is_kept(env):
    with db.tx() as conn:
        _car(conn)
        for n, codes in ((1, ["P0001"]), (2, []), (3, ["P0001"])):
            scans.ingest(conn, 1, _report(n, codes), "test")
        assert _past(conn) == ["P0001"]
        v = scans.view(conn, 1)
        assert [c["code"] for c in v["scan"]["units"][0]["codes"]] == ["P0001"]  # open again
        assert v["scan"]["units"][0]["aside"] == []  # not twice: it stands in the list, not in the archive too
        assert v["scan"]["units"][0]["codes"][0]["back"]  # and it says that it was gone before
        scans.ingest(conn, 1, _report(4, []), "test")
        rows = scans.view(conn, 1)["scan"]["units"][0]["aside"]
        assert [(r["kind"], r["code"]) for r in rows] == [("gone", "P0001")]  # gone again: ONE row, not one for every time
        assert _past(conn) == ["P0001"]  # also in the store: the older one made way
        scans.delete_entry(conn, 1, "gone", "01", "P0001", ts=rows[0]["from_ts"])
        assert scans.view(conn, 1)["scan"]["units"][0]["aside"] == []  # removed: no older time of the same fault shows up instead


def test_the_api_says_what_was_put_aside_and_counts_the_open_ones(env):
    with db.tx() as conn:
        _car(conn)
        scans.ingest(conn, 1, _report(1, ["P0001", "P0002"]), "test")
        scans.hide(conn, 1, "01", "P0001")
        got = scans.with_aside(conn, 1, scans.read(conn, 1, 1))[0]
        assert got["n_open"] == 1 and got["n_codes"] == 2
        assert {c["code"]: c.get("aside") for c in got["units"][0]["codes"]} == {"P0001": "hidden", "P0002": None}
        scans.unhide(conn, 1, "01", "P0001")
        assert scans.with_aside(conn, 1, scans.read(conn, 1, 1))[0]["n_open"] == 2  # shown again: it counts again


def test_every_place_counts_only_the_open_faults(env):
    from carassistant import mcp_ops

    def counts(conn):
        attention = scans.attention(conn, 1)
        return (
            attention["n"] if attention else 0,  # Home tile
            int(scans.has_open(conn, 1)),  # the dot on the tab
            scans.view(conn, 1)["scan"]["n_codes"],  # Security: Overview and Diagnosis
            scans.with_aside(conn, 1, scans.read(conn, 1, 1))[0]["n_open"],  # Plugin API
            mcp_ops._scan_rows(conn, 1, 5, 0)[0][0]["n_open"],  # assistant
        )

    with db.tx() as conn:
        _car(conn)
        scans.ingest(conn, 1, _report(9, ["P0001", "P0002"]), "test")
        assert counts(conn) == (2, 1, 2, 2, 2)
        scans.hide(conn, 1, "01", "P0001")
        scans.mark_done(conn, 1, "01", "P0002")
        assert counts(conn) == (0, 0, 0, 0, 0)
        scans.unhide(conn, 1, "01", "P0001")
        assert counts(conn) == (1, 1, 1, 1, 1)


def test_a_done_fault_stays_done_when_another_unit_is_read_alone(env):
    with db.tx() as conn:
        _car(conn)
        scans.ingest(conn, 1, _report(1, ["P0001"]), "test")
        scans.mark_done(conn, 1, "01", "P0001")
        other = _report(2, [])
        other["partial"], other["units"] = True, [{"id": "02", "name": "Gearbox", "codes": []}]
        scans.ingest(conn, 1, other, "test")
        assert scans.with_aside(conn, 1, scans.read(conn, 1, 1))[0]["n_open"] == 0  # unit 01 was not read again
        scans.ingest(conn, 1, _report(3, ["P0001"]), "test")
        got = scans.view(conn, 1)["scan"]["units"]
        engine = next(u for u in got if u["id"] == "01")
        assert [c["code"] for c in engine["codes"]] == ["P0001"] and engine["codes"][0]["back"]  # read again: it is back in the list ...
        assert engine["aside"] == []  # ... and nowhere else


def test_a_fault_marked_done_waits_in_the_archive_until_it_is_read_again(env):
    with db.tx() as conn:
        _car(conn)
        scans.ingest(conn, 1, _report(1, ["P0001"]), "test")
        scans.mark_done(conn, 1, "01", "P0001")
        unit = scans.view(conn, 1)["scan"]["units"][0]
        assert unit["codes"] == [] and [(r["kind"], r["undo"]) for r in unit["aside"]] == [("done", True)]
        scans.ingest(conn, 1, _report(2, []), "test")  # not there: it stays where the person put it
        unit = scans.view(conn, 1)["scan"]["units"][0]
        assert [(r["kind"], r["code"]) for r in unit["aside"]] == [("done", "P0001")]
        scans.ingest(conn, 1, _report(3, ["P0001", "P0002"]), "test")
        unit = scans.view(conn, 1)["scan"]["units"][0]
        assert {c["code"]: c["back"] for c in unit["codes"]} == {"P0001": True, "P0002": False} and unit["aside"] == []
        scans.ingest(conn, 1, _report(4, ["P0002"]), "test")  # gone by itself now: that is what happened LAST
        unit = scans.view(conn, 1)["scan"]["units"][0]
        assert [(r["kind"], r["code"]) for r in unit["aside"]] == [("gone", "P0001")]
        assert conn.execute("SELECT COUNT(*) FROM done_codes WHERE code = 'P0001' AND kind != 'done'").fetchone()[0] == 1


def test_a_hidden_fault_stands_once_in_the_archive_whatever_happened_before(env):
    with db.tx() as conn:
        _car(conn)
        for n, codes in ((1, ["P0001"]), (2, []), (3, ["P0001"])):
            scans.ingest(conn, 1, _report(n, codes), "test")
        scans.hide(conn, 1, "01", "P0001")
        unit = scans.view(conn, 1)["scan"]["units"][0]
        assert unit["codes"] == [] and [(r["kind"], r["code"]) for r in unit["aside"]] == [("hidden", "P0001")]


def _only_gearbox(n):
    """A partial report: unit 02 was read, unit 01 was not."""
    report = _report(n, [])
    report["partial"], report["units"] = True, [{"id": "02", "name": "Gearbox", "codes": []}]
    return report


def _engine_rows(conn):
    view = scans.view(conn, 1)
    return [(r["kind"], r["code"]) for u in view["scan"]["units"] if u["id"] == "01" for r in u["aside"]] + [
        (r["kind"], r["code"]) for r in view["others"]
    ]


def test_a_partial_report_in_between_does_not_turn_done_into_gone(env):
    with db.tx() as conn:
        _car(conn)
        scans.ingest(conn, 1, _report(1, ["P0001"]), "test")
        scans.mark_done(conn, 1, "01", "P0001")
        scans.ingest(conn, 1, _only_gearbox(2), "test")
        scans.ingest(conn, 1, _report(3, []), "test")
        assert _engine_rows(conn) == [("done", "P0001")]
        scans.delete_entry(conn, 1, "done", "01", "P0001", entry_id=scans.view(conn, 1)["scan"]["units"][0]["aside"][0]["id"])
        scans.ingest(conn, 1, _only_gearbox(4), "test")
        scans.ingest(conn, 1, _report(5, []), "test")
        assert _engine_rows(conn) == []  # removed from the archive: it does not come back as gone


def test_what_a_person_marked_still_covers_its_own_scan_after_the_fault_came_and_went(env):
    with db.tx() as conn:
        _car(conn)
        scans.ingest(conn, 1, _report(1, ["P0001"]), "test")
        scans.mark_done(conn, 1, "01", "P0001")
        scans.ingest(conn, 1, _report(2, ["P0001"]), "test")
        scans.ingest(conn, 1, _report(3, []), "test")
        assert _engine_rows(conn) == [("gone", "P0001")]
        assert [s["n_open"] for s in scans.with_aside(conn, 1, scans.read(conn, 1, 3))] == [0, 1, 0]


def test_done_pressed_on_an_earlier_scan_of_a_fault_that_has_gone_shows_as_done(env):
    with db.tx() as conn:
        _car(conn)
        for n, codes in ((1, ["P0001"]), (2, ["P0001"]), (3, [])):
            scans.ingest(conn, 1, _report(n, codes), "test")
        first = scans.read(conn, 1, 3)[2]["id"]
        assert scans.mark_done(conn, 1, "01", "P0001", first)
        assert _engine_rows(conn) == [("done", "P0001")]


def test_a_fault_that_came_back_is_not_gone_when_its_unit_does_not_answer(env):
    with db.tx() as conn:
        _car(conn)
        for n, codes in ((1, ["P0001"]), (2, []), (3, ["P0001"])):
            scans.ingest(conn, 1, _report(n, codes), "test")
        full = _report(4, [])
        full["units"] = [{"id": "02", "name": "Gearbox", "codes": []}]
        scans.ingest(conn, 1, full, "test")
        assert _engine_rows(conn) == []
