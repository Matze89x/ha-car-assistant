"""An edit that could not be saved: the entry comes back with what was typed - never in the form for a NEW entry (saving that one made a second entry, the first one unchanged)."""

from __future__ import annotations

import re

from tests.test_web import create_vehicle, slug

from carassistant import db


def test_a_refused_change_of_a_modification_goes_back_to_that_entry(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        conn.execute("INSERT INTO mods(vehicle_id, date, title) VALUES(?,?,?)", (vid, "2026-12-01", "Old title"))
        row = conn.execute("SELECT id FROM mods WHERE vehicle_id = ?", (vid,)).fetchone()[0]
    got = client.post(f"/v/{slug(vid)}/mods/{row}", data={"title": "New title", "date": "2026-12-01", "cost": "120x"})
    assert got.status_code == 400
    page = got.text
    assert "data-typed=" in page and "New title" in page.split("data-typed=")[1][:300]
    add = page[page.index('id="addcard"') : page.index("</details>", page.index('id="addcard"'))]
    assert not re.search(r'id="addcard" open', page) and "New title" not in add and "120x" not in add
