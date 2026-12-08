"""GET /api/monitoring: month-by-month stability and accuracy of the model."""
import json
from http.server import BaseHTTPRequestHandler
from pathlib import Path

from _http import send  # noqa: E402

PATH = Path(__file__).resolve().parents[1] / "decisioning" / "monitoring.json"


class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        send(self, 204, {})

    def do_GET(self):
        send(self, 200, json.loads(PATH.read_text(encoding="utf-8")), cache="s-maxage=3600")
