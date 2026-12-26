"""Every date and time field has its symbol in a segment of its own at the right, inside the frame (design book, "Field with a symbol"): a new field takes ``date_box()``."""

import re
from pathlib import Path

TEMPLATES = Path(__file__).resolve().parents[1] / "carassistant" / "app" / "carassistant" / "templates"


def test_every_date_and_time_field_goes_through_date_box():
    loose = []
    for path in sorted(TEMPLATES.rglob("*.html")):
        text = path.read_text()
        for found in re.finditer(r'<input [^\n]*?type="(date|time)"', text):
            start = text.rfind("<input ", 0, found.end())
            if not re.search(r"\{% call date_box\([^)]*\) %\}$", text[:start]):
                loose.append(f"{path.name}: {text[start : start + 80]}")
    assert loose == [], "date / time fields without date_box()"
