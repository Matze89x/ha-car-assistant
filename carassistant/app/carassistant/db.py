"""SQLite access. One short-lived connection per unit of work; WAL mode; schema versioned via PRAGMA user_version."""

from __future__ import annotations

import contextlib
import logging
import os
import shutil
import sqlite3
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

from . import config, diag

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
    (SCHEMA_DIR / "migrations_80.sql").read_text(
        encoding="utf-8"
    ),  # which plugin (and version) delivered the points of a drive: vehicle_track.src, trips.via
    (SCHEMA_DIR / "migrations_81.sql").read_text(encoding="utf-8"),  # repeating appointments (appointments.repeat_*, series_id)
    (SCHEMA_DIR / "migrations_82.sql").read_text(
        encoding="utf-8"
    ),  # when a person is told about a date or a job: the lead time and the hour
    (SCHEMA_DIR / "migrations_83.sql").read_text(
        encoding="utf-8"
    ),  # the energy of a car is chosen once and then locked (vehicles.energy_locked); cars that only have the old default must be decided
    (SCHEMA_DIR / "migrations_84.sql").read_text(
        encoding="utf-8"
    ),  # insurance among the fixed costs: the insurer, the contract, the cover and its excess, the class, the mileage, the end and the notice
    (SCHEMA_DIR / "migrations_85.sql").read_text(
        encoding="utf-8"
    ),  # the contract of a leasing, a financing or a rent: the lessor, the number, the end, the kilometres, the price of an extra one, the first and the last payment
    (SCHEMA_DIR / "migrations_86.sql").read_text(
        encoding="utf-8"
    ),  # the end of a contract as an appointment (fixed_costs.remind, appointments.fixed_id)
    (SCHEMA_DIR / "migrations_87.sql").read_text(
        encoding="utf-8"
    ),  # once: the charges and positions that older versions left behind when their entry or trip was deleted
    (SCHEMA_DIR / "migrations_88.sql").read_text(
        encoding="utf-8"
    ),  # the driving style of a recorded drive (drivestyle.py), kept so that it is worked out once
    (SCHEMA_DIR / "migrations_89.sql").read_text(encoding="utf-8"),  # the reports of diagnostic scans a plugin delivers (scans.py)
    (SCHEMA_DIR / "migrations_90.sql").read_text(encoding="utf-8"),  # source_packages.min_app: the oldest Car Assistant a package runs on
    (SCHEMA_DIR / "migrations_91.sql").read_text(
        encoding="utf-8"
    ),  # source_packages.l10n: name and description of an offered package in other languages
    (SCHEMA_DIR / "migrations_92.sql").read_text(encoding="utf-8"),  # fuel.paid_total / paid_cur: a fill-up paid in zloty (plprices.py)
    (SCHEMA_DIR / "migrations_93.sql").read_text(encoding="utf-8"),  # plugin_raw: what a plugin sent last, field by field (rawdata.py)
    (SCHEMA_DIR / "migrations_94.sql").read_text(encoding="utf-8"),  # vehicle_addons.rules (transform.py)
    (SCHEMA_DIR / "migrations_95.sql").read_text(encoding="utf-8"),  # place_aliases (aliases.py)
    (SCHEMA_DIR / "migrations_96.sql").read_text(encoding="utf-8"),  # hidden_codes, done_codes (scans.py)
    (SCHEMA_DIR / "migrations_97.sql").read_text(encoding="utf-8"),  # fault_catalog, fault_catalog_info (faultcatalog.py)
    (SCHEMA_DIR / "migrations_98.sql").read_text(encoding="utf-8"),  # api_traffic: the data of the Plugin API per car and day (traffic.py)
    (SCHEMA_DIR / "migrations_99.sql").read_text(encoding="utf-8"),  # scan_requests: the log of the diagnosis requests per car (scanlog.py)
    (SCHEMA_DIR / "migrations_100.sql").read_text(encoding="utf-8"),  # api_traffic_route: the same, per call (route template) (traffic.py)
    (SCHEMA_DIR / "migrations_101.sql").read_text(encoding="utf-8"),  # traffic_plugin: the data per plugin (traffic.py)
    (SCHEMA_DIR / "migrations_102.sql").read_text(encoding="utf-8"),  # traffic_server: what the app itself carries (traffic.py)
    (SCHEMA_DIR / "migrations_103.sql").read_text(
        encoding="utf-8"
    ),  # traffic_log: the request log of the Plugin API and the plugin services (traffic.py)
    (SCHEMA_DIR / "migrations_104.sql").read_text(encoding="utf-8"),  # series_samples: values over time for the big chart (seriesdata.py)
    (SCHEMA_DIR / "migrations_105.sql").read_text(
        encoding="utf-8"
    ),  # vehicle_traffic.body: what a plugin sent, with the values (the log of the plugin)
    (SCHEMA_DIR / "migrations_106.sql").read_text(
        encoding="utf-8"
    ),  # plugin_state: the last value of every name a plugin sent (connectors.note_state)
    (SCHEMA_DIR / "migrations_107.sql").read_text(encoding="utf-8"),  # vehicle_track: index of the points without a trip (trips.running)
    (SCHEMA_DIR / "migrations_108.sql").read_text(
        encoding="utf-8"
    ),  # traces of removed signals and of plugins that are gone (data points, map, history)
    (SCHEMA_DIR / "migrations_109.sql").read_text(encoding="utf-8"),  # trip_packed: the route of an older drive as one record (routes.py)
    (SCHEMA_DIR / "migrations_110.sql").read_text(
        encoding="utf-8"
    ),  # the alarm message is on by default: saved choices get it once (notify.py)
    (SCHEMA_DIR / "migrations_111.sql").read_text(encoding="utf-8"),  # row_values: the raw values of the rows of a plugin (rowsio.store)
    (SCHEMA_DIR / "migrations_112.sql").read_text(encoding="utf-8"),  # trips: times set by hand stay, an estimated start (trips.py)
    (SCHEMA_DIR / "migrations_113.sql").read_text(encoding="utf-8"),  # log limits: per car (connectors.log_keep)
    (SCHEMA_DIR / "migrations_114.sql").read_text(encoding="utf-8"),  # trips: an end date of their own (trips.end_day)
    (SCHEMA_DIR / "migrations_115.sql").read_text(
        encoding="utf-8"
    ),  # once: tyre fields a restore brought back, what was told and set about cars and people that are gone
    (SCHEMA_DIR / "migrations_116.sql").read_text(encoding="utf-8"),  # vehicles.ha_full: cars from before the short list in Home Assistant
    (SCHEMA_DIR / "migrations_117.sql").read_text(encoding="utf-8"),  # notifications: urgent per person
    (SCHEMA_DIR / "migrations_118.sql").read_text(encoding="utf-8"),  # log book: the driver of a drive, the lists of categories and drivers
    (SCHEMA_DIR / "migrations_119.sql").read_text(encoding="utf-8"),  # rights per person (rights.py)
    (SCHEMA_DIR / "migrations_120.sql").read_text(
        encoding="utf-8"
    ),  # the role is the app's own; the owner of Home Assistant stays administrator
    (SCHEMA_DIR / "migrations_121.sql").read_text(encoding="utf-8"),  # who an account belonged to before its link was taken away
    (SCHEMA_DIR / "migrations_122.sql").read_text(encoding="utf-8"),  # battery12_days: the history of the 12 V battery (battery12.py)
    (SCHEMA_DIR / "migrations_123.sql").read_text(encoding="utf-8"),  # which picture the vehicle passport shows (media.py)
    (SCHEMA_DIR / "migrations_124.sql").read_text(encoding="utf-8"),  # the emission class of a car
    (SCHEMA_DIR / "migrations_125.sql").read_text(encoding="utf-8"),  # weights, CO2 value and environmental badge of a car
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
    watch = diag.tx_begin()  # None while the diagnosis is off: then this costs a clock and a comparison
    failed: BaseException | None = None
    try:
        yield conn
        conn.commit()
        if conn.total_changes:  # something was WRITTEN: the remembered settings may be stale. (A unit of work that only read - every page has half a dozen - leaves
            config.forget_settings()  # them alone; dropping them after each one made the next question open a connection of its own and read the whole table again.)
    except Exception as exc:
        failed = exc
        conn.rollback()
        raise
    finally:
        if watch is not None:
            diag.tx_end(watch, conn.total_changes, failed)
        conn.close()


KEEP_COPIES = 2  # the copies from before an update that changes the database: two, so that a second update does not wipe out the good one
COPY_NAME = "pre-update-{stamp}-s{schema}.db"
COPY_ROOM = 64 * 1024 * 1024  # the free room that has to be left on the disk besides the copy itself


def copies_dir() -> Path:
    return config.data_dir() / "backups"


def update_copies() -> list[Path]:
    """The copies of the database from before an update (newest first): ``data/backups/pre-update-<date>-<time>-s<schema>.db``."""

    def order(
        path: Path,
    ) -> tuple[str, int]:  # (the time first; the schema as a NUMBER: "s100" must come after "s99" when two copies share a second)
        stamp, _sep, schema = path.stem.removeprefix("pre-update-").partition("-s")
        return stamp, int(schema) if schema.isdigit() else 0

    return sorted(copies_dir().glob("pre-update-*.db"), key=order, reverse=True)


def copy_info(path: Path) -> dict:
    """What a person needs to know about one copy: when it was made, which schema it has (the one BEFORE the update) and how big it is."""
    stamp, _sep, rest = path.stem.removeprefix("pre-update-").partition("-s")
    day, _dash, clock = stamp.partition("-")
    try:
        when = f"{day[:4]}-{day[4:6]}-{day[6:8]}T{clock[:2]}:{clock[2:4]}"
        schema = int(rest)
    except ValueError:
        when, schema = "", 0
    return {"path": path, "when": when, "schema": schema, "mb": path.stat().st_size / 1048576}


def _keep_copy(conn: sqlite3.Connection, schema: int) -> None:
    """Before an update that CHANGES an existing database: a whole copy of it, next to it (``data/backups``), so that a migration that went through but
    turned the data into something wrong is not the end of it - the copy is what the update started from. Never in the way of the start: no room on the
    disk, or any other trouble, only says so in the log and the update goes on (every migration is applied whole or not at all anyway)."""
    part = None
    try:
        folder = copies_dir()
        folder.mkdir(parents=True, exist_ok=True)
        for left in folder.glob("pre-update-*.part"):  # a copy that a power cut broke off
            left.unlink(missing_ok=True)
        size = config.db_path().stat().st_size
        wal = Path(str(config.db_path()) + "-wal")
        size += wal.stat().st_size if wal.exists() else 0
        if shutil.disk_usage(folder).free < size + COPY_ROOM:
            log.warning("No copy of the database before the update: not enough room on the disk (%d MB needed)", size // 1048576)
            return
        final = folder / COPY_NAME.format(stamp=datetime.now(UTC).strftime("%Y%m%d-%H%M%S"), schema=schema)
        part = final.with_suffix(".part")
        target = sqlite3.connect(part)
        try:
            conn.backup(target)  # (the way SQLite copies a database that is open: a consistent state, the write-ahead log included)
        finally:
            target.close()
        os.replace(part, final)
        part = None
        for old in update_copies()[KEEP_COPIES:]:
            old.unlink(missing_ok=True)
        log.info("Copy of the database before the update (schema %d): %s", schema, final.name)
    except Exception:
        log.warning("The copy of the database before the update could not be made - the update goes on", exc_info=True)
        if part is not None:
            part.unlink(missing_ok=True)


def migrate() -> int:
    conn = connect()
    try:
        conn.execute("PRAGMA journal_mode = WAL")  # stays in the file: set once here, not on every connection
        current = conn.execute("PRAGMA user_version").fetchone()[0]
        if 0 < current < len(MIGRATIONS):  # a database that exists and is about to change (a new one has nothing to lose)
            _keep_copy(conn, current)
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
        from . import addons

        addons.start_menus(conn)  # a plugin from before the menu of interfaces: the menu starts the way it delivers (all ticked), once
        if not get_setting(conn, "migr.row_rules"):  # conversions no row can use (0.9.2 put some to the wrong rows) - ONCE
            from . import rowsio

            rowsio.sweep_rules(conn)
            set_setting(conn, "migr.row_rules", "1")
        if not get_setting(conn, "migr.items_start"):  # rows of a catalogue nobody decided yet start the way the author suggests - ONCE
            addons.start_catalogs(conn)
            set_setting(conn, "migr.items_start", "1")
        if not get_setting(
            conn, "migr.signals_official"
        ):  # old free signals that are an official channel move there - ONCE (and after a restore)
            from . import connectors

            if connectors.migrate_signals(conn, count_only=True):  # something will change: a whole copy of the database first
                _keep_copy(conn, conn.execute("PRAGMA user_version").fetchone()[0])
            connectors.migrate_signals(conn)
            set_setting(conn, "migr.signals_official", "1")
        if not get_setting(
            conn, "migr.account_drivers"
        ):  # who signs in can be picked as driver - ONCE (and after a restore of an older backup)
            from . import tripnames

            rows = conn.execute("SELECT username, display_name FROM users ORDER BY id").fetchall()
            tripnames.merge(conn, "driver", [r["display_name"] or r["username"] for r in rows])
            set_setting(conn, "migr.account_drivers", "1")
        if not get_setting(conn, "migr.account_drivers_stay"):  # users cannot be taken off the list any more: one who was comes back, ONCE
            from . import tripnames

            for row in conn.execute("SELECT username, display_name FROM users ORDER BY id").fetchall():
                name = row["display_name"] or row["username"]
                if not tripnames.mine(conn, name):
                    with contextlib.suppress(tripnames.NameRefused):  # (a full list)
                        tripnames.add(conn, "driver", name)
            set_setting(conn, "migr.account_drivers_stay", "1")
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
