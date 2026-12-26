"""Tests for scripts/loxs_cli.py (Loxs-compatible non-interactive adapter)."""
from __future__ import annotations

import importlib.util
import subprocess
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_adapter():
    spec = importlib.util.spec_from_file_location("loxs_cli", ROOT / "scripts" / "loxs_cli.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _start_lab():
    from scripts.local_lab_server import LabHandler, make_server

    LabHandler.quiet = True
    srv = make_server(0, bind_host="127.0.0.1")
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, port


def test_loxs_adapter_finds_lab_signals_and_parses():
    from backend.utils.parser import Parser

    srv, port = _start_lab()
    try:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "loxs_cli.py"), "-u", f"http://127.0.0.1:{port}", "--timeout", "30"],
            capture_output=True,
            text=True,
            timeout=90,
        )
        assert proc.returncode == 0, proc.stderr
        out = proc.stdout
        parsed = Parser.parse_loxs(out, base_url=f"http://127.0.0.1:{port}")
        types = {p["type"] for p in parsed}
        assert "xss" in types
        assert "sql_injection" in types
        assert "open_redirect" in types
        # /item is plain text; its SQL error page must not be misreported as XSS.
        item_xss = [p for p in parsed if p["type"] == "xss" and "/item" in p["endpoint"]]
        assert not item_xss
        for p in parsed:
            assert p["source"] == "loxs"
        # Summary line must not look like a finding marker.
        assert "[vuln" not in out.splitlines()[-1].lower()
    finally:
        srv.shutdown()
        srv.server_close()


def test_loxs_adapter_refuses_link_local_and_non_http():
    adapter = _load_adapter()
    assert adapter.scan("http://169.254.169.254/latest/meta-data", timeout=2) == []
    assert adapter.scan("file:///etc/passwd", timeout=2) == []


def test_loxs_adapter_no_params_no_findings():
    srv, port = _start_lab()
    try:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "loxs_cli.py"), "-u", f"http://127.0.0.1:{port}/admin", "--timeout", "10"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        assert proc.returncode == 0
        assert "[VULN]" not in proc.stdout
    finally:
        srv.shutdown()
        srv.server_close()
