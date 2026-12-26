"""A real app on a free port with the demo cars (and, when asked, one package installed on the first car), for the tests that drive a real browser
(tools/cdp.py). Not a test file."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

INSTALL = (
    "import json, sys; from carassistant import addons, db\n"
    "with db.tx() as conn:\n"
    "    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']\n"
    "    source = conn.execute('SELECT id FROM sources LIMIT 1').fetchone()['id']\n"
    "    pk = addons.add(conn, vid, addons.parse_package(json.dumps(json.loads(sys.argv[2])).encode()), source, '0' * 64)\n"
    "    conn.execute('UPDATE vehicle_addons SET active = 1 WHERE id = ?', (pk,))\n"
    "    print(pk)\n"
)

OFFER = (  # the source offers a newer version of a package and keeps its changelog (as if it had been read a minute ago: nothing goes online)
    "import json, sys, time; from datetime import UTC, datetime; from carassistant import db\n"
    "spec = json.loads(sys.argv[1])\n"
    "for _ in range(600):  # the app lists its copy of the standard source when it starts, without holding the database while it waits: seed AFTER that, or it is overwritten\n"
    "    with db.tx() as conn:\n"
    "        if conn.execute('SELECT COUNT(*) FROM source_packages').fetchone()[0]:\n"
    "            break\n"
    "    time.sleep(0.05)\n"
    "time.sleep(1.5)\n"
    "with db.tx() as conn:\n"
    "    source = conn.execute('SELECT id FROM sources LIMIT 1').fetchone()['id']\n"
    "    conn.execute('DELETE FROM source_packages WHERE source_id = ? AND kind = ? AND pkg_id = ?', (source, spec['kind'], spec['id']))\n"
    "    conn.execute('INSERT INTO source_packages(source_id, kind, pkg_id, name, description, version, icon) VALUES(?,?,?,?,?,?,?)', "
    "(source, spec['kind'], spec['id'], spec['name'], '', spec['version'], ''))\n"
    "    now = datetime.now(UTC).isoformat(timespec='seconds')\n"
    "    for path, body in spec.get('files', {}).items():\n"
    "        conn.execute('INSERT INTO source_cache(source_id, path, etag, body, checked_at) VALUES(?,?,?,?,?) "
    "ON CONFLICT(source_id, path) DO UPDATE SET body = excluded.body, checked_at = excluded.checked_at', (source, path, 'x', body.encode(), now))\n"
)


CLICK_AT = """new Promise(function (resolve) {
  var el = document.querySelector(%s);
  if (!el) { resolve(null); return; }
  el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
  requestAnimationFrame(function () { requestAnimationFrame(function () {
    var r = el.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, top = document.elementFromPoint(x, y);
    resolve(JSON.stringify({x: x, y: y, hit: !!top && (top === el || el.contains(top)), on: top ? top.tagName + '.' + String(top.className).slice(0, 40) : null}));
  }); });
})"""


def click(b, selector: str) -> None:
    """A real click with the mouse at the middle of the element - what a person does - once nothing covers it."""
    got = None
    for _ in range(25):
        raw = b.run(CLICK_AT % json.dumps(selector))
        assert raw, f"{selector}: not on the page"
        got = json.loads(raw)
        if got["hit"]:
            break
        time.sleep(0.2)
    assert got and got["hit"], f"{selector}: something else is in the way ({got and got['on']})"
    for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
        b.call("Input.dispatchMouseEvent", type=kind, x=got["x"], y=got["y"], button="left", clickCount=1)


QUIET = (  # the first demo car has nothing to report: no message of the car, no job and no appointment due (the calm tiles of the Security page)
    "import sqlite3, sys; db = sqlite3.connect(sys.argv[1] + '/carassistant.db'); db.execute('DELETE FROM tasks'); db.execute('DELETE FROM appointments'); "
    "db.execute(\"UPDATE live SET value = '{}' WHERE key = 'warnings'\"); "
    "db.execute(\"DELETE FROM live WHERE key IN ('service_due_days', 'service_due_km', 'oil_change_due_days', 'oil_change_due_km')\"); db.commit()"
)

FRESH = (  # a fresh installation with a car: nobody has an account yet and the first-start guide is not finished (the state the guide's pages are made for)
    "import sqlite3, sys; db = sqlite3.connect(sys.argv[1] + '/carassistant.db'); db.execute('DELETE FROM users'); "
    "db.execute(\"DELETE FROM settings WHERE key = 'setup.access_done'\"); db.commit()"
)


SOURCE_ERROR = (  # the sources stand in the state a failed reading leaves (set after the start: the app reads the copy that came with it when it starts and clears the error)
    "import sqlite3, sys, time; db = sqlite3.connect(sys.argv[1] + '/carassistant.db')\n"
    "for _ in range(600):  # after the app's first listing of its copy of the standard source (it clears the error when it is done)\n"
    "    if db.execute('SELECT COUNT(*) FROM source_packages').fetchone()[0]:\n"
    "        break\n"
    "    time.sleep(0.05)\n"
    "time.sleep(1.5)\n"
    "db.execute('UPDATE sources SET error = ?', (sys.argv[2],)); db.commit()"
)


NO_DAILY_LOOK = (  # the app reads the sources over the NETWORK once after its start (the daily look, on by default): an answer that comes late would
    # overwrite what a test has set up for them - switched off before the app starts
    "from carassistant import appupdate, db\nwith db.tx() as conn:\n    db.set_setting(conn, appupdate.SETTING, '0')\n"
)


def _answers(server: subprocess.Popen, url: str, seconds: float) -> bool:
    """True when ``url`` answers while OUR process is still running (a port taken by somebody else must not count)."""
    end = time.time() + seconds
    while time.time() < end and server.poll() is None:
        try:
            urllib.request.urlopen(url, timeout=2).read()
            return server.poll() is None
        except Exception:
            time.sleep(0.05)
    return False


_SEEDS: dict[tuple, Path] = {}  # (phev, extra environment) -> a folder with the seeded demo data


def drop_seeds() -> None:
    while _SEEDS:
        shutil.rmtree(_SEEDS.popitem()[1], ignore_errors=True)


def _seed(data: Path, env: dict, phev, extra_env) -> None:
    """The demo cars in ``data``: seeded once, then copied (a seed costs about a second and nearly every browser test needs one)."""
    key = (bool(phev), tuple(sorted((extra_env or {}).items())))
    if key not in _SEEDS:
        folder = Path(tempfile.mkdtemp(prefix="ca-seed-"))
        seed = f"import sys; from pathlib import Path; import make_screenshots as ms; ms.seed(Path(sys.argv[1]), 'en', phev={phev})"
        subprocess.run(
            [sys.executable, "-c", seed, str(folder)],
            check=True,
            env={**env, "CARASSISTANT_DATA": str(folder)},
            capture_output=True,
            timeout=120,
        )
        _SEEDS[key] = folder
    shutil.copytree(_SEEDS[key], data, dirs_exist_ok=True)


def _stop(server: subprocess.Popen) -> None:
    server.terminate()
    try:
        server.wait(timeout=10)
    except subprocess.TimeoutExpired:
        server.kill()
        server.wait(timeout=10)


@contextmanager
def serving(env: dict, command: list[str] | None = None, seconds: float = 90, tries: int = 2):
    """Starts the app on a free port and yields its address. A start that does not answer (the port was taken in the meantime, a slow machine)
    is tried once more on another port; when that fails too, the error carries what the app itself wrote."""
    import make_screenshots as ms

    for attempt in range(1, tries + 1):
        port = ms.free_port()
        with tempfile.TemporaryFile() as out:
            server = subprocess.Popen(
                command or [sys.executable, "-m", "carassistant"], env={**env, "CARASSISTANT_PORT": str(port)}, stdout=out, stderr=out
            )
            base = f"http://127.0.0.1:{port}"
            try:
                if _answers(server, base + "/healthz", seconds):
                    try:
                        yield base
                    except BaseException:  # a test failed: what the app itself wrote says why (a 500 shows its traceback only there)
                        out.seek(0)
                        print(f"--- the app's own output ---\n{out.read()[-6000:].decode(errors='replace')}", file=sys.stderr)
                        raise
                    return
            finally:
                _stop(server)
            out.seek(0)
            said = out.read()[-4000:].decode(errors="replace")
        print(f"the app did not start (try {attempt} of {tries}): {base}\n{said}", file=sys.stderr)
    raise SystemExit(f"the app did not start: {base}\n{said}")


@contextmanager
def running_app(
    package: dict | None = None,
    extra_env: dict | None = None,
    offer: dict | None = None,
    guide: bool | str = False,
    quiet: bool = False,
    phev: bool = False,
    prepare: str | None = None,
    source_error: str | None = None,
):
    """Yields ``(base, slug, pk)``: the address of the app, the slug of the first demo car and the id of the installed package (or None).
    ``phev``: a third demo car, a plug-in hybrid (``demo-hybrid``: petrol AND electricity). ``quiet``: the first demo car has no message and nothing due. ``guide``: ``True``: the demo cars without an account, the first-start guide still going on; ``"empty"``: a really fresh installation - no car, no account (the guide's own page for the first car). ``extra_env``: more variables for the app (for example the address and token of a made-up Home Assistant). ``prepare``: a Python snippet run after the package is installed and before the app starts - it gets the slug of the car and the id of the package
    (``sys.argv[1]``, ``sys.argv[2]``; ``None`` without a package) and may set the package up further (a token, stored values, the approval). ``offer``: the source offers a newer
    version of a package - ``{"kind", "id", "name", "version", "files": {path of the source: text}}`` (the files are kept as if read a minute ago)."""
    import make_screenshots as ms

    with tempfile.TemporaryDirectory() as tmp:
        data = Path(tmp) / "app"
        data.mkdir()
        env = {
            **os.environ,
            "PYTHONPATH": os.pathsep.join([str(ROOT / "carassistant" / "app"), str(ROOT / "tools"), str(ROOT)]),
            "CARASSISTANT_DATA": str(data),
            "CARASSISTANT_DEV": "1",
            **(extra_env or {}),
        }
        if guide != "empty":  # (a data folder nobody has touched is the fresh installation: the app makes its own database)
            _seed(data, env, phev, extra_env)
        if guide is True:
            subprocess.run([sys.executable, "-c", FRESH, str(data)], check=True, env=env, capture_output=True, timeout=60)
        if quiet:
            subprocess.run([sys.executable, "-c", QUIET, str(data)], check=True, env=env, capture_output=True, timeout=60)
        pk = None
        if package is not None:
            done = subprocess.run(
                [sys.executable, "-c", INSTALL, ms.DIESEL, json.dumps(package)],
                check=True,
                env=env,
                capture_output=True,
                timeout=60,
                cwd=ROOT,
                text=True,
            )
            pk = int(done.stdout.strip().splitlines()[-1])
        if prepare:
            subprocess.run(
                [sys.executable, "-c", prepare, ms.DIESEL, str(pk)], check=True, env=env, capture_output=True, timeout=60, cwd=ROOT
            )
        if offer is not None or source_error:
            subprocess.run([sys.executable, "-c", NO_DAILY_LOOK], check=True, env=env, capture_output=True, timeout=60, cwd=ROOT)
        with serving(env) as base:
            if offer is not None:  # after the start: the app lists the copy of the standard source when it starts
                subprocess.run(
                    [sys.executable, "-c", OFFER, json.dumps(offer)], check=True, env=env, capture_output=True, timeout=60, cwd=ROOT
                )
            if source_error:  # the key of the error every source shows (``err.src_stale``: "the source did not answer ..."): no network needed to see that state
                subprocess.run(
                    [sys.executable, "-c", SOURCE_ERROR, str(data), source_error],
                    check=True,
                    env=env,
                    capture_output=True,
                    timeout=60,
                    cwd=ROOT,
                )
            yield base, ms.DIESEL, pk
