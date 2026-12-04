"""The web interface in a normal browser, to test it without the native window.

serve() publishes app/web/static on 127.0.0.1 and turns window.pywebview.api.*
into requests to a real Api object. Only for tests: the app itself opens no port.
"""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app.web import STATIC

BRIDGE = """window.pywebview = { api: new Proxy({}, { get: (_, name) => (...args) =>
  fetch(`/api/${name}`, { method: "POST", body: JSON.stringify(args) }).then(r => r.json()) }) };"""
TYPES = {".html": "text/html", ".js": "text/javascript", ".css": "text/css", ".png": "image/png",
         ".woff2": "font/woff2"}


def serve(api, script: str = ""):
    """Start the server. script -- JavaScript added after the page scripts.

    Returns (server, url). A POST to /result sets server.result and server.done.
    """
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, body: bytes, kind: str, code: int = 200):
            self.send_response(code)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            name = self.path.split("?")[0].lstrip("/") or "index.html"
            if name == "bridge.js":
                return self.send(BRIDGE.encode(), "text/javascript")
            if name == "test.js":
                return self.send(script.encode(), "text/javascript")
            path = (STATIC / name).resolve()
            if not path.is_relative_to(Path(STATIC).resolve()) or not path.is_file():
                return self.send(b"not found", "text/plain", 404)
            body = path.read_bytes()
            if name == "index.html":
                body = body.replace(b'<script src="componentes.js">',
                                    b'<script src="bridge.js"></script><script src="componentes.js">')
                if script:
                    body = body.replace(b"</body>", b'<script src="test.js"></script></body>')
            return self.send(body, TYPES.get(path.suffix, "application/octet-stream"))

        def do_POST(self):
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])) or b"null")
            if self.path == "/result":
                self.server.result = data
                self.server.done.set()
                return self.send(b"{}", "application/json")
            name = self.path.removeprefix("/api/")
            method = None if name.startswith("_") else getattr(api, name, None)
            if not callable(method):
                return self.send(b"{}", "application/json", 404)
            return self.send(json.dumps(method(*data)).encode(), "application/json")

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.result, server.done = None, threading.Event()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_address[1]}/"
