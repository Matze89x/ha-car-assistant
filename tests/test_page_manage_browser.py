"""The header of a page of a package in a real browser: at the top right stand only the manage buttons the package declares, as round symbols on EVERY width, on the title row. Needs a real browser
(tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

PACKAGE = {
    "id": "demo-pages",
    "name": "Demo connect",
    "kind": "integration",
    "version": "1",
    "pages": [
        {
            "id": "values",
            "kind": "display",
            "title": "Values",
            "items": [{"id": "s", "data": "speed_kmh"}],
            "manage": [
                {"plugin": "demo-plug", "tab": "one", "label": "Manage the dongle"},
                {"plugin": "demo-plug", "tab": "one", "label": "Manage the radio"},
            ],
        }
    ],
}

PLUGIN = """import json, sys; from carassistant import addons, db
m = {'id': 'demo-plug', 'name': 'Demo', 'kind': 'plugin', 'version': '1', 'settings': [{'type': 'tab', 'id': 'one', 'label': 'One', 'icon': 'car-wrench'}, {'key': 'x', 'label': 'X', 'type': 'text'}]}
with db.tx() as conn:
    vid = conn.execute('SELECT id FROM vehicles WHERE slug = ?', (sys.argv[1],)).fetchone()['id']
    source = conn.execute('SELECT id FROM sources LIMIT 1').fetchone()['id']
    pk = addons.add(conn, vid, addons.parse_package(json.dumps(m).encode()), source, '0' * 64)
    conn.execute("UPDATE vehicle_addons SET active = 1, status = 'ready' WHERE id = ?", (pk,))
"""

HEAD = """JSON.stringify((function () {
  var head = document.querySelector('main .page-head'), title = head.querySelector('.ph-t').getBoundingClientRect();
  return {
    title: title.bottom, window: window.innerWidth, wide: head.getBoundingClientRect().width,
    buttons: Array.prototype.map.call(head.querySelectorAll('.actions > :not(.help-btn)'), function (e) {
      var box = e.getBoundingClientRect();
      return {top: box.top, right: box.right, width: box.width, text: e.innerText.trim(), manage: e.classList.contains('manage')};
    })
  };
})())"""


def test_the_buttons_stay_beside_the_title_at_every_width():
    import pagecheck
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(PACKAGE, quiet=True, prepare=PLUGIN) as (base, slug, _pk), Browser() as b:
        for width in (360, 390, 820, 1024, 1150, 1600):
            b.open(f"{base}/v/{slug}/pages/demo-pages/values", width, 900, 1, settle=0.8)
            b.run(pagecheck.FONTS_READY)
            got = json.loads(b.run(HEAD))
            assert len(got["buttons"]) == 2 and all(x["manage"] for x in got["buttons"]), (
                width,
                got,
            )  # nothing but what the package declares
            assert all(x["top"] < got["title"] and x["right"] <= got["window"] + 0.5 for x in got["buttons"]), (
                width,
                got,
            )  # never a row of their own
            assert all(x["width"] <= 40.5 and not x["text"] for x in got["buttons"]), (width, got)  # symbols, no words
