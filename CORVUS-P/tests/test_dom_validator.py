"""Real-browser component tests for DOMValidator (no mocks, local HTTP server)."""
import html
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import pytest

from backend.core.dom_validator import DOMValidator, _launch_chromium

PAYLOAD = "<script>alert(1)</script>"
DIALOG_PAYLOAD = "<img src=x onerror=alert(1)>"


class _EchoHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed = urlparse(self.path)
        payload = parse_qs(parsed.query).get("corvus_test", [""])[0]
        if parsed.path == "/unescaped":
            body = f"<html><body>Hasil: {payload}</body></html>"
        elif parsed.path == "/escaped":
            body = f"<html><body>Hasil: {html.escape(payload)}</body></html>"
        elif parsed.path == "/dialog":
            body = "<html><body>Halaman memicu dialog<script>alert('x')</script></body></html>"
        else:
            body = "<html><body>Halaman bersih tanpa refleksi</body></html>"
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def base_url():
    server = ThreadingHTTPServer(("127.0.0.1", 0), _EchoHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


@pytest.fixture(scope="module", autouse=True)
def require_browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        try:
            browser = _launch_chromium(p)
        except Exception as exc:
            pytest.skip(f"Chromium/Chrome/Edge tidak tersedia: {exc}")
        browser.close()


def test_inject_payload_keeps_existing_query():
    url = DOMValidator._inject_payload("http://example.test/search?q=abc", PAYLOAD)
    assert "q=abc" in url
    assert "corvus_test=" in url


def test_unescaped_reflection_scores_one(base_url):
    assert DOMValidator.validate_xss(f"{base_url}/unescaped", PAYLOAD) == 1.0


def test_escaped_reflection_scores_half(base_url):
    assert DOMValidator.validate_xss(f"{base_url}/escaped", PAYLOAD) == 0.5


def test_no_reflection_scores_zero(base_url):
    assert DOMValidator.validate_xss(f"{base_url}/clean", PAYLOAD) == 0.0


def test_js_dialog_execution_scores_one(base_url):
    assert DOMValidator.validate_xss(f"{base_url}/dialog", DIALOG_PAYLOAD) == 1.0


def test_detail_reports_playwright_engine(base_url):
    detail = DOMValidator.validate_xss_detail(f"{base_url}/unescaped", "<b>probe</b>")
    assert detail["score"] == 1.0
    assert detail["state"] == "unescaped"
    assert detail["engine"] == "playwright-chromium"
    assert detail["browser_version"]
    assert detail["error"] is None
    assert detail["duration_ms"] >= 0
