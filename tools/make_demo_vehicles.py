"""Build the demo vehicles (a diesel, an electric car and a plug-in hybrid) as vehicle backups for the sources repository.

Usage: python tools/make_demo_vehicles.py <output folder>      (writes demo-diesel.zip, demo-electric.zip and demo-hybrid.zip)

The app brings all three (stdsource/vehicles); the public sources repository offers them too, and a push there is the owner's decision - until a new file is there,
"Just have a look" takes the newer copy of the app (``demo_web``). After a new file:
copy it into stdsource/vehicles/, list it in that folder's index.json and write the new VERSION of the standard source (the checksum ``tools/sync_stdsource.py``
makes of every file - but run its checksum only, that tool would replace the copy with the public repository's).

Runs against a temporary data folder and the app's own export, so the files always have the current backup format. When the app has changed
a lot, restore a demo vehicle, adjust it and download its backup again - that new file replaces the old one.
"""

import json
import os
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
out = Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory() as tmp:
    os.environ["CARASSISTANT_DATA"] = tmp
    sys.path.insert(0, str(HERE.parent / "carassistant" / "app"))
    sys.path.insert(0, str(HERE))
    import demo_data as demo

    from carassistant import db, summary, vehiclebackup

    db.migrate()
    for electric, name, file in (
        (False, "Demo Diesel", "demo-diesel.zip"),
        (True, "Demo Electric", "demo-electric.zip"),
        ("phev", "Demo Hybrid", "demo-hybrid.zip"),
    ):
        with db.tx() as conn:
            vid = demo.create(conn, electric=electric is True, phev=electric == "phev")
            demo.dress(conn, vid, electric=electric is True, phev=electric == "phev")
            conn.execute("UPDATE vehicles SET name = ? WHERE id = ?", (name, vid))
            if not conn.execute("SELECT 1 FROM tasks WHERE vehicle_id = ?", (vid,)).fetchone():
                summary.seed_default_tasks(conn, vid)
            from carassistant import widgets

            first = widgets.layout(
                conn, vid
            )  # every widget of the Home starts small - except the fixed ones (attention, vehicle data, position): one full row
            widgets.save(
                conn, vid, [w.key for w in first], {w.key: ("m" if w.fixed else "s") for w in first}, {w.key for w in first if w.on}, {}
            )
            conn.execute("DELETE FROM vehicle_addons WHERE vehicle_id = ?", (vid,))
            conn.execute("DELETE FROM api_tokens WHERE vehicle_id = ?", (vid,))
            manifest = {
                "id": "demo-connector",
                "kind": "plugin",
                "name": "Demo connector",
                "version": "1",
                "description": "",
                "author": "",
                "homepage": "",
                "settings": [],
            }
            conn.execute(  # the car asks for its plugin: it is installed from the standard source (the package itself is never part of a backup)
                "INSERT INTO vehicle_addons(vehicle_id, kind, addon_id, manifest, status, settings, created_at, active, source_url) VALUES(?,?,?,?,?,?,?,0,?)",
                (
                    vid,
                    "plugin",
                    "demo-connector",
                    json.dumps(manifest),
                    "missing",
                    "{}",
                    "2026-01-01T00:00:00",
                    "https://github.com/Matze89x/ha-car-assistant-sources",
                ),
            )
            (out / file).write_bytes(vehiclebackup.export(conn, vid))
            conn.execute("DELETE FROM vehicles WHERE id = ?", (vid,))
            vehiclebackup.forget_settings(conn, vid)  # the next car gets the same number: it must not inherit this one's settings
        print("wrote", out / file)
