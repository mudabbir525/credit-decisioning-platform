"""POST /api/decide: score one loan application and return the decision with reasons."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import json
from http.server import BaseHTTPRequestHandler

from decisioning.httpio import send  # noqa: E402
from decisioning.engine import decide_application  # noqa: E402

MAX_BODY = 10_000

class handler(BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        send(self, 204, {})

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > MAX_BODY:
                return send(self, 413, {"ok": False, "errors": ["request too large"]})
            payload = json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return send(self, 400, {"ok": False, "errors": ["body must be valid JSON"]})
        try:
            result = decide_application(payload)
        except Exception:
            return send(self, 500, {"ok": False, "errors": ["internal error"]})
        send(self, 200 if result["ok"] else 400, result)
