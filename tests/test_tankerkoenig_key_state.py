"""The card of the price sources says whether the Tankerkönig key works: connected, rejected, an error of the service, not reachable - or not looked at yet."""

import requests
from tests.test_web import create_vehicle, slug

from carassistant import config, db, stations


class _Answer:
    def __init__(self, payload):
        self._payload = payload

    def json(self):
        return self._payload


def _save_key(client, vid):
    data = {"id": "tankerkoenig", "api_key": "abc-123", "back": f"/v/{slug(vid)}/fuel?fs=1"}
    assert client.post("/settings/fuelkey", data=data, follow_redirects=False).status_code == 303
    config.forget_settings()


def _state(monkeypatch, answer):
    def get(url, **kw):
        if isinstance(answer, Exception):
            raise answer
        return _Answer(answer)

    monkeypatch.setattr(stations.requests, "get", get)
    return stations._real_check()


def test_the_answer_of_the_service_becomes_the_state_of_the_key(client, monkeypatch):
    create_vehicle(client)
    _save_key(client, 1)
    assert _state(monkeypatch, {"ok": True, "stations": []}) == "ok"
    assert _state(monkeypatch, {"ok": False, "message": "apikey nicht angegeben, falsch, oder ..."}) == "rejected"
    assert (
        _state(monkeypatch, {"ok": False, "message": "Key existiert nicht oder ist deaktiviert"}) == "rejected"
    )  # what the service really says
    assert _state(monkeypatch, {"ok": False, "message": "Zu viele Anfragen"}) == "error"
    assert _state(monkeypatch, requests.ConnectionError("no route")) == "unreachable"
    with db.tx() as conn:
        assert db.get_setting(conn, stations.KEY_STATE, "") == "unreachable" and db.get_setting(conn, stations.KEY_CHECKED, "")


def test_the_card_names_the_state_and_the_key_never_leaves_it(client, monkeypatch):
    create_vehicle(client)
    page = lambda: client.get(f"/v/{slug(1)}/fuel?fs=1").text  # noqa: E731
    assert "Schlüssel nötig" in page() or "key needed" in page()
    _save_key(client, 1)
    assert "noch nicht geprüft" in page() or "not checked yet" in page()
    _state(monkeypatch, {"ok": False, "message": "apikey falsch"})
    assert "Schlüssel abgelehnt" in page() or "key rejected" in page()
    _state(monkeypatch, {"ok": True})
    html = page()
    assert ("Verbunden" in html or "connected" in html) and "abc-123" not in html
    # removing the key takes the note with it
    client.post("/settings/fuelkey", data={"id": "tankerkoenig", "remove": "1", "back": f"/v/{slug(1)}/fuel"}, follow_redirects=False)
    config.forget_settings()
    assert "Schlüssel nötig" in page() or "key needed" in page()
