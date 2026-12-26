from carassistant import aliases, db, events


def _trip(conn, vid, lat, lon):
    trip = conn.execute(
        "INSERT INTO trips(vehicle_id, date, start_place, end_place) VALUES(?, '2026-05-01', 'Example town', 'Other town')", (vid,)
    ).lastrowid
    for seq, (a, b) in enumerate(((lat, lon), (lat + 0.01, lon + 0.01))):
        conn.execute("INSERT INTO trip_points(trip_id, seq, lat, lon) VALUES(?,?,?,?)", (trip, seq, a, b))
    return trip


def test_a_named_spot_names_old_and_new_trips_and_leaves_the_address(client):
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug) VALUES('Example', 'example-names')").lastrowid
        old = _trip(conn, vid, 1.0, 2.0)
    assert client.post(f"/v/{vid}/trips/{old}/place", data={"end": "start", "name": "Home"}, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        near, far = _trip(conn, vid, 1.0001, 2.0), _trip(conn, vid, 1.001, 2.0)  # 11 m and 111 m away
        got = aliases.named(conn, vid, conn.execute("SELECT * FROM trips WHERE vehicle_id = ? ORDER BY id", (vid,)).fetchall())
        assert [r["start_place"] for r in got] == ["Home (Example town)", "Home (Example town)", "Example town"]
        assert aliases.of_trips(conn, vid, [near, far])[far]["start"] is None
        alias = aliases.rows(conn, vid)[0]
        assert alias["radius_m"] == 25
    page = client.get(f"/v/{vid}/trips/{old}").text
    assert "Home" in page and "Example town" in page
    client.post(f"/v/{vid}/trips/{old}/place/{alias['id']}/delete")
    with db.tx() as conn:
        assert not aliases.rows(conn, vid)


def test_a_tracked_trip_keeps_the_street_the_car_named(client):
    from carassistant import places, trips

    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug) VALUES('Example', 'example-road')").lastrowid
        trip = _trip(conn, vid, 3.0, 4.0)
        places.set_given(conn, 3.0, 4.0, "Example town", "Example street 1")
        trips._keep_streets(conn, trip, (3.0, 4.0, None), (3.5, 4.5, None))
        row = conn.execute("SELECT start_street, end_street FROM trips WHERE id = ?", (trip,)).fetchone()
    assert (row["start_street"], row["end_street"]) == ("Example street 1", None)
    assert "Example street 1" in client.get(f"/v/{vid}/trips/{trip}").text


def test_the_name_fields_stay_empty_and_show_the_address_of_the_trip_as_the_hint_until_a_name_is_saved(client):
    """The field is empty (the person types the name); where a sample word stood (e.g. *Home*) the hint is what stands at From and To (street and place)."""
    import html
    import re

    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug) VALUES('Example', 'example-prefill')").lastrowid
        trip = _trip(conn, vid, 5.0, 6.0)
        conn.execute("UPDATE trips SET start_street = 'Example street 1' WHERE id = ?", (trip,))

    def fields():
        page = client.get(f"/v/{vid}/trips/{trip}").text
        return [(html.unescape(h), v) for h, v in re.findall(r'name="name"[^>]*placeholder="([^"]*)" value="([^"]*)"', page)]

    assert fields() == [("Example street 1, Example town", ""), ("Other town", "")]
    client.post(f"/v/{vid}/trips/{trip}/place", data={"end": "start", "name": "Home"})
    assert fields() == [("Example street 1, Example town", "Home"), ("Other town", "")]


def test_the_list_of_place_names_renames_changes_the_radius_and_deletes(client):
    """One page lists every own name of the car; a name can be renamed, get another radius or be deleted there (and only for its own car)."""
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug) VALUES('Example', 'example-list')").lastrowid
        other = conn.execute("INSERT INTO vehicles(name, slug) VALUES('Other', 'example-other')").lastrowid
        first = _trip(conn, vid, 1.0, 2.0)
    empty = client.get(f"/v/{vid}/trip-places")
    assert empty.status_code == 200 and "No place names yet" in empty.text
    events.dirty.clear()
    client.post(f"/v/{vid}/trips/{first}/place", data={"end": "start", "name": "Home"})
    assert events.dirty.is_set()  # Home Assistant names the last trip with it
    events.dirty.clear()
    page = client.get(f"/v/{vid}/trip-places").text
    assert 'value="Home"' in page and "Place names" in page
    with db.tx() as conn:
        alias = aliases.rows(conn, vid)[0]
    client.post(f"/v/{vid}/trip-places/{alias['id']}", data={"name": "  Home   base ", "radius": "100"})
    assert events.dirty.is_set()
    events.dirty.clear()
    with db.tx() as conn:
        changed = aliases.rows(conn, vid)[0]
    assert (changed["name"], changed["radius_m"]) == ("Home base", 100)
    client.post(f"/v/{other}/trip-places/{alias['id']}/delete")  # another car cannot delete it
    with db.tx() as conn:
        assert len(aliases.rows(conn, vid)) == 1
    events.dirty.clear()
    client.post(f"/v/{vid}/trip-places/{alias['id']}/delete")
    assert events.dirty.is_set()
    with db.tx() as conn:
        assert not aliases.rows(conn, vid)
