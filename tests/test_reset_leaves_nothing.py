"""A factory reset says it deletes all data for good: no copy, waiting upload, import, map picture or deleted database row may stay behind."""

from tests.test_web import create_vehicle

from carassistant import config, db

MARK = "Zebrafink-Marke"


def test_nothing_of_the_data_stays_in_the_data_folder(client):
    create_vehicle(client, name=MARK)
    data = config.data_dir()
    for name in ("backups", "tmp", "import-cache", "cache/tiles/10/1"):
        folder = data / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "left.bin").write_text(f"{MARK} in {name}")
    with db.tx() as conn:
        conn.execute("INSERT OR REPLACE INTO settings(key, value) VALUES('x.note', ?)", (MARK * 500,))
    assert client.post("/settings/reset", data={"confirm": "RESET"}, follow_redirects=False).status_code == 303
    held = [str(f.relative_to(data)) for f in data.rglob("*") if f.is_file() and MARK.encode() in f.read_bytes()]
    assert not held, held
    assert client.get("/", follow_redirects=False).status_code in (200, 303)  # (like new: it leads to the first-start guide)


def test_a_deleted_car_takes_its_safety_copies_along(client):
    gone = create_vehicle(client, name="Golden Hind")
    stays = create_vehicle(client, name="Golden Hind 2")  # (its short name begins like the other one's)
    folder = config.data_dir() / "backups"
    folder.mkdir(exist_ok=True)
    with db.tx() as conn:
        names = {r["id"]: r["slug"] for r in conn.execute("SELECT id, slug FROM vehicles")}
    for vid in (gone, stays):
        (folder / f"vehicle-{names[vid]}-before-restore-20261201-100000.zip").write_bytes(b"x")
    assert client.post(f"/v/{gone}/delete", follow_redirects=False).status_code == 303
    assert [f.name for f in folder.glob("vehicle-*.zip")] == [f"vehicle-{names[stays]}-before-restore-20261201-100000.zip"]
