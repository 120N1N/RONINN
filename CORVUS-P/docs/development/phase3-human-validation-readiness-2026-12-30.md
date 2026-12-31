# Phase 3 - Human Validation Readiness (Phase 2)

**Date:** 30 December 2026  
**Status:** `HUMAN_GROUND_TRUTH_PENDING`  
**Ground-truth metric status:** `NOT_AVAILABLE`  
**Base artifact:** Historical live v7 scan `f4c63427-0bd9-492e-a0d2-102a1aab4d5b` (immutable)

## 1. Summary

The 44 live v7 findings are **not** validated vulnerabilities. Every finding is `INCONCLUSIVE`; the immutable manual worksheet contains zero human labels; the review template's decision fields are all blank. No accuracy, precision, recall, F1, or false-positive rate is computed from these 44 findings, and none may be presented as a field-performance result.

| Item | Verified state |
|---|---|
| Findings in final v7 reconciliation | 44 |
| Human labels filled in immutable worksheet | 0 / 44 |
| Validation status | `CONFIRMED` 0; `LIKELY` 0; `INCONCLUSIVE` 44; `REJECTED` 0 |
| Operational AI-BRAIN state | `validated` 0; `manual_review_required` 24; `unvalidated` 19; `validation_error` 1 |
| Manual ground truth marker | `UNVERIFIED_NO_MANUAL_LABEL` for 44/44 |
| Independently verified | `NO` for 44/44 |
| OWASP mapping treated as validation | `false` for 44/44 (mapping is AI-assisted, not independent validation) |
| History note | Legacy 44 total / 24 "validated" / 20 unvalidated summary is withdrawn and not used |

## 2. Immutable Worksheet and Working Template

| File | Rows | Columns | Labels / decision fields | SHA-256 |
|---|---:|---:|---|---|
| `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` (immutable historical worksheet) | 44 | 15 | 0 labels | `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D` |
| `docs/verifikasi_manual_temuan_live_v7_TEMPLATE_2026-12-30.csv` (working review template) | 44 | 20 | All decision columns blank: `reproduction_result`, `reviewer_decision`, `reviewer_notes`, `reviewer_identity`, `second_reviewer_decision`, `second_reviewer_identity`, `second_review_timestamp`, `final_adjudication`, `adjudicator_identity`, `adjudication_notes` | Working copy; no labels |

The historical worksheet is not edited by Phase 3. A human reviewer must use the working template or a new version and preserve the historical artifact.

## 3. Finding Breakdown

| Dimension | Breakdown |
|---|---|
| Scanner/source | FFuf 31; VulnCore/VulnCore module outputs 7; heuristic-core 5; Loxs-compatible adapter 1 |
| Severity | Informational 27; Low 9; Medium 7; High 1 |
| Scope | In scope 42; out of scope 2 (`COR-84FC60`, `COR-6B1448`) |
| Operational state | Manual review required 24; unvalidated 19; validation error 1 (`COR-20ECFC`) |
| Finding lacking manual evidence | 44/44 have at least one missing-evidence field; 32/44 lack the three core items `raw_response_body`, `raw_response_headers`, and `soft_404_baseline` |
| Caido evidence provenance | `PLACEHOLDER_DEFAULT` 30; `HEURISTIC_PROFILE` 14; actual telemetry 0 |
| Deduplication | 44 unique finding hashes; `is_duplicate=true` 43/44 refers to cross-scan history, not intra-result duplication |

### Missing Evidence Counts

| Missing evidence item | Findings |
|---|---:|
| `raw_response_body` | 34 |
| `raw_response_headers` | 36 |
| `soft_404_baseline` | 32 |
| `raw_set_cookie_header` | 3 |
| `raw_request` | 1 |
| `differential_proof` | 1 |
| `raw_rate_limit_responses` | 1 |
| `sensitive_endpoint_baseline` | 1 |
| `xml_endpoint_proof` | 1 |
| `xxe_payload` | 1 |
| `oob_or_error_evidence` | 1 |
| `payload` | 1 |
| `reflection_context` | 1 |
| `unauthorized_access_proof` | 1 |
| `baseline_authorized_response` | 1 |

### High and Medium Findings Still Open

| ID | Severity | Type | Source | Operational state | Key missing evidence |
|---|---|---|---|---|---|
| `COR-C6200D` | High | SQL injection | Loxs-compatible adapter | `unvalidated` | `raw_request`; `raw_response_body`; `raw_response_headers`; `soft_404_baseline`; `differential_proof` |
| `COR-08B561` | Medium | Directory discovery | FFuf | `unvalidated` | `raw_response_body`; `raw_response_headers`; `soft_404_baseline` |
| `COR-E03F49` | Medium | Directory discovery | FFuf | `unvalidated` | `raw_response_body`; `raw_response_headers`; `soft_404_baseline` |
| `COR-33CF72` | Medium | Clickjacking | heuristic/core | `unvalidated` | `raw_response_headers` |
| `COR-D75479` | Medium | Missing HSTS header | VulnCore module | `unvalidated` | `raw_response_headers` |
| `COR-0274C1` | Medium | Cookie missing Secure | VulnCore module | `unvalidated` | `raw_set_cookie_header` |
| `COR-03A1B6` | Medium | Cookie missing HttpOnly | VulnCore module | `unvalidated` | `raw_set_cookie_header` |

`COR-84FC60` (Medium, reflected-XSS potential on `fonts.googleapis.com`) is out of scope relative to the target host and is not treated as a target vulnerability. `COR-20ECFC` is the single `validation_error`; its missing evidence includes body/header/soft-404 fields.

## 4. Validation Levels and Operational States

Validation status and operational AI-BRAIN status are separate:

- **Validation levels:** `CONFIRMED`, `LIKELY`, `INCONCLUSIVE`, `REJECTED`. All 44 historical findings are `INCONCLUSIVE` (not confirmed, not likely, not rejected).
- **Operational states:** `MANUAL_REVIEW_REQUIRED` (24), `UNVALIDATED` (19), `VALIDATION_ERROR` (1). These are workflow states, not vulnerability conclusions.
- `24 manual review required` must never be rewritten as "24 validated" or "24 true positives".
- RF output is `ADVISORY_ONLY`, not a validator, not ground truth, and not an HTTP metric source.
- OWASP mapping is AI-assisted metadata, not independent validation.

## 5. Readiness Gate

| Gate item | Required evidence | Current status |
|---|---|---|
| Human label for each finding | Reviewer decision from direct evidence, reviewer identity/date | `MISSING` (0/44) |
| Reproduction evidence | Safe, authorized reproduction notes and redacted raw request/response evidence | `MISSING` |
| Second review / adjudication | Independent second reviewer and final decision for disagreements | `NOT_PERFORMED` |
| High-risk finding review | Direct review of `COR-C6200D` with differential proof | `PENDING` |
| Final status update | New artifact built from completed labels; historical artifacts unchanged | `NOT_STARTED` |
| Metrics | Precision/recall/etc. only after labels and audit | `NOT_AVAILABLE` |

**Gate decision:** `HUMAN_GROUND_TRUTH_PENDING`. The 44 findings remain `INCONCLUSIVE`; the dataset is not ready to support validation claims.

## 6. Required Human Procedure

1. Use `docs/verifikasi_manual_temuan_live_v7_TEMPLATE_2026-12-30.csv` or a new copy; do not modify the immutable 26 December worksheet.
2. For each finding, record direct, authorized, non-destructive reproduction evidence, response excerpts with tokens/cookies/credentials redacted, and the missing evidence listed above.
3. Fill reviewer identity, decision (`CONFIRMED`/`LIKELY`/`INCONCLUSIVE`/`REJECTED`), notes, timestamp, second review, and adjudication where required.
4. Prioritize the High SQL-injection finding and the 24 manual-review-required findings, but do not force a decision where evidence is insufficient.
5. Preserve the final labeled artifact with SHA-256 and have a human reviewer audit it before any metric or paper claim is updated.
6. Keep HTTP Phase 10 evaluation separate: the 44 live findings are historical evidence and are not automatically a valid Phase 10 HTTP benchmark dataset.

**Phase 2 status:** `HUMAN_GROUND_TRUTH_PENDING` - no label was fabricated or prefilled by the assistant.
