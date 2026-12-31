"""Klasifikasi verdict AI-BRAIN yang konsisten untuk scan, riwayat, dan PDF.

LLM diminta menulis ``MANUAL_REVIEW_REQUIRED`` ketika confidence < 0,70. Sebelum
modul ini, semua ``is_valid=false`` dihitung sebagai False Positive sehingga
temuan yang sebenarnya "belum dapat diputuskan" ikut terbuang. Helper di sini
memisahkan empat kategori: True Positive, False Positive, Manual Review, dan
Unvalidated (belum divalidasi LLM).

Aturan klasifikasi untuk satu temuan yang sudah divalidasi LLM:
1. ``is_tp`` (jalur hybrid: LLM valid atau RF valid) -> True Positive.
2. Verdict eksplisit terstruktur (``verdict``/``status``) -> dipakai lebih dulu.
3. Pernyataan verdict di awal reasoning (160 karakter pertama) -> dipakai.
   Ini mencegah kalimat penutup seperti "MANUAL_REVIEW_REQUIRED tidak
   diperlukan" pada verdict False Positive terbaca sebagai Manual Review.
4. Tidak ada verdict eksplisit: confidence < threshold -> Manual Review;
   selain itu -> False Positive.
"""
from typing import Any, Dict, Iterable, Tuple

MANUAL_MARKERS = (
    "MANUAL_REVIEW",
    "MANUAL REVIEW",
    "REVIEW_REQUIRED",
    "REVIEW REQUIRED",
    "INCONCLUSIVE",
    "UNCERTAIN",
    "TIDAK DAPAT DIVALIDASI",
    "BELUM DAPAT DIVALIDASI",
    "TIDAK PASTI",
)
FALSE_POSITIVE_MARKERS = (
    "FALSE POSITIVE",
    "FALSE_POSITIVE",
    "BUKAN TEMUAN VALID",
    "TIDAK VALID SEBAGAI TEMUAN",
)
TRUE_POSITIVE_MARKERS = (
    "TRUE POSITIVE",
    "TRUE_POSITIVE",
)
LEADING_CHARS = 160


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _validation_text(val_json: Any) -> str:
    if not isinstance(val_json, dict):
        return ""
    keys = ("verdict", "status", "reasoning", "analysis", "note", "summary")
    return " ".join(str(val_json.get(k) or "") for k in keys).upper()


def _leading_reasoning(val_json: Any) -> str:
    if not isinstance(val_json, dict):
        return ""
    return str(val_json.get("reasoning") or "").strip()[:LEADING_CHARS].upper()


def classify_llm_verdict(
    val_json: Any,
    is_tp: bool = False,
    threshold: float = 0.70,
) -> Tuple[str, bool]:
    """Return ``(verdict, manual_review)`` for one LLM validation object.

    ``threshold`` memakai skala pecahan (0.70) karena ``confidence_score`` dari
    LLM juga pecahan.
    """
    if is_tp:
        return "True Positive", False

    val = val_json if isinstance(val_json, dict) else {}
    confidence = _as_float(val.get("confidence_score"), 0.0)

    # 1) Verdict terstruktur bila LLM menyediakannya.
    verdict_field = str(val.get("verdict") or val.get("status") or "").strip().upper()
    if verdict_field:
        if any(m in verdict_field for m in ("MANUAL", "REVIEW", "INCONCLUSIVE")):
            return "Manual Review", True
        if any(m in verdict_field for m in ("FALSE", "INVALID", "NOT_VALID")):
            return "False Positive", False
        if any(m in verdict_field for m in TRUE_POSITIVE_MARKERS):
            return "True Positive", False

    # 2) Pernyataan verdict di awal reasoning.
    head = _leading_reasoning(val)
    if any(m in head for m in MANUAL_MARKERS):
        return "Manual Review", True
    if any(m in head for m in FALSE_POSITIVE_MARKERS):
        return "False Positive", False

    # 3) Fallback berbasis confidence.
    if confidence < threshold:
        return "Manual Review", True
    return "False Positive", False


def is_tp_finding(finding: Dict[str, Any], threshold: float = 70.0) -> bool:
    """True hanya bila validator/AI-BRAIN eksplisit menyatakan temuan valid.

    Random Forest predictions and the legacy composite ``confidence_score`` are
    ADVISORY_ONLY for HTTP findings: they must never promote a finding to True
    Positive. ``threshold`` is kept for signature compatibility only.
    """
    val = finding.get("ai_brain_validation") or finding.get("ai_validation")
    if isinstance(val, dict) and val.get("is_valid") is True:
        return True
    if finding.get("ai_brain_valid") is True:
        return True
    if str(finding.get("ai_brain_verdict") or "").strip().lower() == "true positive":
        return True
    return False


def is_manual_review_finding(finding: Dict[str, Any], threshold: float = 0.70) -> bool:
    """True bila temuan ditandai perlu tinjauan manual (bukan TP, bukan FP pasti)."""
    if "ai_brain_manual_review" in finding and finding.get("ai_brain_manual_review") is not None:
        return finding.get("ai_brain_manual_review") is True
    verdict = str(finding.get("ai_brain_verdict") or "").strip().lower()
    if verdict:
        return verdict.startswith("manual")

    val = finding.get("ai_brain_validation") or finding.get("ai_validation")
    if isinstance(val, dict) and val:
        classified, manual = classify_llm_verdict(
            val,
            is_tp=bool(finding.get("ai_brain_valid") is True),
            threshold=threshold,
        )
        if classified == "True Positive":
            return False
        return manual

    status = str(finding.get("ai_brain_status") or "").upper()
    return any(marker in status for marker in MANUAL_MARKERS)


def classify_validation_state(finding: Dict[str, Any]) -> str:
    """Classify one finding into the corrected validation-state vocabulary.

    States:
    - ``validated_confirmed``: LLM/validator explicitly marked valid.
    - ``validated_rejected``: LLM/validator explicitly rejected the finding.
    - ``manual_review_required``: LLM/validator asked for manual review.
    - ``validation_error``: validation was attempted but failed (JSON parse,
      LLM unavailable, heuristic fallback) and produced no verdict.
    - ``unvalidated``: no validation attempt/result is recorded.

    Manual Review is NEVER counted as validated. The legacy v7 summary that
    reported ``validated_count=24`` for 24 Manual Review findings was wrong.
    """
    finding = finding if isinstance(finding, dict) else {}
    val = finding.get("ai_brain_validation") or finding.get("ai_validation")
    verdict = str(finding.get("ai_brain_verdict") or "").strip().lower()
    status = str(finding.get("ai_brain_status") or "").strip().lower()

    if isinstance(val, dict) and val:
        if val.get("is_valid") is True or verdict == "true positive":
            return "validated_confirmed"
        if (
            verdict.startswith("manual")
            or finding.get("ai_brain_manual_review") is True
            or is_manual_review_finding(finding, threshold=0.70)
        ):
            return "manual_review_required"
        return "validated_rejected"

    # An explicit error marker (JSON parse/schema failure, LLM unavailable,
    # exception) is never a validation decision, even if a legacy status text
    # happens to contain the word "manual".
    if finding.get("ai_brain_validation_error") is True:
        return "validation_error"
    if finding.get("ai_brain_manual_review") is True or verdict.startswith("manual"):
        return "manual_review_required"
    if any(
        marker in status
        for marker in (
            "validation error",
            "non-json",
            "invalid json",
            "schema error",
            "heuristic fallback",
            "fallback",
            "unavailable",
            "error",
        )
    ):
        return "validation_error"
    return "unvalidated"


def count_validation_states(findings: Iterable[Dict[str, Any]]) -> Dict[str, int]:
    """Count corrected validation states without counting Manual Review as validated."""
    states = {
        "validated_confirmed": 0,
        "validated_rejected": 0,
        "manual_review_required": 0,
        "unvalidated": 0,
        "validation_error": 0,
    }
    for finding in findings or []:
        state = classify_validation_state(finding)
        states[state] = states.get(state, 0) + 1
    states["total"] = sum(v for k, v in states.items() if k != "total")
    # "validated_total" only covers final AI/LLM validation decisions.
    states["validated_total"] = states["validated_confirmed"] + states["validated_rejected"]
    return states


def count_verdicts(findings: Iterable[Dict[str, Any]], threshold: float = 70.0) -> Dict[str, int]:
    """Hitung TP/FP/Manual Review/Unvalidated secara konsisten untuk semua pemakai.

    ``threshold`` is retained for backwards-compatible call sites; RF/composite
    confidence no longer decides True Positive or Manual Review on its own.
    Findings without an explicit LLM verdict (heuristic fallback, non-JSON,
    validation error, or beyond the validation limit) count as Unvalidated,
    never as False Positive.
    """
    tp = fp = manual = unvalidated = 0
    for finding in findings or []:
        val = finding.get("ai_brain_validation") or finding.get("ai_validation")
        if is_tp_finding(finding, threshold=threshold):
            tp += 1
        elif is_manual_review_finding(finding, threshold=threshold / 100.0):
            manual += 1
        elif val or finding.get("ai_brain_valid") is False:
            fp += 1
        else:
            unvalidated += 1
    # ``validated`` only counts final decisions (TP + FP). Manual Review is an
    # open triage queue, not a validated result.
    validated = tp + fp
    return {
        "total": tp + fp + manual + unvalidated,
        "validated": validated,
        "reviewed": tp + fp + manual,
        "tp": tp,
        "fp": fp,
        "manual": manual,
        "unvalidated": unvalidated,
    }
