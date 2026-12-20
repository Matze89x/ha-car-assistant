"""How heavy is the app? One table before every release - and a ceiling the CI holds (``tests/test_weight_budget.py``).

  python tools/weigh.py              the table: what a first visit loads, what the app is made of, how long it takes to start and how much memory it holds
  python tools/weigh.py --budget     ... and write ``tools/weight_budget.json`` (the ceilings: today's numbers plus a margin) - only when a release
                                     really needs more, and say why in the commit

* **First visit** = the style sheets and scripts every page loads (``templates/base.html``) as they go over the wire (the lean style sheet, packed like the
  server packs it), plus the fonts. Nothing else is loaded again until the next change of a file (the address carries a fingerprint).
* **Start** = seconds until ``/healthz`` answers and the memory of the process a few seconds later (a fresh data folder, no car). Memory is measured by
  the resident set of ``ps``: only the numbers of one machine can be compared with each other (a Mac and an Alpine container differ).
"""

from __future__ import annotations

import gzip
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "carassistant" / "app" / "carassistant"
BUDGET = ROOT / "tools" / "weight_budget.json"
sys.path.insert(0, str(ROOT / "carassistant" / "app"))

FIRST_VISIT = (  # what templates/base.html loads on every page (a theme file is added: the biggest one)
    "embed.js",
    "softnav.js",
    "app.css",
    "pc-core.css",
    "themes/light.css",
    "app.js",
    "oldbrowser.js",
    "resume.js",
    "livepoll.js",
    "notices.js",
)
FONTS = ("fonts/space-grotesk-variable.woff2", "fonts/space-mono-regular.woff2")
MARGIN = 1.06  # the ceiling is today's number plus this much


def _wire(path: Path) -> int:
    """Bytes of a static file the way it is sent: a style sheet or script lean, text packed (``GZipMiddleware``, level 5), a font as it is."""
    from carassistant import leancss, leanjs

    data = path.read_bytes()
    if path.suffix == ".css":
        data = leancss.lean(data.decode("utf-8")).encode("utf-8")
    elif path.suffix == ".js":
        data = leanjs.lean(data.decode("utf-8")).encode("utf-8")
    if path.suffix in (".css", ".js"):
        return len(gzip.compress(data, 5))
    return len(data)


def static_weight() -> dict[str, float]:
    """The numbers that never change from run to run (KB) - these are the ones the CI holds."""
    static = APP / "static"
    themes = max((static / "themes").glob("*.css"), key=lambda p: _wire(p))
    first = [static / name for name in FIRST_VISIT] + [themes]
    css = sum(_wire(p) for p in first if p.suffix == ".css")
    js = sum(_wire(p) for p in first if p.suffix == ".js")
    fonts = sum(_wire(static / name) for name in FONTS)
    all_js = sum(p.stat().st_size for p in static.glob("*.js"))
    all_css = sum(p.stat().st_size for p in static.rglob("*.css"))
    return {
        "first_visit_css_kb": round(css / 1024, 1),
        "first_visit_js_kb": round(js / 1024, 1),
        "first_visit_fonts_kb": round(fonts / 1024, 1),
        "first_visit_total_kb": round((css + js + fonts) / 1024, 1),
        "all_scripts_raw_kb": round(all_js / 1024),
        "all_styles_raw_kb": round(all_css / 1024),
    }


def made_of() -> dict[str, int]:
    from carassistant import i18n

    lines = sum(len(p.read_text(encoding="utf-8", errors="replace").splitlines()) for p in APP.glob("*.py"))
    requirements = [
        ln for ln in (ROOT / "carassistant" / "requirements.txt").read_text().splitlines() if ln.strip() and not ln.startswith(("#", "-"))
    ]
    return {
        "python_lines": lines,
        "templates": len(list((APP / "templates").rglob("*.html"))),
        "catalog_texts": len(i18n.EN),
        "migrations": len(list(APP.glob("migrations_*.sql"))),
        "packages": len(requirements),
    }


def _rss_mb(pid: int) -> float:
    out = subprocess.run(["ps", "-o", "rss=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()  # noqa: S603, S607
    return int(out) / 1024 if out else 0.0


def runtime() -> dict[str, float]:
    """Start the app on a fresh data folder: seconds until it answers, memory a few seconds later."""
    with tempfile.TemporaryDirectory() as data:
        import socket

        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        env = {
            **os.environ,
            "CARASSISTANT_DATA": data,
            "CARASSISTANT_PORT": str(port),
            "PYTHONPATH": str(ROOT / "carassistant" / "app"),
            "PYTHONDONTWRITEBYTECODE": "1",
        }
        env.pop("CARASSISTANT_DEV", None)
        t0 = time.time()
        proc = subprocess.Popen([sys.executable, "-m", "carassistant"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            ready = None
            while time.time() - t0 < 60 and proc.poll() is None:
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=2).read()
                    ready = time.time() - t0
                    break
                except OSError:
                    time.sleep(0.2)
            if ready is None:
                return {}
            time.sleep(3)
            return {"start_seconds": round(ready, 1), "memory_mb": round(_rss_mb(proc.pid))}
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()


def main() -> int:
    static = static_weight()
    print("FIRST VISIT (over the wire)")
    for key, value in static.items():
        print(f"  {key:24} {value}")
    print("MADE OF")
    for key, value in made_of().items():
        print(f"  {key:24} {value}")
    print("RUNNING (this machine)")
    for key, value in runtime().items():
        print(f"  {key:24} {value}")
    if "--budget" in sys.argv:
        ceilings = {k: round(v * MARGIN, 1) for k, v in static.items()}
        BUDGET.write_text(json.dumps(ceilings, indent=1) + "\n", encoding="utf-8")
        print("written:", BUDGET.relative_to(ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
