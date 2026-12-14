"""The start of the app for the browser tests: a start that fails says what the app wrote."""

import os
import sys
import urllib.error
import urllib.request

import pytest

from browser_app import serving


def test_a_start_that_fails_is_tried_again_and_says_why(capsys):
    broken = [sys.executable, "-c", "print('no such module here'); raise SystemExit(3)"]
    with pytest.raises(SystemExit, match="no such module here"), serving(dict(os.environ), command=broken, seconds=30):
        pass
    err = capsys.readouterr().err
    assert "try 1 of 2" in err and "try 2 of 2" in err


def test_an_app_that_answers_is_stopped_afterwards():
    answer = (
        "import os, http.server as h\n"
        "class A(h.BaseHTTPRequestHandler):\n"
        "    def do_GET(self):\n"
        "        self.send_response(200); self.end_headers()\n"
        "h.ThreadingHTTPServer(('127.0.0.1', int(os.environ['CARASSISTANT_PORT'])), A).serve_forever()\n"
    )
    with serving(dict(os.environ), command=[sys.executable, "-c", answer], seconds=30) as base:
        assert urllib.request.urlopen(base + "/healthz", timeout=5).status == 200
    with pytest.raises(urllib.error.URLError):
        urllib.request.urlopen(base + "/healthz", timeout=2)
