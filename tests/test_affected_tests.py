"""``tools/affected_tests.py``: which tests a change touches (so that a push to dev runs those; the CI runs everything)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import affected_tests as at

APP = at.APP


def test_a_changed_test_runs_itself_and_a_changed_module_the_tests_that_name_it():
    assert at.select(["tests/test_table_page_extras.py"]) == ["test_table_page_extras.py"]
    got = at.select([APP + "reminders.py"])
    assert got and "test_worker.py" in got and "test_commands.py" not in got


def test_a_change_that_touches_everything_runs_everything():
    for path in (
        APP + "templates/base.html",
        APP + "static/app.js",
        APP + "i18n.py",
        APP + "web.py",
        "tests/conftest.py",
        "carassistant/requirements.txt",
    ):
        assert at.select([APP + "reminders.py", path]) is None, path


def test_the_page_modules_run_everything():
    assert at.select([APP + "pagemods_web.py"]) is None


def test_what_nothing_names_or_nobody_knows_runs_everything():
    assert at.select([APP + "zzz_" + "nothing_names_this.py"]) is None
    assert at.select(["something/unknown.bin"]) is None


def test_documents_run_the_document_tests_only():
    assert at.select(["docs/api.md", "carassistant/CHANGELOG.md"]) == ["test_docs_links.py", "test_package_changelogs.py"]
