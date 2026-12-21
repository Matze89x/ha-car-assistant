"""What keeps the pages fast: the running drive is found through its index, a page builds the package list once and a plugin call does not write every time."""

from carassistant import addons, connectors, db
from test_pagemods import _car


def test_the_points_of_a_running_drive_are_found_through_their_own_index(client):
    with db.tx() as conn:
        plan = conn.execute(
            "EXPLAIN QUERY PLAN SELECT ts, lat, lon FROM vehicle_track WHERE vehicle_id = ? AND trip_id IS NULL ORDER BY ts DESC, id DESC",
            (1,),
        ).fetchall()
    assert any("idx_vehicle_track_open" in row["detail"] for row in plan)


def test_the_home_and_the_security_page_build_the_package_list_once(client, monkeypatch):
    vid, _slug = _car(client)
    built = []
    real = addons.list_for
    monkeypatch.setattr(addons, "list_for", lambda *a: built.append(a) or real(*a))
    for path in (f"/v/{vid}", f"/v/{vid}/security"):
        built.clear()
        assert client.get(path).status_code == 200
        assert len(built) == 1, path


def test_a_token_does_not_write_on_every_call(client):
    vid, _slug = _car(client)
    with db.tx() as conn:
        token = connectors.create_token(conn, "Example", vid)

    def used():
        with db.tx() as conn:
            assert connectors.verify(conn, token)
            return conn.execute("SELECT last_used FROM api_tokens").fetchone()["last_used"]

    assert used()  # the first call is written down
    with db.tx() as conn:
        conn.execute("UPDATE api_tokens SET last_used = '2000-01-01T00:00:00+00:00'")
    fresh = used()
    assert fresh > "2001"  # an old time is renewed
    with db.tx() as conn:
        conn.execute("UPDATE api_tokens SET last_used = '2999-01-01T00:00:00+00:00'")
    assert used() < "2999"  # a time in the future does not stay
    with db.tx() as conn:
        before = conn.total_changes
        assert connectors.verify(conn, token)
        assert conn.total_changes == before  # a moment later: read only
