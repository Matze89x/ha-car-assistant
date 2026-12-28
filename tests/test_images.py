"""The ready-made images (.github/workflows/images.yml: the Developer add-on, release-image.yml: the released app; tools/image_check.py): the name Home
Assistant pulls is the one that is built, for every architecture the add-on offers, a tag holds only the code of its number, and a version number never
reaches ``main`` before its image can be pulled."""

from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import image_check  # noqa: E402
import release  # noqa: E402

WORKFLOW = yaml.safe_load((ROOT / ".github" / "workflows" / "images.yml").read_text(encoding="utf-8"))
DEV = ROOT / release.DEV_DIR
CONFIG = yaml.safe_load((DEV / "config.yaml").read_text(encoding="utf-8"))
APP_WORKFLOW_TEXT = (ROOT / ".github" / "workflows" / "release-image.yml").read_text(encoding="utf-8")
APP_WORKFLOW = yaml.safe_load(APP_WORKFLOW_TEXT)
APP = ROOT / "carassistant"
APP_CONFIG = yaml.safe_load((APP / "config.yaml").read_text(encoding="utf-8"))


def test_the_workflow_builds_what_the_add_on_names_for_every_architecture():
    built = {m["arch"] for m in WORKFLOW["jobs"]["build"]["strategy"]["matrix"]["include"]}
    assert built == set(CONFIG["arch"]) == set(image_check.PLATFORM)
    if "image" in CONFIG:
        assert CONFIG["image"] == WORKFLOW["env"]["IMAGE"]
    assert set(WORKFLOW[True]) == {"push"} and WORKFLOW[True]["push"]["branches"] == [
        "dev"
    ]  # (YAML reads "on" as yes); never a pull request
    assert WORKFLOW["permissions"] == {"contents": "read"}


def test_the_check_reads_the_config_as_written():
    image, version, arch = image_check.read(DEV)
    assert (image, version, arch) == (CONFIG.get("image", ""), CONFIG["version"], CONFIG["arch"])


def _folder(tmp_path, image='image: "ghcr.io/example/app"\n') -> Path:
    (tmp_path / "config.yaml").write_text(
        f'---\nname: X\nversion: "1.2.3.4"  # a note\n{image}arch:\n  - aarch64\n  - amd64\ninit: false\n', encoding="utf-8"
    )
    return tmp_path


def _registry(*platforms, code=None):
    asked = []

    def get(url, headers):
        asked.append(url)
        if code:
            raise urllib.error.HTTPError(url, code, "no", {}, io.BytesIO())
        if "/token?" in url:
            return {"token": "t"}
        return {"manifests": [{"platform": {"architecture": p}} for p in platforms]}

    return get, asked


def test_both_architectures_there_is_fine(tmp_path):
    get, asked = _registry("amd64", "arm64", "unknown")
    assert image_check.problems(_folder(tmp_path), get=get) == []
    assert asked[-1] == "https://ghcr.io/v2/example/app/manifests/1.2.3.4"


def test_a_missing_architecture_is_said(tmp_path):
    get, _ = _registry("amd64")
    assert "aarch64" in image_check.problems(_folder(tmp_path), get=get)[0]


def test_a_private_package_or_a_missing_tag_is_said(tmp_path):
    for code in (401, 403, 404):
        get, _ = _registry(code=code)
        assert str(code) in image_check.problems(_folder(tmp_path), get=get)[0]


def test_an_add_on_built_on_the_device_asks_nothing(tmp_path):
    get, asked = _registry()
    assert image_check.problems(_folder(tmp_path, image=""), get=get) == [] and asked == []


def _git(where: Path, *args: str) -> str:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    return subprocess.run(["git", "-C", str(where), *args], check=True, capture_output=True, text=True, env=env).stdout


def _repo(tmp_path: Path, image: str) -> Path:
    """A small repository with a `main` on an `origin`, and a `dev` checkout that has a newer Developer add-on with one new option."""
    origin, work = tmp_path / "origin.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
    for folder in ("carassistant-dev", "carassistant", "tools"):
        (work / folder).mkdir()
    shutil.copy(ROOT / "tools" / "publish_dev.sh", work / "tools" / "publish_dev.sh")
    (work / "tools" / "image_check.py").write_text("print('asked')\n", encoding="utf-8")  # (no network in a test)
    (work / "carassistant" / "app.py").write_text("one\n", encoding="utf-8")
    (work / "carassistant-dev" / "config.yaml").write_text('name: X\nversion: "1.0.0.1"\nslug: x\noptions:\n  old: 1\n', encoding="utf-8")
    (work / "release.json").write_text('{"version": "1.0.0", "dev": 1}\n', encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "one")
    _git(work, "remote", "add", "origin", str(origin))
    _git(work, "push", "-q", "origin", "main")
    _git(work, "checkout", "-q", "-b", "dev")
    (work / "carassistant-dev" / "config.yaml").write_text(
        f'name: X\nversion: "1.0.0.2"\nslug: x\n{image}options:\n  old: 1\n  new: 2\n', encoding="utf-8"
    )
    (work / "release.json").write_text('{"version": "1.0.0", "dev": 2}\n', encoding="utf-8")
    _git(work, "commit", "-q", "-am", "two")
    return work


def _publish(work: Path, *args: str) -> subprocess.CompletedProcess:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }
    return subprocess.run(["bash", str(work / "tools" / "publish_dev.sh"), *args], capture_output=True, text=True, env=env)


@pytest.mark.parametrize("image", ["", 'image: "ghcr.io/example/app"\n'])
def test_number_only_puts_the_number_and_the_image_line_on_main_and_nothing_else(tmp_path, image):
    work = _repo(tmp_path, image)
    done = _publish(work, "--number-only")
    assert done.returncode == 0, done.stdout + done.stderr
    assert ("asked" in done.stdout) is bool(image)  # (the image is asked for before the number goes)
    there = _git(work, "show", "origin/main:carassistant-dev/config.yaml")
    assert there == f'name: X\nversion: "1.0.0.2"\nslug: x\n{image}options:\n  old: 1\n'
    assert '"dev": 2' in _git(work, "show", "origin/main:release.json")


def test_a_change_of_the_app_after_the_number_is_not_published_with_it(tmp_path):
    work = _repo(tmp_path, 'image: "ghcr.io/example/app"\n')
    (work / "carassistant" / "app.py").write_text("two\n", encoding="utf-8")
    _git(work, "commit", "-q", "-am", "a fix without a new number")
    done = _publish(work, "--number-only")
    assert done.returncode == 1 and "Count the version up" in done.stdout, done.stdout + done.stderr
    assert "1.0.0.1" in _git(work, "show", "origin/main:carassistant-dev/config.yaml")


def test_a_job_that_had_nothing_to_do_is_no_red_run():
    assert '("success", "skipped", "neutral")' in (ROOT / "tools" / "ci_wait.sh").read_text(encoding="utf-8")


# --- the released app -------------------------------------------------------------------------------------------------------------------------------------


def _step(workflow: dict, job: str, key: str, value: str) -> str:
    return next(s for s in workflow["jobs"][job]["steps"] if s.get(key) == value)["run"]


def test_the_released_app_is_built_for_every_architecture_under_the_name_it_pulls():
    assert APP_WORKFLOW["env"]["IMAGE"] == "ghcr.io/matze89x/carassistant"
    built = {m["arch"] for m in APP_WORKFLOW["jobs"]["build"]["strategy"]["matrix"]["include"]}
    assert built == set(APP_CONFIG["arch"]) == set(image_check.PLATFORM)
    if "image" in APP_CONFIG:  # (the line comes with the first release that is pulled)
        assert APP_CONFIG["image"] == APP_WORKFLOW["env"]["IMAGE"]
    assert set(APP_WORKFLOW[True]) == {"push"} and APP_WORKFLOW[True]["push"]["branches"] == ["dev", "main"]  # never a pull request
    assert "carassistant/config.yaml" in APP_WORKFLOW[True]["push"]["paths"]
    assert APP_WORKFLOW["permissions"] == {"contents": "read"}
    assert APP_WORKFLOW["jobs"]["prepare"]["steps"][0]["with"]["fetch-depth"] == 0  # (which commit set the number needs the history)


def test_the_released_image_has_no_developer_mark_and_is_tried_like_the_developer_one():
    assert "CARASSISTANT_INSTANCE" not in APP_WORKFLOW_TEXT
    build = _step(APP_WORKFLOW, "build", "name", "Build")
    assert build.rstrip().endswith('-t "$IMAGE:$VERSION-$ARCH" carassistant') and "FROM app" not in build
    released, dev = (_step(w, "build", "name", "Try it") for w in (APP_WORKFLOW, WORKFLOW))
    assert "assert not sources.dev_active()" in released
    assert released.replace("assert not sources.dev_active()", "assert sources.dev_active()") == dev


def test_the_check_knows_the_released_app():
    image, version, arch = image_check.read(APP)
    assert (image, version, arch) == (APP_CONFIG.get("image", ""), APP_CONFIG["version"], APP_CONFIG["arch"])
    get, asked = _registry("amd64", "arm64")
    assert image_check.problems(APP, get=get) == []
    assert bool(asked) is bool(image)


def _prepare(work: Path, registry: str) -> tuple[subprocess.CompletedProcess, str]:
    """The step of the workflow that decides whether to build, run as it is written; `docker` is a stand-in that answers like the registry."""
    stub = work.parent / "bin"
    stub.mkdir(exist_ok=True)
    (stub / "docker").write_text('#!/bin/sh\n[ "$REGISTRY" = there ] && exit 0\necho "$REGISTRY"\nexit 1\n', encoding="utf-8")
    (stub / "docker").chmod(0o755)
    out = work.parent / "output"
    out.write_text("", encoding="utf-8")
    env = {
        **os.environ,
        "PATH": f"{stub}{os.pathsep}{os.environ['PATH']}",
        "REGISTRY": registry,
        "IMAGE": APP_WORKFLOW["env"]["IMAGE"],
        "GITHUB_OUTPUT": str(out),
    }
    script = _step(APP_WORKFLOW, "prepare", "id", "v")
    done = subprocess.run(["bash", "-e", "-c", script], cwd=work, capture_output=True, text=True, env=env)
    return done, out.read_text(encoding="utf-8")


def _commit(work: Path, name: str, text: str) -> None:
    (work / name).parent.mkdir(parents=True, exist_ok=True)
    (work / name).write_text(text, encoding="utf-8")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", name)


def _released(tmp_path: Path) -> Path:
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "-b", "dev", str(work)], check=True)
    _commit(work, "carassistant/config.yaml", 'name: X\nversion: "1.0.0"\n')
    _commit(work, "carassistant/app.py", "new\n")
    _commit(work, "carassistant/config.yaml", 'name: X\nversion: "1.1.0"\n')  # the release commit
    return work


@pytest.mark.parametrize("answer", ["name: not found", "manifest unknown", "denied: 403 Forbidden"])
def test_a_release_commit_is_built_also_with_later_commits_outside_the_app(tmp_path, answer):
    work = _released(tmp_path)
    _commit(work, "carassistant-dev/config.yaml", 'version: "1.1.1.1"\n')  # the next base of the Developer add-on
    done, out = _prepare(work, answer)
    assert done.returncode == 0, done.stdout + done.stderr
    assert out == "version=1.1.0\nbuild=yes\n"


def test_a_tag_that_is_there_is_never_built_again(tmp_path):
    done, out = _prepare(_released(tmp_path), "there")
    assert done.returncode == 0 and out.endswith("build=no\n"), done.stdout + done.stderr


@pytest.mark.parametrize("name", ["carassistant/app.py", "carassistant/config.yaml"])
def test_unreleased_code_is_not_built_under_the_number(tmp_path, name):
    work = _released(tmp_path)
    _commit(work, name, (work / name).read_text(encoding="utf-8") + "# later\n")
    done, out = _prepare(work, "not found")
    assert done.returncode == 0 and out.endswith("build=no\n"), done.stdout + done.stderr


def test_a_registry_that_does_not_answer_is_a_red_run(tmp_path):
    done, out = _prepare(_released(tmp_path), "i/o timeout")
    assert done.returncode == 1 and "build=" not in out, done.stdout + done.stderr
