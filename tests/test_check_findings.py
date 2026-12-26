"""Small faults the full check of 2026-12-25 found, each held fixed."""

from datetime import datetime, timedelta

import pytest

from carassistant import db, tripimport, trips
from carassistant.mcp import mcp_ops  # (mcp first: the two modules read each other)


def _gpx(*points: str) -> bytes:
    body = "".join(f'<trkpt lat="50.{i}" lon="19.{i}"><time>{t}</time></trkpt>' for i, t in enumerate(points))
    return f'<?xml version="1.0"?><gpx version="1.1" xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>{body}</trkseg></trk></gpx>'.encode()


def test_a_gpx_track_over_days_keeps_its_last_day(conn, vehicle):
    trip = trips.import_gpx(conn, vehicle, _gpx("2026-03-01T10:00:00", "2026-03-03T18:00:00"))
    assert conn.execute("SELECT end_date FROM trips WHERE id = ?", (trip,)).fetchone()[0] == "2026-03-03"
    night = trips.import_gpx(conn, vehicle, _gpx("2026-03-05T23:50:00", "2026-03-06T00:20:00"))
    assert conn.execute("SELECT end_date FROM trips WHERE id = ?", (night,)).fetchone()[0] is None  # (the times say it)


def test_a_gpx_track_from_the_future_is_refused(conn, vehicle):
    later = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M:%S")
    with pytest.raises(trips.GpxError, match=r"err\.trip_future"):
        trips.import_gpx(conn, vehicle, _gpx(later, later))


def test_the_csv_import_offers_every_column_it_reads(env):
    page = (trips.Path(trips.__file__).parent / "templates" / "trip_import.html").read_text()
    line = next(x for x in page.splitlines() if x.startswith("{% set targets = "))
    assert all(f"'{target}'" in line for target in tripimport.TARGETS)


def test_the_assistant_is_told_the_log_size_that_is_set(conn, vehicle):
    from carassistant import connectors

    connectors.set_log_keep(conn, vehicle, connectors.LOG_KEEP_CHOICES[0])
    assert mcp_ops.t_get_server_settings(conn, {})["log_lines_per_plugin"] == connectors.LOG_KEEP_CHOICES[0]
    assert db.get_setting(conn, f"loglines.{vehicle}")
