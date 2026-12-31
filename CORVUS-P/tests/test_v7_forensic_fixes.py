"""Regression tests for the v7 forensic anomaly fixes.

Covers corrected validation-state terminology (Manual Review is not
"validated"), explicit Caido/evidence provenance, separated deduplication
semantics, and out-of-scope downgrade.
"""
from backend.core.ai_verdict import classify_validation_state, count_validation_states
from backend.core.finding_validation import validate_finding
from backend.utils.normalizer import Normalizer


def test_manual_review_is_not_counted_as_validated():
    manual = {
        "ai_brain_validation": {"is_valid": False, "confidence_score": 0.48,
                                "reasoning": "MANUAL_REVIEW_REQUIRED - confidence 0.48"},
        "ai_brain_valid": False,
        "ai_brain_verdict": "Manual Review",
        "ai_brain_manual_review": True,
    }
    error = {
        "ai_brain_status": "Heuristic fallback: Expecting ',' delimiter: line 6 column 597",
        "ai_brain_valid": None,
    }
    unvalidated = {"id": "COR-X"}
    confirmed = {
        "ai_brain_validation": {"is_valid": True, "confidence_score": 0.91,
                                "reasoning": "TRUE POSITIVE"},
        "ai_brain_valid": True,
        "ai_brain_verdict": "True Positive",
        "ai_brain_manual_review": False,
    }
    rejected = {
        "ai_brain_validation": {"is_valid": False, "confidence_score": 0.82,
                                "reasoning": "FALSE POSITIVE - soft 404"},
        "ai_brain_valid": False,
        "ai_brain_verdict": "False Positive",
        "ai_brain_manual_review": False,
    }
    findings = [manual, error, unvalidated, confirmed, rejected]
    assert classify_validation_state(manual) == "manual_review_required"
    assert classify_validation_state(error) == "validation_error"
    assert classify_validation_state(unvalidated) == "unvalidated"

    states = count_validation_states(findings)
    assert states["validated_confirmed"] == 1
    assert states["validated_rejected"] == 1
    assert states["manual_review_required"] == 1
    assert states["unvalidated"] == 1
    assert states["validation_error"] == 1
    assert states["validated_total"] == 2
    assert states["total"] == 5


def test_validation_error_status_from_new_orchestrator_marker():
    finding = {"ai_brain_status": "Validation error: Expecting value", "ai_brain_validation_error": True}
    assert classify_validation_state(finding) == "validation_error"


def test_normalizer_marks_placeholder_and_heuristic_provenance(tmp_path, monkeypatch):
    # No caido_profile.json -> placeholder values must be marked, not evidence.
    f = {"type": "directory_discovery", "source": "ffuf", "endpoint": "http://example.test/.env",
         "severity": "Informational", "status_code": 403, "length": 239}
    out = Normalizer.deduplicate([dict(f)], scan_id="scan-no-profile")
    assert out[0]["evidence_provenance"] == "PLACEHOLDER_DEFAULT"
    assert out[0]["evidence_source"] == "placeholder_default"
    assert out[0]["caido_evidence_is_placeholder"] is True
    assert out[0]["is_duplicate"] is False
    assert out[0]["duplicate_candidate"] is False
    assert out[0]["deduplication_status"] == "UNIQUE"

    # Heuristic profile is still not actual telemetry.
    tools_dir = tmp_path / "tools_output" / "scan-heuristic"
    tools_dir.mkdir(parents=True)
    import json
    (tools_dir / "caido_profile.json").write_text(json.dumps({
        "http://example.test/.env": {
            "request_verb": "GET", "param_count": 0, "auth_headers_present": 0,
            "content_type": "other", "response_size_mean": 0.0,
            "response_size_std": 0.0, "status_codes_seen": [], "endpoint_depth": 1,
            "source": "heuristic",
        }
    }), encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    out2 = Normalizer.deduplicate([dict(f)], scan_id="scan-heuristic")
    assert out2[0]["evidence_provenance"] == "HEURISTIC_PROFILE"
    assert out2[0]["evidence_source"] == "caido_profile:heuristic"
    assert out2[0]["caido_evidence_is_placeholder"] is False

    # Actual telemetry is the only provenance presented as captured traffic.
    (tools_dir / "caido_profile.json").write_text(json.dumps({
        "http://example.test/.env": {
            "request_verb": "GET", "param_count": 0, "auth_headers_present": 0,
            "content_type": "text/plain", "response_size_mean": 31.0,
            "response_size_std": 2.0, "status_codes_seen": [403], "endpoint_depth": 1,
            "source": "caido",
        }
    }), encoding="utf-8")
    out3 = Normalizer.deduplicate([dict(f)], scan_id="scan-heuristic")
    assert out3[0]["evidence_provenance"] == "ACTUAL_TELEMETRY"


def test_within_scan_duplicate_gets_group_and_canonical_id():
    findings = [
        {"id": "COR-AAA", "type": "directory_discovery", "source": "ffuf",
         "endpoint": "http://example.test/CGI-BIN/", "severity": "Informational"},
        {"id": "COR-BBB", "type": "directory_discovery", "source": "ffuf",
         "endpoint": "http://example.test/cgi-bin", "severity": "Informational"},
    ]
    out = Normalizer.deduplicate(findings)
    assert len(out) == 1
    canonical = out[0]
    assert canonical["id"] == "COR-AAA"
    assert canonical["is_duplicate"] is True
    assert canonical["duplicate_group_id"].startswith("DUP-")
    assert canonical["canonical_finding_id"] == "COR-AAA"
    assert canonical["deduplication_status"] == "CANONICAL_WITH_DUPLICATES"
    assert canonical["duplicate_group_size"] == 2
    assert canonical["duplicate_source_ids"] == ["COR-BBB"]


def test_out_of_scope_finding_cannot_be_confirmed():
    finding = {
        "id": "COR-OOS", "type": "reflected_xss_potential", "name": "Reflected Input Parameter (Potential XSS)",
        "source": "VulnCore-Module-A03:2021", "severity": "Medium",
        "endpoint": "https://fonts.googleapis.com/css?family=crvcanary",
        "parameter": "family", "payload": "crvcanary",
        "raw_response": "<html>family=crvcanary</html>",
        "dom_validation": {"state": "unescaped", "score": 1.0},
    }
    result = validate_finding(finding, target="https://suarapipa.com")
    assert result["scope_status"] == "OUT_OF_SCOPE"
    assert "scope_warning" in result
    assert result["validation_status"] == "INCONCLUSIVE"
    assert "evidence_within_target_scope" in result["missing_evidence"]
    assert "scope_out_of_target" in result["validation_rules"]
