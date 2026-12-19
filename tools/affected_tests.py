"""Which tests does a change touch? Prints the test files to run, or the word ``ALL`` when the change is too wide to say.

  python tools/affected_tests.py [<base commit>]      (default: the last commit a full run passed on - .git/verified-full - or origin/main)

Used by ``tools/check_all.sh`` with ``CA_SCOPE=affected`` (``tools/ship.sh`` sets it for the branch ``dev``; ``main`` always runs everything, and the CI on GitHub
runs everything for every push). A changed test file runs itself; a changed module runs the tests that name it. A change to what almost every page uses - the
templates, styles and scripts, texts, the database layer, the web core, the dependencies, the test setup - runs ALL."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
APP = "carassistant/app/carassistant/"
WIDE = (
    APP + "templates/",
    APP + "static/",
    APP + "locales/",
    APP + "i18n.py",
    APP + "db.py",
    APP + "web.py",
    APP + "migrations",
    APP + "__init__.py",
    "carassistant/requirements.txt",
    "carassistant/constraints.txt",
    "carassistant/config.yaml",
    "tests/conftest.py",
    "tests/browser_app.py",
    "pyproject.toml",
    "tools/check_all.sh",
    "tools/affected_tests.py",
)


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout


def base_commit(asked: str | None) -> str:
    if asked:
        return asked
    mark = Path(git("rev-parse", "--git-dir").strip())
    mark = mark if mark.is_absolute() else ROOT / mark
    try:
        sha = (mark / "verified-full").read_text().strip()
        git("merge-base", "--is-ancestor", sha, "HEAD")
        return sha
    except (OSError, subprocess.CalledProcessError):
        return "origin/main"


def select(changed: list[str]) -> list[str] | None:
    """The test files for these changed paths, or ``None`` for all of them."""
    tests = sorted(p.name for p in (ROOT / "tests").glob("test_*.py"))
    texts = {name: (ROOT / "tests" / name).read_text(errors="ignore") for name in tests if name != "test_affected_tests.py"}
    chosen: set[str] = set()
    for path in changed:
        if any(path.startswith(w) or path == w for w in WIDE):
            return None
        if path.startswith("tests/test_") and path.endswith(".py"):
            chosen.add(path.split("/")[-1])
        elif path.startswith("tests/"):
            return None  # a helper of the tests: anyone may use it
        elif path.startswith(APP) and path.endswith(".py"):
            stem = path[len(APP) : -3]
            if stem.endswith("_web") or stem in ("auth", "middleware"):
                return None  # the pages and the gate: nearly every test goes through them over HTTP without naming them
            word = re.compile(rf"\b{re.escape(stem)}\b")
            hits = {name for name, text in texts.items() if word.search(text)}
            if not hits:
                return None  # nothing names it: do not guess
            chosen |= hits
        elif path.startswith("tools/") and path.endswith(".py"):
            stem = path.split("/")[-1][:-3]
            chosen |= {name for name, text in texts.items() if re.search(rf"\b{re.escape(stem)}\b", text)}
        elif path.startswith(("docs/", "carassistant/CHANGELOG", "carassistant/DOCS", "carassistant/README")) or path.endswith((".md", ".json")):
            chosen |= {"test_docs_links.py", "test_package_changelogs.py"} & set(tests)
        else:
            return None  # a file this script does not know: everything
    return sorted(chosen)


def main() -> int:
    base = base_commit(sys.argv[1] if len(sys.argv) > 1 else None)
    try:
        changed = [p for p in git("diff", "--name-only", f"{base}...HEAD").splitlines() if p]
    except subprocess.CalledProcessError:
        print("ALL")
        return 0
    chosen = select(changed)
    print("ALL" if chosen is None else " ".join(f"tests/{n}" for n in chosen))
    return 0


if __name__ == "__main__":
    sys.exit(main())
