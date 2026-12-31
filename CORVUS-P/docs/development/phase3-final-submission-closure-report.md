# CORVUS Phase 3 Final Submission Closure Report

**Date:** 30 December 2026  
**Scope:** Phases 0-14 closure audit, package refresh, integrity and regression verification, and final readiness decision.  
**Overall status:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`

## 1. Executive Summary

Phase 3 verified the Phase 2 baseline, re-audited Q1, Q13, Q14, the 44-finding human-validation gate, the HTTP Phase 10 experiment, official venue policies, author administrative evidence, written target authorization, local PDF preflight, and EDAS readiness. It also rebuilt the archive package in the requested Phase 3 folder structure and re-ran software, consistency, secret-scan, and package QA.

No new vulnerability was confirmed. The historical live v7 findings remain **44/44 `INCONCLUSIVE`**; the immutable manual worksheet has **0 labels**; the HTTP Phase 10 dataset is absent and its metrics remain **`null`/`NOT_AVAILABLE`**; RF remains **`ADVISORY_ONLY`**. The overall status remains **`NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`** because author-administrative, written-authorization, ground-truth, PDF eXpress, and EDAS requirements are not closed.

Two readiness decisions are kept separate:

| Assessment | Decision |
|---|---|
| Technical and Research Readiness | `PARTIALLY VERIFIED - TECHNICAL BASELINE VERIFIED; HUMAN/HTTP RESEARCH VALIDATION PENDING` |
| Submission and Author Readiness | `NOT READY - AUTHOR ACTION REQUIRED` |

Q12 Turnitin remains `NOT AVAILABLE - INTENTIONALLY DEFERRED`; Q14 remains `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`; the Q14 email remains `AUTHOR ACTION REQUIRED - EMAIL NOT SENT`.

## 2. Baseline Verification

Phase 0 parsed and recomputed all **395 entries** in `_manifest_hash_2026-12-26.txt`: **395 OK, 0 MISSING, 0 mismatched**. All primary hashes matched canonical: TA DOCX `76925244...73CB1` / PDF `9EB6958C...6B9`; English paper DOCX `60ABE9D8...7020` / PDF `17CC441D...450A`; Indonesian paper DOCX `9A6A308B...0B39` / PDF `592B1708...5042`; Audit and Validation Report hashes; DS5 model `A9C8DC01...36D1` (6,441,161 bytes); immutable worksheet `590DA86C...A3D`; v7 `findings.json` `A11AFD35...972F` and `scan.json` `5403FFB2...856C`. The Phase 2 package had 37 files in the old folder names and a README hash of `6E80DE66...BAFE`. The Phase 2 test/QA/consistency/secret-scan baseline was captured in `phase3-baseline-verification-2026-12-30.md`; no Phase 3 edits existed at that snapshot.

## 3. Q1 Resolution

**Status remains `PARTIALLY VERIFIED`.** The original requirement is "Email dan ORCID penulis yang sah untuk blok Author." The corresponding email `darrelkhayru@student.telkomuniversity.ac.id` appears in both papers, but ownership/activity has not been independently verified. No ORCID appears in either paper (pattern search returned 0 matches in DOCX/PDF and builder files), and co-author email addresses are not printed. Missing evidence: verified email ownership/activity, ORCID if intended, and co-author emails if required by EDAS. No ORCID or email was invented.

## 4. Q13 Resolution

**Status remains `PARTIALLY VERIFIED`.** The original requirement is "Kepengarangan, kontribusi, corresponding author, dan persetujuan pembimbing." The papers list Darrel Khayru Adityansah, Rakhmad Maulidi, and Dedi Agung Prabowo in that order, with Darrel labeled corresponding author and the Telkom University Purwokerto affiliation. No contribution statement, written co-author approval, or supervisor/thesis approval was found in the accessible repository. Missing evidence: written approvals from all authors and the supervisor, a contribution record, corresponding-author acceptance, and affiliation verification.

## 5. Q14 Resolution

**Status remains `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`.** On 30 December 2026 the official ICSINTEXA site (`https://icsintexa.uniba-bpn.ac.id/`) was re-verified: papers must be original, unpublished, in English, use the IEEE template, be at most 6 pages, have similarity not exceeding 30%, and be submitted through EDAS (`N35125`) with final conversion via IEEE PDF eXpress (`73781X`). No explicit clause about an unpublished institutional thesis/Tugas Akhir was found. IEEE policy pages checked did not supply a thesis-specific answer. The four-question draft email to `icsintexa@uniba-bpn.ac.id` is ready at `author-action-q14-organizer-email-2026-12-30.md` but has **not been sent**: `AUTHOR ACTION REQUIRED - EMAIL NOT SENT`. Q14 cannot be promoted without the organizer's written reply.

## 6. Ground Truth

**Status: `HUMAN_GROUND_TRUTH_PENDING`; labels `NOT_AVAILABLE`.** The immutable worksheet `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` has 44 rows, 15 columns, and 0 labels (SHA-256 `590DA86C...A3D`). The working template has 44 rows, 20 columns, and all decision fields blank. Reconciliation confirms 44/44 `INCONCLUSIVE` (CONFIRMED 0, LIKELY 0, REJECTED 0), operational states `manual_review_required` 24, `unvalidated` 19, `validation_error` 1 (`COR-20ECFC`), and scope `IN_SCOPE` 42 / `OUT_OF_SCOPE` 2 (`COR-84FC60`, `COR-6B1448`). Severity is Informational 27, Low 9, Medium 7, High 1. The High SQL-injection finding `COR-C6200D` remains `INCONCLUSIVE`. Evidence provenance is `PLACEHOLDER_DEFAULT` 30 and `HEURISTIC_PROFILE` 14; telemetry has 0 ACTUAL records. This is not 44 confirmed vulnerabilities, and 24 manual-review-required is not 24 validated. No accuracy/precision/recall is computed from these findings.

## 7. HTTP Phase 10

**Status: `NOT_AVAILABLE`; metrics `null`.** `python scripts/evaluate_http_validation_experiment.py` returned exit code 2 with `reason: human_labeled_dataset_file_not_found`, `metrics: null`. The required `experiments/http_validation/human_labeled_http_findings.csv` does not exist. The harness enforces 14 required columns, human-only label provenance, valid enums, no duplicate IDs, no AI reviewer/provenance, and no RF predictor/ground-truth fields; CORVUS maps `CONFIRMED` positive, `REJECTED` negative, `LIKELY`/`INCONCLUSIVE` abstain; baseline is paired on the CORVUS-decided subset, with coverage reported. Six Phase 10 unit tests passed in 0.09s using synthetic fixtures only. HTTP metrics remain `null`/`NOT_AVAILABLE`; no field claim is made.

## 8. RF Advisory

**Status: `ADVISORY_ONLY`.** RF is not a validator, not HTTP ground truth, and not an experimental predictor. The saved 14-feature model is linked to DiverseVul (330,492 rows; 264,393 train / 66,099 test) and is evaluated only as a source-domain C/C++ classification artifact: accuracy 0.58658981225132, precision 0.07216344930381358, recall 0.523884930060702, F1 0.12685327198364008, FPR 0.4095971754132563 (TN 36,788; FP 25,522; FN 1,804; TP 1,985), below the 0.9427 majority baseline. The legacy composite formula silently forced 44/44 `predicted_class="False Positive"` (single-tool ceiling 0.66 vs threshold 0.70), while raw argmax marked 35/44 class 1; both are legacy diagnostics, not validation statuses. The DS-05 92.80% claim is withdrawn; the historical 100-finding benchmark is `HISTORICAL_ILLUSTRATIVE`; OWASP mapping is AI-assisted metadata, not independent validation.

## 9. Author Identity

**Status: `AUTHOR ACTION REQUIRED - AUTHOR ADMINISTRATIVE EVIDENCE INCOMPLETE`.** Names, order, affiliation, and corresponding-author label are printed in the papers, but official identity/affiliation records were not available for verification. The corresponding email is printed; co-author emails are `[AUTHOR TO CONFIRM]`; ORCID is `NOT_AVAILABLE` and absent from all paper files; no hidden placeholder ORCID was inserted. Q1 remains `PARTIALLY VERIFIED`.

## 10. Co-Author Approval

**Status: `NOT_FOUND` / `AUTHOR ACTION REQUIRED`.** No written co-author approval, contribution statement, corresponding-author acceptance, or supervisor/thesis approval exists in the accessible repository. The checklist in `phase3-author-identity-and-approval-2026-12-30.md` must be completed and the written records retained before Q13 can change. Q13 remains `PARTIALLY VERIFIED`.

## 11. Publication Declarations

**Status: `DRAFT - AUTHOR CONFIRMATION REQUIRED`.** The declaration worksheet and draft text blocks in `phase3-publication-declarations-draft-2026-12-30.md` deliberately contain placeholders. COI, ethical approval, funding, AI-use disclosure, data availability, code/license, authorship, and originality/prior-publication positions are `PENDING` or `NOT_FOUND`. No declaration was asserted as fact. These must be completed truthfully by the authors before EDAS submission.

## 12. Written Authorization

**Status: `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND`.** The only authorization file in the accessible repository is `docs/authorizations/USER_ATTESTATION_2026-12-26.md`, which records oral permission from staff/manager of PT Bakrie Pipe Industries and says a written letter was still in process. No letter or permission email was found. The attestation says only non-intrusive baseline work was performed and that SQLMap, Dalfox, FFuf, Nuclei, and parameter fuzzing were not run, but `docs/TARGET_AUTHORIZATION.md` records an active scan on 26 December 2026 (scan `57a83320-32a6-4375-9338-8aad5a2a303c`, 494.833 s, 44 scanner findings) and archived live v7 used the five-scanner pipeline. This scope contradiction is open. The paper/thesis statement that written authorization was granted and is held by the author is **not verified**. The author must provide a verifiable letter and reconcile scope, or correct the manuscript/thesis through a new controlled version. No authorization was fabricated.

## 13. PDF Preflight

Local preflight of both papers passed structural checks: 6 pages each (within the 6-page limit), 0 empty pages, A4 595.32 x 841.92 pt, all listed font streams embedded (>0 bytes; Times New Roman/Arial subset fonts), 0 text blocks outside the page box, 0 annotations, 0 comments parts, 0 tracked insertions/deletions, 0 hidden text, 3 tables, 3 images (~199-200 dpi effective), 100 paragraphs, and citations [1]-[30] all present. No target or venue name appears in the body. Open issues remain: the unverified written-authorization statement; PDF/DOCX `subject` metadata containing the venue name; no ORCID; human visual inspection still required. Local preflight is **not** an official PDF eXpress pass.

## 14. PDF eXpress

**Status: `NOT_EXECUTED`; official result `NOT_AVAILABLE`.** Conference ID `73781X` is verified from the official venue homepage. No PDF eXpress login, upload, conversion, or compliance check was performed, and no PASS is claimed. The author must resolve content/metadata issues, run the final English manuscript through IEEE PDF eXpress with ID `73781X`, and save the official passed PDF/report before EDAS upload. The Indonesian PDF is a reference translation, not the English submission manuscript.

## 15. EDAS Readiness

**Status: `NOT_EXECUTED`; EDAS record `NOT_VERIFIED`.** An unauthenticated request to `https://edas.info/N35125` returned a 260-byte JavaScript redirect to the login page (`No cookie set`), so EDAS-specific paper type/track/fields could not be verified. The venue homepage was verified on 30 December 2026: full paper deadline 15 January 2027, acceptance 15 February 2027, registration 1 March 2027, camera-ready 10 March 2027, conference 14-15 April 2027, 6-page limit, English, IEEE template, similarity <=30%. Metadata draft: exact English title, three authors in order, Darrel corresponding, affiliation, email, five keywords, abstract copied verbatim from the paper. No login, upload, submission ID, receipt, copyright form, payment, or registration exists.

## 16. Paper Integrity

**Status: `PASS for numeric/hash/structural/claim-boundary consistency; open evidential exception`.** All four paper hashes match canonical; 6 pages each, 30 references, 3 tables, 3 figures, 100 paragraphs; body contains no venue/target name; comments/tracked changes absent; required status and claim boundaries (44/44 INCONCLUSIVE, `ADVISORY_ONLY`, HTTP `NOT_AVAILABLE`, 92.80% withdrawn, benchmark historical) are present. Phase 3 re-ran the consistency scanner: `PASS=67 FAIL=0 WARN=2` (two expected warnings for raw v7 findings/scan verified via manifest). The unverified written-authorization statement and metadata/ORCID notes remain open, so paper integrity is not submission readiness.

## 17. Thesis Integrity

**Status: `VERIFIED for numeric/structural/canonical consistency; supervisor approval outside scope`.** `TA DARREL .docx` SHA-256 `76925244...73CB1` (1,181,813 bytes; 676 paragraphs, 34 tables, 16 inline shapes) and PDF `9EB6958C...6B9` (1,693,842 bytes; 106 pages, 0 empty) match canonical. The thesis is synchronized to final evidence, including 120 tests and 44/44 INCONCLUSIVE. Supervisor approval is not verifiable from the accessible repository. The written-authorization statement in the thesis shares the open evidence issue recorded in Section 12.

## 18. Software Regression

**Status: `PASSED - NO APPLICATION CODE CHANGES`.** Phase 3 added documents/tooling only. Backend suite: 120 passed, 1 warning in 31.26s (exit 0; warning `StarletteDeprecationWarning`); Phase 10 specific: 6 passed in 0.09s; frontend production build: 1507 modules transformed, built in 3.68s (exit 0; Browserslist data-age warning only). Consistency scanner: PASS=67 FAIL=0 WARN=2. Secret scan: 599 text files, 1 `.env` excluded unread, 9 pattern hits (7 synthetic test fixtures + 2 documentation pattern-description lines), 0 real credentials. Logs are under `output/work_files/*_2026-12-30_phase3.log`. No external scan, destructive test, retraining, commit, or push occurred.

## 19. Manifest Verification

The manifest generator `_manifest_refresh_2026-12-26.py` was extended for Phase 3 documents, logs, backups, new package structure, and QA artifacts, then run and independently re-parsed. Final result: **`TOTAL_ENTRIES=483  OK=483  MISSING=0`**, with 0 hash/size mismatches across every parsed entry. The manifest includes the Phase 2 baseline backups (`pre_phase3_package_backup_2026-12-30`, `pre_phase3_qa_backup_2026-12-30`), all Phase 3 docs, QA logs/scripts, and every file in the new package. Actual footer and hash are in `output/work_files/_manifest_hash_2026-12-26.txt`.

## 20. Submission Package

The package `D:\jurnal\conference\output\final_submission` was rebuilt with exactly the requested folders: `01_Thesis`, `02_Conference_English`, `03_Conference_Indonesian`, `04_Audit_Report`, `05_Validation_Report`, `06_Administrative`, `07_Research_Evidence`, `08_Quality_Assurance`. It contains **63 files** (including `FINAL_SUBMISSION_README.md`); the README hash table was generated from copied files. Copies of the thesis, papers, Audit Report, and Validation Report match canonical hashes; Phase 3 docs are in the administrative/research/QA folders. Old Phase 2 folders are absent from the new package and preserved only in the backup. No `.env`, database, model, dataset, raw v7 findings/scan, worksheet CSV, old drafts, or zero-byte files are included. The package is a working archive, not an authorization to submit.

## 21. Turnitin Exclusion

**Q12:** `NOT AVAILABLE - INTENTIONALLY DEFERRED`. Turnitin was not run, no similarity score is claimed, and the gate record is `EXCLUDED`. The official venue requires similarity not to exceed 30% and final similarity below 30%; the author remains responsible for obtaining an official similarity report and storing it. The exclusion checklist is `turnitin-exclusion-checklist-2026-12-30.md`. Q12 is not counted as passed.

## 22. Remaining Blockers

| # | Blocker | Status | Owner | Evidence needed to close |
|---:|---|---|---|---|
| 1 | Q12 Turnitin/similarity | `NOT AVAILABLE - INTENTIONALLY DEFERRED` | Author | Official Turnitin report showing compliance; intentionally excluded from Phase 3 |
| 2 | Q14 prior publication | `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING` | Author + organizer | Sent email proof + official organizer reply |
| 3 | Human ground truth 44 v7 findings | `HUMAN_GROUND_TRUTH_PENDING` | Human reviewer(s) | Completed labels/evidence, second review/adjudication, audited new artifact |
| 4 | HTTP Phase 10 dataset | `NOT_AVAILABLE` | Author/human reviewers | Independent human-labeled HTTP dataset and audited evaluation; metrics currently null |
| 5 | Author identity/ORCID/email verification | `PARTIALLY VERIFIED` | Authors | Verified corresponding email, ORCID if used, affiliation/identity confirmation |
| 6 | Co-author/supervisor approvals and contributions | `PARTIALLY VERIFIED` / `NOT_FOUND` | Authors + supervisor | Written approvals, contribution record, corresponding-author acceptance |
| 7 | Publication declarations | `DRAFT - AUTHOR CONFIRMATION REQUIRED` | Authors | Confirmed COI, ethics, funding, AI-use, data availability, code/license statements |
| 8 | Written target authorization | `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND` | Author + target organization | Verifiable letter/email and scope reconciliation, or corrected manuscript/thesis claim |
| 9 | PDF metadata/ORCID/content issues | `OPEN` | Authors | Resolve authorization claim; decide metadata cleanup; supply ORCID if required; rebuild/re-hash if changed |
| 10 | IEEE PDF eXpress `73781X` | `NOT_EXECUTED` | Author | Official PDF eXpress passed PDF and report |
| 11 | EDAS `N35125` submission | `NOT_EXECUTED` / `NOT_VERIFIED` | Author | Logged-in verification, submission ID/receipt; no payment/copyright until required |

Q12 is the one requirement intentionally deferred; all other rows remain actionable submission blockers.

## 23. Evidence Index

| Evidence | Path / reference |
|---|---|
| Phase 0 baseline | `docs/development/phase3-baseline-verification-2026-12-30.md` |
| Q1/Q13 reassessment | `docs/development/phase3-q1-q13-reassessment-2026-12-30.md` |
| Human validation readiness | `docs/development/phase3-human-validation-readiness-2026-12-30.md` |
| Phase 10 status | `docs/development/phase3-phase-10-http-experiment-status-2026-12-30.md` |
| Official policy verification | `docs/development/phase3-official-policy-verification-2026-12-30.md` |
| Author identity/approval | `docs/development/phase3-author-identity-and-approval-2026-12-30.md` |
| Declarations draft | `docs/development/phase3-publication-declarations-draft-2026-12-30.md` |
| Written-authorization audit | `docs/development/phase3-written-authorization-audit-2026-12-30.md` |
| PDF eXpress readiness | `docs/development/pdf-express-readiness-2026-12-30.md` |
| EDAS readiness | `docs/development/edas-submission-readiness-2026-12-30.md` |
| Paper/thesis integrity | `docs/development/phase3-paper-thesis-integrity-verification-2026-12-30.md` |
| Software regression | `docs/development/phase3-software-regression-verification-2026-12-30.md` |
| Package verification | `docs/development/phase3-submission-package-verification-2026-12-30.md` |
| Phase 3 QA report/log | `docs/development/phase3-qa-report-2026-12-30.md`; `output/work_files/_qa_phase3_closure_2026-12-30.log` |
| Phase 3 regression logs | `output/work_files/_corvus_pytest_2026-12-30_phase3.log`; `_corvus_frontend_build_2026-12-30_phase3.log`; `_consistency_check_2026-12-30_phase3.log`; `_secret_scan_2026-12-30_phase3.log` |
| Manifest | `output/work_files/_manifest_hash_2026-12-26.txt` |
| Canonical metrics | `docs/development/canonical-metrics-2026-12-30.json` |
| Package | `output/final_submission/` with README |
| Immutable artifacts | `models/rf_ds5_est100.pkl`; `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv`; v7 `findings.json`/`scan.json` |
| Official sources checked | `https://icsintexa.uniba-bpn.ac.id/`; `/contact/`; `/important-dates/`; `/registration/`; `https://edas.info/N35125` (login redirect); `https://ieee-pdf-express.org/`; IEEE author-policy URLs in the Phase 4 report |

## 24. Final Readiness Decision

**Overall decision: `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`.**

| Gate | Status |
|---|---|
| Technical software regression | `PASSED` |
| Canonical numeric/structure/hash consistency | `VERIFIED` |
| Paper/thesis evidential claim integrity | `OPEN - written authorization not verified` |
| Human ground truth / HTTP metrics | `PENDING / NOT_AVAILABLE` |
| Author identity, approvals, declarations | `AUTHOR ACTION REQUIRED` |
| Written target authorization | `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND` |
| PDF eXpress / EDAS | `NOT_EXECUTED` |
| Q14 organizer confirmation | `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING` |
| Q12 Turnitin | `EXCLUDED` (`NOT AVAILABLE - INTENTIONALLY DEFERRED`) |

`READY` is not declared. The technical baseline is reproducible, but mandatory author and external requirements other than Turnitin remain unresolved. Q12 is the sole requirement intentionally excluded from Phase 3.
