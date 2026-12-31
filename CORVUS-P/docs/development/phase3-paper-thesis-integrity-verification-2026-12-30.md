# Phase 3 - Paper and Thesis Integrity Verification (Phase 10)

**Date:** 30 December 2026  
**Canonical source:** `docs/development/canonical-metrics-2026-12-30.json`  
**Result:** `NUMERIC/STRUCTURAL INTEGRITY VERIFIED - OPEN EVIDENTIAL CLAIM EXCEPTION`

## 1. Integrity Scope

1. Recomputed and compared primary artifact hashes against the canonical metrics JSON and Phase 2 manifest.
2. Re-ran the automated cross-document consistency scanner after the Phase 3 documents were created.
3. Re-checked the English and Indonesian conference papers for pages, citations, tables, figures, body text, metadata, comments, tracked changes, and author/venue terms.
4. Carried forward Phase 2 QA results for the 27-section readiness report, Audit Report, Validation Report, thesis, and logs.
5. Checked the remaining evidential claims that could affect scientific integrity.

## 2. Canonical Numbers and Claim Boundaries

| Claim | Verified canonical state | Integrity result |
|---|---|---|
| Backend tests | 120 passed, 0 failed, 1 warning | `VERIFIED`; Phase 3 regression log shows 120 passed |
| Frontend build | 120 passed does not imply build; build is separately verified | `VERIFIED`; Phase 3 build log shows 1507 modules |
| Live v7 findings | 44 final findings; 44/44 `INCONCLUSIVE` | `VERIFIED`; not 44 confirmed vulnerabilities |
| Operational AI-BRAIN summary | 0 validated; 24 manual review required; 19 unvalidated; 1 validation error | `VERIFIED`; 24 is not 24 validated |
| High SQL injection `COR-C6200D` | `INCONCLUSIVE` | `VERIFIED`; not claimed as confirmed |
| RF role | `ADVISORY_ONLY`; not validator; not HTTP ground truth | `VERIFIED` |
| DiverseVul/RF metrics | accuracy 0.58658981225132; precision 0.07216344930381358; recall 0.523884930060702; F1 0.12685327198364008; FPR 0.4095971754132563; majority baseline 0.9427 | `VERIFIED` as source-domain evaluation only |
| DS-05 92.80% claim | Withdrawn | `VERIFIED` as withdrawn; must not be presented as result |
| HTTP Phase 10 metrics | `null` / `NOT_AVAILABLE` | `VERIFIED`; no HTTP metric |
| Historical 100-finding benchmark | `HISTORICAL_ILLUSTRATIVE` (38 valid / 62 false positive) | `VERIFIED`; not field performance |
| OWASP AI-assisted mapping | Metadata only, not independent validation | `VERIFIED` |
| Ground truth | 0 labels; 44/44 unverified | `VERIFIED`; `HUMAN_GROUND_TRUTH_PENDING` |
| Q12 Turnitin | `NOT AVAILABLE - INTENTIONALLY DEFERRED` | `VERIFIED` as excluded from Phase 3 |
| Q14 prior publication | `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING` | `VERIFIED` as unresolved |

## 3. Paper Verification

| Item | English | Indonesian |
|---|---|---|
| DOCX SHA-256 | `60ABE9D83C7D2AE792220E7F5E7868C890EAB9528D05B9C23A6875DA4E4B7020` | `9A6A308B8F152D8C1BA43F1A4648903E703402CB95476212B89910A53B9A0B39` |
| PDF SHA-256 | `17CC441D3522F177F48AFC837B3AABC90DB45468466135E93FE0AEBD4829450A` | `592B17080EA1C861464610ACD84585F9CAF6D83EEF702976AC440921B59A5042` |
| Hash vs canonical | Match | Match |
| Pages / empty | 6 / 0 | 6 / 0 |
| Paragraphs / tables / figures | 100 / 3 / 3 | 100 / 3 / 3 |
| Citations | 30 unique, [1]-[30] | 30 unique, [1]-[30] |
| Target/venue in body | 0 / 0 | 0 / 0 |
| Comments / tracked changes | None / 0 | None / 0 |
| ORCID | None | None |
| Metadata `subject` | Contains `ICSINTEXA 2027` | Contains `ICSINTEXA 2027` |
| Written-authorization statement | Present, not independently verified | Present, not independently verified |

Both papers are structurally and numerically consistent with canonical metrics. They still contain the unverified written-authorization statement and venue-name metadata, so their structural integrity is not a submission-readiness pass.

## 4. Thesis, Audit Report, and Validation Report

| Artifact | Hash matches canonical | Recorded structure | Status |
|---|---|---|---|
| `TA DARREL .docx` | Yes | 676 paragraphs, 34 tables, 16 inline shapes | `VERIFIED` for numeric/structural integrity; supervisor approval outside scope |
| `TA DARREL .pdf` | Yes | 106 pages, 0 empty pages | `VERIFIED` |
| `Audit_Klarifikasi_15_Pertanyaan.docx/.pdf` | Yes | 6 PDF pages; 57 paragraphs; 9 tables; 11 VERIFIED / 3 PARTIALLY VERIFIED questions | `VERIFIED` per Phase 2 QA |
| `Validation_Report.docx/.pdf` | Yes | 5 PDF pages; 57 paragraphs; 11 tables; 44/44 INCONCLUSIVE; ADVISORY_ONLY; HTTP NOT_AVAILABLE | `VERIFIED` per Phase 2 QA |

The thesis contains the same unresolved written-authorization claim that is flagged in the paper/authorization audit. The thesis's supervisor approval is explicitly outside the assistant's verification scope.

## 5. Consistency Scanner Result

Phase 3 re-ran:

```powershell
python scripts/check_document_consistency_2026-12-30.py
```

Result: **`TOTAL PASS=67 FAIL=0 WARN=2`** (exit code 0), log `output/work_files/_consistency_check_2026-12-30_phase3.log`.

The two warnings are expected: `findings.json` and `scan.json` are verified through the full manifest rather than re-hashed inside this scanner. Both hashes matched in Phase 0.

## 6. Open Evidential Exception

| Exception | Status | Effect |
|---|---|---|
| Written authorization claim in paper/thesis | `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND`; scope contradiction open | Must be supported by a verified letter or corrected in a new controlled document version before submission |
| Q14 thesis prior-publication eligibility | `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`; email not sent | Submission risk remains open |
| ORCID/co-author emails/approvals | `PARTIALLY VERIFIED` / `NOT_FOUND` | Administrative evidence incomplete |
| PDF metadata subject contains venue name | Open metadata choice | Clean before official conversion if desired; would create a new hash |

## 7. Status

**Phase 10 result:** `PASS for numeric, hash, structural, and claim-boundary consistency` with **one material evidential exception** (`written authorization`) and the documented administrative/metadata open items. No claim of scientific completion or submission readiness is made.
