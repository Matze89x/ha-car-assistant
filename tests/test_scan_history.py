"""The history of a control unit: a fault that is no longer there stays written down (also when it comes back), and the API says what a person put aside."""

from datetime import UTC, datetime, timedelta

from carassistant import db, scans


def _report(n, codes):
    ts = (datetime.now(UTC) - timedelta(hours=10 - n)).isoformat(timespec="seconds")
    return {"ts": ts, "units": [{"id": "01", "name": "Engine", "codes": [{"code": c, "status": "pending"} for c in codes]}]}


def _past(conn):
    return [r["code"] for r in conn.execute("SELECT code FROM done_codes WHERE kind = 'past'").fetchall()]


def _car(conn):
    conn.execute("INSERT INTO vehicles(id, slug, name) VALUES(1, 'car', 'Car')")


def test_what_was_there_stays_written_down_also_when_it_comes_back(env):
    with db.tx() as conn:
        _car(conn)
        for n, codes in ((1, ["P0001"]), (2, []), (3, ["P0001"])):
            scans.ingest(conn, 1, _report(n, codes), "test")
        assert _past(conn) == ["P0001"]
        v = scans.view(conn, 1)
        assert [c["code"] for c in v["scan"]["units"][0]["codes"]] == ["P0001"]  # open again
        rows = v["scan"]["units"][0]["aside"]
        assert [(r["kind"], r["code"]) for r in rows] == [("gone", "P0001")]  # once, and it stays
        scans.delete_entry(conn, 1, "gone", "01", "P0001", ts=rows[0]["from_ts"])
        assert scans.view(conn, 1)["scan"]["units"][0]["aside"] == []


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
        assert [r["undo"] for r in engine["aside"] if r["kind"] == "done"] == [False]  # open again: nothing to undo
