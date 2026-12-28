"""Backup & restore of the whole database plus uploaded files (and the person's own price sources) as a single zip.

Home Assistant also includes ``/data`` in its own backups (the app uses ``backup: cold`` so SQLite is consistent);
this export is for moving data between installations or keeping an off-site copy.

The secrets of the database (kept tokens, passwords of plugins, access keys of sources, access codes, the push key) are sealed with the key of THIS system
(vault.py), which is not in a backup. With a passphrase they leave the copy of the database and travel in one block of their own, ``secrets.enc``
(backupsecrets.py): a restore on another system then brings them back. Without a passphrase the file holds no secret that anyone could read: what the
app keeps readable (keys of price services, access codes) is sealed with this system's key in the copy.
Compatibility: every newer app restores every older format (``MIN_FORMAT`` .. ``FORMAT``, tests/test_backup_compat.py); an older database is
brought up to date by the migrations.
"""

from __future__ import annotations

import io
import json
import logging
import shutil
import sqlite3
import tempfile
import zipfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath
from typing import BinaryIO

from . import __version__, backupsecrets, config, db, filestore, zipsource

log = logging.getLogger(__name__)

MAX_RESTORE_BYTES = 500 * 1024 * 1024
FORMAT = 3  # layout of this backup (2: the secrets in a block with a passphrase; 3: the own price sources). Every newer app restores every older one.
MIN_FORMAT = 1
# folders of the data with the person's own fuel price and charging point sources (JSON files)
PROVIDERS = ("fuelproviders", "chargeproviders")
# secrets the app keeps readable in its database, because it hands them on as they are: never readable in a backup file
READABLE_SECRETS = ("int.tankerkoenig.api_key", "int.fuelkey.", "int.chargekey.", "sim.token.")


class BackupError(ValueError):
    pass


def secrets_state(data: zipsource.Source) -> str:
    """``passphrase`` when the file holds a secrets block (its passphrase is needed to bring the secrets back), else ``none``."""
    try:
        with zipsource.open_zip(data) as zf:
            return "passphrase" if backupsecrets.NAME in zf.namelist() else "none"
    except zipfile.BadZipFile:
        return "none"


def create(passphrase: str | None = None, safety: bool = False, out: BinaryIO | None = None) -> bytes:
    """The backup as a zip. With a ``passphrase`` (at least ``backupsecrets.MIN_LENGTH`` characters) the secrets travel in the block ``secrets.enc``.
    ``safety``: the copy the app keeps for itself before a restore - not worth a line in the log. ``out``: a file to write the zip into, piece by piece (nothing
    is held in memory; the result is empty then). A backup of more than a restore may read (``MAX_RESTORE_BYTES``) is refused - Home Assistant's own backup
    holds the whole data folder; a safety copy is always made."""
    if passphrase and len(backupsecrets.clean(passphrase)) < backupsecrets.MIN_LENGTH:
        raise BackupError("err.bk_short")
    if not safety and _files_size() > MAX_RESTORE_BYTES - 64 * 1024 * 1024:
        raise BackupError("err.bk_files_big")
    buffer = out if out is not None else io.BytesIO()
    block = None
    with tempfile.TemporaryDirectory() as tmp:
        snapshot = Path(tmp) / "carassistant.db"
        src = db.connect()
        try:
            dst = sqlite3.connect(snapshot)
            try:
                src.backup(dst)
                dst.execute("DELETE FROM source_cache")  # (what was read from the sources is read again when needed)
                dst.row_factory = sqlite3.Row
                if passphrase:
                    block = backupsecrets.seal(_take_secrets(dst), passphrase)
                    changed = True
                else:
                    changed = not safety and _seal_readable(dst)  # (the safety copy stays on this system, like the database itself)
                dst.commit()
                if changed:
                    dst.execute("VACUUM")  # the old values would still lie in the freed pages of the file
            finally:
                dst.close()
        finally:
            src.close()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(
                "manifest.json",
                json.dumps(
                    {"app": "carassistant", "kind": "system", "format": FORMAT, "version": __version__, "schema": len(db.MIGRATIONS),
                     "created": datetime.now(UTC).isoformat(timespec="seconds"), "secrets": block is not None}
                ),
            )  # fmt: skip
            if block is not None:
                zf.writestr(backupsecrets.NAME, block)
            zf.write(snapshot, "carassistant.db")
            for path in sorted(config.files_dir().rglob("*")):
                if path.is_file() and "icons/cache" not in path.as_posix():
                    zf.write(path, f"files/{path.relative_to(config.files_dir()).as_posix()}", compress_type=filestore.zip_type(path.name))
            for folder in PROVIDERS:
                for path in sorted((config.data_dir() / folder).glob("*.json")):
                    if path.is_file():
                        zf.write(path, f"{folder}/{path.name}")
    if not safety:
        log.info("System backup created%s", " (secrets sealed with a passphrase)" if block else "")
    return b"" if out is not None else buffer.getvalue()


def _files_size() -> int:
    """What the files of the app take (the pictures of the icons that are made again are no part of a backup)."""
    return sum(p.stat().st_size for p in config.files_dir().rglob("*") if p.is_file() and "icons/cache" not in p.as_posix())


def _safe_member(name: str) -> bool:
    p = PurePosixPath(name)
    return (
        not p.is_absolute()
        and ".." not in p.parts
        and (
            name in ("manifest.json", "carassistant.db", backupsecrets.NAME)
            or p.parts[0] == "files"
            or (len(p.parts) == 2 and p.parts[0] in PROVIDERS and p.suffix == ".json")
        )
    )


def _put_providers(zf: zipfile.ZipFile, names: list[str]) -> None:
    """The person's own price sources, as the file holds them."""
    for folder in PROVIDERS:
        place = config.data_dir() / folder
        for old in place.glob("*.json"):
            old.unlink()
        for name in names:
            if name.startswith(f"{folder}/"):
                place.mkdir(parents=True, exist_ok=True)
                (place / PurePosixPath(name).name).write_bytes(zf.read(name))


def _readable_settings(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    rows = conn.execute("SELECT key, value FROM settings WHERE value != ''").fetchall()
    return [(r["key"], r["value"]) for r in rows if r["key"].startswith(READABLE_SECRETS)]


def _code_rows(conn: sqlite3.Connection):
    """Every saved entry of an integration page that holds an access code: ``(row id, its data, the names of those fields)``."""
    from . import pagemods

    for car in conn.execute("SELECT id FROM vehicles").fetchall():
        secret_fields = pagemods._secrets_of(conn, car["id"])
        for row in conn.execute("SELECT id, addon_id, page, data FROM module_rows WHERE vehicle_id = ?", (car["id"],)).fetchall():
            keys = secret_fields.get((row["addon_id"], row["page"]))
            data = json.loads(row["data"] or "{}") if keys else {}
            found = [k for k in data if k in (keys or ()) and data[k]]
            if found:
                yield row["id"], data, found


def _seal_readable(dst: sqlite3.Connection) -> bool:
    """A backup without a passphrase: what the app keeps readable is sealed with this system's key in the COPY, like every other secret, so that only
    this system can open it again (``_open_readable``). True when something was."""
    from . import vault

    changed = False
    for key, value in _readable_settings(dst):
        dst.execute("UPDATE settings SET value = ? WHERE key = ?", (vault.encrypt(value), key))
        changed = True
    for row_id, data, found in _code_rows(dst):
        data.update({k: vault.encrypt(str(data[k])) for k in found})
        dst.execute("UPDATE module_rows SET data = ? WHERE id = ?", (json.dumps(data), row_id))
        changed = True
    return changed


def _open_readable(conn: sqlite3.Connection) -> bool:
    """What a backup without a passphrase sealed is readable again. Sealed by another system it cannot be read and is left out; True then."""
    from . import vault

    lost = False
    for key, value in _readable_settings(conn):
        if value.startswith(vault.PREFIX):
            text = vault.decrypt(value)
            db.set_setting(conn, key, text or None)
            lost = lost or not text
    for row_id, data, found in _code_rows(conn):
        sealed = [k for k in found if str(data[k]).startswith(vault.PREFIX)]
        for k in sealed:
            data[k] = vault.decrypt(data[k])
            if not data[k]:
                del data[k]
                lost = True
        if sealed:
            conn.execute("UPDATE module_rows SET data = ? WHERE id = ?", (json.dumps(data), row_id))
    return lost


def _take_secrets(dst: sqlite3.Connection) -> dict:
    """Every secret out of the COPY of the database (it comes back readable here, the copy is left without it): what travels in the secrets block.
    Locations: the kept tokens, the access keys of sources, the passwords in the settings of plugins, sealed settings (the push key), the logins with an
    account, and what is plain in the database: the access codes of the pages of integrations and the keys of the price services."""
    from . import vault

    out: dict = {"v": 1, "api_tokens": {}, "sources": {}, "addon_settings": {}, "settings": {}, "module_rows": {}, "connections": {}}
    out |= {"connection_states": {}, "plain_settings": {}}
    for row in dst.execute("SELECT id, token_enc FROM api_tokens WHERE token_enc IS NOT NULL").fetchall():
        if text := vault.decrypt(row["token_enc"]):
            out["api_tokens"][str(row["id"])] = text
    dst.execute("UPDATE api_tokens SET token_enc = NULL")
    for row in dst.execute("SELECT id, token FROM sources WHERE token IS NOT NULL").fetchall():
        if text := vault.decrypt(row["token"]):
            out["sources"][str(row["id"])] = text
    dst.execute("UPDATE sources SET token = NULL")
    for row in dst.execute("SELECT id, settings FROM vehicle_addons").fetchall():
        values = json.loads(row["settings"] or "{}")
        sealed = {k: vault.decrypt(v) for k, v in values.items() if isinstance(v, str) and v.startswith(vault.PREFIX)}
        if sealed:
            out["addon_settings"][str(row["id"])] = {k: v for k, v in sealed.items() if v}
            dst.execute(
                "UPDATE vehicle_addons SET settings = ? WHERE id = ?",
                (json.dumps({k: v for k, v in values.items() if k not in sealed}), row["id"]),
            )
    for row in dst.execute("SELECT id, secret, state FROM connections WHERE secret != ''").fetchall():  # the logins with an account
        if text := vault.decrypt(row["secret"]):
            out["connections"][str(row["id"])] = text
            out["connection_states"][str(row["id"])] = row["state"]  # (a login that asked to be done again comes back asking)
    dst.execute("UPDATE connections SET secret = '', state = 'login_required' WHERE secret != ''")
    for row in dst.execute("SELECT key, value FROM settings WHERE value LIKE ?", (vault.PREFIX + "%",)).fetchall():
        if text := vault.decrypt(row["value"]):
            out["settings"][row["key"]] = text
        dst.execute("DELETE FROM settings WHERE key = ?", (row["key"],))
    for key, value in _readable_settings(dst):
        out["plain_settings"][key] = value
        dst.execute("DELETE FROM settings WHERE key = ?", (key,))
    for row_id, data, found in _code_rows(dst):
        out["module_rows"][str(row_id)] = {k: data.pop(k) for k in found}
        dst.execute("UPDATE module_rows SET data = ? WHERE id = ?", (json.dumps(data), row_id))
    return out


def _give_back(conn: sqlite3.Connection, held: dict) -> None:
    """The secrets of a block into the restored database, sealed with the key of THIS system. The numbers are those of the backup: the database came back as it was."""
    from . import connectors, vault

    for key, token in (held.get("api_tokens") or {}).items():
        if str(key).isdigit() and isinstance(token, str):
            connectors.remember(conn, int(key), token)  # only kept when it really is the token of that fingerprint
    for key, text in (held.get("sources") or {}).items():
        if str(key).isdigit() and isinstance(text, str) and text:
            conn.execute("UPDATE sources SET token = ? WHERE id = ?", (vault.encrypt(text), int(key)))
    for key, items in (held.get("addon_settings") or {}).items():
        row = conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (int(key),)).fetchone() if str(key).isdigit() else None
        if row and isinstance(items, dict):
            values = json.loads(row["settings"] or "{}")
            values.update({k: vault.encrypt(v) for k, v in items.items() if isinstance(v, str) and v})
            conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(values), int(key)))
    states = held.get("connection_states") or {}  # (not in a block of format 2: connected)
    for key, text in (held.get("connections") or {}).items():
        if str(key).isdigit() and isinstance(text, str) and text:
            state = "login_required" if states.get(key) == "login_required" else "ok"
            conn.execute("UPDATE connections SET secret = ?, state = ? WHERE id = ?", (vault.encrypt(text), state, int(key)))
    for key, text in (held.get("settings") or {}).items():
        if isinstance(key, str) and isinstance(text, str) and text:
            db.set_setting(conn, key, vault.encrypt(text))
    for key, text in (held.get("plain_settings") or {}).items():
        if isinstance(key, str) and key.startswith(READABLE_SECRETS) and isinstance(text, str) and text:
            db.set_setting(conn, key, text)  # (as the app keeps them)
    for key, items in (held.get("module_rows") or {}).items():
        row = conn.execute("SELECT data FROM module_rows WHERE id = ?", (int(key),)).fetchone() if str(key).isdigit() else None
        if row and isinstance(items, dict):
            data = json.loads(row["data"] or "{}")
            data.update({str(k)[:31]: str(v)[:20000] for k, v in items.items() if isinstance(v, str | int | float)})
            conn.execute("UPDATE module_rows SET data = ? WHERE id = ?", (json.dumps(data), int(key)))


def _unreadable(conn: sqlite3.Connection) -> bool:
    """Is a sealed secret left that THIS system cannot open (kept tokens, keys of sources, logins with an account, sealed settings, passwords of plugins: sealed by
    another system, and no block brought them back)? The push key is none of them: the app makes a new one, and the phones that hung on the old one are counted
    where they are forgotten (``push.drop_dead_devices``)."""
    from . import vault

    held = [
        r[0]
        for r in conn.execute(
            "SELECT token_enc FROM api_tokens UNION ALL SELECT token FROM sources UNION ALL SELECT secret FROM connections "
            "UNION ALL SELECT value FROM settings WHERE key != 'push.vapid_private'"
        )
    ]
    for row in conn.execute("SELECT settings FROM vehicle_addons"):
        held += json.loads(row["settings"] or "{}").values()
    return any(isinstance(v, str) and v.startswith(vault.PREFIX) and not vault.decrypt(v) for v in held)


def restore(data: zipsource.Source, passphrase: str = "") -> bool:
    """Replace the current database and files. A safety copy of the current state is stored first. With the right ``passphrase`` the secrets of the
    file come back as well; a wrong one stops everything before anything is touched. ``data``: the bytes of the file or the file itself (an upload on disk
    is read member by member, not held in memory as a whole). True when some of it has to be set up again (secrets that could not be read, phones
    that can no longer be reached, the calendar address)."""
    if zipsource.size_of(data) > MAX_RESTORE_BYTES:
        raise BackupError("err.backup_big")
    try:
        zf = zipsource.open_zip(data)
    except zipfile.BadZipFile:
        raise BackupError("err.backup_invalid") from None
    with zf:
        names = zf.namelist()
        if "manifest.json" not in names or "carassistant.db" not in names or not all(_safe_member(n) for n in names):
            raise BackupError("err.backup_invalid")
        try:
            manifest = json.loads(zf.read("manifest.json"))
        except ValueError:
            raise BackupError("err.backup_invalid") from None
        if manifest.get("kind", "system") != "system":
            raise BackupError("err.backup_kind")  # a vehicle backup belongs on the Add vehicle page
        if (
            manifest.get("app") != "carassistant"
            or int(manifest.get("format", 1)) > FORMAT
            or int(manifest.get("schema", 0)) > len(db.MIGRATIONS)
        ):
            raise BackupError("err.backup_version")
        held = None
        if backupsecrets.NAME in names and passphrase:
            try:
                held = backupsecrets.unseal(zf.read(backupsecrets.NAME), backupsecrets.clean(passphrase))
            except backupsecrets.WrongPassphrase:
                raise BackupError("err.bk_passphrase") from None
        with tempfile.TemporaryDirectory() as tmp:
            tmp_db = Path(tmp) / "carassistant.db"
            tmp_db.write_bytes(zf.read("carassistant.db"))
            check = sqlite3.connect(tmp_db)
            try:
                if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                    raise BackupError("err.backup_invalid")
            except sqlite3.DatabaseError:
                raise BackupError("err.backup_invalid") from None
            finally:
                check.close()

            safety_dir = config.data_dir() / "backups"
            safety_dir.mkdir(mode=0o700, exist_ok=True)
            stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
            with (safety_dir / f"pre-restore-{stamp}.zip").open("wb") as kept:
                create(safety=True, out=kept)  # (on the disk, piece by piece: the files of the app may be many)
            for old in sorted(safety_dir.glob("pre-restore-*.zip"))[:-3]:
                old.unlink()

            src, live = sqlite3.connect(tmp_db), db.connect()
            try:  # through SQLite, page by page: other connections that are open see the old or the restored data, never a mix
                src.backup(live)
            finally:
                src.close()
                live.close()
            files = config.files_dir()
            shutil.rmtree(files, ignore_errors=True)
            files.mkdir(mode=0o700, parents=True, exist_ok=True)
            for name in names:
                if name.startswith("files/") and not name.endswith("/"):
                    dest = files / PurePosixPath(name).relative_to("files")
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(name) as source, dest.open("wb") as written:
                        shutil.copyfileobj(source, written, 1024 * 1024)  # (a file of 500 MB is no block in memory)
            if int(manifest.get("format", 1)) >= 3:  # (an older file holds no own price sources: the ones of this system stay)
                _put_providers(zf, names)
    db.migrate()
    from . import calendar_feed, connectors, hausers, push, rights

    hausers.forget()  # who is an administrator in Home Assistant is asked again: the file may be older than the last change there

    with db.tx() as conn:
        db.set_setting(conn, hausers.RELINK, "1")  # (the people of Home Assistant in the file may be those of another one)
        db.set_setting(
            conn, rights.RESET_DONE, "1" if config.rights_reset() else None
        )  # (of THIS system: an option left on must not reset the file's people)
        lost = _open_readable(conn)
        if held:
            _give_back(conn, held)
        connectors.reseal(conn)  # (a kept token that came in readable, format 1, is sealed with this system's key)
        phones = push.drop_dead_devices(conn)
        calendar = bool(db.get_setting(conn, calendar_feed.SETTING)) and not calendar_feed.enabled(conn)
        lost = lost or _unreadable(conn)
    log.info("System backup restored (schema %s)", manifest.get("schema", "?"))
    return lost or bool(phones) or calendar or (backupsecrets.NAME in names and not held)
