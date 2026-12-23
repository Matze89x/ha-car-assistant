"""The conversion of a plugin's value: *Output* follows while the expression is typed (settings rows and the page Raw data)."""

import httpx2
import pytest
from tests.test_row_values import KEY, _setting


@pytest.fixture(scope="module")
def rows():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    setting = _setting()
    setting["custom"]["fields"].append(
        {"key": "last", "type": "value", "label": "Last"}
    )  # (a row with a value line: the small row with its box)
    package = {"id": "rows-a", "kind": "plugin", "name": "Rows", "version": "1", "settings": [setting]}
    with running_app(package) as (base, slug, _pk):
        with httpx2.Client(follow_redirects=False, timeout=30) as c:
            form = {f"{KEY}__items": "1", f"{KEY}__~0__id": "soot", f"{KEY}__~0__label": "Soot", f"{KEY}__~0__channel": "speed_kmh"}
            assert c.post(f"{base}/v/{slug}/plugins/rows-a/setup", data=form, follow_redirects=True).status_code == 200
        with Browser() as b:
            yield b, f"{base}/v/{slug}/plugins/rows-a/settings"


def test_the_output_follows_the_expression_while_it_is_typed(rows):
    b, page = rows
    b.open(page, 390, 844)
    b.run("""(() => { const i = document.querySelector('[data-conv][data-preview] input');
        i.value = "7"; i.dispatchEvent(new Event('input', {bubbles: true})); })()""")
    b.wait_for("document.querySelector('[data-conv][data-preview] .raw-made').textContent.startsWith('7')", 10)
    assert b.run(
        "document.querySelector('[data-conv][data-preview] .conv-raw-row').classList.contains('is-none')"
    )  # nothing received yet: not green
