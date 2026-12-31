"""Phase 4 (evidence redaction), Phase 7 (scanner reconciliation) and parser tests.

Offline only: no network, no scanner execution, no writes to historical data.
"""
import json

from backend.core.finding_validation import (
    CONFIRMED,
    REJECTED,
    validate_finding,
)
from backend.core.scanner_reconciliation import (
    ADAPTER_VERSIONS,
    adapter_key_for,
    reconcile_findings,
)
from backend.utils.normalizer import Normalizer
from backend.utils.parser import Parser
from backend.utils.redaction import (
    REDACTED,
    contains_unredacted_secret,
    redact_evidence_fields,
    redact_text,
    redact_value,
)


# ---------------------------------------------------------------------------
# Phase 4: evidence redaction
# ---------------------------------------------------------------------------
def test_redact_text_hides_credentials_but_keeps_structure():
    raw = (
        "GET /api/profile HTTP/1.1\r\n"
        "Host: example.test\r\n"
        "Authorization: Bearer eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiI0MiJ9.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c\r\n"
        "Cookie: session=abc123\r\n"
        "X-API-Key: sk-live-1234567890abcdef\r\n"
        "\r\n"
        "{\"password\":\"hunter2\",\"token\":\"tok_abcdef123456\",\"set_cookie\":\"PHPSESSID=secret; HttpOnly; Secure\"}"
    )
    out = redact_text(raw)
    assert "eyJhbGciOiJIUzI1NiJ9" not in out
    assert "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c" not in out
    assert "abc123" not in out
    assert "sk-live-1234567890abcdef" not in out
    assert "hunter2" not in out
    assert "tok_abcdef123456" not in out
    assert "PHPSESSID=" in out
    assert "HttpOnly" in out and "Secure" in out
    assert REDACTED in out
    assert "Authorization:" in out
    assert "GET /api/profile HTTP/1.1" in out


def test_redact_value_keeps_set_cookie_flags_and_redacts_nested_headers():
    payload = {
        "headers": {
            "Authorization": "Bearer abcdef1234567890",
            "Set-Cookie": "sid=zzz999; Path=/; HttpOnly; SameSite=Lax",
            "Server": "nginx",
        },
        "raw_request": "GET /?token=supersecretvalue HTTP/1.1",
        "nested": [{"x-api-key": "keyvalue12345678"}],
    }
    out = redact_value(payload)
    assert out["headers"]["Authorization"] == REDACTED
    assert "zzz999" not in str(out["headers"]["Set-Cookie"])
    assert "HttpOnly" in str(out["headers"]["Set-Cookie"])
    assert "SameSite=Lax" in str(out["headers"]["Set-Cookie"])
    assert out["headers"]["Server"] == "nginx"
    assert "supersecretvalue" not in out["raw_request"]
    assert out["nested"][0]["x-api-key"] == REDACTED
    assert contains_unredacted_secret(out) is False


def test_redact_evidence_fields_in_place_only_touches_evidence_keys():
    container = {
        "id": "COR-1",
        "raw_response": "HTTP/1.1 200 OK\r\nSet-Cookie: a=b; Secure\r\n\r\nbody",
        "set_cookie": "a=b; Secure",
        "validation_status": "INCONCLUSIVE",
    }
    redact_evidence_fields(container)
    assert "a=b" not in container["raw_response"]
    assert "a=" in container["raw_response"] and REDACTED in container["raw_response"]
    assert container["set_cookie"] == f"a={REDACTED}; Secure"
    assert container["validation_status"] == "INCONCLUSIVE"


def test_validation_result_is_redacted_but_verdict_unchanged():
    finding = {
        "type": "missing_security_headers",
        "name": "Missing Security Headers",
        "endpoint": "https://example.test",
        "severity": "Informational",
        "response_headers": {
            "Server": "Apache/2.4",
            "Set-Cookie": "sid=supersecret; Path=/; HttpOnly",
        },
        "raw_response": (
            "HTTP/1.1 200 OK\r\n"
            "Server: Apache/2.4\r\n"
            "Set-Cookie: sid=supersecret; Path=/; HttpOnly\r\n"
            "X-API-Key: sk-1234567890abcdef\r\n"
        ),
    }
    result = validate_finding(finding)
    assert result["validation_status"] == CONFIRMED
    assert "Strict-Transport-Security" in result["observed_evidence"]["headers_missing"]
    assert "supersecret" not in json.dumps(result, default=str)
    assert "sk-1234567890abcdef" not in json.dumps(result, default=str)
    # Input finding is never mutated by the validation engine/redactor.
    assert finding["raw_response"].count("supersecret") == 1


def test_validation_rejection_works_with_redacted_cookie_value():
    finding = {
        "type": "cookie_security",
        "name": "Insecure Cookie Attributes",
        "endpoint": "https://example.test",
        "description": "Cookie 'PHPSESSID' is missing: Secure, HttpOnly",
        "set_cookie": "PHPSESSID=topsecretvalue; Path=/; Secure; HttpOnly; SameSite=Lax",
    }
    result = validate_finding(finding)
    assert result["validation_status"] == REJECTED
    assert "topsecretvalue" not in json.dumps(result, default=str)
    assert "PHPSESSID" in result["observed_evidence"].get("cookie_name", "")


# ---------------------------------------------------------------------------
# Phase 7: parser adapter metadata
# ---------------------------------------------------------------------------
def test_ffuf_parser_records_adapter_version_and_raw_reference():
    payload = {
        "results": [
            {"url": "https://example.test/cgi-bin", "status": 403, "length": 239, "position": 1},
            {"url": "https://example.test/admin", "status": 301, "length": 0, "position": 2},
        ]
    }
    parsed = Parser.parse_ffuf_json(json.dumps(payload))
    assert len(parsed) == 2
    for idx, item in enumerate(parsed):
        assert item["adapter_version"] == ADAPTER_VERSIONS["ffuf"]
        assert item["parsing_status"] == "PARSED"
        assert item["raw_scanner_reference"]["tool"] == "ffuf"
        assert item["raw_scanner_reference"]["result_index"] == idx
        assert item["raw_scanner_reference"]["url"] == payload["results"][idx]["url"]
        assert item["status_code"] in (403, 301)
    # 403/301 severity stays neutral, never "HIGH".
    assert parsed[0]["severity"] == "MEDIUM" and parsed[1]["severity"] == "LOW"


def test_loxs_parser_records_adapter_version_identifier_and_reference():
    parsed = Parser.parse_loxs(
        "[VULN] SQL Injection https://example.test/item?id=1 (param=id; payload=\"'\")",
        base_url="https://example.test",
    )
    # Identifier extraction is adapter-specific behaviour; adapter metadata must
    # always be present regardless of how many findings the line yields.
    assert parsed, "Loxs line should be parsed"
    for item in parsed:
        assert item["source"] == "loxs"
        assert item["adapter_version"] == ADAPTER_VERSIONS["loxs"]
        assert item["parsing_status"] == "PARSED"
        assert item["raw_scanner_reference"]["tool"] == "loxs"
        assert "line_index" in item["raw_scanner_reference"]


# ---------------------------------------------------------------------------
# Phase 7: raw -> normalized reconciliation
# ---------------------------------------------------------------------------
def _v7_style_raw_findings():
    return [
        # FFuf: two hash-colliding path pairs (trailing slash + case).
        {"id": "RAW-FFUF-1", "type": "directory_discovery", "name": "Exposed Directory or File",
         "source": "ffuf", "endpoint": "https://example.test/cgi-bin", "status_code": 403,
         "severity": "MEDIUM", "raw": {"url": "https://example.test/cgi-bin", "status": 403},
         "adapter_version": "ffuf-json-adapter/1.1", "parsing_status": "PARSED"},
        {"id": "RAW-FFUF-2", "type": "directory_discovery", "name": "Exposed Directory or File",
         "source": "ffuf", "endpoint": "https://example.test/cgi-bin/", "status_code": 403,
         "severity": "MEDIUM", "raw": {"url": "https://example.test/cgi-bin/", "status": 403},
         "adapter_version": "ffuf-json-adapter/1.1", "parsing_status": "PARSED"},
        {"id": "RAW-FFUF-3", "type": "directory_discovery", "name": "Exposed Directory or File",
         "source": "ffuf", "endpoint": "https://example.test/phpmyadmin", "status_code": 301,
         "severity": "LOW", "adapter_version": "ffuf-json-adapter/1.1", "parsing_status": "PARSED"},
        {"id": "RAW-FFUF-4", "type": "directory_discovery", "name": "Exposed Directory or File",
         "source": "ffuf", "endpoint": "https://example.test/phpMyAdmin", "status_code": 301,
         "severity": "LOW", "adapter_version": "ffuf-json-adapter/1.1", "parsing_status": "PARSED"},
        # Heuristic / VulnCore report the same missing security headers finding.
        {"id": "RAW-HEUR-1", "type": "missing_security_headers", "name": "Missing Security Headers",
         "source": "heuristic-core", "endpoint": "https://example.test", "severity": "INFO"},
        {"id": "RAW-VC-1", "type": "missing_security_headers", "name": "Missing Security Headers",
         "source": "VulnCore-Module-A05:2021", "endpoint": "https://example.test", "severity": "INFO"},
        # A loxs SQLi with no raw request/response evidence remains unvalidated later.
        {"id": "RAW-LOXS-1", "type": "sql_injection", "name": "SQL Injection",
         "source": "loxs", "endpoint": "https://example.test/login", "parameter": "email",
         "payload": "'", "severity": "HIGH", "description": "[VULN] SQL Injection",
         "adapter_version": "loxs-text-adapter/1.1", "parsing_status": "PARSED"},
    ]


def test_reconciliation_tracks_every_raw_record_and_explicit_exclusion_reason():
    raw = _v7_style_raw_findings()
    normalized = Normalizer.deduplicate(raw)
    out, report = reconcile_findings(raw, normalized, target="https://example.test")

    assert report["raw_records_total"] == 7
    assert report["normalized_findings_total"] == len(out) == 4
    assert report["forwarded_canonical"] == 4
    assert report["merged_as_duplicate"] == 3
    assert report["dropped"] == 0
    assert report["reconciliation_ok"] is True
    assert report["forwarded_canonical"] + report["merged_as_duplicate"] + report["dropped"] == 7

    # Every raw record has a reconciliation status and explicit exclusion reason
    # whenever it did not become a canonical finding.
    by_index = {r["raw_record_index"]: r for r in report["records"]}
    assert len(by_index) == 7
    for rec in report["records"]:
        assert rec["normalization_status"] in (
            "FORWARDED_CANONICAL", "MERGED_AS_DUPLICATE", "DROPPED",
        )
        assert rec["adapter_version"]
        assert rec["parsing_status"]
        if rec["normalization_status"] == "FORWARDED_CANONICAL":
            assert rec["exclusion_reason"] is None
            assert rec["normalized_finding_id"]
        else:
            assert rec["exclusion_reason"]
    assert by_index[1]["normalization_status"] == "MERGED_AS_DUPLICATE"
    assert by_index[1]["exclusion_reason"] == "WITHIN_SCAN_DUPLICATE_MERGED"
    assert by_index[3]["normalization_status"] == "MERGED_AS_DUPLICATE"
    assert by_index[5]["normalization_status"] == "MERGED_AS_DUPLICATE"

    # Adapter stats are split per scanner.
    assert report["adapters"]["ffuf"]["raw_records"] == 4
    assert report["adapters"]["ffuf"]["forwarded_canonical"] == 2
    assert report["adapters"]["ffuf"]["merged_as_duplicate"] == 2
    assert report["adapters"]["vulncore"]["raw_records"] == 1
    assert report["adapters"]["vulncore"]["merged_as_duplicate"] == 1
    assert report["adapters"]["heuristic-core"]["raw_records"] == 1
    assert report["adapters"]["heuristic-core"]["forwarded_canonical"] == 1


def test_reconciliation_annotates_canonical_findings_with_merge_provenance():
    raw = _v7_style_raw_findings()
    normalized = Normalizer.deduplicate(raw)
    out, _report = reconcile_findings(raw, normalized, target="https://example.test")

    by_endpoint = {f["endpoint"]: f for f in out}
    cgi = by_endpoint["https://example.test/cgi-bin"]
    assert cgi["reconciliation_status"] == "CANONICAL_WITH_MERGED_DUPLICATES"
    assert cgi["normalization_status"] == "FORWARDED_CANONICAL"
    assert cgi["source_tool"] == "ffuf"
    assert cgi["adapter_version"] == "ffuf-json-adapter/1.1"
    assert cgi["raw_scanner_reference"]["record_count"] == 2
    assert cgi["raw_scanner_reference"]["duplicate_record_indices"] == [1]
    assert cgi["merged_raw_record_indices"] == [1]
    assert cgi["is_duplicate"] is True

    loxs = by_endpoint["https://example.test/login"]
    assert loxs["reconciliation_status"] == "FORWARDED_CANONICAL"
    assert loxs["source_tool"] == "loxs"
    assert loxs["raw_scanner_reference"]["record_count"] == 1


def test_reconciliation_does_not_turn_caido_placeholder_into_telemetry():
    raw = [{
        "id": "RAW-1", "type": "directory_discovery", "source": "ffuf",
        "endpoint": "https://example.test/admin", "status_code": 403,
        "severity": "MEDIUM",
    }]
    normalized = Normalizer.deduplicate(raw)
    out, report = reconcile_findings(raw, normalized, target="https://example.test")
    assert out[0]["evidence_provenance"] == "PLACEHOLDER_DEFAULT"
    assert out[0]["caido_evidence_is_placeholder"] is True
    assert report["records"][0]["evidence_provenance"] == "PLACEHOLDER_DEFAULT"


def test_cross_scan_match_is_candidate_not_confirmed_duplicate():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    from backend.db.database import Base
    from backend.db import models

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        for sid in ("scan-a", "scan-b"):
            db.add(models.Scan(id=sid, target="https://example.test", mode="quick", user_id=None))
        db.commit()

        def finding():
            return {
                "type": "directory_discovery", "name": "Exposed Directory or File",
                "source": "ffuf", "endpoint": "https://example.test/admin",
                "severity": "LOW", "status_code": 301,
            }

        first = Normalizer.deduplicate([finding()], db=db, scan_id="scan-a")
        assert first[0]["is_duplicate"] is False
        assert first[0]["duplicate_candidate"] is False
        assert first[0]["deduplication_status"] == "UNIQUE"

        second = Normalizer.deduplicate([finding()], db=db, scan_id="scan-b")
        assert second[0]["is_duplicate"] is False, "seen-before is not a within-scan duplicate"
        assert second[0]["duplicate_candidate"] is True
        assert second[0]["deduplication_status"] == "CROSS_SCAN_CANDIDATE"
        assert second[0]["canonical_finding_id"] is None
        assert second[0]["original_scan_id"] == "scan-a"
        assert second[0]["duplicate_group_id"] is None
    finally:
        db.close()
        engine.dispose()


def test_adapter_key_detection_covers_v7_sources():
    assert adapter_key_for({"source": "VulnCore-Module-A05:2021"}) == "vulncore"
    assert adapter_key_for({"source": "heuristic-core"}) == "heuristic-core"
    assert adapter_key_for({"source": "ffuf"}) == "ffuf"
    assert adapter_key_for({"source": "loxs"}) == "loxs"
    assert adapter_key_for({"source": "x",
                            "type": "sensitive_data_exposure_external_js"}) == "jssecret"
    assert adapter_key_for({}) == "heuristic-core"
