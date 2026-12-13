from carassistant import appupdate, ha, pluginsvc, selfupdate


def _home_assistant(monkeypatch, state="on", features=8):
    monkeypatch.setattr(ha, "available", lambda: True)
    monkeypatch.setattr(ha, "_self_info", lambda: {"name": "Car Assistant", "version": "1.0.0", "network": {}})
    entity = {
        "entity_id": "update.car_assistant_update",
        "state": state,
        "attributes": {"title": "Car Assistant", "installed_version": "1.0.0", "latest_version": "1.1.0", "supported_features": features},
    }
    other = {"entity_id": "update.other", "state": "on", "attributes": {"title": "Other", "installed_version": "1.0.0"}}
    monkeypatch.setattr(ha, "_get", lambda path: [other, entity] if path == "/states" else None)
    selfupdate.forget()


def _posts(monkeypatch, status=200):
    seen = []

    class Answer:
        status_code = status

    monkeypatch.setattr(ha.requests, "post", lambda url, **kw: seen.append((url, kw["json"])) or Answer())
    return seen


def test_the_entity_of_this_app_is_found_and_installed_with_a_backup(env, monkeypatch):
    _home_assistant(monkeypatch)
    seen = _posts(monkeypatch)
    assert selfupdate.info()["latest"] == "1.1.0"
    assert selfupdate.install() is True
    assert seen[0][0].endswith("/services/update/install")
    assert seen[0][1] == {"entity_id": "update.car_assistant_update", "backup": True}


def test_nothing_to_install_and_a_refusal_say_no(env, monkeypatch):
    _home_assistant(monkeypatch, state="off")
    seen = _posts(monkeypatch)
    assert selfupdate.install() is False and not seen
    _home_assistant(monkeypatch, features=0)
    seen = _posts(monkeypatch, status=500)
    assert selfupdate.install() is False
    assert seen[0][1] == {"entity_id": "update.car_assistant_update"}  # no backup where Home Assistant cannot make one


def test_the_app_waits_while_a_package_is_being_set_up(client, monkeypatch):
    _home_assistant(monkeypatch)
    seen = _posts(monkeypatch)
    monkeypatch.setattr(pluginsvc, "progress", lambda: {"busy": True, "failed": []})
    assert client.post("/settings/app-update/install").status_code == 409 and not seen
    monkeypatch.setattr(pluginsvc, "progress", lambda: {"busy": False, "failed": []})
    assert client.post("/settings/app-update/install").json() == {"ok": True} and len(seen) == 1


def test_the_card_offers_the_app_update(client, monkeypatch):
    _home_assistant(monkeypatch)
    appupdate.forget()
    page = client.get("/settings/system").text
    assert "data-app-url=" in page and "v1.1.0" in page
    assert client.get("/settings/app-update/state").json()["busy"] is False
