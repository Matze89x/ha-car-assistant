from carassistant import connectors, db, places


def test_a_town_on_its_own_names_the_spot_of_the_car(client):
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug) VALUES('Example', 'example-place')").lastrowid
        connectors._take(conn, vid, {"position": {"lat": 1.5, "lon": 2.5}}, "test", None)
        result = connectors._take(conn, vid, {"place": "Example town"}, "test", None)
        names = [r["name"] for r in conn.execute("SELECT name FROM place_names")]
    assert result["place"] == "stored" and "Example town" in names
    assert "place" in connectors.CLAIMABLE and places.set_part


def test_a_street_on_its_own_keeps_the_town(client):
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug) VALUES('Example', 'example-street')").lastrowid
        connectors._take(conn, vid, {"position": {"lat": 1.6, "lon": 2.6}, "place": "Example town"}, "test", None)
        connectors._take(conn, vid, {"street": "Example street 1"}, "test", None)
        names = [r["name"] for r in conn.execute("SELECT name FROM place_names WHERE key LIKE 'here:%'")]
    assert "Example town\tExample street 1" in names


def test_an_old_name_goes_when_the_car_moved_and_a_late_one_names_nothing(client):
    with db.tx() as conn:
        vid = conn.execute("INSERT INTO vehicles(name, slug) VALUES('Example', 'example-move')").lastrowid
        now = {"measured_at": "2026-05-01T10:00:00Z"}
        connectors._take(conn, vid, {**now, "position": {"lat": 1.7, "lon": 2.7}, "place": "Example town"}, "test", None)
        connectors._take(conn, vid, {"measured_at": "2026-05-01T11:00:00Z", "position": {"lat": 1.9, "lon": 2.9}}, "test", None)
        assert not conn.execute("SELECT 1 FROM live WHERE vehicle_id = ? AND key = 'place'", (vid,)).fetchone()
        connectors._take(conn, vid, {"measured_at": "2026-05-01T08:00:00Z", "street": "Old street 2"}, "test", None)
        assert not [r for r in conn.execute("SELECT name FROM place_names WHERE name LIKE '%Old street%'")]
