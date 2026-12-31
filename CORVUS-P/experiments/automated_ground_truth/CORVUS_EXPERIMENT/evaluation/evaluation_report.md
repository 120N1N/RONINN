# Automated Ground-Truth Evaluation Report

- Generated: 2026-12-31T02:40:44.325314+00:00
- Status: `NOT_AVAILABLE`
- Evaluation version: `evaluation-engine/1.0.0`
- Random Forest: `ADVISORY_ONLY` (not used for labels or metrics)

## A. Dataset coverage
- Total scenarios: 100 (supported: 84, unsupported: 16)
- Oracle results present: 0
- Eligible binary scenarios: 0
- Excluded from binary metrics: 100
- Duplicate rows collapsed: 0
- Conflicting duplicate scenarios: 0

## B. Oracle and evidence quality
- Oracle labels: `{}`
- Oracle statuses: `{}`
- Evidence: `AVAILABLE` `{'CAPTURED': 0, 'NOT_CAPTURED_BY_SOURCE': 0, 'CAPTURE_FAILED': 0, 'NOT_APPLICABLE': 0}`
- Human review: `AVAILABLE`

## C. Baseline metrics
- Status: `NOT_AVAILABLE`
- TP/FP/TN/FN: 0/0/0/0
- Precision: NOT_AVAILABLE
- Recall: NOT_AVAILABLE
- Specificity: NOT_AVAILABLE
- F1: NOT_AVAILABLE

## D. CORVUS metrics
- Detection layer: `NOT_AVAILABLE`
- Validation decision layer: `NOT_AVAILABLE`
- TP/FP/TN/FN: 0/0/0/0
- Precision: NOT_AVAILABLE
- Recall: NOT_AVAILABLE
- Specificity: NOT_AVAILABLE
- F1: NOT_AVAILABLE
- Abstentions excluded: 0

## E. Paired comparison
- Status: `NOT_AVAILABLE`
- Paired scenarios: 0
- FP reduction (absolute): NOT_AVAILABLE
- FP reduction (relative): NOT_AVAILABLE
- TP retention: NOT_AVAILABLE

## Limitations
- No confidence intervals or statistical significance tests are computed; none are fabricated.
- Binary metrics cover only oracle VERIFIED CONFIRMED/REJECTED scenarios with sufficient captured evidence.
- Duplicate scenario rows are collapsed and conflicting duplicates are excluded from binary metrics.
- Random Forest is advisory only and is not used for labels or metrics.
