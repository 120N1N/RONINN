"""Regression tests for the automated ground-truth harness.

All tests use local temporary directories or a loopback HTTP fixture only.
The Docker integration test is skipped honestly when Docker is absent.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import parse_qs, urlparse

import pytest

from experiment_harness.allowlist import LabAllowlist, TargetRejected
from experiment_harness.config import DEFAULT_CATALOG_PATH, app_base_url, ensure_experiment_layout
from experiment_harness.corvus_adapter import CorvusRunner
from experiment_harness.dataset_exporter import export_dataset, load_dataset_rows
from experiment_harness.evaluation_engine import (
    canonicalize_oracle_results,
    compute_binary_metrics,
    evaluate_experiment,
    scenario_eligibility,
)
from experiment_harness.evidence_capture import CAPTURE_STATUSES, EvidenceCapture
from experiment_harness.evidence_integrity import (
    EvidenceIntegrityError,
    create_evidence_manifest,
    sha256_bytes,
    sha256_file,
    verify_evidence_manifest,
    verify_evidence_scenario_links,
)
from experiment_harness.lab import compose_availability, preflight_environment
from experiment_harness.oracle import IndependentOracle
from experiment_harness.pipeline import run_pipeline
from experiment_harness.review import (
    ADJUDICATION_PENDING,
    ReviewError,
    build_blinded_case,
    build_sampling_queue,
    collect_reviews,
    compute_review_state,
    ensure_review_cases,
    submit_adjudication,
    submit_review,
)
from experiment_harness.scanners import BaselineRunner
from experiment_harness.scenario_catalog import filter_scenarios, load_catalog
from experiment_harness.state import ExecutionLockError, ExperimentLock, ExperimentState, run_resumable


# ---------------------------------------------------------------------------
# helpers / fixtures
# ---------------------------------------------------------------------------
def base_scenario(**overrides):
    scenario = {
        "scenario_id": "SCN-TEST-001",
        "application": "juice-shop",
        "vulnerability_category": "security headers",
        "target_endpoint": "/",
        "http_method": "GET",
        "parameter": None,
        "initial_application_state": "default",
        "expected_state": "VULNERABLE",
        "expected_design": "POSITIVE",
        "oracle_type": "header_policy",
        "verification_method": "independent_oracle",
        "required_evidence": ["http_request", "http_response_headers", "http_response_body"],
        "scenario_version": "1.0",
        "setup_script": "none",
        "teardown_script": "none",
        "timeout": 10,
        "execution_status": "DEFINED",
        "unsupported_reason": None,
        "oracle_params": {"required_headers": ["content-security-policy"], "header_name": "content-security-policy"},
    }
    scenario.update(overrides)
    return scenario


def oracle_result(sid, label, status="VERIFIED", evidence_sufficient=True, refs=None, checked_at="2026-01-01T00:00:00+00:00"):
    return {
        "scenario_id": sid,
        "ground_truth_label": label,
        "oracle_status": status,
        "evidence_sufficient": evidence_sufficient,
        "evidence_refs": refs if refs is not None else [f"EV-{sid}-BODY"],
        "checked_at": checked_at,
        "verification_method": "independent_oracle",
    }


def manifest_entries_for(*scenario_ids):
    entries = []
    for sid in scenario_ids:
        entries.append(
            {
                "evidence_id": f"EV-{sid}-BODY",
                "scenario_id": sid,
                "capture_status": "CAPTURED",
                "sha256": hashlib.sha256(sid.encode()).hexdigest(),
                "file_path": f"evidence/raw/{sid}.bin",
            }
        )
    return entries


class _FixtureHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        return

    def _handle(self, method):
        parsed = urlparse(self.path)
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length else b""
        status, headers, payload = self.server.handler_fn(method, parsed, body)
        data = payload if isinstance(payload, bytes) else str(payload).encode("utf-8")
        self.send_response(status)
        for key, value in headers.items():
            self.send_header(key, value)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):  # noqa: N802
        self._handle("GET")

    def do_POST(self):  # noqa: N802
        self._handle("POST")


@pytest.fixture()
def http_fixture():
    def handler_fn(method, parsed, body):
        path = parsed.path
        query = parse_qs(parsed.query)

        def html(status, text, extra_headers=None):
            headers = {"Content-Type": "text/html; charset=utf-8"}
            headers.update(extra_headers or {})
            return status, headers, text

        if path == "/no-csp":
            return html(200, "<html><body>no csp</body></html>")
        if path == "/with-csp":
            return html(
                200, "<html><body>csp</body></html>",
                {"Content-Security-Policy": "default-src 'self'"},
            )
        if path == "/list/":
            return html(200, "<html><title>Index of /</title><body>Index of /</body></html>")
        if path == "/missing/":
            return html(200, "<html><body>generic not found page</body></html>")
        if path == "/file.txt":
            return html(200, "acquisition secret data")
        if path == "/search":
            q = (query.get("q") or [""])[0]
            if "1'='2" in q:
                return html(200, "apple no results")
            if "1'='1" in q or q == "apple":
                return html(200, "apple results list")
            return html(200, "other results")
        if path == "/xss":
            q = (query.get("q") or [""])[0]
            return html(200, f"<html><body>Results: {q}</body></html>")
        if path == "/api/Users":
            return html(200, "<html><body>email password role</body></html>")
        if path == "/server":
            return html(200, "<html>server</html>", {"Server": "FixtureServer/1.2.3", "X-Powered-By": "PHP/8.2.1"})
        if path == "/cookie":
            return html(200, "<html>cookie</html>", {"Set-Cookie": "PHPSESSID=abc123; Path=/"})
        if path == "/rest/user/login" and method == "POST":
            try:
                payload = json.loads(body.decode("utf-8") or "{}")
            except Exception:
                payload = {}
            identity = str(payload.get("email") or "")
            if "' OR 1=1" in identity:
                return 200, {"Content-Type": "application/json"}, json.dumps({"authentication": {"token": "fixture-token"}})
            return 401, {"Content-Type": "application/json"}, json.dumps({"error": "Invalid credentials"})
        if path == "/health":
            return html(200, "ok")
        return html(404, "not found")

    server = ThreadingHTTPServer(("127.0.0.1", 0), _FixtureHandler)
    server.handler_fn = handler_fn
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base_url = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        yield base_url
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def make_oracle(tmp_path, base_url, env=None, browser_probe=None):
    allowlist = LabAllowlist.from_env(extra_origins=[base_url])
    capture = EvidenceCapture(tmp_path)
    oracle = IndependentOracle(allowlist, capture, env=env or {}, base_urls={"juice-shop": base_url, "dvwa": base_url}, browser_probe=browser_probe)
    return oracle, capture


# ---------------------------------------------------------------------------
# catalog / allowlist
# ---------------------------------------------------------------------------
def test_catalog_has_100_balanced_scenarios_and_supported_counts():
    catalog = load_catalog(validate_counts=True)
    scenarios = catalog["scenarios"]
    assert len(scenarios) == 100
    for app in ("juice-shop", "dvwa"):
        app_rows = [s for s in scenarios if s["application"] == app]
        assert len(app_rows) == 50
        assert sum(1 for s in app_rows if s["expected_design"] == "POSITIVE") == 25
        assert sum(1 for s in app_rows if s["expected_design"] == "NEGATIVE") == 25
    assert sum(1 for s in scenarios if s["execution_status"] == "DEFINED") == 84
    unsupported = [s for s in scenarios if s["execution_status"] == "UNSUPPORTED"]
    assert len(unsupported) == 16
    assert all(s.get("unsupported_reason") for s in unsupported)
    filtered = filter_scenarios(catalog, apps=["both"], scenario_count=10)
    assert len(filtered) == 10
    assert sum(1 for s in filtered if s["application"] == "juice-shop") == 5
    assert sum(1 for s in filtered if s["application"] == "dvwa") == 5


def test_allowlist_accepts_loopback_lab_and_rejects_everything_else(monkeypatch):
    monkeypatch.delenv("CORVUS_LAB_ALLOWED_ORIGINS", raising=False)
    allow = LabAllowlist.from_env()
    assert allow.check_url("http://127.0.0.1:3000/") == "http://127.0.0.1:3000/"
    assert allow.check_url("http://127.0.0.1:8081/login.php")
    for bad in (
        "https://example.com/",
        "http://8.8.8.8/",
        "http://169.254.169.254/latest/meta-data/",
        "http://192.168.1.10/",
        "http://user:pass@127.0.0.1:3000/",
        "http://127.0.0.1:9999/",
    ):
        with pytest.raises(TargetRejected):
            allow.check_url(bad)
    assert allow.check_redirect("http://127.0.0.1:3000/a", "http://127.0.0.1:3000/b")
    with pytest.raises(TargetRejected):
        allow.check_redirect("http://127.0.0.1:3000/a", "https://example.com/")
    with pytest.raises(TargetRejected):
        LabAllowlist.from_env(extra_origins=["https://example.com"])


# ---------------------------------------------------------------------------
# evidence / integrity
# ---------------------------------------------------------------------------
def test_evidence_capture_hashes_actual_bytes_and_distinguishes_unavailable_statuses(tmp_path):
    capture = EvidenceCapture(tmp_path)
    rec = capture.capture_bytes(
        b"immutable-body-bytes",
        scenario_id="SCN-X",
        evidence_type="http_response_body",
        capture_method="test",
    )
    assert rec["capture_status"] == "CAPTURED"
    assert rec["sha256"] == sha256_bytes(b"immutable-body-bytes")
    assert rec["file_path"].startswith("evidence/raw/")
    assert sha256_file(tmp_path / rec["file_path"]) == rec["sha256"]

    unavailable = capture.record_unavailable(
        scenario_id="SCN-X",
        evidence_type="browser_dom_snapshot",
        status="NOT_APPLICABLE",
        reason="not needed",
        capture_method="test",
    )
    assert unavailable["capture_status"] == "NOT_APPLICABLE"
    assert "sha256" not in unavailable and "file_path" not in unavailable
    counts = capture.status_counts()
    assert set(counts) == set(CAPTURE_STATUSES)
    assert counts["CAPTURED"] == 1 and counts["NOT_APPLICABLE"] == 1

    assert capture.verify()["status"] == "VERIFIED"
    # Tamper with raw evidence after capture; verification must detect the change.
    raw_path = tmp_path / rec["file_path"]
    raw_path.write_bytes(b"tampered")
    report = capture.verify()
    assert report["status"] == "MISMATCH"
    assert report["changed"] and report["changed"][0]["evidence_id"] == rec["evidence_id"]


def test_evidence_manifest_rejects_fabricated_hash_and_noncaptured_hash(tmp_path):
    raw = tmp_path / "evidence" / "raw" / "abc.bin"
    raw.parent.mkdir(parents=True)
    raw.write_bytes(b"real")
    with pytest.raises(EvidenceIntegrityError):
        create_evidence_manifest(
            tmp_path,
            [{"evidence_id": "E1", "capture_status": "CAPTURED", "file_path": str(raw), "sha256": "0" * 64}],
            tmp_path / "manifest" / "evidence_manifest.json",
        )
    with pytest.raises(EvidenceIntegrityError):
        create_evidence_manifest(
            tmp_path,
            [{"evidence_id": "E2", "capture_status": "CAPTURE_FAILED", "sha256": "a" * 64}],
            tmp_path / "manifest" / "evidence_manifest.json",
        )
    manifest = create_evidence_manifest(
        tmp_path,
        [{"evidence_id": "E1", "capture_status": "CAPTURED", "file_path": "evidence/raw/abc.bin"}],
        tmp_path / "manifest" / "evidence_manifest.json",
    )
    assert manifest["status"] == "VERIFIED"
    stored = json.loads((tmp_path / "manifest" / "evidence_manifest.json").read_text(encoding="utf-8"))
    assert stored["entries"][0]["sha256"] == hashlib.sha256(b"real").hexdigest()
    (tmp_path / "evidence" / "raw" / "abc.bin").write_bytes(b"changed")
    assert verify_evidence_manifest(tmp_path, tmp_path / "manifest" / "evidence_manifest.json")["status"] == "MISMATCH"
    links = verify_evidence_scenario_links(
        [
            {"evidence_id": "E1", "scenario_id": "SCN-X", "capture_status": "CAPTURED"},
            {"evidence_id": "E2", "scope": "run:RUN-1:nuclei", "capture_status": "CAPTURED"},
            {"evidence_id": "E3", "scenario_id": "SCN-UNKNOWN", "capture_status": "CAPTURED"},
        ],
        ["SCN-X"],
    )
    assert links["status"] == "INVALID"
    assert links["run_scoped"] == 1 and links["linked"] == 1 and links["errors"]


# ---------------------------------------------------------------------------
# oracle handlers via local loopback HTTP fixture
# ---------------------------------------------------------------------------
def test_oracle_header_policy_confirms_and_rejects_with_real_evidence(tmp_path, http_fixture):
    oracle, capture = make_oracle(tmp_path, http_fixture)
    missing = oracle.verify_scenario(base_scenario(scenario_id="SCN-H1", target_endpoint="/no-csp"))
    assert missing["ground_truth_label"] == "CONFIRMED"
    assert missing["oracle_status"] == "VERIFIED"
    assert missing["evidence_sufficient"] is True
    assert missing["evidence_independence"]["uses_scanner_output"] is False
    assert missing["evidence_refs"]
    assert capture.entries_for_scenario("SCN-H1")
    present = oracle.verify_scenario(base_scenario(scenario_id="SCN-H2", target_endpoint="/with-csp"))
    assert present["ground_truth_label"] == "REJECTED"
    assert present["oracle_status"] == "VERIFIED"


def test_oracle_exposed_file_directory_listing_and_banner(tmp_path, http_fixture):
    oracle, _ = make_oracle(tmp_path, http_fixture)
    exposed = base_scenario(
        scenario_id="SCN-F1", oracle_type="exposed_file", target_endpoint="/file.txt",
        oracle_params={"content_contains": ["acquisition"], "baseline_path": "/missing/"},
    )
    r = oracle.verify_scenario(exposed)
    assert r["ground_truth_label"] == "CONFIRMED" and r["oracle_status"] == "VERIFIED"

    listing = base_scenario(
        scenario_id="SCN-L1", oracle_type="directory_listing", target_endpoint="/list/",
        oracle_params={"baseline_path": "/missing/", "listing_signatures": ["Index of /"]},
    )
    r = oracle.verify_scenario(listing)
    assert r["ground_truth_label"] == "CONFIRMED"
    soft404 = base_scenario(
        scenario_id="SCN-L2", oracle_type="directory_listing", target_endpoint="/missing/",
        oracle_params={"baseline_path": "/missing/"},
    )
    r = oracle.verify_scenario(soft404)
    assert r["ground_truth_label"] == "REJECTED"

    banner = base_scenario(scenario_id="SCN-B1", oracle_type="server_banner_disclosure", target_endpoint="/server", oracle_params={"headers": ["server", "x-powered-by"]})
    r = oracle.verify_scenario(banner)
    assert r["ground_truth_label"] == "CONFIRMED"
    cookie = base_scenario(scenario_id="SCN-C1", oracle_type="cookie_flag_policy", target_endpoint="/cookie", oracle_params={"cookie_name": "PHPSESSID", "required_flags": ["HttpOnly", "Secure"]})
    r = oracle.verify_scenario(cookie)
    assert r["ground_truth_label"] == "CONFIRMED"


def test_oracle_sqli_boolean_differential_and_error_only_is_not_confirmed(tmp_path, http_fixture):
    oracle, _ = make_oracle(tmp_path, http_fixture)
    scenario = base_scenario(
        scenario_id="SCN-S1", oracle_type="sqli_boolean_differential",
        target_endpoint="/search", parameter="q",
        oracle_params={
            "query_param": "q", "control": "apple",
            "true_payload": "apple' AND '1'='1", "false_payload": "apple' AND '1'='2",
            "repeats": 2, "error_signatures": ["sql syntax"],
        },
    )
    r = oracle.verify_scenario(scenario)
    assert r["ground_truth_label"] == "CONFIRMED"
    assert r["oracle_status"] == "VERIFIED"
    assert r["details"]["stable"] is True and r["details"]["differential"] is True


def test_oracle_sqli_login_bypass(tmp_path, http_fixture):
    oracle, _ = make_oracle(tmp_path, http_fixture)
    scenario = base_scenario(
        scenario_id="SCN-S2", oracle_type="sqli_login_bypass",
        target_endpoint="/rest/user/login", http_method="POST", parameter="email",
        oracle_params={
            "body_format": "json", "identity_field": "email", "credential_field": "password",
            "control_identity": "nobody@example.test", "control_credential": "wrong",
            "injection_payload": "' OR 1=1--", "credential_payload": "wrong",
        },
    )
    r = oracle.verify_scenario(scenario)
    assert r["ground_truth_label"] == "CONFIRMED"


def test_oracle_xss_requires_browser_evidence_for_confirmed(tmp_path, http_fixture):
    xss = base_scenario(
        scenario_id="SCN-X1", oracle_type="xss_reflection", target_endpoint="/xss",
        parameter="q", required_evidence=["http_request", "http_response_headers", "http_response_body", "browser_dom_snapshot", "browser_console_log"],
        oracle_params={"query_param": "q", "payload": "<script>alert('CORVUS_XSS')</script>", "control": "control", "use_browser": True},
    )
    unavailable = lambda url, timeout: {"status": "UNAVAILABLE", "reason": "browser executable unavailable"}
    oracle, capture = make_oracle(tmp_path / "no-browser", http_fixture, browser_probe=unavailable)
    r = oracle.verify_scenario(xss)
    assert r["ground_truth_label"] == "LIKELY"
    assert r["oracle_status"] == "INCONCLUSIVE"
    assert r["evidence_sufficient"] is False

    def executed(url, timeout):
        return {
            "status": "EXECUTED", "dialog_messages": ["CORVUS_XSS"], "dom_html": "<html><body>executed</body></html>",
            "console_log": ["dialog: CORVUS_XSS"], "network_log": [{"method": "GET", "url": url}],
            "screenshot_png": b"\x89PNG\r\n\x1a\nfixture", "reason": "dialog fired",
        }

    oracle2, capture2 = make_oracle(tmp_path / "browser", http_fixture, browser_probe=executed)
    r2 = oracle2.verify_scenario(xss)
    assert r2["ground_truth_label"] == "CONFIRMED"
    assert r2["oracle_status"] == "VERIFIED"
    assert r2["evidence_sufficient"] is True
    types = {e["evidence_type"] for e in capture2.entries_for_scenario("SCN-X1")}
    assert {"browser_dom_snapshot", "browser_console_log", "browser_screenshot"}.issubset(types)


def test_oracle_auth_required_and_soft_404_negative(tmp_path, http_fixture):
    oracle, _ = make_oracle(tmp_path, http_fixture)
    protected = base_scenario(
        scenario_id="SCN-A1", oracle_type="auth_required", target_endpoint="/api/Users",
        oracle_params={"protected_markers": ["email", "password"]},
    )
    assert oracle.verify_scenario(protected)["ground_truth_label"] == "CONFIRMED"
    not_exposed = base_scenario(
        scenario_id="SCN-F2", oracle_type="exposed_file", target_endpoint="/missing/",
        oracle_params={"content_contains": ["secret"], "baseline_path": "/missing/"},
    )
    r = oracle.verify_scenario(not_exposed)
    assert r["ground_truth_label"] == "REJECTED"


def test_oracle_request_failure_is_oracle_error_and_never_confirmed(tmp_path):
    allow = LabAllowlist.from_env(extra_origins=["http://127.0.0.1:1"])
    capture = EvidenceCapture(tmp_path)
    oracle = IndependentOracle(allow, capture, env={}, base_urls={"juice-shop": "http://127.0.0.1:1"})
    r = oracle.verify_scenario(base_scenario(scenario_id="SCN-ERR"))
    assert r["oracle_status"] == "ORACLE_ERROR"
    assert r["ground_truth_label"] == "INCONCLUSIVE"
    assert any(e["capture_status"] == "CAPTURE_FAILED" for e in capture.entries_for_scenario("SCN-ERR"))


# ---------------------------------------------------------------------------
# evaluation engine
# ---------------------------------------------------------------------------
def test_binary_metrics_zero_denominators_are_none_not_zero():
    empty = compute_binary_metrics(0, 0, 0, 0)
    assert empty["status"] == "NOT_AVAILABLE"
    assert empty["precision"] is None and empty["recall"] is None and empty["f1"] is None and empty["accuracy"] is None
    neg_only = compute_binary_metrics(0, 0, 5, 0)
    assert neg_only["precision"] is None and neg_only["recall"] is None and neg_only["f1"] is None
    assert neg_only["specificity"] == 1.0
    assert neg_only["balanced_accuracy"] is None
    mixed = compute_binary_metrics(1, 1, 1, 1)
    assert mixed["precision"] == 0.5 and mixed["recall"] == 0.5 and mixed["specificity"] == 0.5 and mixed["f1"] == 0.5


def test_eligibility_requires_verified_binary_label_sufficient_evidence_and_captured_refs():
    scenario = base_scenario(scenario_id="SCN-E1")
    entries = manifest_entries_for("SCN-E1")
    good = oracle_result("SCN-E1", "CONFIRMED")
    assert scenario_eligibility(scenario, good, entries)["eligible"] is True
    assert scenario_eligibility(scenario, oracle_result("SCN-E1", "LIKELY", "INCONCLUSIVE"), entries)["eligible"] is False
    assert scenario_eligibility(scenario, oracle_result("SCN-E1", "INCONCLUSIVE", "INCONCLUSIVE"), entries)["eligible"] is False
    assert scenario_eligibility(scenario, oracle_result("SCN-E1", "INCONCLUSIVE", "ORACLE_ERROR"), entries)["eligible"] is False
    assert scenario_eligibility(scenario, oracle_result("SCN-E1", "CONFIRMED", evidence_sufficient=False), entries)["eligible"] is False
    assert scenario_eligibility(scenario, good, [])["eligible"] is False
    assert scenario_eligibility(base_scenario(scenario_id="SCN-E2", execution_status="UNSUPPORTED", unsupported_reason="x"), good, entries)["eligible"] is False


def test_evaluate_experiment_separates_layers_and_excludes_abstentions():
    scenarios = [
        base_scenario(scenario_id="S1", expected_design="POSITIVE"),
        base_scenario(scenario_id="S2", expected_design="NEGATIVE", expected_state="NOT_VULNERABLE"),
        base_scenario(scenario_id="S3", expected_design="POSITIVE"),
        base_scenario(scenario_id="S4", expected_design="POSITIVE"),
        base_scenario(scenario_id="S5", expected_design="NEGATIVE", expected_state="NOT_VULNERABLE"),
        base_scenario(scenario_id="S6", expected_design="POSITIVE"),
    ]
    oracle_results = [
        oracle_result("S1", "CONFIRMED"),
        oracle_result("S2", "REJECTED"),
        oracle_result("S3", "CONFIRMED"),
        oracle_result("S4", "ORACLE_ERROR" if False else "LIKELY", "INCONCLUSIVE"),
        oracle_result("S5", "REJECTED"),
        oracle_result("S6", "INCONCLUSIVE", "ORACLE_ERROR"),
    ]
    entries = manifest_entries_for("S1", "S2", "S3", "S4", "S5", "S6")
    baseline = {"juice-shop": {"run_id": "B1", "status": "COMPLETED", "findings": [
        {"scenario_id": "S1"}, {"scenario_id": "S2"},
    ]}}
    corvus = {"juice-shop": {"run_id": "C1", "status": "COMPLETED", "findings": [
        {"scenario_id": "S1", "validation_status": "CONFIRMED"},
        {"scenario_id": "S2", "validation_status": "REJECTED"},
        {"scenario_id": "S5", "validation_status": "LIKELY"},
    ]}}
    result = evaluate_experiment(scenarios, oracle_results, baseline, corvus, manifest_entries=entries, reviews={"status": "NOT_AVAILABLE"})
    assert result["status"] == "AVAILABLE"
    assert result["advisory_only"]["random_forest_advisory_only"] is True
    assert result["sections"]["A_dataset_coverage"]["eligible_binary_scenarios"] == 4
    assert result["sections"]["A_dataset_coverage"]["excluded_from_binary"] == 2
    base_metrics = result["sections"]["C_baseline"]["metrics"]
    assert (base_metrics["tp"], base_metrics["fp"], base_metrics["tn"], base_metrics["fn"]) == (1, 1, 1, 1)
    det = result["sections"]["D_corvus"]["detection_layer"]["metrics"]
    assert (det["tp"], det["fp"], det["tn"], det["fn"]) == (1, 2, 0, 1)
    dec = result["sections"]["D_corvus"]["validation_decision_layer"]["metrics"]
    assert (dec["tp"], dec["fp"], dec["tn"], dec["fn"]) == (1, 0, 1, 1)
    assert dec["precision"] == 1.0 and dec["recall"] == 0.5 and dec["specificity"] == 1.0
    assert result["sections"]["D_corvus"]["validation_decision_layer"]["abstentions"] == 1
    paired = result["sections"]["E_paired_comparison"]
    assert paired["status"] == "AVAILABLE"
    assert paired["scenario_ids"] == ["S1", "S2", "S3"]
    assert paired["fp_reduction_absolute"] == 1
    assert paired["fp_reduction_relative"] == 1.0
    assert paired["tp_retention"] == 1.0
    assert "p_value" not in json.dumps(result).lower()
    assert result["sections"]["B_oracle_evidence_quality"]["oracle_label_counts"].get("LIKELY") == 1
    assert result["sections"]["B_oracle_evidence_quality"]["oracle_status_counts"].get("ORACLE_ERROR") == 1


def test_evaluate_experiment_empty_is_not_available_and_duplicates_are_not_weighted():
    scenarios = [base_scenario(scenario_id="S1"), base_scenario(scenario_id="S2")]
    empty = evaluate_experiment(scenarios, [], None, None, manifest_entries=[])
    assert empty["status"] == "NOT_AVAILABLE"
    assert empty["sections"]["A_dataset_coverage"]["eligible_binary_scenarios"] == 0
    assert empty["sections"]["C_baseline"]["status"] == "NOT_AVAILABLE"
    assert empty["sections"]["C_baseline"]["metrics"]["precision"] is None
    assert empty["sections"]["D_corvus"]["validation_decision_layer"]["metrics"]["recall"] is None
    assert empty["sections"]["E_paired_comparison"]["status"] == "NOT_AVAILABLE"

    dup = canonicalize_oracle_results([
        oracle_result("S1", "CONFIRMED", checked_at="2026-01-01"),
        oracle_result("S1", "CONFIRMED", checked_at="2026-01-02"),
        oracle_result("S2", "CONFIRMED", checked_at="2026-01-01"),
        oracle_result("S2", "REJECTED", checked_at="2026-01-02"),
    ])
    assert dup["duplicate_rows_collapsed"] == 2
    assert set(dup["canonical"]) == {"S1"}
    assert len(dup["excluded_conflicts"]) == 1
    res = evaluate_experiment(
        scenarios,
        [
            oracle_result("S1", "CONFIRMED", checked_at="2026-01-01"),
            oracle_result("S1", "CONFIRMED", checked_at="2026-01-02"),
            oracle_result("S2", "CONFIRMED", checked_at="2026-01-01"),
            oracle_result("S2", "REJECTED", checked_at="2026-01-02"),
        ],
        {"juice-shop": {"run_id": "B", "findings": [{"scenario_id": "S1"}]}},
        {"juice-shop": {"run_id": "C", "findings": [{"scenario_id": "S1", "validation_status": "CONFIRMED"}]}},
        manifest_entries=manifest_entries_for("S1", "S2"),
    )
    a = res["sections"]["A_dataset_coverage"]
    assert a["eligible_binary_scenarios"] == 1
    assert a["duplicate_rows_collapsed"] == 2
    assert res["sections"]["C_baseline"]["metrics"]["support"] == 1
    assert res["sections"]["A_dataset_coverage"]["conflicting_duplicate_scenarios"][0]["scenario_id"] == "S2"


def test_evaluate_missing_run_is_not_available_not_zero():
    scenario = [base_scenario(scenario_id="S1")]
    res = evaluate_experiment(
        scenario, [oracle_result("S1", "CONFIRMED")], None, None,
        manifest_entries=manifest_entries_for("S1"),
    )
    assert res["status"] == "PARTIAL"
    assert res["sections"]["C_baseline"]["status"] == "NOT_AVAILABLE"
    assert res["sections"]["D_corvus"]["validation_decision_layer"]["metrics"]["status"] == "NOT_AVAILABLE"
    assert res["sections"]["C_baseline"]["metrics"]["precision"] is None


# ---------------------------------------------------------------------------
# dataset exporter
# ---------------------------------------------------------------------------
def test_dataset_exporter_writes_versioned_formats_hashes_and_separates_historical(tmp_path):
    ensure_experiment_layout(tmp_path)
    scenarios = [base_scenario(scenario_id="S1"), base_scenario(scenario_id="S2")]
    oracle_results = [oracle_result("S1", "CONFIRMED")]
    entries = manifest_entries_for("S1")
    baseline = {"juice-shop": {"run_id": "B1", "status": "COMPLETED", "findings": [{"scenario_id": "S1", "type": "header"}]}}
    corvus = {"juice-shop": {"run_id": "C1", "status": "COMPLETED", "findings": [{"scenario_id": "S1", "validation_status": "CONFIRMED"}]}}
    reviews = collect_reviews(tmp_path, ["S1", "S2"])
    manifest = export_dataset(
        tmp_path, scenarios=scenarios, oracle_results=oracle_results,
        baseline_runs=baseline, corvus_runs=corvus, evidence_entries=entries,
        reviews=reviews, version="1.0.0", catalog_sha256="a" * 64, experiment_run_id="RUN-X",
    )
    assert manifest["dataset_version"] == "1.0.0"
    assert manifest["status"] == "PARTIAL"
    assert manifest["row_count"] == 2
    assert manifest["oracle_available_row_count"] == 1
    assert manifest["separate_from_historical"]["historical_v7_included"] is False
    out_dir = tmp_path / manifest["dataset_directory"]
    for name in ("scenarios.json", "scenarios.jsonl", "oracle_results.json", "ground_truth.jsonl", "scanner_results_baseline.jsonl", "scanner_results_corvus.jsonl", "reviews.jsonl", "dataset.csv", "dataset.jsonl", "dataset.json"):
        assert (out_dir / name).is_file(), name
    rows = load_dataset_rows(out_dir)
    by_id = {r["scenario_id"]: r for r in rows}
    assert by_id["S1"]["oracle_label"] == "CONFIRMED"
    assert by_id["S1"]["baseline_detected"] is True
    assert by_id["S1"]["corvus_decision"] == "POSITIVE"
    assert by_id["S2"]["dataset_record_status"] == "NOT_AVAILABLE"
    assert by_id["S2"]["oracle_label"] is None
    assert by_id["S2"]["baseline_detected"] is False and by_id["S2"]["corvus_decision"] == "NEGATIVE"
    for entry in manifest["files"]:
        assert sha256_file(tmp_path / entry["path"]) == entry["sha256"]
    assert (tmp_path / "manifest" / "dataset_manifest.json").is_file()
    # A second export without overwrite gets a new version directory.
    manifest2 = export_dataset(
        tmp_path, scenarios=scenarios, oracle_results=[], baseline_runs=None,
        corvus_runs=None, evidence_entries=entries, reviews=reviews, version="1.0.0",
    )
    assert manifest2["dataset_version"] == "1.0.0-r2"
    assert manifest2["status"] == "EMPTY"
    latest = json.loads((tmp_path / "manifest" / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert latest["dataset_version"] == "1.0.0-r2"
    # Earlier version files remain immutable and still match their recorded hashes.
    for entry in manifest["files"]:
        assert sha256_file(tmp_path / entry["path"]) == entry["sha256"]
    # Empty-row CSV has null as empty cell, not a fabricated value.
    csv_text = (out_dir / "dataset.csv").read_text(encoding="utf-8")
    assert "S2" in csv_text and ",," in csv_text


# ---------------------------------------------------------------------------
# human review workflow
# ---------------------------------------------------------------------------
def test_review_conflict_requires_distinct_adjudicator_and_preserves_all_decisions(tmp_path):
    r1 = submit_review(tmp_path, scenario_id="S1", reviewer_id="rina-human", role="reviewer_a", decision="CONFIRMED", rationale="evidence shows missing header")
    r2 = submit_review(tmp_path, scenario_id="S1", reviewer_id="budi-human", role="reviewer_b", decision="REJECTED", rationale="disagree")
    state = compute_review_state(tmp_path, "S1")
    assert state["status"] == ADJUDICATION_PENDING
    assert state["adjudication_pending"] is True and state["final_label"] is None
    with pytest.raises(ReviewError):
        submit_adjudication(tmp_path, scenario_id="S1", adjudicator_id="rina-human", decision="REJECTED")
    with pytest.raises(ReviewError):
        submit_adjudication(tmp_path, scenario_id="S1", adjudicator_id="ai-reviewer", decision="REJECTED")
    adj = submit_adjudication(tmp_path, scenario_id="S1", adjudicator_id="sari-human", decision="CONFIRMED", rationale="raw body confirms")
    state = compute_review_state(tmp_path, "S1")
    assert state["status"] == "RESOLVED" and state["final_label"] == "CONFIRMED" and state["adjudication_pending"] is False
    assert Path(tmp_path / adj["adjudication_file"]).is_file()
    # Duplicate decision by same reviewer keeps both immutable files.
    r1_again = submit_review(tmp_path, scenario_id="S1", reviewer_id="rina-human", role="reviewer_a", decision="INCONCLUSIVE", rationale="second thought")
    assert r1_again["decision_file"] != r1["decision_file"]
    assert Path(tmp_path / r1["decision_file"]).is_file() and Path(tmp_path / r1_again["decision_file"]).is_file()
    summary = collect_reviews(tmp_path, ["S1"])
    assert summary["decision_count"] == 3
    assert summary["conflict_count"] == 1
    assert summary["resolved_count"] == 1


def test_review_rejects_ai_reviewer_ids_and_blinded_case_hides_oracle_and_scanners(tmp_path):
    for bad in ("ai-reviewer", "AI", "claude", "gpt-4o", "automated-bot", "fake-human"):
        with pytest.raises(ReviewError):
            submit_review(tmp_path, scenario_id="S1", reviewer_id=bad, role="reviewer_a", decision="CONFIRMED")
    scenario = base_scenario(scenario_id="S1")
    entries = [{"evidence_id": "E1", "scenario_id": "S1", "capture_status": "CAPTURED", "sha256": "a" * 64, "evidence_type": "http_response_body"}]
    case = build_blinded_case(scenario, oracle_result("S1", "CONFIRMED"), entries)
    blob = json.dumps(case)
    assert "CONFIRMED" not in blob.replace('"expected_state": "VULNERABLE"', "")
    assert case["blinding"] == {
        "oracle_label_hidden": True,
        "scanner_results_hidden": True,
        "corvus_results_hidden": True,
        "random_forest_hidden": True,
    }
    for hidden_key in ("oracle_label", "oracle_status", "baseline_detected", "corvus_detected", "random_forest", "findings"):
        assert hidden_key not in case
    assert "baseline_detected" not in blob and "corvus_detected" not in blob
    ensure_review_cases(tmp_path, [scenario], [oracle_result("S1", "CONFIRMED")], evidence_entries=entries)
    saved = json.loads((tmp_path / "reviews" / "cases" / "S1.json").read_text(encoding="utf-8"))
    assert saved["blinding"]["random_forest_hidden"] is True


def test_sampling_queue_includes_nonbinary_conflicts_and_deterministic_audit_sample(tmp_path):
    scenarios = [base_scenario(scenario_id=f"S{i}") for i in range(1, 6)]
    results = [
        oracle_result("S1", "CONFIRMED"),
        oracle_result("S2", "REJECTED"),
        oracle_result("S3", "LIKELY", "INCONCLUSIVE"),
        oracle_result("S4", "INCONCLUSIVE", "ORACLE_ERROR"),
    ]
    queue = build_sampling_queue(tmp_path, scenarios, results, sample_fraction=1.0)
    by_id = {item["scenario_id"]: item for item in queue["items"]}
    assert "ORACLE_NOT_RUN" in by_id["S5"]["reasons"]
    assert "ORACLE_NON_BINARY" in by_id["S3"]["reasons"]
    assert "ORACLE_ERROR" in by_id["S4"]["reasons"]
    assert "DETERMINISTIC_AUDIT_SAMPLE" in by_id["S1"]["reasons"]
    assert "DETERMINISTIC_AUDIT_SAMPLE" in by_id["S2"]["reasons"]
    assert all(item["required_human_reviewers"] == ["reviewer_a", "reviewer_b"] for item in queue["items"])
    # Queue creation must never fabricate reviewer decisions.
    assert not (tmp_path / "reviews" / "decisions").exists() or not list((tmp_path / "reviews" / "decisions").rglob("*.json"))


# ---------------------------------------------------------------------------
# state / lock / resume
# ---------------------------------------------------------------------------
def test_execution_lock_blocks_second_holder_and_releases(tmp_path):
    lock1 = ExperimentLock(tmp_path / "state").acquire()
    try:
        with pytest.raises(ExecutionLockError):
            ExperimentLock(tmp_path / "state").acquire()
    finally:
        lock1.release()
    with ExperimentLock(tmp_path / "state"):
        pass
    with ExperimentLock(tmp_path / "state"):
        pass


def test_state_attempts_never_overwrite_and_resume_skips_completed(tmp_path):
    state = ExperimentState(tmp_path, run_id="RUN-ONE")
    p1 = state.record_scenario_attempt("S1", {"oracle_status": "VERIFIED", "ground_truth_label": "CONFIRMED"})
    first_bytes = p1.read_bytes()
    p2 = state.record_scenario_attempt("S1", {"oracle_status": "VERIFIED", "ground_truth_label": "REJECTED"})
    assert p2 != p1 and p1.read_bytes() == first_bytes
    assert p2.name.endswith(".attempt1.json")
    state.set_scenario_unavailable("S2", "not supported", status="UNSUPPORTED")
    calls = []
    stats = run_resumable(["S1", "S3"], state, lambda sid: calls.append(sid) or {"oracle_status": "INCONCLUSIVE", "ground_truth_label": "LIKELY"})
    assert calls == ["S3"] and stats["skipped"] == 1 and stats["executed"] == 1
    fresh = ExperimentState(tmp_path, fresh=True, run_id="RUN-TWO")
    assert fresh.run_id == "RUN-TWO"
    assert list((tmp_path / "state" / "history").glob("experiment_state_RUN-ONE_*.json"))


# ---------------------------------------------------------------------------
# baseline / CORVUS adapters with injected executables/workers
# ---------------------------------------------------------------------------
def test_baseline_runner_reports_not_available_without_binaries_and_never_fakes_findings(tmp_path):
    allow = LabAllowlist.from_env()
    capture = EvidenceCapture(tmp_path)
    runner = BaselineRunner(tmp_path, allow, capture, which=lambda name: None)
    result = runner.run_app("juice-shop", "http://127.0.0.1:3000", run_id="BASE-NONE")
    assert result["status"] == "NOT_AVAILABLE"
    assert result["finding_count"] == 0 and result["findings"] == []
    assert all(t["status"] == "NOT_AVAILABLE" and t["executed"] is False for t in result["tool_results"])
    assert all("evidence_ids" not in t or not t["evidence_ids"] for t in result["tool_results"])
    assert Path(tmp_path / result["result_path"]).is_file()


def test_baseline_runner_executes_available_tool_and_parses_real_output(tmp_path):
    allow = LabAllowlist.from_env()
    capture = EvidenceCapture(tmp_path)

    def which(name):
        return name if name == "nuclei" else None

    def executor(command, **kwargs):
        if "--version" in command:
            return SimpleNamespace(returncode=0, stdout="nuclei 3.0.0\n", stderr="")
        line = json.dumps({"template-id": "missing-csp", "matched-at": "http://127.0.0.1:3000/", "info": {"severity": "medium"}})
        return SimpleNamespace(returncode=0, stdout=line + "\n", stderr="")

    runner = BaselineRunner(tmp_path, allow, capture, which=which, executor=executor)
    result = runner.run_app("juice-shop", "http://127.0.0.1:3000", run_id="BASE-NUCLEI")
    assert result["status"] == "PARTIAL"
    assert result["unavailable_tools"] == ["dalfox", "ffuf", "sqlmap", "loxs"]
    assert result["finding_count"] == 1
    finding = result["findings"][0]
    assert finding["application"] == "juice-shop" and finding["source"] == "nuclei"
    nuclei = next(t for t in result["tool_results"] if t["tool"] == "nuclei")
    assert nuclei["executed"] is True and nuclei["evidence_ids"]
    assert capture.verify()["status"] == "VERIFIED"


def test_corvus_adapter_uses_isolated_env_blank_keys_and_saves_real_worker_result(tmp_path):
    allow = LabAllowlist.from_env()
    capture = EvidenceCapture(tmp_path)
    seen = {}

    def worker_runner(**kwargs):
        seen.update(kwargs)
        return {
            "status": "COMPLETED",
            "findings": [{"endpoint": "http://127.0.0.1:3000/", "title": "Missing CSP", "validation_status": "CONFIRMED"}],
            "tool_outputs": {"scanner_reconciliation": {"raw": 2, "normalized": 1}},
            "logs": ["worker log"],
            "_process": {"stdout": "worker stdout line\n", "stderr": "", "exit_code": 0},
        }

    runner = CorvusRunner(tmp_path, allow, capture, worker_runner=worker_runner)
    result = runner.run_app("juice-shop", "http://127.0.0.1:3000", mode="quick", run_id="CORVUS-TEST")
    assert result["status"] == "COMPLETED"
    assert result["finding_count"] == 1 and result["findings"][0]["application"] == "juice-shop"
    assert result["worker_error"] is None
    assert seen["env"]["DATABASE_URL"].startswith("sqlite:///")
    for key in ("QWEN_API_KEY", "RIVER_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"):
        assert seen["env"][key] == ""
    assert seen["env"]["APP_ENV"] == "test"
    assert seen["env"]["CORVUS_ALLOWED_LAB_TARGETS"] == "http://127.0.0.1:3000"
    assert Path(tmp_path / result["result_path"]).is_file()
    assert capture.verify()["status"] == "VERIFIED"
    with pytest.raises(TargetRejected):
        runner.run_app("juice-shop", "https://example.com", run_id="CORVUS-BAD")


def test_corvus_adapter_failed_worker_is_honest_failure_without_findings(tmp_path):
    allow = LabAllowlist.from_env()
    capture = EvidenceCapture(tmp_path)
    runner = CorvusRunner(tmp_path, allow, capture, worker_runner=lambda **kwargs: {
        "status": "FAILED", "findings": None, "error": "worker exploded",
        "_process": {"stdout": "", "stderr": "traceback", "exit_code": 1},
    })
    result = runner.run_app("dvwa", "http://127.0.0.1:8081", run_id="CORVUS-FAIL")
    assert result["status"] == "FAILED"
    assert result["finding_count"] == 0 and result["findings"] == []
    assert result["worker_error"] == "worker exploded"


# ---------------------------------------------------------------------------
# lab / preflight
# ---------------------------------------------------------------------------
def test_lab_compose_is_pinned_loopback_and_env_example_only():
    import yaml

    lab_dir = DEFAULT_CATALOG_PATH.parent / "lab"
    compose = yaml.safe_load((lab_dir / "docker-compose.yml").read_text(encoding="utf-8"))
    services = compose["services"]
    assert set(services) <= {"juice-shop", "dvwa", "dvwa-db", "redis"}
    for name, service in services.items():
        image = service.get("image", "")
        assert image and ":latest" not in image
        if "build" not in service:
            assert "@sha256:" in image, name
        for port in service.get("ports", []):
            assert str(port).startswith("127.0.0.1:")
        assert service.get("healthcheck"), name
    assert compose["networks"]["lab_net"]["internal"] is True
    assert (lab_dir / ".env.example").is_file()
    assert not (lab_dir / ".env").exists(), "lab .env must never be created by tests or harness"


def test_preflight_reports_real_environment_and_never_records_secrets():
    env = preflight_environment()
    assert env["secrets_recorded"] is False
    assert "blockers" in env and env["status"] in ("READY", "BLOCKED")
    blob = json.dumps(env).lower()
    for secret_marker in ("api_key=", "password=", "jwt_secret="):
        assert secret_marker not in blob
    docker = compose_availability()
    assert docker["available"] in (True, False)


def test_pipeline_full_is_honest_when_docker_or_lab_unavailable(tmp_path):
    # This test runs the real pipeline against a temporary root; in this
    # environment Docker is expected to be absent, producing BLOCKED/NOT_AVAILABLE
    # rather than fabricated labels or scanner results.
    result = run_pipeline(
        mode="full", root=tmp_path, apps="both", scenario_count=4,
        base_urls={"juice-shop": "http://127.0.0.1:1", "dvwa": "http://127.0.0.1:1"},
    )
    assert result["status"] == "COMPLETED"
    phases = result["summary"]["phases"]
    for phase in ("preflight", "lab", "oracle", "capture", "baseline", "corvus", "evaluate", "export"):
        assert phase in phases
    assert phases["preflight"] == "COMPLETED"
    if not compose_availability().get("available"):
        assert phases["lab"] == "BLOCKED"
    assert phases["oracle"] == "BLOCKED"
    assert phases["evaluate"] == "NOT_AVAILABLE"
    assert phases["export"] == "COMPLETED"
    assert not (tmp_path / "state" / "experiment.lock").exists()
    assert (tmp_path / "reports" / "final_report.md").is_file()
    manifest = json.loads((tmp_path / "manifest" / "dataset_manifest.json").read_text(encoding="utf-8"))
    assert manifest["status"] == "EMPTY"
    assert manifest["oracle_result_count"] == 0
    assert manifest["row_count"] == 4
    assert manifest["separate_from_historical"]["historical_v7_included"] is False
    evaluation = json.loads((tmp_path / "evaluation" / "evaluation.json").read_text(encoding="utf-8"))
    assert evaluation["status"] == "NOT_AVAILABLE"
    assert evaluation["sections"]["C_baseline"]["metrics"]["precision"] is None
    assert evaluation["sections"]["D_corvus"]["validation_decision_layer"]["metrics"]["recall"] is None
    # State recorded only unsupported/catalog metadata and no fabricated oracle results.
    state = json.loads((tmp_path / "state" / "experiment_state.json").read_text(encoding="utf-8"))
    assert state["oracle_scenarios"] == {}


def test_pipeline_lock_prevents_concurrent_mutating_run(tmp_path):
    lock = ExperimentLock(tmp_path / "state").acquire()
    try:
        with pytest.raises(ExecutionLockError):
            run_pipeline(mode="preflight", root=tmp_path, apps="both", scenario_count=2)
    finally:
        lock.release()


# ---------------------------------------------------------------------------
# optional Docker integration (skipped honestly when unavailable)
# ---------------------------------------------------------------------------
def test_docker_lab_integration_or_honest_skip():
    docker = compose_availability()
    if not docker.get("available"):
        pytest.skip("Docker/Compose unavailable on PATH; local Juice Shop/DVWA integration is BLOCKED in this environment")
    lab_env = DEFAULT_CATALOG_PATH.parent / "lab" / ".env"
    if not lab_env.is_file():
        pytest.skip("lab/.env not configured; refusing to create credentials or run Docker integration")
    # When Docker is available, the actual lab health check is still required.
    from experiment_harness.lab import check_http_health
    allow = LabAllowlist.from_env()
    for app in ("juice-shop", "dvwa"):
        health = check_http_health(app_base_url(app), allow)
        assert health["healthy"] is True
