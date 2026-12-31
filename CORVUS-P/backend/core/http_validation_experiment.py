"""Phase 10: separate human-labeled HTTP validation experiment harness.

This module is deliberately independent from the historical v7 artifacts and
from the DiverseVul source-code benchmark:

- It only evaluates an *explicitly human-labeled* HTTP findings dataset whose
  ground truth columns are documented by human reviewers.
- It never writes to historical datasets, findings, or the v7 worksheet.
- It computes confusion-matrix metrics (TP/TN/FP/FN, precision, recall, F1,
  FPR, accuracy, specificity) for a scanner baseline and for CORVUS's
  evidence-based validation status.
- Random Forest predictions are never accepted as a predictor or ground truth.
- An empty / unlabeled dataset is reported as ``NOT_AVAILABLE`` instead of
  producing invented metrics.
- Controlled synthetic fixtures are only for unit tests; reports generated from
  them must be labelled ``SYNTHETIC_FIXTURE`` and cannot be claimed as field
  results.

CORVUS decision mapping (pre-registered):

    CONFIRMED  -> positive (vulnerability confirmed by evidence)
    REJECTED   -> negative (evidence contradicts the claim)
    LIKELY     -> abstain (manual review; not strong enough for a binary claim)
    INCONCLUSIVE -> abstain (insufficient evidence)

Metrics on the abstention model are reported on the decided subset together
with coverage. A paired subset (rows where CORVUS decided) is also reported so
the scanner baseline is compared on exactly the same findings.
"""
from __future__ import annotations

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

EXPERIMENT_VERSION = "http-validation-experiment/1.0"

REQUIRED_COLUMNS = (
    "finding_id",
    "scan_id",
    "target",
    "source_tool",
    "finding_type",
    "endpoint",
    "human_label",
    "human_label_evidence",
    "reviewer_id",
    "reviewed_at",
    "label_provenance",
    "baseline_scanner_verdict",
    "corvus_validation_status",
    "dataset_origin",
)

HUMAN_LABELS = ("TRUE_POSITIVE", "FALSE_POSITIVE", "UNCERTAIN", "EXCLUDED")
DECIDED_HUMAN_LABELS = ("TRUE_POSITIVE", "FALSE_POSITIVE")
BASELINE_VERDICTS = ("ALERT", "NO_ALERT")
CORVUS_STATUSES = ("CONFIRMED", "LIKELY", "INCONCLUSIVE", "REJECTED")
VALID_ORIGINS = ("HUMAN_LABELED_HTTP_DATASET", "SYNTHETIC_TEST_FIXTURE")

_RF_PREDICTORS = ("rf_prediction", "rf_validation", "rf_advisory")


class ExperimentDataError(ValueError):
    """Raised when a dataset does not satisfy the pre-registered schema."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def _norm(value: Any) -> str:
    return str(value or "").strip()


def validate_rows(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Validate human ground truth and prediction columns.

    Raises ExperimentDataError with row-level messages (no secrets expected in
    these columns, but values are not echoed except for row numbers and the
    missing/invalid field names).
    """
    errors: List[str] = []
    seen_ids = set()
    for idx, row in enumerate(rows, start=2):  # header is line 1
        missing = [c for c in REQUIRED_COLUMNS if c not in row]
        if missing:
            errors.append(f"row {idx}: missing_columns={','.join(missing)}")
            continue
        if any(_norm(row.get(c)) == "" for c in REQUIRED_COLUMNS):
            empties = [c for c in REQUIRED_COLUMNS if _norm(row.get(c)) == ""]
            errors.append(f"row {idx}: empty_fields={','.join(empties)}")
            continue
        fid = _norm(row["finding_id"])
        if fid in seen_ids:
            errors.append(f"row {idx}: duplicate_finding_id")
        seen_ids.add(fid)
        if _norm(row["human_label"]).upper() not in HUMAN_LABELS:
            errors.append(f"row {idx}: invalid_human_label")
        if _norm(row["baseline_scanner_verdict"]).upper() not in BASELINE_VERDICTS:
            errors.append(f"row {idx}: invalid_baseline_scanner_verdict")
        if _norm(row["corvus_validation_status"]).upper() not in CORVUS_STATUSES:
            errors.append(f"row {idx}: invalid_corvus_validation_status")
        if _norm(row["dataset_origin"]) not in VALID_ORIGINS:
            errors.append(f"row {idx}: invalid_dataset_origin")
        provenance = _norm(row["label_provenance"]).upper()
        reviewer = _norm(row["reviewer_id"]).lower()
        if "AI" in provenance or reviewer in ("ai", "llm", "model", "bot"):
            errors.append(f"row {idx}: ground_truth_must_be_human_not_ai")
        if not isinstance(row.get("reviewed_at"), str) or len(_norm(row["reviewed_at"])) < 8:
            errors.append(f"row {idx}: invalid_reviewed_at")
        for forbidden in _RF_PREDICTORS:
            if forbidden in row and _norm(row.get(forbidden)):
                errors.append(f"row {idx}: rf_is_not_a_valid_experiment_predictor")
    if errors:
        raise ExperimentDataError("; ".join(errors[:20]))
    return {
        "rows": len(rows),
        "dataset_origin": sorted({_norm(r["dataset_origin"]) for r in rows}),
        "human_labels": _counts(_norm(r["human_label"]).upper() for r in rows),
    }


def _counts(values) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for v in values:
        out[v] = out.get(v, 0) + 1
    return out


def compute_binary_metrics(
    y_true: List[str], y_pred: List[str]
) -> Dict[str, Any]:
    """Compute confusion matrix and metrics for binary labels.

    ``y_true`` / ``y_pred`` values are ``"POSITIVE"`` or ``"NEGATIVE"``.
    Returns None for a metric whose denominator is zero (never fabricates 0.0).
    """
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length")
    tp = tn = fp = fn = 0
    for t, p in zip(y_true, y_pred):
        if t not in ("POSITIVE", "NEGATIVE") or p not in ("POSITIVE", "NEGATIVE"):
            raise ValueError("labels must be POSITIVE or NEGATIVE")
        if t == "POSITIVE" and p == "POSITIVE":
            tp += 1
        elif t == "NEGATIVE" and p == "NEGATIVE":
            tn += 1
        elif t == "NEGATIVE" and p == "POSITIVE":
            fp += 1
        else:
            fn += 1

    def _div(a: int, b: int) -> Optional[float]:
        return round(a / b, 6) if b else None

    total = tp + tn + fp + fn
    return {
        "support": total,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "precision": _div(tp, tp + fp),
        "recall": _div(tp, tp + fn),
        "f1": _div(2 * tp, 2 * tp + fp + fn),
        "fpr": _div(fp, fp + tn),
        "accuracy": _div(tp + tn, total),
        "specificity": _div(tn, tn + fp),
    }


def _human_to_binary(label: str) -> Optional[str]:
    if label == "TRUE_POSITIVE":
        return "POSITIVE"
    if label == "FALSE_POSITIVE":
        return "NEGATIVE"
    return None  # UNCERTAIN / EXCLUDED


def _baseline_to_binary(verdict: str) -> str:
    return "POSITIVE" if verdict == "ALERT" else "NEGATIVE"


def _corvus_to_binary(status: str) -> Optional[str]:
    if status == "CONFIRMED":
        return "POSITIVE"
    if status == "REJECTED":
        return "NEGATIVE"
    return None  # LIKELY / INCONCLUSIVE -> abstain


def evaluate_rows(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Evaluate baseline vs CORVUS on validated rows (offline, deterministic)."""
    validation = validate_rows(rows)
    eligible = [r for r in rows if _norm(r["human_label"]).upper() in DECIDED_HUMAN_LABELS]
    excluded_uncertain = len(rows) - len(eligible)

    y_true = [_human_to_binary(_norm(r["human_label"]).upper()) for r in eligible]
    baseline_pred = [_baseline_to_binary(_norm(r["baseline_scanner_verdict"]).upper()) for r in eligible]
    corvus_pred_all = [_corvus_to_binary(_norm(r["corvus_validation_status"]).upper()) for r in eligible]

    decided_idx = [i for i, p in enumerate(corvus_pred_all) if p is not None]
    abstained = len(eligible) - len(decided_idx)

    corvus_decided = compute_binary_metrics(
        [y_true[i] for i in decided_idx],
        [corvus_pred_all[i] for i in decided_idx],
    )
    baseline_paired = compute_binary_metrics(
        [y_true[i] for i in decided_idx],
        [baseline_pred[i] for i in decided_idx],
    )
    baseline_overall = compute_binary_metrics(y_true, baseline_pred)

    return {
        "experiment_version": EXPERIMENT_VERSION,
        "dataset_origin": validation["dataset_origin"],
        "total_rows": len(rows),
        "eligible_labeled_rows": len(eligible),
        "excluded_uncertain_or_excluded": excluded_uncertain,
        "human_label_distribution": validation["human_labels"],
        "corvus_status_distribution": _counts(
            _norm(r["corvus_validation_status"]).upper() for r in eligible
        ),
        "abstain_policy": {
            "confirmed": "POSITIVE",
            "rejected": "NEGATIVE",
            "likely": "ABSTAIN",
            "inconclusive": "ABSTAIN",
        },
        "baseline_overall": baseline_overall,
        "corvus_decided": {
            **corvus_decided,
            "coverage": round(len(decided_idx) / len(eligible), 6) if eligible else None,
            "abstained": abstained,
        },
        "baseline_on_corvus_decided_subset": baseline_paired,
    }


def load_rows(path: Path) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None:
            raise ExperimentDataError("dataset has no header row")
        return [dict(r) for r in reader]


def dataset_readiness(path: Path | str) -> Dict[str, Any]:
    """Report whether a human-labeled experiment dataset is ready to evaluate."""
    p = Path(path)
    if not p.exists():
        return {
            "status": "NOT_AVAILABLE",
            "reason": "human_labeled_dataset_file_not_found",
            "dataset_path": str(p),
            "metrics": None,
        }
    try:
        with open(p, "r", encoding="utf-8", newline="") as fh:
            reader = csv.DictReader(fh)
            columns = list(reader.fieldnames or [])
            rows = [dict(r) for r in reader]
    except Exception as exc:
        return {
            "status": "NOT_AVAILABLE",
            "reason": f"dataset_unreadable:{type(exc).__name__}",
            "dataset_path": str(p),
            "metrics": None,
        }
    missing_cols = [c for c in REQUIRED_COLUMNS if c not in columns]
    if missing_cols:
        return {
            "status": "NOT_AVAILABLE",
            "reason": "missing_required_columns",
            "missing_columns": missing_cols,
            "dataset_path": str(p),
            "metrics": None,
        }
    if not rows:
        return {
            "status": "NOT_AVAILABLE",
            "reason": "dataset_has_no_labeled_rows",
            "dataset_path": str(p),
            "dataset_sha256": sha256_file(p),
            "metrics": None,
        }
    try:
        evaluation = evaluate_rows(rows)
    except ExperimentDataError as exc:
        return {
            "status": "NOT_AVAILABLE",
            "reason": "dataset_validation_failed",
            "errors": str(exc).split("; ")[:20],
            "dataset_path": str(p),
            "metrics": None,
        }
    return {
        "status": "READY",
        "reason": "human_labeled_dataset_validated",
        "dataset_path": str(p),
        "dataset_sha256": sha256_file(p),
        "evaluation": evaluation,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "limitations": [
            "Metrics apply only to this labeled sample and scan configuration.",
            "Synthetic fixtures are not field data and must not be reported as such.",
            "CORVUS abstentions (LIKELY/INCONCLUSIVE) are reported via coverage, not as FP.",
        ],
    }


def run_experiment(dataset_path: Path | str, report_path: Optional[Path | str] = None) -> Dict[str, Any]:
    """Evaluate a dataset and optionally write a JSON report; never mutates input."""
    result = dataset_readiness(dataset_path)
    if report_path:
        rp = Path(report_path)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result
