"""Diagnostic scans (scans.py): what a plugin delivers with POST /scan, how the app keeps it, compares it and shows it."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from tests.test_connectors import hdr, setup


@pytest.fixture()
def api(env):
    from carassistant import web

    return TestClient(web.app, client=("172.30.32.2", 1), follow_redirects=False)


def _ts(days_ago: float = 0) -> str:
    return (datetime.now(UTC) - timedelta(days=days_ago, minutes=1)).isoformat(timespec="seconds")


def _scan(days_ago: float = 0, **extra) -> dict:
    return {
        "ts": _ts(days_ago),
        "odometer_km": 52340,
        "units": [
            {
                "id": "01",
                "name": "Engine",
                "codes": [
                    {
                        "code": "p0420",
                        "text": "Catalyst efficiency below limit",
                        "status": "permanent",
                        "count": 3,
                        "freeze": {"rpm": 2100, "coolant_temp_c": 88},
                    },
                    "P0171",
                ],
            },
            {"id": "03", "name": "Brakes", "codes": []},
        ],
        "values": {"battery_12v_v": 12.4, "rpm": 780},
        **extra,
    }


def test_a_scan_is_kept_and_read_back(api):
    token = setup(api)
    assert "scan-report" in api.get("/api/v1", headers=hdr(token)).json()["features"]
    r = api.post(
        "/api/v1/vehicles/1/scan",
        headers=hdr(token),
        json=_scan(),
    )
    assert r.status_code == 200, r.text
    assert r.json()["result"] == "stored" and r.json()["codes"] == 2 and r.json()["units"] == 2
    got = api.get("/api/v1/vehicles/1/scans", headers=hdr(token)).json()["scans"]
    assert len(got) == 1 and got[0]["n_codes"] == 2 and got[0]["source"] == "my-plugin"
    engine = got[0]["units"][0]
    assert [c["code"] for c in engine["codes"]] == ["P0420", "P0171"]  # upper case, the way a diagnostic tool writes it
    assert engine["codes"][0]["status"] == "static" and engine["codes"][0]["freeze"] == {"rpm": 2100.0, "coolant_temp_c": 88.0}
    assert got[0]["values"] == {"battery_12v_v": 12.4, "rpm": 780.0}


def test_the_same_scan_twice_is_kept_once(api):
    token = setup(api)
    body = _scan()
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=body).json()["result"] == "stored"
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=body).json()["result"] == "duplicate"
    assert len(api.get("/api/v1/vehicles/1/scans", headers=hdr(token)).json()["scans"]) == 1


@pytest.mark.parametrize(
    "body",
    [
        {},  # no units
        {"units": []},
        {"units": [{"codes": []}]},  # no id
        {"units": [{"id": "01"}, {"id": "01"}]},  # twice
        {"units": [{"id": "01", "codes": [{"code": "not a code!"}]}]},
        {"units": [{"id": "01", "codes": [{"text": "no code"}]}]},
        {"units": [{"id": "01"}], "ts": "yesterday"},
        {"units": [{"id": "01"}], "odometer_km": -5},
        {"units": [{"id": "01"}], "mystery": 1},
        {"units": [{"id": "01"}], "values": [1, 2]},
    ],
)
def test_a_body_that_is_no_scan_is_refused(api, body):
    token = setup(api)
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=body).status_code == 422


def test_a_clean_scan_has_no_codes_and_the_future_is_cut(api):
    token = setup(api)
    future = (datetime.now(UTC) + timedelta(days=3)).isoformat(timespec="seconds")
    r = api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json={"ts": future, "units": [{"id": "01", "name": "Engine"}]})
    assert r.status_code == 200 and r.json()["codes"] == 0
    scan = api.get("/api/v1/vehicles/1/scans", headers=hdr(token)).json()["scans"][0]
    assert scan["ts"] <= datetime.now(UTC).isoformat(timespec="seconds")  # a clock that runs ahead does not put a scan in the future


def test_the_vin_is_compared_not_stored(api):
    token = setup(api)
    from carassistant import db

    with db.tx() as conn:
        conn.execute("UPDATE vehicles SET vin = 'EXAMPLE1234567890' WHERE id = 1")
    r = api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(vin="OTHER000000000000"))
    assert r.status_code == 409 and r.json()["error"] == "vin_mismatch"
    assert api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(vin="example 12345 67890")).status_code == 200


def test_only_the_newest_scans_are_kept(api):
    from carassistant import db, scans

    api.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "Car", "odometer": "50000"})
    stamps = [_ts(200 - n * 0.1) for n in range(scans.KEEP + 5)]
    with db.tx() as conn:
        for ts in stamps:
            scans.ingest(conn, 1, {"ts": ts, "units": [{"id": "01"}]}, None)
        assert conn.execute("SELECT COUNT(*) FROM vehicle_scans").fetchone()[0] == scans.KEEP
        assert conn.execute("SELECT MIN(ts) FROM vehicle_scans").fetchone()[0] == stamps[5]  # the five oldest are the ones that went


def test_a_scan_is_compared_with_the_one_before(api):
    from carassistant import db, scans

    token = setup(api)
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(days_ago=10))
    later = _scan(days_ago=1)
    later["units"][0]["codes"] = [
        {"code": "P0171", "status": "pending"},
        {"code": "P0300", "text": "Random misfire"},
    ]  # P0420 is gone, P0300 is new
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=later)
    with db.tx() as conn:
        v = scans.view(conn, 1)
    assert v["before"] is not None and v["new"] == 1 and v["same"] == 1
    assert [g["code"] for g in v["gone"]] == ["P0420"] and v["gone"][0]["unit"] == "Engine"
    change = {c["code"]: c["change"] for c in v["scan"]["units"][0]["codes"]}
    assert change == {"P0171": "same", "P0300": "new"}
    assert v["tone"] == "soon"  # nothing permanent is left
    with db.tx() as conn:
        first = scans.view(conn, 1, selected=v["list"][1]["id"])
    assert first["before"] is None and first["new"] == 0 and first["tone"] == "overdue"  # the older scan has a permanent code


def test_the_codes_are_put_in_order_of_what_matters(api):
    from carassistant import db, scans

    with db.tx() as conn:
        api.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "Car", "odometer": "50000"})
        scans.ingest(
            conn,
            1,
            {
                "units": [
                    {
                        "id": "01",
                        "codes": [
                            {"code": "P0001", "status": "stored"},
                            {"code": "P0002", "status": "pending"},
                            {"code": "P0003", "status": "permanent"},
                        ],
                    }
                ]
            },
        )
        unit = scans.view(conn, 1)["scan"]["units"][0]
    assert [c["code"] for c in unit["codes"]] == ["P0003", "P0002"]  # a permanent one first, then the pending one
    assert [(a["code"], a["kind"]) for a in unit["aside"]] == [("P0001", "stored")]  # kept in memory only: no fault now, a row of the list


def test_the_families_of_a_code():
    from carassistant import scans

    assert [scans.family(c) for c in ("P0420", "C0035", "B1000", "U0100", "01234")] == ["powertrain", "chassis", "body", "network", None]


def test_the_security_page_shows_the_scan(api):
    token = setup(api)
    r = api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(days_ago=6))
    assert r.status_code == 200
    later = _scan(days_ago=0.5)
    later["units"][0]["codes"] = [{"code": "P0171", "text": "System too lean"}]
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=later)
    from tests.test_web import slug as slug_of

    slug = slug_of(1)
    page = api.get(f"/v/{slug}/security", follow_redirects=True)
    assert page.status_code == 200
    html = page.text
    assert "Diagnostic scan" in html and "System too lean" in html and "P0171" in html
    assert (
        "1 gone" in html and "P0420" in html and html.count("No longer read") == 1
    )  # the code that is gone: counted on the tile, a row of the list of its unit
    assert "Latest read-out" in html  # (the units are one card: what was read out last)
    assert 'class="dg-sum"' in html and "with faults" in html  # the sum above the units, with a link to every unit that has faults ...
    assert 'id="dg-only"' in html and "Only with faults" in html and "dg-clean" in html  # ... the filter, and the clean units folded
    assert (
        "12.4 V" not in html and "12,4 V" not in html
    )  # the tile of the scan shows no values any more (only what changed and the name of the plugin)
    assert "my-plugin" not in html  # (the tile no longer names the plugin the reading came through: owner's wish)
    older = api.get(f"/v/{slug}/security?scan=1", follow_redirects=True)
    assert older.status_code == 200 and "Catalyst efficiency below limit" in older.text and "Freeze" not in older.text
    assert "Engine speed" in older.text  # the freeze frame of the code has words of its own
    assert api.get(f"/v/{slug}/security?scan=999", follow_redirects=True).status_code == 200  # an unknown scan: the newest


def test_a_scan_is_part_of_the_backup_of_a_car(api):
    import io
    import json
    import zipfile

    from carassistant import db, vehiclebackup

    token = setup(api)
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan())
    with db.tx() as conn:
        raw = vehiclebackup.export(conn, 1)
    data = json.loads(zipfile.ZipFile(io.BytesIO(raw)).read("vehicle.json"))
    rows = data["tables"]["vehicle_scans"]
    assert len(rows) == 1 and rows[0]["n_codes"] == 2 and "P0420" in rows[0]["report"]


def test_the_scan_command_is_in_the_vocabulary():
    from carassistant import addons

    asked, icon = addons.COMMANDS["scan"]
    assert asked is False and icon == "car-wrench"  # it only reads: no question, but the ignition must be on


def test_a_partial_report_keeps_the_units_it_does_not_name(api):
    from carassistant import db, scans

    token = setup(api)
    assert "scan-partial" in api.get("/api/v1", headers=hdr(token)).json()["features"]
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(days_ago=1))
    one = {"ts": _ts(), "partial": True, "units": [{"id": "01", "name": "Engine", "codes": []}]}  # the engine read again: nothing left
    r = api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=one)
    assert r.status_code == 200 and r.json()["result"] == "stored"
    got = api.get("/api/v1/vehicles/1/scans", headers=hdr(token)).json()["scans"][0]
    assert got["partial"] is True and [u["id"] for u in got["units"]] == ["01", "03"]  # the brakes keep their reading, they are not "gone"
    assert got["units"][0]["codes"] == [] and got["units"][1].get("kept") is True
    with db.tx() as conn:
        v = scans.view(conn, 1)
    assert [g["code"] for g in v["gone"]] == ["P0420", "P0171"] or {g["code"] for g in v["gone"]} == {
        "P0420",
        "P0171",
    }  # the faults of the unit read are gone


def test_a_partial_report_of_a_unit_the_scan_before_did_not_have_is_added(api):
    token = setup(api)
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(days_ago=1))
    one = {"ts": _ts(), "partial": True, "units": [{"id": "5F", "name": "Infotainment", "codes": ["B1000"]}]}
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=one)
    got = api.get("/api/v1/vehicles/1/scans", headers=hdr(token)).json()["scans"][0]
    assert [u["id"] for u in got["units"]] == ["01", "03", "5F"]


def test_a_report_without_partial_replaces_everything(api):
    token = setup(api)
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(days_ago=1))
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json={"ts": _ts(), "units": [{"id": "01", "name": "Engine", "codes": []}]})
    got = api.get("/api/v1/vehicles/1/scans", headers=hdr(token)).json()["scans"][0]
    assert [u["id"] for u in got["units"]] == ["01"] and "partial" not in got


def test_the_buttons_know_the_scan_modes_and_the_unit_scan():
    from carassistant import addons

    assert "scan_unit" in addons.PER_UNIT and addons.COMMANDS["scan_unit"][0] is False
    svc = {"entry": "s.py", "routes": [{"prefix": "/x/"}]}
    raw = [
        {"id": "quick", "label": "Quick", "command": "scan", "mode": "quick", "action": "/x/scan"},
        {"id": "full", "label": "Full", "command": "scan", "mode": "bogus", "action": "/x/scan2"},
        {"id": "one", "label": "Read", "command": "scan_unit", "action": "/x/unit"},
    ]
    out = {b["id"]: b for b in addons.clean_buttons(raw, [], svc)}
    assert out["quick"]["mode"] == "quick" and "mode" not in out["full"] and out["one"]["command"] == "scan_unit"


def test_two_numbers_with_one_code_are_one_row_that_says_how_many_entries_it_stands_for():
    from carassistant import scans

    rows = scans._codes(
        [
            {"code": "B1630-02", "num": "112510"},
            {"code": "B1630-02", "num": "112511"},
            {"code": "P0100"},
            {"code": "B1630-02", "num": "112512"},
        ],
        10,
    )
    assert [r["code"] for r in rows] == ["B1630-02", "P0100"]
    assert rows[0]["entries"] == 3 and "entries" not in rows[1]


def test_a_kept_unit_says_when_it_was_really_read_and_the_tile_says_how_many_were_read(api):
    from carassistant import db, scans

    token = setup(api)
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=_scan(days_ago=2))
    api.post(
        "/api/v1/vehicles/1/scan",
        headers=hdr(token),
        json={"ts": _ts(), "partial": True, "units": [{"id": "01", "name": "Engine", "codes": []}]},
    )
    again = {"ts": _ts(), "partial": True, "units": [{"id": "01", "name": "Engine", "codes": ["P0300"]}]}
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=again)  # the next one: unit 03 is still the one of the FIRST scan
    got = api.get("/api/v1/vehicles/1/scans", headers=hdr(token)).json()["scans"]
    brakes = next(u for u in got[0]["units"] if u["id"] == "03")
    first = next(s for s in got if not s.get("partial"))
    assert brakes["kept"] is True and brakes["read_ts"] == first["ts"]  # not the time of the partial report before
    with db.tx() as conn:
        assert scans.view(conn, 1)["scan"]["partial"] is True


def test_a_partial_report_with_fewer_faults_archives_the_missing_ones_and_keeps_the_rest(api):
    from carassistant import db, scans

    token = setup(api)
    three = {"ts": _ts(1), "units": [{"id": "03", "name": "Brakes", "codes": ["C0001", "C0002", "C0003"]}]}
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=three)
    one = {"ts": _ts(), "partial": True, "units": [{"id": "03", "name": "Brakes", "codes": ["C0002"]}]}
    api.post("/api/v1/vehicles/1/scan", headers=hdr(token), json=one)
    with db.tx() as conn:
        v = scans.view(conn, 1)
    assert {g["code"] for g in v["gone"]} == {"C0001", "C0003"}
    assert [c["code"] for u in v["scan"]["units"] for c in u["codes"]] == ["C0002"]
