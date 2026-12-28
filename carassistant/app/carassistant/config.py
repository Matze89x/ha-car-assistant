"""Runtime configuration. Everything comes from environment variables set by run.sh (app options)."""

from __future__ import annotations

import os
import re
import sqlite3
import time
from pathlib import Path


def app_version() -> str:
    """The number THIS installation really has - what every page shows. The released app has the version of its source (``__version__``). The Developer add-on counts
    further than the release its source is made for (0.7.1.7 while the source says 0.7.0): its number is the version of the add-on, which the Dockerfile hands over
    (``CARASSISTANT_BUILD_VERSION``, the ``BUILD_VERSION`` of Home Assistant). Anything that is not a number (a build without it, a run on a computer) is the source's own."""
    from . import __version__

    built = os.environ.get("CARASSISTANT_BUILD_VERSION", "").strip()
    return built if re.fullmatch(r"\d+(\.\d+){1,3}", built) else __version__


def data_dir() -> Path:
    path = Path(os.environ.get("CARASSISTANT_DATA", "./data")).resolve()
    path.mkdir(parents=True, exist_ok=True)
    return path


def files_dir() -> Path:
    path = data_dir() / "files"
    path.mkdir(mode=0o700, parents=True, exist_ok=True)  # (closed: a plugin service runs as another user and must not read the documents)
    return path


def db_path() -> Path:
    return data_dir() / "carassistant.db"


_settings: tuple[float, dict[str, str]] | None = None
SETTINGS_SECONDS = 2.0


def forget_settings() -> None:
    """Drop the remembered settings (called after every write, so the next read sees it)."""
    global _settings
    _settings = None


def stored_setting(key: str) -> str | None:
    """Value saved through the UI (settings table) or None. Never raises - before the first migration there is no table.
    The whole (small) table is read at once and remembered for a moment: pages ask for the language, units and modules dozens of times and
    every question used to open its own database connection."""
    global _settings
    now = time.monotonic()
    if _settings is None or now - _settings[0] > SETTINGS_SECONDS:
        path = db_path()
        if not path.exists():
            return None
        try:
            conn = sqlite3.connect(f"file:{path}?mode=ro", uri=True, timeout=5)
            try:
                rows = {k: v for k, v in conn.execute("SELECT key, value FROM settings") if v not in (None, "")}
            finally:
                conn.close()
        except sqlite3.Error:
            return None
        _settings = (now, rows)
    return _settings[1].get(key)


def language() -> str:
    from . import i18n

    lang = (stored_setting("language") or "en").lower()
    return lang if lang in i18n.CATALOGS else "en"


def log_level() -> str:
    return os.environ.get("CARASSISTANT_LOG_LEVEL", "info").upper()


def ha_all_admins() -> bool:
    """The emergency switch (add-on option ``ha_all_admins``): everybody who comes through the Home Assistant panel is an administrator, whatever the rights in
    the app say. Only an administrator of Home Assistant can set it, so a mistake in the rights of the app never locks the household out."""
    return os.environ.get("CARASSISTANT_HA_ALL_ADMINS", "").strip().lower() == "true"


def mqtt_discovery_enabled() -> bool:
    """The sensors in Home Assistant (MQTT): on unless somebody switched them off in the app (Settings -> System). Without a broker nothing happens and
    the System page says so; the add-on option ``mqtt_sensors`` is kept only so that old configurations stay valid - one place decides: the app."""
    stored = stored_setting("int.mqtt.enabled")
    return stored != "0" if stored is not None else True


def ha_notice_sensor_enabled() -> bool:
    """The sensor *Last notification* of every car in Home Assistant (needs MQTT too): on unless somebody switched it off (System tab)."""
    return stored_setting("int.mqtt.notice_sensor") != "0"


HA_GROUPS = ("live", "service", "fuel", "stats", "position")  # what can be sent to Home Assistant, in a few rough groups
HA_GROUPS_OFF_BY_DEFAULT = ("stats",)  # the extra statistics are there for whoever wants them; everything older stays on


def ha_groups_off() -> set[str]:
    """The groups that are NOT sent to Home Assistant (System -> MQTT)."""
    off = set()
    for group in HA_GROUPS:
        stored = stored_setting(f"int.mqtt.group.{group}")
        on = stored == "1" if group in HA_GROUPS_OFF_BY_DEFAULT else stored != "0"
        if not on:
            off.add(group)
    return off


def tankerkoenig_key() -> str:
    """The user's own Tankerkönig key (Settings -> System). There is no built-in key and no add-on option: everyone gets their own."""
    return (stored_setting("int.tankerkoenig.api_key") or "").strip()


def _plain(secret: str | None) -> str | None:
    from . import vault

    return vault.decrypt(secret) or None


def _unset(value: str | None) -> str | None:
    """A text from the add-on configuration: an option that was left empty arrives as the WORD null (bashio), never as nothing."""
    text = (value or "").strip()
    return None if text.lower() in ("", "null", "none") else text


def clean_broker(host: str | None, port: object = None) -> dict | None:
    """What somebody typed for the broker -> ``{host, port, tls}``. Understands ``192.168.1.5``, ``192.168.1.5:1883``, ``mqtt://host:1883`` and
    ``mqtts://host`` (encrypted); a port that is not a number is the usual one (1883, or 8883 when encrypted). None without a host."""
    text = (_unset(host) or "").strip()
    scheme = ""
    if "://" in text:
        scheme, text = text.split("://", 1)
    text = text.split("/", 1)[0].strip()
    typed = None
    if text.startswith("[") and "]" in text:  # [::1]:1883
        rest = text[text.index("]") + 1 :]
        text = text[1 : text.index("]")]
        typed = rest[1:] if rest.startswith(":") else None
    elif text.count(":") == 1:
        text, typed = text.split(":", 1)
    text = text.strip()
    if not text:
        return None
    tls = scheme.lower() in ("mqtts", "ssl", "tls", "tcps", "mqtt+ssl")
    chosen = None
    for candidate in (_unset(str(port)) if port is not None else None, typed):
        try:
            number = int(str(candidate).strip())
        except (TypeError, ValueError):
            continue
        if 1 <= number <= 65535:
            chosen = number
            break
    number = chosen or (8883 if tls else 1883)
    return {"host": text, "port": number, "tls": tls or number == 8883}


def mqtt_use_ha_broker() -> bool:
    """Use the broker Home Assistant announces (the default, nothing to enter) - or an own one (System -> MQTT). Without a choice: the own broker only
    when one was entered before (so an installation that already uses one keeps it)."""
    stored = stored_setting("int.mqtt.use_ha")
    if stored is not None:
        return stored != "0"
    return not (stored_setting("int.mqtt.host") or "").strip()


def mqtt_settings() -> dict | None:
    """Broker credentials. Default: the Home Assistant broker as announced by the Supervisor (no password to enter).
    An own broker (System -> MQTT, when "use the MQTT of Home Assistant" is off) overrides it, e.g. for an external broker."""
    manual = None if mqtt_use_ha_broker() else clean_broker(stored_setting("int.mqtt.host"), stored_setting("int.mqtt.port"))
    if manual:
        return {**manual, "user": _unset(stored_setting("int.mqtt.username")), "password": _plain(stored_setting("int.mqtt.password"))}
    given = clean_broker(os.environ.get("MQTT_HOST"), os.environ.get("MQTT_PORT"))
    if not given or not mqtt_use_ha_broker():
        return None  # an own broker was asked for but none is entered: nothing to connect to
    return {**given, "user": _unset(os.environ.get("MQTT_USER")), "password": _unset(os.environ.get("MQTT_PASSWORD"))}


def supervisor_token() -> str:
    return os.environ.get("SUPERVISOR_TOKEN", "")


def ha_api_base() -> str:
    return os.environ.get("CARASSISTANT_HA_API", "http://supervisor/core/api")


def port() -> int:
    return int(os.environ.get("CARASSISTANT_PORT", "8099"))


def dev_mode() -> bool:
    """Dev mode disables the ingress-only source IP check (local testing)."""
    return os.environ.get("CARASSISTANT_DEV", "") == "1"


_ext_cache: tuple[float, str] | None = None
_ext_generation = 0  # counts every forget_external(): a read that began before one must not put its (old) answer into the cache afterwards


def _stored_external() -> str:
    global _ext_cache
    now = time.monotonic()
    cached = _ext_cache
    if cached is None or now - cached[0] > 5:  # read the database at most every 5 seconds (this runs on every request)
        generation = _ext_generation
        value = (stored_setting("ext.url") or "").strip().rstrip("/")
        value = value if value.startswith(("http://", "https://")) else ""
        if generation == _ext_generation:  # nothing was saved or forgotten while we read: the answer may be kept
            _ext_cache = (now, value)
        return value
    return cached[1]


def forget_external() -> None:
    global _ext_cache, _ext_generation
    _ext_generation += 1
    _ext_cache = None


def clean_external_url(raw: str) -> str:
    """The address typed in Settings -> System: https, a host (and port), no path, no login, no parameters. '' removes it."""
    from urllib.parse import urlsplit

    text = (raw or "").strip().rstrip("/")
    if not text:
        return ""
    parts = urlsplit(text)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.username
        or parts.password
        or parts.path not in ("", "/")
        or parts.query
        or parts.fragment
        or len(text) > 200
    ):
        raise ValueError("err.ext_url")
    return f"https://{parts.netloc}"


def external_url() -> str:
    """Optional public URL under which the UI is reachable (e.g. via a reverse proxy), entered in Settings -> System."""
    return _stored_external()


def supervisor_api_base() -> str:
    return os.environ.get("CARASSISTANT_SUPERVISOR_API", "http://supervisor")
