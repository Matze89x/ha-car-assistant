"""tools/ship.sh pushes at once and checks the committed tree in a worktree of its own while the CI runs: it is a shell script, so the tests only hold it to what
it must keep (a push with the guard off, a worktree, both checks in parallel, a refusal on a dirty tree) - a real run is the proof."""

import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "ship.sh"


def test_the_script_is_valid_shell_and_keeps_what_makes_it_fast_and_safe():
    assert subprocess.run(["bash", "-n", str(SCRIPT)], check=False).returncode == 0
    text = SCRIPT.read_text(encoding="utf-8")
    assert "git -c core.hooksPath=/dev/null push" in text  # the guard would test everything BEFORE the push
    assert (
        "git worktree add" in text and "tools/check_all.sh" in text and "tools/ci_wait.sh" in text
    )  # the local check beside the CI, in a tree of its own
    assert text.count("&\n") >= 2 or "&\n  ci_pid" in text  # both run in the background
    assert "git status --porcelain --untracked-files=no" in text  # a dirty tree is refused: the check runs on the committed tree
    assert SCRIPT.stat().st_mode & 0o111, "the script is not executable"


def test_it_refuses_an_unknown_option_without_touching_anything():
    done = subprocess.run([str(SCRIPT), "--nonsense"], capture_output=True, text=True, check=False)
    assert done.returncode == 2 and "unknown option" in done.stdout
