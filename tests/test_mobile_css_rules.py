"""Two layout rules that were lost on a phone (seen in the settings of a plugin with own rows) and that no fixture of the tests reaches without a real plugin:

- the conversion block of a row (raw data, conversion, channel, output) is ONE column as wide as its row - without it the grid track grows to the widest field
  and pushes the fields out of the window;
- the title of a field that has a (?) at its right end breaks before it and never runs under it.
The rules are checked in the style sheet itself (a browser check of the fault badges is in test_fault_origin_browser.py)."""

import re
from pathlib import Path

CSS = (Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "static" / "pc-core.css").read_text(encoding="utf-8")


def _rule(selector: str) -> str:
    found = re.search(r"(?m)^" + re.escape(selector) + r"\s*\{([^}]*)\}", CSS)
    assert found, selector
    return found.group(1)


def test_the_conversion_block_is_one_column_as_wide_as_its_row():
    assert "grid-template-columns: minmax(0, 1fr)" in _rule(".conv")


def test_the_title_of_a_field_makes_room_for_its_question_mark():
    assert "padding-right" in _rule(".it-f:has(> .it-q)")
    assert "margin-right: -" in _rule(".it-f:has(> .it-q) > :not(.it-q)")  # (the field itself keeps the full width)


def test_the_badges_of_a_fault_get_their_own_row_on_a_phone():
    block = re.search(r"@media \(max-width: 520px\) \{[^@]*?\.dg-f-badges[^@]*?\n\}", CSS)
    assert block and '"top chev" "badges chev" "title chev"' in block.group(0)


def test_a_half_field_is_one_column_as_wide_as_itself():
    assert "grid-template-columns: minmax(0, 1fr)" in _rule(".it-f")


def test_the_three_tiles_of_the_plug_card_do_not_bleed_out_of_their_card():
    assert "margin-inline: 0" in _rule("form.set-form .set-card.set-panel > .av-list > .addon-value")


def test_two_fields_side_by_side_keep_their_input_boxes_on_one_line():
    found = re.search(r"(?m)^\.it-in > \.it-f\.is-half[^{]*\{([^}]*)\}", CSS)
    assert found and "align-content: space-between" in found.group(1) and "align-self: stretch" in found.group(1)
