"""The ONE saving rule (docs/design.md, "Saving"): what applies at once has no Save button and answers with the same toast; the helper exists."""

import glob
import re
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "carassistant" / "app" / "carassistant"
# a live form that carries real actions next to its choices (an editor with Add / Reset buttons) - they are actions, not a Save
ACTION_FORMS = {"_nav_editor.html"}


def test_a_live_form_has_no_save_button():
    bad = []
    for f in glob.glob(str(APP / "templates" / "**" / "*.html"), recursive=True):
        name = Path(f).name
        if name in ACTION_FORMS:
            continue
        text = Path(f).read_text(encoding="utf-8")
        for m in re.finditer(r"<form[^>]*\bdata-live\b[^>]*>(.*?)</form>", text, re.S):
            if "form_bar(" in m.group(1) or re.search(r"<button\b[^>]*(primary|type=\"submit\")", m.group(1)):
                bad.append(name)
    assert not bad, f"a form that saves on change must not carry a Save button: {sorted(set(bad))}"


def test_every_background_save_says_saved_in_one_place():
    js = (APP / "static" / "app.js").read_text(encoding="utf-8")
    notices = (APP / "static" / "notices.js").read_text(encoding="utf-8")
    assert "window.caSend = function" in js and "window.caSaved = function" in notices
    # the live forms and the switches go through the helper, not through a silent fetch
    assert js.count("window.caSend(form") >= 2
    base = (APP / "templates" / "base.html").read_text(encoding="utf-8")
    assert "data-saved=" in base and "data-failed=" in base


def test_the_saving_texts_exist_in_every_language():
    from carassistant import i18n

    for table in (i18n.EN, i18n.DE):
        assert table["save.done"] and table["save.failed"]
    pl = (APP / "locales" / "pl.json").read_text(encoding="utf-8")
    assert '"save.done"' in pl and '"save.failed"' in pl
