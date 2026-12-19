"""Example service of an integration (docs/integrations.md, "Values as rings, bars and numbers"). Standard library only.

  GET /example/history.json  the drives it recorded, the lines of the tiles (replace drives() with your own data)
  GET /example/items.json    more tiles at run time (replace items() - a new value appears without a new package)
  GET /example/big/?key=...  the page a tap on a tile opens (a frame page): here only the name of the series

The app asks the first two with a plain GET (no token): the service of an integration gets no Plugin API.
"""

import html
import json
import math
import os
import re
from http.server import BaseHTTPRequestHandler, HTTPServer


def drives():
    """Three made-up drives: {"drives": [{"start", "end", "samples": [[time, {"series": number}]]}]}. Only numbers and their order count."""
    out = []
    for d in range(3):
        samples = [
            [t, {"example.speed": 40 + 40 * abs(math.sin((t + d * 7) / 9)), "example.temp": 60 + 25 * math.sin((t + d * 5) / 15)}]
            for t in range(60)
        ]
        out.append({"start": d, "end": d + 1, "samples": samples})
    return {"drives": out}


def items():
    return {
        "items": [
            {"id": "load", "label": "Load", "shape": "ring", "signal": "example.load", "max": 100, "unit": "%", "warn": 0.8, "danger": 0.95}
        ]
    }


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: bytes, kind: str):
        self.send_response(200)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path, _, query = self.path.partition("?")
        if path == "/example/history.json":
            self._send(json.dumps(drives()).encode(), "application/json")
        elif path == "/example/items.json":
            self._send(json.dumps(items()).encode(), "application/json")
        elif path == "/example/big/":
            match = re.search(r"(?:^|&)key=([a-z][a-z0-9_.]{0,39})(?:&|$)", query)
            page = f"<!doctype html><meta charset=utf-8><body style='font-family:sans-serif'><h1>{html.escape(match.group(1) if match else '-')}</h1>"
            self._send(page.encode(), "text/html; charset=utf-8")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        print("request", self.path)


HTTPServer(("127.0.0.1", int(os.environ["CA_PORT"])), Handler).serve_forever()
