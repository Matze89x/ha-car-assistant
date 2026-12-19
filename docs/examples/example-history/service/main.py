"""Example service of an integration (docs/integrations.md, "Values as rings, bars and numbers"). Standard library only.

  GET /example/history.json  the drives it recorded, the lines of the tiles (replace drives() with your own data)
  GET /example/items.json    more tiles at run time (replace items() - a new value appears without a new package)
The page a tap on a tile opens is the big chart of the app (page kind "chart"): it asks this service for the same history.json.

The app asks the first two with a plain GET (no token): the service of an integration gets no Plugin API.
"""

import json
import math
import os
import time
from http.server import BaseHTTPRequestHandler, HTTPServer


def drives():
    """Three made-up drives: {"drives": [{"start", "end", "samples": [[unix seconds, {"series": number}]]}]}. The time makes the axis of the big chart real."""
    out, now = [], int(time.time())
    for d in range(3):
        start = now - (3 - d) * 86400
        samples = [
            [
                start + t * 10,
                {"example.speed": 40 + 40 * abs(math.sin((t + d * 7) / 9)), "example.temp": 60 + 25 * math.sin((t + d * 5) / 15)},
            ]
            for t in range(120)
        ]
        out.append({"start": start, "end": start + 1190, "samples": samples})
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
        path = self.path.partition("?")[0]
        if path == "/example/history.json":
            self._send(json.dumps(drives()).encode(), "application/json")
        elif path == "/example/items.json":
            self._send(json.dumps(items()).encode(), "application/json")
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, *args):
        print("request", self.path)


HTTPServer(("127.0.0.1", int(os.environ["CA_PORT"])), Handler).serve_forever()
