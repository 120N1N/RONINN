"""Tests for the operator tooling added for local E2E runs."""
import hashlib
import importlib.util
import json
import sqlite3
import threading
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _load(script_name: str):
    spec = importlib.util.spec_from_file_location(script_name.removesuffix(".py"), ROOT / "scripts" / script_name)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _http(url: str, method: str = "GET"):
    req = urllib.request.Request(url, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, dict(resp.headers), resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read().decode("utf-8", errors="replace")


# ---------- local lab server ----------

@pytest.fixture(scope="module")
def lab_server():
    lab = _load("local_lab_server.py")
    server = lab.make_server(0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}"
    finally:
        server.shutdown()
        server.server_close()


def test_lab_server_is_vulnerable_by_design(lab_server):
    status, headers, body = _http(lab_server + "/")
    assert status == 200
    assert "<form" in body
    # Missing security headers by design.
    assert "Content-Security-Policy" not in headers
    assert "X-Frame-Options" not in headers

    status, _, body = _http(lab_server + "/search?q=%3Cscript%3Ealert(1)%3C/script%3E")
    assert status == 200
    assert "<script>alert(1)</script>" in body  # unescaped reflection

    # Redirect handled manually to inspect Location.
    opener = urllib.request.build_opener(type("NoRedirect", (urllib.request.HTTPRedirectHandler,), {
        "redirect_request": lambda self, *a, **k: None
    })())
    with pytest.raises(urllib.error.HTTPError) as excinfo:
        opener.open(lab_server + "/redirect?url=https://example.com", timeout=10)
    assert excinfo.value.code == 302
    assert excinfo.value.headers["Location"] == "https://example.com"

    status, _, body = _http(lab_server + "/item?id=1%20OR%201=1")
    assert status == 200
    assert "alpha" in body and "gamma" in body

    status, _, body = _http(lab_server + "/item?id=1'")
    assert status == 500
    assert "SQL error" in body


def test_lab_server_defaults_to_loopback():
    lab = _load("local_lab_server.py")
    assert lab.LAB_HOST == "127.0.0.1"
    server = lab.make_server(0)
    try:
        assert server.server_address[0] == "127.0.0.1"
    finally:
        server.server_close()


# ---------- readiness check ----------

def test_readiness_report_shape_and_no_secret_leak():
    readiness = _load("check_e2e_readiness.py")
    report = readiness.build_report(include_wsl=False)
    assert report["summary"]["host_scanners_present"] == [
        n for n in readiness.SCANNERS if report["host"]["tools"][n]["present"]
    ]
    assert isinstance(report["gaps"], list)
    assert report["config"]["exists"] is False or isinstance(report["config"]["llm_keys_present"], list)
    text = json.dumps(report)
    env_path = ROOT / ".env"
    if env_path.is_file():
        for raw in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in raw and not raw.strip().startswith("#"):
                key, value = raw.split("=", 1)
                value = value.strip().strip('"').strip("'")
                if key.strip() in readiness.LLM_KEY_NAMES and len(value) >= 8:
                    assert value not in text
    for key in ("DATABASE_URL=", "CLOUDFLARE_TUNNEL_TOKEN=", "JWT_SECRET="):
        assert key not in text


# ---------- evidence collector ----------

def _make_scan_db(path: Path, scan_id: str = "scan-test-1"):
    conn = sqlite3.connect(path)
    conn.execute(
        "CREATE TABLE scans (id TEXT PRIMARY KEY, target TEXT, mode TEXT, status TEXT, progress INTEGER, "
        "current_step TEXT, findings JSON, tool_outputs JSON, logs JSON, created_at TEXT, finished_at TEXT, "
        "duration_seconds REAL)"
    )
    findings = [{"type": "missing_security_headers", "severity": "INFO"}]
    logs = ["Phase 0", "Measured Duration: 4.7s"]
    conn.execute(
        "INSERT INTO scans VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            scan_id, "http://lab:8888", "quick", "COMPLETED", 100, "DONE",
            json.dumps(findings), json.dumps({"AI-BRAIN": {"status": "ok"}}), json.dumps(logs),
            "2026-12-26T05:00:00", "2026-12-26T05:00:05", 4.712,
        ),
    )
    conn.commit()
    conn.close()


def test_collector_exports_read_only_bundle(tmp_path):
    collector = _load("collect_scan_evidence.py")
    db_path = tmp_path / "corvus_test.db"
    _make_scan_db(db_path)
    before = hashlib.sha256(db_path.read_bytes()).hexdigest()

    tools_root = tmp_path / "tools_output"
    scan_tools = tools_root / "scan-test-1"
    scan_tools.mkdir(parents=True)
    (scan_tools / "parameters.json").write_text(json.dumps({"scan_id": "scan-test-1", "duration_seconds": 4.712}), encoding="utf-8")

    out_root = tmp_path / "evidence"
    results = collector.collect_evidence(
        out_root=out_root,
        sqlite_path=str(db_path),
        scan_id="scan-test-1",
        tools_output_root=tools_root,
    )
    assert hashlib.sha256(db_path.read_bytes()).hexdigest() == before  # DB untouched

    run_dir = Path(results[0]["run_dir"])
    manifest = json.loads((run_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["scan_id"] == "scan-test-1"
    assert manifest["source"]["read_only"] is True
    assert manifest["scan_summary"]["duration_seconds"] == 4.712
    assert manifest["scan_summary"]["findings_count"] == 1
    assert manifest["scan_summary"]["logs_count"] == 2
    assert (run_dir / "findings.json").is_file()
    assert "Measured Duration" in (run_dir / "logs.txt").read_text(encoding="utf-8")
    assert (run_dir / "tools_output" / "parameters.json").is_file()

    file_entries = {f["path"]: f for f in manifest["files"] if f["sha256"]}
    for rel, entry in file_entries.items():
        assert entry["sha256"] == hashlib.sha256((run_dir / rel).read_bytes()).hexdigest()


def test_collector_does_not_overwrite_existing_bundle(tmp_path):
    collector = _load("collect_scan_evidence.py")
    db_path = tmp_path / "corvus_test.db"
    _make_scan_db(db_path)
    first = collector.collect_evidence(out_root=tmp_path / "evidence", sqlite_path=str(db_path), scan_id="scan-test-1")
    second = collector.collect_evidence(out_root=tmp_path / "evidence", sqlite_path=str(db_path), scan_id="scan-test-1")
    assert first[0]["run_dir"] != second[0]["run_dir"]
    assert Path(first[0]["run_dir"]).is_dir() and Path(second[0]["run_dir"]).is_dir()


def test_collector_redacts_db_password():
    collector = _load("collect_scan_evidence.py")
    redacted = collector.redact_db_url("postgresql://corvus:supersecret@db:5432/corvus")
    assert "supersecret" not in redacted
    assert redacted == "postgresql://corvus:***@db:5432/corvus"


# ---------- Docker image tool wiring ----------

def test_dockerfile_wires_tools_invoked_by_orchestrator():
    dockerfile = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    # Go tools installed into $GOPATH/bin and available on PATH.
    for module in ("subfinder", "httpx", "nuclei", "katana", "gau", "ffuf", "dalfox"):
        assert f"/{module}" in dockerfile or f"/{module}@" in dockerfile
    assert "GOPATH/bin" in dockerfile
    # SQLMap: upstream repo only ships sqlmap.py; the orchestrator calls `sqlmap`.
    assert "/opt/sqlmap/sqlmap.py" in dockerfile
    assert "ln -s /opt/sqlmap/sqlmap.py /usr/local/bin/sqlmap" in dockerfile
    # FFuf wordlist resolved relative to WORKDIR /app.
    assert "WORKDIR /app" in dockerfile
    assert "/app/wordlists/common.txt" in dockerfile
    # Loxs: upstream v2.1.0 is interactive only, so the image installs the
    # non-interactive adapter under the `loxs` command name used by orchestrator.
    assert "/app/scripts/loxs_cli.py" in dockerfile
    assert "ln -s /app/scripts/loxs_cli.py /usr/local/bin/loxs" in dockerfile


def test_compose_has_opt_in_lab_profile_and_allowlist_passthrough():
    import re
    compose = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert re.search(r"^\s{2}lab:\s*$", compose, re.MULTILINE)
    assert 'profiles: ["lab"]' in compose
    assert "127.0.0.1:8888:8888" in compose
    assert "CORVUS_ALLOWED_LAB_TARGETS" in compose
    # Lab must not be part of the default service set.
    assert "tunnel" not in compose.split("lab:")[1].split("redis:")[0]
