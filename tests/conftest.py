import os
import re
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "carassistant" / "app"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))  # demo_data: the made-up car of the sources repository


_PACKAGE_LINK = re.compile(rb"(/v/([^/\"'\s<>?#&]+)/(?:plugins|integrations)/)([a-z0-9][a-z0-9_-]+)(?![\w-])")


def _numbers_for_names(body: bytes) -> bytes:
    """/v/<car>/plugins/<package id>/... -> /v/<car>/plugins/<number>/... (only for a package that is installed on that car)."""
    if b"/plugins/" not in body and b"/integrations/" not in body:
        return body
    from carassistant import db

    with db.tx() as conn:
        rows = conn.execute(
            "SELECT va.id, va.addon_id, v.id AS vid, v.slug FROM vehicle_addons va JOIN vehicles v ON v.id = va.vehicle_id"
        ).fetchall()
    ids = {}
    for r in rows:
        ids[(str(r["vid"]), r["addon_id"])] = r["id"]
        ids[(r["slug"], r["addon_id"])] = r["id"]

    def swap(m):
        pk = ids.get((m[2].decode(), m[3].decode()))
        return m[1] + str(pk).encode() if pk is not None else m[0]

    return _PACKAGE_LINK.sub(swap, body)


@pytest.fixture(autouse=True)
def _forget_what_home_assistant_said():
    """The answers of Home Assistant and of the Supervisor are remembered for a few seconds (ha._cache). A test must not see an answer that another test on the
    same worker left behind: which tests share a worker changes whenever a test is added, and a test that asks for the published port failed on the CI that way."""
    from carassistant import ha

    ha._cache.clear()
    yield
    ha._cache.clear()


@pytest.fixture(autouse=True)
def _no_live_connection_left_over():
    """The live connections to a diagnostic plug are kept in the process, by the number of the car - which is 1 in almost every test. One left open by a test made
    the buttons of the next test on the same worker answer "busy" (and send a ``session`` with them)."""
    from carassistant import diagsession

    diagsession._SESSIONS.clear()
    diagsession._READY.clear()
    yield
    diagsession._SESSIONS.clear()
    diagsession._READY.clear()


@pytest.fixture(autouse=True)
def _saving_a_key_asks_no_server(monkeypatch):
    """Saving the Tankerkönig key looks at it once online (stations.check_tankerkoenig_key). A test never asks the real service: it says "not looked at"; a
    test of the look itself puts requests.get in its place and calls ``stations.check_tankerkoenig_key`` through the name it keeps in ``_real_check``."""
    from carassistant import stations

    stations._real_check = getattr(stations, "_real_check", stations.check_tankerkoenig_key)
    monkeypatch.setattr(stations, "check_tankerkoenig_key", lambda: "")


@pytest.fixture(autouse=True)
def _no_place_names_in_the_background(monkeypatch):
    """A second after a trip arrives the app fills its place names in a thread of its own. A test that reads a page twice, or counts what it fills itself,
    must not race it: none is started in tests (the tests of place names call ``fill_missing`` themselves)."""
    from carassistant import places

    monkeypatch.setattr(places, "kick", lambda: None)


@pytest.fixture(scope="session")
def _database_template(tmp_path_factory):
    """A migrated, empty database, made once per worker: every test starts from a copy (all migrations for every test cost minutes per run)."""
    from carassistant import config, db

    folder = tmp_path_factory.mktemp("dbtemplate")
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("CARASSISTANT_DATA", str(folder))
        patch.setenv("CARASSISTANT_DEV", "1")
        config.forget_settings()
        db.migrate()
        conn = db.connect()
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")  # everything into the one file before it is copied
        conn.close()
    config.forget_settings()
    return folder


@pytest.fixture()
def env(tmp_path, monkeypatch, _database_template):
    from carassistant import config, ha

    config.forget_external()
    config.forget_settings()  # the remembered external address belongs to one test
    ha._cache.clear()  # the answers of Home Assistant are remembered for a short time
    monkeypatch.setenv("CARASSISTANT_DATA", str(tmp_path))
    monkeypatch.setenv("CARASSISTANT_DEV", "1")
    for var in ("CARASSISTANT_TANKERKOENIG_KEY", "MQTT_HOST", "SUPERVISOR_TOKEN"):
        monkeypatch.delenv(var, raising=False)
    from carassistant import addons_web, db, sources

    monkeypatch.setattr(
        sources, "BUNDLE", tmp_path / "no-stdsource"
    )  # the tests read the sources they fake, not the copy that came with the app

    def no_internet(*_args, **_kwargs):
        raise sources.SourceError("err.src_net")

    if sources._http.__name__ == "_http":  # (a test file that fakes the sources has done so already)
        monkeypatch.setattr(sources, "_http", no_internet)  # no test reaches the real internet by accident
    addons_web._token_tries.clear()  # the memory of wrong token guesses belongs to one test
    from carassistant import notify

    notify._recent.clear()  # so does the memory of messages just sent
    from carassistant import refuel_detect

    refuel_detect._floor.clear()  # and the tank levels of a rise in progress
    shutil.copytree(_database_template, tmp_path, dirs_exist_ok=True)
    db.migrate()  # (nothing left to run: only what every start of the app does)
    with db.tx() as conn:
        db.set_setting(conn, "setup.language", "1")  # tests start after the first-start language choice
        db.set_setting(conn, "app.update.check", "0")  # on by default in the app; no test looks for updates by accident
    return tmp_path


@pytest.fixture()
def conn(env):
    from carassistant import db

    with db.tx() as c:
        yield c


@pytest.fixture()
def vehicle(conn):
    vid = conn.execute("INSERT INTO vehicles(name, fuel_type) VALUES('Test Car', 'petrol')").lastrowid
    return vid


@pytest.fixture()
def client(env):
    from fastapi.testclient import TestClient

    from carassistant.web import app

    class PlainClient(TestClient):
        """The pages carry a no-break space between a figure and its unit (glue.py); the tests read them with plain spaces, ``keep_nbsp = True`` shows the real bytes."""

        keep_nbsp = False
        keep_package_names = False  # True: read the package addresses as they are written (/plugins/<package id>/...)
        follow_legacy = True  # a plugin asked for under its OLD word (/integrations/<id>/...) is sent to /plugins/<id>/... (307): the tests follow it, so the old addresses stay tested; a test of the redirect itself sets this to False

        def request(self, *args, **kwargs):
            response = super().request(*args, **kwargs)
            if (
                self.follow_legacy
                and response.status_code == 307
                and re.search(r"/(plugins|integrations)/\d+", str(args[1] if len(args) > 1 else kwargs.get("url", "")))
            ):
                args = (args[0], response.headers["location"], *args[2:]) if len(args) > 1 else args
                if len(args) <= 1:
                    kwargs["url"] = response.headers["location"]
                response = super().request(*args, **kwargs)
            if not self.keep_package_names and "text/html" in response.headers.get("content-type", ""):
                response._content = _numbers_for_names(
                    response.content
                )  # the pages say /plugins/<package id>; most tests know a package by its number
            if not self.keep_nbsp and "text/html" in response.headers.get("content-type", ""):
                response._content = response.content.replace("\u00a0".encode(), b" ")
            return response

    return PlainClient(app, follow_redirects=False)


def demo_car(client=None, electric: bool = False, phev: bool = False) -> int:
    """A filled-in made-up car (tools/demo_data.py) with an installed 'Demo connector' plugin row; returns its id."""
    import json

    import demo_data

    from carassistant import db

    with db.tx() as conn:
        vid = demo_data.create(conn, electric=electric, phev=phev)
        manifest = {
            "id": "demo-connector",
            "kind": "plugin",
            "name": "Demo connector",
            "version": "1",
            "description": "",
            "author": "",
            "homepage": "",
            "settings": [],
        }
        conn.execute(
            "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, status, settings, created_at) VALUES(?, 'plugin', 'demo-connector', ?, 'configured', '{}', '2026-01-01')",
            (vid, json.dumps(manifest)),
        )
    return vid


def pytest_terminal_summary(terminalreporter):
    """On GitHub the log of a failed run cannot be read without signing in, but *annotations* can (the public check-runs API shows them): every failed
    test becomes one ``::error`` line, so a red run says which test failed and why - ``curl .../check-runs/<id>/annotations``. An error in a fixture (set-up or
    tear-down, or a file that cannot be collected) is no failed test, but it makes the run red all the same: it is written down too."""
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    failed = [("FAILED", r) for r in terminalreporter.stats.get("failed", [])]
    errors = [("ERROR", r) for r in terminalreporter.stats.get("error", [])]
    for kind, report in (failed + errors)[:10]:
        text = (getattr(report, "longreprtext", "") or "")[-1800:]
        text = text.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        when = f"{getattr(report, 'when', None) or 'collect'} " if kind == "ERROR" else ""
        # (a property of the command: no ":" and no ",")
        title = f"{when}{report.nodeid}".replace("::", " > ").replace(",", "%2C").replace(":", "%3A")
        terminalreporter.write_line(f"::error title={kind} {title}::{text}")


def pytest_sessionfinish():
    """The demo data the browser tests seeded once goes away with the run."""
    if "browser_app" in sys.modules:
        sys.modules["browser_app"].drop_seeds()
