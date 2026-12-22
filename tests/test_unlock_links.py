"""The app must never change a file OUTSIDE a folder through a link it finds inside it. A plugin's Python environment links to the system's Python, and the
data folder of a service belongs to the service's own user, who can put any link there."""

import os
import stat

import pytest

from carassistant import db, pluginsvc


def _outside(tmp_path, mode=0o755):
    file = tmp_path / "outside"
    file.write_text("keep me")
    os.chmod(file, mode)
    return file


def _untouched(file, mode=0o755):
    return file.read_text() == "keep me" and stat.S_IMODE(file.stat().st_mode) == mode


def test_a_factory_reset_leaves_the_linked_interpreter_alone(client, tmp_path):
    interpreter = _outside(tmp_path)
    bin_dir = pluginsvc.root() / "links-a" / "venv" / "bin"
    bin_dir.mkdir(parents=True)
    (bin_dir / "python").symlink_to(interpreter)
    (pluginsvc.root() / "links-a" / "venv" / "elsewhere").symlink_to(tmp_path)  # (a linked folder: not walked into either)
    pluginsvc.forget_all()
    assert not (pluginsvc.root() / "links-a").exists()
    assert _untouched(interpreter)


@pytest.mark.parametrize("name", ["settings.json", ".token"])
def test_a_link_in_the_folder_of_a_service_is_never_written_through(client, tmp_path, name):
    outside = _outside(tmp_path, 0o644)
    folder = pluginsvc.run_dir("links-b", 1)
    folder.mkdir(parents=True)
    (folder / name).symlink_to(outside)
    addon = {"id": 7, "addon_id": "links-b", "vehicle_id": 1, "kind": "integration", "m": {}, "vals": {}, "pkg_sha": None}
    if name == ".token":
        pluginsvc.write_token(addon, "a-token")
    else:
        with db.tx() as conn:
            pluginsvc._prepare_run(conn, addon)
    assert _untouched(outside, 0o644)
    assert (folder / name).is_file() and not (folder / name).is_symlink()
    assert stat.S_IMODE((folder / name).stat().st_mode) == 0o600
    assert not list(folder.glob("*.tmp"))


def test_a_linked_token_file_is_not_read(client, tmp_path):
    outside = _outside(tmp_path)
    folder = pluginsvc.run_dir("links-c", 1)
    folder.mkdir(parents=True)
    (folder / ".token").symlink_to(outside)
    assert pluginsvc._read_own(folder / ".token") == ""
    (folder / ".token").unlink()
    os.mkfifo(folder / ".token")  # a pipe would make a plain read wait for ever
    assert pluginsvc._read_own(folder / ".token") == ""
