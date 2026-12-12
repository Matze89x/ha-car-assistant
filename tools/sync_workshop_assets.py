"""Copies what the plugin workshop of the manual needs from the app, so that its preview looks EXACTLY like the real settings page: the two style sheets,
the fonts and the icons (``docs/assets/workshop/``). Nothing is written by hand there - the copy is made by this tool and ``tests/test_workshop_page.py`` runs
``--check``, so the preview can never drift away from the app.

    python tools/sync_workshop_assets.py          # copy
    python tools/sync_workshop_assets.py --check  # compare only (exit 1 when a copy is old)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "carassistant" / "app" / "carassistant"
OUT = ROOT / "docs" / "assets" / "workshop"
sys.path.insert(0, str(ROOT / "carassistant" / "app"))


def wanted() -> dict[Path, bytes]:
    """Every file of the copy: the path inside ``OUT`` -> its bytes."""
    from carassistant.icons import ICONS

    files = {Path("app.css"): (APP / "static" / "app.css").read_bytes(), Path("pc-core.css"): (APP / "static" / "pc-core.css").read_bytes()}
    for font in sorted((APP / "static" / "fonts").glob("*.woff2")):
        files[Path("fonts") / font.name] = font.read_bytes()
    files[Path("icons.json")] = json.dumps(ICONS, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return files


def main(argv: list[str]) -> int:
    files = wanted()
    stale = [str(p) for p, data in files.items() if not (OUT / p).is_file() or (OUT / p).read_bytes() != data]
    if "--check" in argv:
        for p in stale:
            print(f"old or missing: docs/assets/workshop/{p}")
        return 1 if stale else 0
    for p, data in files.items():
        (OUT / p).parent.mkdir(parents=True, exist_ok=True)
        (OUT / p).write_bytes(data)
    print(f"{len(files)} files in docs/assets/workshop/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
