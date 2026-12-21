"""The soot filter looks ahead: a regeneration is seen when the kilometres since the last one go back, and the next one is estimated from the car's own
distances (until then from the figure the person set). What was seen comes back from the car backup."""

from tests.test_web import create_vehicle

from carassistant import connectors, db, soot, vehiclebackup


def test_a_regeneration_is_seen_and_the_next_one_is_estimated(client):
    vid = create_vehicle(client, "Diesel Car")
    with db.tx() as conn:
        for km, h in ((20, 1.0), (400, 9.0), (790, 18.5), (12, 0.2), (300, 7.0), (810, 20.0), (5, 0.1), (30, 0.8)):
            connectors._store(conn, vid, "dpf_regen_km_since", str(km))
            connectors._store(conn, vid, "dpf_regen_h_since", str(h))
        seen = soot.regens(conn, vid)
    assert [r["km"] for r in seen] == [790, 810] and seen[0]["h"] == 18.5  # the distance between two, not the small numbers after
    got = soot.next_regen(seen, 30, None)
    assert got["every"] == 800 and got["left"] == 770 and got["seen"] == 2
    assert soot.next_regen(seen, 900, None)["left"] == 0  # over the usual distance: it may start any time
    assert soot.next_regen([], 100, 800.0)["left"] == 700 and soot.next_regen([], 100, None) is None  # until one was seen
    assert "dpf.regens" in vehiclebackup.SETTINGS  # it comes back from the car backup
