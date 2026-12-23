"""The plugin gallery (``docs/plugin-gallery*.md``) is written from the two made-up packages: it must be up to date, name every pattern and have every picture."""

import re
import runpy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_the_gallery_is_up_to_date_and_every_picture_is_there():
    tool = runpy.run_path(str(ROOT / "tools" / "plugin_gallery.py"))
    for lang, name in (("en", "plugin-gallery.md"), ("de", "plugin-gallery.de.md")):
        text = (ROOT / "docs" / name).read_text(encoding="utf-8")
        assert text == tool["page"](lang), "run: python tools/plugin_gallery.py"
        pictures = re.findall(r"\]\((screenshots/[^)]+)\)", text)
        assert len(pictures) == sum(len(row[1]) for row in (*tool["SETTINGS"], *tool["PAGES"]))
        for picture in pictures:
            assert picture.startswith(f"screenshots/{lang}/") and (ROOT / "docs" / picture).is_file(), picture


def test_no_tab_and_no_page_is_forgotten():
    tool = runpy.run_path(str(ROOT / "tools" / "plugin_gallery.py"))
    assert set(tool["tabs"]()) == {row[0] for row in tool["SETTINGS"]} | set(tool["NOT_SHOWN"])
    views = tool["pages"]()
    hidden = {page["rows_page"] for page in views.values() if page.get("rows_page")}  # (shown with the page that reads them)
    assert set(views) == {row[0] for row in tool["PAGES"]} | hidden
