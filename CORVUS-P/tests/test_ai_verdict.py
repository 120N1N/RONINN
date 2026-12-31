"""Uji semantik verdict AI-BRAIN (backend/core/ai_verdict.py).

Konteks: LLM diminta menulis MANUAL_REVIEW_REQUIRED ketika confidence < 0,70.
Sebelum perbaikan, semua is_valid=false dihitung False Positive sehingga
temuan "belum dapat diputuskan" ikut terbuang. Uji ini memastikan pemisahan
True Positive, False Positive, Manual Review, dan Unvalidated.
"""
from backend.core.ai_verdict import (
    classify_llm_verdict,
    count_verdicts,
    is_manual_review_finding,
    is_tp_finding,
)


def test_llm_verdict_manual_review_not_false_positive():
    val = {
        "is_valid": False,
        "confidence_score": 0.20,
        "reasoning": "MANUAL_REVIEW_REQUIRED - confidence 0.20 is below the 0.70 threshold, so this hit cannot be promoted or dismissed.",
    }
    verdict, manual = classify_llm_verdict(val, is_tp=False, threshold=0.70)
    assert (verdict, manual) == ("Manual Review", True)
    finding = {"ai_brain_validation": val, "ai_brain_valid": False, "confidence_score": 6.5}
    assert is_tp_finding(finding) is False
    assert is_manual_review_finding(finding) is True


def test_llm_verdict_explicit_false_positive_with_trailing_manual_phrase():
    # Kasus nyata v4: verdict FALSE POSITIVE di awal, kalimat penutup menyebut
    # "MANUAL_REVIEW_REQUIRED tidak diperlukan" sehingga tidak boleh dianggap Manual Review.
    val = {
        "is_valid": False,
        "confidence_score": 0.82,
        "reasoning": (
            "Target: http://lab:8888/robots.txt. Temuan mengklaim information_disclosure hanya karena "
            "file dapat diakses. Akses publik adalah by_design (RFC 9309). Confidence 0.82 >= 0.70 sehingga "
            "MANUAL_REVIEW_REQUIRED tidak diperlukan."
        ),
    }
    verdict, manual = classify_llm_verdict(val, is_tp=False, threshold=0.70)
    assert (verdict, manual) == ("False Positive", False)


def test_llm_verdict_structured_field_takes_priority():
    val = {
        "verdict": "False Positive",
        "confidence_score": 0.40,
        "reasoning": "MANUAL_REVIEW_REQUIRED tidak berlaku karena bukti soft-404 lengkap.",
    }
    verdict, manual = classify_llm_verdict(val, is_tp=False, threshold=0.70)
    assert (verdict, manual) == ("False Positive", False)

    val_manual = {"verdict": "Manual Review", "confidence_score": 0.90, "reasoning": "perlu tinjauan manusia."}
    verdict, manual = classify_llm_verdict(val_manual, is_tp=False, threshold=0.70)
    assert (verdict, manual) == ("Manual Review", True)


def test_llm_verdict_low_confidence_without_markers_is_manual_review():
    val = {"is_valid": False, "confidence_score": 0.55, "reasoning": "Bukti belum memadai untuk diputuskan."}
    verdict, manual = classify_llm_verdict(val, is_tp=False, threshold=0.70)
    assert (verdict, manual) == ("Manual Review", True)


def test_llm_verdict_high_confidence_without_markers_is_false_positive():
    val = {"is_valid": False, "confidence_score": 0.76, "reasoning": "Endpoint mengembalikan halaman generik soft-404."}
    verdict, manual = classify_llm_verdict(val, is_tp=False, threshold=0.70)
    assert (verdict, manual) == ("False Positive", False)


def test_count_verdicts_separates_tp_fp_manual_and_unvalidated():
    findings = [
        {"ai_brain_validation": {"is_valid": True, "confidence_score": 0.91, "reasoning": "TRUE POSITIVE"}, "ai_brain_valid": True},
        {"ai_brain_validation": {"is_valid": False, "confidence_score": 0.82, "reasoning": "HASIL: FALSE POSITIVE (tidak valid)"}, "ai_brain_valid": False},
        {"ai_brain_validation": {"is_valid": False, "confidence_score": 0.20, "reasoning": "MANUAL_REVIEW_REQUIRED - confidence 0.20"}, "ai_brain_valid": False},
        {"ai_brain_status": "LLM unavailable, fallback to heuristic rule.", "confidence_score": 10.0},
        {"confidence_score": 5.0},
    ]
    counts = count_verdicts(findings, threshold=70.0)
    # "validated" only counts final decisions (TP+FP); manual review is not validated.
    assert counts == {"total": 5, "validated": 2, "reviewed": 3, "tp": 1, "fp": 1, "manual": 1, "unvalidated": 2}


def test_rf_and_composite_confidence_never_promote_to_true_positive():
    finding = {
        "confidence_score": 99.9,
        "p_rf": 99.0,
        "rf_validation": {
            "predicted_class": "Valid Finding",
            "confidence_pct": 99.9,
            "p_rf": 0.99,
            "advisory_status": "ADVISORY_ONLY",
        },
    }
    assert is_tp_finding(finding) is False
    counts = count_verdicts([finding], threshold=70.0)
    assert counts["tp"] == 0 and counts["fp"] == 0 and counts["unvalidated"] == 1


def test_manual_review_flag_and_refusal_verdict_respected():
    refusal = {
        "ai_brain_valid": True,
        "ai_brain_confidence": 0.75,
        "ai_brain_verdict": "True Positive",
        "ai_brain_manual_review": False,
        "ai_brain_status": "Refusal Detected",
    }
    assert is_tp_finding(refusal) is True
    assert is_manual_review_finding(refusal) is False

    flagged = {
        "ai_brain_valid": False,
        "ai_brain_validation": {"is_valid": False, "confidence_score": 0.80, "reasoning": "perlu verifikasi ulang."},
        "ai_brain_verdict": "Manual Review",
        "ai_brain_manual_review": True,
    }
    assert is_manual_review_finding(flagged) is True
    counts = count_verdicts([refusal, flagged], threshold=70.0)
    assert counts["tp"] == 1 and counts["manual"] == 1 and counts["fp"] == 0 and counts["unvalidated"] == 0
