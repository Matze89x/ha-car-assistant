"""What the add-on store of Home Assistant offers is decided by the folders of this repository.

The Supervisor looks for add-ons with ``**/config.*`` and skips every path that has a part starting with a dot (or called ``rootfs``). The Developer add-on is
*paused* by a folder name with a dot (``tools/release.py``: ``DEV_DIR``): the store then offers only Car Assistant. This test keeps the two in step - the name in
``DEV_DIR`` and what the store would find - so that a pause is never half a pause, and switching the Developer add-on on again is one deliberate change."""

import subprocess
from pathlib import Path

import pytest
import release

ROOT = Path(__file__).resolve().parents[1]


def _what_the_store_finds() -> set[str]:
    try:
        files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    found = set()
    for name in files:
        path = Path(name)
        if path.name not in ("config.yaml", "config.yml", "config.json"):
            continue
        if any(part.startswith(".") or part == "rootfs" for part in path.parts):
            continue  # (what the Supervisor skips)
        if (ROOT / path.parent / "Dockerfile").is_file():  # an add-on has its Dockerfile beside its config
            found.add(path.parent.as_posix())
    return found


def test_the_store_offers_car_assistant_and_the_developer_add_on_only_when_it_is_switched_on():
    found = _what_the_store_finds()
    assert "carassistant" in found
    paused = release.DEV_DIR.startswith(".")
    assert (release.DEV_DIR in found) is (not paused), f"DEV_DIR is {release.DEV_DIR!r}, the store would find {sorted(found)}"
    assert found - {"carassistant", release.DEV_DIR} == set(), "an add-on the store would offer that nobody planned"
