"""The database cleanup (cleanup.py) and the bin of the log page: only rubbish goes."""

import json
from datetime import UTC, datetime, timedelta

from tests.test_web import create_vehicle, slug

from carassistant import addons, cleanup, db

LONG_AGO = "2026-01-01T00:00:00+00:00"


def _setup(client):
    vid = create_vehicle(client)
    manifest = {
        "id": "keeper",
        "kind": "plugin",
        "name": "Keeper",
        "version": "1",
        "settings": [{"key": "rows", "type": "items", "catalog": [{"id": "named_row", "label": "Row"}], "fields": []}],
    }
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        now = datetime.now(UTC).isoformat(timespec="seconds")
        for name, updated in (("keeper.fresh", now), ("forgotten.flag", LONG_AGO), ("named_row", LONG_AGO)):
            conn.execute("INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?,?,'1',?)", (vid, name, updated))
        for addon, name in (("keeper", "keeper.fresh"), ("keeper", "keeper.removed"), ("gone", "keeper.fresh")):
            conn.execute(
                "INSERT INTO plugin_state(vehicle_id, addon_id, grp, name, value, ts) VALUES(?,?,'signals',?,'1',?)",
                (vid, addon, name, now),
            )
    return vid, pk


def _names(table, column="name"):
    with db.tx() as conn:
        return sorted(r[0] for r in conn.execute(f"SELECT {column} FROM {table}"))


def test_only_rubbish_goes_and_old_signals_only_when_asked(client):
    _setup(client)
    done = cleanup.run()
    assert done["traces"] == 2 and done["signals"] == 0 and done["before"] > 0 and done["after"] > 0
    assert _names("plugin_state") == ["keeper.fresh"] and len(_names("vehicle_signals")) == 3
    with db.tx() as conn:
        assert [n for _, n in cleanup.old_signals(conn)] == ["forgotten.flag"]  # not the fresh one, not the one a row names
    assert cleanup.run(old=True)["signals"] == 1
    assert _names("vehicle_signals") == ["keeper.fresh", "named_row"]


def test_the_system_tab_runs_it_and_shows_what_was_saved(client):
    _setup(client)
    page = client.get("/settings/system").text
    assert 'id="cleanup"' in page and "Also remove old signals (1)" in page
    assert client.post("/settings/cleanup", data={}, follow_redirects=False).status_code == 303
    page = client.get("/settings/system").text
    card = page.split('id="cleanup"')[1].split("</section>")[0]
    assert card.count('class="sub-card"') == 3 and "Saved" in card and "<li><b>Traces</b><span>2</span></li>" in card  # one window per area
    client.post("/settings/cleanup-auto", data={})
    with db.tx() as conn:
        assert cleanup.auto(conn) is False
    client.post("/settings/cleanup-auto", data={"auto": "1"})
    with db.tx() as conn:
        assert cleanup.auto(conn) is True


def test_it_runs_by_itself_once_a_week(client):
    _setup(client)
    cleanup.tick()
    with db.tx() as conn:
        first = cleanup.last(conn)["at"]
    cleanup.tick(datetime.now(UTC) + timedelta(days=6))
    with db.tx() as conn:
        assert cleanup.last(conn)["at"] == first
        db.set_setting(conn, cleanup.LAST, json.dumps({"at": LONG_AGO}))
    cleanup.tick()
    with db.tx() as conn:
        assert cleanup.last(conn)["at"] != LONG_AGO
        db.set_setting(conn, cleanup.AUTO, "0")
        db.set_setting(conn, cleanup.LAST, json.dumps({"at": LONG_AGO}))
    cleanup.tick()
    with db.tx() as conn:
        assert cleanup.last(conn)["at"] == LONG_AGO


def test_the_bin_of_the_log_page_empties_the_history_of_one_plugin(client):
    vid, pk = _setup(client)
    with db.tx() as conn:
        conn.execute("UPDATE vehicle_addons SET active = 1 WHERE id = ?", (pk,))
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    head = {"Authorization": f"Bearer {token}"}
    assert client.post(f"/api/v1/vehicles/{vid}/signals", json={"signals": {"keeper.a": 1}}, headers=head).status_code == 200
    client.post(f"/v/{slug(vid)}/debug/clear", data={"plugin": "keeper"})
    for table in ("plugin_state", "signal_state", "signal_history"):
        assert "keeper" not in _names(table, "addon_id"), table
    assert "gone" in _names("plugin_state", "addon_id")  # (another plugin's: not touched)
    assert "keeper.a" in _names("vehicle_signals")  # the values of the car stay


def test_a_signal_a_page_shows_of_another_plugin_is_not_old(client):
    vid, _pk = _setup(client)
    item = {"id": "a", "label": "A", "shape": "ring", "signal": "other.value", "max_signal": "other.max"}
    page = {"id": "values", "kind": "display", "title": "Values", "items": [item]}
    manifest = {"id": "shows", "kind": "integration", "name": "Shows", "version": "1", "pages": [page]}
    with db.tx() as conn:
        addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()))
        for name in ("other.value", "other.max"):
            conn.execute("INSERT INTO vehicle_signals(vehicle_id, name, value, updated) VALUES(?,?,'1',?)", (vid, name, LONG_AGO))
        assert [n for _, n in cleanup.old_signals(conn)] == ["forgotten.flag"]
