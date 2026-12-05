"""No file of the repository has a space in its name.

2026-12-05: iCloud (the checkout lives in a synced folder) made copies of three files ("test_money_input 2.py" and two more) and a ``git add -A`` took them
along. The CI hands the list of test files of a part to pytest through the shell, and a name with a space falls apart there (``tests/test_money_input`` and ``2.py``):
the part "rest" collected nothing and the whole run was red. So: a name with a space is a mistake, found here before the push."""

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_no_file_of_the_repository_has_a_space_in_its_name():
    try:
        names = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    spaced = [name for name in names if " " in name or "\t" in name]
    assert not spaced, "a file name with a space (a copy made by iCloud or the Finder?): " + ", ".join(spaced)


def test_the_files_of_the_test_parts_have_names_the_shell_does_not_split():
    import ci_shards

    for part in ci_shards.NAMES:
        for name in ci_shards.shards()[part]:
            assert name == name.strip() and " " not in name, name
