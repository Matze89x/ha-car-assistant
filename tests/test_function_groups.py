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
        modules.set_vehicle_enabled(conn, vid, "trips", False)  # a car without trips has no counters either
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
        db.set_setting(conn, f"modules.off.{vid}", "counters,tires")
        assert "counters" not in modules.vehicle_off(conn, vid) and "tires" in modules.vehicle_off(conn, vid)
        modules.set_vehicle_enabled(conn, vid, "trips", False)
        assert "counters" in modules.disabled(conn, vid)
        modules.set_enabled(conn, "trips", False)  # everywhere
        assert "counters" in modules.disabled(conn)
    assert client.get(f"{base}/e/counters", follow_redirects=False).status_code == 404


def test_km_counters_an_older_version_kept_on_while_the_trips_were_off_stay_on(client):
    """An older version gave the km counters a switch of their own, and both were off to begin with. Someone who switched on the counters for the tax or the
    leasing year but never the Trips has the counters ON and the Trips OFF stored. Read as "the counters follow the Trips" their entries would be on no page
    at all, so - like the Workshop - the pair is on while ANY of the two is on. A switch made today stores both."""
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    data = {"name": "Leasing year", "kind": "tax", "start_date": "2026-01-01", "start_km": "10"}
    assert client.post(f"{base}/e/counters", data=data, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        db.set_setting(conn, f"modules.off.{vid}", "trips,tires")  # the older version: the Trips off, the counters not listed = on
        off = modules.vehicle_off(conn, vid)
        assert "trips" not in off and "counters" not in off and "tires" in off
    page = client.get(f"{base}/e/trips?tab=counters")
    assert page.status_code == 200 and "Leasing year" in page.text  # the entry is on a page
    with db.tx() as conn:  # the same on the system level
        db.set_setting(conn, modules.SETTING, "trips")
        assert not {"trips", "counters"} & modules.disabled(conn, vid)
        db.set_setting(conn, modules.SETTING, "")
        modules.set_vehicle_enabled(conn, vid, "trips", False)  # a switch made today stores both: they stay off
        assert {"trips", "counters"} <= modules.vehicle_off(conn, vid)
        assert {"trips", "counters"} <= set((db.get_setting(conn, f"modules.off.{vid}") or "").split(","))
    assert client.get(f"{base}/e/trips?tab=counters").status_code == 404


def test_the_workshop_is_one_row_with_one_switch_in_the_navigation_editor(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    with db.tx() as conn:
        for key in WORKSHOP:
            modules.set_vehicle_enabled(conn, vid, key, True)
    page = client.get(f"{base}/integrations").text
    editor = page[page.index('id="navigation"') : page.index("</section>", page.index('id="navigation"'))]
    assert f"/v/{slug(vid)}/modules-group/service" in editor and editor.count("Workshop") >= 1
    assert "navsub" not in editor and "Fine-tune" not in editor  # ONE switch: no fold with the parts, nothing to tune
    assert sum(f'data-key="{key}"' in editor for key in WORKSHOP) == 1  # (the Workshop is ONE entry of the order, not four)
    for key in WORKSHOP:
        assert f"/modules/{key}" not in editor  # no switch of its own for a part
    assert client.post(f"{base}/modules-group/service", data={"enabled": "0"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert modules.vehicle_off(conn, vid) >= WORKSHOP  # all or nothing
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
    assert (
        client.post(f"{base}/modules-group/report", data={"enabled": "0"}, follow_redirects=False).status_code == 303
    )  # only a group with ONE switch
    with db.tx() as conn:
        assert "report" not in modules.vehicle_off(conn, vid)


def test_a_group_is_on_or_off_as_a_whole_whichever_of_its_functions_is_switched(client):
    """The Workshop is ONE integration: switching one of its functions (an old address, a script) switches all four; what an older version stored one by
    one (the Service on, the rest off) is read as ON - the group is on while any of its functions is."""
    vid = create_vehicle(client)
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "parts", False)
        assert modules.vehicle_off(conn, vid) >= WORKSHOP  # one part off: the whole group is off
        modules.set_vehicle_enabled(conn, vid, "mods", True)
        assert not WORKSHOP & modules.vehicle_off(conn, vid)  # one part on: the whole group is on
        db.set_setting(conn, f"modules.off.{vid}", "tasks,parts,mods")  # an older version: only the Service was on
        assert not WORKSHOP & modules.vehicle_off(conn, vid) and modules.group_is_on(modules.vehicle_off(conn, vid), "service")
        db.set_setting(conn, f"modules.off.{vid}", "service,tasks,parts,mods")
        assert modules.vehicle_off(conn, vid) >= WORKSHOP and not modules.group_is_on(modules.vehicle_off(conn, vid), "service")
        modules.set_enabled(conn, "tasks", False)  # the same for the whole system
        assert modules.disabled(conn) >= WORKSHOP
        modules.set_enabled(conn, "service", True)
        assert not WORKSHOP & modules.disabled(conn, None)
        db.set_setting(conn, modules.SETTING, "service")  # the system level holds a stray part: the group is on there, too
        assert not WORKSHOP & modules.disabled(conn)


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
    assert "integrations/module-group/service" in page and 'value="counters"' not in page
    assert "module-sub" not in page and all(
        f"integrations/module/{key}" not in page for key in WORKSHOP
    )  # ONE row, no switch of its own for a part
    assert client.post("/integrations/module-group/service", data={"enabled": "0"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert modules.disabled(conn) >= WORKSHOP
    assert client.post("/integrations/module-group/service", data={"enabled": "1"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert not WORKSHOP & modules.disabled(conn)
    assert client.post("/integrations/module-group/costs", data={"enabled": "0"}, follow_redirects=False).status_code == 404


def test_the_first_start_shows_the_workshop_as_ONE_row_with_one_switch_and_none_for_the_counters(client):
    client.post("/vehicles", data={"name": "First", "fuel_type": "petrol"})
    page = client.get("/setup/functions").text
    assert page.count('name="group" value="service"') == 1 and "Workshop" in page  # ONE row, one switch, on to begin with ...
    assert 'name="group" value="service" checked' in page
    for key in WORKSHOP:
        assert f'name="on" value="{key}"' not in page  # ... and no switch for a part of it
    assert 'value="counters"' not in page and "fn-head" not in page and "fn-sub" not in page
    r = client.post(
        "/setup/functions", data={"on": ["trips"]}, follow_redirects=False
    )  # the Workshop switch is off (a form sends nothing for it)
    assert r.status_code == 303
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles ORDER BY id LIMIT 1").fetchone()["id"]
        off = modules.vehicle_off(conn, vid)
        assert "trips" not in off and "counters" not in off  # the counters came with the trips
        assert off >= WORKSHOP  # all or nothing
    r = client.post("/setup/functions", data={"group": "service", "on": ["trips"]}, follow_redirects=False)
    with db.tx() as conn:
        assert not WORKSHOP & modules.vehicle_off(conn, vid)  # all four on with the one switch


PAPERS = {"manual", "docs"}


def test_the_documents_are_one_row_with_one_switch_the_manual_leads(client):
    """The manual and the documents are ONE integration like the Workshop: one switch in the guide, under Integrations and in the navigation editor, all or nothing."""
    vid = create_vehicle(client, "Papers Car")
    base = f"/v/{slug(vid)}"
    page = client.get(f"{base}/integrations").text
    editor = page[page.index('id="navigation"') : page.index("</section>", page.index('id="navigation"'))]
    assert f"{base}/modules-group/papers" in editor and "Documents" in editor
    assert sum(f'data-key="{key}"' in editor for key in PAPERS) == 1  # ONE entry of the order, not two
    for key in PAPERS:
        assert f"/modules/{key}" not in editor  # no switch of its own for a part
    system = client.get("/integrations").text
    assert (
        "integrations/module-group/papers" in system
        and "integrations/module/manual" not in system
        and "integrations/module/docs" not in system
    )
    assert client.post(f"{base}/modules-group/papers", data={"enabled": "0"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        assert modules.vehicle_off(conn, vid) >= PAPERS  # all or nothing
    assert client.get(f"{base}/manual").status_code == 404 and client.get(f"{base}/docs").status_code == 404
    with db.tx() as conn:
        modules.set_vehicle_enabled(conn, vid, "docs", True)  # a script switches one of them on: both are on
        assert not PAPERS & modules.vehicle_off(conn, vid)
        db.set_setting(
            conn, f"modules.off.{vid}", "manual"
        )  # an older version stored only the manual off: the Documents are on while any part is
        assert not PAPERS & modules.vehicle_off(conn, vid)
