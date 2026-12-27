"""Integrations and plugins of ONE vehicle: upload a package, set it up, change its settings, remove it.

A package is a ``plugin.json`` (or a zip holding it). Only this manifest is read and stored – nothing from a package is ever
executed. A plugin talks to Car Assistant from outside (in the car, on a Pi, ...) with the token created when it is set up.
"""

from __future__ import annotations

import contextlib
import io
import json
import logging
import re
import sqlite3
import zipfile
from datetime import UTC, datetime
from urllib.parse import urlsplit

from . import addonurl, connectors, vault
from . import items as item_rows

ID = re.compile(r"^[a-z0-9][a-z0-9_-]{1,40}$")
KEY = re.compile(r"^[a-z][a-z0-9_]{0,30}$")
SIGNAL = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")  # a free signal / series name
KINDS = ("plugin", "integration")
MIN_APP = re.compile(r"^\d{1,4}(\.\d{1,4}){1,3}$")


def clean_min_app(raw) -> str:
    """``min_app``: the oldest Car Assistant a package runs on ("0.7.22"); anything that is no version number counts as none (docs/sources.md)."""
    return raw.strip() if isinstance(raw, str) and MIN_APP.match(raw.strip()) else ""


def check_min_app(manifest: dict) -> None:
    """A package that asks for a newer Car Assistant than this one is neither installed nor updated (the list does not offer it either)."""
    from .sources import app_ok

    if not app_ok(manifest.get("min_app", "")):
        raise AddonError("addon.err_min_app")


PAGE_FIELD_TYPES = (
    "text",
    "textarea",
    "number",
    "bool",
    "select",
    "url",
    "hex",
    "date",
    "secret",
)  # what an integration page may hold per entry
MAX_PAGES = 10
APP_LINKS = {  # the pages of the app itself a tile may open (``link: {"app": "security"}``): name -> path below /v/<car>/
    "security": "security",
    "map": "map",
    "trips": "trips",
    "fuel": "fuel",
    "more": "more",
    "home": "",
}
MAX_TEXT_BLOCKS = 300
MAX_TEXT_BYTES = 30000  # all the text of one ``text`` page
DRAWN_KINDS = (
    "emergency",
    "checklist",
)  # pages the app draws by itself (the emergency card and its checklists, ``emergency.py``); the data is in the ``emergency`` key
MAX_PAGE_FIELDS = 20
FIELD_TYPES = (  # what a plugin may ask the user for in its settings page (docs/plugins.md)
    "text", "password", "textarea", "number", "slider", "bool", "select", "radio", "multiselect", "interfaces", "list", "url", "email", "time", "date",
    "color", "section", "info", "value", "tab", "group", "items",
)  # fmt: skip
NO_VALUE = ("section", "info", "tab", "group")  # headings, texts and tabs: nothing to store
CHOICE = ("select", "radio", "multiselect")
MAX_OPTIONS = 30
MAX_PACKAGE = 100_000
MAX_MANIFEST = 90_000
MAX_STORED = 2_000_000  # a manifest the app cleaned and stored itself is LONGER than the file it came from (defaults written out)
MAX_OFFERS = 300  # interfaces one setting of the type ``interfaces`` may NAME in ``offers``; without a list it offers all that have a name
OUTPUT_MAX = 60_000  # the most characters a read-only text box (``textarea`` + ``readonly``) holds
MAX_TABS = 12  # tabs of a settings page; they do not count as fields


# optional integrations offered for every vehicle (nothing is added unless the user picks it)
# ---- the optional "service" of a plugin: its own process in this add-on (see pluginsvc.py and docs/plugins.md)
SERVICE_ENTRY = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./-]{0,100}\.py")
SERVICE_PYTHON = re.compile(r">=3\.\d{1,2}")
SERVICE_REQ = re.compile(
    r"[A-Za-z0-9][A-Za-z0-9._-]{0,60}(\[[A-Za-z0-9_,-]{1,40}\])?"
    r"((==|>=|<=|~=|!=|<|>)[A-Za-z0-9.*+_-]{1,30}(,(==|>=|<=|~=|!=|<|>)[A-Za-z0-9.*+_-]{1,30})*)?"
)
SERVICE_PREFIX = re.compile(r"/[A-Za-z0-9_.-]{1,30}(/[A-Za-z0-9_.-]{1,30}){0,3}/")
SERVICE_HOST = re.compile(r"(\*\.)?[a-z0-9]([a-z0-9-]{0,60}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,60}[a-z0-9])?){1,6}")
SERVICE_TOKEN_HEADER = re.compile(r"[A-Za-z][A-Za-z0-9-]{1,39}")
SERVICE_TOKEN_HEADER_DENIED = {
    "host",
    "cookie",
    "authorization",
    "proxy-authorization",
    "connection",
    "keep-alive",
    "te",
    "trailer",
    "upgrade",
    "origin",
    "referer",
    "user-agent",
    "accept",
    "x-requested-with",
}  # headers the proxy, the browser or the network own: a service cannot use them as its key
SERVICE_TOKEN_HEADER_DENIED_START = ("x-ca-", "content-", "transfer-", "sec-", "proxy-", "x-forwarded-", "x-ingress", "x-hass", "cf-")
SERVICE_ENV = re.compile(r"[A-Z][A-Z0-9_]{0,39}")
SERVICE_ENV_DENIED = ("PATH", "HOME", "USER", "SHELL", "LANG", "TZ", "SUPERVISOR_TOKEN", "HASSIO_TOKEN")
SERVICE_ENV_DENIED_START = ("CA_", "LD_", "PYTHON", "DYLD_", "CARASSISTANT_", "MQTT_")


def clean_service(raw: object) -> dict | None:
    """The ``service`` object of a manifest, cleaned. Raises AddonError when it is there but not usable (the package is refused)."""
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise AddonError("addon.err_service")
    entry = raw.get("entry")
    if not isinstance(entry, str) or not SERVICE_ENTRY.fullmatch(entry) or ".." in entry or "//" in entry:
        raise AddonError("addon.err_service")
    python = raw.get("python")
    if python is not None and not (isinstance(python, str) and SERVICE_PYTHON.fullmatch(python.replace(" ", ""))):
        raise AddonError("addon.err_service")
    reqs = raw.get("requirements") or []
    if (
        not isinstance(reqs, list)
        or len(reqs) > 30
        or not all(isinstance(r, str) and SERVICE_REQ.fullmatch(r.replace(" ", "")) for r in reqs)
    ):
        raise AddonError("addon.err_service")
    routes_in = raw.get("routes") or []
    if not isinstance(routes_in, list) or len(routes_in) > 10:
        raise AddonError("addon.err_service")
    routes = []
    for r in routes_in:
        prefix = r.get("prefix") if isinstance(r, dict) else None
        if not isinstance(prefix, str) or not SERVICE_PREFIX.fullmatch(prefix) or ".." in prefix:
            raise AddonError("addon.err_service")
        route = {"prefix": prefix, "public": r.get("public") is True}
        header = r.get("token_header")
        if (
            header is not None
        ):  # present but not usable = the package is refused: a hardening that is silently dropped would leave the route open
            if (
                not route["public"]
                or not isinstance(header, str)
                or not SERVICE_TOKEN_HEADER.fullmatch(header)
                or header.lower() in SERVICE_TOKEN_HEADER_DENIED
                or header.lower().startswith(SERVICE_TOKEN_HEADER_DENIED_START)
            ):
                raise AddonError("addon.err_service")
            route["token_header"] = header
        routes.append(route)
    connects_in = (
        raw.get("connects") or []
    )  # the hosts the service says it talks to (shown for the approval; the app does not block others)
    if (
        not isinstance(connects_in, list)
        or len(connects_in) > 10
        or not all(isinstance(h, str) and SERVICE_HOST.fullmatch(h.lower()) for h in connects_in)
    ):
        raise AddonError("addon.err_service")
    env_in = raw.get("env") or {}
    if not isinstance(env_in, dict) or len(env_in) > 20:
        raise AddonError("addon.err_service")
    env = {}
    for name, value in env_in.items():
        if (
            not isinstance(name, str)
            or not SERVICE_ENV.fullmatch(name)
            or name in SERVICE_ENV_DENIED
            or name.startswith(SERVICE_ENV_DENIED_START)
            or not isinstance(value, str)
        ):
            raise AddonError("addon.err_service")
        env[name] = value[:200]
    token = raw.get("token")
    if token is not None and not isinstance(token, bool):  # ``false`` = a service without a token; anything but a yes/no is refused
        raise AddonError("addon.err_service")
    files = raw.get("files")
    if files is not None and files != "read":  # ``"read"``: the service may READ the files of the package; nothing else exists
        raise AddonError("addon.err_service")
    return {
        "entry": entry,
        **({"token": False} if token is False else {}),
        **({"files": "read"} if files == "read" else {}),
        **({"python": python.replace(" ", "")} if python else {}),
        "requirements": [r.replace(" ", "") for r in reqs],
        "routes": routes,
        "env": env,
        **({"connects": [h.lower() for h in connects_in]} if connects_in else {}),
    }


DOWNLOAD_PATH = re.compile(r"/[A-Za-z0-9_./~%+-]{1,150}")


def clean_downloads(raw, service: dict | None, setting_types: dict[str, str] | None = None) -> list[dict]:
    """Files a plugin's service offers for download: ``[{"label", "path", "note", "icon", "place", "when"}]``. The path must lie under one of the
    service's routes (the app shows a button; the file itself comes from the service). ``icon`` (optional, one of the app's symbols) tells two
    downloads apart where the tile shows symbols only; without it the symbol is the arrow down. ``place`` is ``tile`` (default) or ``settings`` (the tab
    *General* of the settings page); ``when`` says when the button shows (``clean_when``). Anything else is dropped."""
    from . import icons

    prefixes = [r["prefix"] for r in (service or {}).get("routes", [])]
    out: list[dict] = []
    for item in (raw if isinstance(raw, list) else [])[:10]:
        path = item.get("path") if isinstance(item, dict) else None
        if not isinstance(path, str) or not DOWNLOAD_PATH.fullmatch(path) or ".." in path or not any(path.startswith(p) for p in prefixes):
            continue
        when = clean_when(item.get("when"), setting_types or {})
        if when is None:  # a condition that cannot be read: the button stays away rather than show when it should not
            continue
        out.append(
            {
                "label": _text(item, "label", 60) or path.rsplit("/", 1)[-1],
                "path": path,
                "note": _text(item, "note", 200),
                **({"icon": item["icon"]} if isinstance(item.get("icon"), str) and item["icon"] in icons.ICONS else {}),
                **({"place": "settings"} if item.get("place") == "settings" else {}),
                **({"when": when} if when else {}),
                **(
                    {"l10n": texts} if (texts := _l10n(item.get("l10n"), {"label": 60, "note": 200})) else {}
                ),  # label / note in other languages
            }
        )
    return out


# ---- conditions (``when``): when a button or a download shows, and when the set-up counts as done (docs/plugins.md, "Conditions")
WHEN_TESTS = 5  # at most this many tests in one ``when`` (all must hold)


def _when_key_test(t: dict) -> dict | None:
    """One test of ONE setting of a ``when``: ``equals`` (a value; a switch is ``true`` / ``false``) and ``set`` (filled in / empty) are the first forms
    and stay as they were; like ``show_if`` it also knows ``not`` (another value), ``in`` / ``not_in`` (a list of up to 12 values) and ``has`` (a
    ``multiselect`` with this box ticked). Whatever cannot be read gives None."""
    key = t["key"]
    if isinstance(t.get("equals"), str | int | bool):
        return {"key": key, "equals": _show_text(t["equals"])}
    if isinstance(t.get("set"), bool):
        return {"key": key, "set": t["set"]}
    for op in ("not", "has"):
        if op in t:
            value = _show_text(t[op])
            return {"key": key, op: value} if value is not None else None
    for op in ("in", "not_in"):
        if op in t:
            raw = t[op]
            values = [_show_text(v) for v in raw] if isinstance(raw, list) and 1 <= len(raw) <= SHOW_MAX_VALUES else []
            return {"key": key, op: values} if values and None not in values else None
    return None


def clean_when(raw, setting_types: dict[str, str], allow_setup: bool = True) -> list[dict] | None:
    """The ``when`` of a button, a download or the ``done_when`` of the set-up: ONE test or a list of up to 5 (all must hold). A test is
    ``{"setup": "done" | "open"}``, ``{"token": true | false}``, ``{"downloaded": ...}`` or a test of one setting (``_when_key_test``): ``{"key": "<setting>",
    "equals": value}``, ``"set": true | false``, ``"not": value``, ``"in": [values]``, ``"not_in": [values]``, ``"has": value``.
    No ``when`` gives ``[]``; a ``when`` that cannot be read gives ``None`` - the caller then drops the thing it belongs to (a condition that is
    silently ignored would show what the plugin meant to hide)."""
    if raw is None:
        return []
    tests_in = raw if isinstance(raw, list) else [raw]
    if not tests_in or len(tests_in) > WHEN_TESTS:
        return None
    out: list[dict] = []
    for t in tests_in:
        if not isinstance(t, dict):
            return None
        if "setup" in t:
            if not allow_setup or t["setup"] not in ("done", "open"):
                return None
            out.append({"setup": t["setup"]})
        elif "token" in t:
            if not isinstance(t["token"], bool):
                return None
            out.append({"token": t["token"]})
        elif "downloaded" in t:  # true / false = any file of the package, or the name of one bundle or file
            what = t["downloaded"]
            if not isinstance(what, bool) and not (isinstance(what, str) and FILE_NAME.fullmatch(what)):
                return None
            out.append({"downloaded": what})
        elif isinstance(t.get("key"), str) and t["key"] in setting_types and setting_types[t["key"]] not in NO_VALUE:
            test = _when_key_test(t)
            if test is None:
                return None
            out.append(test)
        else:
            return None
    return out


def when_holds(
    tests: list[dict], *, setup_done: bool, has_token: bool, values: dict, types: dict[str, str], delivered: frozenset[str] = frozenset()
) -> bool:
    """Do all tests of a ``when`` hold right now? ``values`` are the stored settings (a switch is ``1`` / ``0``, a password never counts as set
    here because it is not in ``values`` readable)."""
    for t in tests:
        if "setup" in t:
            ok = setup_done == (t["setup"] == "done")
        elif "token" in t:
            ok = has_token == t["token"]
        elif "downloaded" in t:
            what = t["downloaded"]
            ok = (what in delivered) if isinstance(what, str) else (bool(delivered) == what)
        else:
            have = values.get(t["key"], "")
            have = "" if have is None else str(have)
            picked = have.split(",") if have and types.get(t["key"]) == "multiselect" else [have]  # the ticked boxes of a multiselect
            if "equals" in t:
                ok = have == t["equals"]
            elif "set" in t:
                ok = (have != "" and not (types.get(t["key"]) == "bool" and have == "0")) == t["set"]
            elif "not" in t:
                ok = have != t["not"]
            elif "in" in t:
                ok = any(p in t["in"] for p in picked)
            elif "not_in" in t:
                ok = not any(p in t["not_in"] for p in picked)
            else:
                ok = t["has"] in picked
        if not ok:
            return False
    return True


def version_state(have: str, offered: str) -> str:
    """What a file the plugin offers (``offered``) means for what lies on the car (``have``): ``update`` (the offer is newer), ``current``,
    or ``newer`` (the car has a newer one); ``""`` when the plugin did not say what is on the car."""
    from .sources import version_key

    if not have or not offered:
        return ""

    def plain(text: str) -> str:  # "v8", "V8", "Build 7" and "8" are versions by their numbers; so are "V1.21" and "1.21"
        text = text.strip().lower()
        return re.sub(r"^[^\d]*(?=\d)", "", text)

    a, b = version_key(plain(have)), version_key(plain(offered))
    return "current" if a == b else "update" if b > a else "newer"


CAPABILITY_PATH = re.compile(r"/[A-Za-z0-9_./~%+-]{1,150}")


def clean_capabilities(raw, service: dict | None) -> dict:
    """What a plugin offers the APP besides the data it sends (docs/plugins.md, "Capabilities"): so far ``navigate`` - the plugin can take a
    destination and pass it on to its car. The ``path`` is a route of the plugin's own service that is NOT public; anything else is dropped."""
    out: dict = {}
    nav = raw.get("navigate") if isinstance(raw, dict) else None
    path = nav.get("path") if isinstance(nav, dict) else None
    prefixes = [r["prefix"] for r in (service or {}).get("routes", []) if not r.get("public")]
    if isinstance(path, str) and CAPABILITY_PATH.fullmatch(path) and ".." not in path and any(path.startswith(p) for p in prefixes):
        out["navigate"] = {"path": path, "label": _text(nav, "label", 40)}
    return out


# ---- files a package brings for download ("assets"): checked binaries the app hands out itself, never runs (docs/plugins.md)
FILE_EXTENSIONS = (".jar", ".zip", ".bin", ".json", ".txt", ".md", ".pdf")  # a fixed list - nothing that could be run
FILE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,79}")
FILE_VERSION = re.compile(
    r"[0-9A-Za-z](?:[0-9A-Za-z._+ -]{0,18}[0-9A-Za-z])?"
)  # the version of a file the plugin offers (shown, compared with what is on the car); "Build 7" is fine


def _file_version(item: dict) -> dict:
    """``version`` (what the plugin offers) and ``installed`` (the key of a setting in which the plugin reports what lies on the car) of a file or a
    bundle; whatever is unusable is left out - they are only shown, never needed. ``installed`` is checked against the settings later."""
    out = {}
    if isinstance(item.get("version"), str) and FILE_VERSION.fullmatch(item["version"]):
        out["version"] = item["version"]
    if isinstance(item.get("installed"), str) and KEY.match(item["installed"]):
        out["installed"] = item["installed"]
    return out


CUSTOM_LIMITS = {
    "custom.css": 40_000,
    "custom.js": 60_000,
}  # the two files of a package for its OWN pages (customassets.py): the only .css / .js a ``files`` entry may be


PKG_PATH = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./-]{0,158}")
MAX_FILES_N = 10
MAX_FILE_BYTES = 8_000_000
MAX_FILES_TOTAL = 20_000_000
MAX_BUNDLES = 5
MAX_BUNDLE_ENTRIES = 40
FILE_TYPES = {
    ".jar": "application/java-archive",
    ".zip": "application/zip",
    ".bin": "application/octet-stream",
    ".json": "application/json",
    ".txt": "text/plain; charset=utf-8",
    ".md": "text/markdown; charset=utf-8",
    ".pdf": "application/pdf",
    ".css": "text/css; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
}


def _safe_path(value: object) -> str | None:
    if not isinstance(value, str) or not PKG_PATH.fullmatch(value) or ".." in value.split("/") or value.startswith("/") or "//" in value:
        return None
    return value


def clean_files(raw) -> list[dict]:
    """The ``files`` of a manifest: ``[{"name", "path", "label", "note", "sha256", "size"}]``. Checksum and size are required; a file with a
    forbidden ending, a wrong shape or too big is a reason to refuse the whole package (a package must not half-arrive)."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAX_FILES_N:
        raise AddonError("addon.err_files")
    out: list[dict] = []
    total = 0
    for item in raw:
        if not isinstance(item, dict):
            raise AddonError("addon.err_files")
        name, path = item.get("name"), _safe_path(item.get("path"))
        sha, size = item.get("sha256"), item.get("size")
        hidden = item.get("hidden")
        if hidden is not None and not isinstance(hidden, bool):  # a yes / no; anything else refuses the package
            raise AddonError("addon.err_files")
        ext = ("." + name.rsplit(".", 1)[-1].lower()) if isinstance(name, str) and "." in name else ""
        custom = (
            isinstance(name, str) and name in CUSTOM_LIMITS
        )  # custom.css / custom.js: no download, never listed - the pages of the package load them (after the person approved the package)
        if custom and (path != name or not isinstance(size, int) or isinstance(size, bool) or size > CUSTOM_LIMITS[name]):
            raise AddonError("addon.err_custom_files")
        if (
            not isinstance(name, str)
            or not FILE_NAME.fullmatch(name)
            or (ext not in FILE_EXTENSIONS and not custom)
            or path is None
            or not path.lower().endswith(ext)
            or not isinstance(sha, str)
            or not re.fullmatch(r"[0-9a-f]{64}", sha.lower())
            or isinstance(size, bool)
            or not isinstance(size, int)
            or not 1 <= size <= MAX_FILE_BYTES
            or any(f["name"] == name or f["path"] == path for f in out)
        ):
            raise AddonError("addon.err_files")
        total += size
        out.append(
            {
                "name": name,
                "path": path,
                "label": _text(item, "label", 80) or name,
                "note": _text(item, "note", 300),
                "sha256": sha.lower(),
                "size": size,
                **(
                    {"l10n": _l10n(item.get("l10n"), {"label": 80, "note": 300})}
                    if _l10n(item.get("l10n"), {"label": 80, "note": 300})
                    else {}
                ),
                **({"hidden": True} if hidden or custom else {}),  # not offered as a download; only a service that reads the files sees it
                **_file_version(item),
            }
        )
    if total > MAX_FILES_TOTAL:
        raise AddonError("addon.err_files")
    return out


def clean_bundles(raw, files: list[dict]) -> list[dict]:
    """The ``bundles`` of a manifest: zip files the app builds on request from files of the package (its text files and its ``files``)."""
    if raw is None:
        return []
    if not isinstance(raw, list) or len(raw) > MAX_BUNDLES:
        raise AddonError("addon.err_files")
    out: list[dict] = []
    for item in raw:
        name = item.get("name") if isinstance(item, dict) else None
        entries_in = item.get("entries") if isinstance(item, dict) else None
        if (
            not isinstance(name, str)
            or not FILE_NAME.fullmatch(name)
            or not name.lower().endswith(".zip")
            or any(b["name"] == name for b in out)
            or any(f["name"] == name for f in files)
            or not isinstance(entries_in, list)
            or not 1 <= len(entries_in) <= MAX_BUNDLE_ENTRIES
        ):
            raise AddonError("addon.err_files")
        entries = []
        for e in entries_in:
            src, dst = _safe_path(e.get("from")) if isinstance(e, dict) else None, _safe_path(e.get("to")) if isinstance(e, dict) else None
            if src is None or dst is None or any(x["to"] == dst for x in entries):
                raise AddonError("addon.err_files")
            entries.append({"from": src, "to": dst})
        extra = {}
        if (
            isinstance(item, dict) and item.get("connection_file_to") is not None
        ):  # the connection file (with the token) goes into the zip at this path
            to = _safe_path(item.get("connection_file_to"))
            if to is None or any(x["to"] == to for x in entries):
                raise AddonError("addon.err_files")
            extra["connection_file_to"] = to
        if _l10n(item.get("l10n"), {"label": 80, "note": 300}):  # the texts in other languages, like the settings have
            extra["l10n"] = _l10n(item.get("l10n"), {"label": 80, "note": 300})
        out.append(
            {
                "name": name,
                "label": _text(item, "label", 80) or name,
                "note": _text(item, "note", 300),
                "entries": entries,
                **_file_version(item),
                **extra,
            }
        )
    return out


def _installed_keys(items: list[dict], writable: set[str]) -> list[dict]:
    """``installed`` must name a setting the plugin can write itself (a ``value`` field or ``service_writable``); otherwise nothing could ever fill it."""
    return [{k: v for k, v in it.items() if k != "installed" or v in writable} for it in items]


def custom_files(manifest: dict) -> list[tuple[str, str]]:
    """``custom.css`` / ``custom.js`` of a manifest as (name, sha256): the code and the styles of the package for its own pages. A change of them is never taken over
    by an Update - the person looks at the new checksum and approves again."""
    return sorted((f["name"], f["sha256"]) for f in manifest.get("files", []) if f.get("name") in CUSTOM_LIMITS)


def needs_package(manifest: dict) -> bool:
    """A package with a service, files or bundles comes as a ``package.zip`` of a source (its sha256 is checked); a plain description does not."""
    return bool(manifest.get("service") or manifest.get("files") or manifest.get("bundles"))


def line_keys(manifest: dict, vals: dict | None = None) -> list[str]:
    """The display lines of the rows of the ``items`` settings (a field of the type ``value`` in a row) that the service may write: ``<setting>.<row>.<field>``
    (items.py, ``write_line``). Without ``vals`` one entry per line with the row left open (``<row>``): what an administrator approves. With the stored
    values the keys of the rows that exist - the rows of the catalogue that are on and the own rows: what the API lists as ``writable``."""
    out: set[str] = set()
    for f in manifest.get("settings", []):
        if f.get("type") != "items":
            continue
        key = f["key"]
        stored = None if vals is None else item_rows.parse(vals.get(key))
        for row in f.get("catalog", []):
            names = [fd["key"] for fd in row["fields"] if fd["type"] == "value"]
            if stored is None:
                out |= {f"{key}.<row>.{n}" for n in names}
            elif isinstance(stored.get(row["id"]), dict) and stored[row["id"]].get("on") is True:
                out |= {f"{key}.{row['id']}.{n}" for n in names}
        names = [fd["key"] for fd in (f.get("custom") or {}).get("fields", []) if fd["type"] == "value"]
        if stored is None:
            out |= {f"{key}.<row>.{n}" for n in names}
        else:
            ids = [
                str(r["id"])
                for r in stored.get(item_rows.CUSTOM) or []
                if isinstance(r, dict) and r.get("id") and r.get("kind") != item_rows.HEADER
            ]
            out |= {f"{key}.{i}.{n}" for i in ids for n in names}
    return sorted(out)


def approval_fingerprint(manifest: dict) -> str:
    """What an administrator approves: the description of the service and the list of files and bundles (names, checksums, sizes). A new
    version that changes any of it needs a new approval."""
    import hashlib

    thing = {
        "service": manifest.get("service"),
        "files": [
            (f["name"], f["sha256"], f["size"], *((True,) if f.get("hidden") else ())) for f in manifest.get("files", [])
        ],  # a hidden file is part of what is approved (only then: approvals given before stay valid)
        "bundles": [
            {k: v for k, v in b.items() if k not in ("version", "installed")} for b in manifest.get("bundles", [])
        ],  # the version a bundle is shown with is no part of what is approved
    }
    writable = sorted(
        [f["key"] for f in manifest.get("settings", []) if f.get("service_writable") or f.get("type") == "value"] + line_keys(manifest)
    )
    if writable:  # only then: approvals given before the service could change settings stay valid
        thing["writable"] = writable
    frames = [(p["id"], p["route"]) for p in manifest.get("pages", []) if p.get("kind") == "frame"]
    if frames:  # only then: approvals given before frames existed stay valid
        thing["frames"] = frames
    return (
        hashlib.sha256(json.dumps(thing, sort_keys=True).encode()).hexdigest()
        if (thing["service"] or thing["files"] or thing["bundles"])
        else ""
    )


def service_fingerprint(service: dict | None) -> str:
    """What an administrator approves: the entry, the Python version, the requirements, the routes and the environment of the service."""
    import hashlib

    return hashlib.sha256(json.dumps(service, sort_keys=True).encode()).hexdigest() if service else ""


class AddonError(ValueError):
    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


def _text(data: dict, key: str, limit: int) -> str:
    value = data.get(key)
    return " ".join(value.split())[:limit] if isinstance(value, str) else ""


LANG = re.compile(r"^[a-z]{2,3}(-[A-Za-z]{2,4})?$")


def _popup(raw) -> dict:
    """The explanation a heading may bring: a short ``text`` and up to 6 ``links`` (https only), each translatable. Empty = no button."""
    if not isinstance(raw, dict):
        return {}
    out: dict = {"text": _text(raw, "text", 1000), "links": []}
    if _text(raw, "label", 30):  # what the button says (else "Help")
        out["label"] = _text(raw, "label", 30)
    for x in (raw.get("links") if isinstance(raw.get("links"), list) else [])[:6]:
        url = _text(x, "url", 300) if isinstance(x, dict) else ""
        if url.startswith("https://") and " " not in url and _text(x, "label", 60):
            link = {"label": _text(x, "label", 60), "url": url}
            if _l10n(x.get("l10n"), {"label": 60}):
                link["l10n"] = _l10n(x.get("l10n"), {"label": 60})
            out["links"].append(link)
    if _l10n(raw.get("l10n"), {"text": 1000, "label": 30}):
        out["l10n"] = _l10n(raw.get("l10n"), {"text": 1000, "label": 30})
    return out if out["text"] or out["links"] else {}


def _l10n(raw, limits: dict[str, int]) -> dict[str, dict[str, str]]:
    """Translations of the texts of a package: ``{"de": {"label": "Adresse"}}`` - only the listed keys, only short texts."""
    out: dict[str, dict[str, str]] = {}
    for lang, texts in list((raw if isinstance(raw, dict) else {}).items())[:12]:
        if isinstance(lang, str) and LANG.match(lang) and isinstance(texts, dict):
            clean = {k: _text(texts, k, n) for k, n in limits.items() if _text(texts, k, n)}
            if clean:
                out[lang] = clean
    return out


COMMANDS = {  # the commands towards the car the app knows by name: (needs a confirmation page, default icon). A package may add its own buttons as before.
    "lock": (False, "lock"),
    "unlock": (True, "lock-open-variant"),
    "climate_on": (True, "snowflake"),  # may run the engine or the heating: asked first
    "climate_off": (False, "snowflake"),
    "charge_start": (False, "lightning-bolt"),
    "charge_stop": (False, "stop"),
    "flash_lights": (False, "car-light-dimmed"),
    "honk": (False, "bell"),
    "open_trunk": (True, "car-back"),
    "close_windows": (False, "window-closed-variant"),
    "wake": (False, "power"),
    "scan": (
        False,
        "car-wrench",
    ),  # reads the control units for fault codes - reads only; refused while the car says its ignition is off; the report comes back with ``POST /scan``
    "scan_unit": (
        False,
        "car-wrench",
    ),  # reads ONE control unit again - reads only; its button is on the unit of the Diagnosis tab (``unit`` goes with the call); the report comes back with ``POST /scan`` and ``partial``
    "clear_faults": (
        True,
        "delete",
    ),  # clears the fault memory of ONE control unit: asked first, refused while the ignition is off; its button is not on the tile (it needs the unit): the Security page offers it per control unit
    "connect": (
        False,
        "car-wrench",
    ),  # opens a live session with the diagnostic plug (diagsession.py); the plugin reports with ``POST /diag-session``
    "disconnect": (False, "close"),  # ends it; never refused
    "adapter_info": (False, "information-outline"),  # the plug says who it is, its voltage and protocol - reads only
    "send": (False, "send"),  # a line typed into the log of the live connection: only what asks (diagsession.read_only)
    "readiness": (False, "check-circle-outline"),  # the warning lamp and the inspection monitors - reads only
    "clear_all": (True, "delete"),  # clears the fault memory of EVERY unit with codes, one after the other: asked first with the whole list
}
SESSION = frozenset(
    {"connect", "disconnect", "adapter_info", "readiness", "clear_all", "send"}
)  # the buttons of the live connection: on the Diagnosis tab, not on the tile
CLEARING = frozenset({"clear_faults", "clear_all"})  # the commands that write to the car
SCAN_MODES = ("quick", "full")  # ``mode`` of a button with the command ``scan``: ask the gateway only, or every control unit
PER_UNIT = frozenset(
    {"clear_faults", "scan_unit"}
)  # the commands that need a control unit: ``unit`` and ``expect`` (how many fault codes the person saw) go with the call
MAX_BUTTONS = 3  # what fits in the ONE line of the tile on the smallest phone (docs/plugins.md, Buttons)
MAX_SETTINGS_BUTTONS = 6  # buttons that live in the tab *General* of the settings page instead (``place: "settings"``)
BUTTON_ID = re.compile(r"[a-z][a-z0-9_-]{0,30}")
ROW_BUTTON = re.compile(
    r"(?:[a-z0-9][a-z0-9_-]{1,40}:)?[a-z][a-z0-9_-]{0,30}"
)  # a button of the package - or ``<package id>:<button id>`` of another package of the car


def clean_buttons(
    raw, pages: list[dict], service: dict | None, setting_types: dict[str, str] | None = None, flow_ids: list[str] | None = None
) -> list[dict]:
    """Free buttons of a plugin (docs/plugins.md, "Buttons"): ``{"id", "label", "icon", "page": "<id of a page of the package>"}`` opens a page of the
    plugin, ``{"id", "label", "icon", "action": "/route"}`` makes the app call a route of the plugin's own service (NOT public) and show the answer.
    ``place`` is ``tile`` (default, at most 3: the ONE line of the tile), ``settings`` (at most 6, in the tab *General*: logout, change the login,
    delete data ...) or ``row`` (only for ``row_buttons`` of a table page, never on the tile or in the settings, counts in neither limit; a route of the
    service is required); ``when`` says when the button shows (``clean_when``). Anything that does not fit is dropped."""
    from . import icons

    out: list[dict] = []
    page_ids = {p["id"] for p in pages if isinstance(p, dict) and p.get("id")}
    prefixes = [r["prefix"] for r in (service or {}).get("routes", []) if not r.get("public")]
    for item in raw[: MAX_BUTTONS + MAX_SETTINGS_BUTTONS + len(PER_UNIT | SESSION)] if isinstance(raw, list) else []:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("id"), str)
            or not BUTTON_ID.fullmatch(item["id"])
            or any(b["id"] == item["id"] for b in out)
        ):
            continue
        label = _text(item, "label", 40)
        if not label:
            continue
        place = "settings" if item.get("place") == "settings" else "row" if item.get("place") == "row" else "tile"
        if place == "row" and not (isinstance(item.get("action"), str) and not item.get("page") and not item.get("step")):
            continue  # a button for the rows of a table calls the plugin's service: nothing else makes sense there
        per_unit = item.get("command") in PER_UNIT | SESSION  # not on a tile, so it takes no room of it
        if (
            place != "row"
            and not per_unit
            and sum(1 for b in out if b.get("place", "tile") == place and b.get("command") not in PER_UNIT | SESSION)
            >= (MAX_SETTINGS_BUTTONS if place == "settings" else MAX_BUTTONS)
        ):
            continue
        when = clean_when(item.get("when"), setting_types or {})
        if when is None:  # a condition that cannot be read: the button stays away rather than show when it should not
            continue
        command = (
            item.get("command") if item.get("command") in COMMANDS and place != "row" else None
        )  # a command of the standard vocabulary: asked, audited, limited
        default_icon = COMMANDS[command][1] if command else "play-circle-outline"
        btn = {"id": item["id"], "label": label, "icon": item.get("icon") if item.get("icon") in icons.ICONS else default_icon}
        if item.get("page") in page_ids:
            btn["page"] = item["page"]
        elif item.get("step") in (flow_ids or []):  # opens a step of the set-up flow again (change the login, ...)
            btn["step"] = item["step"]
        else:
            path = item.get("action")
            if not (
                isinstance(path, str) and CAPABILITY_PATH.fullmatch(path) and ".." not in path and any(path.startswith(p) for p in prefixes)
            ):
                continue
            btn["action"] = path
            if _text(item, "confirm", 160):
                btn["confirm"] = _text(item, "confirm", 160)
            if command:
                btn["command"] = command
                if (
                    command == "scan" and item.get("mode") in SCAN_MODES
                ):  # a quick search (the gateway only) or the full one; none = the full one
                    btn["mode"] = item["mode"]
                timeout = item.get("timeout")  # a car in the cloud may need a while to wake up: up to a minute
                btn["timeout"] = min(60, max(5, int(timeout))) if isinstance(timeout, int | float) and not isinstance(timeout, bool) else 20
        if place in ("settings", "row"):
            btn["place"] = (
                place  # ``row``: only for ``row_buttons`` of a table page - not on the tile, not in the settings, no part of either limit
            )
        if when:
            btn["when"] = when
        if _l10n(item.get("l10n"), {"label": 40, "confirm": 160}):
            btn["l10n"] = _l10n(item.get("l10n"), {"label": 40, "confirm": 160})
        out.append(btn)
    return out


def _docs_text(value) -> str:
    """A longer text with its paragraphs: every line is tidied (blanks collapsed), at most one empty line in a row, at most 3000 characters."""
    if not isinstance(value, str):
        return ""
    lines, blank = [], False
    for raw in value.replace("\r\n", "\n").split("\n"):
        line = " ".join(raw.split())
        if not line:
            if lines and not blank:
                lines.append("")
            blank = True
            continue
        lines.append(line)
        blank = False
    return "\n".join(lines).strip()[:3000]


def _package_l10n(raw) -> dict[str, dict[str, str]]:
    """The translations of the package itself: name, description and - with its line breaks - docs."""
    out = _l10n(raw, {"name": 80, "description": 300})
    for lang, texts in list((raw if isinstance(raw, dict) else {}).items())[:12]:
        if isinstance(lang, str) and LANG.match(lang) and isinstance(texts, dict) and _docs_text(texts.get("docs")):
            out.setdefault(lang, {})["docs"] = _docs_text(texts.get("docs"))
    return out


FRAME_ROUTE = re.compile(r"/[A-Za-z0-9_./~%+-]{1,150}")


def _frame_page(page: dict, service: dict | None) -> dict:
    """A page that shows a page of the package's own service inside the app: ``route`` must lie under a NON-public route prefix of that
    service (docs/plugins.md). Anything else is an error: the package is refused when it is read."""
    route = page.get("route")
    prefixes = [r["prefix"] for r in (service or {}).get("routes", []) if not r.get("public")]
    if (
        not isinstance(route, str)
        or not FRAME_ROUTE.fullmatch(route)
        or ".." in route
        or "//" in route
        or not any(route.startswith(p) for p in prefixes)
    ):
        raise AddonError("addon.err_frame")
    from . import icons

    return {
        "id": page["id"],
        "kind": "frame",
        "title": _text(page, "title", 60) or page["id"],
        "route": route,
        "icon": page.get("icon") if page.get("icon") in icons.ICONS else "",
        "l10n": _l10n(page.get("l10n"), {"title": 60}),
        "fields": [],
    }


def clean_pages(raw, service: dict | None = None) -> list[dict]:
    """The pages a package describes: lists of entries with typed fields, plans, or - for a package with a service - frames (a page of that service
    shown inside the app). Only descriptions - the app draws and stores them."""
    from . import icons

    pages: list[dict] = []
    for page in (raw if isinstance(raw, list) else [])[:MAX_PAGES]:
        if not isinstance(page, dict) or not isinstance(page.get("id"), str) or not KEY.match(page["id"]):
            continue
        if page.get("kind") == "frame":
            pages.append(_frame_page(page, service))
            continue
        if page.get("kind") == "display":
            pages.append(_display_page(page))
            continue
        if page.get("kind") == "text":
            pages.append(_text_page(page))
            continue
        if page.get("kind") == "chart":
            pages.append(_chart_page(page))
            continue
        fields: list[dict] = []
        for f in (page.get("fields") if isinstance(page.get("fields"), list) else [])[:MAX_PAGE_FIELDS]:
            if (
                not isinstance(f, dict)
                or not isinstance(f.get("key"), str)
                or not KEY.match(f["key"])
                or any(x["key"] == f["key"] for x in fields)
            ):
                continue
            field = {
                "key": f["key"],
                "label": _text(f, "label", 60) or f["key"],
                "type": f.get("type") if f.get("type") in PAGE_FIELD_TYPES else "text",
                "help": _text(f, "help", 200),
                "group": _text(
                    f, "group", 40
                ),  # a short name: the fields that follow under the same one stand together in a sub-window of the forms
                "group_icon": f.get("group_icon")
                if f.get("group_icon") in icons.ICONS
                else "",  # (the first field of a group names its symbol)
                **({"unit": _text(f, "unit", 16)} if _text(f, "unit", 16) else {}),  # shown after the value in a ``table``
                "required": bool(f.get("required")),
                "once": bool(f.get("once")),  # written once, then fixed (e.g. an original value)
                "role": f.get("role") if f.get("role") in ("title", "subtitle") else "",
                "l10n": _l10n(f.get("l10n"), {"label": 60, "help": 200, "group": 40}),
            }
            if field["type"] == "select":
                opts = [
                    {
                        "value": _text(o, "value", 40),
                        "label": _text(o, "label", 60) or _text(o, "value", 40),
                        **(
                            {"l10n": _l10n(o.get("l10n"), {"label": 60})} if _l10n(o.get("l10n"), {"label": 60}) else {}
                        ),  # the label per language
                    }
                    for o in (f.get("options") if isinstance(f.get("options"), list) else [])[:MAX_OPTIONS]
                    if isinstance(o, dict) and _text(o, "value", 40)
                ]
                if opts:
                    field["options"] = opts
                else:
                    field["type"] = "text"
            if field["type"] == "hex" and isinstance(f.get("compare"), str) and KEY.match(f["compare"]):
                field["compare"] = f["compare"]  # shown byte by byte against that other hex field, differences marked
            fields.append(field)
        hexes = {x["key"] for x in fields if x["type"] == "hex"}
        for field in fields:
            if field.get("compare") not in hexes:
                field.pop("compare", None)
        if (
            page.get("kind") == "plan" and isinstance(page.get("reminder"), str) and KEY.match(page["reminder"])
        ):  # the page of a reminder with a plan
            pages.append(
                {
                    "id": page["id"],
                    "kind": "plan",
                    "reminder": page["reminder"],
                    "title": _text(page, "title", 60) or page["id"],
                    "item": "",
                    "empty": "",
                    "sortable": False,
                    "search": False,
                    "l10n": _l10n(page.get("l10n"), {"title": 60}),
                    "fields": [],
                }
            )
        elif (
            page.get("kind") in DRAWN_KINDS
        ):  # a page the app draws itself from the data of the car (emergency.py): the card and the checklists
            pages.append(
                {
                    "id": page["id"],
                    "kind": page["kind"],
                    "title": _text(page, "title", 60) or page["id"],
                    "item": "",
                    "empty": "",
                    "sortable": False,
                    "search": False,
                    "l10n": _l10n(page.get("l10n"), {"title": 60}),
                    "fields": [],
                }
            )
        elif fields:
            table = page.get("kind") == "table"  # the same entries as a list page, drawn as a read-only table (the plugin writes them)
            group_by = page.get("group_by") if table and page.get("group_by") in [f["key"] for f in fields] else ""
            pages.append(
                {
                    "id": page["id"],
                    **({"kind": "table", "group_by": group_by, **_table_extras(page, fields)} if table else {}),
                    "title": _text(page, "title", 60) or page["id"],
                    "item": _text(page, "item", 60),
                    "empty": _text(page, "empty", 160),
                    "sortable": bool(page.get("sortable")),
                    "order": _order(page.get("order"), fields),
                    "search": bool(page.get("search")),  # a search box above the list
                    "l10n": _l10n(page.get("l10n"), {"title": 60, "item": 60, "empty": 160}),
                    "fields": fields,
                }
            )
    hidden = {
        p["id"]
        for p in (raw if isinstance(raw, list) else [])[:MAX_PAGES]
        if isinstance(p, dict) and p.get("hidden") is True and isinstance(p.get("id"), str)
    }
    needs = {
        p["id"]: p["needs_plugin"]
        for p in (raw if isinstance(raw, list) else [])[:MAX_PAGES]
        if isinstance(p, dict) and isinstance(p.get("id"), str) and isinstance(p.get("needs_plugin"), str) and ID.match(p["needs_plugin"])
    }
    manage = {
        p["id"]: got
        for p in (raw if isinstance(raw, list) else [])[:MAX_PAGES]
        if isinstance(p, dict) and isinstance(p.get("id"), str) and (got := _manage_links(p.get("manage")))
    }
    for page in pages:  # ``"manage"``: the buttons at the top right of an app-drawn page (a frame page draws its own)
        if page["id"] in manage and page.get("kind") != "frame":
            page["manage"] = manage[page["id"]]
    for page in pages:  # ``"needs_plugin": "<id>"``: shown only while that plugin is installed, switched on and (with a service) approved
        if page["id"] in needs:
            page["needs_plugin"] = needs[page["id"]]
    for page in (
        pages
    ):  # ``"hidden": true``: a helper page (the source of rows for another page) - not in the tab bar, but a target of the interface
        if page["id"] in hidden:
            page["hidden"] = True
    return pages


APP_PATH = re.compile(r"[a-z0-9][a-z0-9_-]*(/[a-z0-9][a-z0-9_.-]*)*(\?[A-Za-z0-9_=&.-]*)?(#[A-Za-z0-9_-]*)?")
ICON_NAME = re.compile(r"[a-z0-9-]{1,40}")


def _web_url(value) -> str:
    """An address of the web for a button: http or https, a host, no log-in inside it, nothing that could break out of an attribute."""
    if (
        not isinstance(value, str)
        or len(value) > 300
        or not value.startswith(("https://", "http://"))
        or any(c in value for c in " \"'<>\\\n\r\t")
    ):
        return ""
    try:
        parts = urlsplit(value)
        _port = parts.port  # (raises for a port that is none)
    except ValueError:
        return ""
    return value if parts.hostname and not parts.username and not parts.password else ""


def _button_target(item: dict) -> dict | None:
    """What a button opens - exactly ONE of: ``plugin`` (with ``tab``): the settings of a plugin of the car; ``app``: a page of the app of this car
    (``trips``, ``pages/<id>/<page>``); ``url``: an address of the web."""
    given = [k for k in ("plugin", "app", "url") if k in item]
    if len(given) != 1:
        return None
    if given == ["plugin"]:
        if not isinstance(item["plugin"], str) or not ID.match(item["plugin"]):
            return None
        tab = item.get("tab") if isinstance(item.get("tab"), str) and KEY.match(item["tab"]) else ""
        return {"plugin": item["plugin"], "tab": tab}
    if given == ["app"]:
        path = item["app"].removeprefix("/") if isinstance(item["app"], str) else ""
        return {"app": path} if len(path) <= 120 and APP_PATH.fullmatch(path) else None
    url = _web_url(item["url"])
    return {"url": url} if url else None


def _manage_links(raw) -> list[dict]:
    """``"manage"`` of a page: the buttons at its top right, at most three - ``{"label", "l10n"?, "icon"?}`` with one target (``_button_target``)."""
    out: list[dict] = []
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict) or not (target := _button_target(item)) or not (label := _text(item, "label", 40)):
            continue
        words = _l10n(item.get("l10n"), {"label": 40})
        icon = item.get("icon") if isinstance(item.get("icon"), str) and ICON_NAME.fullmatch(item["icon"]) else ""
        out.append({**target, "label": label, **({"icon": icon} if icon else {}), **({"l10n": words} if words else {})})
        if len(out) == 3:
            break
    return out


MAX_DISPLAY_ITEMS = 24  # per group (a page without groups: per page)
MAX_DISPLAY_GROUPS = 12
DISPLAY_SHAPES = ("ring", "bar", "number")


def _display_source(item: dict, signal_key: str, data_key: str) -> dict:
    """``{"signal": name}`` or ``{"data": channel}`` from the two keys of an item (a raw signal of the plugin, or a number channel of the Plugin API)."""
    signal, data = item.get(signal_key), item.get(data_key)
    if isinstance(signal, str) and SIGNAL_NAME.fullmatch(signal):
        return {signal_key: signal}
    if isinstance(data, str) and data in connectors.READABLE:
        return {data_key: data}
    return {}


def _num(value, low: float, high: float):
    return value if isinstance(value, int | float) and not isinstance(value, bool) and low < value <= high else None


def _display_items(raw, seen: list[dict] | None = None, static: bool = False) -> list[dict]:
    """The items of a ``display`` page (from the package, or from the service of a plugin at run time) cleaned the same way; at most MAX_DISPLAY_ITEMS per
    group. ``static``: items that bring their value with them (``value`` and ``time``, from a service or the rows of a page) need no signal."""
    from . import icons

    items: list[dict] = list(seen or [])
    for item in (raw if isinstance(raw, list) else [])[: MAX_DISPLAY_ITEMS * MAX_DISPLAY_GROUPS]:
        group = item.get("group") if isinstance(item, dict) and isinstance(item.get("group"), str) and KEY.match(item["group"]) else ""
        if (
            sum(1 for x in items if x.get("group", "") == group) >= MAX_DISPLAY_ITEMS
            or len(items) >= MAX_DISPLAY_ITEMS * MAX_DISPLAY_GROUPS
        ):
            continue
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("id"), str)
            or not KEY.match(item["id"])
            or any(x["id"] == item["id"] for x in items)
        ):
            continue
        source = _display_source(item, "signal", "data")
        if not source and static and isinstance(item.get("value"), str | int | float) and not isinstance(item.get("value"), bool):
            source = {"value": str(item["value"])[:40]}
            if isinstance(item.get("time"), str) and len(item["time"]) <= 40:
                source["time"] = item["time"]
        if not source:
            continue
        shape = item.get("shape") if item.get("shape") in DISPLAY_SHAPES else "number"
        out = {
            "id": item["id"],
            "label": _text(item, "label", 40) or item["id"],
            "shape": shape,
            "icon": item.get("icon") if item.get("icon") in icons.ICONS else "gauge",
            **source,
            **({"group": group} if group else {}),
        }
        if (
            item.get("animate") == "sweep" and shape != "number"
        ):  # a ring / bar that drives 0 -> 100 % -> its value when the page opens (the app does it, no code of the package)
            out["animate"] = "sweep"
        if _text(item, "unit", 16):
            out["unit"] = _text(item, "unit", 16)
        if isinstance(item.get("decimals"), int) and not isinstance(item.get("decimals"), bool) and 0 <= item["decimals"] <= 3:
            out["decimals"] = item["decimals"]
        if shape != "number":
            limit = _display_source(item, "max_signal", "max_data")
            if limit:
                out.update(limit)
            mx = _num(item.get("max"), 0, 1_000_000)
            if mx is not None:
                out["max"] = mx
            if "max" not in out and not limit:
                out["max"] = 100  # a percentage by default
            mn = item.get("min")
            if isinstance(mn, int | float) and not isinstance(mn, bool) and -1_000_000 <= mn < 1_000_000:
                out["min"] = mn  # the empty end of the ring or bar (default 0)
            warn = _num(item.get("warn"), 0, 1)
            if warn is not None and warn < 1:
                out["warn"] = warn  # from this share of the range on the value is drawn as "soon"
            danger = _num(item.get("danger"), 0, 1)
            if danger is not None and danger < 1:
                out["danger"] = danger  # from this share on it is drawn as "overdue" (red); without it red comes when the ring is full
        if item.get("unverified") is True:
            out["unverified"] = True
        link = item.get("link")
        if isinstance(link, dict) and link.get("app") in APP_LINKS:
            out["link"] = {"app": link["app"]}  # a tap opens that page of the app itself
        elif isinstance(link, dict) and isinstance(link.get("page"), str) and KEY.match(link["page"]):
            out["link"] = {
                "page": link["page"],
                **(
                    {"key": link["key"]}
                    if isinstance(link.get("key"), str) and SIGNAL.match(link["key"]) and len(link["key"]) <= 40
                    else {}
                ),
            }  # a tap opens that page of the package (a frame page), at the value ``key``
        hist = item.get("history")
        if hist is True or (isinstance(hist, str) and SIGNAL.match(hist)):
            out["history"] = (
                hist if isinstance(hist, str) else True
            )  # draws a line of the last drives: the key of the series, or the signal name
        if _l10n(item.get("l10n"), {"label": 40, "unit": 16}):
            out["l10n"] = _l10n(item.get("l10n"), {"label": 40, "unit": 16})
        items.append(out)
    return items


def _route(value) -> str:
    """A path of the own service of a plugin the app asks (GET, never anything else): ``/name/file.json``."""
    if isinstance(value, str) and re.fullmatch(r"/[A-Za-z0-9_./-]{1,100}", value) and ".." not in value:
        return value
    return ""


def _text_blocks(raw) -> list[dict]:
    """The blocks of a ``text`` page: ``{"h": heading}``, ``{"p": paragraph}``, ``{"list": [lines]}`` - plain text, never HTML - ``{"button": "<id of a button of
    the package>"}``, ``{"link": {"url": "https://...", "label"}}``, ``{"note": text, "level": "info|warn|error"}`` (a framed hint) and
    ``{"title": ..., "more": text}`` (help that folds open)."""
    blocks: list[dict] = []
    used = 0
    for b in (raw if isinstance(raw, list) else [])[:MAX_TEXT_BLOCKS]:
        if not isinstance(b, dict):
            continue
        for kind, limit in (("h", 120), ("p", 4000)):
            if isinstance(b.get(kind), str) and b[kind].strip():
                one = {kind: b[kind].strip()[:limit]}
                break
        else:
            if isinstance(b.get("note"), str) and b["note"].strip():  # a framed hint (``level``: info, warn or error)
                one = {"note": b["note"].strip()[:1000], "level": b.get("level") if b.get("level") in ("info", "warn", "error") else "info"}
            elif (
                isinstance(b.get("more"), str) and b["more"].strip() and _text(b, "title", 120)
            ):  # help that folds open: a title and the text under it
                one = {"more": b["more"].strip()[:4000], "title": _text(b, "title", 120)}
            else:
                one = None
        if one is None:  # not a heading, a paragraph, a hint or help: a button, a link or a list
            if isinstance(b.get("button"), str) and BUTTON_ID.fullmatch(
                b["button"]
            ):  # a button of the package (``buttons``), drawn like the one on its tile
                blocks.append({"button": b["button"], "l10n": {}})
                continue
            link = b.get("link")
            if isinstance(link, dict):  # a web address to open: https only, with the words that name it
                url, label = link.get("url"), _text(link, "label", 80)
                if isinstance(url, str) and url.startswith("https://") and len(url) <= 300 and " " not in url and label:
                    blocks.append(
                        {
                            "link": {"url": url, "label": label},
                            "l10n": {
                                lang: {"link": {"label": _text(t.get("link") or {}, "label", 80)}}
                                for lang, t in list((b.get("l10n") if isinstance(b.get("l10n"), dict) else {}).items())[:12]
                                if isinstance(lang, str)
                                and LANG.match(lang)
                                and isinstance(t, dict)
                                and _text(t.get("link") or {}, "label", 80)
                            },
                        }
                    )
                continue
            lines = (
                [x.strip()[:400] for x in b.get("list", []) if isinstance(x, str) and x.strip()][:60]
                if isinstance(b.get("list"), list)
                else []
            )
            if not lines:
                continue
            one = {"list": lines}
        tr: dict[str, dict] = {}
        for lang, texts in list((b.get("l10n") if isinstance(b.get("l10n"), dict) else {}).items())[:12]:
            if isinstance(lang, str) and LANG.match(lang) and isinstance(texts, dict):
                if isinstance(texts.get("h"), str) and "h" in one:
                    tr[lang] = {"h": texts["h"].strip()[:120]}
                elif isinstance(texts.get("p"), str) and "p" in one:
                    tr[lang] = {"p": texts["p"].strip()[:4000]}
                elif isinstance(texts.get("note"), str) and "note" in one:
                    tr[lang] = {"note": texts["note"].strip()[:1000]}
                elif isinstance(texts.get("more"), str) and "more" in one:
                    tr[lang] = {
                        "more": texts["more"].strip()[:4000],
                        **({"title": _text(texts, "title", 120)} if _text(texts, "title", 120) else {}),
                    }
                elif isinstance(texts.get("list"), list) and "list" in one:
                    tr[lang] = {"list": [x.strip()[:400] for x in texts["list"] if isinstance(x, str) and x.strip()][:60]}
        one["l10n"] = tr
        used += len(json.dumps(one, ensure_ascii=False).encode())
        if used > MAX_TEXT_BYTES:
            break
        blocks.append(one)
    return blocks


def _chart_page(page: dict) -> dict:
    """A page of the kind ``chart`` (docs/integrations.md): the big view of values over time - zoom, pan, a cross-hair with value, date and time, a jump to a drive.
    ``series`` names what can be shown (``key`` = the name of the series the plugin sends to ``POST /api/v1/vehicles/{id}/series``, or of ``history_route``)."""
    from . import icons

    series = []
    for one in (page.get("series") if isinstance(page.get("series"), list) else [])[:MAX_DISPLAY_ITEMS]:
        if (
            isinstance(one, dict)
            and isinstance(one.get("key"), str)
            and SIGNAL.match(one["key"])
            and not any(x["key"] == one["key"] for x in series)
        ):
            series.append(
                {
                    "key": one["key"],
                    "label": _text(one, "label", 40) or one["key"],
                    "unit": _text(one, "unit", 16),
                    "l10n": _l10n(one.get("l10n"), {"label": 40, "unit": 16}),
                }
            )
    out = {
        "id": page["id"],
        "kind": "chart",
        "title": _text(page, "title", 60) or page["id"],
        "icon": page.get("icon") if page.get("icon") in icons.ICONS else "",
        "item": "",
        "empty": _text(page, "empty", 160),
        "sortable": False,
        "search": False,
        "l10n": _l10n(page.get("l10n"), {"title": 60, "empty": 160}),
        "fields": [],
        "series": series,
    }
    if _route(page.get("history_route")):
        out["history_route"] = _route(page["history_route"])
    return out


def _table_extras(page: dict, fields: list[dict]) -> dict:
    """What a ``table`` page may add (docs/integrations.md): ``sort`` (the heads of the columns sort), ``filter`` (a search box), ``icon_field`` (a field whose value
    is the name of an app icon: drawn in front of the row), ``row_buttons`` (ids of buttons of the package - or ``<package id>:<button id>`` of ANOTHER package of the same car, e.g. the plugin that belongs to an integration - at most 3: on every row, with the row's ``row_key``
    value sent along) and ``row_key`` (the field that names a row to the plugin; the id of the entry when not given)."""
    keys = {f["key"] for f in fields}
    out: dict = {}
    if page.get("sort") is True:
        out["sort"] = True
    if page.get("filter") is True:
        out["filter"] = True
    if page.get("icon_field") in keys:
        out["icon_field"] = page["icon_field"]
    if page.get("row_key") in keys:
        out["row_key"] = page["row_key"]
    for key in (
        "group_note",
        "row_page",
        "series_field",
    ):  # helper fields: they are no columns (the group's note, the page a row opens, the values of a curve)
        if page.get(key) in keys:
            out[key] = page[key]
    sw = page.get("row_switch")
    if isinstance(
        sw, dict
    ):  # a switch on every row that turns a setting of a package on or off (``field``: its state in the row, ``setting_field``: the key of the setting)
        state, setting = sw.get("field"), sw.get("setting_field") or sw.get("setting")
        package = sw.get("package")
        if state in keys and setting in keys:
            out["row_switch"] = {
                "field": state,
                "setting_field": setting,
                **({"package": package} if isinstance(package, str) and ID.match(package) else {}),
                **({"confirm_off": True} if sw.get("confirm_off") is True else {}),
                **({"confirm": sw["confirm"].strip()[:160]} if isinstance(sw.get("confirm"), str) and sw["confirm"].strip() else {}),
            }
    order = [
        x.strip()[:60]
        for x in (page.get("group_order") if isinstance(page.get("group_order"), list) else [])
        if isinstance(x, str) and x.strip()
    ]
    if order:  # the groups in this order; the others after them, alphabetically
        out["group_order"] = list(dict.fromkeys(order))[:24]
    buttons = [
        b
        for b in (page.get("row_buttons") if isinstance(page.get("row_buttons"), list) else [])
        if isinstance(b, str) and ROW_BUTTON.fullmatch(b)
    ]
    if buttons:
        out["row_buttons"] = list(dict.fromkeys(buttons))[:3]
    return out


def _text_page(page: dict) -> dict:
    """A page of the kind ``text`` (docs/integrations.md): headings, paragraphs and lists of plain text with translations - for a manual or an explanation.
    Read only; the app draws it, nothing of it is ever HTML."""
    from . import icons

    return {
        "id": page["id"],
        "kind": "text",
        "title": _text(page, "title", 60) or page["id"],
        "icon": page.get("icon") if page.get("icon") in icons.ICONS else "",
        "item": "",
        "empty": "",
        "sortable": False,
        "search": False,
        "l10n": _l10n(page.get("l10n"), {"title": 60}),
        "fields": [],
        "blocks": _text_blocks(page.get("blocks")),
    }


def _display_groups(raw) -> list[dict]:
    """The inner tabs of a ``display`` page: ``[{"id", "title", "l10n"}]`` in their order; items name their group by ``group``."""
    groups: list[dict] = []
    for g in (raw if isinstance(raw, list) else [])[:MAX_DISPLAY_GROUPS]:
        if isinstance(g, dict) and isinstance(g.get("id"), str) and KEY.match(g["id"]) and not any(x["id"] == g["id"] for x in groups):
            groups.append({"id": g["id"], "title": _text(g, "title", 40) or g["id"], "l10n": _l10n(g.get("l10n"), {"title": 40})})
    return groups


def _display_page(page: dict) -> dict:
    """A page of the kind ``display`` (docs/integrations.md): named values drawn as a ring, a bar or a number, with their unit, age and an "unverified" mark.
    Only a description; the values come from what the plugins of the car already deliver (``signal`` / ``data``, like the value tiles), a ring or bar fills
    as (value - ``min``) / (``max`` - ``min``) (``max``: a fixed number, or the value of ``max_signal`` / ``max_data``) limited to 0..1.
    Optional page keys: ``icon``, ``columns`` (1, 2 or 3 tiles side by side), ``live`` (``{"signal"}``: while it is true the page says Live), ``history_route`` (the series of the drives the plugin
    recorded, from a service of the car; how many is the plugin's own setting), ``items_route`` (more items from a service of the car, at run time)."""
    from . import icons

    groups = _display_groups(page.get("groups"))
    out = {
        "id": page["id"],
        "kind": "display",
        "title": _text(page, "title", 60) or page["id"],
        "icon": page.get("icon") if page.get("icon") in icons.ICONS else "",
        "item": "",
        "empty": _text(page, "empty", 160),
        "sortable": False,
        "search": False,
        "l10n": _l10n(page.get("l10n"), {"title": 60, "empty": 160}),
        "fields": [],
        "items": _display_items(page.get("items")),
    }
    if groups:
        out["groups"] = groups
    if isinstance(page.get("rows_page"), str) and KEY.match(page["rows_page"]):
        out["rows_page"] = page["rows_page"]  # the items come from the rows of that list page of the package (written by the plugin)
    if isinstance(page.get("color_field"), str) and KEY.match(page["color_field"]):
        out["color_field"] = page[
            "color_field"
        ]  # the field of a row that says ok / warn / danger / info: the app colours the tile (the service calculates nothing)
    if page.get("columns") in (1, 2, 3) and not isinstance(page.get("columns"), bool):
        out["columns"] = page["columns"]  # how many tiles stand side by side (default: as many as fit)
    live = page.get("live")
    if isinstance(live, dict) and isinstance(live.get("data"), str) and live["data"] in connectors.READABLE:
        out["live"] = {"data": live["data"]}  # an official channel first (``ignition``)
    elif isinstance(live, dict) and isinstance(live.get("signal"), str) and SIGNAL.match(live["signal"]):
        out["live"] = {"signal": live["signal"]}
    for key in ("history_route", "items_route"):
        if _route(page.get(key)):
            out[key] = _route(page[key])
    return out


def _order(raw, fields: list[dict]) -> dict | None:
    """``{"by": <key of a field>, "dir": "asc" | "desc"}``: the entries of a page are listed sorted by that field (a date sorts right as written)."""
    if isinstance(raw, dict) and isinstance(raw.get("by"), str) and any(f["key"] == raw["by"] and f["type"] != "secret" for f in fields):
        return {"by": raw["by"], "dir": "asc" if raw.get("dir") == "asc" else "desc"}
    return None


MAX_REGIONS = 16
MAX_REGION_NUMBERS = 12
MAX_REGION_LISTS = 8
MAX_LIST_STEPS = 24
REGION_NUMBER = re.compile(r"[+\d][\d\s()./-]{1,28}")


def _words(raw, limit: int, many: bool = False) -> dict[str, str]:
    """A text in several languages, ``{"en": "...", "de": "..."}`` (only short texts, at most 12 languages). English is the fallback of the app."""
    out: dict[str, str] = {}
    for lang, text in list((raw if isinstance(raw, dict) else {}).items())[:12]:
        if isinstance(lang, str) and LANG.match(lang) and isinstance(text, str):
            one = text.strip()[:limit] if many else " ".join(text.split())[:limit]
            if one:
                out[lang] = one
    return out


def clean_emergency(raw) -> dict:
    """``"emergency": {"regions": [...]}`` - the data of the emergency card and its checklists (docs/emergency.md): one pack per region with the numbers to call
    and the lists of steps, every text in as many languages as the author wrote. A pack builds on another one (``extends``). Only data: the app draws it."""
    regions: list[dict] = []
    for item in (raw.get("regions") if isinstance(raw, dict) and isinstance(raw.get("regions"), list) else [])[:MAX_REGIONS]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("id"), str)
            or not KEY.match(item["id"])
            or any(r["id"] == item["id"] for r in regions)
        ):
            continue
        numbers = []
        for n in (item.get("numbers") if isinstance(item.get("numbers"), list) else [])[:MAX_REGION_NUMBERS]:
            if isinstance(n, dict) and isinstance(n.get("id"), str) and KEY.match(n["id"]) and isinstance(n.get("number"), str):
                number = n["number"].strip()
                if REGION_NUMBER.fullmatch(number) and not any(x["id"] == n["id"] for x in numbers):
                    numbers.append({"id": n["id"], "number": number, "label": _words(n.get("label"), 200)})
        lists: dict[str, dict] = {}
        for key, one in list((item.get("lists") if isinstance(item.get("lists"), dict) else {}).items())[:MAX_REGION_LISTS]:
            if not (isinstance(key, str) and KEY.match(key) and isinstance(one, dict)):
                continue
            steps = [
                w
                for w in (_words(st, 400) for st in (one.get("steps") if isinstance(one.get("steps"), list) else [])[:MAX_LIST_STEPS])
                if w
            ]
            if steps:
                lists[key] = {
                    "title": _words(one.get("title"), 60),
                    "steps": steps,
                    **({"only": "electric"} if one.get("only") == "electric" else {}),
                }
        regions.append(
            {
                "id": item["id"],
                **({"extends": item["extends"]} if isinstance(item.get("extends"), str) and KEY.match(item["extends"]) else {}),
                "name": _words(item.get("name"), 80),
                "note": _words(item.get("note"), 300),
                "numbers": numbers,
                "lists": lists,
            }
        )
    return {"regions": regions} if regions else {}


IMPORTER = re.compile(r"^[a-z][a-z0-9_-]{0,20}$")
MAX_IMPORTERS = 6


def clean_importers(raw) -> list[str]:
    """``"import": ["logs"]`` on an integration with pages: the readers of files the app offers for it behind an *Import* button (``codingimport.py``). Only
    the ids are kept; an id the app does not know is simply not offered (an older or newer app version)."""
    if not isinstance(raw, list):
        return []
    out: list[str] = []
    for item in raw:
        if isinstance(item, str) and IMPORTER.match(item) and item not in out:
            out.append(item)
    return out[:MAX_IMPORTERS]


MAX_INTERFACES = 40
DIRECTIONS = ("sends", "reads", "offers")  # to the app | from the app | an address or page the plugin itself offers


def clean_interfaces(raw) -> list[dict]:
    """What a plugin says about the interfaces it uses or offers (shown on its page *Interfaces*): ``direction`` (sends / reads / offers), a short
    ``name``, the ``path`` (an address of the Plugin API, of its service or of a page), the ``fields`` it touches and a ``note`` (both may come in other
    languages: ``l10n``)."""
    out: list[dict] = []
    for item in (raw if isinstance(raw, list) else [])[:MAX_INTERFACES]:
        if not isinstance(item, dict) or item.get("direction") not in DIRECTIONS or not _text(item, "name", 80):
            continue
        entry = {
            "direction": item["direction"],
            "name": _text(item, "name", 80),
            "path": _text(item, "path", 200),
            "note": _text(item, "note", 300),
        }
        if texts := _l10n(
            item.get("l10n"), {"name": 80, "note": 300}
        ):  # the same two texts in other languages (the page shows the one of the app)
            entry["l10n"] = texts
        fields = item.get("fields")
        if isinstance(fields, list):
            entry["fields"] = [_text({"f": x}, "f", 60) for x in fields[:40] if isinstance(x, str) and _text({"f": x}, "f", 60)]
        out.append(entry)
    return out


MAX_TILES = 8
SIGNAL_NAME = re.compile(r"[a-z][a-z0-9_.]{0,63}")


def clean_tiles(raw) -> list[dict]:
    """Value tiles a plugin or integration puts on Home while it runs: ``[{"id", "label", "icon", "signal" | "data", "unit", "decimals"}]``. The
    value comes from a raw signal the plugin delivered (``signal``) or from a standard value (``data``, a number field of the Plugin API)."""
    from . import icons

    out: list[dict] = []
    for item in (raw if isinstance(raw, list) else [])[:MAX_TILES]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("id"), str)
            or not KEY.match(item["id"])
            or any(t["id"] == item["id"] for t in out)
        ):
            continue
        signal, data = item.get("signal"), item.get("data")
        if isinstance(signal, str) and SIGNAL_NAME.fullmatch(signal):
            source = {"signal": signal}
        elif isinstance(data, str) and data in connectors.READABLE:
            source = {"data": data}
        else:
            continue
        tile = {
            "id": item["id"],
            "label": _text(item, "label", 40) or item["id"],
            "icon": item.get("icon") if item.get("icon") in icons.ICONS else "gauge",
            **source,
        }
        if _text(item, "unit", 16):
            tile["unit"] = _text(item, "unit", 16)
        if isinstance(item.get("decimals"), int) and 0 <= item["decimals"] <= 3:
            tile["decimals"] = item["decimals"]
        if _l10n(item.get("l10n"), {"label": 40, "unit": 16}):
            tile["l10n"] = _l10n(item.get("l10n"), {"label": 40, "unit": 16})
        out.append(tile)
    return out


EDITABLE_CHOICES = 4  # how many different things (additives) the person may define for an editable plan
EDITABLE_STEPS = 24  # the longest an editable plan may be (refuels, then it starts again)
EDITABLE_RANGE = (50, 2000)  # the range (km) at which the reminder shows: what a manifest may offer as the start


def _clamp_int(raw, low: int, high: int, default: int) -> int:
    if isinstance(raw, bool) or not isinstance(raw, int | float):
        return default
    return max(low, min(high, int(raw)))


def _clean_editable_plan(raw: dict) -> dict:
    """``"plan": {"editable": true, ...}`` - a plan the PERSON makes on the page of the plan (docs/integrations.md): ``choices`` things to choose from
    (additives with a name and an amount, at most 4), ``steps`` the most refuels one round may have, ``default`` the plan it starts with (``0`` = nothing
    is added, ``1``... = that choice), ``range`` the range (km) under which the reminder shows, ``label`` / ``l10n`` the words for a plain refuel."""
    choices = _clamp_int(raw.get("choices"), 1, EDITABLE_CHOICES, EDITABLE_CHOICES)
    steps = _clamp_int(raw.get("steps"), 2, EDITABLE_STEPS, 12)
    default = [x for x in (raw.get("default") if isinstance(raw.get("default"), list) else []) if isinstance(x, int) and 0 <= x <= choices][
        :steps
    ]
    if len(default) < 2:
        default = [0, 1, 0, min(2, choices)] if choices > 1 else [0, 1]
    return {
        "choices": choices,
        "steps": steps,
        "default": default,
        "range": _clamp_int(raw.get("range"), EDITABLE_RANGE[0], EDITABLE_RANGE[1], 200),
        "label": _text(raw, "label", 40) or "Clean",
        "l10n": _l10n(raw.get("l10n"), {"label": 40}),
    }


def clean_reminders(raw) -> list[dict]:
    """Reminder rules of an integration: due after a number of kilometres or of refuels (the numbers come from the integration's settings)."""
    from . import icons

    out: list[dict] = []
    for r in (raw if isinstance(raw, list) else [])[:4]:
        if not isinstance(r, dict) or not isinstance(r.get("id"), str) or not KEY.match(r["id"]) or any(x["id"] == r["id"] for x in out):
            continue
        rule = {
            "id": r["id"],
            "title": _text(r, "title", 60) or r["id"],
            "text_due": _text(r, "text_due", 200),
            "icon": r.get("icon") if r.get("icon") in icons.ICONS else "bell-outline",
            "mode_setting": r["mode_setting"] if isinstance(r.get("mode_setting"), str) and KEY.match(r["mode_setting"]) else "",
            "km_setting": r["km_setting"] if isinstance(r.get("km_setting"), str) and KEY.match(r["km_setting"]) else "",
            "refuels_setting": r["refuels_setting"]
            if isinstance(r.get("refuels_setting"), str) and KEY.match(r["refuels_setting"])
            else "",
            "l10n": _l10n(r.get("l10n"), {"title": 60, "text_due": 200}),
            "range_setting": r["range_setting"] if isinstance(r.get("range_setting"), str) and KEY.match(r["range_setting"]) else "",
            "active_setting": r["active_setting"] if isinstance(r.get("active_setting"), str) and KEY.match(r["active_setting"]) else "",
            "plan": [],
        }
        if isinstance(r.get("plan"), dict) and r["plan"].get("editable") is True:  # the person makes the plan on its page
            rule["editable"] = _clean_editable_plan(r["plan"])
        for st in (r.get("plan") if isinstance(r.get("plan"), list) else [])[
            :8
        ]:  # a rotation: what happens at each refuel, round and round
            if isinstance(st, dict):
                rule["plan"].append(
                    {
                        "label": _text(st, "label", 60),
                        "setting": st["setting"] if isinstance(st.get("setting"), str) and KEY.match(st["setting"]) else "",
                        "amount_setting": st["amount_setting"]
                        if isinstance(st.get("amount_setting"), str) and KEY.match(st["amount_setting"])
                        else "",
                        "l10n": _l10n(st.get("l10n"), {"label": 60}),
                    }
                )
        rule["plan"] = [st for st in rule["plan"] if st["label"] or st["setting"]]
        if rule["km_setting"] or rule["refuels_setting"] or len(rule["plan"]) >= 2 or rule.get("editable"):
            out.append(rule)
    return out


FILE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,39}$")
PLACEHOLDER = re.compile(r"\{([a-z][a-z0-9_]{0,31})\}")
MAX_TEMPLATE = 2000


def clean_connection_file(raw) -> dict | None:
    """``{"name": "x.cfg", "template": "server={server}\\ntoken={token}\\n"}`` - a text file the plugin needs next to itself.

    Only text with ``{placeholders}`` is stored; nothing is executed. See docs/plugins.md."""
    if not isinstance(raw, dict) or not isinstance(raw.get("name"), str) or not FILE_NAME.match(raw["name"]):
        return None
    template = raw.get("template")
    if not isinstance(template, str) or not template.strip() or len(template) > MAX_TEMPLATE:
        return None
    return {"name": raw["name"], "template": template.replace("\r", "")}


def connection_file_text(manifest: dict, values: dict, *, token: str, vehicle: int, url: str, vin: str = "") -> str:
    """Fill the template of ``connection_file``: ``{token}``, ``{vehicle}`` (the id used in ``/api/v1/vehicles/<id>``), ``{url}`` (the external
    address, when one is set) and every setting of the plugin by its key. A line with an empty value is left out, so an unset optional
    setting never writes ``key=`` into the file. Values lose line breaks (one value can never add a line)."""
    known = {k: re.sub(r"^(-?\d+)\.0$", r"\1", str(v)) for k, v in values.items()}  # a number field stores 60.0: the file gets 60
    known.update({"token": token, "vehicle": str(vehicle), "url": url})
    if vin:
        known["vin"] = vin  # the VIN typed into the vehicle data wins over a setting of the same name
    out = []
    for line in manifest["connection_file"]["template"].split("\n"):
        names = PLACEHOLDER.findall(line)
        if names and any(not known.get(n, "").strip() for n in names):
            continue
        out.append(PLACEHOLDER.sub(lambda m: re.sub(r"[\r\n]+", " ", known.get(m.group(1), "")).strip(), line))
    return "\n".join(out).strip("\n") + "\n"


SETUP_REQUIRES = ("external_https", "vehicle_vin")
STEP_ID = re.compile(r"[a-z][a-z0-9_]{0,23}")


def _long(value, limit: int) -> str:
    """A text with its line breaks (a paragraph of instructions), cut to ``limit``."""
    if not isinstance(value, str):
        return ""
    return re.sub(r"\n{3,}", "\n\n", value.replace("\r", "")).strip()[:limit]


FLOW_TYPES = ("text", "requirements", "form", "check", "token", "files", "page", "download", "oauth")
MAX_FLOW = 12
INPUT_TYPES = ("text", "password", "number", "email", "url")  # what a ``check`` step may ask for once (``inputs``)
MAX_INPUTS = 6


OAUTH_SCOPE = re.compile(r"[\x21\x23-\x5b\x5d-\x7e]{1,100}")  # what RFC 6749 allows in one scope word
OAUTH_RESERVED = {"response_type", "client_id", "redirect_uri", "state", "scope", "code_challenge", "code_challenge_method"}
OAUTH_REDIRECTS = ("paste", "app")
OAUTH_LOCAL = re.compile(r"https?://(localhost|127\.0\.0\.1)(:\d{1,5})?(/[^\s\"'<>\\]*)?")


def _oauth_url(value) -> str | None:
    """An address of a provider: https, a host NAME (not an IP number, not ``localhost``), no log-in inside it, at most 300 characters."""
    if not isinstance(value, str) or len(value) > 300 or not value.startswith("https://") or any(c in value for c in " \"'<>\\\n\r\t"):
        return None
    parts = urlsplit(value)
    host = parts.hostname or ""
    if parts.username or parts.password or parts.fragment or not re.fullmatch(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+", host):
        return None
    return None if re.fullmatch(r"[0-9.]+", host) else value


def clean_oauth(raw, types: dict[str, str]) -> tuple[dict | None, str]:
    """The ``oauth`` of a step of type ``oauth`` (docs/plugins.md, "Logging in with an account"): ``(cleaned, "")`` or ``(None, why)`` - the reason is for the
    checker of the package. ``types`` = the settings of the package and their types: the client id / secret may come from a setting the person fills in.
    ``grant`` is ``code`` (the default: the person logs in at ``authorize_url`` and the browser comes back) or ``device`` (the person types a short code at
    the provider on another screen - ``device_url``; for a provider that has no address to come back to)."""
    if not isinstance(raw, dict):
        return None, "'oauth' must be an object"
    grant = "device" if raw.get("grant") == "device" else "code"
    out: dict = {"grant": grant}
    for key in ("device_url", "token_url") if grant == "device" else ("authorize_url", "token_url"):
        if not (url := _oauth_url(raw.get(key))):
            return None, f"'{key}' must be an https address with a host name (no IP number, no log-in inside, at most 300 characters)"
        out[key] = url
    client, setting = raw.get("client_id"), raw.get("client_id_setting")
    if isinstance(client, str) and re.fullmatch(r"[\x21-\x7e]{1,200}", client):
        out["client_id"] = client
    elif isinstance(setting, str) and types.get(setting) in ("text", "password"):
        out["client_id_setting"] = setting
    else:
        return None, "give 'client_id' or the key of a text setting in 'client_id_setting'"
    if (secret := raw.get("client_secret_setting")) is not None:
        if not (isinstance(secret, str) and types.get(secret) == "password"):
            return None, "'client_secret_setting' must be the key of a password setting"
        out["client_secret_setting"] = secret
    scopes = raw.get("scopes")
    out["scopes"] = [w for w in scopes[:20] if isinstance(w, str) and OAUTH_SCOPE.fullmatch(w)] if isinstance(scopes, list) else []
    out["pkce"] = raw.get("pkce") is not False  # on unless the package says no (a device login has none)
    out["client_auth"] = "basic" if raw.get("client_auth") == "basic" else "post"
    if grant == "code":
        out["redirect"] = raw.get("redirect") if raw.get("redirect") in OAUTH_REDIRECTS else "paste"
        if out["redirect"] == "paste":
            uri = raw.get("redirect_uri")
            if not (isinstance(uri, str) and (_oauth_url(uri) or OAUTH_LOCAL.fullmatch(uri))) or len(uri) > 300:
                return None, "'redirect_uri' (the address the provider sends the person to) must be an https address or one on localhost"
            out["redirect_uri"] = uri
    extra = raw.get("extra") if isinstance(raw.get("extra"), dict) else {}
    out["extra"] = {
        k: v
        for k, v in list(extra.items())[:5]
        if isinstance(k, str) and re.fullmatch(r"[a-z_]{1,30}", k) and k not in OAUTH_RESERVED and isinstance(v, str) and 0 < len(v) <= 200
    }
    return out, ""


CONNECTOR_EVERY = (60, 86400, 300)  # seconds between two runs: least, most, default
MAX_CONNECTOR_REQUESTS, MAX_CONNECTOR_MAPS = 5, 300
CONNECTOR_PLACEHOLDER = re.compile(r"\{(vin|setting\.[a-z][a-z0-9_]{0,30})\}")
CONNECTOR_PATH = re.compile(r"(?:[A-Za-z0-9_-]{1,40}|\[\d{1,3}\])(?:\.[A-Za-z0-9_-]{1,40}|\[\d{1,3}\]){0,11}")
CONNECTOR_HEADER = re.compile(r"[A-Za-z][A-Za-z0-9-]{0,40}")
CONNECTOR_BLOCKED = {  # headers the app sets itself or that could smuggle something
    "host", "content-length", "content-type", "transfer-encoding", "connection", "cookie", "authorization", "proxy-authorization", "upgrade", "te",
    "trailer", "origin", "referer", "x-forwarded-for", "x-forwarded-host", "x-real-ip", "user-agent",
}  # fmt: skip
# a whole object or a list has no single value to map (its parts, where it has them, do)
CONNECTOR_UNMAPPABLE = ("doors", "windows", "lights", "tyre_pressure_bar", "warnings")
CONNECTOR_FIELDS = connectors.CLAIMABLE - set(CONNECTOR_UNMAPPABLE)  # every channel of one value, and ``position`` (``lat`` and ``lon``)


def _connector_template(text, types: dict[str, str], where: str) -> str | None:
    """A text with ``{vin}`` / ``{setting.key}`` places: every place must name something that exists. ``where`` = ``url`` (the host stays literal, no password
    goes into an address) or ``header``."""
    if not isinstance(text, str) or len(text) > 300 or any(c in text for c in "\r\n\t"):
        return None
    for name in re.findall(r"\{([^{}]*)\}", text):
        found = CONNECTOR_PLACEHOLDER.fullmatch("{" + name + "}")
        if not found:
            return None
        if name.startswith("setting."):
            kind = types.get(name[8:])
            if kind is None or (where == "url" and kind == "password"):
                return None
    if re.sub(r"\{[^{}]*\}", "", text).count("{") or re.sub(r"\{[^{}]*\}", "", text).count("}"):
        return None
    return text


def clean_connector(raw, types: dict[str, str]) -> tuple[dict | None, str]:
    """The ``connector`` of a plugin without a service (docs/plugins.md, "Connectors without code"): ``(cleaned, "")`` or ``(None, why)``. The APP runs it -
    every ``every`` seconds it fetches the ``requests`` (GET, https, a public host named in the address, JSON back) and hands the ``map`` of what it found to the
    same intake as the Plugin API. Nothing is executed from the package: it is a description of addresses and paths."""
    if not isinstance(raw, dict):
        return None, "'connector' must be an object"
    every = raw.get("every")
    out: dict = {
        "every": min(CONNECTOR_EVERY[1], max(CONNECTOR_EVERY[0], int(every)))
        if isinstance(every, int | float) and not isinstance(every, bool)
        else CONNECTOR_EVERY[2]
    }
    requests: list[dict] = []
    for item in (raw.get("requests") if isinstance(raw.get("requests"), list) else [])[:MAX_CONNECTOR_REQUESTS]:
        if not (isinstance(item, dict) and isinstance(item.get("id"), str) and re.fullmatch(r"[a-z][a-z0-9_]{0,30}", item["id"])):
            return None, "every request needs an 'id' (a-z, 0-9, _)"
        if any(r["id"] == item["id"] for r in requests):
            return None, f"the request id '{item['id']}' is used twice"
        url = _connector_template(item.get("url"), types, "url")
        probe = CONNECTOR_PLACEHOLDER.sub("x", url) if url else ""
        if (
            not url
            or not _oauth_url(probe)
            or urlsplit(url).hostname is None
            or "{" in (urlsplit(probe).netloc or "")
            or "{" in url.split("/")[2]
        ):
            return (
                None,
                f"request '{item['id']}': 'url' must be an https address with a host name written out (places like {{setting.key}} only after the host)",
            )
        headers: dict[str, str] = {}
        raw_headers = item.get("headers") if isinstance(item.get("headers"), dict) else {}
        for name, value in list(raw_headers.items())[:5]:
            text = _connector_template(value, types, "header")
            if not (
                isinstance(name, str) and CONNECTOR_HEADER.fullmatch(name) and name.lower() not in CONNECTOR_BLOCKED and text is not None
            ):
                return None, f"request '{item['id']}': the header {str(name)[:30]!r} is not allowed (or its value is not usable)"
            headers[name] = text
        auth = item.get("auth", "none")
        if not isinstance(auth, str):
            return None, f"request '{item['id']}': 'auth' must be text"
        kind, *args = auth.split(":")
        keys_ok = {
            "none": len(args) == 0,
            "oauth": len(args) == 0,
            "bearer": len(args) == 1 and types.get(args[0]) in ("password", "text"),
            "basic": len(args) == 2 and types.get(args[0]) in ("password", "text") and types.get(args[1]) == "password",
            "header": len(args) == 2
            and bool(CONNECTOR_HEADER.fullmatch(args[0]))
            and args[0].lower() not in CONNECTOR_BLOCKED
            and types.get(args[1]) in ("password", "text"),
        }
        if not keys_ok.get(kind):
            return (
                None,
                f"request '{item['id']}': 'auth' is none, oauth, bearer:<setting>, basic:<user setting>:<password setting> or header:<Name>:<setting> (the settings must exist; a password for basic)",
            )
        requests.append({"id": item["id"], "url": url, "headers": headers, "auth": auth})
    if not requests:
        return None, "'requests' needs at least one request"
    out["requests"] = requests
    ids = {r["id"] for r in requests}
    maps: list[dict] = []
    for item in (raw.get("map") if isinstance(raw.get("map"), list) else [])[:MAX_CONNECTOR_MAPS]:
        field = item.get("field") if isinstance(item, dict) else None
        if not isinstance(field, str) or field not in CONNECTOR_FIELDS or item.get("from") not in ids:
            return None, f"a map entry needs a 'field' of the Plugin API (docs/api.md) and a 'from' that names a request: {str(item)[:60]}"
        entry: dict = {"field": field, "from": item["from"]}
        paths = ("lat", "lon") if field == "position" else ("path",)
        for key in paths:
            if not (isinstance(item.get(key), str) and CONNECTOR_PATH.fullmatch(item[key])):
                return None, f"map '{field}': '{key}' must be a path like data.fuel.percent or items[0].value"
            entry[key] = item[key]
        for key in ("scale", "offset"):
            if isinstance(item.get(key), int | float) and not isinstance(item.get(key), bool) and abs(item[key]) < 1e9:
                entry[key] = item[key]
        values = item.get("values")
        if isinstance(values, dict) and values:
            mapped = {str(k)[:40]: v for k, v in list(values.items())[:20] if isinstance(v, bool | int | float | str) and len(str(v)) <= 40}
            if mapped:
                entry["values"] = mapped
        maps.append(entry)
    if not maps:
        return None, "'map' needs at least one entry"
    out["map"] = maps
    return out, ""


def clean_bridge(raw) -> tuple[dict | None, str]:
    """The ``bridge`` of a plugin without a service (docs/home-assistant.md): the plugin offers the interfaces of the Plugin API as places to bind entities of
    Home Assistant, and the APP reads them (habridge.py). ``slots`` / ``groups`` (optional) narrow what is offered; ``every`` is the default interval in
    seconds. The package never names an entity: the administrator chooses them."""
    from . import habridge, habridge_slots

    if not isinstance(raw, dict) or raw.get("type") != "home_assistant":
        return None, '\'bridge\' must be an object with "type": "home_assistant"'
    out: dict = {"type": "home_assistant"}
    groups = [g for g in raw.get("groups", []) if isinstance(g, str)] if isinstance(raw.get("groups"), list) else []
    groups = list(dict.fromkeys(g for g in groups if g in {gid for gid, _icon in habridge_slots.GROUPS}))
    slots = [k for k in raw.get("slots", []) if isinstance(k, str)] if isinstance(raw.get("slots"), list) else []
    slots = list(dict.fromkeys(k for k in slots if k in habridge_slots.BY_KEY))
    if slots:
        out["slots"] = slots
    elif groups:
        out["groups"] = groups
    every = raw.get("every")
    if isinstance(every, int | float) and not isinstance(every, bool):
        out["every"] = min(habridge.EVERY[1], max(habridge.EVERY[0], int(every)))
    return out, ""


def clean_claims(raw) -> list[str]:
    """The interfaces (fields of the Plugin API) a plugin takes for itself on every car where it is on (``claims``, docs/plugins.md): from then on no other
    source of that car fills them. Unknown names are left out."""
    if not isinstance(raw, list):
        return []
    return sorted({f for f in raw if isinstance(f, str) and f in connectors.CLAIMABLE and f != "measured_at"})


def clean_technical(raw) -> list[str]:
    """The names a plugin sends about itself and not about the car (``technical_signals``, docs/plugins.md): each as the plugin sends it without its own
    prefix, a ``*`` at the end for "everything that starts so". Anything else is left out."""
    good = [p for p in raw if isinstance(p, str) and re.fullmatch(r"[a-z0-9_][a-z0-9_.#-]{0,63}\*?", p)] if isinstance(raw, list) else []
    return list(dict.fromkeys(good))[:50]


def clean_offers(raw) -> list[str]:
    """The interfaces a setting of the type ``interfaces`` lets the person choose from (``offers``, docs/plugins.md): names of the Plugin API as in
    ``claims``, each once, in the order given. None given (or none usable) = every interface that has a name of its own in the app."""
    from . import habridge_slots

    picked: list[str] = []
    for name in raw if isinstance(raw, list) else []:
        if isinstance(name, str) and name in connectors.CLAIMABLE and name != "measured_at" and name not in picked:
            picked.append(name)
    if picked:
        return picked[:MAX_OFFERS]
    return list(
        dict.fromkeys(s.field for s in habridge_slots.SLOTS if s.field in connectors.KNOWN and s.field != "measured_at")
    )  # (never cut)


def channel_label(name: str, t) -> str:
    """The name of a channel of the Plugin API in the language of ``t``; an unknown one stays as it is."""
    from . import status

    label = next((x for k in (f"iface.{name}", f"hab.slot.{name}") if (x := t(k)) != k), name)
    if label == name and "." in name:  # one door / window: "Front left door"
        group, part = name.split(".", 1)
        label = status.closure_label(group, part, t)
    return label


def interface_options(names, lang: str, held: dict | None = None, own_pk: int | None = None) -> list[dict]:
    """The choices of an ``interfaces`` setting in the language of the page: ``[{"value": field, "label": name}]``. A choice that ANOTHER plugin of the
    car holds (``held`` as ``claims.owners`` gives it) says so in ``taken`` (that plugin's name) and cannot be ticked."""
    from . import claims, i18n, status

    t = i18n.translator(lang)
    held = claims.expand(held or {}, own_pk)  # (a whole group and its single doors / windows exclude each other)
    out = []
    for name in names:
        label = channel_label(name, t)
        option = {"value": name, "label": label, "eg": status.CHANNEL_SAMPLES.get(name, "")}
        owner = held.get(name)
        if owner and owner["pk"] != own_pk:
            option["taken"], option["taken_pk"] = owner["name"], owner["pk"]  # (the pk: where it is set free again)
        out.append(option)
    return out


def chosen_interfaces(manifest: dict, values: dict) -> list[str]:
    """The interfaces the person ticked in the settings of type ``interfaces`` (what the plugin takes on top of its fixed ``claims``)."""
    chosen: list[str] = []
    for f in manifest.get("settings", []):
        if f.get("offers") and f["type"] == "multiselect":
            chosen += [x for x in (values.get(f["key"]) or "").split(",") if x in f["offers"] and x not in chosen]
        elif f["type"] == "items":  # a row of a catalogue that names an interface takes it while it says Yes
            chosen += [x for x in item_rows.chosen(f, values.get(f["key"])) if x not in chosen]
    return chosen


def wanted_claims(manifest: dict, values: dict) -> list[str]:
    """Everything a plugin takes on a car: its fixed ``claims`` and the interfaces chosen in its settings. A bridge takes what the person binds."""
    if manifest.get("bridge"):
        return []
    return sorted({*(manifest.get("claims") or []), *chosen_interfaces(manifest, values)})


def typed_again(manifest: dict, form: dict, errors: dict) -> dict:
    """What was typed for the settings that have an error, so the page shows it again. A catalogue (``items``) is not here: its value is read from the form
    by ``clean_settings`` (the fields that are wrong are marked by ``items.view``)."""
    catalogs = {f["key"] for f in manifest.get("settings", []) if f["type"] == "items"}
    return {k: form.get(k, "") for k in errors if k not in catalogs}


def interfaces_taken(conn: sqlite3.Connection, addon: dict) -> dict[str, str]:
    """``{interface: name of the plugin}`` for what ANOTHER plugin (switched on) of the car holds - looked up only for a package that has a setting of
    the type ``interfaces``, else nothing."""
    if not any(f.get("offers") or item_rows.takes_interfaces(f) for f in addon["m"].get("settings", [])):
        return {}
    from . import claims

    return {f: h["name"] for f, h in claims.expand(claims.owners(conn, addon["vehicle_id"]), addon["id"]).items() if h["pk"] != addon["id"]}


MENU_KEY = "app_interfaces"  # the setting the app adds by itself to a plugin that says what it sends (with_interface_menu)


def interface_default(field: dict, taken) -> list[str]:
    """The interfaces of a menu that are ticked from the start: what the package names in ``default`` (a list of names; ``[]`` = none), else ALL it
    offers - except what ANOTHER plugin of the car holds already (``taken``)."""
    base = [x for x in (field.get("default") or "").split(",") if x] if "default" in field else list(field["offers"])
    return [x for x in base if x not in taken]


def auto_offers(manifest: dict) -> list[str]:
    """What a plugin says it sends, as fields of the Plugin API: the map of its connector and the ``fields`` of its declared interfaces that send - without
    what it takes for good by ``claims``. A plugin with a bridge has its own page (the entities), a package that says nothing offers nothing."""
    if manifest.get("kind", "plugin") != "plugin" or manifest.get("bridge"):
        return []
    names = [e["field"] for e in (manifest.get("connector") or {}).get("map", [])]
    known = connectors.KNOWN | set(names)  # (a connector may map one door or tyre)
    for item in manifest.get("interfaces", []):
        if item.get("direction") == "sends":
            names += item.get("fields") or []
    from . import claims

    fixed = set(manifest.get("claims") or [])
    for f in manifest.get(
        "settings", []
    ):  # a row of an items catalogue that names an interface decides it itself (Yes takes it, No gives it back): no second list for it
        for row in f.get("catalog", []) if f.get("type") == "items" else []:
            if row.get("interface"):
                fixed |= {row["interface"], *claims.overlapping(row["interface"])}
    return [
        n
        for n in dict.fromkeys(names)
        if n in known and n != "measured_at" and n not in fixed and connectors.channel_parts(n)[0] not in fixed
    ]


def with_interface_menu(manifest: dict, lang: str = "en") -> dict:
    """The manifest as the app works with it: a plugin that says which interfaces it sends gets the MENU of them (a setting of the type ``interfaces``) at
    the end of its settings - on a tab of its own when the settings have tabs - without having asked for it. A package with a menu of its own, a bridge
    and a package that sends nothing it names stay as they are. Nothing is stored: the menu is added every time the package is read."""
    settings = manifest.get("settings", [])
    if any(f.get("offers") or f["key"] == MENU_KEY for f in settings):
        return manifest
    offers = auto_offers(manifest)
    if not offers:
        return manifest
    from . import i18n

    t = i18n.translator(lang)
    extra: list[dict] = []
    if any(f["type"] == "tab" for f in settings):
        extra.append({"key": "_nmenu", "type": "tab", "id": "app-interfaces", "label": t("iface.menu_tab"), "help": ""})
    extra.append(
        {
            "key": MENU_KEY,
            "label": t("iface.menu_label"),
            "type": "multiselect",
            "help": t("iface.menu_help"),
            "offers": offers,
            "options": [{"value": name, "label": name} for name in offers],
        }
    )
    return {**manifest, "settings": [*settings, *extra]}


def clean_inputs(raw, taken: set[str] | frozenset[str] = frozenset()) -> list[dict]:
    """The one-time inputs of a ``check`` step (``inputs``, docs/plugins.md): fields the person fills in for THIS check only - a code from an SMS, an
    e-mail or an app. They travel to the service with the check and are never stored: not as a setting, not in ``settings.json``, not in a backup.
    ``ask: true`` keeps a field off the page until the service asks for it (``{"ok": false, "ask": ["code"], "message": "..."}``). Types: text,
    password, number, email, url; the key of an input is never the key of a setting; at most 6."""
    items = [r for r in (raw if isinstance(raw, list) else [])[:MAX_INPUTS] if isinstance(r, dict)]
    asked: dict = {}
    for r in items:
        asked.setdefault(r.get("key"), r.get("ask") is True)  # the first of two with the same key is the one that stays
    out: list[dict] = []
    for field in clean_setting_fields(items):
        if field["type"] not in INPUT_TYPES or field["key"] in taken or any(x["key"] == field["key"] for x in out):
            continue
        for key in ("service_writable", "advanced", "show_if", "default"):
            field.pop(key, None)  # an input is empty every time and always belongs to its step
        if asked.get(field["key"]):
            field["ask"] = True
        out.append(field)
    return out


def input_fields(step: dict, asked: set[str] | frozenset[str] = frozenset()) -> list[dict]:
    """The one-time inputs of a ``check`` step that are on the page now: those that always show and those the service has asked for."""
    return [f for f in step.get("inputs", []) if not f.get("ask") or f["key"] in asked]


def clean_flow(
    raw,
    bundles: list[dict],
    has_file: bool,
    setting_keys: frozenset[str] | set[str],
    frame_ids: frozenset[str] | set[str],
    service: dict | None,
    setting_types: dict[str, str] | None = None,
) -> list[dict]:
    """The free set-up flow (``setup.flow``): up to 12 steps, each of ONE type (docs/plugins.md, "The set-up flow"): ``text``, ``requirements``
    (``requires`` the app can check, ``filled`` settings that must have a value), ``form`` (``settings`` to fill in), ``check`` (the service checks what
    was typed: ``action``, and may ask for one-time ``inputs``), ``token``, ``files`` (``bundles``, the connection file), ``page`` (a frame page of the plugin) and ``download`` (the service
    makes a file: ``action``). A step that does not fit its type is dropped."""
    out: list[dict] = []
    names = {b["name"] for b in bundles}
    prefixes = [r["prefix"] for r in (service or {}).get("routes", []) if not r.get("public")]
    for st in raw[:MAX_FLOW] if isinstance(raw, list) else []:
        if (
            not isinstance(st, dict)
            or not isinstance(st.get("id"), str)
            or not STEP_ID.fullmatch(st["id"])
            or st.get("type") not in FLOW_TYPES
            or any(x["id"] == st["id"] for x in out)
        ):
            continue
        kind = st["type"]
        step = {"id": st["id"], "type": kind, "title": _text(st, "title", 80), "text": _long(st.get("text"), 3000)}
        if kind in ("form", "check", "download") and isinstance(st.get("settings"), list):
            step["settings"] = [k for k in dict.fromkeys(st["settings"]) if isinstance(k, str) and k in setting_keys][:60]
        if kind in ("check", "download"):
            path = st.get("action")
            if not (
                isinstance(path, str) and CAPABILITY_PATH.fullmatch(path) and ".." not in path and any(path.startswith(p) for p in prefixes)
            ):
                continue  # the service's own route, never a public one
            step["action"] = path
            if _text(st, "label", 40):
                step["label"] = _text(st, "label", 40)
            if kind == "check" and (inputs := clean_inputs(st.get("inputs"), setting_keys)):
                step["inputs"] = inputs
        if kind == "form" and not step.get("settings"):
            continue
        if kind == "oauth":  # logging in with an account: the app does the dance and keeps the tokens (oauth.py)
            spec, _why = clean_oauth(st.get("oauth"), setting_types or {k: "text" for k in setting_keys})
            if spec is None:
                continue
            step["oauth"] = spec
            if _text(st, "label", 40):
                step["label"] = _text(st, "label", 40)
        if kind == "requirements":
            wanted = st.get("requires") if isinstance(st.get("requires"), list) else []
            step["requires"] = [r for r in SETUP_REQUIRES if r in wanted]
            step["filled"] = [
                k
                for k in dict.fromkeys(st.get("filled") if isinstance(st.get("filled"), list) else [])
                if isinstance(k, str) and k in setting_keys
            ][:30]
            if not step["requires"] and not step["filled"]:
                continue
        if kind == "page":
            if not (isinstance(st.get("page"), str) and st["page"] in frame_ids):
                continue
            step["page"] = st["page"]
        if kind == "files":
            step["bundles"] = [
                n for n in (st.get("bundles") if isinstance(st.get("bundles"), list) else []) if isinstance(n, str) and n in names
            ][:8]
            step["connection_file"] = st.get("connection_file") is True and has_file
        own = _l10n(st.get("l10n"), {"title": 80, "text": 3000, "label": 40})
        if own:
            step["l10n"] = own
        out.append(step)
    return out


def clean_setup(
    raw,
    bundles: list[dict],
    has_file: bool,
    setting_keys: frozenset[str] | set[str] = frozenset(),
    frame_ids: frozenset[str] | set[str] = frozenset(),
    service: dict | None = None,
    setting_types: dict[str, str] | None = None,
) -> dict | None:
    """The ``setup`` of a manifest: a guide in steps (docs/plugins.md). ``requires`` lists what must be there first (an https address under System,
    a VIN in the vehicle data); a step may offer the token, the connection file and ``bundles`` of the package, and brings its own text.
    ``done_when`` (a ``when``, see ``clean_when``) says what else must hold for the set-up to count as done - for example a token and a login that
    worked; ``settings_after`` hides the *Settings* button of the tile until the set-up is done (only with a ``flow``)."""
    if not isinstance(raw, dict):
        return None
    flow = clean_flow(raw.get("flow"), bundles, has_file, setting_keys, frame_ids, service, setting_types)
    if not flow and not isinstance(raw.get("steps"), list):
        return None
    wanted = raw.get("requires") if isinstance(raw.get("requires"), list) else []
    names = {b["name"] for b in bundles}
    steps: list[dict] = []
    for st in (raw["steps"] if isinstance(raw.get("steps"), list) else [])[:8]:
        if (
            not isinstance(st, dict)
            or not isinstance(st.get("id"), str)
            or not STEP_ID.fullmatch(st["id"])
            or any(x["id"] == st["id"] for x in steps)
        ):
            continue
        step = {
            "id": st["id"],
            "title": _text(st, "title", 80),
            "text": _long(st.get("text"), 3000),
            "token": st.get("token") is True,
            "connection_file": st.get("connection_file") is True and has_file,
            "bundles": [n for n in (st.get("bundles") if isinstance(st.get("bundles"), list) else []) if isinstance(n, str) and n in names][
                :8
            ],
        }
        if (
            isinstance(st.get("page"), str) and st["page"] in frame_ids
        ):  # a page (kind frame) of the plugin's own service, opened from this step
            step["page"] = st["page"]
        if isinstance(st.get("settings"), list):  # the settings this step shows (opt-in: without it the guide shows all of them, as before)
            step["settings"] = [k for k in dict.fromkeys(st["settings"]) if isinstance(k, str) and k in setting_keys][:60]
        l10n = {}
        for lang, texts in list((st.get("l10n") if isinstance(st.get("l10n"), dict) else {}).items())[:12]:
            if isinstance(lang, str) and LANG.match(lang) and isinstance(texts, dict):
                one = {"title": _text(texts, "title", 80), "text": _long(texts.get("text"), 3000)}
                one = {k: v for k, v in one.items() if v}
                if one:
                    l10n[lang] = one
        if l10n:
            step["l10n"] = l10n
        steps.append(step)
    if not steps and not flow:
        return None
    guide = {"requires": [r for r in SETUP_REQUIRES if r in wanted], "steps": steps}
    if flow:  # the free flow takes the place of the three fixed steps
        guide["flow"] = flow
    if _text(raw, "title", 60):  # the name of the guide (its button and heading); without it the app's own name is used
        guide["title"] = _text(raw, "title", 60)
    if _l10n(raw.get("l10n"), {"title": 60}):
        guide["l10n"] = _l10n(raw.get("l10n"), {"title": 60})
    done = clean_when(raw.get("done_when"), setting_types or {k: "text" for k in setting_keys}, allow_setup=False)
    if done:  # a condition that cannot be read is ignored here: the set-up then counts as done at the end of the guide, as before
        guide["done_when"] = done
    if flow and raw.get("settings_after") is True:
        guide["settings_after"] = True
    if (
        raw.get("token") is False
    ):  # no token part in the guide (a plugin without a service that never reports); ignored when a service needs one
        guide["token"] = False
    return guide


def render_text(text: str):
    """The text of a guide step as safe HTML: paragraphs, ``- `` / ``1. `` lists, ``**bold**`` and ``[label](https://...)`` links. Everything else is escaped."""
    from markupsafe import Markup, escape

    def inline(line: str) -> str:
        out = str(escape(line))
        out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
        return re.sub(
            r"\[([^\]]{1,100})\]\((https://[^\s)]{1,300})\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', out
        )

    html, block, kind = [], [], ""

    def flush():
        nonlocal block, kind
        if block:
            if kind in ("ul", "ol"):
                html.append(f"<{kind}>" + "".join(f"<li>{inline(x)}</li>" for x in block) + f"</{kind}>")
            else:
                html.append("<p>" + "<br>".join(inline(x) for x in block) + "</p>")
        block, kind = [], ""

    for line in (text or "").split("\n"):
        stripped = line.strip()
        m_ul, m_ol = re.match(r"^[-*] +(.*)$", stripped), re.match(r"^\d+[.)] +(.*)$", stripped)
        want = "ul" if m_ul else "ol" if m_ol else "p"
        if not stripped:
            flush()
            continue
        if want != kind:
            flush()
            kind = want
        block.append((m_ul or m_ol).group(1) if (m_ul or m_ol) else stripped)
    flush()
    return Markup("".join(html))  # noqa: S704  every piece went through escape() first


def _options(f: dict, key: str = "options", l10n: bool = False) -> list[dict]:
    """The choices of a setting (``options``), or of the value cell of a ``list`` (``value_options``, with the label per language if ``l10n``)."""
    out = []
    for o in (f.get(key) if isinstance(f.get(key), list) else [])[:MAX_OPTIONS]:
        if not (isinstance(o, dict) and _text(o, "value", 40) and "," not in _text(o, "value", 40)):
            continue
        item = {"value": _text(o, "value", 40), "label": _text(o, "label", 60) or _text(o, "value", 40)}
        if l10n and _l10n(o.get("l10n"), {"label": 60}):
            item["l10n"] = _l10n(o.get("l10n"), {"label": 60})
        if isinstance(o.get("icon"), str):
            from . import icons

            if o["icon"] in icons.ICONS:
                item["icon"] = o["icon"]  # drawn by a segmented choice
        out.append(item)
    return out


def clean_setting_fields(raw) -> list[dict]:
    """The ``settings`` of a manifest: what the plugin asks for, as the settings page draws it. Unknown types become text; a choice without
    options becomes text; ``section``, ``info`` and ``tab`` are headings, texts and page tabs without a value."""
    from . import icons

    fields: list[dict] = []
    tabs = 0
    for i, f in enumerate(
        raw if isinstance(raw, list) else []
    ):  # no limit of its own for settings (60 until 2026-12-21): MAX_MANIFEST bounds a package
        if not isinstance(f, dict):
            continue
        kind = f.get("type") if f.get("type") in FIELD_TYPES else "text"
        interfaces = (
            kind == "interfaces"
        )  # a menu of the interfaces of the Plugin API: stored like a multiselect, and what is ticked is TAKEN (claims.py)
        if interfaces:
            kind = "multiselect"
        rows = item_rows.clean_field(f) if kind == "items" else {}
        if kind == "items" and not item_rows.usable(rows):
            kind = "text"  # a catalogue without a row and without own rows: a plain text field, as for any unknown type
        if kind == "tab":
            tab_id = f.get("id") if isinstance(f.get("id"), str) and KEY.match(f["id"]) else f"tab{i}"
            if tabs >= MAX_TABS or any(x.get("id") == tab_id for x in fields):
                continue
            tabs += 1
            tab = {"key": f"_n{i}", "type": "tab", "id": tab_id, "label": _text(f, "label", 40) or tab_id, "help": _text(f, "help", 300)}
            if f.get("icon") in icons.ICONS:
                tab["icon"] = f["icon"]
            if f.get("cards") is True:  # every section of the tab is a window of its own
                tab["cards"] = True
            if f.get("columns") == 2:  # two columns of fields from a tablet on (one on a phone)
                tab["cols"] = 2  # (not "columns": the list fields use that word and the localizer reads it)
            elif f.get("columns") == 1:  # asked for: also the status lines stay in one column
                tab["cols"] = 1
            if _text(f, "title", 60):  # the heading of the card of this tab - the package decides; without one there is none
                tab["title"] = _text(f, "title", 60)
            if _l10n(f.get("l10n"), {"label": 40, "help": 300, "title": 60}):
                tab["l10n"] = _l10n(f.get("l10n"), {"label": 40, "help": 300, "title": 60})
            fields.append(tab)
            continue
        key = f.get("key") if isinstance(f.get("key"), str) and KEY.match(f["key"]) else (f"_n{i}" if kind in NO_VALUE else None)
        if key is None or any(x["key"] == key for x in fields):
            continue
        field = {
            "key": key,
            "label": _text(f, "label", 60) or (key if kind not in NO_VALUE else ""),
            "type": kind,
            "help": _text(f, "help", 300),
        }
        for flag in (
            "help_fold",
            "wide",
        ):  # looks: the hint folds away (a tap opens it); the field takes the whole width of a two-column tab
            if f.get(flag) is True:
                field[flag] = True
        if (
            f.get("style") in ("segmented", "chips") and kind in CHOICE and not interfaces
        ):  # segmented: one row of 2-6 choices (select, radio); chips: many choices (multiselect)
            field["style"] = (
                "segmented" if f["style"] == "segmented" and kind != "multiselect" else "chips" if kind == "multiselect" else ""
            )
            if not field["style"]:
                del field["style"]
        if f.get("head") is True and kind == "value":  # in a window of its own (tab "cards"): small, at the right of its heading
            field["head"] = True
        if kind == "section" and (popup := _popup(f.get("popup"))):  # a "Help" button at the heading
            field["popup"] = popup
        if f.get("copy") is True and kind == "value":  # a read-only value with a Copy button
            field["copy"] = True
        if kind in ("section", "group") and f.get("icon") in icons.ICONS:
            field["icon"] = f["icon"]
        if kind == "group" and f.get("open") is True:  # a group of fields that folds; open from the start
            field["open"] = True
        if f.get("service_writable") is True and kind not in (*NO_VALUE, "list", "multiselect", "value", "items"):
            field["service_writable"] = True  # the plugin's service may change this setting itself (the administrator approves the list)
        if kind == "value":  # a value shown for information: how its text is written and which texts get a coloured dot
            if f.get("format") in VALUE_FORMATS:
                field["format"] = f["format"]
            if states := _value_states(f.get("state")):
                field["state"] = states
        if f.get("advanced") is True and kind not in NO_VALUE:
            field["advanced"] = True  # the set-up guide shows it folded under "Advanced settings"
        if kind == "bool" and _text(f, "confirm_off", 160):
            field["confirm_off"] = _text(f, "confirm_off", 160)  # the question the person answers before the switch goes OFF (``carAsk``)
        if kind == "bool" and isinstance(f.get("default"), bool):
            field["default"] = "1" if f["default"] else "0"  # a switch may start as true / false (stored like every switch: 1 / 0)
        elif _text(f, "default", 200) and kind not in (*NO_VALUE, "items"):
            field["default"] = _text(f, "default", 200)  # what the setting is until the user changes it
        texts_limits = {
            "label": 60,
            "help": 300,
            **({"confirm_off": 160} if kind == "bool" else {}),
            **({"name_label": 40, "value_label": 40} if kind == "list" else {}),
        }  # a list names its two cells, too
        if _l10n(f.get("l10n"), texts_limits):
            field["l10n"] = _l10n(f.get("l10n"), texts_limits)
        if interfaces:  # the choices are the interfaces of the app (named when the page is drawn, in its language)
            field["offers"] = clean_offers(f.get("offers"))
            field["options"] = [{"value": name, "label": name} for name in field["offers"]]
            field.pop("default", None)
            if "default" in f:  # ticked from the start: a list of names ([] = none); not given = all that are free
                given = f["default"] if isinstance(f["default"], list) else str(f["default"] or "").split(",")
                field["default"] = ",".join(dict.fromkeys(x for x in given if x in field["offers"]))
        elif kind in CHOICE:  # [{"value": "eco", "label": "Economy", "l10n": {"de": {"label": "Sparsam"}}}, ...]
            opts = _options(f, l10n=True)
            if not opts:
                field["type"] = kind = "text"
            else:
                field["options"] = opts
        if kind == "items":  # a catalogue of rows with a switch each (items.py): the rows and the own rows the person may add
            field.update(rows)
        if kind == "list":  # rows of a name and a value (for example stations and their addresses), at most 30
            field["name_label"] = _text(f, "name_label", 40) or "Name"
            field["value_label"] = _text(f, "value_label", 40) or "Address"
            columns = _list_columns(f.get("columns"))  # more cells in a row (a second line, a logo address): the row stays one line of text
            if columns:
                field["columns"] = columns
            if value_options := _options(f, "value_options", l10n=True):  # the value cell is a choice (the stored row stays "name | value")
                field["value_options"] = value_options
            vmax = f.get("value_max")  # how long the value of a row may be (a stream address is long)
            if isinstance(vmax, int) and not isinstance(vmax, bool) and 1 <= vmax <= LIST_CELL_MAX:
                field["value_max"] = vmax
            if isinstance(f.get("min_rows"), int) and not isinstance(f.get("min_rows"), bool) and 1 <= f["min_rows"] <= LIST_ROWS:
                field["min_rows"] = f["min_rows"]  # saving with fewer rows is refused
            tpls = _list_templates(f.get("templates"), columns, field.get("value_max", 200))
            if tpls:
                field["templates"] = tpls  # a select of ready-made rows and a button that appends the chosen one
            if isinstance(f.get("default"), list):  # the rows a new installation starts with: [{"name", "value"}], at most 30
                rows = _list_default(f["default"], columns, field.get("value_max", 200))
                if rows:
                    field["default"] = rows
                else:
                    field.pop("default", None)
        if kind in ("number", "slider"):  # optional bounds: min, max, step
            for bound in ("min", "max", "step"):
                with contextlib.suppress(KeyError, TypeError, ValueError):
                    field[bound] = float(f[bound])
            if kind == "slider":
                field.setdefault("min", 0.0)
                field.setdefault("max", 100.0)
        if kind == "textarea":
            field["rows"] = min(12, max(2, int(f["rows"]))) if isinstance(f.get("rows"), int) else 4
            if f.get("readonly") is True:  # an output box of the service (a listing, a log): it scrolls, only the service writes it
                size = f.get("max_length")
                size = size if isinstance(size, int) and not isinstance(size, bool) else OUTPUT_MAX
                field.update(readonly=True, service_writable=True, max_length=min(max(size, 1000), OUTPUT_MAX))
                field["rows"] = min(30, max(2, int(f["rows"]))) if isinstance(f.get("rows"), int) else 14
        if f.get("required") is True and kind not in (*NO_VALUE, "bool", "list", "multiselect", "items") and not field.get("readonly"):
            field["required"] = True
        for name, width in (("placeholder", 80), ("unit", 16)):
            if _text(f, name, width) and kind in ("text", "password", "textarea", "number", "slider", "url", "email", "select"):
                field[name] = _text(f, name, width)
        cond = clean_show_if(f.get("show_if"))  # only shown while other settings have these values (see clean_show_if)
        if cond:
            field["show_if"] = cond
        fields.append(field)
    item_rows.link_includes(fields)  # a list drawn and sorted inside another one (``include``)
    return fields


SHOW_OPS = ("equals", "not", "in", "not_in", "has")  # what one condition can say about a setting
SHOW_MAX_PARTS, SHOW_MAX_DEPTH, SHOW_MAX_VALUES = 8, 3, 12


def _show_text(value) -> str | None:
    """A value a condition compares with, as the text the form has: a switch is ``"1"`` or ``"0"``."""
    if isinstance(value, bool):
        return "1" if value else "0"
    return str(value)[:40] if isinstance(value, str | int) else None


def clean_show_if(cond, depth: int = 0, parts: list | None = None):
    """The condition of a setting (``show_if``), cleaned - or None: a condition that cannot be used is dropped, the setting is then simply always shown.

    One test of one setting: ``{"key": "mode", "equals": "custom"}`` (a switch: ``"equals": true``), or ``"not"``, ``"in": [...]`` (one of these values),
    ``"not_in": [...]``, ``"has": "x"`` (a ``multiselect`` with this box ticked). Tests are put together with ``{"any": [...]}`` (one of them) and
    ``{"all": [...]}`` (every one); a plain list means ``all``. Up to 8 tests, 3 levels deep. Only ``equals`` is the old form and stays as it was."""
    parts = [0] if parts is None else parts
    if isinstance(cond, list):
        cond = {"all": cond}
    if not isinstance(cond, dict) or depth > SHOW_MAX_DEPTH:
        return None
    for word in ("all", "any"):
        if word in cond:
            items = cond[word]
            if not isinstance(items, list) or not 1 <= len(items) <= SHOW_MAX_PARTS:
                return None
            cleaned = [clean_show_if(c, depth + 1, parts) for c in items]
            return {word: cleaned} if all(cleaned) else None
    key = cond.get("key")
    op = next((o for o in SHOW_OPS if o in cond), None)
    if not isinstance(key, str) or not KEY.match(key) or op is None:
        return None
    parts[0] += 1
    if parts[0] > SHOW_MAX_PARTS:
        return None
    if op in ("in", "not_in"):
        raw = cond[op]
        values = [_show_text(v) for v in raw] if isinstance(raw, list) and 1 <= len(raw) <= SHOW_MAX_VALUES else []
        return {"key": key, op: values} if values and None not in values else None
    value = _show_text(cond[op])
    return {"key": key, op: value} if value is not None else None


def read_stored(manifest: object) -> dict:
    """A manifest the app stored itself, read again (a backup carries it): the limit of an upload does not apply to it - a package near that limit was left out of
    the restored car without a word."""
    return parse_package(json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).encode(), limit=MAX_STORED)


def parse_package(raw: bytes, limit: int = MAX_PACKAGE) -> dict:
    """Read and clean the manifest from a ``plugin.json`` or a zip. Raises AddonError(i18n key)."""
    if not raw or len(raw) > limit:
        raise AddonError("addon.err_size")
    if raw[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                info = next((i for i in z.infolist() if i.filename in ("plugin.json", "./plugin.json")), None)
                if info is None or info.file_size > MAX_MANIFEST:
                    raise AddonError("addon.err_manifest")
                raw = z.read(info)
        except zipfile.BadZipFile as exc:
            raise AddonError("addon.err_manifest") from exc
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise AddonError("addon.err_manifest") from exc
    if not isinstance(data, dict) or not isinstance(data.get("id"), str) or not ID.match(data["id"]):
        raise AddonError("addon.err_id")
    if data["id"] in addonurl.RESERVED:  # the id stands in the address of the package: not a word that is a page of its own
        raise AddonError("addon.err_id")
    homepage = _text(data, "homepage", 200)
    fields = clean_setting_fields(data.get("settings"))
    from .simulator import clean_scenario

    scenario = clean_scenario(data.get("simulation"))
    conn_file = clean_connection_file(data.get("connection_file"))
    from . import icons

    service = clean_service(data.get("service"))
    pages = clean_pages(data.get("pages"), service)
    reminders = clean_reminders(data.get("reminders"))
    interfaces = clean_interfaces(data.get("interfaces"))
    importers = clean_importers(data.get("import")) if data.get("kind") == "integration" else []
    emergency = (  # the data of an emergency card (only for an integration that has such a page)
        clean_emergency(data.get("emergency"))
        if data.get("kind") == "integration" and any(p.get("kind") in DRAWN_KINDS for p in pages)
        else {}
    )
    tiles = clean_tiles(data.get("tiles"))
    files = clean_files(data.get("files"))
    bundles = clean_bundles(data.get("bundles"), files)
    types = {f["key"]: f["type"] for f in fields if "key" in f}
    writable = {k for k, t in types.items() if t == "value"} | {f["key"] for f in fields if f.get("service_writable")}
    files, bundles = _installed_keys(files, writable), _installed_keys(bundles, writable)
    downloads = clean_downloads(data.get("downloads"), service, types)
    capabilities = clean_capabilities(data.get("capabilities"), service)
    setup = clean_setup(
        data.get("setup"),
        bundles,
        bool(conn_file),
        {f["key"] for f in fields},
        {p["id"] for p in pages if p.get("kind") == "frame"},
        service,
        types,
    )
    buttons = clean_buttons(data.get("buttons"), pages, service, types, [st["id"] for st in (setup or {}).get("flow", [])])
    connector = None
    if not service and data.get("kind") != "integration":  # a connector is run by the app itself: no program of the package is involved
        connector, _why = clean_connector(data.get("connector"), types) if data.get("connector") is not None else (None, "")
    bridge = None
    if not service and not connector and data.get("kind") != "integration" and data.get("bridge") is not None:
        bridge, _why = clean_bridge(
            data.get("bridge")
        )  # one thing or the other: the app reads either addresses or entities of Home Assistant
    claims = [] if bridge else clean_claims(data.get("claims"))  # a bridge takes what the person binds, nothing else
    if service and service.get("token") is False:
        _check_tokenless(service, conn_file, bundles, tiles, fields, setup)
    docs = _docs_text(data.get("docs"))  # a longer description for the Interfaces page (paragraphs and line breaks stay)
    min_app = clean_min_app(data.get("min_app"))  # the oldest Car Assistant this package runs on
    icon = data.get("icon") if data.get("icon") in icons.ICONS else ""  # one of the app's icons (docs/icons.md); shown on the plugin's tile
    return {
        **({"icon": icon} if icon else ({"icon": "puzzle"} if pages else {})),
        **({"service": service} if service else {}),
        **({"interfaces": interfaces} if interfaces or data.get("interfaces") == [] else {}),
        **({"tiles": tiles} if tiles else {}),
        **({"downloads": downloads} if downloads else {}),
        **({"capabilities": capabilities} if capabilities else {}),
        **({"buttons": buttons} if buttons else {}),
        **({"files": files} if files else {}),
        **({"bundles": bundles} if bundles else {}),
        **({"setup": setup} if setup else {}),
        **({"connector": connector} if connector else {}),
        **({"bridge": bridge} if bridge else {}),
        **({"claims": claims} if claims else {}),
        **({"technical_signals": technical} if (technical := clean_technical(data.get("technical_signals"))) else {}),
        **({"docs": docs} if docs else {}),
        **({"min_app": min_app} if min_app else {}),
        **(
            {"debug_field": data["debug_field"]} if isinstance(data.get("debug_field"), str) and KEY.match(data["debug_field"]) else {}
        ),  # the setting that switches the plugin's own extra debugging: the log page links to it
        **({"reminders": reminders} if reminders else {}),
        **({"pages": pages, "nav": data.get("nav") is not False} if pages else {}),
        **({"import": importers} if importers and pages else {}),
        **({"emergency": emergency} if emergency else {}),
        **({"l10n": _package_l10n(data.get("l10n"))} if data.get("l10n") else {}),
        **({"raw_data": False} if data.get("raw_data") is False else {}),  # no window Raw data on the settings page
        **(
            {"settings_page": data["settings_page"]}
            if isinstance(data.get("settings_page"), str) and data["settings_page"] in {p["id"] for p in pages if p.get("kind") == "frame"}
            else {}
        ),  # the plugin's own settings page (a frame); the field list stays as the fallback
        **({"connection_file": conn_file} if conn_file else {}),  # a file the plugin needs, offered for download with the token
        **({"simulation": scenario} if scenario else {}),  # a made-up drive the app may play for a plugin from a source (simulator.py)
        "id": data["id"],
        "kind": data.get("kind") if data.get("kind") in KINDS else "plugin",
        "name": _text(data, "name", 80) or data["id"],
        "version": _text(data, "version", 20),
        "description": _text(data, "description", 300),
        "author": _text(data, "author", 80),
        "homepage": homepage if homepage.startswith("https://") else "",
        "settings": fields,
    }


def add(conn: sqlite3.Connection, vehicle_id: int, manifest: dict, source_id: int | None = None, pkg_sha: str | None = None) -> int:
    check_min_app(manifest)
    if needs_package(manifest) and (source_id is None or not pkg_sha):
        raise AddonError("addon.err_service_upload")  # a package with a service only ever comes from a source, checked by its sha256
    existing = conn.execute(
        "SELECT id, status, settings, source_id, manifest FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ?",
        (vehicle_id, manifest["id"]),
    ).fetchone()
    if existing and existing["status"] == "missing":
        # a restored entry waits for its package: the package arrives, the settings and the token of the backup stay; it stays OFF on purpose
        bound = conn.execute("SELECT 1 FROM ha_bindings WHERE addon_pk = ? LIMIT 1", (existing["id"],)).fetchone()
        before = json.loads(existing["manifest"] or "{}")
        was = before.get(WAS_CONFIGURED)  # (set up, even without any saved value)
        state = "configured" if was or json.loads(existing["settings"] or "{}") or bound else "uploaded"
        conn.execute(
            "UPDATE vehicle_addons SET manifest = ?, kind = ?, status = ?, source_id = ?, active = 0, pkg_sha = ? WHERE id = ?",
            (json.dumps(manifest), manifest["kind"], state, source_id, pkg_sha, existing["id"]),
        )
        _take_claims(conn, vehicle_id, existing["id"], manifest, fresh=bool(before.get(BARE_PLACE)))
        return existing["id"]
    if existing and source_id is not None and existing["source_id"] is None:
        # the same package, installed from a file or an older built-in offer, now comes from a source: it is taken over (settings, state and entries stay)
        conn.execute(
            "UPDATE vehicle_addons SET manifest = ?, source_id = ?, kind = ?, pkg_sha = ? WHERE id = ?",
            (json.dumps(manifest), source_id, manifest["kind"], pkg_sha, existing["id"]),
        )
        _take_claims(conn, vehicle_id, existing["id"], manifest)
        return existing["id"]
    if existing:
        raise AddonError("addon.err_exists")
    pk = conn.execute(
        "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, created_at, source_id, pkg_sha) VALUES(?,?,?,?,?,?,?)",
        (
            vehicle_id,
            manifest["kind"],
            manifest["id"],
            json.dumps(manifest),
            datetime.now(UTC).isoformat(timespec="seconds"),
            source_id,
            pkg_sha,
        ),
    ).lastrowid
    if _take_claims(
        conn, vehicle_id, pk, manifest, fresh=True
    ):  # it takes what another plugin of this car holds: it is installed, but stays off until that is settled
        conn.execute("UPDATE vehicle_addons SET active = 0 WHERE id = ?", (pk,))
    return pk


def _take_claims(conn: sqlite3.Connection, vehicle_id: int, pk: int, manifest: dict, fresh: bool = False) -> dict[str, str]:
    """The interfaces a package says it takes (``claims``) are registered for the install; returns those another plugin of the car holds already
    ({field: its name}). A bridge takes what the person binds (habridge.save), nothing by itself."""
    from . import claims

    if manifest.get("bridge"):
        return {}
    manifest = with_interface_menu(manifest)  # (the menu of a plugin that names what it sends)
    row = conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (pk,)).fetchone()
    stored = json.loads(row["settings"] or "{}") if row else {}
    menus = [f for f in manifest.get("settings", []) if f.get("offers") and f["type"] == "multiselect" and f["key"] not in stored]
    catalogs = [f for f in manifest.get("settings", []) if f["type"] == "items" and f["key"] not in stored]
    if fresh and (
        menus or catalogs
    ):  # a new install: everything it offers is ON from the start - except what another plugin of this car holds
        taken = {f for f, h in claims.expand(claims.owners(conn, vehicle_id), pk).items() if h["pk"] != pk}
        for f in menus:
            stored[f["key"]] = ",".join(interface_default(f, taken))
        for f in catalogs:  # the rows with ``default: true`` of a catalogue (a NEW install only; later changes are the person's)
            if (start := item_rows.defaults(f, taken)) is not None:
                stored[f["key"]] = start
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(stored), pk))
    defaults = {f["key"]: f["default"] for f in manifest.get("settings", []) if "default" in f}
    wanted = wanted_claims(manifest, {**defaults, **stored})  # the fixed ``claims`` and what the person chose in an ``interfaces`` setting
    claims.register(conn, vehicle_id, pk, wanted)  # (nothing is forgotten here: on an update the new default rows are not on yet)
    return claims.conflicts(conn, vehicle_id, pk, wanted)


def start_menus(conn: sqlite3.Connection) -> int:
    """Plugins that were installed BEFORE the menu of interfaces existed (an active plugin whose menu has no stored choice yet): they already deliver
    everything they name, so the menu starts the way it is - all of it ticked, except what ANOTHER plugin of the car holds - once; after that it is the
    person's. A plugin that is switched off or restored is left alone (it takes nothing by itself). Returns the number of plugins changed."""
    changed = 0
    rows = conn.execute(
        "SELECT id, vehicle_id, manifest, settings FROM vehicle_addons WHERE kind = 'plugin' AND active = 1 ORDER BY id"
    ).fetchall()
    for row in rows:
        try:
            manifest = with_interface_menu(json.loads(row["manifest"]))
            stored = json.loads(row["settings"] or "{}")
        except ValueError:
            continue
        if manifest.get("bridge"):
            continue
        menus = [f for f in manifest.get("settings", []) if f.get("offers") and f["type"] == "multiselect" and f["key"] not in stored]
        if not menus:
            continue
        from . import claims

        taken = {f for f, h in claims.expand(claims.owners(conn, row["vehicle_id"]), row["id"]).items() if h["pk"] != row["id"]}
        for f in menus:
            stored[f["key"]] = ",".join(interface_default(f, taken))
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(stored), row["id"]))
        defaults = {f["key"]: f["default"] for f in manifest.get("settings", []) if "default" in f}
        claims.register(conn, row["vehicle_id"], row["id"], wanted_claims(manifest, {**defaults, **stored}))
        changed += 1
    return changed


def _start_rows(conn: sqlite3.Connection, vehicle_id: int, pk: int, manifest: dict, stored: dict) -> bool:
    """The undecided rows with ``default: true`` of the catalogues of ONE plugin go on (``start_catalogs``); True = something was stored."""
    from . import claims

    manifest = with_interface_menu(manifest)
    if manifest.get("bridge"):
        return False
    taken = {f for f, h in claims.expand(claims.owners(conn, vehicle_id), pk).items() if h["pk"] != pk}
    touched = False
    for f in manifest.get("settings", []):
        if f.get("type") != "items":
            continue
        start = item_rows.defaults(f, taken)
        if start is None:
            continue
        current = item_rows.parse(stored.get(f["key"]))  # (the text of a former ``multiselect`` reads as nothing decided)
        merged = {**item_rows.parse(start), **current}  # what is decided stays; only the undecided rows take the start
        if merged != current:
            stored[f["key"]] = item_rows.dump(merged)
            touched = True
    if touched:
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(stored), pk))
        defaults = {f["key"]: f["default"] for f in manifest.get("settings", []) if "default" in f}
        claims.register(conn, vehicle_id, pk, wanted_claims(manifest, {**defaults, **stored}))
    return touched


def start_catalogs(conn: sqlite3.Connection) -> int:
    """Rows of a catalogue (``items``) that the person never decided, in plugins that were installed BEFORE this started (owner 2026-12-12): a row with ``default: true``
    that is not in the stored value goes on - once; after that it is the person's (a row they switch off is stored as a decided No). Except a row whose interface
    ANOTHER plugin of the car holds. A plugin that is switched off or restored is left alone. Returns the number of plugins changed."""
    changed = 0
    rows = conn.execute(
        "SELECT id, vehicle_id, manifest, settings FROM vehicle_addons WHERE kind = 'plugin' AND active = 1 ORDER BY id"
    ).fetchall()
    for row in rows:
        try:
            changed += _start_rows(conn, row["vehicle_id"], row["id"], json.loads(row["manifest"]), json.loads(row["settings"] or "{}"))
        except ValueError:
            continue
    return changed


MAX_PER_CAR = 200  # packages of one car in a backup; a longer list is refused (vehiclebackup), never cut
WAS_CONFIGURED = "was_configured"  # in the manifest of a restored entry that waits for its package: it was set up (``add`` reads it)
BARE_PLACE = "bare_place"  # in the manifest of a place that only keeps the history of removed values: installing into it is a new install


def restore_all(
    conn: sqlite3.Connection,
    vehicle_id: int,
    entries: list,
    token_ids: dict,
    passwords: dict | None = None,
    own: dict | None = None,
) -> dict[int, int]:
    """Integrations and plugins from a vehicle backup: settings and token come back, the package itself is not part of a backup.
    Everything starts OFF. When the same package is already installed on this system it is used at once (still off, to be switched on on purpose);
    otherwise the entry waits as 'missing' until the package is installed from a source (restoresetup.py does that when the person asked for it).
    ``own`` ({(package id, kind): row}) is what the car itself had installed before a replace: that comes before the install of another car.
    ``passwords`` ({package id: {setting: password}}) is what the secrets block of the backup held; they are stored sealed (vault.py).
    Returns {the number an entry had in the backup: its number here}."""
    from . import transform

    numbers: dict[int, int] = {}
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("addon_id"), str) or not ID.match(entry["addon_id"]):
            continue
        kind = entry.get("kind") if entry.get("kind") in KINDS else "plugin"
        said = entry.get("manifest")
        bare = bool(entry.get("bare")) or bool(
            isinstance(said, dict) and said.get(BARE_PLACE)
        )  # a place for the history of its values only: it waits and replaces nothing (also one that was backed up again)
        was = entry.get("status") == "configured" or bool(isinstance(said, dict) and said.get(WAS_CONFIGURED))
        try:
            manifest = read_stored(entry.get("manifest") or {"id": entry["addon_id"]})
        except AddonError:
            logging.getLogger(__name__).warning("Backup restore: the package %s could not be read and is left out", entry["addon_id"])
            continue
        manifest["kind"], manifest["id"] = kind, entry["addon_id"]
        if bare:
            manifest[BARE_PLACE] = True
        catalogs = {f["key"] for f in manifest.get("settings", []) if f.get("type") == "items"}  # (their value is a longer text)
        longer = {f["key"]: f["max_length"] for f in manifest.get("settings", []) if f.get("readonly")}  # (an output box)
        lists = {f["key"] for f in manifest.get("settings", []) if f.get("type") == "list"}  # (30 rows of long addresses)
        values = {
            k: str(v)[: item_rows.MAX_VALUE if k in catalogs or k in lists else longer.get(k, 4000)]
            for k, v in (entry.get("settings") or {}).items()
            if isinstance(k, str) and KEY.match(k) and isinstance(v, str | int | float)
        }
        have = (
            None
            if bare
            else (own or {}).get((entry["addon_id"], kind))
            or conn.execute(
                "SELECT manifest, source_id, pkg_sha FROM vehicle_addons WHERE addon_id = ? AND kind = ? AND status != 'missing' AND vehicle_id != ? ORDER BY id LIMIT 1",
                (entry["addon_id"], kind, vehicle_id),
            ).fetchone()
        )
        status = "missing"
        source_id = pkg_sha = None
        if have:
            manifest, source_id, pkg_sha = json.loads(have["manifest"]), have["source_id"], have["pkg_sha"]
            status = "configured" if values or was else "uploaded"
        elif was:
            manifest[WAS_CONFIGURED] = True
        returned = (passwords or {}).get(entry["addon_id"])
        if isinstance(returned, dict):  # the passwords of the backup, for the fields the package declares as passwords
            secret_keys = {f["key"] for f in manifest.get("settings", []) if f.get("type") == "password"}
            values.update({k: str(v)[:1000] for k, v in returned.items() if k in secret_keys and isinstance(v, str) and v})
            if status != "missing":
                status = "configured" if values else status
        source = entry.get("source") if isinstance(entry.get("source"), dict) else {}
        url = source.get("url") if isinstance(source.get("url"), str) else entry.get("source_url")
        url = url if isinstance(url, str) else None
        conn.execute(
            "INSERT OR IGNORE INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, status, settings, token_id, created_at, source_id, active, source_url, pkg_sha) "
            "VALUES(?,?,?,?,?,?,?,?,?,0,?,?)",
            (
                vehicle_id,
                kind,
                entry["addon_id"],
                json.dumps(manifest),
                status,
                json.dumps(_sealed(manifest, values)),
                token_ids.get(entry.get("token_id")),
                str(entry.get("created_at") or datetime.now(UTC).isoformat(timespec="seconds"))[:40],  # (the order of the cards)
                source_id,
                url,
                pkg_sha,
            ),
        )
        row = conn.execute(
            "SELECT id FROM vehicle_addons WHERE vehicle_id = ? AND addon_id = ?", (vehicle_id, entry["addon_id"])
        ).fetchone()
        if row and not bare:
            transform.save(conn, row["id"], entry.get("rules") or {})  # the person's conversions of the values it sends
            if status != "missing":  # its interfaces are its own again at once (a missing one takes them when it is installed)
                _take_claims(conn, vehicle_id, row["id"], manifest)
        if row and isinstance(entry.get("id"), int):
            numbers[entry["id"]] = row["id"]
    return numbers


def _newer_versions(conn: sqlite3.Connection, rows: list[sqlite3.Row]) -> dict[int, str]:
    """For installed packages that came from a source: the version that source offers now (by addon row id) - only one this Car Assistant can run."""
    from .sources import app_ok

    out: dict[int, str] = {}
    for r in rows:
        if r["source_id"] is None:  # installed without a source (a file, an older built-in offer): a source that offers it can update it
            offer = unlinked_offer(conn, r) if r["status"] != "missing" else None
            if offer:
                out[r["id"]] = offer["version"]
            continue
        found = conn.execute(
            "SELECT version, min_app FROM source_packages WHERE source_id = ? AND kind = ? AND pkg_id = ?",
            (r["source_id"], r["kind"], r["addon_id"]),
        ).fetchone()
        if found and app_ok(found["min_app"]):  # an update that asks for a newer Car Assistant is not shown until this one is new enough
            out[r["id"]] = found["version"]
    return out


def unlinked_offer(conn: sqlite3.Connection, r) -> sqlite3.Row | None:
    """For a package installed WITHOUT a source (a file, an older built-in offer): the newest version that any source of its list offers
    (``source_id``, ``version``, ``name`` of the source), or None. An update takes the package from there - and links it to that source."""
    from .sources import app_ok, version_key

    flag = "for_plugin" if r["kind"] == "plugin" else "for_integration"
    found = conn.execute(
        f"SELECT p.source_id, p.version, p.min_app, s.name FROM source_packages p JOIN sources s ON s.id = p.source_id "
        f"WHERE p.kind = ? AND p.pkg_id = ? AND s.{flag} = 1 AND p.version != ''",
        (r["kind"], r["addon_id"]),
    ).fetchall()
    return max((o for o in found if app_ok(o["min_app"])), key=lambda o: version_key(o["version"]), default=None)


def _need(conn: sqlite3.Connection, r: sqlite3.Row) -> dict:
    """What a restored entry still needs: install it from a source that offers it, or say which source has to be added first."""
    flag = "for_plugin" if r["kind"] == "plugin" else "for_integration"
    offer = conn.execute(
        f"SELECT p.source_id, s.name FROM source_packages p JOIN sources s ON s.id = p.source_id WHERE p.kind = ? AND p.pkg_id = ? AND s.{flag} = 1 "
        "ORDER BY (s.url = ?) DESC LIMIT 1",
        (r["kind"], r["addon_id"], r["source_url"] or ""),
    ).fetchone()
    if offer:
        return {"state": "offer", "source_id": offer["source_id"], "source": offer["name"]}
    url = r["source_url"]
    if url and conn.execute(f"SELECT 1 FROM sources WHERE url = ? AND {flag} = 1", (url,)).fetchone():
        return {"state": "update_sources", "url": url}  # the source is known, its list may be old
    return {"state": "add_source" if url else "upload", "url": url}


def _ui_state(row, manifest: dict, vals: dict, delivered: frozenset[str] = frozenset()) -> dict:
    """What the page needs to judge a ``when``: is the set-up done (finished, and every ``done_when`` holds), is there a token, the stored values.
    ``setup_open`` is true while a plugin WITH a ``setup`` still has to be set up (its main button says so)."""
    setup = manifest.get("setup") or {}
    types = {f["key"]: f["type"] for f in manifest.get("settings", []) if "key" in f}
    has_token = row["token_id"] is not None
    done = row["status"] == "configured" and when_holds(
        setup.get("done_when", []), setup_done=True, has_token=has_token, values=vals, types=types, delivered=delivered
    )
    return {
        "setup_done": done,
        "has_token": has_token,
        "values": vals,
        "types": types,
        "delivered": delivered,
        "setup_open": bool(setup) and not done,
        "settings_after": bool(setup.get("settings_after")),
    }


def list_for(conn: sqlite3.Connection, vehicle_id: int) -> list[dict]:
    """Every package installed for the car, ready for a page. One only: ``get`` / ``of_token`` - building all of them costs as much as there are."""
    return _built(conn, vehicle_id, conn.execute("SELECT * FROM vehicle_addons WHERE vehicle_id = ? ORDER BY id", (vehicle_id,)).fetchall())


def _built(conn: sqlite3.Connection, vehicle_id: int, rows: list[sqlite3.Row]) -> list[dict]:
    from .sources import is_newer

    if not rows:
        return []
    latest = _newer_versions(conn, rows)
    names = {r["id"]: r["name"] for r in conn.execute("SELECT id, name FROM sources")}
    out = []
    from . import config

    lang = config.language()
    held: dict | None = None  # who holds which interface on this car (claims.owners), read once and only when a setting offers interfaces
    handed: dict[int, frozenset[str]] = {}  # which files of a package the app handed out for this car, per plugin
    for d in conn.execute(
        "SELECT addon_pk, name FROM addon_deliveries WHERE addon_pk IN (SELECT id FROM vehicle_addons WHERE vehicle_id = ?)", (vehicle_id,)
    ):
        handed[d["addon_pk"]] = handed.get(d["addon_pk"], frozenset()) | {d["name"]}
    login_needed = {  # the installs whose login with an account has expired: the tile says "log in again"
        x["addon_pk"]
        for x in conn.execute(
            "SELECT l.addon_pk FROM connection_links l JOIN connections c ON c.id = l.connection_id WHERE c.state = 'login_required' "
            "AND l.addon_pk IN (SELECT id FROM vehicle_addons WHERE vehicle_id = ?)",
            (vehicle_id,),
        )
    }
    for r in rows:
        manifest = json.loads(r["manifest"])
        texts = (manifest.get("l10n") or {}).get(lang) or {}
        manifest = {
            **manifest,
            **{k: texts[k] for k in ("name", "description", "docs") if k in texts},
        }  # the package's own translation, when it has one
        manifest["settings"] = [
            {
                **f,
                **{
                    k: v
                    for k, v in ((f.get("l10n") or {}).get(lang) or {}).items()
                    if k in ("label", "help", "name_label", "value_label", "title", "confirm_off")
                },
            }
            for f in manifest.get("settings", [])
        ]
        for f in manifest["settings"]:
            if pop := f.get("popup"):
                f["popup"] = {
                    "text": ((pop.get("l10n") or {}).get(lang) or {}).get("text", pop["text"]),
                    "label": ((pop.get("l10n") or {}).get(lang) or {}).get("label", pop.get("label", "")),
                    "links": [{**x, "label": ((x.get("l10n") or {}).get(lang) or {}).get("label", x["label"])} for x in pop["links"]],
                }
        manifest = with_interface_menu(manifest, lang)  # a plugin that names what it sends gets the menu of those interfaces
        if manifest.get("buttons"):  # the labels of the free buttons in the language of the page
            manifest["buttons"] = [
                {**b, **{k: v for k, v in ((b.get("l10n") or {}).get(lang) or {}).items() if k in ("label", "confirm")}}
                for b in manifest["buttons"]
            ]
        for f in manifest["settings"]:
            if f.get("templates"):  # the ready-made rows of a list in the language of the page
                f["templates"] = [{**t, "label": ((t.get("l10n") or {}).get(lang) or {}).get("label", t["label"])} for t in f["templates"]]
            if (
                f["type"] == "items"
            ):  # a catalogue: its rows in the language of the page; a row whose interface another plugin holds is marked
                if held is None and item_rows.takes_interfaces(f):
                    from . import claims

                    held = claims.owners(conn, vehicle_id)
                f.update(item_rows.localize(f, lang, held, r["id"]))
            if f.get(
                "offers"
            ):  # an ``interfaces`` setting: its choices named in the language of the page; what ANOTHER plugin of the car holds is marked
                if held is None:
                    from . import claims

                    held = claims.owners(conn, vehicle_id)
                f["options"] = interface_options(f["offers"], lang, held, r["id"])
            elif f.get("options") and any(o.get("l10n") for o in f["options"]):  # the choices of a select in the language of the page
                f["options"] = [{**o, "label": ((o.get("l10n") or {}).get(lang) or {}).get("label", o["label"])} for o in f["options"]]
            if f.get("value_options"):  # the choices of the value cell
                f["value_options"] = [
                    {**o, "label": ((o.get("l10n") or {}).get(lang) or {}).get("label", o["label"])} for o in f["value_options"]
                ]
            if f.get("columns"):  # the names of the extra cells, too
                f["columns"] = [{**c, "label": ((c.get("l10n") or {}).get(lang) or {}).get("label", c["label"])} for c in f["columns"]]
        if manifest.get("setup") and manifest["setup"].get("title"):
            manifest["setup"] = {
                **manifest["setup"],
                "title": ((manifest["setup"].get("l10n") or {}).get(lang) or {}).get("title") or manifest["setup"]["title"],
            }
        offered = latest.get(r["id"], "")
        offer = (
            unlinked_offer(conn, r) if offered and r["source_id"] is None else None
        )  # where an update of a package without a source comes from
        need = _need(conn, r) if r["status"] == "missing" else None
        defaults = {f["key"]: f["default"] for f in manifest.get("settings", []) if "default" in f}
        secret = {f["key"] for f in manifest.get("settings", []) if f.get("type") == "password"}
        stored = {
            k: (vault.decrypt(v) if k in secret else v) for k, v in json.loads(r["settings"] or "{}").items()
        }  # passwords are encrypted at rest
        undecided = [f for f in manifest["settings"] if f.get("offers") and f["key"] not in stored and "default" not in f]
        if undecided:  # a plugin that was there before the menu: nothing is ticked, it sends as before - the page says so instead of "on from the start"
            from . import i18n

            old_help = i18n.translator(lang)("iface.menu_help_old")
            manifest["settings"] = [
                {**f, "help": old_help if f["key"] == MENU_KEY else f"{f.get('help', '')} {old_help}".strip()} if f in undecided else f
                for f in manifest["settings"]
            ]  # the own menu says it instead of "on from the start"; the help of an author stays and gets the note after it
        vals = {**defaults, **stored}
        state = _ui_state(r, manifest, vals, handed.get(r["id"], frozenset()))
        judge = {k: state[k] for k in ("setup_done", "has_token", "values", "types", "delivered")}
        flow_ids = [st["id"] for st in (manifest.get("setup") or {}).get("flow", [])]
        manifest["buttons"] = [
            {
                **b,
                "shown": when_holds(b.get("when", []), **judge),
                "dangerous": bool(b.get("command") and COMMANDS[b["command"]][0]),  # unlock, open the trunk ...: a page asks first
                "per_unit": b.get("command")
                in PER_UNIT,  # needs a control unit: not on the tile, the Security page offers it for each unit
                "session": b.get("command") in SESSION,  # belongs to the live connection of the Diagnosis tab: not on the tile either
                **({"step_n": flow_ids.index(b["step"]) + 1} if b.get("step") in flow_ids else {}),
            }
            for b in manifest.get("buttons", [])
        ]  # which of them show right now (their ``when``), and the number of the flow step a button opens
        manifest["downloads"] = [
            {
                **d,
                **{k: v for k, v in ((d.get("l10n") or {}).get(lang) or {}).items() if k in ("label", "note")},
                "shown": when_holds(d.get("when", []), **judge),
            }
            for d in manifest.get("downloads", [])
        ]  # the label and note in the language of the page, when the package brings them
        out.append(
            {
                **dict(r),
                "m": manifest,
                "vals": vals,
                "setup_open": state["setup_open"],
                "settings_shown": not (state["settings_after"] and state["setup_open"]),
                "has_token": state["has_token"],
                "needs_token": needs_token(manifest),
                "latest": offered,
                "has_update": is_newer(offered, manifest.get("version", "")),
                "source_name": names.get(r["source_id"]),
                "offer_source": offer["name"] if offer else None,
                "can_link": bool(offer)
                and r["status"] != "missing"
                and not is_newer(offered, manifest.get("version", ""))
                and not is_newer(
                    manifest.get("version", ""), offered
                ),  # the same version stands in a source: it can be linked without an update
                "login_needed": r["id"] in login_needed,
                "login_step": next(
                    (n for n, st in enumerate((manifest.get("setup") or {}).get("flow", []), 1) if st["type"] == "oauth"), 0
                ),
                "debug": connectors.plugin_debug(conn, vehicle_id, r["addon_id"]),
                "debug_state": connectors.plugin_debug_state(conn, vehicle_id, r["addon_id"]),
                "missing": r["status"] == "missing",
                "need": need,
            }
        )
    return out


def command_button(
    conn: sqlite3.Connection, vehicle_id: int, command: str, mode: str | None = None, installed: list[dict] | None = None
) -> dict | None:
    """The first RUNNING package of the car that has a button for a command of the standard vocabulary (the Security page asks for ``clear_faults``): ``{"addon": id,
    "button": id of the button}``, else ``None``. A button of a package that is switched off or whose condition (``when``) does not hold is not offered."""
    for a in list_for(conn, vehicle_id) if installed is None else installed:
        if not a.get("active"):
            continue
        for b in a["m"].get("buttons", []):
            if (
                b.get("command") == command
                and b.get("action")
                and b.get("shown", True)
                and (mode is None or (b.get("mode") or "full") == mode)
            ):
                return {"addon": a["id"], "button": b["id"]}
    return None


def get(conn: sqlite3.Connection, vehicle_id: int, addon_pk: int) -> dict | None:
    built = _built(
        conn, vehicle_id, conn.execute("SELECT * FROM vehicle_addons WHERE vehicle_id = ? AND id = ?", (vehicle_id, addon_pk)).fetchall()
    )
    return built[0] if built else None


def of_token(conn: sqlite3.Connection, vehicle_id: int, token_id: int | None) -> dict | None:
    """The package of this car a Plugin API token belongs to. No token id finds nothing (``= NULL`` is never true: an install without a token stays out)."""
    built = _built(
        conn,
        vehicle_id,
        conn.execute(
            "SELECT * FROM vehicle_addons WHERE vehicle_id = ? AND token_id = ? ORDER BY id LIMIT 1", (vehicle_id, token_id)
        ).fetchall(),
    )
    return built[0] if built else None


LIST_ROWS = 30


def _row_text(value, limit: int) -> str:
    return " ".join(str(value or "").replace("|", " ").split())[:limit]


LIST_COLUMNS = 3  # extra cells next to the name and the value
LIST_CELL_MAX = 500  # the longest a cell (or the value) of a row may be set to; a text longer than its limit is refused, never cut quietly
LIST_COLUMN_KEY = re.compile(r"[a-z][a-z0-9_]{0,19}")
LIST_COLUMN_RESERVED = {"name", "value", "label", "l10n"}


LIST_COLUMN_TYPES = ("text", "number", "date", "select")
VALUE_FORMATS = (
    "datetime",
    "date",
)  # a ``value`` holding a time (ISO text, UTC when it has no zone) is shown in the system's zone and writing
VALUE_LEVELS = ("ok", "warn", "bad")  # the coloured dot in front of a ``value``: green, amber, red


def _value_states(raw) -> dict:
    """``{"ok": ["connected"], "warn": ["waiting"], "bad": ["error"]}``: which texts of a ``value`` get which dot (up to 8 texts for each level)."""
    out: dict[str, list[str]] = {}
    if isinstance(raw, dict):
        for level in VALUE_LEVELS:
            texts = [_show_text(v) for v in raw.get(level, [])[:8]] if isinstance(raw.get(level), list) else []
            texts = [t for t in texts if t]
            if texts:
                out[level] = texts
    return out


def _list_columns(raw) -> list[dict]:
    """The extra cells of a ``list`` row: ``[{"key", "label", "max", "type", "options", "l10n": {"de": {"label"}}}]``, at most 3; a column that is not
    usable (no key, a key twice or taken, no list) is left out. ``type`` is ``text`` (the default), ``number``, ``date`` (``YYYY-MM-DD``) or
    ``select`` (with ``options``, like a choice setting)."""
    out: list[dict] = []
    for c in raw[:10] if isinstance(raw, list) else []:
        if len(out) == LIST_COLUMNS:
            break
        key = c.get("key") if isinstance(c, dict) else None
        if (
            not isinstance(key, str)
            or not LIST_COLUMN_KEY.fullmatch(key)
            or key in LIST_COLUMN_RESERVED
            or any(o["key"] == key for o in out)
        ):
            continue
        limit = c.get("max")
        col = {
            "key": key,
            "label": _text(c, "label", 40) or key,
            "max": limit if isinstance(limit, int) and not isinstance(limit, bool) and 1 <= limit <= LIST_CELL_MAX else 120,
        }
        kind = c.get("type") if c.get("type") in LIST_COLUMN_TYPES else "text"  # a cell that is a number, a date or one of a few choices
        if kind == "select":
            options = _options(c)
            if options:
                col["options"] = options
            else:
                kind = "text"  # a choice without options is a text
        if kind != "text":
            col["type"] = kind
        if _l10n(c.get("l10n"), {"label": 40}):
            col["l10n"] = _l10n(c.get("l10n"), {"label": 40})
        out.append(col)
    return out


def _cells(row: dict, columns: list[dict] | tuple = (), value_max: int = 200) -> list[str]:
    """The cells of a row given as a dict in the order of the line: name, value, then the extra columns (each cut to its length)."""
    return [
        _row_text(row.get("name"), 80),
        _row_text(row.get("value"), value_max),
        *[_row_text(row.get(c["key"]), c["max"]) for c in columns],
    ]


def _list_default(rows: list, columns: list[dict] | tuple = (), value_max: int = 200) -> str:
    """``[{"name", "value", <column>...}, ...]`` as the stored lines ``name | value | ...`` (at most 30; an empty row is dropped)."""
    lines = []
    for r in rows[:LIST_ROWS]:
        cells = _cells(r, columns, value_max) if isinstance(r, dict) else []
        if any(cells):
            lines.append(" | ".join(cells))
    return "\n".join(lines)


def _list_templates(raw, columns: list[dict] | tuple = (), value_max: int = 200) -> list[dict]:
    """The ready-made rows of a ``list``: ``[{"label", "name", "value", <column>..., "l10n": {"de": {"label"}}}]``, at most 30.
    ``cells`` holds the extra cells in the order of the columns."""
    out = []
    for t in raw[:LIST_ROWS] if isinstance(raw, list) else []:
        if not isinstance(t, dict) or not any(_cells(t, columns, value_max)):
            continue
        item = {
            "label": _text(t, "label", 60) or _row_text(t.get("name"), 80),
            "name": _row_text(t.get("name"), 80),
            "value": _row_text(t.get("value"), value_max),
        }
        if columns:
            item["cells"] = _cells(t, columns, value_max)[2:]
        if _l10n(t.get("l10n"), {"label": 60}):
            item["l10n"] = _l10n(t.get("l10n"), {"label": 60})
        out.append(item)
    return out


def split_line(line: str, columns: list[dict] | tuple = ()) -> list[str]:
    """One stored line ``name | value | <column>...`` as its cells (always 2 + the number of columns; the value takes the rest of a line
    when the list has no columns)."""
    parts = [c.strip() for c in line.split("|", 1 + len(columns))]
    return parts + [""] * (2 + len(columns) - len(parts))


def list_rows(value: str, columns: list[dict] | tuple = ()) -> list[dict]:
    """The rows of a ``list`` setting (stored as lines ``name | value | ...``) as ``[{"name", "value", <column>...}]``."""
    rows = []
    for line in (value or "").splitlines():
        cells = split_line(line, columns)
        if any(cells):
            rows.append({"name": cells[0], "value": cells[1], **{c["key"]: cells[2 + n] for n, c in enumerate(columns)}})
    return rows[:LIST_ROWS]


def typed_rows(rows: list[dict], columns: list[dict] | tuple = ()) -> list[dict]:
    """What a service gets of the rows: the cells of a ``number`` column as numbers (empty: ``null``), everything else as text."""
    numbers = [c["key"] for c in columns if c.get("type") == "number"]
    if not numbers:
        return rows
    out = []
    for row in rows:
        row = dict(row)
        for k in numbers:
            try:
                n = float(str(row.get(k, "")).replace(",", "."))
                row[k] = int(n) if n == int(n) else n
            except (ValueError, OverflowError):
                row[k] = None
        out.append(row)
    return out


def _form_cells(key: str, form: dict, i: int, columns: list[dict] | tuple) -> list[str]:
    """The cells of row ``i`` as typed (tidied, not cut): fields ``<key>__<i>n``, ``__<i>v`` and ``__<i>c<j>``."""
    suffixes = ["n", "v", *[f"c{j}" for j in range(len(columns))]]
    return [" ".join(str(form.get(f"{key}__{i}{sfx}") or "").replace("|", " ").split()) for sfx in suffixes]


def _list_from_form(key: str, form: dict, columns: list[dict] | tuple = (), value_max: int = 200) -> str:
    """The rows of the page as the stored lines ``name | value | ...`` (a row of empty cells is dropped)."""
    limits = [80, value_max, *[c["max"] for c in columns]]
    lines = []
    for i in range(LIST_ROWS):
        cells = [cell[:limit] for cell, limit in zip(_form_cells(key, form, i, columns), limits, strict=True)]
        for j, c in enumerate(columns):
            if c.get("type") == "number" and _cell_fits(cells[2 + j], c):
                cells[2 + j] = cells[2 + j].strip().replace(",", ".")  # 3,5 is stored as 3.5
        if any(cells):
            lines.append(" | ".join(cells))
    return "\n".join(lines)


def list_too_long(key: str, form: dict, columns: list[dict] | tuple = (), value_max: int = 200) -> bool:
    """Is a cell of the list longer than its limit? The page stops typing at the limit; this catches a request that did not come from the page.
    Such a list is refused with a message - an address cut in the middle would lead nowhere."""
    limits = [80, value_max, *[c["max"] for c in columns]]
    return any(len(cell) > limit for i in range(LIST_ROWS) for cell, limit in zip(_form_cells(key, form, i, columns), limits, strict=True))


def _cell_fits(cell: str, column: dict) -> bool:
    """Does a filled cell fit the type of its column (``number``, ``date``, ``select``)? An empty cell always does."""
    cell = cell.strip()
    kind = column.get("type", "text")
    if not cell or kind == "text":
        return True
    if kind == "number":
        try:
            float(cell.replace(",", "."))
        except ValueError:
            return False
        return True
    if kind == "date":
        return bool(DATE.fullmatch(cell))
    return cell in {o["value"] for o in column.get("options", [])}


cell_fits = _cell_fits  # the page asks the same question for a cell it is about to draw


def list_cells_fit(key: str, form: dict, columns: list[dict] | tuple = (), value_options: list[dict] | tuple = (), old: str = "") -> bool:
    """Do all cells of the list fit their columns (and the choices of the value cell)? The page offers the right input for each type; this catches a
    request that did not come from it. A cell that does not fit but is **stored already** (an old value) is let through: it is kept, never refused and
    never dropped quietly - the person chooses a new one when it suits."""
    typed = [(2 + j, c) for j, c in enumerate(columns) if c.get("type")]
    if value_options:
        typed.append((1, {"type": "select", "options": list(value_options)}))
    if not typed:
        return True
    stored = [split_line(line, columns) for line in (old or "").splitlines()]
    kept = {pos: {cells[pos].strip() for cells in stored} for pos, _ in typed}
    return all(
        _cell_fits(cells[pos], c) or cells[pos].strip() in kept[pos]
        for i in range(LIST_ROWS)
        for cells in [_form_cells(key, form, i, columns)]
        for pos, c in typed
    )


HEX_COLOR = re.compile(r"#[0-9a-fA-F]{6}")
TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d")
DATE = re.compile(r"\d{4}-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])")
EMAIL = re.compile(r"[^@\s]{1,64}@[^@\s]{1,200}\.[^@\s]{2,24}")
URL = re.compile(r"https?://[^\s<>\"']{3,300}")


def _picked(key: str, field: dict, form: dict) -> list[str]:
    """The ticked boxes of a ``multiselect`` (they are named ``<key>__<value>``), in the order of the options."""
    return [o["value"] for o in field.get("options", []) if form.get(f"{key}__{o['value']}")]


def _number(raw: str, f: dict) -> str | None:
    try:
        number = float(raw.replace(",", "."))
    except ValueError:
        return None
    low, high = f.get("min"), f.get("max")
    return str(min(high if high is not None else number, max(low if low is not None else number, number)))


def taken_by_other_lists(manifest: dict, values: dict, key: str, form: dict) -> dict[str, str]:
    """``{interface: name of the list}`` of what the OTHER lists (settings of the type ``items``) of this package fill. A list that is not shown
    (``show_if``, looked at in ``form``) fills nothing."""
    out: dict[str, str] = {}
    heading = ""  # (a list without a label of its own stands under the heading before it)
    drawn_in = {f.get("include") for f in manifest.get("settings", [])}  # (such a list has no place of its own: its row is named)
    for f in manifest.get("settings", []):
        if f["type"] in ("section", "tab"):
            heading = f.get("label", "") if f["type"] == "section" else ""
        if f["type"] != "items" or f["key"] == key or not _is_shown(f, manifest, form):
            continue
        title = "" if f["key"] in drawn_in else f.get("label", "").replace("\u200b", "").strip() or heading
        for (_row, name), row_label in item_rows.filled_here(f, values.get(f["key"])).items():
            out.setdefault(name, title or row_label)
    return out


def _as_form(manifest: dict, values: dict) -> dict:
    """Stored settings as the form that would send them, for a ``show_if``."""
    form: dict = {}
    for f in manifest.get("settings", []):
        value = values.get(f["key"])
        if f["type"] == "bool":
            if str(value) == "1":
                form[f["key"]] = "1"
        elif f["type"] == "multiselect":
            form.update({f"{f['key']}__{x}": "1" for x in str(value or "").split(",") if x})
        elif isinstance(value, str):
            form[f["key"]] = value
    return form


def mark_rows(manifest: dict, shown: dict, saved: dict, filled: dict[str, str]) -> None:
    """What the settings page needs beside each list of rows: what the other lists fill, what is stored (a field written once stays) and what other
    plugins send already. Written into the fields of this request's copy of the manifest."""
    form = _as_form(manifest, shown)
    for f in manifest.get("settings", []):
        if f["type"] == "items":
            f["elsewhere"] = taken_by_other_lists(manifest, shown, f["key"], form)
            f["saved"] = saved.get(f["key"]) or ""
            f["filled"] = filled


def mark_rows_for(addon: dict, vehicle_id: int, shown: dict | None) -> None:
    """``mark_rows`` for a page that draws the settings of ``addon`` - the settings page, the set-up guide, a step of a set-up. Nothing to do without a list of
    rows. ``shown`` = the values of the page; what it does not hold is taken from the stored ones."""
    if not any(f["type"] == "items" for f in addon["m"].get("settings", [])):
        return
    from . import db, rawdata

    with db.tx() as conn:
        filled = rawdata.filled(conn, vehicle_id, addon["id"])
    stored = addon.get("vals") or {}
    mark_rows(addon["m"], {**stored, **(shown or {})}, stored, filled)


def check_settings(manifest: dict, form: dict, old: dict, taken: dict[str, str] | None = None, full: dict | None = None) -> dict[str, str]:
    """What is wrong with the entered settings: ``{key: i18n error key}`` (empty = fine). Nothing is saved while this is not empty.
    ``taken`` = the interfaces another plugin of the car holds (``interfaces_taken``): none of them may be chosen in a setting of the type ``interfaces``.
    ``full`` = the whole manifest, when ``manifest`` is only a part of it (a step of a set-up, a service writing): every list of rows counts."""
    errors: dict[str, str] = {}
    whole = full or manifest
    lists = {  # every list of rows as it would be saved: one channel is not filled by two of them
        f["key"]: item_rows.dump(item_rows.from_form(f, form, old.get(f["key"])))
        if form.get(f"{f['key']}__items")
        else old.get(f["key"], "")
        for f in whole["settings"]
        if f["type"] == "items"
    }
    for f in manifest["settings"]:
        key, kind = f["key"], f["type"]
        if (
            kind == "list"
            and f.get("min_rows")
            and _is_shown(f, manifest, form)
            and len(list_rows(_list_from_form(key, form, f.get("columns", ()), f.get("value_max", 200)))) < f["min_rows"]
        ):
            errors[key] = "err.min_rows"
        if kind == "list" and _is_shown(f, manifest, form) and list_too_long(key, form, f.get("columns", ()), f.get("value_max", 200)):
            errors[key] = "err.cell_long"
        elif (
            kind == "list"
            and _is_shown(f, manifest, form)
            and not list_cells_fit(key, form, f.get("columns", ()), f.get("value_options", ()), old.get(key) or "")
        ):
            errors[key] = "err.cell_type"
        if kind == "items":
            if form.get(f"{key}__items") and _is_shown(f, manifest, form):
                value = item_rows.parse(lists[key])
                if len(lists[key]) > item_rows.MAX_VALUE:
                    errors[key] = "err.items_big"
                elif item_rows.problems(f, value, taken, taken_by_other_lists(whole, lists, key, form), old.get(key)):
                    errors[key] = "err.items"  # the page marks the fields (items.view with the problems)
            continue
        if kind in NO_VALUE or kind in ("bool", "list", "value"):
            continue
        shown = _is_shown(f, manifest, form)
        if not shown:
            continue
        if kind == "multiselect":
            if taken and f.get("offers") and any(x in taken for x in _picked(key, f, form)):
                errors[key] = (
                    "err.interface_taken"  # an interface ANOTHER plugin of the car holds cannot be chosen (the page shows it locked)
                )
            continue
        raw = str(form.get(key) or "").strip()
        if not raw:
            if f.get("required") and not (kind == "password" and old.get(key)):
                errors[key] = "err.required"
            continue
        if kind in ("number", "slider") and _number(raw, f) is None:
            errors[key] = "err.number"
        elif kind == "url" and not URL.fullmatch(raw):
            errors[key] = "err.url"
        elif kind == "email" and not EMAIL.fullmatch(raw):
            errors[key] = "err.email"
        elif kind == "time" and not TIME.fullmatch(raw):
            errors[key] = "err.time"
        elif kind == "date" and not DATE.fullmatch(raw):
            errors[key] = "err.date"
        elif kind == "color" and not HEX_COLOR.fullmatch(raw):
            errors[key] = "err.color"
        elif kind in ("select", "radio") and raw not in {o["value"] for o in f.get("options", [])}:
            errors[key] = "err.choice"
    return errors


def show_if_holds(cond: dict, settings: dict, form: dict) -> bool:
    """Does a cleaned condition (``clean_show_if``) hold for this form? ``settings`` = the package's settings by key. A test of a setting that does not
    exist holds (the setting is then shown - a typo must never hide something)."""
    if "all" in cond:
        return all(show_if_holds(c, settings, form) for c in cond["all"])
    if "any" in cond:
        return any(show_if_holds(c, settings, form) for c in cond["any"])
    other = settings.get(cond["key"])
    if other is None:
        return True
    if other["type"] == "bool":
        picked = ["1" if form.get(other["key"]) else "0"]
    elif other["type"] == "multiselect":
        picked = _picked(other["key"], other, form)
    else:
        picked = [str(form.get(other["key"]) or "").strip()]
    current = ",".join(picked)  # the whole value (for a multiselect: the ticked boxes, joined)
    if "equals" in cond:
        return current == cond["equals"]
    if "not" in cond:
        return current != cond["not"]
    if "in" in cond:
        return any(p in cond["in"] for p in picked)
    if "not_in" in cond:
        return not any(p in cond["not_in"] for p in picked)
    return cond["has"] in picked


def _is_shown(f: dict, manifest: dict, form: dict) -> bool:
    cond = f.get("show_if")
    return not cond or show_if_holds(cond, {x["key"]: x for x in manifest["settings"]}, form)


def clean_settings(manifest: dict, form: dict, old: dict) -> dict:
    values = {}
    row_ids = item_rows.stored_ids(manifest["settings"], old)
    for f in manifest["settings"]:
        key, kind = f["key"], f["type"]
        if kind in NO_VALUE:
            continue
        raw = (form.get(key) or "").strip()[: 200 if kind != "textarea" else 1000]
        if kind == "value" or f.get("readonly"):
            values[key] = old.get(key, "")  # shown for information: only the service sets it
        elif kind == "list":
            values[key] = _list_from_form(key, form, f.get("columns", ()), f.get("value_max", 200))
        elif kind == "bool":
            values[key] = "1" if form.get(key) else "0"
        elif kind == "multiselect":
            values[key] = ",".join(_picked(key, f, form))
        elif kind == "items":  # one JSON text; a form that does not carry the catalogue (no marker) leaves the stored value alone
            values[key] = (
                item_rows.dump(item_rows.from_form(f, form, old.get(key), elsewhere=row_ids))
                if form.get(f"{key}__items")
                else old.get(key, "")
            )
        elif kind == "password" and not raw:
            values[key] = old.get(key, "")  # blank = keep the stored secret
        elif kind in ("select", "radio"):
            values[key] = raw if raw in {o["value"] for o in f.get("options", [])} else old.get(key, "")
        elif kind in ("number", "slider"):
            values[key] = (_number(raw, f) or old.get(key, "")) if raw else ""
        elif kind == "url":
            values[key] = raw if URL.fullmatch(raw) else ("" if not raw else old.get(key, ""))
        elif kind == "email":
            values[key] = raw if EMAIL.fullmatch(raw) else ("" if not raw else old.get(key, ""))
        elif kind == "time":
            values[key] = raw if TIME.fullmatch(raw) else ("" if not raw else old.get(key, ""))
        elif kind == "date":
            values[key] = raw if DATE.fullmatch(raw) else ("" if not raw else old.get(key, ""))
        elif kind == "color":
            values[key] = raw.lower() if HEX_COLOR.fullmatch(raw) else ("" if not raw else old.get(key, ""))
        else:
            values[key] = raw
    return values


def typed_settings(manifest: dict, values: dict) -> dict:
    """The settings as a service gets them (settings.json): numbers as numbers, switches as true / false, a multiselect and a list as lists, a catalogue (``items``) as an object."""
    out: dict = {}
    for f in manifest.get("settings", []):
        key, kind, raw = f["key"], f["type"], values.get(f["key"], "")
        if kind in NO_VALUE:
            continue
        if kind == "bool":
            out[key] = raw == "1"
        elif kind in ("number", "slider"):
            try:
                number = float(raw)
                out[key] = int(number) if number == int(number) else number
            except ValueError:
                out[key] = None
        elif kind == "multiselect":
            out[key] = [x for x in raw.split(",") if x]
        elif kind == "items":
            out[key] = item_rows.parse(raw)  # an object: {"<row id>": {"on": true, ...}, "_custom": [...]}
        elif kind == "list":
            out[key] = typed_rows(list_rows(raw, f.get("columns", ())), f.get("columns", ()))
        else:
            out[key] = raw
    return out


def _sealed(manifest: dict, values: dict) -> dict:
    """The settings as they are stored: the passwords encrypted (vault.py)."""
    secret = {f["key"] for f in manifest.get("settings", []) if f.get("type") == "password"}
    return {k: (vault.encrypt(v) if k in secret else v) for k, v in values.items()}


def settings_tabs(fields: list[dict], bad: set[str] | frozenset[str] = frozenset()) -> list[dict]:
    """The settings split into the tabs the package asked for (``{"type": "tab", "id", "label", "icon"}``): every setting belongs to the tab before it;
    what comes before the first tab forms the tab "General" (``implicit``). A package without two or more tabs gets ``[]``: its page stays one list.
    ``bad`` = keys with an error: their tab is marked (``err``) and shown first."""
    groups: list[dict] = []
    lead: list[dict] = []
    for f in fields:
        if f["type"] == "tab":
            groups.append(
                {
                    "id": f["id"],
                    "label": f["label"],
                    "icon": f.get("icon", ""),
                    "fields": [],
                    "implicit": False,
                    "columns": f.get("cols", 1),
                    "single": f.get("cols") == 1,
                    "read": False,
                    "help": f.get("help", ""),  # the info tile at the top of the tab
                    "title": f.get("title", ""),
                    "cards": f.get("cards") is True,
                }
            )
        elif groups:
            groups[-1]["fields"].append(f)
        else:
            lead.append(f)
    if not groups:
        return []
    for g in groups:
        if g.get("cards"):  # cut before every section
            parts: list[list[dict]] = [[]]
            for f in g["fields"]:
                if f["type"] == "section" and parts[-1]:
                    parts.append([])
                parts[-1].append(f)
            g["parts"] = parts
    for g in groups:  # a tab with lines to read only: no heading "Settings" and no Save button there
        g["read"] = bool(g["fields"]) and all(f["type"] in ("value", "info", "section") for f in g["fields"])
    if lead:
        ids = {g["id"] for g in groups}
        groups.insert(
            0,
            {
                "id": "general" if "general" not in ids else "_general",
                "label": "",
                "icon": "",
                "fields": lead,
                "implicit": True,
                "title": "",
                "columns": 1,
                "single": False,
                "read": all(f["type"] in ("value", "info", "section") for f in lead),
            },
        )
    if len(groups) < 2:
        return []
    groups[0]["label"] = (
        ""  # the first tab is always the app's own *General* (login, token, files, uninstall belong there), whatever it was called
    )
    for g in groups:
        g["err"] = any(f["key"] in bad or (f.get("joined") or {}).get("key") in bad for f in g["fields"])
    return groups


def guide_keys(addon: dict) -> set[str] | None:
    """The settings the set-up guide shows, when the package lists them per step (``setup.steps[].settings``); None = it lists none: the guide shows all."""
    steps = ((addon.get("m") or {}).get("setup") or {}).get("steps") or []
    listed = [s["settings"] for s in steps if s.get("settings") is not None]
    return {k for keys in listed for k in keys} if listed else None


def guide_manifest(addon: dict, keys: set[str] | None) -> dict:
    """The manifest as the guide sees it: only the listed settings (all when ``keys`` is None)."""
    m = addon["m"]
    return m if keys is None else {**m, "settings": [f for f in m.get("settings", []) if f["key"] in keys]}


def guide_form(addon: dict, form: dict, keys: set[str] | None) -> dict:
    """The form as it is judged by ``show_if``: what was typed for the listed settings, the stored value for the others (they are not in the page)."""
    if keys is None:
        return form
    merged = dict(form)
    for f in addon["m"].get("settings", []):
        if f["key"] in keys or f["type"] in NO_VALUE:
            continue
        stored = addon["vals"].get(f["key"], "")
        if f["type"] == "bool":
            if stored == "1":
                merged[f["key"]] = "1"
        elif stored not in ("", None):
            merged[f["key"]] = stored
    return merged


def _check_tokenless(
    service: dict, conn_file: dict | None, bundles: list[dict], tiles: list[dict], fields: list[dict], setup: dict | None = None
) -> None:
    """``service.token: false`` (a plugin with a service that has NO token and no Plugin API): refuse what only works with a token - a connection file with
    ``{token}``, a bundle that carries it, a public route that checks it (``token_header``), tiles (the plugin fills them through the API), settings the
    service writes itself (``value`` fields, ``service_writable``, display lines in the rows of an ``items`` setting) and a guide step that shows the token. A promise the package cannot keep is refused when it is read, never dropped quietly."""
    if (
        (conn_file and "{token}" in conn_file["template"])
        or any(b.get("connection_file_to") for b in bundles)
        or any(r.get("token_header") for r in service.get("routes", []))
        or tiles
        or any(f.get("type") == "value" or f.get("service_writable") for f in fields)
        or line_keys({"settings": fields})  # a display line of a row (items.py) is written by the service too
        or any(st.get("type") == "token" for st in (setup or {}).get("flow", []))  # a guide that asks for the token
    ):
        raise AddonError("addon.err_service_token")


def needs_token(manifest: dict) -> bool:
    """Does the plugin use a token at all? A plugin with a service does (the service reports with it) unless it says ``service.token: false``. Without a service it does not when its
    connection file has no ``{token}`` (a file with only settings, nothing secret) or when it says so (``setup.token: false``): then the guide leaves the
    token part out, no token is made and the page shows no token card."""
    if manifest.get("connector") or manifest.get("bridge"):
        return False  # the app itself delivers what a connector / a bridge reads: nobody calls the Plugin API
    if manifest.get("service"):
        return manifest["service"].get("token") is not False  # ``service.token: false``: a service without a token (docs/plugins.md)
    if (manifest.get("setup") or {}).get("token") is False:
        return False
    cfile = manifest.get("connection_file")
    return not cfile or "{token}" in cfile["template"]


def file_has_secret(manifest: dict) -> bool:
    """Does the connection file carry the token (``{token}`` in its template)? Then it is only handed out with the token."""
    cfile = manifest.get("connection_file")
    return bool(cfile) and "{token}" in cfile["template"]


def settings_hash(manifest: dict, values: dict) -> str:
    """A short fingerprint of the settings a package is built from (everything a person typed; what the service reports is left out): it tells whether
    the settings changed since a package was handed out."""
    import hashlib

    types = {f["key"]: f["type"] for f in manifest.get("settings", []) if "key" in f}
    kept = {k: v for k, v in sorted(values.items()) if types.get(k, "text") != "value"}
    return hashlib.sha256(json.dumps(kept, sort_keys=True).encode()).hexdigest()[:16]


def token_by_guide(manifest: dict) -> bool:
    """A plugin with a set-up guide AND a connection file gets its token ONLY by the choice in step 2 (new / existing / kept): nothing makes one before
    (not the installation, not the start of its service, not saving the settings)."""
    return bool(manifest.get("setup") and manifest.get("connection_file")) and needs_token(manifest)


def set_up(conn: sqlite3.Connection, vehicle_id: int, addon: dict, form: dict, only: set[str] | None = None) -> str | None:
    """Mark as configured, save settings; a plugin gets its connection token (returned once)."""
    token = None
    token_id = addon["token_id"]
    # a plugin without service and without connection file gets its token here; a plugin with a connection file gets one ONLY by the explicit choice in
    # step 2 of the guide (new_token / adopt), never by saving settings; a service without connection file makes its own (pluginsvc.py)
    if (
        addon["kind"] == "plugin"
        and token_id is None
        and not token_by_guide(addon["m"])
        and needs_token(addon["m"])
        and (not addon["m"].get("service") or addon["m"].get("connection_file"))
    ):
        token = connectors.create_token(conn, f"{addon['m']['name']}", vehicle_id)
        token_id = conn.execute("SELECT id FROM api_tokens ORDER BY id DESC LIMIT 1").fetchone()["id"]
        connectors.remember(conn, token_id, token)  # every plugin token: an administrator can read it again on the tab *General*
    values = _guide_values(addon, form, only)
    conn.execute(
        "UPDATE vehicle_addons SET status = 'configured', settings = ?, token_id = ? WHERE id = ?",
        (json.dumps(_sealed(addon["m"], values)), token_id, addon["id"]),
    )
    _sync_chosen(conn, addon, values)
    _forget_rows(conn, addon, addon.get("vals"), values)
    return token


def _forget_rows(conn: sqlite3.Connection, addon: dict, before: dict | None, after: dict) -> None:
    """Own rows that the person deleted (or gave another id): what the plugin parked for them goes with them."""
    from . import rowsio

    gone = rowsio.all_ids(addon["m"], before)[1] - rowsio.all_ids(addon["m"], after)[1]
    rowsio.forget_signals(conn, addon, gone)
    dropped = rowsio.own_channels(addon["m"], before) - rowsio.own_channels(addon["m"], after) - set(wanted_claims(addon["m"], after))
    rowsio.forget_rules(
        conn, addon, dropped
    )  # the conversion written in a row goes with the row (or with the channel it was moved away from)


def reset_settings(conn: sqlite3.Connection, addon: dict) -> None:
    """Every setting of one install back to what the package brings (the delete window of the log page): settings, conversions and the own rows go, with
    what the own rows delivered; the token stays. The rows and interfaces the package switches on by itself are on again, as on a new install. Only what
    is no longer claimed after that is given up, with its traces and last values (forget.py) - a bridge keeps what it binds (ha_bindings)."""
    from . import claims, forget, rowsio

    vehicle_id, pk = addon["vehicle_id"], addon["id"]
    before = set(claims.held_by(conn, vehicle_id, pk))
    rowsio.forget_signals(conn, addon, rowsio.all_ids(addon["m"], addon.get("vals"))[1])
    conn.execute("UPDATE vehicle_addons SET settings = '{}', rules = NULL WHERE id = ?", (pk,))
    _take_claims(conn, vehicle_id, pk, addon["m"], fresh=True)
    after = set(claims.held_by(conn, vehicle_id, pk))  # only now: the default rows are on again
    if before - after:
        forget.channels(conn, vehicle_id, addon["addon_id"], pk, before - after, after)


def _sync_chosen(conn: sqlite3.Connection, addon: dict, values: dict) -> None:
    """What the person chose in a setting of the type ``interfaces`` is TAKEN for the plugin on this car (claims.py), together with its fixed ``claims``;
    what was ticked off is free again at once. A package without such a setting, and a bridge (it takes what is bound), are left alone."""
    m = addon["m"]
    if (
        addon["kind"] != "plugin"
        or m.get("bridge")
        or not any(f.get("offers") or item_rows.takes_interfaces(f) for f in m.get("settings", []))
    ):
        return
    _claim(conn, addon["vehicle_id"], addon["id"], addon["addon_id"], wanted_claims(m, values))


def _claim(conn: sqlite3.Connection, vehicle_id: int, pk: int, addon_id: str, wanted: list[str]) -> None:
    """``claims.register``; what the install gives up by it takes its traces and last values along (forget.py)."""
    from . import claims, forget

    before = set(claims.held_by(conn, vehicle_id, pk))
    claims.register(conn, vehicle_id, pk, wanted)
    after = set(claims.held_by(conn, vehicle_id, pk))
    if before - after:
        forget.channels(conn, vehicle_id, addon_id, pk, before - after, after)


def save_flow_values(conn: sqlite3.Connection, addon: dict, form: dict, keys: set[str]) -> None:
    """A step of the set-up flow saves the settings it showed (and only those); the plugin is NOT marked as configured by it - the last step does that."""
    new = _guide_values(addon, form, keys)
    conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(_sealed(addon["m"], new)), addon["id"]))
    _sync_chosen(conn, addon, new)


def writable_keys(addon: dict) -> set[str]:
    """The settings the plugin's service may change itself: the ones marked ``service_writable`` and every ``value``."""
    return {f["key"] for f in addon["m"].get("settings", []) if f.get("service_writable") or f["type"] == "value"}


def service_settings(addon: dict) -> dict:
    """The settings as the service reads them over the API: typed, passwords never (``"***"`` when set, "" when not)."""
    out = typed_settings(addon["m"], addon["vals"])
    for f in addon["m"].get("settings", []):
        if f["type"] == "password" and f["key"] in out:
            out[f["key"]] = "***" if addon["vals"].get(f["key"]) else ""
    return out


class SettingError(ValueError):
    def __init__(self, code: str, message: str, fields: dict[str, str] | None = None):
        super().__init__(message)
        self.code, self.fields = code, fields or {}


def service_set(conn: sqlite3.Connection, addon: dict, changes: dict) -> list[str]:
    """The service changes some of its own settings: only writable keys, checked like the form, nothing is stored when one is wrong. Returns the keys."""
    return service_set_diff(conn, addon, changes)[0]


def service_set_diff(conn: sqlite3.Connection, addon: dict, changes: dict) -> tuple[list[str], bool]:
    """Like ``service_set``, and says whether anything DIFFERS from what is stored: ``(keys, differs)``. A write that changes nothing stores nothing
    (no UPDATE), so that the caller can stay silent (no log line, no refresh of open pages)."""
    if not isinstance(changes, dict) or not changes:
        raise SettingError("invalid_body", "'values' must be an object with the settings to change.")
    allowed = writable_keys(addon)
    fields = {f["key"]: f for f in addon["m"]["settings"]}
    lines = {  # ``<setting>.<row id>.<field>``: a display line of a row of an items setting
        k: v
        for k, v in changes.items()
        if isinstance(k, str) and k.count(".") == 2 and fields.get(k.split(".")[0], {}).get("type") == "items"
    }
    changes = {k: v for k, v in changes.items() if k not in lines}
    refused = sorted(k for k in changes if k not in allowed)
    if refused:
        shown = sorted(allowed | set(line_keys(addon["m"])))
        raise SettingError("not_writable", f"The service may not change: {', '.join(refused)}. Allowed: {', '.join(shown) or 'nothing'}.")
    stored, done = dict(addon["vals"]), []
    for line, text in lines.items():
        if text is not None and (isinstance(text, bool) or not isinstance(text, str | int | float)):
            raise SettingError("invalid_value", f"'{line}' must be a text or a number.", {line: "err.choice"})
        setting, row, field = line.split(".")
        try:
            written = item_rows.write_line(fields[setting], stored.get(setting), row, field, text)
        except ValueError as exc:
            raise SettingError("not_writable", str(exc)) from exc
        if written is not None:  # (None: the row is off or gone - nothing to show the line in, nothing stored, not listed as changed)
            stored[setting] = item_rows.dump(written)
            done.append(line)
    if not changes:
        differs = bool(done) and stored != addon["vals"]
        if differs:
            conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(_sealed(addon["m"], stored)), addon["id"]))
        return sorted(done), differs
    form: dict[str, str] = {}
    for key, value in changes.items():
        kind = fields[key]["type"]
        if kind == "bool":
            if value in (True, 1, "1", "true", "yes", "on"):
                form[key] = "1"
        elif value is None:
            form[key] = ""
        elif isinstance(value, bool) or not isinstance(value, str | int | float):
            raise SettingError("invalid_value", f"'{key}' must be a text or a number.", {key: "err.choice"})
        else:
            form[key] = str(value)
    only = set(changes)
    sub = guide_manifest(addon, only)
    errors = check_settings(sub, guide_form(addon, form, only), addon["vals"], full=addon["m"])
    if errors:
        raise SettingError("invalid_value", "One or more values are not valid.", errors)
    new = {**stored, **clean_settings(sub, form, addon["vals"])}
    for key in changes:
        if fields[key]["type"] == "value":
            new[key] = form.get(key, "")[:200]  # the service sets what it shows
        elif fields[key].get("readonly"):
            new[key] = form.get(key, "")[: fields[key]["max_length"]]
    differs = new != addon["vals"]
    if differs:
        conn.execute("UPDATE vehicle_addons SET settings = ? WHERE id = ?", (json.dumps(_sealed(addon["m"], new)), addon["id"]))
    return sorted([*changes, *done]), differs


def _guide_values(addon: dict, form: dict, only: set[str] | None) -> dict:
    """The values to store after the guide: all settings as typed, or - when the guide shows only some - those, the others keep their value."""
    if only is None:
        return clean_settings(addon["m"], form, addon["vals"])
    return {**addon["vals"], **clean_settings(guide_manifest(addon, only), form, addon["vals"])}


def new_token(conn: sqlite3.Connection, vehicle_id: int, addon: dict) -> str:
    if addon["token_id"]:
        connectors.delete_token(conn, addon["token_id"])
    token = connectors.create_token(conn, addon["m"]["name"], vehicle_id)
    token_id = conn.execute("SELECT id FROM api_tokens ORDER BY id DESC LIMIT 1").fetchone()["id"]
    conn.execute("UPDATE vehicle_addons SET token_id = ? WHERE id = ?", (token_id, addon["id"]))
    connectors.remember(conn, token_id, token)
    return token


def update_manifest(
    conn: sqlite3.Connection, addon: dict, manifest: dict, pkg_sha: str | None = None, source_id: int | None = None
) -> None:
    """A newer version from the source: replace the description, keep the settings, the token and the state. When the service description
    changed, the approval no longer matches (service_fingerprint) and the service waits for a new one. A package that had NO source is linked
    to ``source_id`` (the source the update came from), so its next updates come from there."""
    check_min_app(manifest)
    if needs_package(manifest) and not pkg_sha:
        raise AddonError("addon.err_service_upload")
    from . import rowsio

    old_rows = set.union(*rowsio.all_ids(addon.get("m") or {}, addon.get("vals")))
    rowsio.forget_signals(conn, addon, old_rows - set.union(*rowsio.all_ids(manifest, addon.get("vals"))))  # rows the new version drops
    connectors.forget_dropped_signals(
        conn, addon["vehicle_id"], addon["addon_id"], addon.get("m") or {}, manifest
    )  # own channels the new version no longer names go (rule 2026-12-20)
    conn.execute(
        "UPDATE vehicle_addons SET manifest = ?, pkg_sha = COALESCE(?, pkg_sha), source_id = COALESCE(source_id, ?) WHERE id = ?",
        (json.dumps(manifest), pkg_sha, source_id, addon["id"]),
    )
    from . import claims, forget

    before = set(claims.held_by(conn, addon["vehicle_id"], addon["id"]))
    _take_claims(conn, addon["vehicle_id"], addon["id"], manifest)
    if addon["kind"] == "plugin":  # rows the new version brings start as it asks, at once (else they show No until the app starts again)
        row = conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (addon["id"],)).fetchone()
        _start_rows(conn, addon["vehicle_id"], addon["id"], manifest, json.loads(row["settings"] or "{}"))
    after = set(claims.held_by(conn, addon["vehicle_id"], addon["id"]))  # only now: the default rows are on again
    if before - after:  # what the new version really gives up takes its traces and last values along (forget.py)
        row = conn.execute("SELECT settings FROM vehicle_addons WHERE id = ?", (addon["id"],)).fetchone()
        stored = json.loads(row["settings"] or "{}")
        shown = {
            x for f in with_interface_menu(addon.get("m") or {}).get("settings", []) for x in f.get("offers") or ()
        }  # in a menu before
        unasked = set()  # still offered and the person never said No (a new menu is only ticked at the next start): not given up
        for f in with_interface_menu(manifest).get("settings", []):
            if f.get("offers"):  # (a channel that is new in an answered menu - a fixed claim before - was never asked about either)
                unasked.update(x for x in f["offers"] if f["key"] not in stored or x not in shown)
            elif f["type"] == "items":
                said = item_rows.parse(stored.get(f["key"]))
                unasked.update(r["interface"] for r in f.get("catalog", []) if r.get("interface") and r["id"] not in said)
        forget.channels(conn, addon["vehicle_id"], addon["addon_id"], addon["id"], before - after, after | unasked)
    if (
        addon["kind"] == "plugin" and addon.get("token_id") and not needs_token(manifest)
    ):  # the new version has no token: the old one is revoked
        connectors.delete_token(conn, addon["token_id"])
        conn.execute("UPDATE vehicle_addons SET token_id = NULL WHERE id = ?", (addon["id"],))


def set_active(conn: sqlite3.Connection, addon: dict, on: bool) -> None:
    if on and addon["kind"] == "plugin":
        from . import claims

        mine = claims.held_by(conn, addon["vehicle_id"], addon["id"])  # what the plugin takes (its claims, or what a bridge has bound)
        if claims.conflicts(conn, addon["vehicle_id"], addon["id"], mine):
            raise AddonError("addon.err_claims")
    if on and needs_package(addon["m"]):
        from . import pluginsvc

        if (pluginsvc.service_of(addon) or {}).get("routes") and pluginsvc.check_routes(
            conn, addon
        ):  # its routes are in use by a package that runs now
            raise AddonError("svc.err_routes")
    conn.execute("UPDATE vehicle_addons SET active = ? WHERE id = ?", (1 if on else 0, addon["id"]))
    if addon["kind"] == "plugin":
        if not on:
            from . import forget

            forget.switched_off(conn, addon)
        elif addon["m"].get("bridge"):
            from . import habridge

            habridge.request_run(addon["id"])  # everything is sent again, also the driver that switching off took away
    if not on and addon["kind"] == "integration":
        from . import navigation

        navigation.forget(conn, addon["vehicle_id"], navigation.X + addon["addon_id"])  # its place in the order goes; it rejoins at the end


def remove(conn: sqlite3.Connection, addon: dict) -> None:
    from . import faultcatalog, rowsio

    catalogue, own = rowsio.all_ids(addon["m"], addon.get("vals"))
    rowsio.forget_signals(conn, addon, catalogue | own)
    from . import claims, forget

    given_up = set(claims.held_by(conn, addon["vehicle_id"], addon["id"])) | forget.sent_by(conn, addon["vehicle_id"], addon["addon_id"])
    forget.channels(conn, addon["vehicle_id"], addon["addon_id"], addon["id"], given_up)  # (before the map of the plugin goes below)
    connectors.forget_own_signals(
        conn, addon["vehicle_id"], addon["addon_id"]
    )  # the own channels named after it go with it (rule 2026-12-20)
    conn.execute("DELETE FROM row_values WHERE vehicle_id = ? AND addon_id = ?", (addon["vehicle_id"], addon["addon_id"]))
    faultcatalog.forget(conn, addon["vehicle_id"], addon["token_id"])  # the fault texts it delivered go with it
    connectors.delete_logs(conn, addon["vehicle_id"], addon["addon_id"], addon["m"].get("name", ""))  # its log lines go with it
    connectors.set_plugin_debug(conn, addon["vehicle_id"], addon["addon_id"], False)
    if addon["token_id"]:
        connectors.delete_token(conn, addon["token_id"])
    from . import pagemods

    pagemods.keep_codes_known(conn, addon["vehicle_id"], addon["addon_id"], addon["m"])  # (the entries of its pages stay)
    conn.execute("DELETE FROM addon_deliveries WHERE addon_pk = ?", (addon["id"],))
    conn.execute("DELETE FROM vehicle_addons WHERE id = ?", (addon["id"],))
    from . import oauth

    oauth.prune(conn)  # the tokens of a login nobody uses any more go with the install
    if addon["kind"] == "integration":
        from . import navigation

        navigation.forget(conn, addon["vehicle_id"], navigation.X + addon["addon_id"])
