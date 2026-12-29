"""Plugins with their own service: a process inside this add-on, started and watched by the app (docs/plugins.md, "Plugins with a service").

This is the one place where code from a package runs. It is held to strict rules:
- only a package that came from a **source** (checked against the sha256 of the source's index) can have a service, never an uploaded file;
- nothing runs before an **administrator approved** the description of the service (entry, Python version, requirements, routes, environment);
  a new version that changes that description needs a new approval;
- the service is its **own process**, in its **own virtual environment**, as its **own unprivileged user** (when the add-on runs as root), with
  limits for memory, files and processes, and with an environment that holds only what is listed in docs/plugins.md - never the Supervisor
  token, never the database;
- it talks to the app through the normal Plugin API with a token of its own, and the car (or anyone) reaches it only through the public
  routes it declared (``proxy.py``).
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import os
import re
import secrets
import shutil
import signal
import socket
import sqlite3
import stat
import subprocess
import sys
import threading
import time
import venv
import zipfile
from collections import deque
from datetime import UTC, datetime
from pathlib import Path

from . import addons, config, connectors, db, events, redact

log = logging.getLogger("carassistant.pluginsvc")

UID_BASE = 30000  # a service of vehicle_addons row N runs as user 30000+N (no entry in /etc/passwd needed)
MEM_MB = 768
READABLE = {
    ".py",
    ".sh",  # text only: it can be put into a bundle, the app never runs it
    ".json",
    ".txt",
    ".md",
    ".html",
    ".css",
    ".js",
    ".svg",
    ".yaml",
    ".yml",
    ".toml",
    ".cfg",
    ".ini",
    ".csv",
    ".xml",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".gif",
    ".ico",
    "",
}
MAX_FILES = 2000
MAX_UNPACKED = 120_000_000
INSTALL_TIMEOUT = 900
BACKOFF = (5, 10, 30, 60, 120)  # seconds before the next restart after a crash
# in svc_error, a note on the card: the service runs without its token after a restore - no reason to stop it
NO_TOKEN = "svc.err_token"  # noqa: S105 - a text key
RESERVED = {
    "",
    "static",
    "healthz",
    "api",
    "v",
    "integrations",
    "settings",
    "account",
    "sources",
    "setup",
    "vehicles",
    "auth",
    "media",
    "plugins",
}

_lock = threading.RLock()
_procs: dict[int, dict] = {}  # addon row id -> {"proc", "port", "started", "fails", "next", "stop"}
_installing: set[int] = set()
_stopping: dict[int, int] = {}  # services whose old process is still ending: tick() starts no new one for them
_tail: dict[int, list[str]] = {}  # the last output lines of each service, in memory only (shown after a crash while debug is on)
_routes: dict[str, dict] = {}
_wake = threading.Event()
_stop = threading.Event()
_ending = threading.Event()  # the app itself is stopping (a stop signal arrived): what ends now ends with it, and nothing is started
END_GRACE_S = 5.0  # a stop of the container may reach a service a moment before it reaches the app
_held = threading.Event()  # set while the whole system is replaced: nothing is started
_thread: threading.Thread | None = None


# ------------------------------------------------------------------ paths and files


def root() -> Path:
    return config.data_dir() / "plugins"


def pkg_dir(addon_id: str, sha: str) -> Path:
    return root() / addon_id / "pkg" / sha[:16]


def venv_dir(addon_id: str) -> Path:
    return root() / addon_id / "venv"


def run_dir(addon_id: str, vehicle_id: int) -> Path:
    return root() / addon_id / str(vehicle_id)


def _is_root() -> bool:
    return hasattr(os, "geteuid") and os.geteuid() == 0


def _uid(pk: int) -> int:
    return UID_BASE + pk


def harden() -> None:
    """When the add-on runs as root: the data folder can be passed through but not read by the unprivileged users of the services, the database
    and everything else of the app stays closed to them."""
    if not _is_root():
        return
    with contextlib.suppress(OSError):
        os.chmod(config.data_dir(), 0o711)  # noqa: S103 - others may pass through, not read: the services must reach their own folder
        for path in config.data_dir().iterdir():  # everything of the app (database, documents, photos, backups) is closed to the services
            if path.name != "plugins" and not path.is_symlink():
                os.chmod(path, 0o700 if path.is_dir() else 0o600)
        root().mkdir(parents=True, exist_ok=True)
        os.chmod(root(), 0o711)  # noqa: S103


def files_root() -> Path:
    """Where the downloadable files of packages lie - apart from the code of the services, closed to them (see harden)."""
    return config.data_dir() / "plugin-files"


def asset_dir(addon_id: str, sha: str) -> Path:
    return files_root() / addon_id / sha[:16]


def files_view_dir(addon_id: str, sha: str) -> Path:
    """The files of a package for a service that says ``"files": "read"``: a read-only copy next to its code (a service reaches that folder, never
    ``plugin-files``)."""
    return root() / addon_id / "files" / sha[:16]


def _unlock(path: Path) -> None:
    """Read-only folders and files made removable again (before they are deleted)."""
    for p in [path, *path.rglob("*")]:
        if p.is_symlink():  # a plugin's Python environment LINKS to the system's Python: chmod follows the link and would change that file
            continue
        with contextlib.suppress(OSError):
            os.chmod(p, 0o755 if p.is_dir() else 0o644)


_files_view_lock = threading.Lock()


def ensure_files_view(addon: dict) -> Path | None:
    """For a service with ``"files": "read"``: the approved files of the package, read-only and under their names, in ``files_view_dir``. Every file is
    checked against its checksum and size when it is copied. None when the service does not ask for it, the package has no files, or one of them
    does not match (the service then starts without ``CA_FILES_DIR``)."""
    files = (addon.get("m") or {}).get("files") or []
    if (service_of(addon) or {}).get("files") != "read" or not files or not addon.get("pkg_sha"):
        return None
    dest = files_view_dir(addon["addon_id"], addon["pkg_sha"])
    with _files_view_lock:  # two cars with the same package may start at the same moment
        if dest.is_dir() and all((dest / f["name"]).is_file() and (dest / f["name"]).stat().st_size == f["size"] for f in files):
            return dest
        src, tmp = asset_dir(addon["addon_id"], addon["pkg_sha"]), dest.with_name(dest.name + ".tmp")
        _unlock(tmp)
        shutil.rmtree(tmp, ignore_errors=True)
        try:
            tmp.mkdir(parents=True)
            for f in files:
                data = (src / f["name"]).read_bytes()
                if len(data) != f["size"] or hashlib.sha256(data).hexdigest() != f["sha256"]:
                    raise ValueError("checksum")
                (tmp / f["name"]).write_bytes(data)
                os.chmod(tmp / f["name"], 0o444)  # read-only, never executable
            os.chmod(tmp, 0o555)  # noqa: S103 - read and enter, nobody writes
            _unlock(dest)
            shutil.rmtree(dest, ignore_errors=True)
            tmp.replace(dest)
        except (OSError, ValueError):
            _unlock(tmp)
            shutil.rmtree(tmp, ignore_errors=True)
            return None
    return dest


def store_package(
    addon_id: str, raw: bytes, sha: str, entry: str | None = None, files: list[dict] | None = None, bundles: list[dict] | None = None
) -> None:
    """Unpack the package zip (already checked against its sha256) next to the others. Nothing is run and nothing is opened beyond reading the bytes.
    Text files go to the code folder; the ``files`` (checked binaries) go to their own read-only folder, only when every checksum and size matches.
    Raises ValueError on anything odd - then nothing at all is kept."""
    files, bundles = files or [], bundles or []
    dest, assets = pkg_dir(addon_id, sha), asset_dir(addon_id, sha)
    if (not entry or (dest / entry).is_file()) and dest.is_dir() and all((assets / f["name"]).is_file() for f in files):
        return
    asset_paths = {f["path"]: f for f in files}
    tmp, tmp_assets = dest.with_name(dest.name + ".tmp"), assets.with_name(assets.name + ".tmp")
    for folder in (tmp, tmp_assets):
        shutil.rmtree(folder, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        with zipfile.ZipFile(__import__("io").BytesIO(raw)) as z:
            infos = z.infolist()
            if len(infos) > MAX_FILES or sum(i.file_size for i in infos) > MAX_UNPACKED:
                raise ValueError("size")
            names = {i.filename for i in infos if not i.is_dir()}
            for info in infos:
                name = info.filename
                parts = Path(name).parts
                if name.startswith(("/", "\\")) or ".." in parts or ":" in name or (info.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("path")
                if not info.is_dir() and name not in asset_paths and Path(name).suffix.lower() not in READABLE:
                    raise ValueError("unreadable")  # only text files and plain images - except the declared files below
            for f in files:  # every file must be there and match its checksum and size, before anything is unpacked
                if f["path"] not in names:
                    raise ValueError("asset missing")
                data = z.read(f["path"])
                if len(data) != f["size"] or hashlib.sha256(data).hexdigest() != f["sha256"]:
                    raise ValueError("asset checksum")
            for bundle in bundles:
                for e in bundle["entries"]:
                    if e["from"] not in names:
                        raise ValueError("bundle source")
            for info in infos:
                if info.filename in asset_paths:
                    continue
                target = tmp / info.filename
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(z.read(info))
            if files:
                tmp_assets.mkdir(parents=True)
                for f in files:
                    (tmp_assets / f["name"]).write_bytes(z.read(f["path"]))
        if entry and not (tmp / entry).is_file():
            raise ValueError("entry")
        shutil.rmtree(dest, ignore_errors=True)
        tmp.replace(dest)
        _readable(dest)
        if files:
            shutil.rmtree(assets, ignore_errors=True)
            assets.parent.mkdir(parents=True, exist_ok=True)
            tmp_assets.replace(assets)
            for p in assets.iterdir():
                os.chmod(p, 0o444)  # read-only, never executable
            os.chmod(assets, 0o555)  # noqa: S103 - read and enter, nobody writes
    except (zipfile.BadZipFile, OSError) as exc:
        raise ValueError("zip") from exc
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.rmtree(tmp_assets, ignore_errors=True)


def _readable(path: Path) -> None:
    """Code and environments belong to root but may be read and run by the services."""
    with contextlib.suppress(OSError):
        for p in [path, *path.rglob("*")]:
            if not p.is_symlink():
                os.chmod(p, (p.stat().st_mode | 0o444 | (0o111 if p.is_dir() else 0)) & ~0o022)


# ------------------------------------------------------------------ approval and installation


def service_of(addon: dict) -> dict | None:
    return (addon.get("m") or {}).get("service")


def approved(addon: dict) -> bool:
    """The administrator approved exactly what the package now says (its service, its files, its bundles)."""
    fingerprint = addons.approval_fingerprint(addon.get("m") or {})
    return bool(fingerprint) and addon.get("svc_ok") == fingerprint


def app_segments() -> set[str]:
    """The first path segments the app itself answers (its pages and routes): a service may never take one of them."""
    from . import web

    return {r.path.split("/")[1] for r in web.app.routes if getattr(r, "path", "").startswith("/") and len(r.path.split("/")) > 1}


def prefix_is_free(prefix: str) -> bool:
    """False for a prefix that would cover a page of the app (also one a later version of the app has taken since the service was approved)."""
    first = prefix.split("/")[1]
    return first not in RESERVED and first not in app_segments()


def route_holders(conn, addon: dict) -> list[tuple[str, dict | None]]:
    """The routes of this service that may not be used, as (prefix, who has it): another install ({"id", "name", "car"}), or None for a page of the app."""
    problems: list[tuple[str, dict | None]] = []
    others = []
    for row in conn.execute(
        "SELECT a.addon_id, a.manifest, v.name AS car FROM vehicle_addons a JOIN vehicles v ON v.id = a.vehicle_id"
        " WHERE a.id != ? AND a.status != 'missing' AND a.active = 1",  # a package that is switched off holds no route
        (addon["id"],),
    ):
        m = json.loads(row["manifest"])
        who = {"id": row["addon_id"], "name": m.get("name") or row["addon_id"], "car": row["car"]}
        others += [(r["prefix"], who) for r in (m.get("service") or {}).get("routes", [])]
    for route in (service_of(addon) or {}).get("routes", []):
        prefix = route["prefix"]
        if not prefix_is_free(prefix):
            problems.append((prefix, None))
        elif holder := next((who for o, who in others if prefix.startswith(o) or o.startswith(prefix)), None):
            problems.append((prefix, holder))
    return problems


def check_routes(conn, addon: dict) -> list[str]:
    """Reasons the routes of this service may not be used (empty = fine), one text per route."""
    return [f"{p} ({who['name']} · {who['car']})" if who else f"{p} (Car Assistant)" for p, who in route_holders(conn, addon)]


def approve(conn, addon: dict) -> str | None:
    """An administrator confirmed the description. Returns an i18n key when it cannot be approved."""
    if not addons.needs_package(addon.get("m") or {}) or addon.get("source_id") is None or not addon.get("pkg_sha"):
        return "svc.err_nosource"
    if service_of(addon) and check_routes(conn, addon):
        return "svc.err_routes"
    conn.execute(
        "UPDATE vehicle_addons SET svc_ok = ?, svc_error = NULL WHERE id = ?", (addons.approval_fingerprint(addon["m"]), addon["id"])
    )
    _event(addon, "info", "An administrator approved the service", conn)
    return None


def revoke(conn, addon: dict) -> None:
    conn.execute("UPDATE vehicle_addons SET svc_ok = NULL WHERE id = ?", (addon["id"],))
    _event(addon, "info", "The approval was taken back - the service is stopped", conn)
    # (the caller stops it AFTER its transaction: stop() writes its own line on a second connection and would wait for this one)


def _event(addon: dict | sqlite3.Row, level: str, text: str, conn=None, mirror: str | None = None) -> None:
    """A line in the plugin's log about what the add-on does with its service (install, start, crash, restart, stop). Written whether or not debug is on:
    these lines say where something goes wrong and hold nothing about the car. The log of the add-on says it too (``mirror`` when it must say less than
    the plugin's own line: no output of the service, nothing a traceback already tells)."""
    ts = datetime.now(UTC).isoformat(timespec="seconds")
    try:
        if conn is not None:
            connectors.app_log(conn, addon["vehicle_id"], addon["addon_id"], level, "system", text[:500], mirror=mirror, ts=ts)
        else:
            with db.tx() as own:
                connectors.app_log(own, addon["vehicle_id"], addon["addon_id"], level, "system", text[:500], mirror=mirror, ts=ts)
    except Exception:
        log.debug("could not write a service event", exc_info=True)


def _python_ok(service: dict) -> bool:
    wanted = service.get("python")
    if not wanted:
        return True
    major, minor = (int(x) for x in wanted[2:].split("."))
    return sys.version_info[:2] >= (major, minor)


_env_locks: dict[str, threading.Lock] = {}


def _env_lock(addon_id: str) -> threading.Lock:
    """ONE lock per PACKAGE: the folder of the environment belongs to the package, not to the car - two cars with the same service package must not build it at once."""
    with _lock:
        return _env_locks.setdefault(addon_id, threading.Lock())


def _env_stale(env: Path) -> bool:
    """An environment made by another Python (after an update of the base image): its packages would not be found."""
    lib = env / "lib"
    return lib.is_dir() and not (lib / f"python{sys.version_info.major}.{sys.version_info.minor}").is_dir()


def _build_env(addon: dict, addon_id: str, service: dict) -> str | None:
    """The environment of a package, built once: the second car of the same package waits, sees the marker of the first and takes the finished one. Returns the error key or None."""
    env = venv_dir(addon_id)
    marker = env / f".reqs-{addons.service_fingerprint({'r': service['requirements']})[:16]}"
    with _env_lock(addon_id):
        if marker.exists() and not _env_stale(env):
            return None
        shutil.rmtree(env, ignore_errors=True)
        venv.EnvBuilder(with_pip=bool(service["requirements"]), symlinks=True, clear=True).create(env)
        if service["requirements"]:
            cmd = [
                str(env / "bin" / "python"),
                "-m",
                "pip",
                "install",
                "--only-binary=:all:",
                "--no-input",
                "--disable-pip-version-check",
            ]
            cmd += service["requirements"]
            done = subprocess.run(cmd, capture_output=True, text=True, timeout=INSTALL_TIMEOUT, check=False)  # noqa: S603
            if done.returncode != 0:
                _event(addon, "error", "pip failed: " + " ".join(done.stderr.split())[-400:])
                return "svc.err_install"
        marker.write_text("ok")
        _readable(env)
        _event(addon, "info", "Environment ready")
    return None


def _install(pk: int) -> None:
    """Make the virtual environment and install the requirements from PyPI (only ready wheels - nothing is built on the way)."""
    error = None
    addon_id = None
    try:
        with db.tx() as conn:
            row = conn.execute("SELECT vehicle_id FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
            addon = addons.get(conn, row["vehicle_id"], pk) if row else None
        if addon is None or not approved(addon):
            return
        addon_id = addon["addon_id"]
        service = service_of(addon)
        _event(addon, "info", f"Preparing the environment ({len(service['requirements'])} Python package(s) to install)")
        if not _python_ok(service):
            error = "svc.err_python"
            _event(
                addon,
                "error",
                f"This add-on has Python {sys.version_info.major}.{sys.version_info.minor}, the package needs {service.get('python')}",
            )
        else:
            error = _build_env(addon, addon_id, service)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        log.exception("installing the environment of plugin %s failed", pk)
        error = "svc.err_install"
        if addon is not None:
            # (the add-on log has the traceback above: no second line for it)
            _event(addon, "error", f"Installing the environment failed: {type(exc).__name__}: {str(exc)[:200]}", mirror="")
    finally:
        with _lock:
            _installing.discard(pk)
        with db.tx() as conn:
            conn.execute("UPDATE vehicle_addons SET svc_error = ? WHERE id = ?", (error, pk))
        events.changed()
        _wake.set()


def install_async(pk: int) -> None:
    with _lock:
        if pk in _installing:
            return
        _installing.add(pk)
    threading.Thread(target=_install, args=(pk,), daemon=True, name=f"svc-install-{pk}").start()


# ------------------------------------------------------------------ processes


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _own(path: Path, pk: int) -> None:
    if _is_root():
        with contextlib.suppress(OSError):
            os.chown(path, _uid(pk), _uid(pk))


def _write_own(file: Path, text: str, pk: int) -> None:
    """Write a file into the data folder of a service. That folder belongs to the service's own user, so anything may lie there, also a link to a file
    elsewhere: the app never writes, chmods or chowns THROUGH what it finds. A new file under a name nobody can guess is written and handed to the service by
    its open handle, then moved over the old name (which replaces a link itself, not what it points to)."""
    tmp = file.with_name(f".{secrets.token_hex(12)}.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(text)
            if _is_root():
                with contextlib.suppress(OSError):
                    os.fchown(handle.fileno(), _uid(pk), _uid(pk))
        os.replace(tmp, file)
    finally:
        with contextlib.suppress(OSError):
            tmp.unlink()


def _read_own(file: Path, limit: int = 512) -> str:
    """The text of a small file in the data folder of a service; "" for anything that is not a plain file there (never through a link, never waiting on a pipe)."""
    try:
        fd = os.open(file, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except OSError:
        return ""
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return ""
        with os.fdopen(fd, "rb", closefd=False) as handle:
            return handle.read(limit).decode("utf-8", "replace").strip()
    finally:
        os.close(fd)


def write_token(addon: dict, token: str) -> None:
    """The token the person was given (shown once, for the connection file) is also the one the service uses: a copy goes into the service's own
    folder, readable by the service only. Used when a plugin with a service AND a connection file is set up or gets a new token."""
    folder = run_dir(addon["addon_id"], addon["vehicle_id"])
    folder.mkdir(parents=True, exist_ok=True)
    os.chmod(folder, 0o700)
    _own(folder, addon["id"])
    _write_own(folder / ".token", token, addon["id"])


def _own_token(conn, addon: dict, token: str) -> str:
    """The token a service that needs one runs with; ``token`` is what its folder holds. After a restore of the system the database may know another one,
    or the folder is new: then the kept copy goes into the folder. A new one is made only for a service that has none - never in place of a token the
    device holds too (it is in its connection file): without a kept copy the person chooses that one again."""
    if addon.get("token_id"):
        if connectors.token_matches(conn, addon["token_id"], token):
            return token
        token = connectors.remembered(conn, addon["token_id"])
        if token:
            write_token(addon, token)
        if token or addons.file_has_secret(addon["m"]):
            return token
    if addons.token_by_guide(addon["m"]):  # with a guide the token is chosen in step 2
        return token
    if addon.get("token_id"):
        connectors.delete_token(conn, addon["token_id"])
    token = connectors.create_token(conn, addon["m"]["name"], addon["vehicle_id"])
    conn.execute("UPDATE vehicle_addons SET token_id = (SELECT id FROM api_tokens ORDER BY id DESC LIMIT 1) WHERE id = ?", (addon["id"],))
    connectors.remember(
        conn, conn.execute("SELECT id FROM api_tokens ORDER BY id DESC LIMIT 1").fetchone()["id"], token
    )  # readable on *General*
    write_token(addon, token)
    return token


def _prepare_run(conn, addon: dict) -> tuple[Path, str]:
    """The data folder of this car's service with its token and settings file. Returns (folder, token)."""
    folder = run_dir(addon["addon_id"], addon["vehicle_id"])
    folder.mkdir(parents=True, exist_ok=True)
    os.chmod(folder, 0o700)
    _own(folder, addon["id"])
    ensure_files_view(addon)  # a service that reads the files of its package gets them, read-only (CA_FILES_DIR)
    token_file = folder / ".token"
    token = _read_own(token_file)
    if addon["kind"] == "integration":  # an integration has no token and cannot call the Plugin API: just its own data folder
        token = ""
    elif not addons.needs_token(
        addon["m"]
    ):  # a plugin with ``service.token: false``: no token at all - one it had is revoked, its copy deleted
        token = ""
        if addon.get("token_id"):
            connectors.delete_token(conn, addon["token_id"])
            conn.execute("UPDATE vehicle_addons SET token_id = NULL WHERE id = ?", (addon["id"],))
        with contextlib.suppress(OSError):
            token_file.unlink()
    else:
        token = _own_token(conn, addon, token)
    if token and addon.get("token_id") and not connectors.remembered(conn, addon["token_id"]):
        connectors.remember(
            conn, addon["token_id"], token
        )  # a token made before the app kept copies: the service holds it, so the copy can be made now
    _write_own(folder / "settings.json", json.dumps(_settings_for_service(conn, addon), ensure_ascii=False), addon["id"])
    return folder, token


def _settings_for_service(conn, addon: dict) -> dict:
    """What ``settings.json`` of this install holds."""
    values = addons.typed_settings(addon["m"], addon["vals"])
    vin_row = conn.execute("SELECT vin FROM vehicles WHERE id = ?", (addon["vehicle_id"],)).fetchone()
    values["external_url"] = config.external_url() or ""  # what the app knows, so the service never asks for it again
    values["vehicle_vin"] = vin_row["vin"] if vin_row and vin_row["vin"] else ""
    return values


def write_settings(conn, addon: dict) -> None:
    """After a service wrote settings of its own (``PUT plugin-settings``): its ``settings.json`` follows at once. No restart - it made the change itself."""
    folder = run_dir(addon["addon_id"], addon["vehicle_id"])
    if service_of(addon) and folder.is_dir():
        with contextlib.suppress(OSError):
            _write_own(folder / "settings.json", json.dumps(_settings_for_service(conn, addon), ensure_ascii=False), addon["id"])


def restart_if_changed(pk: int) -> None:
    """After a save: a service that runs with exactly these settings is left alone (a restart would end what it is doing right now)."""
    if running(pk):
        with db.tx() as conn:
            row = conn.execute("SELECT vehicle_id FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
            addon = addons.get(conn, row["vehicle_id"], pk) if row else None
            wanted = _settings_for_service(conn, addon) if addon else None
        if addon:
            held = _read_own(run_dir(addon["addon_id"], addon["vehicle_id"]) / "settings.json", limit=4_000_000)
            with contextlib.suppress(ValueError):
                if json.loads(held) == json.loads(json.dumps(wanted, ensure_ascii=False)):
                    return
    restart(pk)


def _limits() -> None:  # runs in the child before the service starts
    import resource

    limit = MEM_MB * 1024 * 1024
    wanted = [(resource.RLIMIT_AS, limit), (resource.RLIMIT_NOFILE, 256)]
    if _is_root():
        wanted.append((resource.RLIMIT_NPROC, 64))
    for which, value in wanted:
        with contextlib.suppress(
            ValueError, OSError
        ):  # a system that does not know this limit (macOS for the address space): the others still apply
            resource.setrlimit(which, (value, value))
    os.umask(0o077)


def _env(addon: dict, folder: Path, token: str, port: int) -> dict[str, str]:
    service = service_of(addon)
    py = venv_dir(addon["addon_id"])
    env = {
        "PATH": f"{py / 'bin'}:/usr/local/bin:/usr/bin:/bin",
        "HOME": str(folder),
        "LANG": "C.UTF-8",
        "PYTHONUNBUFFERED": "1",
        "PYTHONPATH": str(pkg_dir(addon["addon_id"], addon["pkg_sha"])),
        **(
            {"CA_API_URL": f"http://127.0.0.1:{config.port()}", "CA_API_TOKEN": token}
            if addon["kind"] != "integration" and addons.needs_token(addon["m"])
            else {}
        ),  # an integration, or a plugin with ``service.token: false``, has no Plugin API
        "CA_VEHICLE_ID": str(addon["vehicle_id"]),
        "CA_DATA_DIR": str(folder),
        "CA_PORT": str(port),
    }
    if service.get("files") == "read" and addon.get("pkg_sha") and files_view_dir(addon["addon_id"], addon["pkg_sha"]).is_dir():
        env["CA_FILES_DIR"] = str(files_view_dir(addon["addon_id"], addon["pkg_sha"]))  # the approved files of the package, read-only
    for name, template in service.get("env", {}).items():
        env[name] = re.sub(r"\{([a-z][a-z0-9_]*)\}", lambda m: str(addon["vals"].get(m.group(1), "")), template)
    return env


def _log_reader(pk: int, proc: subprocess.Popen, addon_id: str, vehicle_id: int) -> None:
    """The output of the service: kept only while debug is on for the car (same rule as the log lines of any plugin)."""
    assert proc.stdout is not None
    on, checked = False, 0.0
    for raw in proc.stdout:
        _tail.setdefault(pk, []).append(redact.vin(raw.decode("utf-8", "replace").rstrip())[:200])
        del _tail[pk][:-8]
        now = time.monotonic()
        if now - checked > 5:
            with contextlib.suppress(Exception), db.tx() as conn:
                on = connectors.debug_enabled(conn, vehicle_id, addon_id)
            checked = now
        if not on:
            continue
        line = raw.decode("utf-8", "replace").rstrip()[:500]
        if not line:
            continue
        with contextlib.suppress(Exception), db.tx() as conn:
            connectors.write_logs(
                conn, vehicle_id, addon_id, [(datetime.now(UTC).isoformat(timespec="seconds"), "info", f"service:{addon_id}"[:40], line)]
            )


def _start(conn, addon: dict) -> None:
    pk = addon["id"]
    service = service_of(addon)
    entry = pkg_dir(addon["addon_id"], addon["pkg_sha"]) / service["entry"]
    python = venv_dir(addon["addon_id"]) / "bin" / "python"
    if not entry.is_file() or not python.is_file():
        raise FileNotFoundError("environment")
    folder, token = _prepare_run(conn, addon)
    port = _free_port()
    kwargs: dict = {}
    if _is_root():
        kwargs = {"user": _uid(pk), "group": _uid(pk), "extra_groups": []}
    proc = subprocess.Popen(  # noqa: S603 - our own interpreter and the approved entry file
        [str(python), "-u", str(entry)],
        cwd=folder,
        env=_env(addon, folder, token, port),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        preexec_fn=_limits,
        start_new_session=True,
        **kwargs,
    )
    old = _procs.get(pk, {})
    _procs[pk] = {"proc": proc, "port": port, "started": time.monotonic(), "fails": old.get("fails", 0), "next": 0.0}
    threading.Thread(target=_log_reader, args=(pk, proc, addon["addon_id"], addon["vehicle_id"]), daemon=True, name=f"svc-log-{pk}").start()
    lost = not token and addon.get("token_id") and addon["kind"] != "integration" and addons.needs_token(addon["m"])
    conn.execute(
        "UPDATE vehicle_addons SET svc_started = ?, svc_error = ? WHERE id = ?",
        (datetime.now(UTC).isoformat(timespec="seconds"), NO_TOKEN if lost else None, pk),
    )
    _event(addon, "info", f"Service started (process {proc.pid}, port {port}, restarts so far {_procs[pk]['fails']})", conn)
    if lost:
        _event(addon, "warn", "The service has no access token: choose it again in the set-up guide, or make a new one", conn)


def stop(pk: int, wait: float = 5.0) -> None:
    with _lock:
        info = _procs.pop(pk, None)
        _rebuild_routes()
        if info is None:
            return
        _stopping[pk] = _stopping.get(pk, 0) + 1
    try:
        _end(pk, info, wait)
    finally:
        with _lock:
            _stopping[pk] -= 1
            if not _stopping[pk]:
                del _stopping[pk]


def _end(pk: int, info: dict, wait: float) -> None:
    with contextlib.suppress(Exception), db.tx() as conn:
        row = conn.execute("SELECT vehicle_id, addon_id FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
        if row:
            _event(row, "info", "Service stopped", conn)
    proc: subprocess.Popen = info["proc"]
    if proc.poll() is None:
        with contextlib.suppress(OSError, ProcessLookupError):
            os.killpg(proc.pid, 15)
        try:
            proc.wait(wait)
        except subprocess.TimeoutExpired:
            with contextlib.suppress(OSError, ProcessLookupError):
                os.killpg(proc.pid, 9)
            proc.wait(2)


_told_large: dict[tuple[int, str], float] = {}  # (install, path) -> when its log last said that the answer was too large
_too_large: deque[tuple[int, str, int]] = deque(maxlen=50)  # (install, path, limit) still to be said


def _note_too_large(pk: int, path: str, limit: int) -> None:
    """An answer over the limit is not used: said in the plugin's log (at most every 10 minutes per file), not dropped in silence. Only NOTED here: this
    runs while a page is drawn, and nothing is written to the database then; the supervisor writes the line (``_say_too_large``)."""
    if time.monotonic() - _told_large.get((pk, path), -600.0) < 600:
        return
    _told_large[(pk, path)] = time.monotonic()
    _too_large.append((pk, path, limit))
    _wake.set()


def _say_too_large() -> None:
    while _too_large:
        pk, path, limit = _too_large.popleft()
        with db.tx() as conn:
            row = conn.execute("SELECT vehicle_id, addon_id FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
            if row:
                _event(row, "warn", f"The answer of {path} is larger than {limit} bytes: the page leaves it out", conn)


def fetch_json(vehicle_id: int, path: str, query: str = "", timeout: float = 4.0, limit: int = 262_144):
    """The APP asks a running service OF THIS CAR for a JSON file (GET only): the page kind ``display`` draws lines and items from it. The route must belong
    to a service of the same vehicle; the answer is cut at ``limit`` bytes. ``None``: not running, no answer, not JSON."""
    route = route_for(path)
    if not route or route["public"]:  # a public route is open to everybody: car data is never read from it for a page
        return None
    with db.tx() as conn:
        row = conn.execute("SELECT vehicle_id FROM vehicle_addons WHERE id = ?", (route["pk"],)).fetchone()
    if not row or row["vehicle_id"] != vehicle_id:
        return None
    import http.client

    conn = http.client.HTTPConnection("127.0.0.1", route["port"], timeout=timeout)
    try:
        conn.request("GET", path + (("?" + query) if query else ""), headers={"X-CA-Vehicle": str(vehicle_id), "X-CA-User": ""})
        response = conn.getresponse()
        raw = response.read(limit + 1)
        if response.status == 200 and len(raw) > limit:
            _note_too_large(route["pk"], path, limit)
        if response.status != 200 or len(raw) > limit:
            return None
        return json.loads(raw)
    except (OSError, http.client.HTTPException, ValueError):
        return None
    finally:
        conn.close()


def restart(pk: int) -> None:
    """After the settings changed: the service starts again with the new settings.json. Nothing is forgotten here after ``stop``: a process the supervision
    started meanwhile would run on unseen, a second copy of the plugin."""
    stop(pk)
    _wake.set()


def running(pk: int) -> bool:
    with _lock:
        info = _procs.get(pk)
        return bool(info and info["proc"].poll() is None)


def ready(pk: int) -> bool:
    """The service runs AND takes connections (a process that was started a moment ago is alive before it listens)."""
    with _lock:
        info = _procs.get(pk)
        port = info["port"] if info and info["proc"].poll() is None else None
    if not port:
        return False
    import socket

    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.3):
            return True
    except OSError:
        return False


def _post(pk: int, path: str, payload: dict, vehicle_id: int, user: str, timeout: float, limit: int) -> tuple[int, dict, bytes] | str:
    """The APP posts JSON to a running service: ``(status, headers, body)``, or the reason it could not (``"not running"`` / ``"no answer"``).
    The service gets the same two identity headers as for a page; what it answers is cut after ``limit`` bytes."""
    with _lock:
        info = _procs.get(pk)
        port = info["port"] if info and info["proc"].poll() is None else None
    if not port:
        return "not running"
    body = json.dumps(payload).encode()
    import http.client

    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request(
            "POST",
            path,
            body,
            {"Content-Type": "application/json", "X-CA-Vehicle": str(vehicle_id), "X-CA-User": user, "Content-Length": str(len(body))},
        )
        response = conn.getresponse()
        raw = response.read(limit + 1)[:limit]
        return response.status, {k.lower(): v for k, v in response.getheaders()}, raw
    except (OSError, http.client.HTTPException):
        return "no answer"
    finally:
        conn.close()


def _answer(raw: bytes) -> dict:
    try:
        data = json.loads(raw.decode("utf-8", "replace") or "{}")
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def ask(pk: int, path: str, payload: dict, vehicle_id: int, user: str = "ha", timeout: float = 10.0) -> tuple[bool, str, dict]:
    """The APP asks a running service for something it offers (a capability, a button, a check of the set-up flow): ``POST <path>`` with a JSON body.
    ``(True, message, answer)`` when the service answers 2xx (and not ``{"ok": false}``), else ``(False, reason, answer)``; ``answer`` is the JSON object it sent."""
    got = _post(pk, path, payload, vehicle_id, user, timeout, 65536)
    if isinstance(got, str):
        return False, got, {}
    status, _headers, raw = got
    data = _answer(raw)
    text = str(data.get("message") or data.get("error") or "")[:200]
    return (200 <= status < 300 and data.get("ok") is not False), text, data


def call(pk: int, path: str, payload: dict, vehicle_id: int, user: str = "ha", timeout: float = 10.0) -> tuple[bool, str]:
    """Like ``ask`` without the answer: ``(True, message)`` when the service answers 2xx, else ``(False, reason)``."""
    ok, text, _data = ask(pk, path, payload, vehicle_id, user, timeout)
    return ok, text


FETCH_LIMIT = 8 * 1024 * 1024


def fetch(pk: int, path: str, payload: dict, vehicle_id: int, user: str = "ha", timeout: float = 30.0) -> tuple[bool, str, dict, bytes]:
    """The service makes a FILE for the person (a ZIP for the set-up flow): ``POST <path>``; ``(True, "", headers, body)`` on 2xx (at most 8 MB), else
    ``(False, reason, {}, b"")``. The headers are lower-case; only ``content-type`` and ``content-disposition`` are of interest to the caller."""
    got = _post(pk, path, payload, vehicle_id, user, timeout, FETCH_LIMIT)
    if isinstance(got, str):
        return False, got, {}, b""
    status, headers, raw = got
    if not 200 <= status < 300:
        data = _answer(raw)
        return False, str(data.get("message") or data.get("error") or f"error {status}")[:200], {}, b""
    if len(raw) >= FETCH_LIMIT:
        return False, "too big", {}, b""
    return True, "", headers, raw


def state(pk: int, addon: dict) -> str:
    """installing | stopped | waiting (not approved) | running | restarting | error"""
    if not service_of(addon):
        return ""
    if not approved(addon):
        return "waiting"
    with _lock:
        if pk in _installing:
            return "installing"
    if running(pk):
        return "error" if addon.get("svc_error") == NO_TOKEN else "running"
    if addon.get("svc_error") not in (None, "", NO_TOKEN):
        return "error"
    if addon.get("active"):
        return "restarting" if _procs.get(pk) else "starting"
    return "stopped"


def _rebuild_routes() -> None:
    _routes.clear()
    with db.tx() as conn:
        rows = {r["id"]: r["manifest"] for r in conn.execute("SELECT id, manifest FROM vehicle_addons WHERE manifest LIKE '%\"service\"%'")}
    for pk, info in _procs.items():
        if info["proc"].poll() is None and pk in rows:
            for route in (json.loads(rows[pk]).get("service") or {}).get("routes", []):
                if not prefix_is_free(route["prefix"]):  # a page the app has taken since: the app wins, the service never shadows it
                    log.warning("route %s of a service is taken by the app and is not handed on", route["prefix"])
                    continue
                _routes[route["prefix"]] = {
                    "port": info["port"],
                    "public": route["public"],
                    "pk": pk,
                    "token_header": (
                        route.get("token_header") or ""
                    ).lower(),  # a public route that wants the plugin's token in this header
                }


def note_car_request(pk: int, method: str, path: str, status: int, nbytes: int, started: float, detail: str, query: str = "") -> None:
    """A request from outside on a route of a service, for the traffic view - only while debug is on for the car."""
    try:
        with db.tx() as conn:
            row = conn.execute("SELECT vehicle_id, addon_id FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
            if row and status < 400:
                prefix = (route_for(path) or {}).get("prefix") or path
                connectors.note_usage(
                    conn, row["vehicle_id"], row["addon_id"], method, prefix, ""
                )  # the page *Interfaces*: which route is called
            if row and connectors.debug_enabled(conn, row["vehicle_id"], row["addon_id"]):
                connectors.record_traffic(
                    conn,
                    row["vehicle_id"],
                    row["addon_id"],
                    "car",
                    method,
                    path,
                    status,
                    nbytes,
                    round((time.monotonic() - started) * 1000),
                    detail or (f"query: {len(query)} characters" if query else ""),
                )
    except Exception:
        log.debug("could not note a request", exc_info=True)


def route_for(path: str) -> dict | None:
    with _lock:
        best = max((p for p in _routes if path.startswith(p)), key=len, default=None)
        return {"prefix": best, **_routes[best]} if best else None


def tick() -> None:
    """One round of supervision: start what should run, stop what should not, restart crashed services with a growing pause."""
    if _held.is_set() or _ending.is_set():
        return
    now = time.monotonic()
    with db.tx() as conn:
        rows = conn.execute(
            "SELECT id, vehicle_id FROM vehicle_addons WHERE kind IN ('plugin', 'integration') AND status != 'missing' AND manifest LIKE '%\"service\"%'"
            " AND vehicle_id NOT IN (SELECT id FROM vehicles WHERE archived != 0)"  # an archived car is put away: the API takes nothing for it
        ).fetchall()
        want: dict[int, dict] = {}
        for r in rows:
            addon = addons.get(conn, r["vehicle_id"], r["id"])
            fine = addon and addon.get("svc_error") in (None, "", NO_TOKEN)
            if fine and service_of(addon) and addon["active"] and approved(addon) and addon.get("pkg_sha"):
                if addons.token_by_guide(addon["m"]) and addon["status"] != "configured":
                    continue  # a plugin with a connection file runs only after step 2 of its guide: the token is chosen THERE, never made before
                want[addon["id"]] = addon
        with _lock:
            if _held.is_set():  # (asked again under the lock: a restore may have begun while the list was read)
                return
            for pk in [p for p in _procs if p not in want]:
                _stop_unlocked(pk)
                row = conn.execute("SELECT vehicle_id, addon_id FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
                if row:
                    _event(row, "info", "Service stopped (switched off, car archived, approval taken back or package changed)", conn)
            for pk, addon in want.items():
                if pk in _installing or pk in _stopping:
                    continue
                info = _procs.get(pk)
                if info and info["proc"].poll() is None:
                    if now - info["started"] > 60:
                        info["fails"] = 0  # stable for a minute: the crash counter starts again
                    continue
                if info and now < info["next"]:
                    continue
                if info:  # crashed: pause longer each time
                    code = info["proc"].returncode
                    if _ending.is_set() or (code == -signal.SIGTERM and now - info.setdefault("ended", now) < END_GRACE_S):
                        continue  # (asked to end: by the stop of the container, as it looks - no crash unless the app goes on)
                    info["fails"] += 1
                    wait = BACKOFF[min(info["fails"] - 1, len(BACKOFF) - 1)]
                    last = (
                        " | ".join(_tail.get(pk, [])[-4:])
                        if connectors.debug_enabled(conn, addon["vehicle_id"], addon["addon_id"])
                        else "turn debug on to see its last output"
                    )
                    _event(
                        addon,
                        "error",
                        f"Service stopped by itself (exit code {code}); start number {info['fails'] + 1} after a pause of {wait} s. {last}",
                        conn,
                        mirror=f"Service stopped by itself (exit code {code}); start number {info['fails'] + 1} after a pause of {wait} s",
                    )
                if not (venv_dir(addon["addon_id"]) / "bin" / "python").is_file() or not _env_ready(addon):
                    install_async(pk)
                    continue
                try:
                    fails = info["fails"] if info else 0
                    _start(conn, addon)
                    _procs[pk]["fails"] = fails
                    _procs[pk]["next"] = now + BACKOFF[min(fails, len(BACKOFF) - 1)]
                except (OSError, FileNotFoundError, ValueError) as exc:
                    _event(addon, "error", f"The service could not be started: {type(exc).__name__}: {str(exc)[:200]}", conn)
                    conn.execute("UPDATE vehicle_addons SET svc_error = 'svc.err_start' WHERE id = ?", (pk,))
            _rebuild_routes()


def _env_ready(addon: dict) -> bool:
    service = service_of(addon)
    env = venv_dir(addon["addon_id"])
    marker = env / f".reqs-{addons.service_fingerprint({'r': service['requirements']})[:16]}"
    return marker.exists() and not _env_stale(env)


def progress() -> dict:
    """Is a package still being set up? ``{"busy": bool, "failed": [ids of packages whose set-up failed]}`` - the app's own update waits for this."""
    with db.tx() as conn:
        rows = conn.execute(
            "SELECT id, vehicle_id FROM vehicle_addons WHERE status != 'missing' AND manifest LIKE '%\"service\"%'"
            " AND vehicle_id NOT IN (SELECT id FROM vehicles WHERE archived != 0)"
        ).fetchall()
        found = [addons.get(conn, r["vehicle_id"], r["id"]) for r in rows]
    with _lock:
        busy = bool(_installing)
    failed = []
    for addon in found:
        if not (addon and service_of(addon) and addon["active"] and approved(addon) and addon.get("pkg_sha")):
            continue
        if addon.get("svc_error") not in (None, "", NO_TOKEN):
            failed.append(addon["id"])
        elif not (addons.token_by_guide(addon["m"]) and addon["status"] != "configured") and not (
            running(addon["id"]) or _env_ready(addon)
        ):
            busy = True  # the supervision is about to build its environment
    return {"busy": busy, "failed": failed}


def _stop_unlocked(pk: int) -> None:
    info = _procs.pop(pk, None)
    if info and info["proc"].poll() is None:
        with contextlib.suppress(OSError, ProcessLookupError):
            os.killpg(info["proc"].pid, 15)
        with contextlib.suppress(subprocess.TimeoutExpired):
            info["proc"].wait(5)
        if info["proc"].poll() is None:
            with contextlib.suppress(OSError, ProcessLookupError):
                os.killpg(info["proc"].pid, 9)


def forget(addon: dict) -> None:
    """The plugin is removed: stop the service, delete its data of this car and, when no other car uses the package, its code and environment."""
    stop(addon["id"])
    shutil.rmtree(run_dir(addon["addon_id"], addon["vehicle_id"]), ignore_errors=True)
    with db.tx() as conn:
        others = conn.execute("SELECT 1 FROM vehicle_addons WHERE addon_id = ? AND id != ?", (addon["addon_id"], addon["id"])).fetchone()
    if not others:
        _unlock(root() / addon["addon_id"] / "files")  # the read-only copies for the service
        shutil.rmtree(root() / addon["addon_id"], ignore_errors=True)
        folder = files_root() / addon["addon_id"]
        _unlock(folder)  # the files are read-only: make them removable first
        shutil.rmtree(folder, ignore_errors=True)
    _wake.set()


def prune_packages() -> int:
    """Every update of a package left its copy of the code and of its files on the disk, for ever. A copy no install uses goes; the newest of those stays
    (a backup may name the version before). A package without any install with a known version is left alone (``forget`` removes it). Returns the bytes freed."""
    with db.tx() as conn:
        rows = conn.execute("SELECT addon_id, pkg_sha FROM vehicle_addons WHERE pkg_sha IS NOT NULL AND pkg_sha != ''").fetchall()
    used: dict[str, set[str]] = {}
    for row in rows:
        used.setdefault(row["addon_id"], set()).add(str(row["pkg_sha"])[:16])
    recent = time.time() - 3600  # (a package being installed right now is not named by its install yet)
    freed = 0

    def unused(folder: Path, keep: set[str]) -> list[Path]:
        if not folder.is_dir():
            return []
        return [p for p in folder.iterdir() if p.is_dir() and not p.is_symlink() and p.name not in keep and p.stat().st_mtime < recent]

    for addon_id, keep in used.items():
        code = unused(root() / addon_id / "pkg", keep)
        spare = max((p for p in code if not p.name.endswith(".tmp")), key=lambda p: p.stat().st_mtime, default=None)
        keep = keep | ({spare.name} if spare else set())
        for folder in (root() / addon_id / "pkg", files_root() / addon_id, root() / addon_id / "files"):
            for path in unused(folder, keep):
                size = sum(p.stat().st_size for p in path.rglob("*") if p.is_file() and not p.is_symlink())
                _unlock(path)
                shutil.rmtree(path, ignore_errors=True)
                if not path.exists():
                    freed += size
    if freed:
        log.info("Old copies of packages removed: %.1f MB", freed / 1e6)
    return freed


def forget_all() -> None:
    """A factory reset: every service stops, and everything the packages left on the disk goes. The two folders stay (their rights are set only once)."""
    for pk in list(_procs):
        stop(pk)
    for folder in (root(), files_root()):
        if folder.is_dir():
            _unlock(folder)
            for child in folder.iterdir():
                shutil.rmtree(child, ignore_errors=True) if child.is_dir() else child.unlink(missing_ok=True)
    _wake.set()


# ------------------------------------------------------------------ the supervisor thread


def wait_for_door(seconds: float = 30.0) -> bool:
    """Wait until the app answers on its own port - the door of the Plugin API. A service calls it as soon as it starts, and the supervisor starts
    before the web server opens its port: without this the first call of every service would meet a closed door. Returns whether the door is open."""
    end = time.monotonic() + seconds
    while time.monotonic() < end and not _stop.is_set():
        with contextlib.suppress(OSError), socket.create_connection(("127.0.0.1", config.port()), timeout=1):
            return True
        _stop.wait(0.25)
    return False


def _loop() -> None:
    harden()
    wait_for_door()
    while not _stop.is_set():
        try:
            tick()
            _say_too_large()
        except Exception:
            log.exception("plugin service supervision failed")
        _wake.wait(2.0)
        _wake.clear()


def start_supervisor() -> None:
    global _thread
    if _thread is None or not _thread.is_alive():
        with db.tx() as conn:  # (the network may have been down: one new try per start of the app)
            conn.execute("UPDATE vehicle_addons SET svc_error = NULL WHERE svc_error IN ('svc.err_install', 'svc.err_start')")
        _stop.clear()
        _ending.clear()
        _thread = threading.Thread(target=_loop, daemon=True, name="plugin-services")
        _thread.start()


@contextlib.contextmanager
def held():
    """No service runs while the whole system is replaced (a restore). Afterwards each one starts again, with the settings and the token of the
    restored data."""
    _held.set()
    try:
        with _lock:
            for pk in list(_procs):
                _stop_unlocked(pk)
            _rebuild_routes()
        yield
    finally:
        _held.clear()
        kick()


def ending() -> None:
    """A stop signal has reached the app: from now on a service that ends is no crash and none is started (``stop_all`` follows once the server is done)."""
    _ending.set()


def stop_all() -> None:
    _stop.set()
    _wake.set()
    with _lock:
        for pk in list(_procs):
            _stop_unlocked(pk)
        _rebuild_routes()


def kick() -> None:
    _wake.set()
