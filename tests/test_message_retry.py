"""A message that could not be sent is tried again, also within the three minutes in which the same words go out once (notify._deliver)."""

from carassistant import db, notify


def test_a_failed_message_is_not_taken_as_sent(client, monkeypatch):
    answers = [(False, "down"), (True, "")]
    sent = []

    def send(conn, title, message, service, url=""):
        sent.append(message)
        return answers.pop(0)

    monkeypatch.setattr(notify, "send", send)
    monkeypatch.setattr(notify, "push_mode", lambda: False)
    notify._recent.clear()
    with db.tx() as conn:
        assert notify._deliver(conn, 1, "svc", "Alarm", "The alarm went off") == (False, "down")
        assert notify._deliver(conn, 1, "svc", "Alarm", "The alarm went off") == (True, "")
        assert notify._deliver(conn, 1, "svc", "Alarm", "The alarm went off") == (True, "")
    assert len(sent) == 2
