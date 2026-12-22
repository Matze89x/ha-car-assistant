"""Copies of package versions nothing uses are removed (pluginsvc.prune_packages): every update left one behind."""

import json
import os

from tests.test_web import create_vehicle

from carassistant import addons, db, pluginsvc


def _copy(folder, sha, age_hours):
    path = folder / sha
    path.mkdir(parents=True)
    (path / "main.py").write_text("x = 1\n" * 100)
    when = path.stat().st_mtime - age_hours * 3600
    os.utime(path, (when, when))
    os.chmod(path, 0o555)


def test_only_the_copy_in_use_and_the_one_before_stay(client):
    vid = create_vehicle(client)
    manifest = {"id": "copies-a", "kind": "plugin", "name": "Copies", "version": "3"}
    used = "c" * 16
    with db.tx() as conn:
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk = addons.add(conn, vid, addons.parse_package(json.dumps(manifest).encode()), source, None)
        conn.execute("UPDATE vehicle_addons SET pkg_sha = ? WHERE id = ?", (used + "0" * 48, pk))
    code = pluginsvc.root() / "copies-a" / "pkg"
    files = pluginsvc.files_root() / "copies-a"
    for sha, age in (("a" * 16, 72), ("b" * 16, 48), (used, 90), ("d" * 16, 0)):
        _copy(code, sha, age)
        _copy(files, sha, age)
    assert pluginsvc.prune_packages() > 0
    assert sorted(p.name for p in code.iterdir()) == ["b" * 16, used, "d" * 16]  # (the fresh one may be an install under way)
    assert sorted(p.name for p in files.iterdir()) == ["b" * 16, used, "d" * 16]
    assert pluginsvc.prune_packages() == 0
