"""The window of the backup of a car: the link of the page Vehicles opens it, and it closes by itself once the file is asked for."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))


def test_the_link_of_the_vehicles_page_opens_the_window_and_the_download_closes_it():
    from cdp import Browser, find_chrome

    from browser_app import running_app

    if find_chrome() is None:
        pytest.skip("no Chrome / Chromium installed")
    with running_app() as (base, _slug, _pk), Browser() as b:
        b.open(f"{base}/vehicles", 390, 844, 1, settle=0.5)
        link = b.run("document.querySelector('.vc-foot a[href$=\"#vbackup-dlg\"]').href")
        b.open(link, 390, 844, 1, settle=0.8)
        assert b.run("document.getElementById('vbackup-dlg').open"), "the window is open as soon as the page is there"
        assert b.run("location.hash") == "", "a reload does not open it again"
        b.run(
            "var f = document.querySelector('#vbackup-dlg form'); f.target = '_blank';"  # (the file itself is not what is tested)
            "f.passphrase.value = 'long enough words'; f.querySelector('button.primary').click(); 1"
        )
        b.run("new Promise(function (ok) { setTimeout(ok, 300); })")
        assert not b.run("document.getElementById('vbackup-dlg').open"), "nothing left to do in the window"
        assert b.run("document.querySelector('#vbackup-dlg form').passphrase.value") == "", "no passphrase stays in the page"
        b.run("document.querySelector('[data-open=\"vbackup-dlg\"]').click(); 1")
        assert b.run("document.getElementById('vbackup-dlg').open"), "and it opens again by its button"
