# Phase 3 - Latest Phase 10 HTTP Validation Experiment Status (Phase 3)

**Date:** 30 December 2026  
**Experiment status:** `NOT_AVAILABLE`  
**Metrics:** `null` (no precision, recall, F1, FPR, accuracy, or specificity reported)

## 1. Current Execution Result

Command run on 30 December 2026:

```powershell
python scripts/evaluate_http_validation_experiment.py
```

Observed output (exit code **2**):

```json
{
  "status": "NOT_AVAILABLE",
  "reason": "human_labeled_dataset_file_not_found",
  "dataset_path": "D:\\folsrc\\RONINN\\CORVUS-P\\experiments\\http_validation\\human_labeled_http_findings.csv",
  "metrics": null
}
```

The required dataset `experiments/http_validation/human_labeled_http_findings.csv` does not exist. The evaluator correctly refuses to invent metrics.

## 2. Harness Audit

| Component | Verified state |
|---|---|
| `backend/core/http_validation_experiment.py` | Present; offline, deterministic, read-only on historical artifacts |
| `scripts/evaluate_http_validation_experiment.py` | Present; CLI wrapper returning exit code 2 for missing/unready dataset |
| `experiments/http_validation/README.md` | Present; protocol and claim limits |
| `experiments/http_validation/HUMAN_LABELING_PROTOCOL.md` | Present; human labeling procedure |
| `experiments/http_validation/TEMPLATE_human_labeled_http_findings.csv` | Present; header/template only (199 bytes) |
| Actual labeled dataset | `MISSING` |
| Prior results file | `MISSING` |

### Required Schema

`REQUIRED_COLUMNS` contains 14 fields: `finding_id`, `scan_id`, `target`, `source_tool`, `finding_type`, `endpoint`, `human_label`, `human_label_evidence`, `reviewer_id`, `reviewed_at`, `label_provenance`, `baseline_scanner_verdict`, `corvus_validation_status`, and `dataset_origin`.

Validation rejects missing/empty fields, duplicate finding IDs, invalid enums, AI provenance or AI reviewer identifiers (`ai`, `llm`, `model`, `bot`), and RF predictor fields (`rf_prediction`, `rf_validation`, `rf_advisory`). `run_experiment()` returns `NOT_AVAILABLE` for a missing file, unreadable file, missing columns, empty rows, or validation failure.

### Pre-registered Evaluation Rules

| Model | Positive | Negative | Abstain / excluded |
|---|---|---|---|
| Human ground truth | `TRUE_POSITIVE` | `FALSE_POSITIVE` | `UNCERTAIN`, `EXCLUDED` excluded from binary evaluation |
| Scanner baseline | `ALERT` | `NO_ALERT` | Not applicable |
| CORVUS evidence validation | `CONFIRMED` | `REJECTED` | `LIKELY`, `INCONCLUSIVE` abstain |

The harness reports baseline overall, CORVUS metrics on the decided subset with coverage and abstain count, and the baseline on exactly the same CORVUS-decided paired subset. Denominators of zero return `None`; no zero is fabricated. RF is never accepted as a predictor or ground truth.

### Unit Tests

```powershell
python -m pytest -o addopts= -q tests/test_phase10_http_experiment.py
```

Result: **6 passed in 0.09s** (exit code 0). The tests use controlled in-memory/temporary synthetic fixtures marked `SYNTHETIC_TEST_FIXTURE`; they are not field data and support no field-performance claim.

## 3. What Is Still Missing

1. An independent human-labeled HTTP findings dataset collected from an authorized target or lab, not a copy of the 44 live v7 findings.
2. Completed human labels, direct human evidence, reviewer IDs/dates, provenance, baseline verdict, and CORVUS validation status.
3. Independent audit of the labels and dataset hash before evaluation.
4. Any revision to paper/thesis claims after an audited result exists.

## 4. Claim Boundaries

- HTTP performance metrics remain `null` / `NOT_AVAILABLE`.
- The DiverseVul/RF source-domain numbers are not HTTP validation metrics.
- The 44 live v7 findings are historically `INCONCLUSIVE` and are not a labeled HTTP benchmark.
- Abstentions are not false positives; coverage must be reported with any future result.
- The historical 100-finding synthetic CSV is `HISTORICAL_ILLUSTRATIVE` and cannot be used as HTTP validation performance.

**Phase 3 Phase 10 conclusion:** `NOT_AVAILABLE - HUMAN_LABELED HTTP DATASET MISSING`. No execution against a new dataset was performed and no HTTP metric was claimed.
