#!/usr/bin/env python3
"""Which test files belong to which part of the CI.

The CI runs the tests in four parts AT THE SAME TIME (each on a machine of its own) instead of one after the other on one machine - about a third of the time:

  pages      the crawls over every page (design rules, alignment, headings, links, smoke, fuzz): the heaviest files, kept together
  browser-1  the other tests that need a real browser, the first half (by file name)
  browser-2  ... and the second half
  rest       everything else (no browser)

Every test file is in EXACTLY ONE part: ``pages`` is a list written out below, every other file goes by its name (``*_browser.py`` needs a browser) - a new
file lands in a part by itself and is never forgotten (tests/test_ci_shards.py checks that, and that the workflow runs all four).

  python tools/ci_shards.py pages|browser-1|browser-2|rest     the files of the part, one per line (tests/test_....py)
  python tools/ci_shards.py --all                              every part with its number of files
"""

from __future__ import annotations

import sys
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1] / "tests"

PAGES = (  # (crawls that open every page of the app in a browser: each of them takes a minute or more)
    "test_links_everywhere.py",
    "test_page_alignment.py",
    "test_page_headings.py",
    "test_page_ui.py",
    "test_route_fuzz.py",
    "test_smoke_crawl.py",
)
NAMES = ("pages", "browser-1", "browser-2", "rest")


def _needs_browser(name: str) -> bool:
    return name.endswith("_browser.py") or name == "test_browser_width.py"


def shards() -> dict[str, list[str]]:
    files = sorted(p.name for p in TESTS.glob("test_*.py"))
    browser = [f for f in files if _needs_browser(f) and f not in PAGES]
    return {
        "pages": [f for f in files if f in PAGES],
        "browser-1": browser[0::2],
        "browser-2": browser[1::2],
        "rest": [f for f in files if f not in PAGES and not _needs_browser(f)],
    }


def main(argv: list[str]) -> int:
    parts = shards()
    if argv == ["--all"]:
        for name in NAMES:
            print(f"{name:10s} {len(parts[name]):4d} files")
        return 0
    if len(argv) != 1 or argv[0] not in parts:
        print(__doc__)
        return 2
    print("\n".join(f"tests/{f}" for f in parts[argv[0]]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
