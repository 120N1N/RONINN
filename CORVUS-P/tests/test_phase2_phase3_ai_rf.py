"""Phase 2 & 3 regression tests: AI-BRAIN structured validation + RF advisory-only.

Covers:
- strict JSON parsing/schema validation with safe error codes (no raw content leak)
- JSON parse failure is an explicit validation_error, never a fabricated verdict
- missing evidence is marked MISSING in the LLM prompt (no invented evidence)
- RF prompt context is labelled ADVISORY_ONLY
- RF advisory payload separates raw_model_prediction / model_confidence /
  advisory_status / evidence_validation_status and never decides validation
"""
from backend.core.ai_brain import AIBrainValidator
from backend.core.ai_verdict import (
    classify_validation_state,
    count_validation_states,
    count_verdicts,
    is_tp_finding,
)
from backend.core.confidence import (
    RF_ADVISORY_STATUS,
    build_rf_advisory,
)
from backend.core.finding_validation import validate_finding


def test_parse_validation_response_accepts_fenced_json():
    content = (
        "Berikut hasilnya:\n```json\n"
        '{"verdict": "FALSE_POSITIVE", "is_valid": false, "confidence_score": 0.82, '
        '"reasoning": "Respons soft-404 generik.", "recommendation": "Tidak ada.", '
        '"adjusted_severity": "low"}\n```'
    )
    parsed = AIBrainValidator.parse_validation_response(content)
    assert parsed["status"] == "ok"
    assert parsed["error_type"] is None
    val = parsed["validation"]
    assert val["verdict"] == "FALSE_POSITIVE"
    assert val["is_valid"] is False
    assert val["confidence_score"] == 0.82
    assert val["adjusted_severity"] == "LOW"
    assert "raw" not in val


def test_parse_validation_response_invalid_json_is_safe_error():
    secret = "pk-fixturetoken1234567890"
    content = '{"is_valid": true, "reasoning": "Authorization: Bearer ' + secret + '", oops'
    parsed = AIBrainValidator.parse_validation_response(content)
    assert parsed["status"] == "invalid_json"
    assert parsed["validation"] is None
    assert parsed["error_type"] == "invalid_json"
    assert any(e.startswith("json_decode_error_line_") for e in parsed["errors"])
    # Raw content / secret must never be echoed in error fields.
    blob = repr(parsed)
    assert secret not in blob
    assert "Authorization" not in blob


def test_parse_validation_response_schema_errors():
    parsed = AIBrainValidator.parse_validation_response(
        '{"is_valid": "maybe", "confidence_score": 1.5, "reasoning": 123, '
        '"adjusted_severity": "catastrophic"}'
    )
    assert parsed["status"] == "schema_error"
    assert parsed["validation"] is None
    assert "is_valid_must_be_boolean" in parsed["errors"]
    assert "confidence_score_out_of_range_0_1" in parsed["errors"]
    assert "reasoning_must_be_string" in parsed["errors"]
    assert "adjusted_severity_not_allowed" in parsed["errors"]

    inconsistent = AIBrainValidator.parse_validation_response(
        '{"verdict": "TRUE_POSITIVE", "is_valid": false, "confidence_score": 0.9, "reasoning": "x"}'
    )
    assert inconsistent["status"] == "schema_error"
    assert "inconsistent_is_valid_true_positive" in inconsistent["errors"]

    bad_verdict = AIBrainValidator.parse_validation_response(
        '{"verdict": "DEFINITELY_MAYBE", "is_valid": true, "confidence_score": 0.9, "reasoning": "x"}'
    )
    assert bad_verdict["status"] == "schema_error"
    assert "verdict_not_allowed" in bad_verdict["errors"]

    empty = AIBrainValidator.parse_validation_response("   ")
    assert empty["status"] == "empty_response"
    assert empty["validation"] is None


def test_parse_validation_response_coerces_boolean_string_and_normalizes_verdict():
    parsed = AIBrainValidator.parse_validation_response(
        '{"verdict": "manual review required", "is_valid": "false", '
        '"confidence_score": "0.55", "reasoning": "bukti kurang"}'
    )
    assert parsed["status"] == "ok"
    assert parsed["validation"]["is_valid"] is False
    assert parsed["validation"]["verdict"] == "MANUAL_REVIEW_REQUIRED"
    assert parsed["validation"]["confidence_score"] == 0.55


def test_parse_failure_is_validation_error_not_manual_or_unvalidated():
    finding = {
        "ai_brain_status": "Validation error: invalid_json",
        "ai_brain_validation_error": True,
        "ai_brain_error_type": "invalid_json",
        "ai_brain_valid": None,
    }
    assert classify_validation_state(finding) == "validation_error"
    # Legacy non-JSON status marker is also a validation_error.
    legacy = {"ai_brain_status": "Validasi selesai (non-JSON).", "ai_brain_valid": None}
    assert classify_validation_state(legacy) == "validation_error"
    # Even if a manual flag leaked alongside an explicit error marker, the error wins.
    leaked = {"ai_brain_status": "Validation error: schema_error", "ai_brain_validation_error": True,
              "ai_brain_manual_review": True}
    assert classify_validation_state(leaked) == "validation_error"

    states = count_validation_states([finding, legacy, leaked])
    assert states["validation_error"] == 3
    assert states["validated_total"] == 0
    counts = count_verdicts([finding], threshold=70.0)
    assert counts["validated"] == 0 and counts["tp"] == 0 and counts["fp"] == 0 and counts["manual"] == 0


def test_prompt_marks_missing_evidence_and_rf_as_advisory_only():
    finding = {"type": "sql_injection", "severity": "High", "endpoint": "http://lab.test/item?id=1",
               "source": "loxs"}
    prompt = AIBrainValidator.build_validation_prompt(finding)
    assert "Detection confirmed by automated scanner signature match." not in prompt
    assert "MISSING" in prompt
    assert "MANUAL_REVIEW_REQUIRED" in prompt
    assert "JSON valid dengan skema" in prompt

    finding_rf = dict(finding)
    finding_rf["rf_validation"] = {"predicted_class": "Valid Finding", "p_rf_pct": 91.0,
                                   "confidence_pct": 88.0}
    prompt_rf = AIBrainValidator.build_validation_prompt(finding_rf)
    assert "ADVISORY_ONLY" in prompt_rf
    assert "bukan bukti validasi HTTP" in prompt_rf


def test_safe_error_summary_redacts_credentials():
    raw = "Client error for Authorization: Bearer abcdef123456 api_key=XYZ123456 pk-fixturetest12345678\nsecond line"
    safe = AIBrainValidator.safe_error_summary(raw)
    assert "\n" not in safe
    for token in ("abcdef123456", "XYZ123456", "pk-fixturetest12345678"):
        assert token not in safe
    assert "[REDACTED]" in safe


def test_build_rf_advisory_separates_fields_and_never_decides_validation():
    payload = build_rf_advisory(
        p_rf=0.30, s_tool=0.20, v_dom=0.50, composite_score=0.31,
        raw_model_prediction=1, model_name="RF DS5", tools_detected=["ffuf"],
    )
    assert payload["advisory_status"] == RF_ADVISORY_STATUS == "ADVISORY_ONLY"
    assert payload["advisory_only"] is True
    assert payload["used_for_validation"] is False
    assert payload["ground_truth_for_http"] is False
    assert payload["raw_model_prediction"] == 1
    assert payload["model_confidence"] == 0.30
    assert payload["advisory_label"] == "RF_ADVISORY_LEAN_VALID"
    # Legacy predicted_class comes from raw argmax, NOT from composite CS >= 0.70.
    assert payload["predicted_class"] == "Valid Finding"
    assert payload["confidence_pct"] == 31.0
    assert payload["evidence_validation_status"] == "NOT_EVALUATED"
    assert "DiverseVul" in payload["domain_note"]

    # Single-tool composite ceiling (0.66) no longer forces "False Positive".
    payload2 = build_rf_advisory(
        p_rf=0.20, s_tool=0.20, v_dom=0.50, composite_score=0.66,
        raw_model_prediction=1, model_name="RF DS5", tools_detected=["ffuf"],
    )
    assert payload2["predicted_class"] == "Valid Finding"
    assert payload2["advisory_label"] == "RF_ADVISORY_LEAN_VALID"

    # Raw model prediction 0 -> advisory lean invalid, still not a validation verdict.
    payload3 = build_rf_advisory(
        p_rf=0.90, s_tool=0.20, v_dom=0.50, composite_score=0.61,
        raw_model_prediction=0, model_name="RF DS5",
    )
    assert payload3["raw_model_prediction"] == 0
    assert payload3["model_confidence"] == 0.10
    assert payload3["advisory_label"] == "RF_ADVISORY_LEAN_INVALID"
    assert payload3["predicted_class"] == "False Positive"


def test_request_validation_retries_once_then_succeeds():
    calls = []
    responses = iter([
        '{"is_valid": "maybe", "confidence_score": 2.0}',
        '{"verdict": "FALSE_POSITIVE", "is_valid": false, "confidence_score": 0.8, "reasoning": "ok"}',
    ])

    def fake_call(messages):
        calls.append([dict(m) for m in messages])
        return {"result": next(responses)}

    retries = []
    result = AIBrainValidator.request_validation(
        fake_call,
        [{"role": "system", "content": "sys"}, {"role": "user", "content": "go"}],
        max_attempts=2,
        on_retry=lambda attempt, err_type, codes: retries.append((attempt, err_type, codes)),
    )
    assert result["status"] == "ok"
    assert result["attempts"] == 2
    assert result["retried"] is True
    assert result["validation"]["verdict"] == "FALSE_POSITIVE"
    assert result["validation"]["is_valid"] is False
    assert len(calls) == 2
    # Corrective retry echoes the prior assistant answer + schema reminder.
    assert len(calls[1]) == 4
    assert calls[1][2]["role"] == "assistant"
    assert calls[1][3]["role"] == "user"
    assert "skema JSON" in calls[1][3]["content"]
    assert "is_valid_must_be_boolean" in calls[1][3]["content"]
    assert len(retries) == 1 and retries[0][0] == 2 and retries[0][1] == "schema_error"


def test_request_validation_is_bounded_when_always_invalid():
    calls = []

    def fake_call(messages):
        calls.append(messages)
        secret = "pk-fixtureleakcheck123456"
        return {"result": '{"verdict": "TRUE_POSITIVE", "is_valid": true, "reasoning": "Bearer ' + secret + '"'}

    result = AIBrainValidator.request_validation(
        fake_call, [{"role": "user", "content": "go"}], max_attempts=2
    )
    assert result["status"] == "invalid"
    assert result["attempts"] == 2
    assert len(calls) == 2, "must not exceed max_attempts"
    assert result["validation"] is None
    assert result["error_type"] == "invalid_json"
    assert result["errors"]
    assert "pk-fixtureleakcheck123456" not in repr(result)


def test_request_validation_refusal_and_unavailable_are_not_retried():
    calls = []

    def refusal_call(messages):
        calls.append(messages)
        return {"result": "I'm sorry, I cannot assist with that request."}

    refused = AIBrainValidator.request_validation(refusal_call, [{"role": "user", "content": "go"}])
    assert refused["status"] == "refusal"
    assert refused["attempts"] == 1
    assert len(calls) == 1

    calls.clear()

    def unavailable_call(messages):
        calls.append(messages)
        return {"result": ""}

    unavailable = AIBrainValidator.request_validation(unavailable_call, [{"role": "user", "content": "go"}])
    assert unavailable["status"] == "unavailable"
    assert unavailable["attempts"] == 1
    assert unavailable["error_type"] == "llm_unavailable"
    assert len(calls) == 1


def test_request_validation_corrective_retry_can_hit_refusal():
    responses = iter([
        "not json at all",
        "I cannot assist with offensive security testing.",
    ])

    def fake_call(messages):
        return {"result": next(responses)}

    result = AIBrainValidator.request_validation(fake_call, [{"role": "user", "content": "go"}])
    assert result["status"] == "refusal"
    assert result["attempts"] == 2


def test_augment_summary_corrects_v7_legacy_counters_without_hiding_history():
    from backend.api.routes import _augment_summary_validation_states

    manual = {
        "ai_brain_status": "Validated",
        "ai_brain_validation": {
            "verdict": "MANUAL_REVIEW_REQUIRED", "is_valid": False,
            "confidence_score": 0.4, "reasoning": "bukti kurang",
        },
        "ai_brain_valid": False,
        "ai_brain_manual_review": True,
        "ai_brain_verdict": "Manual Review",
    }
    err = {
        "ai_brain_status": "Validation error: invalid_json",
        "ai_brain_validation_error": True,
        "ai_brain_error_type": "invalid_json",
        "ai_brain_valid": None,
    }
    findings = [dict(manual) for _ in range(24)] + [{"type": "x"} for _ in range(19)] + [err]
    legacy = {
        "total_findings": 44,
        "validated_count": 24,
        "tp_count": 0,
        "fp_count": 0,
        "manual_review_count": 24,
        "unvalidated_count": 20,
        "executive_summary": "legacy text",
    }
    corrected = _augment_summary_validation_states(legacy, findings)
    assert corrected["summary_corrected"] is True
    assert corrected["summary_schema_version"] == 2
    assert corrected["validated_count"] == 0
    assert corrected["validated_total"] == 0
    assert corrected["tp_count"] == 0 and corrected["fp_count"] == 0
    assert corrected["manual_review_count"] == 24
    assert corrected["manual_review_required"] == 24
    assert corrected["unvalidated"] == 19
    assert corrected["validation_error"] == 1
    assert corrected["validation_error_count"] == 1
    # Legacy unvalidated_count covers unvalidated + validation_error (no verdict).
    assert corrected["unvalidated_count"] == 20
    assert corrected["manual_review_count"] + corrected["unvalidated_count"] == 44
    # Original historical summary is preserved verbatim.
    assert corrected["legacy_summary"]["validated_count"] == 24
    assert corrected["legacy_summary"]["executive_summary"] == "legacy text"
    assert legacy["validated_count"] == 24  # input not mutated


def test_rf_advisory_and_evidence_validation_are_independent():
    finding = {
        "id": "COR-RF", "type": "sql_injection", "name": "SQL Injection",
        "source": "loxs", "severity": "High", "endpoint": "https://target.test/login",
        "parameter": "email", "payload": "'",
        "rf_validation": {
            "advisory_status": "ADVISORY_ONLY",
            "predicted_class": "Valid Finding",
            "raw_model_prediction": 1,
            "model_confidence": 0.99,
            "p_rf": 0.99,
            "confidence_pct": 99.9,
        },
    }
    result = validate_finding(finding, target="https://target.test")
    # No raw request/response proof -> evidence engine stays INCONCLUSIVE even with RF=valid.
    assert result["validation_status"] == "INCONCLUSIVE"
    advisory = result["rf_advisory"]
    assert advisory["advisory_only"] is True
    assert advisory["advisory_status"] == "ADVISORY_ONLY"
    assert advisory["used_for_validation"] is False
    assert advisory["raw_model_prediction"] == 1
    assert advisory["model_confidence"] == 0.99
    assert advisory["evidence_validation_status"] == "INCONCLUSIVE"
    # RF never promotes to LLM/AI True Positive either.
    finding["rf_validation"]["predicted_class"] = "Valid Finding"
    finding["confidence_score"] = 99.0
    assert is_tp_finding(finding) is False
