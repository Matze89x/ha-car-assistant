"""The vehicle form: the SECOND energy depends on the first. Once the first is chosen the second row shows only what exists (entities.SECOND_OF) and "none"; choosing another
first puts the second back to "none" (the script of the form). Needs a real browser (tools/cdp.py); skipped without one."""

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
APP = ROOT / "carassistant" / "app" / "carassistant"

from carassistant import entities  # noqa: E402

SHOWN = """JSON.stringify([].filter.call(document.querySelectorAll('input[name="fuel2_type"]'), function (i) { return getComputedStyle(i.closest('label')).display !== 'none'; }).map(function (i) { return i.value; }))"""
PICK = 'document.querySelector(\'input[name="%s"][value="%s"]\').click()'


def _page(css, js):
    firsts = "".join(
        f'<label class="sp"><input type="radio" name="fuel_type" value="{f}" {"checked" if f == "petrol" else ""}>{f}</label>'
        for f in entities.FUEL_TYPES
    )
    seconds = '<label class="sp sp-none"><input type="radio" name="fuel2_type" value="" checked>none</label>' + "".join(
        '<label class="sp{}"><input type="radio" name="fuel2_type" value="{}">{}</label>'.format(
            "".join(f" for-{first}" for first, allowed in entities.SECOND_OF.items() if s in allowed), s, s
        )
        for s in entities.SECOND_FUELS
    )
    return (
        f'<!doctype html><meta charset="utf-8"><style>{css}</style><main><div class="tf-field vf-fuel">{firsts}</div>'
        f'<div class="tf-field vf-fuel2">{seconds}</div></main><script>{js}</script>'
    )


@pytest.mark.parametrize("first", entities.FUEL_TYPES)
def test_the_second_energy_offers_only_what_the_first_one_allows(tmp_path, first):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    css = (APP / "static" / "app.css").read_text(encoding="utf-8") + (APP / "static" / "pc-core.css").read_text(encoding="utf-8")
    page = tmp_path / "second.html"
    page.write_text(_page(css, (APP / "static" / "vform_energy.js").read_text(encoding="utf-8")))
    with Browser() as b:
        b.open(page.as_uri(), 600, 500, 1, settle=0.3)
        b.run(PICK % ("fuel_type", first))
        shown = json.loads(b.run(SHOWN))
    assert shown == ["", *entities.SECOND_OF[first]], shown


def test_another_first_energy_puts_the_second_back_to_none(tmp_path):
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    css = (APP / "static" / "app.css").read_text(encoding="utf-8") + (APP / "static" / "pc-core.css").read_text(encoding="utf-8")
    page = tmp_path / "second.html"
    page.write_text(_page(css, (APP / "static" / "vform_energy.js").read_text(encoding="utf-8")))
    with Browser() as b:
        b.open(page.as_uri(), 600, 500, 1, settle=0.3)
        b.run(PICK % ("fuel2_type", "electric"))  # a plug-in hybrid: petrol + electricity
        assert b.run("document.querySelector('input[name=\"fuel2_type\"]:checked').value") == "electric"
        b.run(PICK % ("fuel_type", "diesel"))  # another first: the second starts again
        assert b.run("document.querySelector('input[name=\"fuel2_type\"]:checked').value") == ""
