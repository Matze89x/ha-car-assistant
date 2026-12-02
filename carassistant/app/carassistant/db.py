"""SQLite access. One short-lived connection per unit of work; WAL mode; schema versioned via PRAGMA user_version."""

from __future__ import annotations

import contextlib
import logging
import sqlite3
from collections.abc import Iterator
from pathlib import Path

from . import config

log = logging.getLogger(__name__)

SCHEMA_DIR = Path(__file__).parent

# Each entry upgrades the database by one version. Never edit an entry that has shipped – append a new one.
MIGRATIONS: list[str] = [
    (SCHEMA_DIR / "schema.sql").read_text(encoding="utf-8"),
    (SCHEMA_DIR / "migrations_2.sql").read_text(encoding="utf-8"),  # km counters, parts
    (SCHEMA_DIR / "migrations_3.sql").read_text(encoding="utf-8"),  # accounts, sessions, passkeys
    (SCHEMA_DIR / "migrations_4.sql").read_text(encoding="utf-8"),  # plugin API tokens
    (SCHEMA_DIR / "migrations_5.sql").read_text(encoding="utf-8"),  # vehicle data: technical details and papers
    (SCHEMA_DIR / "migrations_6.sql").read_text(encoding="utf-8"),  # integrations and plugins per vehicle
    (SCHEMA_DIR / "migrations_7.sql").read_text(encoding="utf-8"),  # readable vehicle addresses (slug)
    (SCHEMA_DIR / "migrations_8.sql").read_text(encoding="utf-8"),  # battery capacity (kWh)
    (SCHEMA_DIR / "migrations_9.sql").read_text(encoding="utf-8"),  # debug log lines sent by a vehicle
    (SCHEMA_DIR / "migrations_10.sql").read_text(encoding="utf-8"),  # energy view and warning levels
    (SCHEMA_DIR / "migrations_11.sql").read_text(encoding="utf-8"),  # indexes for per-vehicle reads and cascades
    (SCHEMA_DIR / "migrations_12.sql").read_text(encoding="utf-8"),  # photo and video library per vehicle
    (SCHEMA_DIR / "migrations_13.sql").read_text(
        encoding="utf-8"
    ),  # vehicles.units / vehicles.currency: unused (units are a server setting)
    (SCHEMA_DIR / "migrations_14.sql").read_text(encoding="utf-8"),  # passcode (app lock) per login
    (SCHEMA_DIR / "migrations_15.sql").read_text(encoding="utf-8"),  # chosen photo + optional chosen video per vehicle
    (SCHEMA_DIR / "migrations_16.sql").read_text(encoding="utf-8"),  # one Notes field (parts_note merged into notes)
    (SCHEMA_DIR / "migrations_17.sql").read_text(encoding="utf-8"),  # video_id dropped (Home = media_id, lists = photo_id)
    (SCHEMA_DIR / "migrations_18.sql").read_text(encoding="utf-8"),  # first registration, engine oil, seats, gross weight
    (SCHEMA_DIR / "migrations_19.sql").read_text(encoding="utf-8"),  # sources: one server-wide list of package sources
    (SCHEMA_DIR / "migrations_20.sql").read_text(
        encoding="utf-8"
    ),  # sources: key, check state, package index; installed packages know their source
    (SCHEMA_DIR / "migrations_21.sql").read_text(encoding="utf-8"),  # sources: clean automatic name, notes of the last check
    (SCHEMA_DIR / "migrations_22.sql").read_text(encoding="utf-8"),  # sources: one source serves Integrations and Plugins alike
    (SCHEMA_DIR / "migrations_23.sql").read_text(encoding="utf-8"),  # page modules: entries of an integration's pages
    (SCHEMA_DIR / "migrations_24.sql").read_text(encoding="utf-8"),  # vehicles.theme: an own design per car
    (SCHEMA_DIR / "migrations_25.sql").read_text(encoding="utf-8"),  # user_notify: notifications per user
    (SCHEMA_DIR / "migrations_26.sql").read_text(encoding="utf-8"),  # vehicle_track, vehicle_signals: Plugin API
    (SCHEMA_DIR / "migrations_27.sql").read_text(encoding="utf-8"),  # user_prefs: preferences per user
    (SCHEMA_DIR / "migrations_28.sql").read_text(encoding="utf-8"),  # vehicle_track.trip_id: trips made from the track
    (SCHEMA_DIR / "migrations_29.sql").read_text(encoding="utf-8"),  # vehicle_events: events reported by a plugin
    (SCHEMA_DIR / "migrations_30.sql").read_text(encoding="utf-8"),  # plugins with their own service
    (SCHEMA_DIR / "migrations_31.sql").read_text(encoding="utf-8"),  # vehicle_logs.addon_id: logs per plugin
    (SCHEMA_DIR / "migrations_32.sql").read_text(encoding="utf-8"),  # vehicle_traffic: calls to watch while debugging
    (SCHEMA_DIR / "migrations_33.sql").read_text(encoding="utf-8"),  # source_packages.icon
    (SCHEMA_DIR / "migrations_34.sql").read_text(encoding="utf-8"),  # vehicle_logs.added: retention by days
    (SCHEMA_DIR / "migrations_35.sql").read_text(encoding="utf-8"),  # plugin_usage: interfaces really used by a plugin
    (SCHEMA_DIR / "migrations_36.sql").read_text(encoding="utf-8"),  # tire_pressure: recommended pressures per season
    (SCHEMA_DIR / "migrations_37.sql").read_text(encoding="utf-8"),  # push_devices: web push per user
    (SCHEMA_DIR / "migrations_38.sql").read_text(encoding="utf-8"),  # equipment: features of a vehicle by category
    (SCHEMA_DIR / "migrations_39.sql").read_text(encoding="utf-8"),  # equipment: categories are fixed keys
    (SCHEMA_DIR / "migrations_40.sql").read_text(encoding="utf-8"),  # tyres: loaded pressure, rear axle
    (SCHEMA_DIR / "migrations_41.sql").read_text(encoding="utf-8"),  # manual: pages and chapters per vehicle
    (SCHEMA_DIR / "migrations_42.sql").read_text(encoding="utf-8"),  # designs: the old ones move to dark / light / day-night + colour
    (SCHEMA_DIR / "migrations_43.sql").read_text(encoding="utf-8"),  # manual: page images, page offset, chapter depth
    (SCHEMA_DIR / "migrations_44.sql").read_text(encoding="utf-8"),  # manual: tappable page references on the image
    (SCHEMA_DIR / "migrations_45.sql").read_text(encoding="utf-8"),  # the car confirmed the VIN that was typed in
    (SCHEMA_DIR / "migrations_46.sql").read_text(encoding="utf-8"),  # place names of trips (map info)
    (SCHEMA_DIR / "migrations_47.sql").read_text(encoding="utf-8"),  # notifications per car
    (SCHEMA_DIR / "migrations_48.sql").read_text(encoding="utf-8"),  # a push device can belong to one car's web app
    (SCHEMA_DIR / "migrations_49.sql").read_text(encoding="utf-8"),  # MCP access: keys and log
    (SCHEMA_DIR / "migrations_50.sql").read_text(encoding="utf-8"),  # own accent colour per car, notifications of a car on / off per person
    (SCHEMA_DIR / "migrations_51.sql").read_text(encoding="utf-8"),  # push devices per car (several cars per device)
    (SCHEMA_DIR / "migrations_52.sql").read_text(encoding="utf-8"),  # notifications: one system per person (matrix of cars and events)
    (SCHEMA_DIR / "migrations_53.sql").read_text(encoding="utf-8"),  # charging sessions noticed from the readings
    (SCHEMA_DIR / "migrations_54.sql").read_text(encoding="utf-8"),  # tyre sets: DOT and rear name move into the notes
    (SCHEMA_DIR / "migrations_55.sql").read_text(encoding="utf-8"),  # documents: note, document date, valid until
    (SCHEMA_DIR / "migrations_56.sql").read_text(encoding="utf-8"),  # plugin tokens: optional encrypted copy
    (SCHEMA_DIR / "migrations_57.sql").read_text(encoding="utf-8"),  # trip values of the car's on-board computer
    (SCHEMA_DIR / "migrations_58.sql").read_text(encoding="utf-8"),  # connection map: signal state and history per plugin
    (SCHEMA_DIR / "migrations_59.sql").read_text(encoding="utf-8"),  # bi-fuel cars: the second fuel and the fuel of each fill-up
    (SCHEMA_DIR / "migrations_60.sql").read_text(encoding="utf-8"),  # addon_deliveries: files of a package handed out per car
    (SCHEMA_DIR / "migrations_61.sql").read_text(
        encoding="utf-8"
    ),  # low tank / battery message: own threshold per person and car, and what was told
    (SCHEMA_DIR / "migrations_62.sql").read_text(
        encoding="utf-8"
    ),  # sources: the files read are kept with their ETag; when a source was last read online
    (SCHEMA_DIR / "migrations_63.sql").read_text(
        encoding="utf-8"
    ),  # logging in with an account: connections (sealed tokens), their links, logins begun
    (SCHEMA_DIR / "migrations_64.sql").read_text(
        encoding="utf-8"
    ),  # the Home Assistant plugin: bindings of entities, the interfaces a plugin has taken
    (SCHEMA_DIR / "migrations_65.sql").read_text(encoding="utf-8"),  # fixed costs of a car (tax, insurance, ...)
    (SCHEMA_DIR / "migrations_66.sql").read_text(encoding="utf-8"),  # invoices: read, and booked as a cost
    (SCHEMA_DIR / "migrations_67.sql").read_text(encoding="utf-8"),  # a noticed refuel / charge: its mark in columns, not in the notes
    (SCHEMA_DIR / "migrations_68.sql").read_text(
        encoding="utf-8"
    ),  # a wallbox: the energy it counted for a charge, the power curve of a charge
    (SCHEMA_DIR / "migrations_69.sql").read_text(
        encoding="utf-8"
    ),  # the message of a refuel plan: the range under which a person wants to be told, per person and car
    (SCHEMA_DIR / "migrations_70.sql").read_text(
        encoding="utf-8"
    ),  # the navigation of every car starts in the standard order once: a stored order is dropped (then it is free to change again)
    (SCHEMA_DIR / "migrations_71.sql").read_text(encoding="utf-8"),  # a list loads 10 cards at a time, not 5: a stored 5 becomes 10
    (SCHEMA_DIR / "migrations_72.sql").read_text(
        encoding="utf-8"
    ),  # the messages of the car with their history: since when, how often, at which odometer reading
    (SCHEMA_DIR / "migrations_73.sql").read_text(
        encoding="utf-8"
    ),  # a job of the Workshop may have a symbol of its own (the picker in front of its title)
    (SCHEMA_DIR / "migrations_74.sql").read_text(
        encoding="utf-8"
    ),  # what a deleted car or person left behind (notification rows, per-car settings, unused logins), taken away once
    (SCHEMA_DIR / "migrations_75.sql").read_text(
        encoding="utf-8"
    ),  # the plugs of an electric car (its passport): the charging search shows only the points that have one of them
    (SCHEMA_DIR / "migrations_76.sql").read_text(
        encoding="utf-8"
    ),  # the second energy of a car with two: its own warning levels and its own "getting low" message (per person and car)
    (SCHEMA_DIR / "migrations_77.sql").read_text(
        encoding="utf-8"
    ),  # the electric consumption of a drive (kWh/100 km) next to the fuel's, from the trip computer of a plug-in hybrid
    (SCHEMA_DIR / "migrations_78.sql").read_text(encoding="utf-8"),  # the files of a car: folders and files (the explorer)
    (SCHEMA_DIR / "migrations_79.sql").read_text(encoding="utf-8"),  # the file of a paper is an entry of the explorer (documents.file_id)
]


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(config.db_path(), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA synchronous = NORMAL")  # safe with WAL: no fsync per commit, a crash can only lose the last commit
    conn.execute("PRAGMA busy_timeout = 30000")
    conn.execute("PRAGMA cache_size = -16000")  # 16 MB page cache per connection
    conn.execute("PRAGMA temp_store = MEMORY")
    return conn


@contextlib.contextmanager
def tx() -> Iterator[sqlite3.Connection]:
    conn = connect()
    try:
        yield conn
        conn.commit()
        if conn.total_changes:  # something was WRITTEN: the remembered settings may be stale. (A unit of work that only read - every page has half a dozen - leaves
            config.forget_settings()  # them alone; dropping them after each one made the next question open a connection of its own and read the whole table again.)
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def migrate() -> int:
    conn = connect()
    try:
        conn.execute("PRAGMA journal_mode = WAL")  # stays in the file: set once here, not on every connection
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        for version, script in enumerate(MIGRATIONS, start=1):
            if version <= current:
                continue
            try:  # ONE transaction per migration (SQLite rolls back its DDL, too): applied whole - with its new schema number - or not at all
                conn.executescript(f"BEGIN IMMEDIATE;\n{script}\n;\nPRAGMA user_version = {version};\nCOMMIT;")
            except Exception:
                if (
                    conn.in_transaction
                ):  # a script that stopped half way left the transaction open: undo it, so the database is exactly what it was
                    conn.rollback()  # (and the version before this one can still open it - a half-applied script used to fail again on "table already exists")
                raise
        if current < len(MIGRATIONS):
            log.info("Database updated: schema %d -> %d", current, len(MIGRATIONS))
        from . import slugs

        slugs.backfill(conn)
        from . import media

        media.import_legacy(conn)
        from . import refuel_detect

        refuel_detect.migrate_marks(conn)  # entries from before the columns: their mark leaves the notes
        from . import docfiles, modules

        docfiles.retire_page(
            conn
        )  # the page Documents is gone: its switch and its place in the bar go to the group that is left  # (before the fold below: the old list may still say docs)
        modules.fold_system_level(conn)  # "switched off for all cars" (a page that is gone) -> switched off in every car
        from . import ha_legacy

        ha_legacy.migrate(conn)  # the entities of the removed card of the Car tab -> the Home Assistant plugin (or a note)
        docfiles.adopt(conn)  # the files of the papers move into the folder Documents of the explorer
        from . import filestore

        filestore.clean_partials()  # what an upload left behind when the app stopped in the middle of it
        conn.commit()
        return len(MIGRATIONS)
    finally:
        conn.close()


def get_setting(conn: sqlite3.Connection, key: str, default: str | None = None) -> str | None:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row and row["value"] not in (None, "") else default


def set_setting(conn: sqlite3.Connection, key: str, value: str | None) -> None:
    config.forget_settings()
    if value in (None, ""):
        conn.execute("DELETE FROM settings WHERE key = ?", (key,))
    else:
        conn.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )
