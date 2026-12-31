"""Integration test for the scan pipeline: real HTTP API + local vulnerable target.

Scope and honest limits:
- Real: FastAPI app, SQLite test DB, auth, scan creation, local thread runner,
  native crawler, safe custom checks, VulnCore quick modules, RF confidence
  engine (models/ fallback), persistence, parameters.json, measured duration.
- Stubbed: LLM calls (``call_llm_for_user``) are disabled so the test never
  contacts external AI providers. External scanner binaries (nuclei, dalfox,
  ffuf, sqlmap, loxs) are absent on this machine and were not executed.
- The target is a throwaway HTTP server on 127.0.0.1; the SSRF guard is
  explicitly bypassed for that loopback address only.
"""
import json
import shutil
import threading
import time
import uuid
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest


class _LocalTargetHandler(BaseHTTPRequestHandler):
    hits = []
    lock = threading.Lock()

    def _record(self):
        with self.lock:
            self.hits.append((self.command, self.path))

    def _send(self, status, body=b"", headers=None, content_type="text/html; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def do_HEAD(self):
        self._record()
        if self.path in ("/", "/index.html"):
            self._send(200, b"", content_type="text/html")
        else:
            self._send(404, b"", content_type="text/plain")

    def do_OPTIONS(self):
        self._record()
        self._send(200, b"", headers={"Allow": "GET, HEAD, OPTIONS"})

    def do_GET(self):
        self._record()
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            body = (
                "<html><body><h1>Corvus Local Test Target</h1>"
                "<a href='/search?q=hello'>Search</a></body></html>"
            ).encode()
            self._send(200, body)
        elif path.startswith("/search"):
            body = b"<html><body>Search results</body></html>"
            self._send(200, body)
        else:
            self._send(404, b"<html><body>Not found</body></html>")

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def local_target():
    _LocalTargetHandler.hits = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _LocalTargetHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server, f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


def test_quick_scan_pipeline_end_to_end(local_target, monkeypatch):
    from fastapi.testclient import TestClient

    from backend.app import app
    from backend.core import orchestrator as orchestrator_module
    from backend.db import models
    from backend.db.database import SessionLocal
    from backend.utils.security import SecurityValidator

    server, base_url = local_target

    # 1. Allow the loopback test target ONLY (delegate every other URL to the real guard).
    original_validate = SecurityValidator.validate_target

    def _allow_loopback(url, is_admin=False):
        if isinstance(url, str) and url.startswith(base_url):
            return url
        return original_validate(url, is_admin=is_admin)

    monkeypatch.setattr(SecurityValidator, "validate_target", staticmethod(_allow_loopback))

    # 2. Disable external LLM calls; the orchestrator must fall back to heuristics.
    def _offline_llm(*args, **kwargs):
        return {"result": "Error: LLM disabled in offline integration test"}

    monkeypatch.setattr(orchestrator_module, "call_llm_for_user", _offline_llm)

    username = f"itest_{uuid.uuid4().hex[:8]}"
    password = "TestPassw0rd!"
    created_scan_id = None

    with TestClient(app) as client:
        reg = client.post("/api/auth/register", json={
            "username": username,
            "email": f"{username}@example.test",
            "password": password,
        })
        assert reg.status_code == 200, reg.text

        login = client.post("/api/auth/login", json={"username": username, "password": password})
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        started_wall = time.perf_counter()
        resp = client.post("/api/scan", headers=headers, json={"target": base_url, "mode": "quick"})
        assert resp.status_code == 200, resp.text
        body = resp.json()
        created_scan_id = body["id"]
        assert body["status"] == "PENDING"

        # Poll through the public API until the local runner finishes.
        deadline = time.time() + 120
        scan_payload = None
        while time.time() < deadline:
            poll = client.get(f"/api/scan/{created_scan_id}", headers=headers)
            assert poll.status_code == 200, poll.text
            scan_payload = poll.json()
            if scan_payload["status"] in ("COMPLETED", "FAILED"):
                break
            time.sleep(0.5)

        wall_elapsed = time.perf_counter() - started_wall
        assert scan_payload is not None
        assert scan_payload["status"] == "COMPLETED", scan_payload
        assert scan_payload["progress"] == 100

    db = SessionLocal()
    try:
        # The orchestrator marks COMPLETED before writing the final log lines and
        # parameters.json; wait for the closing marker to avoid a read race.
        deadline = time.time() + 15
        scan = None
        while time.time() < deadline:
            db.expire_all()
            scan = db.query(models.Scan).filter(models.Scan.id == created_scan_id).first()
            if scan and scan.status == "COMPLETED" and any(
                "Measured Duration" in line for line in (scan.logs or [])
            ):
                break
            time.sleep(0.2)
        assert scan is not None
        assert scan.status == "COMPLETED"
        assert scan.finished_at is not None
        assert scan.created_at is not None

        # Measured duration must be persisted in DB and be a real positive elapsed time.
        assert scan.duration_seconds is not None
        assert 0 < scan.duration_seconds <= wall_elapsed + 0.5
        assert scan.duration_seconds >= 0.9  # includes the 5 x 0.2s rate-limit probe sleeps

        # Findings must come from real HTTP checks against the local target.
        findings = list(scan.findings or [])
        assert findings, "expected real findings from the local target"
        types = {str(f.get("type") or "").lower() for f in findings}
        assert "missing_security_headers" in types
        assert "clickjacking" in types
        assert "rate_limiting" in types

        # RF confidence engine ran with the models/ fallback model.
        assert any("rf_validation" in f for f in findings)
        assert any(f.get("confidence_score") is not None for f in findings)

        logs = list(scan.logs or [])
        assert any("CORVUS SCAN ENGINE FINISHED" in line for line in logs)
        assert any("Measured Duration" in line for line in logs)
        assert any("Phase 5: CUSTOM SAFE HEURISTIC AUDIT MODULES" in line for line in logs)
        assert any("VulnCore" in line for line in logs)
        # LLM path was reached but must show the offline fallback, not a cloud answer.
        assert any("LLM unavailable for" in line for line in logs)
        assert any("no validation decision recorded" in line for line in logs)
        assert any(
            f.get("ai_brain_status") == "LLM unavailable, fallback to heuristic rule."
            for f in findings
        )
        db_finished = scan.finished_at
        db_duration = scan.duration_seconds
        findings_count = len(findings)
    finally:
        db.close()

    out_dir = Path("tools_output") / created_scan_id
    try:
        params_path = out_dir / "parameters.json"
        assert params_path.is_file(), f"missing {params_path}"
        params = json.loads(params_path.read_text(encoding="utf-8"))
        assert params["scan_id"] == created_scan_id
        assert params["status"] == "COMPLETED"
        assert params["findings_count"] == findings_count
        assert params["duration_seconds"] == pytest.approx(db_duration, abs=1e-3)
        assert abs((datetime.fromisoformat(params["timestamp"]) - db_finished).total_seconds()) < 0.01
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)

    # The local server really received crawler + custom-check + VulnCore traffic.
    with _LocalTargetHandler.lock:
        hits = list(_LocalTargetHandler.hits)
    assert len(hits) >= 15, f"expected real HTTP traffic, got {len(hits)} requests"
    assert any(method == "OPTIONS" for method, _ in hits)
    assert any(method == "HEAD" for method, _ in hits)
    assert any(path == "/" for _, path in hits)
    # VulnCore A09 probe (real request from the scan pipeline to the local server).
    assert any(path.startswith("/?corvus_debug_test=") for _, path in hits)
