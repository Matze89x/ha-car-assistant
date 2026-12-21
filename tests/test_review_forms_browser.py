"""Two review findings that only a real browser shows: the date of the next job in the question of *Done*, and the conversion trigger button."""

import json
from datetime import date
from pathlib import Path

import pytest

from carassistant import summary

APP = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant"


def _browser():
    from cdp import Browser, find_chrome

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    return Browser()


def _page(b, body: str, script: str) -> None:
    """A bare page with ``body`` and the app's own script ``script`` (as a script element: what it cannot do on a bare page is reported, not fatal)."""
    b.open("about:blank", 390, 800, 1, settle=0.1)
    source = (APP / "static" / script).read_text(encoding="utf-8")
    b.run(
        f"document.documentElement.lang = 'en'; document.body.innerHTML = {json.dumps(body)};"
        f"var s = document.createElement('script'); s.textContent = {json.dumps(source)}; document.head.appendChild(s); true"
    )


def test_the_question_of_a_done_job_names_the_next_date_the_server_takes():
    days = [date(2026, 8, 31), date(2027, 8, 31), date(2027, 1, 30), date(2026, 3, 31), date(2026, 1, 15), date(2026, 12, 29)]
    body = (
        '<form data-done-tpl=\'{"head_none": "Done on {date}?", "next": "Then due again {parts}.", "next_date": "on {date}", '
        '"interval_months": 6}\'><button>Done</button></form><dialog id="cdlg"><p id="cdlg-m"></p><button type="button" id="cdlg-ok" data-default="OK">OK</button></dialog>'
    )
    with _browser() as b:
        _page(b, body, "app.js")
        b.run("window.RealDate = Date; true")
        for day in days:
            said = b.run(
                f"window.Date = class extends RealDate {{ constructor(...a) {{ if (a.length) {{ super(...a); }} else {{ super({day.year}, {day.month - 1}, {day.day}, 12); }} }} }};"
                "document.querySelector('form').requestSubmit(); var t = document.getElementById('cdlg-m').textContent; document.getElementById('cdlg').close(); t"
            )
            due = summary.add_months(day, 6)
            assert said == f"Done on {day.month}/{day.day}/{day.year}? Then due again on {due.month}/{due.day}/{due.year}.", day


def test_the_conversion_trigger_is_no_button_with_a_window_for_the_field_script():
    body = '<span class="jin-hex"><button type="button" class="jin-a jin-open conv-trig" data-trigger="/x" data-field="alarm_state">go</button></span>'
    with _browser() as b:
        _page(b, body, "fields.js")
        b.drain()
        b.run("document.querySelector('.conv-trig').click(); true")
        assert [e for e in b.drain() if e["kind"] == "exception"] == []
