"""The trips page measures the open track again only when it changed (or after a minute)."""

from carassistant import trips


def test_the_page_looks_at_an_unchanged_track_once(monkeypatch):
    calls = []
    monkeypatch.setattr(trips, "from_track", lambda conn, vid, now=None: calls.append(vid) or 0)

    class Conn:
        def execute(self, sql, params=()):
            class R:
                def fetchone(self_inner):
                    if "COUNT" in sql:
                        return (5, 99)
                    if "live" in sql:
                        return None
                    return (0, "main", "/tmp/x.db")

            return R()

    trips._LOOKED.clear()
    trips.from_track_when_changed(Conn(), 1)
    trips.from_track_when_changed(Conn(), 1)
    assert calls == [1]  # the second visit changed nothing
    trips._LOOKED[("/tmp/x.db", 1)] = (trips._LOOKED[("/tmp/x.db", 1)][0], -1000.0)  # a minute has passed
    trips.from_track_when_changed(Conn(), 1)
    assert calls == [1, 1]
