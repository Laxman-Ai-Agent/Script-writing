"""Script Studio dashboard: python -X utf8 script-system/dashboard/server.py  ->  http://localhost:8765
New feature = new api_<x>.py with a ROUTES dict, added to MODULES below, plus static/<x>.js."""
import json, mimetypes, sys, traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import api_grid, api_topics
from store import CHANNELS, Bad

PORT = 8765
STATIC = Path(__file__).parent / "static"
MODULES = [api_grid, api_topics]
ROUTES = {("GET", "/api/channels"): lambda q: CHANNELS}
for m in MODULES:
    ROUTES.update(m.ROUTES)


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _handle(self, method):
        url = urlparse(self.path)
        if not url.path.startswith("/api/"):
            return self._static(url.path) if method == "GET" else self._send(405, {"error": "method"})
        # other websites open in the browser must not be able to call this local API
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).netloc != self.headers.get("Host"):
            return self._send(403, {"error": "cross-origin request refused"})
        fn = ROUTES.get((method, url.path))
        if not fn:
            return self._send(404, {"error": "no such route"})
        try:
            if method == "GET":
                arg = {k: v[0] for k, v in parse_qs(url.query).items()}
            else:
                if "application/json" not in self.headers.get("Content-Type", ""):
                    return self._send(415, {"error": "JSON body required"})
                arg = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
            self._send(200, fn(arg))
        except Bad as e:
            self._send(409, {"error": str(e)})
        except KeyError as e:
            self._send(400, {"error": f"missing field {e}"})
        except Exception as e:  # sheet/API failure: show it, keep the server up
            traceback.print_exc()
            net = "Unable to find the server" in str(e) or "TransportError" in type(e).__name__
            self._send(500, {"error": "Google Sheet not reachable: check internet and press Refresh." if net
                             else f"{type(e).__name__}: {e}"})

    def _static(self, path):
        f = (STATIC / (path.lstrip("/") or "index.html")).resolve()
        if not f.is_relative_to(STATIC.resolve()) or not f.is_file():
            return self._send(404, b"not found", "text/plain")
        ctype = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
        self._send(200, f.read_bytes(), ctype + ("; charset=utf-8" if ctype.startswith(("text", "application/j")) else ""))

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_PUT(self):
        self._handle("PUT")

    def do_DELETE(self):
        self._handle("DELETE")

    def log_message(self, fmt, *a):
        if "/api/" in str(a[0] if a else ""):
            sys.stderr.write("%s\n" % (fmt % a))


if __name__ == "__main__":
    print(f"Script Studio on http://localhost:{PORT}")
    # ponytail: single-threaded on purpose: the Google API client is not thread-safe (threaded = mixed-up responses)
    HTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
