"""The standing rules of the design on every page: a button never wraps its label, a row of buttons stays on one line and is one height, one main
action per card, the buttons of a form bar sit bottom right, everything you tap is at least 30 px, every button has a name and every field a label.

It needs a real browser: tools/check_ui.py opens every page (with the folded forms opened) in a headless Chrome on a temporary demo installation -
German at 320 and 375 px (the longest words, the least room - the widths do not behave alike) and English wide. Skipped where no Chrome / Chromium is installed."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))


@pytest.mark.parametrize(("width", "lang"), [(320, "de"), (375, "de"), (1200, "en")])
def test_every_page_keeps_the_design_rules(width, lang):
    from cdp import find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    import check_ui

    problems = check_ui.run(width=width, lang=lang)
    assert not problems, "\n".join(problems)


def test_one_value_of_the_distance_moves_every_page():
    """The whole point of ``--sp-win`` (docs/design.md, "One distance"): change that ONE value and every window, every window in a window and every heading
    follows - nothing is written into the CSS by hand. The crawl runs again with the distance at 20 px instead of 14 (written into every page); whatever it
    still finds is a number that did not move."""
    from cdp import find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    import check_ui

    problems = check_ui.run(width=900, lang="en", win=20)
    assert not problems, "a distance is still written by hand:\n" + "\n".join(problems)
