#!/usr/bin/env python3
"""INTENTIONALLY VULNERABLE local lab target for authorized CORVUS testing.

Safety:
- Default bind is ONLY 127.0.0.1 (never exposed to the network). The
  ``--bind-any`` flag exists solely for the optional ``lab`` Docker Compose
  service, where the port is published to 127.0.0.1 only and the server is
  reachable inside the private compose network.
- Uses an in-memory SQLite database seeded per request; nothing is persisted.
- Only use it against your own CORVUS instance for pipeline / evidence runs.
  Do NOT expose it through a tunnel or scan third-party systems with it.

Deliberate weaknesses (for scanner/pipeline exercise):
- Missing security headers (CSP, X-Frame-Options, HSTS, etc.)
- Unescaped reflection on /search?q= (reflected XSS signal)
- Open redirect on /redirect?url=https://example.com
- Injectable /item?id=1 (error-based / boolean SQLi signal)
- Cookie without Secure/HttpOnly flags
- Exposed /admin and /robots.txt paths
- No rate limiting

Usage:
    python scripts/local_lab_server.py --port 8888
    # target for CORVUS: http://127.0.0.1:8888
"""
from __future__ import annotations

import argparse
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

LAB_HOST = "127.0.0.1"
INDEX_HTML = """<!doctype html>
<html><head><title>Corvus Local Lab</title></head>
<body>
<h1>Corvus Local Lab (intentionally vulnerable)</h1>
<form action="/search" method="get">
  <input name="q" value="hello" />
  <button type="submit">Search</button>
</form>
<ul>
  <li><a href="/search?q=hello">/search?q=hello</a></li>
  <li><a href="/redirect?url=http://127.0.0.1:8888/search?q=hello">/redirect (open redirect)</a></li>
  <li><a href="/item?id=1">/item?id=1</a></li>
  <li><a href="/admin">/admin</a></li>
</ul>
</body></html>
"""


def _seed_items() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT, price INTEGER)")
    conn.executemany(
        "INSERT INTO items (id, name, price) VALUES (?, ?, ?)",
        [(1, "alpha", 100), (2, "beta", 200), (3, "gamma", 300)],
    )
    return conn


class LabHandler(BaseHTTPRequestHandler):
    server_version = "CorvusLocalLab/1.0"
    quiet = True

    def log_message(self, fmt, *args):  # noqa: D401 - stdlib signature
        if not self.quiet:
            super().log_message(fmt, *args)

    def _send(self, status: int, body: bytes = b"", headers=None, content_type="text/html; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        # Deliberately insecure lab cookie (no Secure / HttpOnly / SameSite).
        self.send_header("Set-Cookie", "lab_session=insecure-demo; Path=/")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self._route(send_body=False)

    def do_GET(self):
        self._route(send_body=True)

    def do_OPTIONS(self):
        self._send(200, b"", headers={"Allow": "GET, HEAD, OPTIONS"}, content_type="text/plain")

    def _route(self, send_body: bool):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query, keep_blank_values=True)

        if path in ("/", "/index.html"):
            self._send(200, INDEX_HTML.encode("utf-8"))
        elif path == "/search":
            q = params.get("q", [""])[0]
            # Deliberate reflected XSS: raw value injected into HTML without escaping.
            body = f"<html><body><h2>Search results for: {q}</h2></body></html>"
            self._send(200, body.encode("utf-8"))
        elif path == "/redirect":
            url = params.get("url", [""])[0]
            if url.startswith(("http://", "https://")):
                # Deliberate open redirect.
                self._send(302, b"", headers={"Location": url}, content_type="text/plain")
            else:
                self._send(400, b"missing or invalid url", content_type="text/plain")
        elif path == "/item":
            raw_id = params.get("id", [""])[0]
            if raw_id == "":
                self._send(400, b"missing id", content_type="text/plain")
                return
            conn = _seed_items()
            try:
                # Deliberate SQL injection: raw user input concatenated into SQL.
                query = f"SELECT id, name, price FROM items WHERE id = {raw_id}"
                rows = conn.execute(query).fetchall()
                body = "\n".join(str(row) for row in rows) or "no rows"
                self._send(200, body.encode("utf-8"), content_type="text/plain")
            except sqlite3.Error as exc:
                self._send(500, f"SQL error: {exc}".encode("utf-8"), content_type="text/plain")
            finally:
                conn.close()
        elif path in ("/admin", "/login"):
            self._send(200, b"<html><body><h1>Admin panel (lab)</h1></body></html>")
        elif path == "/robots.txt":
            self._send(200, b"User-agent: *\nDisallow: /admin\n", content_type="text/plain")
        elif path == "/.git/HEAD":
            self._send(200, b"ref: refs/heads/main\n", content_type="text/plain")
        else:
            self._send(404, b"<html><body>Not found</body></html>")


def make_server(port: int = 0, bind_host: str = LAB_HOST) -> ThreadingHTTPServer:
    """Create the lab server. Loopback by default; bind_any only for compose lab service."""
    return ThreadingHTTPServer((bind_host, int(port)), LabHandler)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int, default=8888)
    parser.add_argument("--verbose", action="store_true", help="log requests to stderr")
    parser.add_argument(
        "--bind-any",
        action="store_true",
        help="bind 0.0.0.0 (only for the private compose 'lab' service; never expose publicly)",
    )
    args = parser.parse_args(argv)

    LabHandler.quiet = not args.verbose
    bind_host = "0.0.0.0" if args.bind_any else LAB_HOST
    server = make_server(args.port, bind_host=bind_host)
    port = server.server_address[1]
    print("INTENTIONALLY VULNERABLE local lab server - authorized local testing only.")
    print(f"Bind       : {bind_host} (target from local machine: http://{LAB_HOST}:{port})")
    if args.bind_any:
        print("Container  : reachable as http://lab:8888 from the compose network.")
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
