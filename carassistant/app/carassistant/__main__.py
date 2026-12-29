from __future__ import annotations

import logging
import signal

import uvicorn

from . import config, db, diag, events, logsetup, pluginsvc, rights, sources, worker
from .mqtt_ha import publisher


def _end_with_the_services(signum, frame) -> None:
    """uvicorn stops the server on SIGTERM / SIGINT and then raises the signal AGAIN with the old handler back: the process ends on the spot and the lines after
    ``uvicorn.run`` never run - the plugin services (each one a process of its own session) stayed behind as orphans (128 of them after a few days of test runs).
    This is the old handler: it stops them first. (A container that stops takes its processes with it; on a development machine nothing does.)"""
    diag.stop()
    pluginsvc.stop_all()
    events.stop.set()
    publisher.stop()
    raise SystemExit(128 + signum)


class Server(uvicorn.Server):
    """The web server, which tells the plugin services first that a stop signal has arrived: it finishes its open requests before anything else is stopped."""

    def handle_exit(self, sig, frame) -> None:
        pluginsvc.ending()
        super().handle_exit(sig, frame)


def main() -> None:
    logsetup.setup(config.log_level())
    log = logging.getLogger("carassistant")
    log.info(
        "Car Assistant %s starting (log level %s, data: %s)",
        config.app_version(),
        logsetup.level_name(config.log_level()),
        config.data_dir(),
    )
    db.migrate()
    with db.tx() as conn:
        if rights.reset_from_option(conn):
            log.warning("The user rights were reset (add-on option rights_reset): everybody is an administrator, rights per person are off")
    try:
        with db.tx() as conn:
            sources.seed_bundled(conn)  # the standard source as it came with this version: its list needs no connection
            sources.take_starting_point(conn)  # what the lists offer now is not news (only here: a page that is drawn never writes it)
    except Exception:
        log.exception("The packages that came with this version could not be listed")
    try:
        publisher.start()
    except Exception:
        log.exception("MQTT could not be started")
    worker.start()
    pluginsvc.start_supervisor()
    diag.start()  # the thread that writes the diagnosis to its file (it records only while the switch is on)
    signal.signal(signal.SIGTERM, _end_with_the_services)
    signal.signal(signal.SIGINT, _end_with_the_services)
    try:
        server = Server(
            uvicorn.Config(
                "carassistant.asgi:app",
                host="0.0.0.0",  # noqa: S104 - reachable only through the Supervisor ingress gateway (checked in web.py)
                port=config.port(),
                log_level=logsetup.uvicorn_level(config.log_level()),
                log_config=None,  # its lines go through our handler too: one format, and the filter against repeats
                proxy_headers=False,
                access_log=False,
            )
        )
        server.config.load_app()  # (as uvicorn.run does: a stop while the app is loading ends it at once)
        server.run()
        if not server.started:
            raise SystemExit(3)  # (the port could not be opened: the same code uvicorn.run ends with)
    finally:
        diag.stop()
        pluginsvc.stop_all()
        events.stop.set()
        publisher.stop()


if __name__ == "__main__":
    main()
