"""The home screen icon of the iPhone: the phone cuts the corners itself, so the frame inside has to follow the phone's shape - one thickness all round."""

from __future__ import annotations

import math

import pytest
from PIL import Image

from carassistant import appicon


def _built_in() -> Image.Image:
    with Image.open(appicon.DEFAULT_FULL) as image:
        return image.convert("RGB")


def _own() -> Image.Image:
    return appicon.framed(Image.new("RGBA", (400, 400), (0, 0, 0, 255)), side=512, square=True).convert("RGB")


@pytest.mark.parametrize("make", [_built_in, _own])
def test_the_frame_is_as_wide_in_the_curve_as_at_the_side(make):
    icon = make()
    size = icon.width
    cut = appicon.ios_mask(size, size * appicon.IOS_CORNER)  # what the phone shows of the square
    quarter = range(size // 2)
    seen = {(x, y) for x in quarter for y in quarter if cut.getpixel((x, y)) > 127}
    edge = [(x, y) for x, y in seen if x == 0 or y == 0 or (x - 1, y) not in seen or (x, y - 1) not in seen]

    def dark(point) -> bool:
        return max(icon.getpixel(point)) < 60

    wide = next(x for x in range(size) if dark((x, int(size * 0.43))))  # (at the side, in a row without one of the logo's lines)
    assert wide > size * 0.04
    lines = range(int(size * 0.05), size // 4, 3)  # through the whole curve, above and left of anything in the picture
    inside = [(next(x for x in range(size) if dark((x, y))), y) for y in lines]
    inside += [(x, next(y for y in range(size) if dark((x, y)))) for x in lines]
    widths = [min(math.dist(point, other) for other in edge) for point in inside]
    assert min(widths) == pytest.approx(wide, abs=2)
    assert max(widths) == pytest.approx(wide, abs=2)


def test_a_new_look_of_the_frame_gives_the_icon_a_new_address(monkeypatch):
    """The phone keeps an icon for a year under its address (also a build of the Developer add-on, where only the frame changed)."""
    before = appicon.revision(None, appicon.CLASSIC)
    monkeypatch.setattr(appicon, "FRAME_VERSION", "another")
    assert appicon.revision(None, appicon.CLASSIC) != before
