"""The notification card of a person who gets web push (a port is set): the buttons under the devices stand clear of the line of the switch that follows.
The design check of all pages runs without a port and never draws this card, so it is measured here in a real browser."""

import pytest

DEVICE = (  # one signed-up device, so that the card looks as a person with a phone sees it
    "from carassistant import db\n"
    "with db.tx() as conn:\n"
    "    uid = conn.execute('SELECT id FROM users ORDER BY id LIMIT 1').fetchone()['id']\n"
    "    conn.execute('INSERT INTO push_devices(user_id, endpoint, p256dh, auth, label, created_at) VALUES(?,?,?,?,?,?)', "
    "(uid, 'https://push.example.com/abcdefgh', 'A' * 40, 'B' * 16, 'Phone', '2026-01-02T10:00:00+00:00'))\n"
)

SHOW = (  # over http the script hides the buttons (web push needs https): shown here as a phone over https sees them
    "document.getElementById('push-on').hidden = false; document.getElementById('push-test').hidden = false"
)

GAPS = """JSON.stringify((function () {
  var box = document.querySelector('#push-box .nm-actions'), row = document.querySelector('.push-urgent .sw-row');
  if (!box || !row) return null;
  var buttons = [].slice.call(box.querySelectorAll('button')).filter(function (b) { return b.offsetParent !== null; });
  var low = Math.max.apply(null, buttons.map(function (b) { return b.getBoundingClientRect().bottom; }));
  return {buttons: buttons.length, under: row.getBoundingClientRect().top - low};
})())"""


@pytest.fixture(scope="module")
def app():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(extra_env={"CARASSISTANT_DEV_NETWORK_PORT": "8199"}, prepare=DEVICE) as (base, _slug, _pk), Browser() as b:
        yield b, base


@pytest.mark.parametrize("width", [390, 900, 1280])
def test_the_line_under_the_push_buttons_keeps_its_distance(app, width):
    import json

    b, base = app
    b.open(f"{base}/settings/user", width, 1200, 1, settle=1.0)
    b.run(SHOW)
    got = json.loads(b.run(GAPS))
    assert got and got["buttons"], got
    assert got["under"] >= 14, got  # (--sp-field: what follows a field or its buttons; the line lay on the red button)
