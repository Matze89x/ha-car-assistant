"""The versions the app ships with are the versions the tests run against - and the app does not depend on what a package it never asked for does.

2026-12-04: FastAPI 0.165.0 needs opentelemetry-api but names only a lower limit. Version 1.46.0 came out two minutes before a CI run, and every request of the
app ended in a TypeError (three hundred tests red, nothing wrong with the app's own code). Two things keep that from happening again: the version is pinned in
requirements.txt - and this file checks that the environment the tests run in IS the pinned one, so a drift says so at once instead of in a hundred tests - and
FastAPI's own telemetry is off, so that nothing of OpenTelemetry is touched while a request is answered."""

import re
from importlib import metadata
from pathlib import Path

REQUIREMENTS = Path(__file__).resolve().parents[1] / "carassistant" / "requirements.txt"


def _pins() -> dict[str, str]:
    """The ``name==version`` lines of requirements.txt (a lower limit like ``>=`` is no pin)."""
    pins = {}
    for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines():
        found = re.fullmatch(r"([A-Za-z0-9_.-]+)==([0-9][^\s#;]*)", line.split("#")[0].strip())
        if found:
            pins[found.group(1)] = found.group(2)
    return pins


def test_the_package_that_fastapi_pulls_in_without_an_upper_limit_is_pinned():
    assert "opentelemetry-api" in _pins()


def test_the_tests_run_with_the_versions_that_are_pinned():
    wrong = []
    for name, wanted in _pins().items():
        try:
            installed = metadata.version(name)
        except metadata.PackageNotFoundError:
            installed = "not installed"
        if installed != wanted:
            wrong.append(f"{name}: pinned {wanted}, installed {installed}")
    hint = "the environment is not the one the app ships with (pip install -r carassistant/requirements.txt): "
    assert not wrong, hint + "; ".join(wrong)


def test_a_request_does_not_touch_opentelemetry(client, monkeypatch):
    """FastAPI's telemetry is off: while a request is answered nothing of OpenTelemetry is asked for - no provider, no logger."""
    from opentelemetry import _logs, metrics, trace

    def touched(*args, **kwargs):
        raise AssertionError("OpenTelemetry was touched while a request was answered")

    for module, name in (
        (_logs, "get_logger"),
        (_logs, "get_logger_provider"),
        (trace, "get_tracer_provider"),
        (metrics, "get_meter_provider"),
    ):
        monkeypatch.setattr(module, name, touched)
    assert client.get("/healthz").status_code == 200
