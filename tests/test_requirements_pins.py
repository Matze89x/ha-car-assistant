"""The versions the app ships with are the versions the tests run against - and the app does not depend on what a package it never asked for does.

2026-12-04: FastAPI 0.165.0 needs opentelemetry-api but names only a lower limit. Version 1.46.0 came out two minutes before a CI run, and every request of the
app ended in a TypeError (three hundred tests red, nothing wrong with the app's own code). Two things keep that from happening again: the version is pinned in
requirements.txt - and this file checks that the environment the tests run in IS the pinned one, so a drift says so at once instead of in a hundred tests - and
FastAPI's own telemetry is off, so that nothing of OpenTelemetry is touched while a request is answered.

2026-12-05: the same thing a second time, now for people: the app is built on the device of whoever installs it, and pip took the newest version of everything
that had only a lower limit (cryptography, pypdf) or no limit at all (the packages other packages bring along) - so a new installation got other versions than
the ones the app was tested with. Now EVERY package of the app is exact: requirements.txt for the ones the app asks for, constraints.txt for all of them, the
ones they bring along included (the build installs with ``-c constraints.txt``)."""

import re
from importlib import metadata
from pathlib import Path

from packaging.requirements import Requirement

APP = Path(__file__).resolve().parents[1] / "carassistant"
REQUIREMENTS = APP / "requirements.txt"
CONSTRAINTS = APP / "constraints.txt"


def _lines(path: Path) -> list[str]:
    """The packages of a requirements file: no comments, no pip options (``-c constraints.txt``)."""
    lines = [line.split("#")[0].strip() for line in path.read_text(encoding="utf-8").splitlines()]
    return [line for line in lines if line and not line.startswith("-")]


def _name(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _pins(path: Path) -> dict[str, str]:
    """The ``name==version`` lines of a requirements file (a lower limit like ``>=`` is no pin)."""
    pins = {}
    for line in _lines(path):
        found = re.fullmatch(r"([A-Za-z0-9_.-]+)==([0-9][^\s#;]*)", line)
        if found:
            pins[_name(found.group(1))] = found.group(2)
    return pins


def _closure(names) -> set[str]:
    """Every package the given ones need (the optional parts and the ones for other systems left out): what pip puts into the app's environment."""
    seen: set[str] = set()
    todo = list(names)
    while todo:
        name = _name(todo.pop())
        if name in seen:
            continue
        seen.add(name)
        for text in metadata.requires(name) or []:
            req = Requirement(text)
            if req.marker is None or req.marker.evaluate({"extra": ""}):
                todo.append(req.name)
    return seen


def test_the_package_that_fastapi_pulls_in_without_an_upper_limit_is_pinned():
    assert "opentelemetry-api" in _pins(REQUIREMENTS)


def test_requirements_carry_the_constraints_themselves():
    """``pip install -r requirements.txt`` alone installs the exact versions of everything (the build, a venv, the CI): pip reads constraints.txt from the line
    ``-c constraints.txt`` - and a tool that updates versions (Dependabot) follows that line to the second file."""
    options = [line.split("#")[0].strip() for line in REQUIREMENTS.read_text(encoding="utf-8").splitlines() if line.startswith("-")]
    assert options == ["-c constraints.txt"]


def test_every_package_the_app_asks_for_is_pinned_exactly():
    """No ``>=``, no ``~=``, no bare name: the build on the device would take the newest version of it."""
    loose = [line for line in _lines(REQUIREMENTS) if _name(re.split(r"[=<>~!\s;\[]", line)[0]) not in _pins(REQUIREMENTS)]
    assert not loose, "not an exact version (name==1.2.3): " + "; ".join(loose)
    assert len(_pins(REQUIREMENTS)) == len(_lines(REQUIREMENTS))


def test_the_tests_run_with_the_versions_that_are_pinned():
    wrong = []
    for path in (REQUIREMENTS, CONSTRAINTS):
        for name, wanted in _pins(path).items():
            try:
                installed = metadata.version(name)
            except metadata.PackageNotFoundError:
                installed = "not installed"
            if installed != wanted:
                wrong.append(f"{name}: pinned {wanted}, installed {installed}")
    hint = (
        "the environment is not the one the app ships with (pip install -c carassistant/constraints.txt -r carassistant/requirements.txt): "
    )
    assert not wrong, hint + "; ".join(sorted(set(wrong)))


def test_constraints_name_exactly_the_packages_the_app_needs_each_in_one_version():
    """The build installs ``-r requirements.txt -c constraints.txt``: whatever a package brings along has its version here. A package missing here would be
    taken in the newest version; a package that nothing needs any more is only noise. (A new one after a version change: ``pip freeze`` of a clean environment.)"""
    lines = _lines(CONSTRAINTS)
    pins = _pins(CONSTRAINTS)
    assert len(pins) == len(lines), "every line of constraints.txt is name==version"
    asked = _pins(REQUIREMENTS)
    assert all(pins.get(name) == version for name, version in asked.items()), "requirements.txt and constraints.txt say different versions"
    needed = _closure(asked)
    assert needed - set(pins) == set(), "needed, but not in constraints.txt: " + ", ".join(sorted(needed - set(pins)))
    assert set(pins) - needed == set(), "in constraints.txt, but nothing needs it: " + ", ".join(sorted(set(pins) - needed))


def test_the_images_of_both_add_ons_install_with_the_constraints():
    """A constraints file nobody hands to pip changes nothing."""
    root = APP.parent
    released = (APP / "Dockerfile").read_text(encoding="utf-8")
    assert "COPY requirements.txt constraints.txt /tmp/" in released
    assert "-c /tmp/constraints.txt -r /tmp/requirements.txt" in released
    import release

    developer = (root / release.DEV_DIR / "Dockerfile").read_text(encoding="utf-8")
    assert "-c /tmp/src/carassistant/constraints.txt" in developer and "-r /tmp/src/carassistant/requirements.txt" in developer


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
