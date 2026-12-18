"""The limits of the soot filter tile in a real browser: they are worked out by the server, so choosing one in the settings window must draw the page again when the
window is closed - the tile then shows the bar and the verdict instead of "No limits set". Skipped without a Chrome / Chromium."""

import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

TILE = "document.querySelector('.wd-slot[data-k=\"dpf\"]')"


def test_choosing_a_limit_redraws_the_tile_when_the_window_is_closed():
    from cdp import Browser, find_chrome

    from browser_app import running_app
    from carassistant import db

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app(None) as (base, slug, _pk), Browser() as b:
        with db.tx() as conn:
            vid = conn.execute("SELECT id FROM vehicles WHERE fuel_type = 'diesel' ORDER BY id LIMIT 1").fetchone()[0]
            conn.execute(
                "INSERT OR REPLACE INTO live(vehicle_id, key, value, updated) VALUES (?, 'dpf_soot_g', '12', ?)",
                (vid, datetime.now(UTC).isoformat()),
            )
            slug = conn.execute("SELECT slug FROM vehicles WHERE id = ?", (vid,)).fetchone()[0]
        page = f"{base}/v/{slug}"
        b.open(page, 1280, 1800, 1, settle=1.0)
        b.wait_for(f"{TILE} && {TILE}.querySelector('.wd-v')", seconds=15)
        assert "No limits set" in b.run(f"{TILE}.textContent")
        b.run("document.getElementById('wd-toggle').click()")
        b.run(f"{TILE}.querySelector('.wd-edit-btn').click()")
        b.run(
            "var s = Array.prototype.filter.call(document.querySelectorAll('#wopt-body select'), function (x) { return x.querySelector('option[value=\"40\"]') && x.querySelector('option[value=\"off\"]') && !x.querySelector('option[value=\"15\"]'); })[0];"
            " s.value = '40'; s.dispatchEvent(new Event('change', { bubbles: true })); document.getElementById('wopt').close(); 1"
        )
        time.sleep(2.0)  # saved, then the page is drawn again
        b.wait_for(f"{TILE} && {TILE}.querySelector('.wd-v')", seconds=15)
        assert "No limits set" not in b.run(f"{TILE}.textContent")
