"""Restoring one car loses nothing it could keep (docs/backup.md): the parts a file leaves out, the conversions, the reminders and their plan, the packages the
car has and the interfaces they take, the file of a paper, the plugin of the fault list."""

import html
import io
import json
import re
import zipfile

import pytest
from tests.test_plan_editable import PKG as PLAN
from tests.test_plan_editable import _refuel, _save, _the_future
from tests.test_vehicle_backup import _restore

from carassistant import (
    addons,
    config,
    db,
    docfiles,
    faultcatalog,
    i18n,
    manual,
    reminders,
    routes,
    transform,
    vehiclebackup,
)

PLUGIN = {
    "id": "keep-plugin",
    "kind": "plugin",
    "name": "Keep",
    "version": "1",
    "claims": ["fuel_level_pct"],
    "settings": [{"key": "mode", "label": "Mode"}],
}
RULES = {"fuel_level_pct": "value * 100"}
FAULTS = {"version": "1", "entries": [{"unit": "01", "num": "12AB34", "code": "B0001-00", "en": "Example"}]}


def _car(client, name="Keep Car"):
    client.post("/vehicles", data={"fuel2_type": "", "name": name, "fuel_type": "petrol"})
    with db.tx() as conn:
        return conn.execute("SELECT id FROM vehicles WHERE name = ?", (name,)).fetchone()["id"]


def _plugin(conn, vid, manifest=PLUGIN):
    """A plugin on the car, set up, with its conversions and a token."""
    pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()))
    token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    conn.execute("UPDATE vehicle_addons SET status = 'configured', settings = ? WHERE id = ?", (json.dumps({"mode": "eco"}), pk))
    transform.save(conn, pk, RULES)
    return pk, token


def _doc(data):
    return json.loads(zipfile.ZipFile(io.BytesIO(data)).read("vehicle.json"))


def _with(data, change):
    """A copy of the backup file with its data changed by ``change``."""
    doc = _doc(data)
    change(doc)
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(data)) as old, zipfile.ZipFile(out, "w") as z:
        for name in old.namelist():
            z.writestr(name, json.dumps(doc) if name == "vehicle.json" else old.read(name))
    return out.getvalue()


# ------------------------------------------------------------------ Replace keeps what the file leaves out


def _add(vid, mark):
    """One more of everything that belongs to a part of a backup."""
    with db.tx() as conn:
        conn.execute("INSERT OR REPLACE INTO manuals(vehicle_id, title, images) VALUES(?, 'Manual', 1)", (vid,))
        conn.execute("INSERT INTO manual_chapters(vehicle_id, title) VALUES(?, ?)", (vid, mark))
        conn.execute("INSERT INTO manual_pages(vehicle_id, page, text) VALUES(?, ?, ?)", (vid, len(mark), mark))
        manual.folder(vid).mkdir(parents=True, exist_ok=True)
        (manual.folder(vid) / f"{len(mark):04d}.png").write_bytes(mark.encode())
        for day in ("2026-03-01", "2026-03-02"):  # one drive with its points as rows, one with a packed route
            trip = conn.execute("INSERT INTO trips(vehicle_id, date, start_place) VALUES(?, ?, ?)", (vid, day, mark)).lastrowid
            for seq in range(3):
                conn.execute(
                    "INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)", (trip, seq, 50.0, 8.0, f"{day}T10:00:0{seq}")
                )
        conn.execute("INSERT INTO trip_summaries(vehicle_id, ts) VALUES(?, ?)", (vid, mark))
        conn.execute("INSERT INTO vehicle_track(vehicle_id, ts, lat, lon, trip_id) VALUES(?, ?, 50, 8, ?)", (vid, mark, trip))
        conn.execute("INSERT INTO vehicle_events(vehicle_id, ts, type) VALUES(?, ?, 'door')", (vid, mark))
        conn.execute(
            "INSERT INTO vehicle_messages(vehicle_id, code, first_seen, since, last_seen) VALUES(?, ?, '2026', '2026', '2026')", (vid, mark)
        )
        conn.execute(
            "INSERT INTO signal_history(vehicle_id, addon_id, direction, name, ts) VALUES(?, 'keep-plugin', 'set', 'fuel_level_pct', ?)",
            (vid, mark),
        )
        conn.execute("INSERT INTO vehicle_scans(vehicle_id, ts, report) VALUES(?, ?, '{}')", (vid, mark))
        conn.execute(
            "INSERT INTO plugin_usage(vehicle_id, addon_id, method, endpoint, last_seen) VALUES(?, 'keep-plugin', 'POST', ?, ?)",
            (vid, mark, mark),
        )
        conn.execute("INSERT INTO scan_requests(vehicle_id, requested_at) VALUES(?, ?)", (vid, mark))
        db.set_setting(conn, f"charge.home_price.{vid}", mark)
        conn.execute(
            "INSERT INTO module_rows(vehicle_id, addon_id, page, sort, data, created_at) VALUES(?, 'keep-plugin', 'notes', 0, ?, '2026')",
            (vid, json.dumps({"text": mark})),
        )
    with db.tx() as conn:  # (in a transaction of its own)
        assert routes.pack_trip(conn, trip)


def _held(vid):
    """What the car holds, part by part, without the row numbers (they change)."""
    with db.tx() as conn:

        def rows(table, columns):
            return sorted(tuple(r) for r in conn.execute(f"SELECT {columns} FROM {table} WHERE vehicle_id = ?", (vid,)))

        trips = conn.execute("SELECT id, date, start_place FROM trips WHERE vehicle_id = ?", (vid,)).fetchall()
        points = routes.points_many(conn, [t["id"] for t in trips])
        folder = manual.folder(vid)
        installed = conn.execute("SELECT id, addon_id, status, settings FROM vehicle_addons WHERE vehicle_id = ?", (vid,)).fetchall()
        return {
            "manual": (
                rows("manual_chapters", "title"),
                rows("manual_pages", "text"),
                sorted((p.name, p.read_bytes()) for p in folder.iterdir()) if folder.is_dir() else [],
            ),
            "trips": (
                sorted((t["date"], t["start_place"], len(points.get(t["id"], []))) for t in trips),
                rows("trip_summaries", "ts"),
                sorted(
                    tuple(r)
                    for r in conn.execute(
                        "SELECT v.ts, t.date FROM vehicle_track v LEFT JOIN trips t ON t.id = v.trip_id WHERE v.vehicle_id = ?", (vid,)
                    )
                ),
            ),
            "history": (
                rows("vehicle_events", "ts"),
                rows("vehicle_messages", "code"),
                rows("signal_history", "ts"),
                rows("vehicle_scans", "ts"),
                rows("plugin_usage", "endpoint"),
                rows("scan_requests", "requested_at"),
            ),
            "settings": sorted(tuple(r) for r in conn.execute("SELECT value FROM settings WHERE key = ?", (f"charge.home_price.{vid}",))),
            "plugins": (
                [(a["addon_id"], a["status"], json.loads(a["settings"]), transform.read(conn, a["id"])) for a in installed],
                rows("api_tokens", "token_hash"),
                rows("field_claims", "field"),
                rows("module_rows", "addon_id, page, data"),
            ),
        }


@pytest.mark.parametrize("off", [*[(p,) for p in vehiclebackup.PARTS], vehiclebackup.PARTS], ids=[*vehiclebackup.PARTS, "all"])
def test_replace_keeps_every_part_the_file_leaves_out(client, off):
    vid = _car(client)
    with db.tx() as conn:
        _plugin(conn, vid)
    _add(vid, "old")
    data = client.post(f"/v/{vid}/backup.zip", data={f"part_{p}": "0" for p in off}).content
    assert _doc(data)["parts"] == [p for p in vehiclebackup.PARTS if p not in off]
    before = _held(vid)
    _add(vid, "newer")  # something new in every part after the backup
    now = _held(vid)
    assert _restore(client, data, "replace").status_code == 303
    after = _held(vid)
    for part in vehiclebackup.PARTS:
        assert after[part] == (now if part in off else before)[part], part  # left out: kept as it is; in the file: as in the file


def test_an_older_file_without_the_list_of_parts_replaces_everything(client):
    vid = _car(client)
    with db.tx() as conn:
        _plugin(conn, vid)
    _add(vid, "old")
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)
    before = _held(vid)
    _add(vid, "newer")
    assert _restore(client, _with(data, lambda d: d.pop("parts")), "replace").status_code == 303
    assert _held(vid) == before


# ------------------------------------------------------------------ conversions, installed packages, their interfaces


@pytest.mark.parametrize("passphrase", ["", "correct horse battery"])
def test_the_conversions_come_back_on_a_fresh_install(client, monkeypatch, passphrase):
    from carassistant import backupsecrets

    monkeypatch.setattr(backupsecrets, "SCRYPT_N", 2**10)
    vid = _car(client)
    with db.tx() as conn:
        _plugin(conn, vid)
        data = vehiclebackup.export(conn, vid, passphrase=passphrase or None)
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
        new = vehiclebackup.restore(conn, data, passphrase)
        assert transform.read(conn, addons.list_for(conn, new)[0]["id"]) == RULES


def test_replace_uses_the_packages_the_car_has_at_once(client):
    vid = _car(client)
    with db.tx() as conn:
        _plugin(conn, vid)
        data = vehiclebackup.export(conn, vid)
        # (the package was updated since the backup: what is installed is what is used)
        conn.execute(
            "UPDATE vehicle_addons SET manifest = json_set(manifest, '$.version', '2'), pkg_sha = 'abc', active = 1 WHERE vehicle_id = ?",
            (vid,),
        )
    assert _restore(client, data, "replace").status_code == 303
    with db.tx() as conn:
        item = addons.list_for(conn, vid)[0]
        row = conn.execute("SELECT pkg_sha, svc_ok, active FROM vehicle_addons WHERE vehicle_id = ?", (vid,)).fetchone()
    assert item["status"] == "configured" and item["m"]["version"] == "2"
    assert tuple(row) == ("abc", None, 0)  # switched off and not approved, like every restored plugin


@pytest.mark.parametrize("mode", ["copy", "replace"])
def test_a_restored_plugin_takes_its_interfaces_again(client, mode):
    vid = _car(client)
    with db.tx() as conn:
        _plugin(conn, vid)
        data = vehiclebackup.export(conn, vid)
    assert _restore(client, data, mode).status_code == 303
    with db.tx() as conn:
        car = conn.execute("SELECT MAX(id) FROM vehicles").fetchone()[0]
        assert [r["field"] for r in conn.execute("SELECT field FROM field_claims WHERE vehicle_id = ?", (car,))] == ["fuel_level_pct"]


# ------------------------------------------------------------------ the reminders and the additive plan


def _plan(vid):
    """An additive plan in the middle of its round, with a question open."""
    with db.tx() as conn:
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(PLAN).encode()))
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
    _shown(vid)  # the first look: the count starts
    assert _save(vid, stops="0,1,0")
    _refuel(vid, _the_future(1), 1200)
    _refuel(vid, _the_future(2), 1700)
    return _shown(vid)


def _install_again(conn, vid):
    """A fresh system: the restored integration waits for its package, which is installed now."""
    addons.add(conn, vid, addons.parse_package(json.dumps(PLAN).encode()))


def _shown(vid):
    """The plan as Home shows it (the integration is switched on: a restored one starts off)."""
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE vehicle_id = ?", (vid,))
        return reminders.status(conn, vid)[0]["plan"]


def _same_plan(vid, plan):
    now = _shown(vid)
    for key in ("steps", "current", "on", "range_km", "choices"):
        assert now[key] == plan[key], key
    keep = ("date", "at", "label", "amount", "dose", "filled", "odometer")
    assert [[h[k] for k in keep] for h in now["hist"]] == [[h[k] for k in keep] for h in plan["hist"]]  # nothing replayed
    with db.tx() as conn:  # every line still names its own refuel
        for line in now["hist"]:
            row = conn.execute("SELECT odometer_km FROM fuel WHERE vehicle_id = ? AND id = ?", (vid, line["fuel_id"])).fetchone()
            assert row["odometer_km"] == line["odometer"]
    _refuel(vid, _the_future(3), 2200)  # the next refuel is one step, not none and not all of them again
    assert len(_shown(vid)["hist"]) == len(plan["hist"]) + 1


@pytest.mark.parametrize("how", ["fresh", "replace", "replace-without-plugins"])
def test_the_plan_of_a_reminder_survives_a_restore(client, how):
    vid = _car(client)
    plan = _plan(vid)
    assert plan["ask"] and len(plan["hist"]) == 2
    other = _car(client, "Other Car")
    _refuel(other)  # (the refuels of the first car get other numbers when they are put back)
    with db.tx() as conn:
        parts = frozenset(p for p in vehiclebackup.PARTS if how != "replace-without-plugins" or p != "plugins")
        data = vehiclebackup.export(conn, vid, parts=parts)
        if how == "fresh":
            conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
            vid = vehiclebackup.restore(conn, data)
            _install_again(conn, vid)
        else:
            vehiclebackup.replace(conn, data, vid)
    _same_plan(vid, plan)


def test_a_state_of_a_reminder_made_by_hand_does_not_break_home(client):
    vid = _car(client)
    _plan(vid)
    with db.tx() as conn:
        data = vehiclebackup.export(conn, vid)

    def spoil(doc):
        row = next(r for r in doc["modules"] if r["page"] == reminders.STATE_PAGE)
        row["data"] = {
            "plan": {"km": 1, "fuel_id": 0, "hist": [1, {"fuel_id": [1], "dose": "x"}], "since": 5, "range_km": "far", "step": "2"},
            "other": {"km": "x", "fuel_id": None},
            "third": "text",
        }

    with db.tx() as conn:
        conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
        vid = vehiclebackup.restore(conn, _with(data, spoil))
        _install_again(conn, vid)
    assert _shown(vid)["hist"] is not None
    with db.tx() as conn:
        slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vid,)).fetchone()["slug"]
    assert client.get(f"/v/{slug}").status_code == 200


# ------------------------------------------------------------------ the file of a paper, the fault list


def test_a_replace_without_the_files_keeps_the_file_of_a_paper(client):
    vid = _car(client)
    with db.tx() as conn:
        docfiles.add(conn, vid, "bill.txt", b"paper", category="invoice", title="bill.txt", mime="text/plain")
        data = vehiclebackup.export(conn, vid, files=False)
    assert _restore(client, data, "replace").status_code == 303
    with db.tx() as conn:
        paper = conn.execute("SELECT * FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()
        assert paper["file_id"] and docfiles.path(vid, paper).read_bytes() == b"paper"
    assert _restore(client, data, "copy").status_code == 303  # a copy has no such file
    with db.tx() as conn:
        assert conn.execute("SELECT file_id FROM documents WHERE vehicle_id != ?", (vid,)).fetchone()["file_id"] is None
    with db.tx() as conn:  # another file under that number is not the paper's
        conn.execute("UPDATE file_items SET sha256 = 'other' WHERE vehicle_id = ?", (vid,))
    assert _restore(client, data, "replace").status_code == 303
    with db.tx() as conn:
        assert conn.execute("SELECT file_id FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()["file_id"] is None
    assert config.files_dir().is_dir()


@pytest.mark.parametrize("parts", [None, frozenset(p for p in vehiclebackup.PARTS if p != "plugins")], ids=["all", "without-plugins"])
def test_the_fault_list_still_goes_with_its_plugin_after_a_replace(client, parts):
    vid = _car(client)
    other = _car(client, "Other Car")
    with db.tx() as conn:
        pk, _raw = _plugin(conn, vid)
        token = addons.get(conn, vid, pk)["token_id"]
        _plugin(conn, other)  # (so that the car's token gets a new number when it is put back)
        faultcatalog.put(conn, vid, FAULTS, token)
        data = vehiclebackup.export(conn, vid, parts=parts)
    assert _restore(client, data, "replace").status_code == 303
    with db.tx() as conn:
        new = addons.list_for(conn, vid)[0]["token_id"]
        assert (new == token) == (parts is not None)  # kept without the plugins, else put back under a new number
        assert conn.execute("SELECT token_id FROM fault_catalog_info WHERE vehicle_id = ?", (vid,)).fetchone()["token_id"] == new
        faultcatalog.forget(conn, vid, new)
        assert faultcatalog.state(conn, vid)["entries"] == 0


# ------------------------------------------------------------------ what no backup holds is said


def test_both_backup_cards_say_that_data_a_service_saved_is_not_included(client):
    vid = _car(client)
    said = i18n.translator(config.language())("vb.service_data")
    for page in (f"/settings/car?car={vid}", "/settings/system"):
        found = client.get(page)
        assert found.status_code == 200
        assert said in html.unescape(re.sub(r"\s+", " ", found.text)), page
