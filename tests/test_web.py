import io
import re
import zipfile

from carassistant import backup, db, entities


def create_vehicle(client, name="My Car", fuel="diesel", second=""):
    """A car as the form creates it: the energy is chosen once and then locked, so a test that needs another one names it HERE."""
    r = client.post("/vehicles", data={"fuel2_type": second, "name": name, "fuel_type": fuel, "odometer": "50000", "plate": "B-XY 1"})
    assert r.status_code == 303, r.text
    from carassistant import db

    with db.tx() as conn:  # the address is /v/<name>; the tests work with the id
        return conn.execute("SELECT MAX(id) FROM vehicles").fetchone()[0]


def slug(vid: int) -> str:
    """The readable address part of a vehicle (what the pages link to)."""
    from carassistant import db, slugs

    with db.tx() as conn:
        return slugs.slug_of(conn, vid)


def allow_online():
    """The one permission to load from the internet, given (the station search asks for nothing without it)."""
    from carassistant import db, status

    with db.tx() as conn:
        db.set_setting(conn, status.MAP_SETTING, "1")


def test_dashboard_empty_and_welcome(client):
    r = client.get("/")
    assert r.status_code == 200 and "Welcome to Car Assistant" in r.text
    assert client.get("/healthz").json()["status"] == "ok"


def test_ingress_prefix_is_applied_to_links_and_redirects(client):
    prefix = "/api/hassio_ingress/abc123_-X"
    r = client.get("/", headers={"X-Ingress-Path": prefix})
    assert f'href="{prefix}/vehicles/new"' in r.text and f"{prefix}/static/app.css" in r.text
    r = client.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "Car"}, headers={"X-Ingress-Path": prefix})
    assert r.headers["location"] == f"{prefix}/setup/functions"
    # a forged prefix must never be reflected
    r = client.get("/", headers={"X-Ingress-Path": '"><script>alert(1)</script>'})
    assert "<script>alert" not in r.text


def test_guard_blocks_non_ingress_clients(env, monkeypatch):
    from fastapi.testclient import TestClient

    from carassistant.web import app

    monkeypatch.delenv("CARASSISTANT_DEV")
    assert TestClient(app).get("/").status_code == 403
    assert TestClient(app, client=("172.30.32.2", 1234)).get("/").status_code == 200


def test_vehicle_lifecycle_and_validation(client):
    vid = create_vehicle(client)
    page = client.get(f"/v/{vid}")
    assert page.status_code == 200 and "50,000" in page.text and "My Car" in page.text
    bad = client.post("/vehicles", data={"fuel2_type": "", "name": "", "fuel_type": "petrol"})
    assert bad.status_code == 400 and "Required field missing" in bad.text
    bad = client.post("/vehicles", data={"fuel_type": "petrol", "fuel2_type": "", "name": "x", "vin": "!!"})
    assert bad.status_code == 400
    r = client.post(f"/v/{vid}/vehicle", data={"name": "Renamed", "fuel_type": "petrol"})
    assert r.status_code == 303 and "Renamed" in client.get(f"/v/{vid}").text
    assert client.get("/v/999").status_code == 404
    assert client.post(f"/v/{vid}/archive").status_code == 303
    assert "Archived vehicles" in client.get("/").text
    assert client.post(f"/v/{vid}/delete").status_code == 303
    assert client.get(f"/v/{vid}").status_code == 404


def test_generic_entities_crud(client):
    vid = create_vehicle(client)
    for key, data in {
        "service": {"date": "2026-03-01", "title": "Oil change", "odometer_km": "51000", "cost": "120"},
        "mods": {"date": "2026-03-02", "title": "New exhaust"},
        "appointments": {"title": "TÜV", "due_date": "2027-03", "kind": "inspection"},
        "tires": {"name": "Winter set", "season": "winter"},
        "fuel": {"date": "2026-03-03", "odometer_km": "51100", "amount": "40", "price_per_unit": "1,6", "full_tank": "1"},
        "trips": {"date": "2026-03-04", "start_km": "51100", "end_km": "51140", "category": "business"},
        "tasks": {"title": "Wiper blades", "interval_months": "12"},
    }.items():
        r = client.post(f"/v/{vid}/{entities.url_name(key)}", data=data)
        assert r.status_code == 303, (key, r.text[:300])
        page = client.get(f"/v/{vid}/{entities.url_name(key)}")
        assert page.status_code == 200
    assert "Oil change" in client.get(f"/v/{vid}/service").text
    assert "03.2027" in client.get(f"/v/{vid}/appointments").text or "2027-03" in client.get(f"/v/{vid}/appointments").text
    assert client.get(f"/v/{vid}/nope").status_code == 404
    # validation error keeps the user's input and shows the message
    r = client.post(f"/v/{vid}/service", data={"date": "not-a-date", "title": "Keep me"})
    assert r.status_code == 400 and "Not a valid date" in r.text and "Keep me" in r.text
    # update + delete
    with db.tx() as conn:
        sid = conn.execute("SELECT id FROM service").fetchone()["id"]
    assert client.post(f"/v/{vid}/service/{sid}", data={"date": "2026-03-01", "title": "Edited"}).status_code == 303
    assert "Edited" in client.get(f"/v/{vid}/service").text
    assert client.post(f"/v/{vid}/service/{sid}/delete").status_code == 303
    assert "Edited" not in client.get(f"/v/{vid}/service").text


def test_cross_vehicle_isolation(client):
    a, b = create_vehicle(client, "A"), create_vehicle(client, "B")
    client.post(f"/v/{a}/service", data={"date": "2026-03-01", "title": "A only"})
    with db.tx() as conn:
        sid = conn.execute("SELECT id FROM service").fetchone()["id"]
    client.post(f"/v/{b}/service/{sid}/delete")  # wrong vehicle: must not delete
    assert "A only" in client.get(f"/v/{a}/service").text


def test_tasks_defaults_done_and_tire_mount(client):
    vid = create_vehicle(client)
    with db.tx() as conn:
        tid = conn.execute(
            "INSERT INTO tasks(vehicle_id, title, interval_km, interval_months) VALUES(?,?,?,?)", (vid, "Engine oil", 15000, 12)
        ).lastrowid
    assert client.post(f"/v/{vid}/maintenance/{tid}/done").status_code == 303
    with db.tx() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id = ?", (tid,)).fetchone()
    assert row["last_km"] == 50000 and row["last_date"]
    client.post(f"/v/{vid}/tires", data={"name": "S", "season": "summer"})
    client.post(f"/v/{vid}/tires", data={"name": "W", "season": "winter"})
    with db.tx() as conn:
        ids = [r["id"] for r in conn.execute("SELECT id FROM tires ORDER BY id")]
    client.post(f"/v/{vid}/tires/{ids[0]}/mount")
    client.post(f"/v/{vid}/tires/{ids[1]}/mount")
    with db.tx() as conn:
        mounted = [r["name"] for r in conn.execute("SELECT name FROM tires WHERE mounted = 1")]
    assert mounted == ["W"]


def test_report_page_and_trip_export(client):
    vid = create_vehicle(client)
    for date, km, amount in (("2026-01-01", 1000, 40), ("2026-02-01", 1500, 40)):
        client.post(
            f"/v/{vid}/fuel",
            data={"date": date, "odometer_km": str(km), "amount": str(amount), "price_total": "60", "full_tank": "1"},
        )
    page = client.get(f"/v/{vid}/costs")
    assert page.status_code == 200 and "8.0" in page.text
    client.post(f"/v/{vid}/trips", data={"date": "2026-03-04", "start_km": "100", "end_km": "140", "purpose": "Meeting"})
    pdf = client.get(f"/v/{vid}/trips-export.pdf?start=2026-01-01&end=2026-12-31")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")
    csv = client.get(f"/v/{vid}/trips-export.csv?start=2026-01-01&end=2026-12-31")
    assert csv.status_code == 200 and b"Meeting" in csv.content
    assert client.get(f"/v/{vid}/trips-export.xml").status_code == 404


def test_gpx_import_and_trip_detail(client):
    vid = create_vehicle(client)
    gpx = (
        b'<gpx xmlns="http://www.topografix.com/GPX/1/1"><trk><trkseg>'
        b'<trkpt lat="52.5" lon="13.4"><time>2026-05-01T07:00:00Z</time></trkpt>'
        b'<trkpt lat="52.6" lon="13.5"><time>2026-05-01T07:30:00Z</time></trkpt></trkseg></trk></gpx>'
    )
    r = client.post(f"/v/{vid}/trips-import", files={"gpx": ("t.gpx", gpx, "application/gpx+xml")}, data={"category": "private"})
    assert r.status_code == 303 and "m=saved" in r.headers["location"]
    with db.tx() as conn:
        tid = conn.execute("SELECT id FROM trips").fetchone()["id"]
    detail = client.get(f"/v/{vid}/trips/{tid}")
    assert detail.status_code == 200 and "<svg" in detail.text
    assert b"<trkpt" in client.get(f"/v/{vid}/trips/{tid}/track.gpx").content
    bad = client.post(f"/v/{vid}/trips-import", files={"gpx": ("t.gpx", b"nope", "text/xml")})
    assert "err.gpx_invalid" in bad.headers["location"]


def test_vehicle_photo(client):
    vid = create_vehicle(client)
    import io

    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(buf, "PNG")
    png = buf.getvalue()
    r = client.post(f"/v/{vid}/vehicle", data={"name": "P", "fuel_type": "petrol"}, files={"photo": ("p.png", png, "image/png")})
    assert r.status_code == 303
    assert client.get(f"/v/{vid}/photo").content == png
    r = client.post(f"/v/{vid}/vehicle", data={"name": "P", "fuel_type": "petrol"}, files={"photo": ("p.svg", b"<svg/>", "image/svg+xml")})
    assert r.status_code == 400  # SVG would allow script injection – not allowed


def test_calendar_and_stations_and_settings_pages(client):
    vid = create_vehicle(client)
    allow_online()  # (the search loads from the internet: only with the permission)
    client.post(f"/v/{vid}/appointments", data={"title": "HU", "due_date": "2027-05-20"})
    ics = client.get("/calendar.ics")
    assert b"BEGIN:VEVENT" in ics.content and ics.headers["content-type"].startswith("text/calendar")
    assert client.get(f"/v/{vid}/calendar.ics").status_code == 200
    assert client.get("/stations").headers["location"].endswith("/stations")  # the old address leads to the first car
    assert client.get(f"/v/{vid}/stations", follow_redirects=False).status_code == 303  # the stations are a part of the fuel page
    r = client.get(f"/v/{vid}/fuel?go=1&lat=95&lon=0&source=osm")
    assert r.status_code == 200 and "Invalid coordinates" in r.text
    assert client.get("/settings/design").status_code == 200
    assert client.post("/settings/notifications/test", data={"service": ""}).status_code in (303, 401)


def test_backup_roundtrip_and_malicious_archives(client, env):
    vid = create_vehicle(client, "Before")
    client.post(f"/v/{vid}/files/upload", files={"file": ("a.pdf", b"%PDF-data", "application/pdf")})
    data = client.get("/settings/backup.zip").content
    client.post(f"/v/{vid}/delete")
    assert client.get(f"/v/{vid}").status_code == 404
    r = client.post("/settings/restore", files={"backup": ("b.zip", data, "application/zip")}, data={"confirm": "1"})
    assert r.status_code == 303 and "restored" in r.headers["location"]
    assert "Before" in client.get(f"/v/{vid}").text
    assert (env / "files" / str(vid)).is_dir()
    assert list((env / "backups").glob("pre-restore-*.zip"))
    # rejects traversal, foreign archives and garbage; the live database must survive
    evil = io.BytesIO()
    with zipfile.ZipFile(evil, "w") as zf:
        zf.writestr("manifest.json", '{"app": "carassistant", "schema": 1}')
        zf.writestr("carassistant.db", b"x")
        zf.writestr("../../etc/passwd", "x")
    for payload in (evil.getvalue(), b"garbage"):
        try:
            backup.restore(payload)
        except backup.BackupError:
            pass
        else:
            raise AssertionError("malicious backup accepted")
    assert "Before" in client.get(f"/v/{vid}").text
    # restore requires explicit confirmation
    assert "err.required" in client.post("/settings/restore", files={"backup": ("b.zip", data, "application/zip")}).headers["location"]


def _direct(monkeypatch):
    from fastapi.testclient import TestClient

    from carassistant.web import app

    monkeypatch.delenv("CARASSISTANT_DEV")
    return TestClient(app, base_url="https://car.example.com", headers={"Origin": "https://car.example.com"}, follow_redirects=False)


def test_direct_access_is_locked_until_a_user_exists(env, monkeypatch):
    c = _direct(monkeypatch)
    page = c.get("/")
    assert page.status_code == 403 and "locked until a user exists" in page.text
    from carassistant import accounts, db

    with db.tx() as conn:
        accounts.create_user(conn, "owner", "a-long-password-12345", "Owner", True)
    assert c.get("/").status_code == 303  # now the login


def test_direct_post_requires_same_origin(env, monkeypatch):
    from carassistant import accounts, db

    with db.tx() as conn:
        accounts.create_user(conn, "owner", "a-long-password-12345", "Owner", True)
        session = accounts.create_session(conn, accounts.admin_id(conn))
    c = _direct(monkeypatch)
    cookies = {"ca_session": session}
    assert c.post("/settings/republish", cookies=cookies, headers={"Origin": "https://evil.example"}).status_code == 403
    assert c.post("/settings/republish", cookies=cookies).status_code in (303, 200)


def test_module_can_be_switched_off_and_on(client, conn, vehicle):
    conn.commit()
    assert client.get(f"/v/{vehicle}/parts").status_code == 200
    client.post(f"/v/{vehicle}/modules/parts", data={"enabled": "0"}, follow_redirects=False)
    assert client.get(f"/v/{vehicle}/parts").status_code == 404
    assert "/parts" not in client.get(f"/v/{vehicle}").text  # tab disappears
    client.post(f"/v/{vehicle}/modules/parts", data={"enabled": "1"}, follow_redirects=False)
    assert client.get(f"/v/{vehicle}/parts").status_code == 200


def test_core_modules_cannot_be_switched_off(client, conn, vehicle):
    conn.commit()
    r = client.post(f"/v/{vehicle}/modules/overview", data={"enabled": "0"}, follow_redirects=False)
    assert r.status_code == 303 and "err.choice" in r.headers["location"]  # refused, with the message
    assert client.get(f"/v/{vehicle}").status_code == 200


def test_single_vehicle_skips_list_and_switcher(client, conn, vehicle):
    conn.commit()
    r = client.get("/", follow_redirects=False)
    assert r.status_code == 303 and r.headers["location"].endswith(f"/v/{vehicle}")
    assert "switcher" not in client.get(f"/v/{vehicle}").text


def test_second_vehicle_shows_switcher(client, conn, vehicle):
    conn.commit()
    client.post("/vehicles", data={"fuel2_type": "", "name": "Zweitwagen", "fuel_type": "petrol"}, follow_redirects=False)
    page = client.get(f"/v/{vehicle}/more").text
    assert "cur-switch" in page and "Zweitwagen" in page
    assert client.get("/", follow_redirects=False).status_code == 200


def test_tankerkoenig_key_and_language_from_ui(client, env):
    from carassistant import config

    client.post("/settings/fuelkey", data={"id": "tankerkoenig", "api_key": "abc-123"}, follow_redirects=False)
    assert config.tankerkoenig_key() == "abc-123"
    assert "abc-123" not in client.get("/settings/system").text  # secret is never echoed
    assert "settings/fuelkey" not in client.get("/settings/system").text  # the keys are set on the fuel page now
    client.post("/settings/language", data={"language": "de"}, follow_redirects=False)
    assert config.language() == "de"


def test_mqtt_default_is_broker_from_supervisor_without_password(client, monkeypatch):
    from carassistant import config

    monkeypatch.setenv("MQTT_HOST", "core-mosquitto")
    assert config.mqtt_settings()["host"] == "core-mosquitto"
    client.post("/integrations/mqtt", data={"enabled": "1", "host": "broker.lan", "port": "1884"}, follow_redirects=False)
    assert config.mqtt_settings() == {"host": "broker.lan", "port": 1884, "tls": False, "user": None, "password": None}


def test_first_own_broker_switches_the_sensors_on_and_the_switch_is_always_there(client):
    from carassistant import config

    assert 'name="enabled"' in client.get("/settings/system").text  # also without a broker, so nobody has to save twice
    assert config.mqtt_discovery_enabled()  # on by default (no broker: nothing happens)
    client.post("/integrations/mqtt", data={"host": "broker.lan"}, follow_redirects=False)
    assert config.mqtt_discovery_enabled()
    client.post("/integrations/mqtt", data={"host": "broker.lan"}, follow_redirects=False)  # an explicit off stays off
    assert not config.mqtt_discovery_enabled()


def test_the_addon_option_switches_the_sensors_on_until_the_app_says_otherwise(client, monkeypatch):
    from carassistant import config

    monkeypatch.setenv("MQTT_SENSORS", "1")
    assert config.mqtt_discovery_enabled()
    client.post("/integrations/mqtt", data={}, follow_redirects=False)  # the switch in the app was saved off: that wins
    assert not config.mqtt_discovery_enabled()


def test_notifications_are_only_offered_on_an_https_page(client):
    from pathlib import Path

    js = (Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "static" / "push.js").read_text()
    assert 'location.protocol !== "https:"' in js and "btn.hidden = true" in js  # nothing is offered on a page that is not https


def test_the_notification_card_has_one_explanation_that_names_the_https_address(client, monkeypatch):
    """ONE explanation with the info symbol at the top of the card (docs/design.md, 4c): how and about what you are notified, and that it only works through
    the https address - without an address saved it says so, too. No second notice is put in by the script, no address and no link in it."""
    from pathlib import Path

    from carassistant import accounts, db, ha, i18n

    base = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "static"
    js = (base / "push.js").read_text()
    assert "sayInfo" not in js and "push-ico" not in js and "location.host" not in js and "a.href" not in js
    css = (base / "pc-core.css").read_text()
    assert (
        ".push-box [hidden] { display: none !important; }" in css
    )  # the buttons have their own display: without this rule "hidden" left them on the page
    for lang in ("en", "de"):
        t = i18n.translator(lang)
        assert "https" in t("notify.user_intro") and "https" in t("notify.user_intro_ext")  # the one sentence says it
        assert t("notify.user_intro_ext") != t("notify.user_intro")
    monkeypatch.setattr(ha, "network_port", lambda: (True, 8321))
    with db.tx() as conn:
        accounts.create_user(conn, "owner", "A-very-Long-Passw0rd!x", admin=True)
    ha._cache.clear()
    before = client.get("/settings/user").text
    client.post("/settings/external-url", data={"host": "auto.example.com"})
    page = client.get("/settings/user").text
    assert 'data-https="' not in page and "data-ext=" not in page and 'id="push-ico"' not in page
    assert page.count(i18n.translator("de")("notify.user_intro")) + page.count(i18n.translator("en")("notify.user_intro")) == 1
    assert before.count("notify.user_intro_ext") == 0  # (a text key never shows up in a page)


def test_a_manual_trip_is_checked_for_sense(client):
    url = f"/v/{create_vehicle(client)}/trips"
    base = {"date": "2020-01-02", "start_km": "1000", "end_km": "1100"}
    assert client.post(url, data=base, follow_redirects=False).status_code == 303
    for bad in ({"date": "2999-01-01"}, {"end_km": "9000"}, {"end_km": "900"}):
        assert client.post(url, data={**base, **bad}, follow_redirects=False).status_code == 400, bad


def test_counter_counts_from_start_to_current_odometer(client, conn, vehicle):
    from carassistant import summary

    summary.add_odometer(conn, vehicle, 12500)
    conn.commit()
    client.post(f"/v/{vehicle}/counters", data={"name": "Tax 2026", "kind": "tax", "start_date": "2026-01-01", "start_km": "10000"})
    page = client.get(f"/v/{vehicle}/trips?tab=counters").text  # the counters are a tab of the trips page
    assert 'id="counters"' in page and ("2.500" in page or "2,500" in page)
    assert client.get(f"/v/{vehicle}/counters", follow_redirects=False).headers["location"].endswith("/trips?tab=counters")


def test_parts_can_be_recorded(client, conn, vehicle):
    conn.commit()
    r = client.post(
        f"/v/{vehicle}/parts",
        data={"date": "2026-05-01", "name": "Brake pads", "part_number": "4G0698151", "cost": "89,90"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    assert "4G0698151" in client.get(f"/v/{vehicle}/parts").text


def _png(color=(10, 200, 100), size=(300, 200)):
    from PIL import Image

    buf = io.BytesIO()
    Image.new("RGB", size, color).save(buf, "PNG")
    return buf.getvalue()


def test_default_icon_sizes_and_manifest(client):
    vid = create_vehicle(client, "Roadster")
    assert client.get("/icon/48.png").headers["content-type"] == "image/png"
    assert client.get("/icon/999.png").status_code == 404
    assert client.get("/v/999/icon/48.png").status_code == 404
    page = client.get(f"/v/{vid}").text
    assert f"/v/{slug(vid)}/icon/48.png" in page and f"/v/{slug(vid)}/manifest.webmanifest" in page
    manifest = client.get(f"/v/{vid}/manifest.webmanifest", headers={"X-Ingress-Path": "/api/hassio_ingress/tok"}).json()
    assert manifest["name"] == "Roadster" and manifest["display"] == "standalone"
    assert manifest["start_url"] == f"/api/hassio_ingress/tok/app/{slug(vid)}"  # the car's own start address, readable
    assert manifest["scope"] == "/api/hassio_ingress/tok/"
    assert client.get("/manifest.webmanifest").json()["name"] == "Car Assistant"
    assert (
        '<meta name="apple-mobile-web-app-title" content="Car Assistant">' in client.get("/vehicles").text
    )  # the page without a car: "from Car Assistant"


def test_only_cars_have_icons_of_their_own(client):
    """The icon of the app cannot be changed (only the colours of its frame follow the design); every car can have its own."""
    from PIL import Image

    a, b = create_vehicle(client, "A"), create_vehicle(client, "B")
    default = client.get(f"/v/{a}/icon/192.png").content
    assert client.post("/settings/icon", files={"icon": ("mine.png", _png(), "image/png")}).status_code in (404, 405)  # no app-wide upload
    client.post(f"/v/{b}/icon", files={"icon": ("b.png", _png((200, 0, 30)), "image/png")})
    own = Image.open(io.BytesIO(client.get(f"/v/{b}/icon/192.png").content))
    assert own.size == (192, 192) and own.convert("RGB").getpixel((96, 96))[0] > 150  # the car has its own ...
    assert client.get(f"/v/{a}/icon/192.png").content == default  # ... the other car and the app keep theirs
    client.post(f"/v/{b}/icon/reset")
    assert client.get(f"/v/{b}/icon/192.png").content == default


def test_icon_upload_rejects_non_images(client):
    vid = create_vehicle(client)
    r = client.post(f"/v/{vid}/icon", files={"icon": ("x.png", b"<svg onload=alert(1)>", "image/png")})
    assert "err.file_type" in r.headers["location"]
    r = client.post(f"/v/{vid}/icon", files={"icon": ("big.png", b"0" * (6 * 1024 * 1024), "image/png")})
    assert "err.file_big" in r.headers["location"]
    r = client.post(f"/v/{vid}/icon", data={})
    assert "err.required" in r.headers["location"]


def test_factory_reset_needs_confirmation_and_wipes_everything(client, env):
    vid = create_vehicle(client)
    client.post(f"/v/{vid}/fuel", data={"date": "2026-01-01", "odometer_km": "50100", "amount": "40", "cost": "60"})
    (env / "files" / "photos").mkdir(parents=True, exist_ok=True)
    (env / "files" / "photos" / "1.png").write_bytes(b"x")
    assert client.post("/settings/reset", data={"confirm": "no"}).headers["location"].endswith("err.reset_confirm")
    assert client.get(f"/v/{vid}").status_code == 200  # nothing deleted without the word
    assert client.post("/settings/reset", data={"confirm": "RESET"}).status_code == 303
    from carassistant import db

    with db.tx() as conn:
        assert all(
            conn.execute(f'SELECT COUNT(*) FROM "{t[0]}"').fetchone()[0]
            == (1 if t[0] == "sources" else 0)  # (the standard source is the factory setting)
            for t in conn.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchall()
        )
    assert not (env / "files" / "photos" / "1.png").exists()
    assert client.get("/").headers["location"].endswith("/setup/language")  # like new: the first start asks for the language again
    client.post("/setup/language", data={"language": "en"})
    assert "Welcome to Car Assistant" in client.get("/").text
    # can be set up again
    assert client.post("/vehicles", data={"fuel2_type": "", "name": "Again", "fuel_type": "petrol"}).status_code == 303


def test_first_start_asks_for_the_language(env, client):
    from carassistant import db

    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.language'")
    r = client.get("/")
    assert r.status_code == 303 and r.headers["location"].endswith("/setup/language")
    page = client.get("/setup/language").text
    assert "English" in page and "Deutsch" in page
    assert client.post("/setup/language", data={"language": "de"}).headers["location"].endswith("/setup/welcome")  # step 2: the overview
    assert "Willkommen" in client.get("/").text  # German UI after choosing German
    assert client.post("/setup/language", data={"language": "xx"}).headers["location"].endswith("err.choice")


def test_language_choice_page_is_english_without_navigation(env, client):
    from carassistant import db

    with db.tx() as conn:
        db.set_setting(conn, "language", "de")
        conn.execute("DELETE FROM settings WHERE key = 'setup.language'")
    page = client.get("/setup/language").text
    assert (
        '<html lang="en"' in page
        and "Welcome" in page
        and "data-lang-switch" in page
        and "Weiteres" not in page
        and 'id="tabbar"' not in page
    )


def test_vehicle_can_be_deleted_from_its_edit_page_not_from_a_tiny_icon(client):
    from tests.test_web import create_vehicle, slug

    vid = create_vehicle(client, "Delete Me")
    cards = client.get("/vehicles").text
    assert f'action="/v/{slug(vid)}/delete"' in cards and 'class="vc-foot"' in cards  # the manage list (Weiteres -> Vehicles)
    edit = client.get(f"/settings/car?car={slug(vid)}").text
    assert f'action="/v/{slug(vid)}/delete"' in edit and 'class="small danger"' in edit
    assert client.post(f"/v/{slug(vid)}/delete", follow_redirects=False).status_code == 303
    assert f"/v/{slug(vid)}" not in client.get("/vehicles").text


def test_deleting_a_vehicle_removes_everything_that_belongs_to_it(client):
    from carassistant import config, db

    gone = create_vehicle(client, "Gone")
    kept = create_vehicle(client, "Kept")
    client.post(f"/v/{slug(gone)}/fuel", data={"date": "2024-01-01", "liters": "40", "price_total": "60", "odometer_km": "1000"})
    client.post("/integrations/api/tokens", data={"vehicle_id": str(gone), "name": "t"})
    folder = config.files_dir() / str(gone)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "doc.txt").write_text("x")
    with db.tx() as conn:
        conn.execute("INSERT INTO tasks(vehicle_id, title, interval_km) VALUES(?,?,?)", (gone, "Oil", 10000))
        conn.execute("INSERT INTO tasks(vehicle_id, title, interval_km) VALUES(?,?,?)", (kept, "Oil", 10000))
        tables = [
            r["name"]
            for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
            if any(c["name"] == "vehicle_id" for c in conn.execute(f"PRAGMA table_info({r['name']})"))
        ]
        assert "tasks" in tables and "api_tokens" in tables
        assert conn.execute("SELECT COUNT(*) FROM tasks WHERE vehicle_id = ?", (gone,)).fetchone()[0] > 0
    assert client.post(
        f"/v/{slug(kept)}/fuel", data={"date": "2024-01-02", "liters": "30", "price_total": "45", "odometer_km": "2000"}
    ).status_code in (200, 303)
    assert client.post(f"/v/{slug(gone)}/delete", follow_redirects=False).status_code == 303
    with db.tx() as conn:
        for table in tables:
            assert conn.execute(f"SELECT COUNT(*) FROM {table} WHERE vehicle_id = ?", (gone,)).fetchone()[0] == 0, table
        assert conn.execute("SELECT COUNT(*) FROM vehicles WHERE id = ?", (gone,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM tasks WHERE vehicle_id = ?", (kept,)).fetchone()[0] > 0  # the other car is untouched
    assert not folder.exists()


def test_tyre_sets_view_opens_on_summer_and_edit_is_one_form(client):
    vid = create_vehicle(client, "Tyres")
    base = f"/v/{slug(vid)}/tires"
    page = client.get(base).text
    assert "No tyre set for this season" in page and 'class="seg-tabs tv-tabs"' in page and "ps=winter" in page  # always the three tabs
    edit = client.get(f"{base}?edit=1").text
    assert 'id="tf"' in edit and "/tires/save" in edit and 'data-panel="winter"' in edit and "tp-dot" not in edit
    assert "data-rec-cancel" not in edit and "Add tyre set" in edit  # a blank set per season, no extra buttons
    client.post(base, data={"name": "Winter set", "season": "winter", "size": "205/55 R16"})
    page = client.get(f"{base}?ps=winter").text
    assert 'class="card tire-card' in page and "205/55 R16" in page and "Winter set" in page
    assert "Winter set" not in client.get(base).text  # the summer tab does not show it


def test_tyre_edit_saves_everything_at_once(client):
    vid = create_vehicle(client, "Tyres")
    base = f"/v/{slug(vid)}/tires"
    r = client.post(
        f"{base}/save",
        data={
            "view": "winter",
            "n_summer_name": "Summer set",
            "n_winter_name": "Winter",
            "n_winter_size": "205/55 R16",
            "p_winter_front": "2,5",
            "p_winter_rear": "2.7",
        },
        follow_redirects=False,
    )
    assert r.status_code == 303 and "ps=winter" in r.headers["location"]
    from carassistant import db

    with db.tx() as conn:
        rows = {x["name"]: x for x in conn.execute("SELECT * FROM tires WHERE vehicle_id = ?", (vid,))}
        assert set(rows) == {"Summer set", "Winter"} and rows["Winter"]["season"] == "winter" and rows["Winter"]["size"] == "205/55 R16"
        sid, wid = rows["Summer set"]["id"], rows["Winter"]["id"]
    page = client.get(f"{base}?ps=winter").text
    assert '<b class="mono">2.5</b>' in page and '<b class="mono">2.7</b>' in page  # the label of the set shows the recommended pressures
    assert "received from the vehicle" not in page  # no readings from the car: that block is not there at all
    client.post(f"{base}/save", data={"mounted": str(wid), f"t{wid}_name": "Winter set", f"t{sid}_name": "Summer set", "clear": str(sid)})
    with db.tx() as conn:
        left = [(x["name"], x["mounted"]) for x in conn.execute("SELECT name, mounted FROM tires WHERE vehicle_id = ?", (vid,))]
    assert left == [("Winter set", 1)]


def test_theme_changes_only_the_colour_file(client):
    import re

    from carassistant import themes

    assert "custom-light" in themes.available() and "default" in themes.available()
    vid = create_vehicle(client, "Themed")
    page = client.get(f"/v/{slug(vid)}").text
    assert "data-theme" not in page and "/themes/" not in page  # the default needs no extra file
    assert client.post("/settings/theme", data={"theme": "custom-light"}, follow_redirects=False).status_code == 303
    page = client.get(f"/v/{slug(vid)}").text
    assert 'data-theme="light"' in page and "/static/themes/light.css" in page
    client.post("/settings/theme", data={"theme": "../../etc/passwd"})  # unknown names are refused
    assert 'data-theme="light"' not in client.get(f"/v/{slug(vid)}").text
    css = (themes.THEMES_DIR / "light.css").read_text()
    known = set(re.findall(r"--[a-z-]+(?=:)", (themes.THEMES_DIR.parent / "app.css").read_text()))
    assert set(re.findall(r"--[a-z-]+(?=:)", css)) <= known  # a theme file only sets tokens the app defines


def test_no_fixed_brand_colours_outside_the_tokens():
    """Accent and status colours exist once (the :root tokens); everything else uses var(--…) so a theme can recolour the app."""
    import re
    from pathlib import Path

    static = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "static"
    for name in ("app.css", "pc-core.css"):
        css = (static / name).read_text(encoding="utf-8").split("/* theme picker")[0]  # the swatch previews are fixed on purpose
        css = re.sub(r":root\s*\{[^}]*\}", "", css)  # the token definitions themselves
        for bad in ("#e2001a", "226,0,26", "226, 0, 26", "#4ade80", "74,222,128", "74, 222, 128"):
            assert bad not in css.lower(), f"{name}: {bad} - use the token (docs/design.md)"


def test_tank_battery_capacity_and_12v_battery_are_separate_fields(client):
    vid = create_vehicle(client, "Energy")
    r = client.post(
        f"/v/{slug(vid)}/vehicle",
        data={"name": "Energy", "fuel_type": "hybrid", "tank_l": "45", "battery_kwh": "13,5", "battery": "AGM 70 Ah"},
        follow_redirects=False,
    )
    assert r.status_code == 303
    page = client.get(f"/v/{slug(vid)}/vehicle").text
    assert (
        "Energy</div>" in page and "45 L" in page and ">13.5 <small>kWh</small>" in page and "AGM 70 Ah" in page
    )  # (the battery stands on its tile)
    assert (
        "Tank size (L)" in client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
        and "Battery capacity (kWh)" in client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    )


def test_language_page_follows_the_chosen_language(env, client):
    from carassistant import db

    with db.tx() as conn:
        conn.execute("DELETE FROM settings WHERE key = 'setup.language'")
    de = client.get("/setup/language?lang=de").text
    assert "Willkommen" in de and 'value="de" selected' in de and 'id="tabbar"' not in de
    assert "Welcome" in client.get("/setup/language?lang=nope").text  # unknown codes fall back to English


def test_first_vehicle_page_is_a_cards_form_with_the_navigation(client):
    page = client.get("/vehicles/new").text
    assert 'class="vf-hero"' in page and 'class="season-pick fuel-pick"' in page and 'class="card fgroup basics"' in page
    assert 'id="tabbar"' in page  # the navigation stays (only the guide's own /setup pages have none)
    assert '<details class="card fgroup"' not in page and "photo-drop" not in page  # the first start asks for the basics only ...
    assert 'class="hint vf-later"' in page and "More → Vehicle passport" in page  # ... and says where everything else is filled in
    vid = create_vehicle(client)
    later = client.get("/vehicles/new").text
    assert 'id="tabbar"' in later
    assert (
        '<details class="card fgroup"' not in later and "photo-drop" not in later and 'class="hint vf-later"' in later
    )  # a later new car too: no folded groups, no photo box - all of it is filled in at the vehicle passport
    passport = client.get(f"/v/{vid}/vehicle?mode=form").text
    assert '<details class="card fgroup"' in passport and 'class="hint vf-later"' not in passport  # the passport has the groups


def test_external_url_is_entered_in_the_system_settings_but_only_with_a_user(client, monkeypatch):
    from carassistant import accounts, config, db

    config.forget_external()
    page = client.get("/settings/system").text
    assert (
        'id="external"' in page and "/settings/external-url" not in page
    )  # the card is there, but without a user it has no form, only the notice
    assert "Create a user first" in page
    res = client.post("/settings/external-url", data={"url": "https://auto.example.com"}, follow_redirects=False)
    assert "m=err.ext_needs_user" in res.headers["location"] and config.external_url() == ""  # refused: nobody could log in
    with db.tx() as conn:
        accounts.create_user(conn, "owner", "A-very-Long-Passw0rd!x", admin=True)  # now a login exists
    assert "/settings/external-url" in client.get("/settings/system").text  # and now the field is there
    for bad in (
        "http://auto.example.com",
        "https://auto.example.com/path",
        "https://u:p@auto.example.com",
        "https://auto.example.com?x=1",
        "auto.example.com",
    ):
        r = client.post("/settings/external-url", data={"url": bad}, follow_redirects=False)
        assert "m=err.ext_url" in r.headers["location"], bad
    assert client.post("/settings/external-url", data={"url": "https://auto.example.com/"}, follow_redirects=False).status_code == 303
    assert config.external_url() == "https://auto.example.com"
    client.post("/settings/external-url", data={"url": ""})  # empty removes it
    assert config.external_url() == ""


def test_direct_access_row_tells_the_truth(client, monkeypatch):
    from carassistant import accounts, db, ha

    system = lambda: client.get("/settings/system").text  # noqa: E731
    monkeypatch.setattr(ha, "network_port", lambda: (False, None))
    assert "Unknown (Home Assistant does not answer)" in system()
    monkeypatch.setattr(ha, "network_port", lambda: (True, None))
    assert ">Off<" in system()  # no port: the status lives under System
    monkeypatch.setattr(ha, "network_port", lambda: (True, 8321))
    assert "On, locked" in system()  # a port is set: the row lives under System (one place for the address too)
    with db.tx() as conn:
        accounts.create_user(conn, "owner", "a-long-pass-123", "Owner", True)
    page = system()  # a user protects it: no password option needed; the row is short: On, then the port
    assert ">On<" in page and "Port: <code>8321</code>" in page and "protected by users" not in page


def test_tyres_target_pressures_per_season_and_actual_values(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/tires"
    client.post(base, data={"name": "Winter set", "season": "winter", "size": "225/55 R17", "rear_size": "245/45 R18"})
    page = client.get(f"{base}?ps=winter&edit=1").text
    assert "Tyre pressure" in page and "Normal load" in page and "Fully loaded" in page
    assert "245/45 R18" in client.get(f"{base}?ps=winter").text  # the rear axle of its own
    r = client.post(
        f"{base}/pressure",
        data={"season": "winter", "front": "2,6", "rear": "2.8", "load_front": "3", "load_rear": "3.2"},
        follow_redirects=False,
    )
    assert r.status_code == 303 and "ps=winter" in r.headers["location"]
    winter = client.get(f"{base}?ps=winter&edit=1").text
    assert 'value="2.6"' in winter and 'value="2.8"' in winter and 'value="3.2"' in winter
    assert '<b class="mono">2.6</b>' in client.get(f"{base}?ps=winter").text  # the read-only view shows them in the label
    assert 'name="p_summer_front" inputmode="decimal" value=""' in winter  # every season has its own values
    assert client.post(f"{base}/pressure", data={"season": "bogus"}).status_code == 400
    client.post(f"{base}/pressure", data={"season": "winter", "front": "", "rear": "", "load_front": "", "load_rear": ""})
    assert 'name="p_winter_front" inputmode="decimal" value=""' in client.get(f"{base}?ps=winter&edit=1").text  # empty removes
    from carassistant import db

    with db.tx() as c:
        c.execute(
            "INSERT INTO live(vehicle_id, key, value, updated) VALUES (?, 'tyre_pressure_bar', ?, '2026-11-16T10:00:00')",
            (vid, '{"fl": 2.3, "fr": 2.4}'),
        )
    assert "2.3 <small>bar" in client.get(f"{base}?ps=winter").text


def test_storage_only_shown_when_filled(client):
    base = f"/v/{slug(create_vehicle(client))}/tires"
    client.post(base, data={"name": "Summer set", "season": "summer"})
    assert "Garage" not in client.get(base).text
    client.post(base, data={"name": "Winter set", "season": "winter", "storage": "Garage"})
    assert "Garage" in client.get(f"{base}?ps=winter").text


def test_instant_navigation_script_is_served_and_loaded_on_app_pages(client):
    vid = create_vehicle(client)
    page = client.get(f"/v/{slug(vid)}").text
    assert page.index("static/embed.js") < page.index("static/softnav.js")  # the listener registry comes first
    assert client.get("/static/softnav.js").status_code == 200


def test_about_page_shows_the_large_animated_logo(client):
    page = client.get("/about").text
    assert 'class="about-logo"' in page and "/about-logo.svg" in page
    svg = client.get("/about-logo.svg").text
    assert "@keyframes" in svg and "prefers-reduced-motion" in svg and "<script" not in svg  # animation only, no code


def test_app_icons_for_every_device(client):
    from io import BytesIO

    from PIL import Image

    def image(path):
        r = client.get(path)
        assert r.status_code == 200 and r.headers["content-type"] == "image/png", path
        return Image.open(BytesIO(r.content))

    assert image("/icon/180.png").mode == "RGB"  # iPhone: full square, no transparency (iOS would paint it black)
    tab = image("/icon/32.png")
    assert tab.size == (32, 32) and tab.mode == "RGBA" and tab.getpixel((0, 0))[3] == 0  # a browser tab: the rounded tile
    mask = image("/icon/maskable-512.png")
    assert mask.size == (512, 512) and mask.getpixel((0, 0))[:3] == (
        13,
        16,
        22,
    )  # Android: the tile inside the safe zone on the page colour
    manifest = client.get("/manifest.webmanifest").json()
    assert {(i["purpose"], i["sizes"]) for i in manifest["icons"]} == {(p, s) for p in ("any", "maskable") for s in ("192x192", "512x512")}
    assert client.get("/favicon.ico").status_code == 200 and client.get("/static/favicon.svg").status_code == 200
    page = client.get("/vehicles").text
    assert 'type="image/svg+xml"' in page and "favicon.svg" in page


def test_own_icons_win_over_the_default_look(client):
    """The default icon is on every page - except where an own icon was uploaded: a car's pages use that car's icon (its own home-screen app)."""
    import io

    from PIL import Image

    from carassistant import appicon

    vid = create_vehicle(client)
    png = io.BytesIO()
    Image.new("RGBA", (64, 64), (200, 30, 30, 255)).save(png, "PNG")
    car = f"/v/{slug(vid)}"
    assert 'type="image/svg+xml"' in client.get(car).text and 'type="image/svg+xml"' in client.get("/about").text  # the default look
    appicon.save_custom(png.getvalue(), vid)  # this car gets its own icon
    page = client.get(car).text
    assert 'type="image/svg+xml"' not in page and f"{car}/icon/180.png" in page and f"{car}/icon/48.png" in page  # its pages: its own icon
    assert 'type="image/svg+xml"' in client.get("/about").text  # the rest of the app keeps the default look
    manifest = client.get(f"{car}/manifest.webmanifest").json()
    assert any("maskable" in i["src"] for i in manifest["icons"]) and all(f"/v/{slug(vid)}/icon/" in i["src"] for i in manifest["icons"])


def test_every_car_is_a_web_app_of_its_own(client):
    a, b = create_vehicle(client, "Alpha"), create_vehicle(client, "Beta")
    ma = client.get(f"/v/{slug(a)}/manifest.webmanifest").json()
    mb = client.get(f"/v/{slug(b)}/manifest.webmanifest").json()
    assert ma["start_url"] == ma["id"] == f"/app/{slug(a)}" and mb["start_url"] == f"/app/{slug(b)}"  # its own start address
    assert ma["scope"] == mb["scope"] == "/"  # the whole app: no link leaves the web app (iOS would open a little browser)
    assert ma["name"] == "Alpha" and mb["name"] == "Beta" and ma["icons"][0]["src"].startswith(f"/v/{slug(a)}/icon/")
    system = client.get("/manifest.webmanifest").json()
    assert system["scope"] == "/" and system["name"] == "Car Assistant"
    js = client.get("/static/softnav.js").text
    assert (
        "syncHead" in js and "scopeOf" not in js
    )  # in an installed web app another car is a page of its own; in a browser tab the swap takes over icon, manifest and title


def test_the_built_in_icon_address_changes_with_the_app_version(client, monkeypatch):
    import re

    from carassistant import appicon

    first = appicon.revision(None)
    monkeypatch.setattr("carassistant.__version__", "9.9.9")
    assert appicon.revision(None) != first  # a new version: new icon addresses (iOS and every cache fetch it again)
    assert re.search(r"/icon/180\.png\?v=\d+", client.get("/about").text)


def test_icon_upload_is_centred_and_cut_to_a_square(tmp_path):
    import io

    from PIL import Image

    from carassistant import appicon

    wide = Image.new("RGB", (400, 100), (255, 0, 0))
    wide.paste((0, 0, 255), (150, 0, 250, 100))  # a blue square in the middle
    buf = io.BytesIO()
    wide.save(buf, "GIF")  # not a PNG: converted
    appicon.save_custom(buf.getvalue(), 7)
    stored = Image.open(appicon.custom_path(7)).convert("RGBA")
    assert stored.size == (100, 100)  # the middle part, full square, no bars
    assert stored.getpixel((50, 50))[3] == 255 and stored.getpixel((2, 2))[3] == 255
    appicon.reset(7)


def test_equipment_has_fixed_categories_and_own_features(client):
    from carassistant import db, equipment

    vid = create_vehicle(client)
    page = client.get(f"/v/{vid}/vehicle").text
    assert ('id="equipment"' in page and "Exterior" in page.replace("Außen", "Exterior")) or "Außen" in page  # fixed areas are always there
    assert (
        'name="category"' in page and "equipment/new" in page and "/equipment/starter" not in page and "eq-add" not in page
    )  # no starter, no new area
    with db.tx() as conn:
        groups = equipment.groups(conn, vid, "en")
        assert [g["key"] for g in groups] == list(equipment.KEYS) and all(g["total"] == 0 for g in groups)
    client.post(f"/v/{vid}/equipment/new", data={"category": "exterior", "title": "Roof box", "status": "retrofit", "code": "ab1"})
    client.post(
        f"/v/{vid}/equipment/new", data={"category": "nonsense", "title": "Mystery", "status": "series"}
    )  # unknown area -> the first one (comfort)
    with db.tx() as conn:
        by = {g["key"]: g for g in equipment.groups(conn, vid, "en")}
        item = by["exterior"]["items"][0]
        assert item["code"] == "AB1" and item["status"] == "retrofit" and by["comfort"]["total"] == 1 and by["exterior"]["fitted"] == 1
    client.post(
        f"/v/{vid}/equipment/item/{item['id']}", data={"title": "Roof box XL", "code": "", "status": "series", "category": "assist"}
    )
    with db.tx() as conn:
        by = {g["key"]: g for g in equipment.groups(conn, vid, "en")}
        assert by["exterior"]["total"] == 0 and by["assist"]["items"][0]["title"] == "Roof box XL"  # moved to another area
    client.post(f"/v/{vid}/equipment/item/{item['id']}", data={"del": "1"})
    with db.tx() as conn:
        assert equipment.groups(conn, vid, "en")[10]["total"] == 0
    assert "Search equipment" in client.get(f"/v/{vid}/vehicle").text or "Ausstattung" in client.get(f"/v/{vid}/vehicle").text


def test_equipment_categories_have_no_sort_handle(client):
    from carassistant import equipment

    vid = create_vehicle(client)
    page = client.get(f"/v/{vid}/vehicle").text
    assert 'class="grip"' not in page and "data-sortable" not in page  # the twelve fixed areas stay as they are
    assert page.count('class="eq"') >= len(equipment.KEYS)
    assert client.post(f"/v/{vid}/equipment/order", data={"order": "seats"}).status_code in (
        404,
        405,
    )  # no route to change the order any more


def test_trip_card_stats_and_track_json(client):
    from carassistant import db, trips

    vid = create_vehicle(client)
    with db.tx() as conn:
        tid = conn.execute(
            "INSERT INTO trips(vehicle_id, date, start_place, end_place, category, source, distance_km) VALUES(?, '2026-11-01', 'A', 'B', 'private', 'track', 1.0)",
            (vid,),
        ).lastrowid
        for i, (lat, lon, ts) in enumerate(
            [(50.0, 8.0, "2026-11-01T10:00:00+00:00"), (50.01, 8.0, "2026-11-01T10:01:00+00:00"), (50.02, 8.0, "2026-11-01T10:02:00+00:00")]
        ):
            conn.execute("INSERT INTO trip_points(trip_id, seq, lat, lon, ts) VALUES(?,?,?,?,?)", (tid, i, lat, lon, ts))
        data = trips.stats(trips.trip_points(conn, tid))
    assert data["minutes"] == 2.0 and 60 < data["avg_kmh"] < 70 and data["max_kmh"] >= data["avg_kmh"] and len(data["points"]) == 3
    r = client.get(f"/v/{vid}/trips/{tid}/track.json")
    assert r.status_code == 200 and r.json()["points"][1][2] > 0
    page = client.get(f"/v/{vid}/trips").text
    assert '<details class="trip"' in page and f"trips/{tid}/track.json" in page and "static/trips.js" in page


def test_extra_work_page_cards_and_reset(client):
    from carassistant import db

    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    page = client.get(f"{base}/maintenance").text
    assert "Maintenance" in page and "card sh" not in page  # no job yet: no tile on top
    client.post(f"{base}/maintenance", data={"title": "Oil change", "interval_km": "30000", "interval_months": "12", "keywords": "oil"})
    with db.tx() as conn:
        oil = conn.execute("SELECT id FROM tasks WHERE vehicle_id = ? AND title = 'Oil change'", (vid,)).fetchone()["id"]
    assert "ready-made" not in client.get(f"{base}/maintenance").text  # no guideline jobs: every car is different
    client.post(f"{base}/maintenance/{oil}/done", data={"km": "51000"})
    with db.tx() as conn:
        row = conn.execute("SELECT last_km, last_date FROM tasks WHERE id = ?", (oil,)).fetchone()
    assert row["last_km"] == 51000 and row["last_date"]
    page = client.get(f"{base}/maintenance").text
    assert "za-card" in page and "every 30" in page.replace(",", "").replace(".", "")
    assert "Current odometer" in page and 'class="card sh st-ok' in page  # the tile on top: all in order, the odometer only a small line


def test_manual_import_chapters_search_read_and_epub(client):
    import io
    import zipfile

    from carassistant import db, manual

    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/manual"
    assert "Import manual" in client.get(base).text
    text = "# Driving\n## Tyres\nCheck the tyre pressure every month. See page 2.\n\n## Lights\nHigh beam on the stalk.\n# Service\n## Oil\nOil every 30000 km.\n"
    r = client.post(f"{base}/import", files={"file": ("manual.md", text.encode(), "text/markdown")}, follow_redirects=False)
    assert r.status_code == 303
    page = client.get(base).text
    assert "Driving" in page and "Tyres" in page and "Oil" in page and "p. 1" in page
    hits = client.get(f"{base}?q=tyre pressure").text
    assert "<mark>tyre pressure</mark>" in hits.replace("Tyre pressure", "tyre pressure") or "tyre pressure" in hits.lower()
    read = client.get(f"{base}/read?page=1").text
    assert "Check the tyre pressure" in read and "Page 1 of" in read
    assert "Continue reading" in client.get(base).text  # the last page read is remembered
    assert (
        client.post(f"{base}/import", files={"file": ("x.exe", b"MZ", "application/octet-stream")}, follow_redirects=False).status_code
        == 303
    )
    epub = client.get(f"{base}/export.epub")
    assert epub.status_code == 200 and zipfile.ZipFile(io.BytesIO(epub.content)).read("mimetype") == b"application/epub+zip"
    # the EPUB we wrote can be read back
    r = client.post(f"{base}/import", files={"file": ("again.epub", epub.content, "application/epub+zip")}, follow_redirects=False)
    assert r.status_code == 303
    with db.tx() as conn:
        assert manual.info(conn, vid)["source_name"] == "again.epub" and manual.info(conn, vid)["pages"] >= 1
    client.post(f"{base}/delete")
    with db.tx() as conn:
        assert manual.info(conn, vid) is None


def test_attention_vehicle_data_and_position_stay_one_full_row(client):
    from carassistant import db, widgets

    vid = create_vehicle(client)
    with db.tx() as conn:
        first = widgets.layout(conn, vid)
        widgets.save(conn, vid, [w.key for w in first], {w.key: "s" for w in first}, {w.key for w in first}, {})  # everything asked small
        sizes = {w.key: w.size for w in widgets.layout(conn, vid)}
    assert sizes["attention"] == sizes["car_data"] == sizes["location"] == "m"
    assert sizes["security"] == "s" and sizes["trips"] == "s"  # the others may be small
    page = client.get(f"/v/{slug(vid)}").text
    assert "wd-slot m locked" in page or "locked" not in page  # a locked slot is marked when the widget shows


def test_a_new_car_starts_with_every_function_on(client):
    from carassistant import db, modules

    client.post("/vehicles", data={"fuel2_type": "", "name": "First", "fuel_type": "diesel"})
    with db.tx() as conn:
        vid = conn.execute("SELECT id FROM vehicles ORDER BY id").fetchone()["id"]
        assert (
            modules.vehicle_off(conn, vid) == set()
        )  # everything is on: the guide (and More -> Integrations) lets you switch off what you do not need
    assert 'name="recommended"' not in client.get("/vehicles/new").text  # (there is no reduced start set any more)


def test_setup_functions_step_follows_the_default_order_and_everything_is_on(client):
    from carassistant import modules

    client.post("/vehicles", data={"fuel2_type": "", "name": "First", "fuel_type": "diesel"})
    page = client.get("/setup/functions").text
    assert "Recommended" not in page and "When you need it" not in page  # one list, no group headings
    shown = re.findall(r'name="(?:on|group)" value="([a-z]+)"', page)
    rows = list(
        dict.fromkeys(modules.GROUP_OF.get(key, key) for key in modules.DEFAULT_ORDER)
    )  # (the Workshop and the Documents are ONE row each)
    assert shown == rows == ["trips", "security", "map", "fuel", "service", "tires", "appointments", "report", "papers"]
    # THE order: the bar first (Trips, Security, Map, Fuel), then what More lists - no row for the stations or the counters
    for key in rows:
        assert f'value="{key}" checked' in page, key  # every function is on to begin with
    assert 'value="stations"' not in page and "Fuel stations" not in page  # (the station search is a part of Fuel)


def test_every_function_of_the_first_start_says_in_one_short_sentence_what_it_is_for(client):
    """Step 3 and More -> Integrations show the same line under every function: what it is and what you get, in one short sentence - in both languages and
    in the wording of a combustion car and of an electric one."""
    from carassistant import i18n, modules

    for lang in ("en", "de"):
        for charge in (False, True):
            t = i18n.translator(lang, charge=charge)
            for module in (m for m in modules.MODULES if m.scope == "vehicle"):
                name, desc = t(f"mod.{module.key}.name"), t(f"mod.{module.key}.desc")
                assert desc.endswith(".") and 25 <= len(desc) <= 125, (lang, charge, module.key, desc)
                assert name.lower() not in (desc.lower().rstrip("."),), (lang, charge, module.key)  # more than the name said again
    for lang, word in (("en", "Integrations"), ("de", "Integrationen")):
        intro = i18n.translator(lang)("setup.fn_intro")
        assert word in intro and ("hides" in intro or "blendet" in intro), (lang, intro)  # where to change it, and that nothing is lost


def test_the_first_start_of_an_electric_car_uses_the_charging_words_under_its_functions(client):
    client.post("/vehicles", data={"fuel2_type": "", "name": "Plug", "fuel_type": "electric"})
    page = client.get("/setup/functions").text
    assert "Every charging session" in page and "Every fill-up" not in page


def test_trips_are_cards_under_period_headings_with_search_and_export_periods(client):
    from datetime import date, timedelta

    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/trips"
    today, old = date.today(), date.today() - timedelta(days=90)
    client.post(
        base,
        data={
            "date": today.isoformat(),
            "start_place": "Home",
            "end_place": "Office",
            "start_km": "100",
            "end_km": "130",
            "category": "business",
        },
    )
    client.post(base, data={"date": old.isoformat(), "start_place": "Lake", "end_place": "Home", "category": "private"})
    page = client.get(base).text
    assert page.count('<article class="rec trip-card"') >= 2 and "Today" in page and 'class="rec-month"' in page
    assert "Home" in page and "30" in page  # the distance of the first trip
    found = client.get(f"{base}?q=Lake").text
    assert "Lake" in found and "Office" not in found.split('id="trips"')[1]  # the search works over all trips
    for rng in ("all", "7d", "30d", "year", "custom"):
        r = client.get(f"/v/{slug(vid)}/trips-export.csv?range={rng}")
        assert r.status_code == 200 and "text/csv" in r.headers["content-type"]
    week = client.get(f"/v/{slug(vid)}/trips-export.csv?range=7d").text
    assert "Home" in week and "Lake" not in week  # only the last seven days


def test_an_own_picture_gets_the_coloured_frame_in_every_size(client):
    """Your logo or photo is put into the frame of the real icon (red top left, green bottom right) - favicon, iPhone and web-app sizes alike."""
    from PIL import Image

    vid = create_vehicle(client, "Framed")
    client.post(f"/v/{vid}/icon", files={"icon": ("c.png", _png((30, 90, 200), (400, 400)), "image/png")})
    for size in (32, 192, 512):
        icon = Image.open(io.BytesIO(client.get(f"/v/{vid}/icon/{size}.png").content)).convert("RGBA")
        edge = round(size * 0.02)
        centre = icon.getpixel((size // 2, size // 2))
        assert centre[2] > 150 and centre[0] < 80  # the picture is inside ...
        assert icon.getpixel((0, 0))[3] == 0  # ... the corners of the tile are transparent ...
        left, right = icon.getpixel((edge, size // 2)), icon.getpixel((size - 1 - edge, size // 2))
        assert left[0] > left[1] and right[1] > right[0]  # ... and the edge runs from red (left) to green (right)
    phone = Image.open(io.BytesIO(client.get(f"/v/{vid}/icon/180.png").content))
    assert phone.mode == "RGB"  # iOS paints transparency black: no alpha there
    maskable = Image.open(io.BytesIO(client.get(f"/v/{vid}/icon/maskable-512.png").content))
    assert maskable.size == (512, 512)


def test_the_address_is_typed_without_the_scheme_and_always_https(client):
    from carassistant import accounts, db

    with db.tx() as conn:
        accounts.create_user(conn, "owner", "A-very-Long-Passw0rd!x", admin=True)
    client.post("/settings/external-url", data={"host": "auto.example.com"})
    from carassistant import config

    assert config.external_url() == "https://auto.example.com"
    page = client.get("/settings/system").text
    # the scheme is a segment of the field
    assert '<span class="unit" aria-hidden="true">https://</span>' in page and 'value="auto.example.com"' in page
    for bad in ("http://auto.example.com", "auto.example.com/path"):
        r = client.post("/settings/external-url", data={"host": bad}, follow_redirects=False)
        assert "err.ext_url" in r.headers["location"] or "error" in r.headers["location"].lower()
    assert config.external_url() == "https://auto.example.com"  # the refused ones changed nothing
    client.post("/settings/external-url", data={"host": ""})
    assert config.external_url() == ""


def test_passkeys_and_notifications_wait_for_the_saved_address(client, monkeypatch):
    from carassistant import accounts, db, ha

    monkeypatch.setattr(ha, "network_port", lambda: (True, 8321))
    with db.tx() as conn:
        accounts.create_user(conn, "owner", "A-very-Long-Passw0rd!x", admin=True)
    ha._cache.clear()
    page = client.get("/settings/user").text
    assert 'id="notifications"' not in page and 'id="pk-add"' not in page  # a port, but no address under System yet
    assert 'id="access"' not in page
    client.post("/settings/external-url", data={"host": "auto.example.com"})
    page = client.get("/settings/user").text
    assert 'id="notifications"' in page  # now they are offered


def _dummy_package(pages=4, offset=2, with_index=True, bad_image=False):
    """A package made of made-up pictures (never real manual content)."""
    import gzip
    import io
    import json
    import zipfile

    fake = b"\x00\x00\x00\x1cftypavif" + b"\x00" * 24
    chapters = [
        {"t": "Basics", "p": 3, "g": "Part One", "c": [{"t": "Lights", "p": 4}]},
        {"t": "Service", "p": 2},
    ]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("pack/meta.json", json.dumps({"title": "Example manual", "pages": pages, "offset": offset, "chapters": chapters}))
        for i in range(1, pages + 1):
            z.writestr(f"pack/p/{i:03d}.avif", b"not a picture" if bad_image and i == 2 else fake + bytes([i]))
        if with_index:
            index = [{"p": i, "t": f"Text of page {i}. See page 1 for the lamp."} for i in range(1, pages + 1)]
            z.writestr("pack/index.json.gz", gzip.compress(json.dumps(index).encode()))
    return buf.getvalue()


def test_manual_package_with_page_images(client):
    from carassistant import config, db, manual

    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/manual"
    up = {"file": ("pack.zip", _dummy_package(), "application/zip")}
    assert client.post(f"{base}/import", files=up, follow_redirects=False).status_code == 303
    with db.tx() as conn:
        meta = manual.info(conn, vid)
        assert (meta["pages"], meta["page_offset"], meta["images"], meta["title"]) == (4, 2, 4, "Example manual")
        assert [r["depth"] for r in conn.execute("SELECT depth FROM manual_chapters WHERE vehicle_id = ? ORDER BY sort", (vid,))] == [
            0,
            1,
            0,
        ]
    assert (config.files_dir() / "manual" / str(vid) / "0003.avif").is_file()
    page = client.get(base).text
    assert "Part One" in page and "Lights" in page and "mi-sub" in page and "p. 1<" in page  # printed numbers: file page 3 - offset 2
    # the page as image, with the switch; the text view links 'page 1' to the file page 1 + offset 2 = 3
    read = client.get(f"{base}/read?page=3").text
    assert f"{base}/image/3" in read and "Page image" in read and "Page 1 of 2" in read
    text = client.get(f"{base}/read?page=3&view=text").text
    assert "Text of <a" in text and f"{base}/read?page=3&amp;view=text" in text
    img = client.get(f"{base}/image/3")
    assert img.status_code == 200 and img.headers["content-type"] == "image/avif"
    assert client.get(f"{base}/image/99").status_code == 404
    assert "Text of page 2" in client.get(f"{base}?q=Text of page 2").text
    # a new import replaces; a text-only package works, and the old images are gone
    up = {"file": ("again.zip", _dummy_package(pages=3, with_index=True), "application/zip")}
    client.post(f"{base}/import", files=up, follow_redirects=False)
    assert client.get(f"{base}/image/4").status_code == 404
    client.post(f"{base}/delete")
    assert not (config.files_dir() / "manual" / str(vid)).exists()


def test_manual_package_is_checked(client):
    import io
    import zipfile

    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/manual"
    empty = io.BytesIO()
    with zipfile.ZipFile(empty, "w") as z:
        z.writestr("readme.txt", "no meta")
    for data in (_dummy_package(bad_image=True), empty.getvalue(), b"PK-not-a-zip"):
        r = client.post(f"{base}/import", files={"file": ("x.zip", data, "application/zip")}, follow_redirects=False)
        assert r.status_code == 303 and "m=" in r.headers["location"] and "m=saved" not in r.headers["location"]
    from carassistant import db, manual

    with db.tx() as conn:
        assert manual.info(conn, vid) is None


def test_manual_package_simple_form_numbered_pictures_only(client):
    import io
    import zipfile

    from carassistant import db, manual

    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/manual"
    fake = b"\x00\x00\x00\x1cftypavif" + b"\x00" * 24
    for layout in ("{:03d}.avif", "book/{:03d}.avif", "p/{:03d}.avif"):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("__MACOSX/._001.avif", b"junk")
            for i in range(1, 4):
                z.writestr(layout.format(i), fake + bytes([i]))
        r = client.post(f"{base}/import", files={"file": ("My_Manual.zip", buf.getvalue(), "application/zip")}, follow_redirects=False)
        assert "m=saved" in r.headers["location"], layout
        with db.tx() as conn:
            meta = manual.info(conn, vid)
            assert (meta["pages"], meta["images"], meta["page_offset"], meta["title"]) == (3, 3, 0, "My Manual")
        assert client.get(f"{base}/image/3").status_code == 200
        assert f"{base}/image/2" in client.get(f"{base}/read?page=2").text


def test_manual_page_references_are_tappable_on_the_image(client):
    import gzip
    import io
    import json
    import zipfile

    from carassistant import db, manual

    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}/manual"
    fake = b"\x00\x00\x00\x1cftypavif" + b"\x00" * 24
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("meta.json", json.dumps({"pages": 4, "offset": 2}))
        for i in range(1, 5):
            z.writestr(f"p/{i:03d}.avif", fake + bytes([i]))
        boxes = {"x": [[1, 100, 200, 300, 230], [2, 10, 10, 50, 30], [99, 1, 1, 2, 2], [3, 500, 500, 400, 600], ["x", 1, 2, 3, 4]]}
        z.writestr("t/003.json.gz", gzip.compress(json.dumps(boxes).encode()))
        z.writestr("t/004.json.gz", b"not gzip")
    r = client.post(f"{base}/import", files={"file": ("pack.zip", buf.getvalue(), "application/zip")}, follow_redirects=False)
    assert "m=saved" in r.headers["location"]
    page = client.get(f"{base}/read?page=3").text
    # printed 1 -> file page 3, printed 2 -> file page 4; 99 is outside the book, the reversed box and the odd entry are dropped
    assert page.count('class="mn-ref"') == 2
    assert f'href="{base}/read?page=3&amp;view=image"' in page and f'href="{base}/read?page=4&amp;view=image"' in page
    assert 'x="98" y="199" width="204" height="32"' in page and 'aria-label="page 1"' in page
    assert 'class="mn-ref"' not in client.get(f"{base}/read?page=2").text
    assert 'class="mn-ref"' not in client.get(f"{base}/read?page=3&view=text").text
    with db.tx() as conn:
        assert conn.execute("SELECT refs FROM manual_pages WHERE vehicle_id = ? AND page = 4", (vid,)).fetchone()["refs"] == ""
        assert manual.info(conn, vid)["images"] == 4


def test_report_period_filter(client):
    base = f"/v/{slug(create_vehicle(client))}/costs"
    page = client.get(base).text
    assert "Months" in page and "Days" in page and "Weeks" in page
    page = client.get(f"{base}?g=week&n=8").text
    assert 'class="on" aria-current="page"><svg' in page and "<span>Weeks</span>" in page and '<option value="8" selected>' in page
    assert client.get(f"{base}?g=bogus&n=7").status_code == 200  # unknown values fall back to the defaults


def test_navigation_editor_icon_choices_are_rendered_once(client):
    page = client.get(f"/v/{slug(create_vehicle(client))}/integrations").text
    assert page.count('id="pk-tpl"') == 1 and page.count('class="pickgrid"') >= 4  # the grids are filled by script when opened
    assert page.count('type="radio"') < 100  # not forty icons in every row


def test_passport_with_first_registration_but_no_inspection_appointment(client):
    vid = create_vehicle(client, "Estimate")
    client.post(f"/v/{slug(vid)}/vehicle", data={"name": "Estimate", "fuel_type": "diesel", "first_reg": "2017-08-17"})
    r = client.get(f"/v/{slug(vid)}/vehicle")
    assert r.status_code == 200


def test_google_search_helper_is_off_until_switched_on(client):
    vid = create_vehicle(client, "Search")
    page = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    assert "lookup.js" not in page
    assert client.post("/settings/google", data={"help": "1"}).status_code == 303
    page = client.get(f"/v/{slug(vid)}/vehicle?mode=form").text
    assert "static/lookup.js" in page
    assert 'name="help" value="1" checked' in client.get("/settings/system").text.replace("\n", " ")


def test_report_page_lists_the_costs_and_filters_by_category(client):
    from datetime import date

    car = slug(create_vehicle(client))
    today = date.today().isoformat()
    client.post(f"/v/{car}/service", data={"date": today, "title": "Brake pads", "cost": "250"})
    client.post(f"/v/{car}/fuel", data={"date": today, "amount": "30", "price_total": "55", "station": "Corner"})
    page = client.get(f"/v/{car}/costs").text
    assert "Brake pads" in page and "Corner" in page and "305.00" in page
    listing = client.get(f"/v/{car}/costs?c=service").text.split('id="rp-list"')[1].split("</section>")[0]
    assert "Brake pads" in listing and "Corner" not in listing


def test_car_web_app_shows_one_car_only_and_can_be_left(client):
    one = slug(create_vehicle(client, "First Car"))
    two = slug(create_vehicle(client, "Second Car"))
    manifest = client.get(f"/v/{one}/manifest.webmanifest").json()
    assert manifest["start_url"].endswith(f"/app/{one}") and manifest["scope"].endswith("/") and "/v/" not in manifest["scope"]
    assert 'class="cur-switch"' in client.get(f"/v/{one}").text  # normally the car can be switched
    assert 'class="ph-s" data-car' in client.get(f"/v/{one}/service").text  # ... and the name is shown under the title
    page = client.get(f"/app/{one}")  # the car's own address: shown there, no redirect, device remembers it
    assert page.status_code == 200 and "ca_car" in page.headers.get("set-cookie", "")
    home = client.get(f"/v/{one}").text
    assert 'class="car-app"' in home.split("<body")[0]  # the page says it is the car's own app ...
    assert (
        'class="cur-switch"' in home and f"/v/{two}" in home
    )  # ... the sign stays in the page: only the installed app hides it (``html.is-app.car-app``, CSS), a tab with a left-over cookie keeps it
    assert "app-all" not in client.get(f"/v/{one}/more").text  # nothing about it at the bottom of More
    assert (
        'class="ph-s" data-car' in client.get(f"/v/{one}/service").text
    )  # (the name line holds the sign; the CSS drops it in the car's own app)
    assert 'href="/app-all"' in client.get("/settings/user").text  # the way back to all cars is on the User tab
    assert "is-app" in client.get("/static/embed.js").text
    css = client.get("/static/pc-core.css").text
    assert "html.is-app.car-app .cur-switch{display:none" in css  # ONLY the installed app of one car drops the "change car" sign ...
    assert "html.is-app .cur-switch" not in css  # ... never every installed app (Home Assistant itself can be one)
    for line in (
        css.splitlines()
    ):  # the name line of the car goes only in the installed app of one car on a phone (the owner's wish), never anywhere else
        if ".ph-s[data-car]" in line:
            assert "html.is-app.car-app" in line
    assert "--app-gap:30px" in client.get("/static/pc-core.css").text  # ... and starts below the status bar with one adjustable distance
    root = client.get("/", follow_redirects=False)
    assert root.status_code == 303 and root.headers["location"].endswith(f"/v/{one}")
    assert client.get("/app/nonsense").status_code == 404
    left = client.get("/app-all", follow_redirects=False)
    assert left.status_code == 303 and "ca_car" in left.headers.get("set-cookie", "")
    client.cookies.clear()
    assert 'class="cur-switch"' in client.get(f"/v/{one}").text and 'class="car-app"' not in client.get(f"/v/{one}").text.split("<body")[0]


def test_a_tyre_set_needs_a_name_when_saved_from_the_edit_page(client):
    vid = create_vehicle(client)
    data = {"view": "allseason", "n_allseason_size": "225/45 R17", "n_allseason_name": ""}
    assert client.post(f"/v/{vid}/tires/save", data=data).status_code == 400  # no made-up heading
    ok = client.post(f"/v/{vid}/tires/save", data={**data, "n_allseason_name": "All-season set"}, follow_redirects=False)
    assert ok.status_code == 303


def test_one_tyre_set_per_season(client):
    vid = create_vehicle(client)
    assert client.post(f"/v/{vid}/tires", data={"name": "S1", "season": "summer"}, follow_redirects=False).status_code == 303
    assert client.post(f"/v/{vid}/tires", data={"name": "S2", "season": "summer"}).status_code == 400  # one each
    client.post(f"/v/{vid}/tires/save", data={"view": "summer", "n_summer_name": "S3"})
    from carassistant import db

    with db.tx() as conn:
        assert conn.execute("SELECT COUNT(*) FROM tires WHERE vehicle_id = ? AND season = 'summer'", (vid,)).fetchone()[0] == 1
    assert "te-more" not in client.get(f"/v/{vid}/tires?edit=1&ps=summer").text  # no "add another set"


def test_the_station_list_shows_ten_then_more_and_marks_the_closed(client, monkeypatch):
    from carassistant import stations

    vid = create_vehicle(client, "Pump Car")
    allow_online()  # (the search loads from the internet: only with the permission)
    from carassistant import db

    with db.tx() as conn:
        conn.execute("INSERT INTO live(vehicle_id, key, value, updated) VALUES(?, 'position', '52.5,13.4', datetime('now'))", (vid,))
    found = [
        stations.Station(f"Station {n}", "", "Main St. 1, 12345 Town", 52.5, 13.4, 1.0 + n, 1.800 + n / 1000, n != 0) for n in range(12)
    ]
    monkeypatch.setattr(stations, "nearby", lambda *a, **k: (found, "tankerkoenig"))
    page = client.get(f"/v/{slug(vid)}/fuel?go=1&sort=price").text
    assert (
        page.count('<div class="stn "')
        + page.count('<div class="stn"')
        + page.count('<div class="stn best')
        + page.count('<div class="stn closed')
        == 12
        and 'class="stn-more"' in page
        and "2 more" in page
    )  # ten, then the rest behind one click
    assert "stn closed" in page and "sort=distance" in page  # the closed one is dimmed; the switch between price and distance
    first_best = page.index("stn best")
    assert "Station 1" in page[first_best : first_best + 600]  # the cheapest OPEN station is the green one, not the closed one


def test_a_group_of_the_vehicle_passport_with_nothing_in_it_has_no_heading_and_no_search_without_features(client):
    vid = create_vehicle(client)
    page = client.get(f"/v/{vid}/vehicle").text
    assert 'class="vd-g g' not in page  # nothing entered but what the tiles say: neither a group nor its heading
    assert 'id="eq-search"' not in page  # no feature yet: nothing to search
    client.post(
        f"/v/{vid}/vehicle", data={"name": "My Car", "fuel_type": "petrol", "first_reg": "2020-05-04", "engine_code": "XYZ", "tank_l": "50"}
    )
    page = client.get(f"/v/{vid}/vehicle").text
    assert all(f'class="vd-g g{n}"' in page for n in (1, 2, 3))  # the groups come back with their values
    client.post(f"/v/{vid}/equipment/new", data={"category": "exterior", "title": "Roof box", "status": "retrofit", "code": "ab1"})
    assert 'id="eq-search"' in client.get(f"/v/{vid}/vehicle").text


def test_a_page_with_nothing_on_it_shows_the_empty_card_with_the_symbol_and_one_sentence(client):
    vid = create_vehicle(client)
    for kind in ("mods", "fuel", "trips", "parts", "tires", "tasks", "appointments"):
        page = client.get(f"/v/{slug(vid)}/{entities.url_name(kind)}").text
        assert 'class="card empty-state"' in page, f"{kind}: an empty page is the card with the symbol, not a bare line of text"
    report = client.get(f"/v/{slug(vid)}/costs").text
    assert 'class="empty-state"' in report and 'class="muted">' + "In this period" not in report


def test_the_sources_and_add_pages_are_built_from_the_plugin_tile_and_the_empty_card(client):
    vid = create_vehicle(client)
    for kind in ("plugin", "integration"):
        page = client.get(f"/v/{slug(vid)}/{kind}s/sources").text
        assert (
            'class="card addon srcbox"' in page and 'class="pk-grid one"' in page
        )  # a source is a tile like a plugin: head, state, one line of buttons
        assert 'class="addon-bar"' in page and "lite-lbl" in page and "pk-foot" not in page
        add = client.get(f"/v/{slug(vid)}/{kind}s/add").text
        assert 'class="card empty-state"' in add  # no package known yet: the empty card, not a bare line


def test_the_notes_of_a_service_entry_and_a_modification_are_written_out_in_the_list(client):
    vid = create_vehicle(client)
    base = f"/v/{slug(vid)}"
    client.post(f"{base}/service", data={"date": "2026-03-04", "title": "Oil change", "notes": "Used 5W-30\nbig filter next time"})
    client.post(f"{base}/mods", data={"date": "2026-03-05", "title": "Roof rails", "notes": "Fitted by hand"})
    client.post(f"{base}/service", data={"date": "2026-03-06", "title": "Wipers"})  # no notes: no empty line
    page = client.get(f"{base}/service").text
    assert 'class="rec-note"' in page and "Used 5W-30\nbig filter next time" in page and page.count('class="rec-note"') == 1
    assert "Fitted by hand" in client.get(f"{base}/mods").text
    assert "<script" not in client.get(f"{base}/service").text.split('class="rec-note"')[1].split("</p>")[0]  # (typed text is escaped)


def test_the_instant_page_change_also_takes_over_the_update_notes_of_the_side_bar(client):
    """The notes above the foot of the side bar (new version, plugin updates, *New*) follow the page: once the Add tab marked an offer as seen, the note is gone
    at once - not only after a reload."""
    js = client.get("/static/softnav.js").text
    assert 'querySelector(".sb-upd")' in js and "removeChild(ou)" in js and "insertBefore(document.importNode(nu, true), of)" in js


def test_a_link_that_names_a_car_wins_over_the_cookie_of_a_web_app(client):
    """The cookie of ``/app/<car>`` stays in a browser tab: "back up this car" must not show the backup of another one."""
    one, two = create_vehicle(client, "First car"), create_vehicle(client, "Second car")
    assert client.get(f"/app/{slug(one)}").status_code == 200
    page = client.get(f"/settings/car?car={two}").text
    assert f"/v/{slug(two)}/backup" in page and f"/v/{slug(one)}/backup" not in page
    assert f"/v/{slug(one)}/backup" in client.get("/settings/car").text  # (without a car in the address the web app's own)


def test_a_trailing_slash_keeps_the_name_of_the_car_in_the_address(client):
    vid = create_vehicle(client, "Kept name")
    name = slug(vid)
    assert not name.isdigit()
    for path in (f"/v/{name}/", f"/v/{name}/trips/?page=2"):
        got = client.get(path, follow_redirects=False)
        assert got.status_code == 307 and got.headers["location"] == path.replace("/?", "?").rstrip("/"), (
            path
        )  # (relative: no scheme, no host)
    assert client.get("/vehicles/", follow_redirects=False).headers["location"] == "/vehicles"
