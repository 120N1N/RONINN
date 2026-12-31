"""Unit tests for the evidence-based finding validation engine.

These tests are fully offline: they only use in-memory sample findings and
read-only access to the archived verification CSV. No scanner or network
request is executed.
"""
from copy import deepcopy
from pathlib import Path

import pytest

from backend.core.finding_validation import (
    CONFIRMED,
    INCONCLUSIVE,
    LIKELY,
    REJECTED,
    VALIDATION_STATUSES,
    correlate_findings,
    summarize_validation,
    validate_finding,
    validate_findings,
)
from backend.core.finding_triage import MANUAL_COLUMNS, file_sha256, triage_csv
from backend.utils.normalizer import Normalizer

REPO = Path(__file__).resolve().parents[1]
CSV_PATH = REPO / "docs" / "verifikasi_manual_temuan_live_v7_2026-12-26.csv"
CSV_SHA256 = "590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D"


# 1. FFuf 403 / 301 / 200
def test_ffuf_403_is_inconclusive_not_exposure():
    finding = {
        "type": "directory_discovery", "name": "Exposed Directory or File",
        "source": "ffuf", "endpoint": "https://example.test/.env",
        "severity": "Informational", "status_code": 403, "length": 239,
        "evidence": "HTTP 403; length 239; url https://example.test/.env",
    }
    result = validate_finding(finding)
    assert result["validation_status"] == INCONCLUSIVE
    assert result["validation_category"] == "directory_discovery"
    assert result["validation_status"] != CONFIRMED
    assert "soft_404_baseline" in result["missing_evidence"]


def test_ffuf_301_is_inconclusive_normal_redirect():
    finding = {
        "type": "directory_discovery", "name": "Exposed Directory or File",
        "source": "ffuf", "endpoint": "https://example.test/css",
        "severity": "Informational", "status_code": 301, "length": 274,
        "redirect": "https://example.test/css/",
        "evidence": "HTTP 301; length 274; redirect https://example.test/css/",
    }
    result = validate_finding(finding)
    assert result["validation_status"] == INCONCLUSIVE
    assert "redirect_trailing_slash" in result["validation_rules"]
    assert result["validation_status"] != CONFIRMED


def test_ffuf_200_needs_body_and_baseline_difference():
    base = {
        "type": "directory_discovery", "name": "Exposed Directory or File",
        "source": "ffuf", "endpoint": "https://example.test/.env",
        "severity": "Informational", "status_code": 200, "length": 1234,
        "evidence": "HTTP 200; length 1234",
    }
    # 200 without body or baseline cannot be distinguished from a soft-404.
    no_body = validate_finding(base)
    assert no_body["validation_status"] == INCONCLUSIVE

    # 200 with a raw body containing an exposure signature is strong evidence,
    # but without baseline it remains LIKELY rather than CONFIRMED.
    with_body = validate_finding({
        **base, "raw_response": "APP_ENV=production\nAPP_KEY=base64:abcd\nDB_PASSWORD=hunter2",
        "response_headers": {"content-type": "text/plain"},
    })
    assert with_body["validation_status"] == LIKELY
    assert "raw_response_body_present" in with_body["observed_evidence"]
    assert with_body["observed_evidence"]["raw_response_body_present"] is True

    # With a different baseline (not soft-404) it remains LIKELY/CONFIRMED.
    with_baseline = validate_finding({
        **base, "raw_response": "APP_ENV=production\nAPP_KEY=base64:abcd\nDB_PASSWORD=hunter2",
        "baseline": {"status": 200, "length": 4000, "body_hash": "deadbeef"},
        "response_headers": {"content-type": "text/plain"},
    })
    assert with_baseline["validation_status"] in (CONFIRMED, LIKELY)


# 2. Soft-404 baseline
def test_soft_404_baseline_match_is_rejected():
    finding = {
        "type": "directory_discovery", "name": "Exposed Directory or File",
        "source": "ffuf", "endpoint": "https://example.test/random-page",
        "severity": "Low", "status_code": 200, "length": 4000,
        "raw_response": "<html>Custom not found page</html>",
        "baseline": {"status": 200, "length": 4000,
                     "body_hash": "7a1c8b0f2b4f5a0f7b1f4f6f3f1d2c3b"},
    }
    # Same status/length as the soft-404 baseline => rejected as soft-404.
    import hashlib
    finding["baseline"]["body_hash"] = hashlib.sha256(finding["raw_response"].encode()).hexdigest()
    result = validate_finding(finding)
    assert result["validation_status"] == REJECTED
    assert "soft_404_baseline_match" in result["validation_rules"]

    # Different body from baseline is not rejected by soft-404 rule.
    finding2 = deepcopy(finding)
    finding2["raw_response"] = "DB_PASSWORD=real\nAPP_KEY=xyz\n"
    finding2["length"] = len(finding2["raw_response"])
    result2 = validate_finding(finding2)
    assert result2["validation_status"] != REJECTED
    assert result2["validation_status"] == LIKELY


# 3. SQLi without evidence => INCONCLUSIVE
def test_sqli_without_evidence_is_inconclusive():
    finding = {
        "type": "sql_injection", "name": "Sql Injection", "source": "loxs",
        "endpoint": "https://example.test", "severity": "High",
        "evidence": "[VULN] SQL Injection https://example.test (param=email; payload=\"'\")",
        "raw": "[VULN] SQL Injection https://example.test (param=email; payload=\"'\")",
    }
    result = validate_finding(finding)
    assert result["validation_status"] == INCONCLUSIVE
    assert result["validation_status"] != REJECTED
    assert "differential_proof" in result["missing_evidence"]
    assert result["severity"] == "High"


def test_sqli_with_sqlmap_confirmation_is_confirmed():
    finding = {
        "type": "sql_injection", "name": "Sql Injection", "source": "sqlmap",
        "endpoint": "https://example.test/item?id=1", "severity": "High",
        "parameter": "id", "payload": "1'",
        "raw": "Parameter: id (GET)\n    Type: boolean-based blind\n[CRITICAL] parameter 'id' is vulnerable",
    }
    result = validate_finding(finding)
    assert result["validation_status"] == CONFIRMED
    assert result["validation_category"] == "sql_injection"


# 4. Security headers need raw headers
def test_security_headers_need_raw_headers():
    missing_headers = "Missing headers: Strict-Transport-Security, Content-Security-Policy, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy"
    finding = {
        "type": "missing_security_headers", "name": "Missing Security Headers",
        "endpoint": "https://example.test", "severity": "Informational",
        "evidence": missing_headers, "description": missing_headers,
    }
    assert validate_finding(finding)["validation_status"] == INCONCLUSIVE

    raw_only_server = validate_finding({
        **finding, "response_headers": {"Server": "Apache/2.4"},
    })
    assert raw_only_server["validation_status"] == CONFIRMED
    assert "Strict-Transport-Security" in raw_only_server["observed_evidence"]["headers_missing"]

    all_present = {h: "present" for h in (
        "Strict-Transport-Security", "Content-Security-Policy", "X-Frame-Options",
        "X-Content-Type-Options", "Referrer-Policy", "Permissions-Policy",
    )}
    rejected = validate_finding({**finding, "response_headers": all_present})
    assert rejected["validation_status"] == REJECTED
    assert "claimed_headers_present" in rejected["validation_rules"]

    clickjacking = {
        "type": "clickjacking", "name": "Clickjacking Vulnerability",
        "endpoint": "https://example.test", "description": "The page does not use X-Frame-Options or CSP frame-ancestors to prevent framing.",
    }
    assert validate_finding(clickjacking)["validation_status"] == INCONCLUSIVE
    assert validate_finding({**clickjacking, "response_headers": {"X-Frame-Options": "DENY"}})["validation_status"] == REJECTED
    assert validate_finding({**clickjacking, "response_headers": {"Server": "nginx"}})["validation_status"] == CONFIRMED


# 5. Cookies need raw Set-Cookie
def test_cookies_need_raw_set_cookie_header():
    finding = {
        "type": "cookie_security", "name": "Insecure Cookie Attributes",
        "endpoint": "https://example.test", "severity": "Low",
        "description": "Cookie 'PHPSESSID' is missing: Secure, HttpOnly",
        "evidence": "Cookie 'PHPSESSID' is missing: Secure, HttpOnly",
    }
    assert validate_finding(finding)["validation_status"] == INCONCLUSIVE

    # Cookie value contains the word "secure", but the Secure attribute is absent.
    confirmed = validate_finding({**finding, "set_cookie": "PHPSESSID=secure_value; Path=/; HttpOnly"})
    assert confirmed["validation_status"] == CONFIRMED
    assert confirmed["observed_evidence"]["cookie_name"] == "PHPSESSID"

    rejected = validate_finding({**finding, "set_cookie": "PHPSESSID=abc; Path=/; Secure; HttpOnly; SameSite=Lax"})
    assert rejected["validation_status"] == REJECTED

    httponly = {
        "type": "cookie_missing_httponly", "name": "Session Cookie Missing 'HttpOnly' Flag",
        "description": "Cookie sesi 'PHPSESSID' tidak memiliki flag 'HttpOnly'.",
    }
    assert validate_finding(httponly)["validation_status"] == INCONCLUSIVE
    assert validate_finding({**httponly, "set_cookie": "PHPSESSID=abc; Secure"})["validation_status"] == CONFIRMED
    assert validate_finding({**httponly, "set_cookie": "PHPSESSID=abc; Secure; HttpOnly"})["validation_status"] == REJECTED


# 6. Reflected XSS needs context
def test_reflected_xss_needs_context_not_just_payload():
    finding = {
        "type": "reflected_xss_potential", "name": "Reflected Input Parameter (Potential XSS)",
        "endpoint": "https://example.test/search?q=1", "severity": "Medium",
        "parameter": "q", "payload": "<script>alert(1)</script>",
        "description": "Nilai parameter 'q' direfleksikan ke respons HTML.",
    }
    assert validate_finding(finding)["validation_status"] == INCONCLUSIVE

    escaped = validate_finding({**finding, "raw_response": "<html>&lt;script&gt;alert(1)&lt;/script&gt;</html>"})
    assert escaped["validation_status"] == REJECTED
    assert "payload_escaped_in_body" in escaped["validation_rules"]

    unescaped = validate_finding({**finding, "raw_response": "<html><body><script>alert(1)</script></body></html>"})
    assert unescaped["validation_status"] == LIKELY
    assert unescaped["validation_status"] != CONFIRMED  # DOM execution not yet proven

    dom_confirmed = validate_finding({**finding, "dom_validation": {"state": "unescaped", "score": 1.0}})
    assert dom_confirmed["validation_status"] == CONFIRMED

    canary = validate_finding({**finding, "payload": "crvcanary6033f7",
                               "raw_response": "<html>family=Titillium crvcanary6033f7</html>"})
    assert canary["validation_status"] == INCONCLUSIVE


# 7. IDOR needs unauthorized-access proof
def test_idor_needs_unauthorized_access_proof():
    finding = {
        "type": "predictable_resource_id", "name": "Predictable Sequential Resource Identifier",
        "endpoint": "https://example.test/read/333", "severity": "Low",
        "description": "Endpoint menggunakan pola identifier sequential integer '/read/333'.",
    }
    result = validate_finding(finding)
    assert result["validation_status"] == INCONCLUSIVE
    assert "unauthorized_access_proof" in result["missing_evidence"]

    confirmed = validate_finding({
        **finding,
        "access_control_test": {
            "unauthorized_access": True, "other_user_resource": True, "data_exposed": True,
        },
    })
    assert confirmed["validation_status"] == CONFIRMED

    denied = validate_finding({**finding, "access_control_test": {"access_denied": True}})
    assert denied["validation_status"] == REJECTED


# 8. Dedup + correlation
def test_dedup_and_related_finding_correlation():
    dupes = [
        {"type": "xss", "source": "Nuclei", "endpoint": "http://example.test/q?x=1", "parameter": "x", "severity": "HIGH"},
        {"type": "xss", "source": "Dalfox", "endpoint": "http://example.test/q?x=1", "parameter": "x", "severity": "HIGH"},
    ]
    merged = Normalizer.deduplicate(dupes)
    assert len(merged) == 1
    assert sorted(merged[0]["tools_detected"]) == ["dalfox", "nuclei"]

    related = [
        {"id": "COR-A", "type": "missing_security_headers", "name": "Missing Security Headers", "endpoint": "https://example.test", "description": "Missing headers: X-Frame-Options"},
        {"id": "COR-B", "type": "missing_hsts_header", "name": "Missing Strict-Transport-Security (HSTS)", "endpoint": "https://example.test", "description": "Header Strict-Transport-Security tidak ditemukan."},
        {"id": "COR-C", "type": "clickjacking", "name": "Clickjacking Vulnerability", "endpoint": "https://example.test", "description": "The page does not use X-Frame-Options."},
        {"id": "COR-D", "type": "missing_security_headers", "name": "Missing Security Headers", "endpoint": "https://other.test", "description": "Missing headers: X-Frame-Options"},
    ]
    correlated = correlate_findings(related)
    by_id = {f["id"]: f for f in correlated}
    assert by_id["COR-A"]["correlation_key"] == by_id["COR-B"]["correlation_key"] == by_id["COR-C"]["correlation_key"]
    assert by_id["COR-A"]["correlation_group"] == by_id["COR-B"]["correlation_group"]
    assert set(by_id["COR-A"]["related_finding_ids"]) == {"COR-B", "COR-C"}
    assert by_id["COR-D"]["correlation_key"] != by_id["COR-A"]["correlation_key"]
    # Correlation never deletes findings.
    assert len(correlated) == 4


# 9. No fabricated evidence
def test_no_fabricated_evidence_added_or_input_mutated():
    finding = {
        "type": "missing_hsts_header", "name": "Missing Strict-Transport-Security (HSTS)",
        "endpoint": "https://example.test", "severity": "Medium",
        "description": "Header Strict-Transport-Security tidak ditemukan.",
    }
    before = deepcopy(finding)
    result = validate_finding(finding)
    assert finding == before  # input not mutated
    for fabricated_key in ("raw_request", "raw_response", "response_headers", "set_cookie",
                           "baseline", "soft_404_baseline", "dom_validation"):
        assert fabricated_key not in result
    assert result["observed_evidence"]["raw_request_present"] is False
    assert result["observed_evidence"]["raw_response_body_present"] is False
    assert result["observed_evidence"]["raw_response_headers_present"] is False
    assert result["observed_evidence"]["set_cookie_present"] is False
    assert "raw_response_headers" in result["missing_evidence"]
    # Only validation/meta keys may be added.
    added = set(result) - set(finding)
    assert added <= {
        "validation_status", "validation_confidence", "validation_confidence_pct",
        "validation_category", "validation_reason", "validation_rules", "missing_evidence",
        "observed_evidence", "validation_source", "validation_is_evidence_based",
        "severity_label", "scope_warning", "rf_advisory",
    }


# 10. Incompatible RF is advisory, not HTTP ground truth
def test_rf_is_not_http_ground_truth():
    finding = {
        "type": "directory_discovery", "name": "Exposed Directory or File",
        "endpoint": "https://example.test/.env", "source": "ffuf",
        "status_code": 403, "length": 239, "severity": "Informational",
        "rf_validation": {"predicted_class": "Valid Finding", "confidence_pct": 99.9, "p_rf": 0.99},
        "confidence_score": 99.9, "ai_brain_valid": True,
        "ai_brain_verdict": "True Positive",
    }
    result = validate_finding(finding)
    assert result["validation_status"] == INCONCLUSIVE
    assert result["rf_advisory"]["advisory_only"] is True
    assert result["rf_advisory"]["used_for_validation"] is False
    assert result["rf_advisory"]["ground_truth_for_http"] is False
    assert "DiverseVul" in result["rf_advisory"]["domain_note"]
    # Historical AI-BRAIN fields are preserved as-is, not used to promote.
    assert result["ai_brain_valid"] is True
    assert result["ai_brain_verdict"] == "True Positive"


# 11. Validation status != severity
def test_validation_status_is_independent_of_severity():
    high_sqli = validate_finding({
        "type": "sql_injection", "name": "Sql Injection", "source": "loxs",
        "endpoint": "https://example.test", "severity": "High",
        "evidence": "[VULN] SQL Injection", "raw": "[VULN] SQL Injection",
    })
    assert high_sqli["validation_status"] == INCONCLUSIVE
    assert high_sqli["severity"] == "High"
    assert high_sqli["severity_label"] == "HIGH"

    low_ffuf = validate_finding({
        "type": "directory_discovery", "name": "Exposed Directory or File",
        "source": "ffuf", "endpoint": "https://example.test/.env", "severity": "Low",
        "status_code": 200, "length": 30,
        "raw_response": "APP_ENV=prod\nDB_PASSWORD=x\nSECRET_KEY=y",
        "baseline": {"status": 200, "length": 4000, "body_hash": "different"},
    })
    assert low_ffuf["validation_status"] in (CONFIRMED, LIKELY)
    assert low_ffuf["severity"] == "Low"
    assert low_ffuf["severity_label"] == "LOW"
    assert high_sqli["validation_status"] in VALIDATION_STATUSES


# 12. Manual labels preserved / CSV untouched
def test_manual_labels_untouched_and_triage_read_only(tmp_path):
    assert file_sha256(str(CSV_PATH)) == CSV_SHA256
    result = triage_csv(str(CSV_PATH), out_dir=str(tmp_path), target="https://suarapipa.com")
    assert file_sha256(str(CSV_PATH)) == CSV_SHA256
    assert result["source_rows"] == 44
    assert len(result["rows"]) == 44
    for row in result["rows"]:
        for col in MANUAL_COLUMNS:
            assert col in row and row[col] == ""
        assert row["validation_status"] in VALIDATION_STATUSES
    assert (tmp_path / "finding-validation-triage-2026-12-30.csv").is_file()
    assert (tmp_path / "finding-validation-triage-report.md").is_file()
    # Scope warnings for out-of-target VulnCore findings.
    by_id = {r["finding_id"]: r for r in result["rows"]}
    assert by_id["COR-84FC60"]["scope_warning"]
    assert by_id["COR-6B1448"]["scope_warning"]


# 13. Missing evidence never becomes REJECTED on live v7 archive
def test_archived_live_v7_is_inconclusive_without_raw_evidence(tmp_path):
    result = triage_csv(str(CSV_PATH), out_dir=str(tmp_path), target="https://suarapipa.com")
    counts = result["summary"]["counts"]
    assert counts["INCONCLUSIVE"] == 44
    assert counts["CONFIRMED"] == 0
    assert counts["LIKELY"] == 0
    assert counts["REJECTED"] == 0
    assert result["summary"]["total"] == 44
    for row in result["rows"]:
        assert row["missing_evidence"]
        assert row["validation_reason"]


# 14. Evidence that refutes a claim is the only path to REJECTED
def test_rejected_only_when_evidence_contradicts_claim():
    # Header is actually present -> REJECTED, not merely missing evidence.
    rejected_cookie = validate_finding({
        "type": "cookie_missing_secure", "name": "Sensitive Cookie Missing 'Secure' Flag",
        "description": "Cookie 'PHPSESSID' tidak dilengkapi flag 'Secure'.",
        "set_cookie": "PHPSESSID=abc; Secure; HttpOnly",
    })
    assert rejected_cookie["validation_status"] == REJECTED

    # Missing Set-Cookie is not refuting evidence -> INCONCLUSIVE.
    inconclusive_cookie = validate_finding({
        "type": "cookie_missing_secure", "name": "Sensitive Cookie Missing 'Secure' Flag",
        "description": "Cookie 'PHPSESSID' tidak dilengkapi flag 'Secure'.",
    })
    assert inconclusive_cookie["validation_status"] == INCONCLUSIVE

    summary = summarize_validation(validate_findings([rejected_cookie, inconclusive_cookie]))
    assert summary["counts"][REJECTED] == 1
    assert summary["counts"][INCONCLUSIVE] == 1
