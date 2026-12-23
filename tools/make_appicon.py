"""The built-in app icon, drawn from the logo of the About page (static/about-logo.svg) - its still picture: the car in front of the lines.

Usage: python tools/make_appicon.py        (needs Google Chrome or Chromium)

Writes into static/: appicon-lines.png (the glows and lines as one channel - the app gives them the colours of the design), appicon-car.png (the car alone) and,
from the two, the icons of the classic design: appicon-default.png, appicon-full.png (the iPhone rounds it itself) and appicon-maskable.png (Android).

The lines are drawn thicker than on the About page: a home screen shows the icon about as small as a fingertip.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

from cdp import find_chrome  # noqa: E402

from carassistant import appicon  # noqa: E402

SIZE = 1024
WIRE, GLOW, CORE = 3.6, 13, 5  # line widths on the 512 canvas of the logo: the quiet track, the soft light and the bright core of a streak
STREAKS = (84, 96, 40, 30, 120)  # where on each of the five lines its streak stands (of 300): one moment of the animation


def _render(chrome: str, folder: Path, name: str, body: str) -> Image.Image:
    page = folder / f"{name}.html"
    page.write_text(
        f'<html><body style="margin:0"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="{SIZE}" height="{SIZE}" style="display:block">{body}</svg></body></html>'
    )
    shot = folder / f"{name}.png"
    subprocess.run(
        [
            chrome,
            "--headless",
            "--disable-gpu",
            "--hide-scrollbars",
            "--default-background-color=00000000",
            f"--window-size={SIZE},{SIZE}",
            f"--screenshot={shot}",
            f"--user-data-dir={folder / 'profile'}",
            page.as_uri(),
        ],
        check=True,
        capture_output=True,
        timeout=120,
    )
    with Image.open(shot) as image:
        return image.convert("RGBA")


def _lines(paths: list[str]) -> str:
    body = (
        '<defs><radialGradient id="g"><stop offset="0" stop-color="#fff" stop-opacity=".55"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>'
        '<filter id="soft" filterUnits="userSpaceOnUse" x="0" y="0" width="512" height="512"><feGaussianBlur stdDeviation="4"/></filter></defs>'
        '<ellipse cx="120" cy="330" rx="190" ry="170" fill="url(#g)" opacity=".34"/><ellipse cx="400" cy="200" rx="190" ry="170" fill="url(#g)" opacity=".34"/>'
        '<g fill="none" stroke="#fff" stroke-linecap="round" stroke-linejoin="round">'
    )
    body += "".join(f'<path d="{d}" stroke-width="{WIRE}" opacity=".5"/>' for d in paths)
    for d, at in zip(paths, STREAKS, strict=True):
        dash = f'pathLength="300" stroke-dasharray="78 600" stroke-dashoffset="{-at}"'
        body += f'<path d="{d}" {dash} stroke-width="{GLOW}" opacity=".6" filter="url(#soft)"/><path d="{d}" {dash} stroke-width="{CORE}"/>'
    return body + "</g>"


def main() -> None:
    chrome = find_chrome()
    if chrome is None:
        sys.exit("no Google Chrome / Chromium found (set CHROME)")
    svg = (appicon.STATIC / "about-logo.svg").read_text(encoding="utf-8")
    wires = re.search(r'stroke="url\(#wire\)"[^>]*>(.*?)</g>', svg, flags=re.S).group(1)
    paint = re.search(r'<linearGradient id="body".*?</linearGradient>', svg, flags=re.S).group(0)
    car = svg[svg.index('<g transform="translate(') : svg.index('<path fill="url(#ring)"')]
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        _render(chrome, folder, "lines", _lines(re.findall(r' d="([^"]+)"', wires))).getchannel("A").save(
            appicon.SCENE_LINES, "PNG", optimize=True
        )
        _render(chrome, folder, "car", f"<defs>{paint}</defs>{car}").save(appicon.SCENE_CAR, "PNG", optimize=True)

    inside = appicon.scene_inside(appicon.CLASSIC)
    tile = appicon.framed(inside, side=SIZE)
    tile.save(appicon.DEFAULT, "PNG", optimize=True)
    appicon.framed(inside, side=SIZE, square=True).save(appicon.DEFAULT_FULL, "PNG", optimize=True)
    safe = Image.new("RGBA", (SIZE, SIZE), appicon.BACKGROUND)  # Android may cut a circle: the whole tile inside the safe zone
    small = tile.resize((round(SIZE * 0.762),) * 2, Image.LANCZOS)
    safe.alpha_composite(small, ((SIZE - small.width) // 2,) * 2)
    safe.convert("RGB").save(appicon.DEFAULT_MASKABLE, "PNG", optimize=True)


if __name__ == "__main__":
    main()
