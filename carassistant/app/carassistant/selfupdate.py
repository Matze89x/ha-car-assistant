"""Install a newer Car Assistant THROUGH Home Assistant (the button *Install updates*).

The Supervisor does not let an app update itself. Home Assistant has an ``update`` entity for every app, and its service ``update.install`` is what the button in
Home Assistant presses: this module finds the entity of THIS app and calls that service, with a backup of the app first. Nothing happens without a person pressing
the button, and only after the packages are done (``pluginsvc.busy``).
"""

from __future__ import annotations

import logging
import threading

from . import config, diag, ha

log = logging.getLogger(__name__)
BACKUP = 8  # the feature flag of an update entity that can make a backup first
KEY = "self_update"
_WAIT = 5  # seconds: a refusal answers at once; an update that runs takes minutes and ends with this app restarting


def _find() -> dict | None:
    if not ha.available():
        return None
    me = ha._cached("self_info", 20, ha._self_info) or {}
    name, version = me.get("name"), me.get("version")
    if not name or not version:
        return None
    for state in ha._get("/states") or []:
        attrs = state.get("attributes") or {}
        entity = str(state.get("entity_id", ""))
        names = (attrs.get("title"), str(attrs.get("friendly_name", "")).removesuffix(" Update"))
        if entity.startswith("update.") and name in names and attrs.get("installed_version") == version:
            return {
                "entity": entity,
                "installed": version,
                "latest": str(attrs.get("latest_version") or ""),
                "newer": state.get("state") == "on",
                "backup": bool(int(attrs.get("supported_features") or 0) & BACKUP),
            }
    return None


def info() -> dict | None:
    """The update entity of this app, or None (not under Home Assistant, or it cannot be found). Remembered for a minute."""
    return ha._cached(KEY, 60, _find)


def forget() -> None:
    ha._cache.pop(KEY, None)


def install() -> bool:
    """Ask Home Assistant to install the newer version. True: it was asked (or is already at it); False: there is nothing to do or it was refused."""
    forget()
    found = info()
    if not found or not found["newer"]:
        return False
    data = {"entity_id": found["entity"], **({"backup": True} if found["backup"] else {})}
    refused = threading.Event()

    def ask() -> None:
        try:
            with diag.out("ha self update", "supervisor") as seen:
                resp = ha.requests.post(f"{config.ha_api_base()}/services/update/install", json=data, headers=ha._headers(), timeout=900)
                seen.status = resp.status_code
            if resp.status_code >= 400:
                log.warning("Home Assistant refused to install the update: HTTP %s", resp.status_code)
                refused.set()
        except ha.requests.RequestException as exc:  # (the app being stopped for its update ends the call too)
            log.warning("Asking Home Assistant for the update: %s", type(exc).__name__)
            refused.set()

    thread = threading.Thread(target=ask, daemon=True, name="self-update")
    thread.start()
    thread.join(_WAIT)
    return not refused.is_set()
