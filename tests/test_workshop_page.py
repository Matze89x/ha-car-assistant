"""The plugin workshop of the manual (docs/plugin-workshop.md, docs/javascripts/workshop.js, docs/workshop/preview.js): its preview is the app's own look - the style
sheets, fonts and icons are COPIES of the app's files (tools/sync_workshop_assets.py) - and it draws every kind of setting the app knows. These checks keep it from
drifting: an old copy, a new type of setting or a new class of the page of settings that the preview does not know fails here."""

import re
import subprocess
import sys
from pathlib import Path

from carassistant import addons

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
PREVIEW = (DOCS / "workshop" / "preview.js").read_text(encoding="utf-8")
BUILDER = (DOCS / "javascripts" / "workshop.js").read_text(encoding="utf-8")
TEMPLATE = (ROOT / "carassistant" / "app" / "carassistant" / "templates" / "_addon_fields.html").read_text(encoding="utf-8")


def test_the_copy_of_the_app_look_is_the_current_one():
    done = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "sync_workshop_assets.py"), "--check"], capture_output=True, text=True, cwd=ROOT
    )
    assert done.returncode == 0, done.stdout + "\nrun: python tools/sync_workshop_assets.py"


def test_the_preview_draws_every_type_of_setting_the_app_knows():
    for kind in addons.FIELD_TYPES:
        assert f'"{kind}"' in PREVIEW or kind in ("text", "tab", "interfaces"), f"the preview does not draw the type {kind}"
    for kind in ("section", "info", "value", "group", "tab", "items"):
        assert f'"{kind}"' in PREVIEW


def test_the_preview_uses_the_classes_of_the_page_of_settings():
    classes = set()
    for part in re.findall(r'class="([^"{}]+)"', TEMPLATE):
        classes.update(c for c in part.split() if re.fullmatch(r"[a-z][a-z0-9-]+", c))
    classes -= {
        "muted",
        "ico",
        "small",
        "wide",
        "button",
        "check",
        "y",
        "n",
        "on",
        "has-err",
        "is-taken",
    }  # shared words, or for states the preview has no use for
    missing = sorted(
        c
        for c in classes
        if c not in PREVIEW and c.startswith(("set-", "av-", "it-", "seg-", "ms-", "chips-", "sl-", "inp-", "nm-", "addon-", "lf-"))
    )
    skipped = {
        "it-held",
        "it-own",
        "it-header",
        "it-del",
        "it-f",
        "it-ro",
        "it-rl",
        "it-rv",
        "it-add",
        "ms-grid",
        "iface-pick",
        "iface-held",
        "lf-tpl",
        "lf-pick",
        "lf-del",
        "lf-add",
        "lf-addtpl",
        "lf-old",
        "lf-oldnote",
        "lf-t",
        "it-more",
        "it-chip",
        "it-title",
        "it-fix",  # (the lock of a row taken over from another list: the preview draws the lists apart)
        "ifp-ic",
        "it-on",
        "it-off",
        "addon-field",
    }  # (the list is drawn in short)
    assert not [c for c in missing if c not in skipped], f"the preview does not know these classes of the real page: {missing}"


def test_the_page_and_its_texts_in_both_languages():
    for name in ("plugin-workshop.md", "plugin-workshop.de.md"):
        assert "data-workshop" in (DOCS / name).read_text(encoding="utf-8"), name
    config = (ROOT / "mkdocs.yml").read_text(encoding="utf-8")
    assert "javascripts/workshop.js" in config and "stylesheets/workshop.css" in config
    keys = {
        lang: set(re.findall(r"\b([a-z_0-9]+): \"", block)) for lang, block in re.findall(r"\n    (en|de): \{(.*?)\n    \}", BUILDER, re.S)
    }
    assert keys["en"] == keys["de"] and keys["en"], "every text of the workshop needs an English and a German version"
    assert (DOCS / "workshop" / "preview.html").is_file() and (DOCS / "assets" / "workshop" / "pc-core.css").is_file()
    assert set(re.findall(r"\b([a-z_]+): \"", PREVIEW.split("var lang")[0].split("var T = ")[1].split("de: {")[0])) == set(
        re.findall(r"\b([a-z_]+): \"", PREVIEW.split("var lang")[0].split("de: {")[1])
    ), "the texts of the preview: English and German must match"
