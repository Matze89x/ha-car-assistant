"""The page of an offered package (before it is installed) speaks the language of the app: name, description and the titles of its pages come from the
translation the package brings (``l10n``), not from the English text of the manifest."""

import json

from carassistant import db, sources


def test_the_package_page_uses_the_translation_of_the_package(client, monkeypatch):
    manifest = {
        "id": "lang-demo",
        "kind": "integration",
        "name": "Lang demo",
        "version": "1",
        "description": "English words here.",
        "l10n": {"de": {"name": "Sprachprobe", "description": "Deutsche Worte hier."}},
        "interfaces": [
            {
                "direction": "offers",
                "name": "Units",
                "path": "/x",
                "note": "GET: the entries",
                "l10n": {"de": {"name": "Geräte-Liste", "note": "GET: die Einträge"}},
            }
        ],
        "pages": [
            {"id": "p", "kind": "text", "title": "A page", "l10n": {"de": {"title": "Eine Seite"}}, "text": "x"},
        ],
    }
    entry = {"id": "lang-demo", "name": "Lang demo", "description": "English words here.", "version": "1"}
    files = {
        "plugins/index.json": json.dumps({"packages": []}),
        "integrations/index.json": json.dumps({"packages": [entry]}),
        "integrations/lang-demo/plugin.json": json.dumps(manifest),
    }

    def fake_http(url, headers, check_host, limit=0):
        for path, text in files.items():
            if url.endswith("/" + path):
                return text.encode()
        raise sources.SourceError("err.src_missing")

    monkeypatch.setattr(sources, "_http", fake_http)
    client.post("/vehicles", data={"fuel2_type": "", "name": "Lang Car", "fuel_type": "petrol"})
    with db.tx() as conn:
        slug = conn.execute("SELECT slug FROM vehicles ORDER BY id DESC LIMIT 1").fetchone()[0]
        sid = conn.execute("SELECT id FROM sources WHERE is_default = 1").fetchone()[0]
    client.post(f"/sources/{sid}/refresh", data={"kind": "integration"})
    client.post("/settings/language", data={"language": "de"})
    page = client.get(f"/v/{slug}/packages/{sid}/integration/lang-demo").text
    assert "Sprachprobe" in page and "Deutsche Worte hier." in page and "Eine Seite" in page
    assert "English words here." not in page
    assert "Geräte-Liste" in page and "GET: die Einträge" in page and "GET: the entries" not in page


def test_interface_lines_may_carry_their_translation():
    from carassistant import addons

    raw = [
        {
            "direction": "offers",
            "name": "Units",
            "path": "/x",
            "note": "GET: the entries",
            "l10n": {"de": {"name": "Geräte", "note": "GET: die Einträge"}},
        },
        {"direction": "reads", "name": "Plain", "path": "/y"},
    ]
    clean = addons.clean_interfaces(raw)
    assert clean[0]["l10n"]["de"] == {"name": "Geräte", "note": "GET: die Einträge"} and "l10n" not in clean[1]
