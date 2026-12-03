"""The CI runs the tests in four parts at the same time (tools/ci_shards.py, .github/workflows/ci.yml). A test file must never fall out between the parts, and the
workflow must run every part and keep ONE check called "test" that says whether all of them were green."""

import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import ci_shards  # noqa: E402


def test_every_test_file_is_in_exactly_one_part():
    parts = ci_shards.shards()
    assert set(parts) == set(ci_shards.NAMES)
    seen: list[str] = [f for names in parts.values() for f in names]
    assert len(seen) == len(set(seen)), "a test file is in two parts"
    assert set(seen) == {p.name for p in (ROOT / "tests").glob("test_*.py")}, "a test file is in no part"


def test_the_heavy_files_are_really_there_and_no_part_is_empty():
    for name in ci_shards.PAGES:
        assert (ci_shards.TESTS / name).is_file(), (
            f"{name} is listed in tools/ci_shards.py but does not exist (renamed? then rename it there, too)"
        )
    assert all(ci_shards.shards()[name] for name in ci_shards.NAMES)


def test_the_workflow_runs_every_part_and_keeps_the_check_called_test():
    flow = yaml.safe_load((ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8"))
    jobs = flow["jobs"]
    assert list(jobs["shard"]["strategy"]["matrix"]["shard"]) == list(ci_shards.NAMES)
    assert any("tools/ci_shards.py ${{ matrix.shard }}" in step.get("run", "") for step in jobs["shard"]["steps"]), (
        "the parts do not take their files from the script"
    )
    assert (
        "test" in jobs and set(jobs["test"]["needs"]) == {"lint", "shard"} and jobs["test"]["if"] == "always()"
    )  # (the name a rule of the repository may ask for)
    assert jobs["shard"]["strategy"]["fail-fast"] is False
