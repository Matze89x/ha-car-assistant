"""A station row without a value column (a list from OpenStreetMap: no price) gives the name the room. The row is a grid of three columns (the price or the
power, the name, the distance); with two things in it the name landed in the 92 px of the column that was not there and showed as "Example / Fuel", "East-..."
next to a wide empty space. Needs a real browser (tools/cdp.py); skipped without one."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
STATIC = ROOT / "carassistant" / "app" / "carassistant" / "static"

ROW_NO_PRICE = '<a class="stn"><span class="stn-t"><b>Example Fuel Station East Road</b><small>East Road 69, 10000 Example City</small></span><span class="stn-d">1.3 km</span></a>'
ROW_PRICE = (
    '<a class="stn"><span class="stn-p"><b>1.92<sup>4</sup></b><small>EUR</small></span><span class="stn-t"><b>Example Fuel Station East Road</b>'
    '<small>East Road 69, 10000 Example City</small></span><span class="stn-d">1.3 km</span></a>'
)
MEASURE = """JSON.stringify([].map.call(document.querySelectorAll('.stn'), function (row) {
  var r = row.getBoundingClientRect(), t = row.querySelector('.stn-t').getBoundingClientRect(), p = row.querySelector('.stn-p'), name = row.querySelector('.stn-t b');
  return {row: r.width, text: t.width, price: p ? p.getBoundingClientRect().width : 0, nameLines: Math.round(name.getBoundingClientRect().height / parseFloat(getComputedStyle(name).lineHeight))};
}))"""


@pytest.mark.parametrize("width", [393, 1100])
def test_a_row_without_a_price_column_gives_the_name_the_room(tmp_path, width):
    import json

    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    css = (STATIC / "pc-core.css").read_text(encoding="utf-8")
    page = tmp_path / "rows.html"
    page.write_text(
        f'<!doctype html><meta charset="utf-8"><style>{css}</style><div style="padding:16px"><div class="stn-list">{ROW_NO_PRICE}{ROW_PRICE}</div></div>'
    )
    with Browser() as b:
        b.open(page.as_uri(), width, 700, 1, settle=0.3)
        no_price, with_price = json.loads(b.run(MEASURE))
    assert no_price["text"] > no_price["row"] * 0.5 and no_price["nameLines"] == 1, no_price  # the name has the room, on ONE line
    assert with_price["price"] > 60 and with_price["text"] > with_price["row"] * 0.4, with_price  # the row with a price keeps its column
