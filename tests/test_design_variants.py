"""The design variants (``tools/design_variants.py``) are ONE plugin that shows every design a settings page can have - for everyone who builds a plugin (or an
integration: the same page is drawn for both). It stays complete: every kind of setting the app knows is in it, and none of its settings is dropped when the
package is read (a plugin has at most 40)."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import design_variants  # noqa: E402

from carassistant import addons  # noqa: E402


def test_the_design_variants_show_every_kind_of_setting():
    shown = {f["type"] for f in design_variants.manifest()["settings"]}
    assert shown == set(addons.FIELD_TYPES), (
        "a kind of setting is not in the design variants (or they use one the app does not know)",
        shown ^ set(addons.FIELD_TYPES),
    )


def test_the_design_variants_lose_nothing_when_the_package_is_read():
    manifest = design_variants.manifest()
    package = addons.parse_package(json.dumps(manifest).encode())
    wanted = [f for f in manifest["settings"] if f["type"] != "tab"]
    kept = [f for f in package["settings"] if f["type"] != "tab"]
    assert len(wanted) <= addons.MAX_FIELDS
    assert len(kept) == len(wanted), "a setting of the design variants was dropped (more than the app allows?)"
    assert {f["key"] for f in wanted if "key" in f} <= {f.get("key") for f in kept}
    assert sum(f["type"] == "tab" for f in package["settings"]) == sum(f["type"] == "tab" for f in manifest["settings"]) <= addons.MAX_TABS
