"""Background loop: poll bound HA entities, keep MQTT sensors current, send reminders."""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime

from . import (
    appupdate,
    autoupdate,
    cleanup,
    config,
    connector,
    db,
    diagsession,
    events,
    habridge,
    hausers,
    notify,
    regional,
    rights,
    routes,
    simulator,
    trips,
)
from .mqtt_ha import publisher

log = logging.getLogger(__name__)

PUBLISH_SECONDS = 3600
NOTIFY_SECONDS = 3600  # the regular check of the reminders: at the turn of every hour of the clock (the hour a person chose for the dates and jobs comes on the dot)
MAINTENANCE_SECONDS = 24 * 3600


def maintain(conn) -> None:
    """Daily housekeeping: refresh query statistics and fold the write-ahead log back into the database file."""
    try:
        from . import connectors

        connectors.trim_all(conn)  # log lines older than the retention go
        connectors.expire_debug(conn)  # a log switch whose time has run out is forgotten
        conn.execute("PRAGMA optimize")
        conn.commit()
        conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    except Exception:
        log.exception("Database maintenance failed")


def close_drives() -> None:
    """A parked car sends nothing more: its drive ends by time alone, so somebody has to look - else the trip and its message wait for the next delivery
    or the next visit of the trips page."""
    with db.tx() as conn:
        cars = [r[0] for r in conn.execute("SELECT DISTINCT vehicle_id FROM vehicle_track WHERE trip_id IS NULL")]
    for vid in cars:
        try:
            with db.tx() as conn:
                conn.execute("BEGIN IMMEDIATE")  # (never two that turn the same points into a trip)
                trips.from_track_when_changed(conn, vid)  # (at most once a minute while nothing new has come)
        except Exception:
            log.exception("A drive could not be closed")


def run_once(state: dict[str, float], now: float) -> None:
    regional.apply()  # the worker follows the system time zone, too
    changed = events.dirty.is_set()
    events.dirty.clear()
    try:
        close_drives()  # before the messages below: "trip finished" goes out in this same pass
    except Exception:
        log.exception("Looking for ended drives failed")
    try:
        with (
            db.tx() as conn
        ):  # (accounts linked while the switch was on keep their rights from outside: they are looked after when it is off, too)
            told_apart = rights.enabled(conn) or conn.execute("SELECT 1 FROM users WHERE ha_id IS NOT NULL LIMIT 1").fetchone() is not None
        if (
            told_apart
        ):  # who became or stopped being an administrator in Home Assistant (asked at most every few minutes, never inside a transaction)
            hausers.refresh()
    except Exception:
        log.exception("Reading the users of Home Assistant failed")
    with db.tx() as conn:
        if config.mqtt_discovery_enabled() and (changed or publisher.speed_due() or now - state["publish"] >= PUBLISH_SECONDS):
            state["publish"] = now
            try:
                publisher.publish_all(conn)
            except Exception:
                log.exception("MQTT publish failed")
        if appupdate.enabled(conn) and now - state.get("srcauto", -1e9) >= MAINTENANCE_SECONDS:
            state["srcauto"] = now  # opt-in (Settings -> System): read the sources once a day, so updates show up by themselves
            try:
                from . import sources

                for kind in sources.KINDS:
                    sources.refresh_all(conn, kind)
                changed = True
                autoupdate.start()  # off unless an administrator switched it on
            except Exception:
                log.exception("Reading the sources failed")
        if (
            appupdate.due(conn) and now - state.get("updtry", -1e9) >= 3600
        ):  # (a look that failed - no connection - is tried again in an hour, not at every pass)
            state["updtry"] = now
            try:
                appupdate.check(conn)
            except Exception:
                log.exception("Looking for a newer version failed")
        if now - state.setdefault("maintain", now) >= MAINTENANCE_SECONDS:
            state["maintain"] = now
            maintain(conn)
        if notify.take_trip_flag():
            try:
                notify.check_users(conn, only={"trip_end", "refuel", "car_message"})
            except Exception:
                log.exception("Trip notification failed")
        pending = notify.take_energy_vehicles()
        if pending:  # a reading about the tank or battery arrived: told at once when the level fell to somebody's threshold
            try:
                notify.check_energy(conn, pending)
            except Exception:
                log.exception("Low tank / battery notification failed")
        if notify.take_alarm():  # the alarm system of a car changed: the message goes out at once
            try:
                notify.check_alarm(conn)
            except Exception:
                log.exception("Alarm notification failed")
        if now - state["notify"] >= NOTIFY_SECONDS:
            clock = datetime.now()  # (the process follows the zone of the system, see regional.apply)
            state["notify"] = now - (
                clock.minute * 60 + clock.second
            )  # the next check at the turn of the next hour, not an hour after this one
            try:
                notify.check_all(conn, scheduled=True)  # the dates and jobs of the day wait for the hour each person chose
            except Exception:
                log.exception("Reminder check failed")

    restored = routes.take_asked()  # a car was restored
    if restored or not state.get("diag_checked"):  # nothing is left "connected" from before a start or out of a backup
        state["diag_checked"] = True
        try:
            diagsession.end_stored()
        except Exception:
            log.exception("Ending old diagnosis states failed")
    for vid in diagsession.vehicles():  # a connection that ended without a word of the plugin (closed here, or the plugin is gone)
        diagsession.store(vid)

    if restored:  # its drives are packed at once
        try:
            routes.pack_old()  # (its own transactions, one per drive)
        except Exception:
            log.exception("Packing the routes failed")

    if now - state.setdefault("cleanup", now - 3540) >= 3600:  # first a minute after the start, then every hour: is the weekly cleanup due?
        state["cleanup"] = now
        try:
            cleanup.tick()  # (outside the transaction above: it compacts the database)
        except Exception:
            log.exception("Database cleanup failed")


def loop() -> None:
    state = {"publish": -PUBLISH_SECONDS, "notify": time.monotonic() - NOTIFY_SECONDS + 60}
    while not events.stop.is_set():
        try:
            run_once(state, time.monotonic())
        except Exception:
            log.exception("Worker iteration failed")
        if events.dirty.wait(timeout=30):
            time.sleep(2)  # debounce bursts of edits


def start() -> threading.Thread:
    thread = threading.Thread(target=loop, name="worker", daemon=True)
    thread.start()
    log.info("Background jobs started")
    simulator.start()  # plays the scenario of plugins from a source that are switched on; idle otherwise
    connector.start()  # the connectors without code of the plugins that are switched on (connector.py); idle otherwise
    habridge.start()  # the plugins that read entities of Home Assistant (habridge.py); idle otherwise
    return thread
