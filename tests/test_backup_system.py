"""The system backup after a restore (docs/backup.md): the services of the plugins keep their token, the own price sources come along, nothing readable
is in the file without a passphrase, and what runs meanwhile picks up the restored settings."""

import io
import json
import zipfile

import pytest
from tests.test_backup_secrets import _car_with_secrets
from tests.test_pluginsvc import ECHO, MANIFEST, _install, make_zip

from carassistant import (
    addons,
    backup,
    backupsecrets,
    chargeproviders,
    config,
    connectors,
    db,
    fuelproviders,
    pluginsvc,
    push,
    vault,
    web,
)

PASSPHRASE = "correct horse battery"
FILED = {**MANIFEST, "connection_file": {"name": "link.cfg", "template": "token={token}\nvehicle={vehicle}"}}
GUIDED = {**FILED, "setup": {"steps": [{"id": "token", "title": "Token", "token": True}]}}
SOURCE = {"countries": ["DE"], "items": "results", "fields": {"lat": "lat", "lon": "lon"}, "key": {"param": "k"}}


@pytest.fixture(autouse=True)
def quick_scrypt(monkeypatch):
    monkeypatch.setattr(backupsecrets, "SCRYPT_N", 2**10)


@pytest.fixture()
def cleanup():
    yield
    pluginsvc.stop_all()
    pluginsvc._stop.clear()


def _new_system(monkeypatch, tmp_path):
    """An empty data folder: another secret.key, no files, no packages."""
    folder = tmp_path / "new-system"
    folder.mkdir()
    monkeypatch.setenv("CARASSISTANT_DATA", str(folder))
    config.forget_settings()
    config.forget_external()
    db.migrate()


def _plugin_with_token(client, manifest):
    """A plugin with a service, set up, its token in the car's file and with the service."""
    vid, pk = _install(client, manifest=manifest)
    with db.tx() as conn:
        token = addons.new_token(conn, vid, addons.get(conn, vid, pk))
        addons.set_up(conn, vid, addons.get(conn, vid, pk), {"greeting": "hello"})
        addons.set_active(conn, addons.get(conn, vid, pk), True)
    pluginsvc.write_token(_addon(vid, pk), token)
    return vid, pk, token


def _addon(vid, pk):
    with db.tx() as conn:
        return addons.get(conn, vid, pk)


def _prepared(vid, pk) -> str:
    """What the supervisor does before a start: the token the service gets."""
    with db.tx() as conn:
        folder, token = pluginsvc._prepare_run(conn, addons.get(conn, vid, pk))
    if token:
        assert (folder / ".token").read_text() == token
    return token


def _start(vid, pk, manifest):
    """The package files (after a restore they are fetched again), the approval, the environment and one round of supervision."""
    raw, _sha = make_zip({"service/main.py": ECHO})  # (stored under the checksum that was installed: a zip made again differs by its times)
    pluginsvc.store_package(manifest["id"], raw, _addon(vid, pk)["pkg_sha"], manifest["service"]["entry"])
    with db.tx() as conn:
        assert pluginsvc.approve(conn, addons.get(conn, vid, pk)) is None
    pluginsvc._install(pk)
    pluginsvc.tick()
    assert pluginsvc.running(pk)


@pytest.mark.parametrize("manifest", [FILED, GUIDED], ids=["connection-file", "guide"])
def test_a_service_gets_its_kept_token_back_on_a_new_system(client, monkeypatch, tmp_path, manifest):
    vid, pk, token = _plugin_with_token(client, manifest)
    raw = backup.create(PASSPHRASE)
    _new_system(monkeypatch, tmp_path)
    backup.restore(raw, PASSPHRASE)
    assert _prepared(vid, pk) == token
    with db.tx() as conn:
        assert connectors.verify(conn, token) is not None  # the car keeps delivering


@pytest.mark.parametrize("manifest", [FILED, GUIDED], ids=["connection-file", "guide"])
def test_without_the_passphrase_the_token_of_the_car_stays_and_the_card_asks_for_it(client, monkeypatch, tmp_path, cleanup, manifest):
    vid, pk, token = _plugin_with_token(client, manifest)
    raw = backup.create()
    _new_system(monkeypatch, tmp_path)
    backup.restore(raw)
    _start(vid, pk, manifest)
    with db.tx() as conn:
        assert connectors.verify(conn, token) is not None and conn.execute("SELECT COUNT(*) FROM api_tokens").fetchone()[0] == 1
    addon = _addon(vid, pk)
    assert addon["svc_error"] == pluginsvc.NO_TOKEN and pluginsvc.state(pk, addon) == "error"
    pluginsvc.tick()  # the note is no reason to stop the service, nor a set-up that failed
    assert pluginsvc.running(pk) and pluginsvc.progress() == {"busy": False, "failed": []}
    assert "has no access token" in client.get(f"/v/{vid}/plugins").text


@pytest.mark.parametrize("passphrase", [PASSPHRASE, ""], ids=["saved", "typed"])
def test_step_2_of_the_guide_gives_the_service_the_existing_token(client, monkeypatch, tmp_path, passphrase):
    vid, pk, token = _plugin_with_token(client, GUIDED)
    raw = backup.create(passphrase or None)
    _new_system(monkeypatch, tmp_path)
    backup.restore(raw, passphrase)
    file = pluginsvc.run_dir("echo-svc", vid) / ".token"
    assert not file.exists()
    how = {"token_mode": "saved"} if passphrase else {"token_mode": "existing", "have_token": token}
    assert client.post(f"/v/{vid}/plugins/{pk}/guide/next", data={"greeting": "hello", **how}).status_code == 200
    assert file.read_text() == token


@pytest.mark.parametrize("manifest", [MANIFEST, FILED], ids=["service-only", "connection-file"])
def test_a_token_renewed_after_the_backup_makes_way_for_the_one_of_the_backup(client, manifest):
    vid, pk = _install(client, manifest=manifest)
    with db.tx() as conn:
        addons.set_up(conn, vid, addons.get(conn, vid, pk), {"greeting": "hello"})
    old = _prepared(vid, pk)
    raw = backup.create()
    with db.tx() as conn:
        new = addons.new_token(conn, vid, addons.get(conn, vid, pk))
    pluginsvc.write_token(_addon(vid, pk), new)
    backup.restore(raw)
    assert _prepared(vid, pk) == old != new


def test_the_own_price_sources_come_along(client, monkeypatch, tmp_path):
    for module, name in ((fuelproviders, "my-fuel"), (chargeproviders, "my-charge")):
        module.user_dir().mkdir()
        (module.user_dir() / f"{name}.json").write_text(json.dumps({"id": name, "url": f"https://{name}.example.com/near", **SOURCE}))
    raw = backup.create()
    _new_system(monkeypatch, tmp_path)
    fuelproviders.user_dir().mkdir()
    (fuelproviders.user_dir() / "other.json").write_text("{}")
    backup.restore(raw)
    assert "my-fuel" in fuelproviders.load() and "my-charge" in chargeproviders.load()
    assert [p.name for p in fuelproviders.user_dir().iterdir()] == ["my-fuel.json"]  # a restore replaces what was there

    # a file of an older format knows no own sources: the ones of this system stay
    older = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(raw)) as zf, zipfile.ZipFile(older, "w") as out:
        for name in zf.namelist():
            if name == "manifest.json":
                out.writestr(name, json.dumps({**json.loads(zf.read(name)), "format": 2}))
            elif "providers/" not in name:
                out.writestr(name, zf.read(name))
    backup.restore(older.getvalue())
    assert "my-fuel" in fuelproviders.load() and "my-charge" in chargeproviders.load()


KEYS = {
    "int.tankerkoenig.api_key": "tk-made-up-key",
    "int.fuelkey.my-fuel": "fuel-made-up-key",
    "int.chargekey.ocm": "charge-made-up-key",
    "sim.token.1": "ca_made-up-token-of-the-demo-player",
}


def _with_readable_secrets(client):
    car, _token = _car_with_secrets(client)
    with db.tx() as conn:
        for key, value in KEYS.items():
            db.set_setting(conn, key, value)
        conn.execute("UPDATE module_rows SET data = ?", (json.dumps({"addr": "01", "code": "4711-made-up"}),))
    return car


def _readable() -> tuple[dict, str | None]:
    """The keys and the access code as the app reads them now."""
    with db.tx() as conn:
        code = json.loads(conn.execute("SELECT data FROM module_rows").fetchone()[0]).get("code")
        return {key: db.get_setting(conn, key) for key in KEYS}, code


def _database_of(raw: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        return zf.read("carassistant.db")


@pytest.mark.parametrize("passphrase", [None, PASSPHRASE], ids=["plain", "passphrase"])
def test_no_access_code_and_no_price_key_is_readable_in_the_file(client, monkeypatch, tmp_path, passphrase):
    _with_readable_secrets(client)
    raw = backup.create(passphrase)
    for secret in [*KEYS.values(), "4711-made-up"]:
        assert secret.encode() not in _database_of(raw), secret
    assert _readable() == (KEYS, "4711-made-up")  # only the copy was touched

    backup.restore(raw, passphrase or "")  # on the same system everything is back
    assert _readable() == (KEYS, "4711-made-up")

    _new_system(monkeypatch, tmp_path)
    backup.restore(raw, passphrase or "")
    if passphrase:  # sealed in the block: they travel
        assert _readable() == (KEYS, "4711-made-up")
    else:  # sealed by another system: left out, never handed on as they are
        assert _readable() == (dict.fromkeys(KEYS), None)


def test_a_login_that_asked_to_be_done_again_still_asks(client, monkeypatch, tmp_path):
    with db.tx() as conn:
        for state in ("login_required", "ok"):
            conn.execute(
                "INSERT INTO connections(plugin, step, secret, state, error, updated) VALUES('p', ?, ?, ?, '', '2026-01-01')",
                (state, vault.encrypt("{}"), state),
            )
    raw = backup.create(PASSPHRASE)
    _new_system(monkeypatch, tmp_path)
    backup.restore(raw, PASSPHRASE)
    with db.tx() as conn:
        for row in conn.execute("SELECT step, state, secret FROM connections"):
            assert row["state"] == row["step"] and vault.decrypt(row["secret"]) == "{}"


def _restore_page(client, raw, **data):
    res = client.post("/settings/restore", files={"backup": ("b.zip", raw, "application/zip")}, data={"confirm": "1", **data})
    assert res.status_code == 303, res.text[:300]
    return res.headers["location"]


def test_no_service_runs_while_the_system_is_replaced(client, monkeypatch, cleanup):
    vid, pk, _token = _plugin_with_token(client, MANIFEST)
    _start(vid, pk, MANIFEST)
    old = pluginsvc._procs[pk]["proc"]
    raw = backup.create()
    with db.tx() as conn:
        addons.set_up(conn, vid, addons.get(conn, vid, pk), {"greeting": "changed after the backup"})
    seen, real = [], backup.restore

    def restore(*args):
        seen.append(old.poll() is not None)  # stopped before the data is replaced
        pluginsvc.tick()  # the supervision goes on meanwhile and starts nothing
        seen.append(not pluginsvc.running(pk))
        return real(*args)

    monkeypatch.setattr(backup, "restore", restore)
    _restore_page(client, raw)
    assert seen == [True, True]
    pluginsvc.tick()
    assert pluginsvc.running(pk)
    assert json.loads((pluginsvc.run_dir("echo-svc", vid) / "settings.json").read_text())["greeting"] == "hello"


def test_the_mqtt_connection_is_made_again_with_the_restored_settings(client, monkeypatch):
    with db.tx() as conn:
        db.set_setting(conn, "int.mqtt.host", "broker.invalid")
    raw = backup.create()
    with db.tx() as conn:
        db.set_setting(conn, "int.mqtt.host", None)
    calls = []
    monkeypatch.setattr(web.publisher, "stop", lambda: calls.append("stop"))
    monkeypatch.setattr(web.publisher, "start", lambda: calls.append(config.stored_setting("int.mqtt.host")))
    _restore_page(client, raw)
    assert calls == ["stop", "broker.invalid"]


def test_phones_that_can_never_be_reached_again_leave_the_list(client, monkeypatch, tmp_path):
    with db.tx() as conn:
        user = conn.execute("INSERT INTO users(username, created_at) VALUES('anna', '2026-01-01')").lastrowid
        push.public_key(conn)
        push.add_device(conn, user, {"endpoint": "https://push.example.com/abcdefgh", "keys": {"p256dh": "p" * 30, "auth": "a" * 16}})
    raw, plain = backup.create(PASSPHRASE), backup.create()

    def phones():
        with db.tx() as conn:
            return len(push.devices(conn, user))

    assert backup.restore(plain) is False and phones() == 1  # the same system: the key is still readable
    _new_system(monkeypatch, tmp_path)
    assert backup.restore(raw, PASSPHRASE) is False and phones() == 1  # the key travelled
    assert backup.restore(raw) is True and phones() == 0
    backup.restore(raw, PASSPHRASE)
    (config.data_dir() / "secret.key").unlink()  # yet another system
    vault._fernet = vault._path = None
    assert backup.restore(plain) is True and phones() == 0


def test_the_restore_says_when_something_has_to_be_set_up_again(client):
    with db.tx() as conn:
        db.set_setting(conn, "push.vapid_private", vault.encrypt("-----KEY-----"))
    raw = backup.create(PASSPHRASE)
    assert "m=restored_part" in _restore_page(client, raw, no_secrets="1")
    assert _restore_page(client, raw, passphrase=PASSPHRASE).endswith("m=restored")


def test_the_backup_card_names_the_configuration_of_the_add_on(client):
    assert "Configuration tab of the add-on" in client.get("/settings/system").text
