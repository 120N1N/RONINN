"""Evaluation engine for the automated ground-truth experiment.

Correctness rules implemented here:
* binary metrics are computed only on scenarios whose oracle result is
  ``VERIFIED`` with label ``CONFIRMED``/``REJECTED`` and sufficient, captured
  evidence;
* ``LIKELY``, ``INCONCLUSIVE``, ``ORACLE_ERROR`` and unsupported/unrun
  scenarios are excluded from binary metrics and reported separately;
* every metric with a zero denominator is ``None`` (never 0) and a run with no
  eligible data is ``NOT_AVAILABLE``;
* duplicate scenario rows/scans are collapsed to one sample per scenario and
  never treated as independent observations;
* no confidence intervals or significance tests are fabricated;
* Random Forest output is advisory only and never enters labels or metrics.
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple, Union

from .config import atomic_write_json
from .scenario_catalog import finding_matches_scenario

EVALUATION_SCHEMA = "corvus-automated-ground-truth-evaluation/1.0"
EVALUATION_VERSION = "evaluation-engine/1.0.0"
BINARY_ELIGIBLE_LABELS = ("CONFIRMED", "REJECTED")
CORVUS_POSITIVE_STATUSES = ("CONFIRMED",)
CORVUS_ABSTAIN_STATUSES = ("LIKELY", "INCONCLUSIVE", "UNVALIDATED")


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def _div(numerator: float, denominator: float) -> Optional[float]:
    if denominator in (0, 0.0, None):
        return None
    return round(float(numerator) / float(denominator), 6)


def compute_binary_metrics(tp: int, fp: int, tn: int, fn: int) -> Dict[str, Any]:
    """Compute standard binary metrics with ``None`` for zero denominators."""
    tp, fp, tn, fn = int(tp), int(fp), int(tn), int(fn)
    total = tp + fp + tn + fn
    precision = _div(tp, tp + fp)
    recall = _div(tp, tp + fn)
    specificity = _div(tn, tn + fp)
    accuracy = _div(tp + tn, total)
    f1 = _div(2 * tp, 2 * tp + fp + fn)
    balanced = None
    if recall is not None and specificity is not None:
        balanced = round((recall + specificity) / 2.0, 6)
    return {
        "status": "NOT_AVAILABLE" if total == 0 else "AVAILABLE",
        "support": total,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "sensitivity": recall,
        "specificity": specificity,
        "f1": f1,
        "accuracy": accuracy,
        "balanced_accuracy": balanced,
        "false_positive_rate": _div(fp, fp + tn),
        "false_negative_rate": _div(fn, fn + tp),
        "false_discovery_rate": _div(fp, tp + fp),
        "negative_predictive_value": _div(tn, tn + fn),
        "confidence_intervals": {
            "status": "NOT_AVAILABLE",
            "reason": "no interval estimator is implemented; none are fabricated",
        },
    }


def _finding_validation_status(finding: Dict[str, Any]) -> str:
    raw = (
        finding.get("validation_status")
        or finding.get("evidence_validation_status")
        or finding.get("validation_state")
        or "UNVALIDATED"
    )
    value = str(raw).strip().upper()
    if value in ("TRUE_POSITIVE", "TP"):
        return "CONFIRMED"
    if value in ("FALSE_POSITIVE", "FP"):
        return "REJECTED"
    if value in ("CONFIRMED", "REJECTED", "LIKELY", "INCONCLUSIVE"):
        return value
    return "UNVALIDATED"


def _result_timestamp(result: Dict[str, Any]) -> str:
    return str(result.get("checked_at") or result.get("recorded_at") or result.get("captured_at") or "")


def canonicalize_oracle_results(results: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    """Collapse duplicate scenario rows to one canonical row per scenario.

    Identical duplicate rows are deduplicated and counted.  If duplicate rows
    disagree on label/status, the scenario is excluded from binary metrics
    rather than silently picking a convenient label.
    """
    grouped: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for item in results or []:
        if isinstance(item, dict) and item.get("scenario_id"):
            grouped[str(item["scenario_id"])].append(item)
    canonical: Dict[str, Dict[str, Any]] = {}
    duplicate_scenarios: Dict[str, Dict[str, Any]] = {}
    excluded_conflicts: List[Dict[str, Any]] = []
    duplicate_rows = 0
    for sid, rows in grouped.items():
        ordered = sorted(rows, key=_result_timestamp)
        latest = ordered[-1]
        if len(rows) > 1:
            duplicate_rows += len(rows) - 1
            signature = {
                (r.get("oracle_status"), r.get("ground_truth_label"))
                for r in rows
            }
            if len(signature) > 1:
                duplicate_scenarios[sid] = {
                    "duplicate_rows": len(rows),
                    "conflict": True,
                    "labels": sorted({str(r.get("ground_truth_label")) for r in rows}),
                    "statuses": sorted({str(r.get("oracle_status")) for r in rows}),
                }
                excluded_conflicts.append(
                    {
                        "scenario_id": sid,
                        "reason": "conflicting duplicate oracle rows",
                        "duplicate_rows": len(rows),
                        "labels": sorted({str(r.get("ground_truth_label")) for r in rows}),
                    }
                )
                continue
            duplicate_scenarios[sid] = {"duplicate_rows": len(rows), "conflict": False}
        canonical[sid] = latest
    return {
        "canonical": canonical,
        "duplicate_rows_collapsed": duplicate_rows,
        "duplicate_scenarios": duplicate_scenarios,
        "excluded_conflicts": excluded_conflicts,
    }


def scenario_eligibility(
    scenario: Dict[str, Any],
    result: Optional[Dict[str, Any]],
    manifest_entries: Optional[Sequence[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Return whether a scenario is eligible for binary ground-truth metrics."""
    reasons: List[str] = []
    if scenario.get("execution_status") != "DEFINED":
        reasons.append("UNSUPPORTED_SCENARIO")
    if result is None:
        reasons.append("NO_ORACLE_RESULT")
        return {"eligible": False, "reasons": reasons}
    if result.get("scenario_id") != scenario.get("scenario_id"):
        reasons.append("SCENARIO_ID_MISMATCH")
    label = result.get("ground_truth_label")
    if label not in BINARY_ELIGIBLE_LABELS:
        reasons.append(f"ORACLE_LABEL_{label or 'MISSING'}")
    if result.get("oracle_status") != "VERIFIED":
        reasons.append(f"ORACLE_STATUS_{result.get('oracle_status') or 'MISSING'}")
    if not result.get("evidence_sufficient"):
        reasons.append("REQUIRED_EVIDENCE_INSUFFICIENT")
    refs = list(result.get("evidence_refs") or [])
    if not refs:
        reasons.append("NO_EVIDENCE_REFS")
    if manifest_entries is not None and refs:
        by_id = {e.get("evidence_id"): e for e in manifest_entries if e.get("evidence_id")}
        for ref in refs:
            entry = by_id.get(ref)
            if entry is None:
                reasons.append(f"EVIDENCE_REF_UNKNOWN:{ref}")
                break
            if entry.get("capture_status") != "CAPTURED" or not entry.get("sha256"):
                reasons.append(f"EVIDENCE_REF_NOT_CAPTURED:{ref}")
                break
    return {"eligible": not reasons, "reasons": reasons}


def _run_findings(run_result: Optional[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
    if not isinstance(run_result, dict):
        return None
    if isinstance(run_result.get("findings"), list):
        return list(run_result["findings"])
    if isinstance(run_result.get("results"), list):
        return list(run_result["results"])
    return None


def match_findings_by_scenario(
    scenarios: Sequence[Dict[str, Any]],
    findings: Iterable[Dict[str, Any]],
) -> Dict[str, List[Dict[str, Any]]]:
    """Map scanner findings to catalog scenarios via endpoint/category/param."""
    by_sid: Dict[str, List[Dict[str, Any]]] = {s["scenario_id"]: [] for s in scenarios}
    for finding in findings or []:
        if not isinstance(finding, dict):
            continue
        explicit = finding.get("scenario_id")
        if explicit and explicit in by_sid:
            by_sid[explicit].append(finding)
            continue
        for scenario in scenarios:
            if finding_matches_scenario(finding, scenario):
                by_sid[scenario["scenario_id"]].append(finding)
    return by_sid


def _runs_findings_for_scenarios(
    scenarios: Sequence[Dict[str, Any]],
    runs: Optional[Dict[str, Dict[str, Any]]],
) -> Tuple[Optional[Dict[str, List[Dict[str, Any]]]], Dict[str, Any]]:
    """Return matched findings per scenario across app runs and run coverage."""
    apps = sorted({s.get("application") for s in scenarios})
    if not runs:
        return None, {"apps_requested": apps, "apps_with_runs": [], "apps_missing": apps}
    with_runs: List[str] = []
    combined: List[Dict[str, Any]] = []
    for app in apps:
        run = runs.get(app)
        findings = _run_findings(run)
        if findings is None:
            continue
        with_runs.append(app)
        for finding in findings:
            if isinstance(finding, dict):
                copy = dict(finding)
                copy.setdefault("application", app)
                combined.append(copy)
    if not with_runs:
        return None, {"apps_requested": apps, "apps_with_runs": [], "apps_missing": apps}
    matched = match_findings_by_scenario(scenarios, combined)
    return matched, {
        "apps_requested": apps,
        "apps_with_runs": with_runs,
        "apps_missing": [a for a in apps if a not in with_runs],
        "raw_finding_count": len(combined),
    }


def _binary_outcomes(items: Iterable[Tuple[str, Optional[bool]]]) -> Dict[str, Any]:
    tp = fp = tn = fn = 0
    abstain = 0
    missing = 0
    total = 0
    for gt_label, prediction in items:
        total += 1
        if prediction is None:
            missing += 1
            continue
        if gt_label not in BINARY_ELIGIBLE_LABELS:
            continue
        if gt_label == "CONFIRMED":
            if prediction:
                tp += 1
            else:
                fn += 1
        else:
            if prediction:
                fp += 1
            else:
                tn += 1
    return {
        "metrics": compute_binary_metrics(tp, fp, tn, fn),
        "abstentions": abstain,
        "missing_predictions": missing,
        "total_scenarios": total,
    }


def _corvus_decision(findings: Sequence[Dict[str, Any]]) -> Tuple[Optional[bool], str, List[str]]:
    """Return (prediction, decision, validation statuses) for one scenario.

    No matched finding means the pipeline predicted negative.  A matched
    finding is positive only when CORVUS validation says CONFIRMED; REJECTED
    means negative; LIKELY/INCONCLUSIVE/missing validation abstains and is
    excluded from binary metrics.
    """
    if not findings:
        return False, "NEGATIVE", []
    statuses = [_finding_validation_status(f) for f in findings]
    if any(s == "CONFIRMED" for s in statuses):
        return True, "POSITIVE", statuses
    if all(s == "REJECTED" for s in statuses):
        return False, "NEGATIVE", statuses
    return None, "ABSTAIN", statuses


def _review_summary(root: Optional[Union[str, Path]], scenario_ids: Sequence[str]) -> Optional[Dict[str, Any]]:
    if root is None:
        return None
    try:
        from .review import collect_reviews

        return collect_reviews(root, scenario_ids)
    except Exception as exc:  # pragma: no cover - defensive; never fake review data
        return {"status": "NOT_AVAILABLE", "error": f"{type(exc).__name__}: {exc}"}


def _manifest_entries(root: Optional[Union[str, Path]], provided: Optional[Sequence[Dict[str, Any]]]) -> Optional[List[Dict[str, Any]]]:
    if provided is not None:
        return list(provided)
    if root is None:
        return None
    path = Path(root) / "manifest" / "evidence_manifest.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return list(data.get("entries") or [])
    except Exception:
        return None


def evaluate_experiment(
    scenarios: Sequence[Dict[str, Any]],
    oracle_results: Sequence[Dict[str, Any]],
    baseline_runs: Optional[Dict[str, Dict[str, Any]]] = None,
    corvus_runs: Optional[Dict[str, Dict[str, Any]]] = None,
    *,
    manifest_entries: Optional[Sequence[Dict[str, Any]]] = None,
    experiment_root: Optional[Union[str, Path]] = None,
    reviews: Optional[Dict[str, Any]] = None,
    version: str = EVALUATION_VERSION,
) -> Dict[str, Any]:
    """Evaluate baseline and CORVUS against independent oracle ground truth."""
    scenarios = list(scenarios)
    scenario_ids = [s["scenario_id"] for s in scenarios]
    entries = _manifest_entries(experiment_root, manifest_entries)
    canonical_info = canonicalize_oracle_results(oracle_results)
    canonical: Dict[str, Dict[str, Any]] = canonical_info["canonical"]
    conflict_ids = {item["scenario_id"] for item in canonical_info["excluded_conflicts"]}

    eligible: Dict[str, Dict[str, Any]] = {}
    eligibility_rows: Dict[str, Dict[str, Any]] = {}
    exclusion_reasons = Counter()
    for scenario in scenarios:
        sid = scenario["scenario_id"]
        if sid in conflict_ids:
            eligibility_rows[sid] = {"eligible": False, "reasons": ["CONFLICTING_DUPLICATE_ORACLE_ROWS"]}
            exclusion_reasons["CONFLICTING_DUPLICATE_ORACLE_ROWS"] += 1
            continue
        check = scenario_eligibility(scenario, canonical.get(sid), entries)
        eligibility_rows[sid] = check
        if check["eligible"]:
            eligible[sid] = canonical[sid]
        else:
            for reason in check["reasons"]:
                exclusion_reasons[reason.split(":")[0]] += 1

    label_counts = Counter(str(r.get("ground_truth_label") or "MISSING") for r in canonical.values())
    status_counts = Counter(str(r.get("oracle_status") or "MISSING") for r in canonical.values())

    baseline_matched, baseline_coverage = _runs_findings_for_scenarios(scenarios, baseline_runs)
    corvus_matched, corvus_coverage = _runs_findings_for_scenarios(scenarios, corvus_runs)

    # ---- per-scenario predictions and binary outcomes --------------------
    baseline_items: List[Tuple[str, Optional[bool]]] = []
    corvus_detection_items: List[Tuple[str, Optional[bool]]] = []
    corvus_decision_items: List[Tuple[str, Optional[bool]]] = []
    paired_baseline: Dict[str, bool] = {}
    paired_corvus: Dict[str, Optional[bool]] = {}
    corvus_decision_counts = Counter()
    validation_status_counts = Counter()
    per_scenario: Dict[str, Dict[str, Any]] = {}

    for scenario in scenarios:
        sid = scenario["scenario_id"]
        result = eligible.get(sid)
        if result is None:
            continue
        gt = result["ground_truth_label"]
        app = scenario.get("application")
        findings_b = baseline_matched.get(sid) if baseline_matched is not None and app in baseline_coverage["apps_with_runs"] else None
        findings_c = corvus_matched.get(sid) if corvus_matched is not None and app in corvus_coverage["apps_with_runs"] else None
        pred_b = bool(findings_b) if findings_b is not None else None
        pred_c_det = bool(findings_c) if findings_c is not None else None
        decision_c: Optional[bool] = None
        statuses: List[str] = []
        decision_label = "NOT_RUN"
        if findings_c is not None:
            decision_c, decision_label, statuses = _corvus_decision(findings_c)
        for status in statuses:
            validation_status_counts[status] += 1
        if findings_c is not None:
            corvus_decision_counts[decision_label] += 1

        baseline_items.append((gt, pred_b))
        corvus_detection_items.append((gt, pred_c_det))
        corvus_decision_items.append((gt, decision_c))
        if pred_b is not None and pred_c_det is not None:
            paired_baseline[sid] = pred_b
            paired_corvus[sid] = decision_c
        per_scenario[sid] = {
            "application": app,
            "vulnerability_category": scenario.get("vulnerability_category"),
            "ground_truth_label": gt,
            "oracle_status": result.get("oracle_status"),
            "evidence_sufficient": bool(result.get("evidence_sufficient")),
            "baseline_prediction": pred_b,
            "baseline_matched_findings": len(findings_b or []),
            "corvus_detection_prediction": pred_c_det,
            "corvus_matched_findings": len(findings_c or []),
            "corvus_validation_statuses": statuses,
            "corvus_decision": decision_label,
            "corvus_validation_prediction": decision_c,
        }

    baseline_eval = _binary_outcomes(baseline_items)
    corvus_detection_eval = _binary_outcomes(corvus_detection_items)
    corvus_decision_eval = _binary_outcomes(corvus_decision_items)
    # Abstention count in _binary_outcomes counts None predictions; report it clearly.
    corvus_decision_eval["abstentions"] = int(corvus_decision_counts.get("ABSTAIN", 0))
    corvus_decision_eval["decision_counts"] = dict(corvus_decision_counts)

    if baseline_matched is None:
        baseline_eval["status"] = "NOT_AVAILABLE"
    if corvus_matched is None:
        corvus_detection_eval["status"] = "NOT_AVAILABLE"
        corvus_decision_eval["status"] = "NOT_AVAILABLE"

    # ---- paired comparison ------------------------------------------------
    paired_ids = sorted(sid for sid in eligible if sid in paired_corvus and paired_corvus[sid] is not None)
    if paired_ids and baseline_matched is not None and corvus_matched is not None:
        p_base_items = [(eligible[sid]["ground_truth_label"], paired_baseline[sid]) for sid in paired_ids]
        p_corv_items = [(eligible[sid]["ground_truth_label"], paired_corvus[sid]) for sid in paired_ids]
        p_base = _binary_outcomes(p_base_items)["metrics"]
        p_corv = _binary_outcomes(p_corv_items)["metrics"]
        base_fp = p_base["fp"]
        corv_fp = p_corv["fp"]
        base_tp = p_base["tp"]
        corv_tp = p_corv["tp"]
        paired_section = {
            "status": "AVAILABLE",
            "scenario_count": len(paired_ids),
            "scenario_ids": paired_ids,
            "baseline": p_base,
            "corvus": p_corv,
            "fp_reduction_absolute": base_fp - corv_fp,
            "fp_reduction_relative": _div(base_fp - corv_fp, base_fp) if base_fp > 0 else None,
            "tp_retention": _div(corv_tp, base_tp) if base_tp > 0 else None,
            "tp_delta": corv_tp - base_tp,
            "abstentions_excluded": len([sid for sid in eligible if sid in paired_corvus and paired_corvus[sid] is None]),
            "inferential_statistics": {
                "status": "NOT_AVAILABLE",
                "reason": "no significance test or confidence interval is computed or fabricated",
            },
        }
    else:
        paired_section = {
            "status": "NOT_AVAILABLE",
            "scenario_count": 0,
            "scenario_ids": [],
            "baseline": None,
            "corvus": None,
            "fp_reduction_absolute": None,
            "fp_reduction_relative": None,
            "tp_retention": None,
            "tp_delta": None,
            "inferential_statistics": {
                "status": "NOT_AVAILABLE",
                "reason": "no paired eligible baseline+CORVUS non-abstaining scenarios",
            },
        }

    # ---- review summary ---------------------------------------------------
    if reviews is None:
        reviews = _review_summary(experiment_root, scenario_ids)
    review_section: Dict[str, Any]
    if reviews is None:
        review_section = {"status": "NOT_AVAILABLE", "reason": "review summary not provided"}
    else:
        review_section = {
            "status": "AVAILABLE",
            "decision_count": reviews.get("decision_count"),
            "both_reviewers_completed": reviews.get("both_reviewers_completed"),
            "agreement_count": reviews.get("agreement_count"),
            "conflict_count": reviews.get("conflict_count"),
            "adjudication_pending_count": reviews.get("adjudication_pending_count"),
            "resolved_count": reviews.get("resolved_count"),
            "sampling_queue_count": (reviews.get("sampling_queue") or {}).get("count", 0),
            "note": "Human review metrics are reported separately from automated metric eligibility.",
        }

    # ---- evidence summary -------------------------------------------------
    if entries is not None:
        ev_counts = Counter(str(e.get("capture_status") or "UNKNOWN") for e in entries)
        evidence_section = {
            "status": "AVAILABLE",
            "entry_count": len(entries),
            "capture_status_counts": {
                k: ev_counts.get(k, 0)
                for k in ("CAPTURED", "NOT_CAPTURED_BY_SOURCE", "CAPTURE_FAILED", "NOT_APPLICABLE")
            },
            "other_statuses": {k: v for k, v in ev_counts.items() if k not in ("CAPTURED", "NOT_CAPTURED_BY_SOURCE", "CAPTURE_FAILED", "NOT_APPLICABLE")},
        }
    else:
        evidence_section = {"status": "NOT_AVAILABLE", "reason": "evidence manifest not found"}

    eligible_count = len(eligible)
    baseline_available = baseline_eval["metrics"]["status"] == "AVAILABLE"
    corvus_decision_available = corvus_decision_eval["metrics"]["status"] == "AVAILABLE"
    if eligible_count == 0:
        overall_status = "NOT_AVAILABLE"
    elif baseline_available and corvus_decision_available and paired_section["status"] == "AVAILABLE":
        overall_status = "AVAILABLE"
    else:
        overall_status = "PARTIAL"

    app_counts = Counter(str(s.get("application")) for s in scenarios)
    category_counts = Counter(str(s.get("vulnerability_category")) for s in scenarios)
    run_summaries = {}
    for label, runs in (("baseline", baseline_runs), ("corvus", corvus_runs)):
        summaries = {}
        for app, run in (runs or {}).items():
            if isinstance(run, dict):
                summaries[app] = {
                    "run_id": run.get("run_id"),
                    "status": run.get("status"),
                    "finding_count": len(_run_findings(run) or []),
                }
        run_summaries[label] = summaries

    result = {
        "schema": EVALUATION_SCHEMA,
        "evaluation_version": version,
        "generated_at": _utcnow(),
        "status": overall_status,
        "advisory_only": {
            "random_forest_advisory_only": True,
            "random_forest_used_for_labels": False,
            "random_forest_used_for_metrics": False,
            "note": "RF remains ADVISORY_ONLY and never provides ground truth, labels, CONFIRMED/REJECTED decisions, or evaluation outcomes.",
        },
        "sections": {
            "A_dataset_coverage": {
                "total_scenarios": len(scenarios),
                "supported_scenarios": sum(1 for s in scenarios if s.get("execution_status") == "DEFINED"),
                "unsupported_scenarios": sum(1 for s in scenarios if s.get("execution_status") != "DEFINED"),
                "oracle_results_present": len(canonical),
                "eligible_binary_scenarios": eligible_count,
                "excluded_from_binary": len(scenarios) - eligible_count,
                "exclusion_reason_counts": dict(sorted(exclusion_reasons.items())),
                "duplicate_rows_collapsed": canonical_info["duplicate_rows_collapsed"],
                "duplicate_scenarios": canonical_info["duplicate_scenarios"],
                "conflicting_duplicate_scenarios": canonical_info["excluded_conflicts"],
                "application_counts": dict(app_counts),
                "category_counts": dict(category_counts),
                "note": "Each catalog scenario contributes at most one sample; duplicate rows/scans are never independent samples.",
            },
            "B_oracle_evidence_quality": {
                "oracle_label_counts": dict(label_counts),
                "oracle_status_counts": dict(status_counts),
                "evidence": evidence_section,
                "human_review": review_section,
                "eligibility_by_scenario": eligibility_rows,
            },
            "C_baseline": {
                "status": baseline_eval["metrics"]["status"] if baseline_matched is not None else "NOT_AVAILABLE",
                "coverage": baseline_coverage,
                "metrics": baseline_eval["metrics"],
                "abstentions": baseline_eval["abstentions"],
                "total_scenarios": baseline_eval["total_scenarios"],
                "note": "Baseline prediction positive = any parsed finding matched to the scenario; no validation abstention layer.",
            },
            "D_corvus": {
                "status": "AVAILABLE" if corvus_matched is not None else "NOT_AVAILABLE",
                "coverage": corvus_coverage,
                "detection_layer": {
                    "metrics": corvus_detection_eval["metrics"],
                    "abstentions": corvus_detection_eval["abstentions"],
                    "note": "Detection layer counts any normalized finding matched to the scenario, before validation filtering.",
                },
                "validation_decision_layer": {
                    "metrics": corvus_decision_eval["metrics"],
                    "abstentions": corvus_decision_eval["abstentions"],
                    "decision_counts": corvus_decision_eval.get("decision_counts", {}),
                    "validation_status_counts": dict(validation_status_counts),
                    "note": "Positive only with CONFIRMED validation; REJECTED counts negative; LIKELY/INCONCLUSIVE/unvalidated abstain and are excluded from binary metrics.",
                },
                "run_summaries": run_summaries["corvus"],
            },
            "E_paired_comparison": paired_section,
        },
        "per_scenario": per_scenario,
        "run_summaries": run_summaries,
        "limitations": [
            "No confidence intervals or statistical significance tests are computed; none are fabricated.",
            "Binary metrics cover only oracle VERIFIED CONFIRMED/REJECTED scenarios with sufficient captured evidence.",
            "Duplicate scenario rows are collapsed and conflicting duplicates are excluded from binary metrics.",
            "Random Forest is advisory only and is not used for labels or metrics.",
        ],
    }
    return result


def write_evaluation(root: Union[str, Path], evaluation: Dict[str, Any], filename: str = "evaluation.json") -> Path:
    path = Path(root) / "evaluation" / filename
    atomic_write_json(path, evaluation)
    return path


def render_evaluation_markdown(evaluation: Dict[str, Any]) -> str:
    sec = evaluation.get("sections", {})
    a = sec.get("A_dataset_coverage", {})
    b = sec.get("B_oracle_evidence_quality", {})
    c = sec.get("C_baseline", {})
    d = sec.get("D_corvus", {})
    e = sec.get("E_paired_comparison", {})
    bm = c.get("metrics") or {}
    dm = (d.get("validation_decision_layer") or {}).get("metrics") or {}

    def fmt(value: Any) -> str:
        if value is None:
            return "NOT_AVAILABLE"
        if isinstance(value, float):
            return f"{value:.4f}"
        return str(value)

    lines = [
        "# Automated Ground-Truth Evaluation Report",
        "",
        f"- Generated: {evaluation.get('generated_at')}",
        f"- Status: `{evaluation.get('status')}`",
        f"- Evaluation version: `{evaluation.get('evaluation_version')}`",
        "- Random Forest: `ADVISORY_ONLY` (not used for labels or metrics)",
        "",
        "## A. Dataset coverage",
        f"- Total scenarios: {a.get('total_scenarios')} (supported: {a.get('supported_scenarios')}, unsupported: {a.get('unsupported_scenarios')})",
        f"- Oracle results present: {a.get('oracle_results_present')}",
        f"- Eligible binary scenarios: {a.get('eligible_binary_scenarios')}",
        f"- Excluded from binary metrics: {a.get('excluded_from_binary')}",
        f"- Duplicate rows collapsed: {a.get('duplicate_rows_collapsed')}",
        f"- Conflicting duplicate scenarios: {len(a.get('conflicting_duplicate_scenarios') or [])}",
        "",
        "## B. Oracle and evidence quality",
        f"- Oracle labels: `{b.get('oracle_label_counts')}`",
        f"- Oracle statuses: `{b.get('oracle_status_counts')}`",
        f"- Evidence: `{(b.get('evidence') or {}).get('status')}` `{(b.get('evidence') or {}).get('capture_status_counts', {})}`",
        f"- Human review: `{(b.get('human_review') or {}).get('status')}`",
        "",
        "## C. Baseline metrics",
        f"- Status: `{c.get('status')}`",
        f"- TP/FP/TN/FN: {bm.get('tp')}/{bm.get('fp')}/{bm.get('tn')}/{bm.get('fn')}",
        f"- Precision: {fmt(bm.get('precision'))}",
        f"- Recall: {fmt(bm.get('recall'))}",
        f"- Specificity: {fmt(bm.get('specificity'))}",
        f"- F1: {fmt(bm.get('f1'))}",
        "",
        "## D. CORVUS metrics",
        f"- Detection layer: `{(d.get('detection_layer') or {}).get('metrics', {}).get('status')}`",
        f"- Validation decision layer: `{dm.get('status')}`",
        f"- TP/FP/TN/FN: {dm.get('tp')}/{dm.get('fp')}/{dm.get('tn')}/{dm.get('fn')}",
        f"- Precision: {fmt(dm.get('precision'))}",
        f"- Recall: {fmt(dm.get('recall'))}",
        f"- Specificity: {fmt(dm.get('specificity'))}",
        f"- F1: {fmt(dm.get('f1'))}",
        f"- Abstentions excluded: {(d.get('validation_decision_layer') or {}).get('abstentions')}",
        "",
        "## E. Paired comparison",
        f"- Status: `{e.get('status')}`",
        f"- Paired scenarios: {e.get('scenario_count')}",
        f"- FP reduction (absolute): {fmt(e.get('fp_reduction_absolute'))}",
        f"- FP reduction (relative): {fmt(e.get('fp_reduction_relative'))}",
        f"- TP retention: {fmt(e.get('tp_retention'))}",
        "",
        "## Limitations",
    ]
    lines.extend(f"- {item}" for item in evaluation.get("limitations", []))
    lines.append("")
    return "\n".join(lines)
