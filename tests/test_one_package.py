"""One package is built by itself (``addons.get`` / ``addons.of_token``) and is the very same entry ``list_for`` gives."""

import json

from tests.test_pluginsvc import MANIFEST, _install, cleanup  # noqa: F401 - the fixture

from carassistant import addons, db


def test_one_package_is_the_same_as_its_entry_in_the_list(client, cleanup):  # noqa: F811
    vid, pk = _install(client)
    other = {k: v for k, v in MANIFEST.items() if k != "service"} | {"id": "second-plug"}
    with db.tx() as conn:  # a second package of the SAME car
        source = conn.execute("SELECT id FROM sources LIMIT 1").fetchone()["id"]
        pk2 = addons.add(conn, vid, addons.parse_package(json.dumps(other).encode()), source, None)
        addons.new_token(conn, vid, addons.get(conn, vid, pk))
        conn.execute("UPDATE vehicle_addons SET token_id = NULL WHERE id = ?", (pk2,))  # (a package without a token)
        everything = {a["id"]: a for a in addons.list_for(conn, vid)}
        assert set(everything) == {pk, pk2}
        for one, entry in everything.items():
            assert addons.get(conn, vid, one) == entry
        token = everything[pk]["token_id"]
        assert token and addons.of_token(conn, vid, token) == everything[pk]
        assert addons.of_token(conn, vid, None) is None  # never the package that has no token
        assert addons.of_token(conn, vid, 999_999) is None
        assert addons.get(conn, vid, None) is None
        assert addons.get(conn, vid + 1, pk) is None and addons.of_token(conn, vid + 1, token) is None  # never another car's
