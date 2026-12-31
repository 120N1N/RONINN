# Phase 5 HTTP Validation Dataset Schema (17 fields) - 30 Dec 2026

**Status dataset:** `NOT_AVAILABLE` (0 labelled human records; no file `human_labeled_http_findings.csv` exists).
**Purpose:** define the minimum pre-registered schema for a future, evidence-backed human-labeled HTTP findings dataset that can feed the independent Phase 10 evaluation.

## 1. Required fields (17)

| # | Field | Type | Allowed values / rule |
|---|---|---|---|
| 1 | `record_id` | string | Unique row identifier, e.g. `HTTPV-0001`. |
| 2 | `finding_id` | string | Source finding identifier (e.g. CORVUS `COR-*`); unique within a dataset version. |
| 3 | `source_dataset` | enum | `HISTORICAL_REAL_EVIDENCE`, `PUBLIC_LICENSED_DATASET`, `AUTHORIZED_LAB_BENCHMARK`, `SYNTHETIC`. |
| 4 | `source_reference` | string | URL/DOI/archive path/citation or internal evidence ID; required for every non-synthetic row. |
| 5 | `source_license` | string | Explicit license/terms or `AUTHOR_PERMISSION_WRITTEN` / `CC-BY-4.0` etc.; `UNKNOWN` is not acceptable for real-world ground truth. |
| 6 | `vulnerability_type` | string | Normalized type (e.g. `sql_injection`, `xss`, `security_misconfiguration`). |
| 7 | `endpoint_context` | string | Method + redacted path/parameter context (target host may be redacted; scope must be clear). |
| 8 | `request_evidence` | string | Verbatim request (redacted secrets) or evidence reference; non-empty for real/lab rows. |
| 9 | `response_evidence` | string | Verbatim response or evidence reference (status, headers, body excerpt); non-empty for real/lab rows. |
| 10 | `evidence_reference` | string | Path/URL/hash of the stored evidence artifact. |
| 11 | `validation_method` | string | How the label was established (manual reproduction, differential test, code review, lab exploit, etc.). |
| 12 | `reviewer_a_label` | enum | `TRUE_POSITIVE`, `FALSE_POSITIVE`, `UNCERTAIN`, `EXCLUDED`; blank forbidden for a labelled record. |
| 13 | `reviewer_b_label` | enum | Same enum; required independently of Reviewer A. |
| 14 | `adjudication_label` | enum | `TRUE_POSITIVE`, `FALSE_POSITIVE`, `UNCERTAIN`, `EXCLUDED`; required; must equal consensus of reviewers or record adjudicator decision. |
| 15 | `split_group` | string | Group key (e.g. host+path family) to prevent the same finding/evidence appearing across train/test/dev splits. |
| 16 | `dataset_version` | string | Immutable dataset version tag (e.g. `http-human-v1`). |
| 17 | `provenance_status` | enum | `VERIFIED`, `PARTIALLY_VERIFIED`, `UNVERIFIED`, `SYNTHETIC_NOT_GROUND_TRUTH`. |

## 2. Separation rules

1. **Historical real evidence** (`HISTORICAL_REAL_EVIDENCE`): only if raw request/response evidence exists and provenance/license is documented. The existing v7 44 findings have NO raw HTTP request/response and NO human labels, so they cannot populate this category as ground truth.
2. **Public licensed dataset** (`PUBLIC_LICENSED_DATASET`): only with explicit license and source reference.
3. **Authorized lab benchmark** (`AUTHORIZED_LAB_BENCHMARK`): only with documented authorization for the lab target and reproducible setup.
4. **Synthetic** (`SYNTHETIC`): must carry `provenance_status=SYNTHETIC_NOT_GROUND_TRUTH`; it may only test the harness (unit fixture) and must never be reported as real-world ground truth or field performance.

## 3. Eligibility gates for Phase 10 (all must hold)

- Evidence-based labels (raw evidence present; not severity/scanner-name/RF prediction).
- Provenance and license documented.
- No duplicate `finding_id`/evidence across `split_group`; no cross-split leakage (enforced by `scripts/validate_http_dataset_phase5.py`).
- Dataset reproducible (versioned, hash recorded).
- If any gate fails, Phase 10 stays `NOT_AVAILABLE` with `metrics: null` and RF stays `ADVISORY_ONLY`.

## 4. Current state

- `TEMPLATE_phase5_human_labeled_http_findings.csv` contains the 17-column header and 0 data rows.
- `phase5_dataset_inventory.json` records the inventory (0 rows, status `NOT_AVAILABLE`, metrics `null`).
- `human_labeled_http_findings.csv` is intentionally NOT created: creating it with synthetic/unlabeled data would violate the gates.
- Legacy 14-column harness template (`TEMPLATE_human_labeled_http_findings.csv`) is kept unchanged for the existing evaluator; the 17-field Phase 5 schema is a superset/parallel definition.
