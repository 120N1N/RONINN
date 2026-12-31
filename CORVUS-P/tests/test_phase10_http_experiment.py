"""Phase 10: tests for the separate human-labeled HTTP experiment harness.

All datasets here are controlled in-memory/temporary synthetic fixtures
marked ``SYNTHETIC_TEST_FIXTURE``; they are not field data.
"""
import csv
import json
from pathlib import Path

import pytest

from backend.core.http_validation_experiment import (
    ExperimentDataError,
    REQUIRED_COLUMNS,
    compute_binary_metrics,
    dataset_readiness,
    evaluate_rows,
    run_experiment,
    validate_rows,
)


def _row(fid, label, baseline, corvus, origin="SYNTHETIC_TEST_FIXTURE", **over):
    row = {
        "finding_id": fid,
        "scan_id": "scan-synth-1",
        "target": "http://127.0.0.1:8000",
        "source_tool": "mock-scanner",
        "finding_type": "directory_discovery",
        "endpoint": f"http://127.0.0.1:8000/{fid}",
        "human_label": label,
        "human_label_evidence": "synthetic fixture evidence for unit test only",
        "reviewer_id": "reviewer-test-1",
        "reviewed_at": "2026-12-30",
        "label_provenance": "HUMAN_MANUAL_REVIEW",
        "baseline_scanner_verdict": baseline,
        "corvus_validation_status": corvus,
        "dataset_origin": origin,
    }
    row.update(over)
    return row


def _fixture_rows():
    return [
        _row("F-1", "TRUE_POSITIVE", "ALERT", "CONFIRMED"),
        _row("F-2", "TRUE_POSITIVE", "ALERT", "CONFIRMED"),
        _row("F-3", "FALSE_POSITIVE", "ALERT", "REJECTED"),
        _row("F-4", "FALSE_POSITIVE", "ALERT", "INCONCLUSIVE"),
        _row("F-5", "FALSE_POSITIVE", "ALERT", "LIKELY"),
        _row("F-6", "TRUE_POSITIVE", "ALERT", "REJECTED"),
        _row("F-7", "UNCERTAIN", "ALERT", "INCONCLUSIVE"),
    ]


def test_compute_binary_metrics_exact_confusion_matrix():
    m = compute_binary_metrics(
        ["POSITIVE", "POSITIVE", "NEGATIVE", "NEGATIVE", "POSITIVE"],
        ["POSITIVE", "NEGATIVE", "POSITIVE", "NEGATIVE", "POSITIVE"],
    )
    assert (m["tp"], m["fp"], m["tn"], m["fn"]) == (2, 1, 1, 1)
    assert m["precision"] == 0.666667
    assert m["recall"] == 0.666667
    assert m["f1"] == 0.666667
    assert m["fpr"] == 0.5
    assert m["accuracy"] == 0.6
    assert m["specificity"] == 0.5
    assert m["support"] == 5


def test_metrics_with_zero_denominator_are_none_not_fabricated():
    m = compute_binary_metrics(["POSITIVE"], ["NEGATIVE"])
    assert m["tp"] == 0 and m["fn"] == 1 and m["tn"] == 0 and m["fp"] == 0
    assert m["precision"] is None  # 0/0
    assert m["fpr"] is None       # 0/0
    assert m["recall"] == 0.0
    assert m["accuracy"] == 0.0


def test_evaluate_rows_reports_abstention_coverage_and_paired_baseline():
    result = evaluate_rows(_fixture_rows())
    assert result["total_rows"] == 7
    assert result["eligible_labeled_rows"] == 6
    assert result["excluded_uncertain_or_excluded"] == 1

    cov = result["corvus_decided"]
    assert cov["support"] == 4
    assert (cov["tp"], cov["fp"], cov["tn"], cov["fn"]) == (2, 0, 1, 1)
    assert cov["precision"] == 1.0
    assert cov["recall"] == 0.666667
    assert cov["f1"] == 0.8
    assert cov["fpr"] == 0.0
    assert cov["accuracy"] == 0.75
    assert cov["specificity"] == 1.0
    assert cov["abstained"] == 2
    assert cov["coverage"] == 0.666667

    # Baseline on the same decided subset: every alert is positive.
    paired = result["baseline_on_corvus_decided_subset"]
    assert paired["support"] == 4
    assert (paired["tp"], paired["fp"], paired["tn"], paired["fn"]) == (3, 1, 0, 0)
    assert paired["precision"] == 0.75
    assert paired["recall"] == 1.0
    assert paired["fpr"] == 1.0

    # Baseline over all eligible labeled rows (3 TP, 3 FP; all alerts).
    overall = result["baseline_overall"]
    assert overall["support"] == 6
    assert (overall["tp"], overall["fp"], overall["tn"], overall["fn"]) == (3, 3, 0, 0)
    assert overall["precision"] == 0.5
    assert overall["accuracy"] == 0.5

    # Abstain is never counted as false positive.
    assert result["abstain_policy"]["inconclusive"] == "ABSTAIN"
    assert result["abstain_policy"]["likely"] == "ABSTAIN"


def test_validate_rows_rejects_ai_labels_rf_columns_and_missing_fields():
    rows = [_row("F-1", "TRUE_POSITIVE", "ALERT", "CONFIRMED", label_provenance="AI_ASSISTED")]
    with pytest.raises(ExperimentDataError) as exc:
        validate_rows(rows)
    assert "ground_truth_must_be_human_not_ai" in str(exc.value)

    rows = [_row("F-1", "TRUE_POSITIVE", "ALERT", "CONFIRMED", reviewer_id="AI")]
    with pytest.raises(ExperimentDataError) as exc:
        validate_rows(rows)
    assert "ground_truth_must_be_human_not_ai" in str(exc.value)

    rows = [_row("F-1", "TRUE_POSITIVE", "ALERT", "CONFIRMED", rf_prediction="Valid Finding")]
    with pytest.raises(ExperimentDataError) as exc:
        validate_rows(rows)
    assert "rf_is_not_a_valid_experiment_predictor" in str(exc.value)

    rows = [_row("F-1", "TRUE_POSITIVE", "ALERT", "CONFIRMED", human_label_evidence="")]
    with pytest.raises(ExperimentDataError) as exc:
        validate_rows(rows)
    assert "empty_fields=human_label_evidence" in str(exc.value)

    rows = [_row("F-1", "MAYBE", "ALERT", "CONFIRMED")]
    with pytest.raises(ExperimentDataError) as exc:
        validate_rows(rows)
    assert "invalid_human_label" in str(exc.value)

    rows = [_row("F-1", "TRUE_POSITIVE", "ALERT", "CONFIRMED"),
            _row("F-1", "FALSE_POSITIVE", "ALERT", "REJECTED")]
    with pytest.raises(ExperimentDataError) as exc:
        validate_rows(rows)
    assert "duplicate_finding_id" in str(exc.value)


def test_missing_and_empty_dataset_report_not_available_without_metrics(tmp_path):
    missing = dataset_readiness(tmp_path / "does-not-exist.csv")
    assert missing["status"] == "NOT_AVAILABLE"
    assert missing["reason"] == "human_labeled_dataset_file_not_found"
    assert missing["metrics"] is None

    template = tmp_path / "template.csv"
    template.write_text(",".join(REQUIRED_COLUMNS) + "\n", encoding="utf-8")
    empty = dataset_readiness(template)
    assert empty["status"] == "NOT_AVAILABLE"
    assert empty["reason"] == "dataset_has_no_labeled_rows"
    assert empty["metrics"] is None

    # Incomplete header -> explicit missing columns, no invented metrics.
    bad = tmp_path / "bad.csv"
    bad.write_text("finding_id,human_label\nF-1,TRUE_POSITIVE\n", encoding="utf-8")
    bad_res = dataset_readiness(bad)
    assert bad_res["status"] == "NOT_AVAILABLE"
    assert bad_res["reason"] == "missing_required_columns"
    assert bad_res["metrics"] is None


def test_ready_dataset_evaluates_and_report_keeps_origin_label(tmp_path):
    dataset = tmp_path / "human_labeled_http_findings.csv"
    with open(dataset, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(REQUIRED_COLUMNS))
        writer.writeheader()
        for row in _fixture_rows():
            writer.writerow(row)
    out = tmp_path / "results" / "current.json"
    result = run_experiment(dataset, out)

    assert result["status"] == "READY"
    assert result["evaluation"]["dataset_origin"] == ["SYNTHETIC_TEST_FIXTURE"]
    assert result["evaluation"]["corvus_decided"]["f1"] == 0.8
    assert len(result["dataset_sha256"]) == 64
    written = json.loads(out.read_text(encoding="utf-8"))
    assert written["status"] == "READY"
    assert written["evaluation"]["total_rows"] == 7

    # Source dataset is read-only.
    before = dataset.read_bytes()
    run_experiment(dataset)
    assert dataset.read_bytes() == before
