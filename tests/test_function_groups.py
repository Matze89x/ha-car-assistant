"""Functions that belong together are ONE choice: the Workshop (Service, Extra work, Parts, Modifications) has one switch under Integrations - all or nothing - and the
km counters follow the Trips (they are a tab of that page)."""

from tests.test_web import create_vehicle, slug

from carassistant import db, modules

WORKSHOP = {"service", "tasks", "parts", "mods"}


def test_the_km_counters_follow_the_trips(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    data = {"name": "Tax", "kind": "tax", "start_date": "2026-01-01", "start_km": "10"}
    with db.tx() as conn:
        modules.apply_recommended(conn, vid)  # a new car as the guide makes it: no trips, so no counters
        assert {"trips", "counters"} <= modules.vehicle_off(conn, vid)
    assert client.post(f"{base}/e/counters", data=data, follow_redirects=False).status_code == 404
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "trips", True)  # one switch: the trips ...
        assert "counters" not in modules.vehicle_off(conn, vid) and "counters" not in modules.disabled(
            conn, vid
        )  # ... and what is a tab of them
    assert (
        client.post(f"{base}/e/counters", data=data, follow_redirects=False).status_code == 303
    )  # (this used to answer 404 for such a car)
    with db.tx() as conn:  # whatever an older version stored for the counters does not matter: they follow
        db.set_setting(conn, f"modules.off.{vid}", "counters,mods")
        assert "counters" not in modules.vehicle_off(conn, vid) and "mods" in modules.vehicle_off(conn, vid)
        modules.set_vehicle_enabled(conn, vid, "trips", False)
        assert "counters" in modules.disabled(conn, vid)
        modules.set_enabled(conn, "trips", False)  # everywhere
        assert "counters" in modules.disabled(conn)
    assert client.get(f"{base}/e/counters", follow_redirects=False).status_code == 404


def test_the_workshop_is_one_row_with_one_switch_in_the_navigation_editor(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    with db.tx() as conn:
        for key in WORKSHOP:
            modules.set_vehicle_enabled(conn, vid, key, True)
    page = client.get(f"{base}/integrations").text
    editor = page[page.index('id="navigation"') : page.index("</section>", page.index('id="navigation"'))]
    assert (
        f"/v/{slug(vid)}/modules-group/service" in editor and editor.count('class="navsub"') == 1
    )  # ONE row, its parts behind "Fine-tune"
    assert editor.count("Workshop") >= 1 and "Fine-tune" in editor
    assert sum(f'data-key="{key}"' in editor for key in WORKSHOP) == 1  # (the Workshop is ONE entry of the order, not four)
    for key in WORKSHOP:
        assert f"/modules/{key}" in editor  # every part has its own switch inside the fold
    assert client.post(f"{base}/modules-group/service", data={"enabled": "0"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert WORKSHOP <= modules.vehicle_off(conn, vid)  # all or nothing
    off = client.get(f"{base}/integrations").text
    editor = off[off.index('id="navigation"') : off.index("</section>", off.index('id="navigation"'))]
    assert (
        sum(f'data-key="{key}"' in editor for key in WORKSHOP) == 0
        and 'class="navrow off-row"' in editor
        and "modules-group/service" in editor
    )
    assert (
        client.post(f"{base}/modules-group/service", data={"enabled": "1", "ajax": "1"}).status_code == 204
    )  # (the editor's own switch posts in the background)
    with db.tx() as conn:
        assert not WORKSHOP & modules.vehicle_off(conn, vid)
        modules.set_vehicle_enabled(conn, vid, "parts", False)  # fine-tuning: the group stays on while one part is on
    assert "modules-group/service" in client.get(f"{base}/integrations").text
    assert (
        client.post(f"{base}/modules-group/report", data={"enabled": "0"}, follow_redirects=False).status_code == 303
    )  # only a group with ONE switch
    with db.tx() as conn:
        assert "report" not in modules.vehicle_off(conn, vid)


def test_the_bar_and_more_see_one_entry_for_the_workshop(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        for key in WORKSHOP:
            modules.set_vehicle_enabled(conn, vid, key, True)
        from carassistant import navigation

        keys = [k for k, _icon in navigation.order(conn, vid)]
    assert sum(k in WORKSHOP for k in keys) == 1  # one entry for the four


def test_the_workshop_switch_exists_for_the_whole_system_too(client):
    page = client.get("/integrations").text
    assert "integrations/module-group/service" in page and 'class="module module-sub"' in page and 'value="counters"' not in page
    assert client.post("/integrations/module-group/service", data={"enabled": "0"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert WORKSHOP <= modules.disabled(conn)
    assert client.post("/integrations/module-group/service", data={"enabled": "1"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert not WORKSHOP & modules.disabled(conn)
    assert client.post("/integrations/module-group/costs", data={"enabled": "0"}, follow_redirects=False).status_code == 404


def test_the_first_start_shows_the_workshop_as_one_block_and_no_switch_for_the_counters(client):
    client.post("/vehicles", data={"name": "First", "fuel_type": "petrol", "recommended": "1"})
    page = client.get("/setup/functions").text
    assert page.count('class="fn-row fn-head"') == 1 and "Workshop" in page  # the heading of the block ...
    for key in WORKSHOP:
        assert f'value="{key}"' in page  # ... and its parts under it
    assert 'value="counters"' not in page
    r = client.post("/setup/functions", data={"on": ["service", "trips"]}, follow_redirects=False)
    assert r.status_code == 303
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles ORDER BY id LIMIT 1").fetchone()["id"]
        off = modules.vehicle_off(conn, vid)
        assert "trips" not in off and "counters" not in off and {"tasks", "parts", "mods"} <= off  # the counters came with the trips
