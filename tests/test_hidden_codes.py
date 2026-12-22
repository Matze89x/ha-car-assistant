import json
from datetime import UTC, datetime, timedelta

from carassistant import scans


def _rows(conn, vehicle, kind=None, unit="17"):
    view = scans.view(conn, vehicle)
    rows = [r for u in view["scan"]["units"] if u["id"] == unit for r in u["aside"]] + view["others"]
    return [r for r in rows if kind in (None, r["kind"])]


def _scan(conn, vehicle, minutes_ago, *codes):
    ts = (datetime.now(UTC) - timedelta(minutes=minutes_ago)).isoformat(timespec="seconds")
    units = [{"id": "17", "name": "Instruments", "codes": [{"code": c, "status": s} for c, s in codes]}]
    conn.execute(
        "INSERT INTO vehicle_scans(vehicle_id, ts, n_units, n_codes, report) VALUES(?,?,1,?,?)",
        (vehicle, ts, len(codes), json.dumps({"units": units})),
    )


def test_hidden_for_good_never_counts_again(client, conn, vehicle):
    _scan(conn, vehicle, 60, ("U0100", "sporadic"))
    assert scans.hide(conn, vehicle, "17", "U0100") and not scans.hide(conn, vehicle, "17", "P9999")
    _scan(conn, vehicle, 1, ("U0100", "static"), ("P0420", "static"))
    assert scans.attention(conn, vehicle)["n"] == 1 and [c["code"] for c in scans.fresh(conn, vehicle)] == ["P0420"]
    assert [(r["code"], r["kind"]) for r in _rows(conn, vehicle)] == [("U0100", "hidden")]  # once, whatever came after
    assert scans.view(conn, vehicle)["scan"]["units"][0]["n_all"] == 2  # clearing the unit clears both
    scans.unhide(conn, vehicle, "17", "U0100")
    assert scans.attention(conn, vehicle)["n"] == 2 and _rows(conn, vehicle) == []


def test_deleting_a_hidden_code_lets_it_count_again(client, conn, vehicle):
    _scan(conn, vehicle, 1, ("U0100", "sporadic"))
    scans.hide(conn, vehicle, "17", "U0100")
    scans.delete_entry(conn, vehicle, "hidden", "17", "U0100")
    assert scans.attention(conn, vehicle)["n"] == 1 and _rows(conn, vehicle) == []
    assert scans.hide(conn, vehicle, "17", "U0100") and not scans.has_open(conn, vehicle)  # and it can be hidden again


def test_done_is_this_occurrence_only_and_entries_are_never_merged(client, conn, vehicle):
    _scan(conn, vehicle, 60, ("U0100", "sporadic"))
    assert scans.mark_done(conn, vehicle, "17", "U0100")
    scans.mark_done(conn, vehicle, "17", "U0100")  # twice pressed: one entry
    assert not scans.has_open(conn, vehicle) and len(_rows(conn, vehicle, "done")) == 1
    _scan(conn, vehicle, 30, ("U0100", "sporadic"))  # it comes again: new, the old entry stays
    assert scans.attention(conn, vehicle)["n"] == 1
    assert [c["code"] for c in scans.fresh(conn, vehicle)] == ["U0100"]
    assert scans.mark_done(conn, vehicle, "17", "U0100")
    assert len(_rows(conn, vehicle, "done")) == 2
    scans.undo_done(conn, vehicle, _rows(conn, vehicle, "done")[0]["id"])
    assert scans.attention(conn, vehicle)["n"] == 1 and len(_rows(conn, vehicle, "done")) == 1


def test_a_deleted_done_entry_stays_dealt_with(client, conn, vehicle):
    _scan(conn, vehicle, 1, ("U0100", "sporadic"))
    scans.mark_done(conn, vehicle, "17", "U0100")
    scans.delete_entry(conn, vehicle, "done", "17", "U0100", _rows(conn, vehicle)[0]["id"])
    assert _rows(conn, vehicle) == [] and not scans.has_open(conn, vehicle)
    _scan(conn, vehicle, 0, ("U0100", "sporadic"))
    assert scans.attention(conn, vehicle)["n"] == 1  # read again: new as always


def test_a_code_that_is_gone_is_listed_each_time_and_can_be_deleted_one_by_one(client, conn, vehicle):
    for minutes, codes in ((50, [("U0100", "sporadic")]), (40, []), (30, [("U0100", "sporadic")]), (20, [])):
        _scan(conn, vehicle, minutes, *codes)
    rows = _rows(conn, vehicle)
    assert [(r["code"], r["kind"]) for r in rows] == [("U0100", "gone"), ("U0100", "gone")]
    scans.delete_entry(conn, vehicle, "gone", "17", "U0100", ts=rows[0]["from_ts"])
    assert [r["from_ts"] for r in _rows(conn, vehicle)] == [rows[1]["from_ts"]]
    scans.delete_entry(conn, vehicle, "gone", "17", "U0100", ts=rows[1]["from_ts"])
    assert _rows(conn, vehicle) == []


def test_marked_done_and_then_gone_is_one_row(client, conn, vehicle):
    _scan(conn, vehicle, 60, ("U0100", "sporadic"))
    scans.mark_done(conn, vehicle, "17", "U0100")
    _scan(conn, vehicle, 30)
    assert [r["kind"] for r in _rows(conn, vehicle)] == ["done"]


def test_marked_done_then_hidden_keeps_its_history(client, conn, vehicle):
    _scan(conn, vehicle, 60, ("U0100", "sporadic"))
    scans.mark_done(conn, vehicle, "17", "U0100")
    _scan(conn, vehicle, 30, ("U0100", "sporadic"))
    scans.hide(conn, vehicle, "17", "U0100")
    assert [r["kind"] for r in _rows(conn, vehicle)] == ["done", "hidden"]  # the history entry stays
    scans.unhide(conn, vehicle, "17", "U0100")
    assert [r["kind"] for r in _rows(conn, vehicle)] == ["done"] and scans.has_open(conn, vehicle)


def test_a_code_only_in_memory_has_a_row_that_can_be_deleted(client, conn, vehicle):
    _scan(conn, vehicle, 1, ("U0100", "stored"))
    assert [r["kind"] for r in _rows(conn, vehicle)] == ["stored"]
    scans.delete_entry(conn, vehicle, "stored", "17", "U0100")
    assert _rows(conn, vehicle) == []
    _scan(conn, vehicle, 0, ("U0100", "sporadic"))
    assert scans.attention(conn, vehicle)["n"] == 1  # a real fault is never swallowed by that


def test_a_unit_that_did_not_answer_has_lost_nothing(client, conn, vehicle):
    _scan(conn, vehicle, 60, ("U0100", "sporadic"))
    ts = datetime.now(UTC).isoformat(timespec="seconds")
    conn.execute(
        "INSERT INTO vehicle_scans(vehicle_id, ts, n_units, n_codes, report) VALUES(?,?,1,0,?)",
        (vehicle, ts, json.dumps({"units": [{"id": "01", "codes": []}]})),
    )
    assert scans.view(conn, vehicle)["others"] == []


def test_the_page_marks_hides_deletes_and_brings_back(client, conn, vehicle):
    _scan(conn, vehicle, 1, ("U0100", "sporadic"))
    conn.commit()
    slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vehicle,)).fetchone()["slug"] or vehicle
    send = {"unit": "17", "code": "U0100"}

    def post(**data):
        client.post(f"/v/{slug}/security/codes", data={**send, **data})
        return client.get(f"/v/{slug}/security?tab=diagnosis").text

    page = post(action="done")
    assert 'name="action" value="undo"' in page and 'name="action" value="delete"' in page
    entry = conn.execute("SELECT id FROM done_codes").fetchone()[0]
    post(action="delete", what="done", entry=entry)
    assert conn.execute("SELECT kind FROM done_codes").fetchone()[0] == "hushed"
    conn.execute("DELETE FROM done_codes")
    conn.commit()
    assert 'name="action" value="show"' in post(action="hide")
    post(action="delete", what="hidden")
    assert conn.execute("SELECT COUNT(*) FROM hidden_codes").fetchone()[0] == 0
    post(action="hide")
    post(action="show")
    assert conn.execute("SELECT COUNT(*) FROM hidden_codes").fetchone()[0] == 0


def test_the_real_names_are_kept_and_the_unit_data_is_open(client, conn, vehicle):
    unit = {"id": "01", "name": "Engine", "info": {"part_number": "EX-1"}, "codes": []}
    conn.execute(
        "INSERT INTO vehicle_scans(vehicle_id, ts, n_units, n_codes, report) VALUES(?,?,1,0,?)",
        (vehicle, datetime.now(UTC).isoformat(timespec="seconds"), json.dumps({"units": [unit]})),
    )
    conn.commit()
    slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vehicle,)).fetchone()["slug"] or vehicle
    page = client.get(f"/v/{slug}/security?tab=diagnosis").text
    assert '<details class="sub-card dg-unit dg-clean" id="unit-' in page and "EX-1" in page


def test_a_long_history_never_pushes_a_hidden_code_off_the_list(client, conn, vehicle, monkeypatch):
    monkeypatch.setattr(scans, "DONE_MAX", 2)
    _scan(conn, vehicle, 90, ("U0100", "sporadic"))
    scans.hide(conn, vehicle, "17", "U0100")
    for minutes in (80, 60, 40, 20):
        _scan(conn, vehicle, minutes, ("P0420", "static"))
        _scan(conn, vehicle, minutes - 10)
    assert [r["kind"] for r in _rows(conn, vehicle)] == ["gone", "gone", "hidden"]


def test_a_scan_without_the_unit_does_not_lose_the_history(client, conn, vehicle):
    _scan(conn, vehicle, 60, ("U0100", "sporadic"))
    ts = (datetime.now(UTC) - timedelta(minutes=40)).isoformat(timespec="seconds")
    conn.execute(
        "INSERT INTO vehicle_scans(vehicle_id, ts, n_units, n_codes, report) VALUES(?,?,1,0,?)",
        (vehicle, ts, json.dumps({"units": [{"id": "01", "codes": []}]})),
    )
    _scan(conn, vehicle, 20)
    assert [(r["code"], r["kind"]) for r in _rows(conn, vehicle)] == [("U0100", "gone")]


def test_a_deleted_memory_row_returns_after_the_fault_was_back(client, conn, vehicle):
    _scan(conn, vehicle, 60, ("U0100", "stored"))
    row = _rows(conn, vehicle)[0]
    scans.delete_entry(conn, vehicle, "stored", "17", "U0100", ts=row["from_ts"])
    _scan(conn, vehicle, 50, ("U0100", "stored"))
    assert _rows(conn, vehicle) == []  # still only in memory: stays deleted
    _scan(conn, vehicle, 40, ("U0100", "sporadic"))
    _scan(conn, vehicle, 30, ("U0100", "stored"))
    assert "stored" in [r["kind"] for r in _rows(conn, vehicle)]
