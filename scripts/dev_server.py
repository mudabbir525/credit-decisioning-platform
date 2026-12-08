"""Run the three API functions locally on http://127.0.0.1:8000 (the React dev server proxies to it)."""
import importlib.util
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))
sys.path.insert(0, str(ROOT))


def load(name):
    spec = importlib.util.spec_from_file_location(f"api_{name}", ROOT / "api" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.handler


ROUTES = {"/api/decide": load("decide"), "/api/model": load("model"), "/api/monitoring": load("monitoring")}


class Router(BaseHTTPRequestHandler):
    def _dispatch(self, method):
        h = ROUTES.get(self.path.split("?")[0])
        if h is None:
            self.send_error(404)
            return
        getattr(h, method)(self)

    def do_GET(self):
        self._dispatch("do_GET")

    def do_POST(self):
        self._dispatch("do_POST")

    def do_OPTIONS(self):
        self._dispatch("do_OPTIONS")


if __name__ == "__main__":
    print("API on http://127.0.0.1:8000")
    ThreadingHTTPServer(("127.0.0.1", 8000), Router).serve_forever()
