"""The end of a contract among the dates (migration 86): an insurance, a leasing, a financing and a rent can keep an appointment for the end of their contract (the
last day to give notice, for an insurance that names it). The appointment follows the cost; the reminders tell it two months and one month ahead."""

from datetime import UTC, date, datetime, timedelta

from tests.test_web import create_vehicle, slug

from carassistant import db, entities, i18n, notify, summary


def _end(days: int) -> str:
    return (date.today() + timedelta(days=days)).isoformat()


def _lease(url, client, end, **extra):
    data = {
        "title": "Car lease",
        "cost_kind": "leasing",
        "cost": "299",
        "every": "month",
        "start_date": "2026-02-01",
        "lease_end": end,
        **extra,
    }
    assert client.post(url, data=data).status_code in (200, 303)


def _appointments(vid):
    with db.tx() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM appointments WHERE vehicle_id = ? ORDER BY id", (vid,))]


def test_a_leasing_keeps_an_appointment_for_the_end_of_its_contract(client):
    vid = create_vehicle(client, "End Car")
    url = f"/v/{slug(vid)}/e/fixed"
    assert 'name="remind"' in client.get(url).text and "Remind me of the end of the contract" in client.get(url).text
    _lease(url, client, _end(400), remind="1")
    got = _appointments(vid)
    assert len(got) == 1 and got[0]["kind"] == "contract" and got[0]["due_date"] == _end(400) and got[0]["done"] == 0
    assert got[0]["title"] == "End of the contract: Car lease" and got[0]["fixed_id"] is not None
    assert "End of the contract: Car lease" in client.get(f"/v/{slug(vid)}/e/appointments").text  # (and it is on the page of the dates)
    fixed_id = got[0]["fixed_id"]
    # a new end: the appointment follows; a done one that gets a new day is open again
    with db.tx() as conn:
        conn.execute("UPDATE appointments SET done = 1 WHERE id = ?", (got[0]["id"],))
    _post = {
        "title": "Car lease",
        "cost_kind": "leasing",
        "cost": "299",
        "every": "month",
        "start_date": "2026-02-01",
        "lease_end": _end(500),
        "remind": "1",
    }
    assert client.post(f"{url}/{fixed_id}", data=_post).status_code in (200, 303)
    got = _appointments(vid)
    assert len(got) == 1 and got[0]["due_date"] == _end(500) and got[0]["done"] == 0
    # the switch off: the appointment goes
    assert client.post(f"{url}/{fixed_id}", data={k: v for k, v in _post.items() if k != "remind"}).status_code in (200, 303)
    assert _appointments(vid) == []
    # on again, then the cost is deleted: the appointment goes with it
    assert client.post(f"{url}/{fixed_id}", data=_post).status_code in (200, 303)
    assert len(_appointments(vid)) == 1
    client.post(f"{url}/{fixed_id}/delete")
    assert _appointments(vid) == []


def test_deleting_a_contract_takes_its_appointment_with_it_even_a_done_one(client):
    """Owner 2026-12-06: what is deleted is deleted completely, not half - a DONE appointment of the end of the contract must not stay behind as a leftover of a
    contract that is gone (an appointment that has nothing to do with a contract is not touched)."""
    vid = create_vehicle(client, "Done Car")
    url = f"/v/{slug(vid)}/e/fixed"
    _lease(url, client, _end(400), remind="1")
    got = _appointments(vid)
    assert len(got) == 1
    fixed_id = got[0]["fixed_id"]
    with db.tx() as conn:
        conn.execute("UPDATE appointments SET done = 1 WHERE id = ?", (got[0]["id"],))  # the person has dealt with it: done
        conn.execute("INSERT INTO appointments(vehicle_id, kind, title, due_date) VALUES (?, 'other', 'Own date', ?)", (vid, _end(30)))
    client.post(f"{url}/{fixed_id}/delete")
    left = _appointments(vid)
    assert [a["title"] for a in left] == ["Own date"]  # the contract's date went, done or not; the person's own date stays


def test_no_appointment_without_the_switch_without_an_end_or_for_a_day_that_has_passed(client):
    vid = create_vehicle(client, "No End Car")
    url = f"/v/{slug(vid)}/e/fixed"
    _lease(url, client, _end(400))  # no switch
    _lease(url, client, "", remind="1")  # no end
    _lease(url, client, _end(-5), remind="1")  # an end that is over
    client.post(
        url,
        data={
            "title": "Tax",
            "cost_kind": "tax",
            "cost": "100",
            "every": "year",
            "start_date": "2026-03-01",
            "remind": "1",
            "lease_end": _end(400),
        },
    )
    assert _appointments(vid) == []
    with db.tx() as conn:
        tax = conn.execute("SELECT remind, lease_end FROM fixed_costs WHERE cost_kind = 'tax'").fetchone()
    assert tuple(tax) == (0, None)  # (a tax has no contract: nothing of it is kept)


def test_an_insurance_keeps_the_last_day_to_give_notice(client):
    vid = create_vehicle(client, "Insurance End Car")
    url = f"/v/{slug(vid)}/e/fixed"
    end = _end(300)
    data = {
        "title": "Insurance",
        "cost_kind": "insurance",
        "cost": "50",
        "every": "month",
        "start_date": "2026-01-01",
        "contract_end": end,
        "notice_months": "1",
        "remind": "1",
    }
    assert client.post(url, data=data).status_code in (200, 303)
    got = _appointments(vid)
    assert len(got) == 1 and got[0]["title"] == "Last day to give notice: Insurance"
    assert got[0]["due_date"] == entities.cancel_by({"contract_end": end, "notice_months": 1})
    assert got[0]["due_date"] < end


def test_the_end_of_a_contract_is_coming_two_months_ahead_and_told_two_months_and_one_month_ahead(client, monkeypatch):
    vid = create_vehicle(client, "Remind Car")
    url = f"/v/{slug(vid)}/e/fixed"
    _lease(url, client, _end(100), remind="1")
    with db.tx() as conn:  # an ordinary date at the same distance is not coming yet
        conn.execute("INSERT INTO appointments(vehicle_id, kind, title, due_date) VALUES(?, 'other', 'Something', ?)", (vid, _end(100)))
    end = date.fromisoformat(_end(100))

    def told(days_before):
        monkeypatch.setattr(summary, "today", lambda: end - timedelta(days=days_before))
        with db.tx() as conn:
            vehicle = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vid,)).fetchone()
            _lines, keys, _pages = notify._lines_for(conn, vehicle, {"appointment"}, datetime.now(UTC), "u1", i18n.translator("en"))
        return sorted(k.split(":")[-1] for k in keys if f":{vid}:" in k)

    assert told(70) == []  # more than two months ahead: nothing
    assert told(61) == ["soon"] and told(45) == ["soon"]  # two months ahead (and not the ordinary date)
    assert told(31) == ["near"]  # one month ahead: told once more (the ordinary date is not coming yet)
    assert told(10) == ["near", "soon"]  # (now it is: a month ahead is what an ordinary date has)
    assert told(0) == ["day", "day"]  # (the day itself: both)
    monkeypatch.setattr(summary, "today", lambda: end - timedelta(days=60))
    with db.tx() as conn:
        status = {
            r["title"]: summary.appointment_due(r).status for r in conn.execute("SELECT * FROM appointments WHERE vehicle_id = ?", (vid,))
        }
    assert status == {"End of the contract: Car lease": "soon", "Something": "ok"}


def test_a_backup_keeps_the_link_between_the_cost_and_its_appointment(client):
    from carassistant import vehiclebackup  # noqa: F401  (the restore remaps fixed_id: see test_vehicle_backup for the round trip)

    vid = create_vehicle(client, "Backup End Car")
    _lease(f"/v/{slug(vid)}/e/fixed", client, _end(400), remind="1")
    with db.tx() as conn:
        row = conn.execute(
            "SELECT a.fixed_id, f.id FROM appointments a JOIN fixed_costs f ON f.id = a.fixed_id WHERE a.vehicle_id = ?", (vid,)
        ).fetchone()
    assert row is not None and row[0] == row[1]
