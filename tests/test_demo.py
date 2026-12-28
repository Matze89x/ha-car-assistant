from carassistant import (
    connectors,
    db,
    summary,
)
from conftest import demo_car

# every key the Plugin API knows (as the live table names it)
VOCAB = (
    {live for live, *_ in connectors.NUMBERS.values()}
    | set(connectors.BOOLS)
    | {live for live, *_ in connectors.TEXTS.values()}
    | {"vin", "position", "ignition", "doors", "windows", "lights", "locked", "warnings", "tyre_pressure_bar", "measured_at"}
)
WALLBOX = {  # what a wallbox integration brings (tools/demo_data.wallbox_live), not part of the car itself
    "charge_session_kwh", "charge_session_minutes", "charge_voltage_v", "charge_current_a", "charge_phases", "charge_current_limit_a", "charge_total_kwh",
    "charge_temp_c", "charge_mode", "charge_fault",
}  # fmt: skip
EV_ONLY = {"battery_pct", "charge_power_kw", "charge_limit_pct", "charge_minutes_left", "charging", "plugged", "charge_state"}
HYBRID_ONLY = {
    "electric_range_km",
    "consumption_kwh",
}  # the electric part of a car with TWO energies: only the demo plug-in hybrid reports them (see test_plug_in_hybrid.py)
DIESEL_ONLY = {
    "adblue_level_pct", "adblue_range_km", "gearbox_oil_temp_c", "clutch_temp_c", "gear", "engine_rpm", "boost_bar", "rail_pressure_bar", "air_mass_g_s", "exhaust_temp_c", "nox_ppm", "dpf_temp_before_c", "dpf_temp_after_c", "dpf_pressure_hpa", "dpf_regen_l_since", "additive_level_pct", "dpf_soot_g", "dpf_regen_km_since", "dpf_regen_h_since", "dpf_regen_aborted", "oil_ash_g", "dpf_soot_warn_g", "dpf_soot_max_g", "oil_ash_max_g", "oil_level_pct", "oil_temp_c", "coolant_temp_c", "oil_warning", "oil_change_due_days", "oil_change_due_km", "service_due_km",
}  # fmt: skip


def test_demo_data_fills_every_area(client):
    """The made-up car that the demo backups are made from has data in every module and every page opens."""
    page = client.get("/vehicles/new").text
    assert "/vehicles/demo" in page  # "just have a look" asks first, then loads from the standard source
    vid = demo_car(client)
    with db.tx() as conn:
        for table in ("odometer", "service", "appointments", "mods", "parts", "tires", "tasks", "fuel", "trips", "counters", "live"):
            assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ?", (vid,)).fetchone()[0] > 0, table
        assert conn.execute("SELECT COUNT(*) FROM trip_points").fetchone()[0] > 0
        from carassistant import appicon, equipment

        assert appicon.has_custom(vid)  # a demo car has its own icon

        groups = equipment.groups(conn, vid)  # equipment in every area, with every status, codes and notes
        assert len(groups) == 12 and all(g["total"] >= 4 for g in groups)
        assert {r["status"] for g in groups for r in g["items"]} == set(equipment.STATUSES)
        assert all({r["status"] for r in g["items"]} == set(equipment.STATUSES) for g in groups)
        assert conn.execute("SELECT COUNT(*) FROM equipment WHERE vehicle_id = ? AND code != ''", (vid,)).fetchone()[0] > 20
        assert conn.execute("SELECT COUNT(*) FROM equipment WHERE vehicle_id = ? AND note != ''", (vid,)).fetchone()[0] > 5
        assert summary.current_odometer(conn, vid) > 80000
        for table in (
            "file_items",
            "fixed_costs",
            "vehicle_media",
            "vehicle_events",
            "vehicle_logs",
            "trip_summaries",
        ):  # every kind of data a car can have
            assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ?", (vid,)).fetchone()[0] > 0, table
        assert conn.execute("SELECT COUNT(*) FROM manual_pages WHERE vehicle_id = ?", (vid,)).fetchone()[0] >= 5  # a manual with chapters
        assert conn.execute("SELECT COUNT(*) FROM trips WHERE vehicle_id = ?", (vid,)).fetchone()[0] >= 30
        assert (
            conn.execute(
                "SELECT COUNT(DISTINCT trip_id) FROM trip_points WHERE trip_id IN (SELECT id FROM trips WHERE vehicle_id = ?)", (vid,)
            ).fetchone()[0]
            >= 8
        )
        assert (
            conn.execute("SELECT COUNT(*) FROM documents WHERE vehicle_id = ?", (vid,)).fetchone()[0] == 0
        )  # (a paper is a file: nothing is kept that was only read)
        assert (
            conn.execute(
                "SELECT COUNT(*) FROM file_items i JOIN file_folders f ON f.id = i.folder_id WHERE i.vehicle_id = ? AND f.name = 'Documents'",
                (vid,),
            ).fetchone()[0]
            == 8
        )  # the papers, the invoices among them, are files of the folder Documents
        assert {r["name"] for r in conn.execute("SELECT name FROM file_folders WHERE vehicle_id = ?", (vid,))} >= {
            "Documents",
            "Diagnostics",
            "Scans",
            "Photos",
        }
        live = {r["key"] for r in conn.execute("SELECT key FROM live WHERE vehicle_id = ?", (vid,))}
        assert not (VOCAB - WALLBOX - EV_ONLY - HYBRID_ONLY - live), "the diesel demo car leaves no field of the live vocabulary empty"
    for path in (
        "/files",
        "/fixed",
        "/manual",
        "/media",
    ):
        assert client.get(f"/v/{vid}{path}").status_code == 200, path
    for path in (
        "",
        "/service",
        "/fuel",
        "/trips",
        "/appointments",
        "/maintenance",
        "/parts",
        "/mods",
        "/tires",
        "/vehicle",
        "/costs",
        "/trips/1",
        "/widgets",
        "/security",
    ):
        assert client.get(f"/v/{vid}{path}").status_code == 200, path


def test_demo_css_variable_safe_area_is_embedded_aware(env):
    from pathlib import Path

    import carassistant

    css = (Path(carassistant.__file__).parent / "static" / "app.css").read_text()
    assert "html.embedded { --safe-top: 0px" in css and "env(safe-area-inset-top)" in css


def test_the_electric_demo_car_has_a_history_of_charging_sessions_and_a_glass_roof(client):
    vid = demo_car(client, electric=True)
    with db.tx() as conn:
        sessions = conn.execute("SELECT COUNT(*) FROM charge_sessions WHERE vehicle_id = ? AND ended IS NOT NULL", (vid,)).fetchone()[0]
        assert (
            sessions >= 15 and conn.execute("SELECT COUNT(*) FROM charge_samples").fetchone()[0] >= sessions * 6
        )  # a power curve for each
        assert {"charge_minutes_left", "charge_state", "battery_pct"} <= {
            r["key"] for r in conn.execute("SELECT key FROM live WHERE vehicle_id = ?", (vid,))
        }
        windows = conn.execute("SELECT value FROM live WHERE vehicle_id = ? AND key = 'windows'", (vid,)).fetchone()[0]
    assert "sunroof" in windows  # the picture of the car shows the roof
    with db.tx() as conn:
        live = {r["key"] for r in conn.execute("SELECT key FROM live WHERE vehicle_id = ?", (vid,))}
    empty = VOCAB - WALLBOX - DIESEL_ONLY - HYBRID_ONLY - live
    assert not empty, f"the electric demo car leaves no field of the live vocabulary empty: {sorted(empty)}"
    assert client.get(f"/v/{vid}/fuel").status_code == 200
    page = client.get(f"/v/{vid}/security").text
    assert (
        "ct-zone shut" in page and "ct-zone unk" not in page
    )  # the car from above shows every part as reported - the hood too: none is left "not reported"


def test_the_demo_cars_of_the_standard_source_restore_with_all_their_data_and_files(client):
    """The three backups that the app brings (stdsource/vehicles) are the demo cars with everything in them: papers, manual, photos, fixed costs, history."""
    from pathlib import Path

    from carassistant import config, fuelstats, soot, sources, summary, tripnames, vehiclebackup

    folder = Path(sources.__file__).parent / "stdsource" / "vehicles"
    for name, charges in (("demo-diesel.zip", False), ("demo-electric.zip", True), ("demo-hybrid.zip", True)):
        with db.tx() as conn:
            vid = vehiclebackup.restore(conn, (folder / name).read_bytes())

            def count(table: str, car: int = vid) -> int:
                return conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ?", (car,)).fetchone()[0]

            assert (
                count("file_items") >= 8
                and count("fixed_costs") == 7 + (name == "demo-electric.zip")
                and count("vehicle_media") == 3
                and count("trips") >= 30
            )
            assert count("vehicle_events") > 50 and count("trip_summaries") >= 12  # (the lines of a plugin log are not part of a backup)
            assert count("manual_pages") >= 5 and (count("charge_sessions") >= 15) == charges
            linked = conn.execute("SELECT COUNT(*) FROM charge_sessions WHERE vehicle_id = ? AND fuel_id IS NOT NULL", (vid,)).fetchone()[0]
            assert linked == count("charge_sessions")  # every charge of the car is the entry it was booked as (the restore keeps the link)
            energies = tuple(conn.execute("SELECT fuel_type, fuel2_type FROM vehicles WHERE id = ?", (vid,)).fetchone())
            assert (energies == ("petrol", "electric")) == (name == "demo-hybrid.zip")  # the plug-in hybrid: petrol AND electricity
            # who drove, own place names, what comes again, a contract to think of - and nothing that looks like a mistake
            drivers = {r[0] for r in conn.execute("SELECT driver FROM trips WHERE vehicle_id = ?", (vid,))}
            assert drivers == {"Alex", "Sam"} and tripnames.usual(conn, vid, "driver") == "Alex", name
            assert count("place_aliases") == 3 and not [r for r in summary.odometer_readings(conn, vid) if r["odd"]], name
            assert (
                conn.execute("SELECT COUNT(*) FROM appointments WHERE vehicle_id = ? AND repeat_unit IS NOT NULL", (vid,)).fetchone()[0]
                >= 4
            )
            assert (
                conn.execute("SELECT COUNT(*) FROM appointments WHERE vehicle_id = ? AND fixed_id IS NOT NULL", (vid,)).fetchone()[0] >= 1
            )
            if name == "demo-electric.zip":  # the charges follow the kilometres driven (they once said a third of what the car needs)
                assert 14 <= fuelstats.overall(conn, vid)["avg_per_100"] <= 20, fuelstats.overall(conn, vid)
                assert all(10 <= i.per_100 <= 26 for i in fuelstats.intervals(conn, vid)[-10:])
            assert len(soot.regens(conn, vid)) == (5 if name == "demo-diesel.zip" else 0), name  # (no settings of the car built before)
            live = {r["key"]: r["value"] for r in conn.execute("SELECT key, value FROM live WHERE vehicle_id = ?", (vid,))}
            if charges:  # what the wallbox says of the last charge is what the list of charges says
                last = conn.execute(
                    "SELECT energy_kwh FROM charge_sessions WHERE vehicle_id = ? ORDER BY started DESC LIMIT 1", (vid,)
                ).fetchone()[0]
                assert float(live["charge_session_kwh"]) == last, name
            titles = " ".join(
                r[0]
                for r in conn.execute(
                    "SELECT title FROM service WHERE vehicle_id = ? UNION ALL SELECT name FROM parts WHERE vehicle_id = ?", (vid, vid)
                )
            )
            assert ("Oil" in titles) == (name != "demo-electric.zip"), name  # an electric car has no engine oil
            docs = conn.execute("SELECT * FROM documents WHERE vehicle_id = ?", (vid,)).fetchall()
            media_files = [r["file"] for r in conn.execute("SELECT file FROM vehicle_media WHERE vehicle_id = ?", (vid,))]
        from carassistant import docfiles

        assert all(
            docfiles.path(vid, d).is_file() for d in docs
        )  # the papers came with their files (a car of an older format: into the folder Documents)
        assert all((config.files_dir() / "media" / str(vid) / f).is_file() for f in media_files)  # ... and the photos
        for path in ("/files", "/fixed", "/manual", "/media", "/security", "/trips"):
            assert client.get(f"/v/{vid}{path}").status_code == 200, (name, path)


def test_all_three_demo_cars_come_with_two_stored_diagnostic_scans():
    """The diagnosis tab of a freshly loaded demo car is not empty: every demo vehicle of the standard source carries the two scans of tools/demo_data.py."""
    import json
    import zipfile
    from pathlib import Path

    folder = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "stdsource" / "vehicles"
    for name in ("demo-diesel", "demo-electric", "demo-hybrid"):
        data = json.loads(zipfile.ZipFile(folder / f"{name}.zip").read("vehicle.json"))
        tables = data.get("tables", data)
        assert len(tables.get("vehicle_scans", [])) >= 2, name
