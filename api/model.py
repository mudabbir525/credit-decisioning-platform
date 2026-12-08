"""GET /api/model: the whole scorecard (every bin and its points), so nothing is hidden."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from http.server import BaseHTTPRequestHandler

from decisioning.httpio import send  # noqa: E402
from decisioning.scorecard import load_model  # noqa: E402

class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        send(self, 204, {})

    def do_GET(self):
        send(self, 200, load_model(), cache="s-maxage=3600")
