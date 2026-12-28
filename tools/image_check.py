"""Is the ready-made image an add-on's ``config.yaml`` names really there - for every architecture it offers, and can anybody pull it without a login?

Home Assistant reads the version from ``main`` and pulls exactly ``image:version``. A number that is there before its image (or an image in a package that is
still private) is an update nobody can install - so tools/publish_dev.sh asks this first. An add-on without ``image:`` is built on the device: nothing to ask.

    python3 tools/image_check.py carassistant-dev [version]        the Developer add-on (the default)
    python3 tools/image_check.py carassistant [version]            the released app: before its release commit goes to main (docs/maintaining.md)

Exit 0 = fine, 1 = not (with the reason).

No packages beyond Python: publish_dev.sh runs it with the Python of the system.
"""

from __future__ import annotations

import json
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

PLATFORM = {"amd64": "amd64", "aarch64": "arm64"}  # Home Assistant's name of an architecture -> the registry's
INDEXES = "application/vnd.oci.image.index.v1+json, application/vnd.docker.distribution.manifest.list.v2+json"


def read(folder: Path) -> tuple[str, str, list[str]]:
    """``image`` ("" = none), ``version`` and ``arch`` of the add-on in ``folder`` (the three keys as config.yaml writes them; no YAML library)."""
    text = (folder / "config.yaml").read_text(encoding="utf-8")

    def one(key: str) -> str:
        found = re.search(rf'^{key}:[ \t]*"?([^"\n#]*?)"?[ \t]*(?:#.*)?$', text, re.M)
        return found.group(1).strip() if found else ""

    block = re.search(r"^arch:[ \t]*\n((?:[ \t]+-[ \t]*\S+[^\n]*\n)+)", text, re.M)
    arch = re.findall(r"-[ \t]*([a-z0-9_]+)", block.group(1)) if block else []
    return one("image"), one("version"), arch


def fetch(url: str, headers: dict[str, str]) -> dict:
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as answer:
        return json.load(answer)


def problems(folder: Path, version: str = "", get=fetch) -> list[str]:
    image, own, arch = read(folder)
    if not image:
        return []
    version = version or own
    if not image.startswith("ghcr.io/") or "{" in image:
        return [f"{image}: only a plain ghcr.io name is checked (one image for every architecture)"]
    name = image.removeprefix("ghcr.io/")
    unknown = [a for a in arch if a not in PLATFORM]
    if not arch or unknown:
        return [f"{folder.name}/config.yaml: arch {arch or 'missing'} - known are {', '.join(PLATFORM)}"]
    try:  # without any login, as the Home Assistant of a stranger does it
        token = get(f"https://ghcr.io/token?scope=repository:{name}:pull", {})["token"]
        index = get(f"https://ghcr.io/v2/{name}/manifests/{version}", {"Authorization": f"Bearer {token}", "Accept": INDEXES})
    except urllib.error.HTTPError as e:
        return [f"{image}:{version} cannot be pulled without a login (HTTP {e.code}): the tag is missing, or the package is still private"]
    except (urllib.error.URLError, OSError, ValueError, KeyError) as e:
        return [f"{image}:{version} could not be asked: {e}"]
    there = {m.get("platform", {}).get("architecture") for m in index.get("manifests", [])}
    missing = [a for a in arch if PLATFORM[a] not in there]
    return [f"{image}:{version} has no image for {', '.join(missing)}"] if missing else []


def main(argv: list[str]) -> int:
    folder = Path(__file__).resolve().parents[1] / (argv[0] if argv else "carassistant-dev")
    found = problems(folder, argv[1] if len(argv) > 1 else "")
    for line in found:
        print(line)
    if not found:
        image, version, _ = read(folder)
        print(f"{image}:{argv[1] if len(argv) > 1 else version} is there for everybody" if image else "no ready-made image: built on the device")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
