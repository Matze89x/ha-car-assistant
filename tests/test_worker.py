"""The background loop keeps going when one of its jobs fails: a broken MQTT broker must not stop the reminders, and the other way round."""

from carassistant import config, notify, worker
from carassistant.mqtt_ha import publisher


def test_one_failing_job_does_not_stop_the_others(env, monkeypatch):
    calls = []

    def broken(conn):
        raise RuntimeError("broker is gone")

    monkeypatch.setattr(config, "mqtt_discovery_enabled", lambda: True)
    monkeypatch.setattr(publisher, "publish_all", broken)
    monkeypatch.setattr(notify, "check_all", lambda conn, **kw: calls.append(("notify", kw)))
    state = {"poll": 0.0, "publish": -worker.PUBLISH_SECONDS, "notify": -worker.NOTIFY_SECONDS}
    worker.run_once(state, 1.0)
    assert calls == [
        ("notify", {"scheduled": True})
    ]  # the publish failed, the reminder check still ran - as the regular one, that waits for each person's hour


def test_a_failing_reminder_check_does_not_break_the_loop(env, monkeypatch):
    def broken(conn, **kw):
        raise RuntimeError("notify service is gone")

    monkeypatch.setattr(config, "mqtt_discovery_enabled", lambda: False)
    monkeypatch.setattr(notify, "check_all", broken)
    state = {"poll": 0.0, "publish": 0.0, "notify": -worker.NOTIFY_SECONDS}
    worker.run_once(state, 1.0)  # must not raise


def test_the_regular_check_comes_at_the_turn_of_every_hour(env, monkeypatch):
    """Not an hour after the last one but at the turn of the clock's hour, so the hour a person chose for their dates comes on the dot (and not at whatever
    minute the app was started at)."""
    from datetime import datetime

    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 4, 9, 17, 30)

    calls = []
    monkeypatch.setattr(config, "mqtt_discovery_enabled", lambda: False)
    monkeypatch.setattr(notify, "check_all", lambda conn, **kw: calls.append(kw))
    monkeypatch.setattr(worker, "datetime", Clock)
    state = {"poll": 0.0, "publish": 0.0, "notify": -worker.NOTIFY_SECONDS}
    worker.run_once(state, 10_000.0)
    assert calls == [{"scheduled": True}]
    assert state["notify"] == 10_000.0 - (
        17 * 60 + 30
    )  # counted from the turn of the hour that has begun: the next one is 42 minutes 30 seconds away
    worker.run_once(state, 10_000.0 + 42 * 60)  # not yet
    assert len(calls) == 1
    worker.run_once(state, 10_000.0 + 42 * 60 + 30)  # the turn of the hour
    assert len(calls) == 2
