from carassistant import addons, appupdate, autoupdate, db

OLD = {"id": "demo", "kind": "plugin", "version": "1", "service": {"entry": "a.py"}}


def test_off_by_default_and_needs_the_daily_look(client):
    with db.tx() as conn:
        db.set_setting(conn, appupdate.SETTING, None)
        assert not autoupdate.enabled(conn)
    assert autoupdate.run() == []
    client.post("/settings/auto-install", data={"auto_install": "1"})
    with db.tx() as conn:
        assert autoupdate.enabled(conn)
        db.set_setting(conn, appupdate.SETTING, "0")
        assert not autoupdate.enabled(conn)  # no look, nothing installed by itself


def test_only_a_version_that_asks_for_nothing_new_goes_in_by_itself():
    assert autoupdate.same_demands(OLD, {**OLD, "version": "2"})
    assert not autoupdate.same_demands(OLD, {**OLD, "version": "2", "service": {"entry": "a.py", "requirements": ["x"]}})
    assert not autoupdate.same_demands(OLD, {**OLD, "version": "2", "connector": {"requests": []}})
    assert not autoupdate.same_demands(OLD, {**OLD, "version": "2", "claims": ["odometer_km"]})
    assert addons.approval_fingerprint(OLD)


def test_a_waiting_update_is_installed_and_listed(client, conn, vehicle, monkeypatch):
    from test_appupdate import _installed_with_newer_offer

    pk = _installed_with_newer_offer(conn, vehicle)
    conn.execute("UPDATE vehicle_addons SET pkg_sha = NULL WHERE id = ?", (pk,))
    db.set_setting(conn, appupdate.SETTING, "1")
    db.set_setting(conn, autoupdate.SETTING, "1")
    conn.commit()
    monkeypatch.setattr(
        autoupdate.sources, "fetch_manifest", lambda *a, **k: {"id": "demo", "kind": "plugin", "name": "Demo", "version": "2"}
    )
    monkeypatch.setattr(autoupdate.pkginstall, "fetch_files", lambda *a: None)
    assert autoupdate.run() == ["Demo · Test Car: 1 → 2"]
    assert "Demo · Test Car: 1 → 2" in client.get("/settings/system").text
