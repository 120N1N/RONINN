# Phase 3 - Baseline Verification (Phase 0)

**Date:** 30 December 2026  
**Scope:** Read-only verification of the Phase 2 final baseline before any Phase 3 document, package, worklog, or manifest edit.  
**Baseline status:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`  
**Q12 (Turnitin/similarity):** `NOT AVAILABLE - INTENTIONALLY DEFERRED`  
**Q14 (prior publication):** `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`

## 1. Verification Method

1. Parsed every SHA-256 row in `D:\jurnal\conference\output\work_files\_manifest_hash_2026-12-26.txt` and recomputed the digest and byte size from the file on disk.
2. Recomputed SHA-256 and byte size for the primary thesis, paper, report, model, worksheet, raw v7 findings/scan, baseline report/worklog, package README, manifest, QA script, and QA/consistency/secret-scan logs.
3. Counted files and folders in `D:\jurnal\conference\output\final_submission` as it existed at the Phase 2 baseline.
4. Read the existing Phase 2 execution logs, QA log, consistency log, and secret-scan log without modifying them.
5. Checked the two final conference PDFs for page count, page size, empty pages, embedded font bytes, page bounds, annotations, document structure, citation range, and metadata.

No Phase 3 files had been written when this baseline snapshot was captured. No application code, historical dataset, model, worksheet, official IEEE template, or Phase 2 artifact was modified by this verification.

## 2. Manifest Result at Baseline

`_manifest_hash_2026-12-26.txt` contained **395 entries**:

| Metric | Result |
|---|---:|
| Entries parsed | 395 |
| SHA-256 and size matched | 395 |
| Missing files | 0 |
| Mismatched files | 0 |
| Manifest footer | `TOTAL_ENTRIES=395  OK=395  MISSING=0` |
| Manifest size | 67,768 bytes |
| Manifest SHA-256 | `8CF3E91D3789D4E1B3991B6602B53616EC301FC4A10BE0612148D7CDE19E338C` |

## 3. Primary Artifact Hashes at Baseline

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `TA DARREL .docx` | 1,181,813 | `769252444F12D73C69BE78818E4F500D8543397ABDE62A1040EE698255E73CB1` |
| `TA DARREL .pdf` | 1,693,842 | `9EB6958C8611C2A1FB48C7D2D1B4968B56C1872716A472921656A2F2FFF166B9` |
| TA pre-final backup DOCX | 1,065,216 | `380F355D900FF16A4CF817D12EAD0642F09207D33797A1FB93459EDE72790C40` |
| `draft_conference_english.docx` | 268,868 | `60ABE9D83C7D2AE792220E7F5E7868C890EAB9528D05B9C23A6875DA4E4B7020` |
| `draft_conference_english.pdf` | 366,648 | `17CC441D3522F177F48AFC837B3AABC90DB45468466135E93FE0AEBD4829450A` |
| `draft_conference_indo.docx` | 265,031 | `9A6A308B8F152D8C1BA43F1A4648903E703402CB95476212B89910A53B9A0B39` |
| `draft_conference_indo.pdf` | 363,192 | `592B17080EA1C861464610ACD84585F9CAF6D83EEF702976AC440921B59A5042` |
| `Audit_Klarifikasi_15_Pertanyaan.docx` | 47,899 | `48BD7FF97825E7517B23FA8A8DFABBB487DEB785EF93F36537286B3239EDC95E` |
| `Audit_Klarifikasi_15_Pertanyaan.pdf` | 390,213 | `5E1B1741269DD95084CECED79BA880C592F5A62387D7B404C3D972DEA8E8811B` |
| `Validation_Report.docx` | 47,137 | `ABDD1B44B23C271ADBDCB4BCBBBDADAA583E2256F614AF3ABABC9864DD5E90CE` |
| `Validation_Report.pdf` | 345,970 | `DD991819D25CD1C5C8321687906BF4612A26681F0F71198E8F9D40ACEE6741FB` |
| `models/rf_ds5_est100.pkl` | 6,441,161 | `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1` |
| Immutable manual worksheet CSV | 16,322 | `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D` |
| Live v7 `findings.json` | 203,083 | `A11AFD359BE2C11CD77AC9C4A3699E1A9815B430A0EBED47E8E12C4AAC27972F` |
| Live v7 `scan.json` | 230,814 | `5403FFB2A862F0AECA6055D2344ED9674E2E2AC99E4B4FEF918150850943856C` |
| `FINAL_SUBMISSION_README.md` (Phase 2 package) | 10,311 | `6E80DE669EF6656D3A54EF91A569E0C3E035EB05A5666C3D573D22A50A28BAFE` |

All primary artifacts matched the Phase 2 canonical record.

## 4. Baseline Documentation and QA Evidence

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `final-project-readiness-report.md` | 22,797 | `095DC4AFFE7E471EA32E4A5965F8D323ED79A126191FB00D092BCFE360839F17` |
| `_project_work_2026-12-30.md` | 10,786 | `7FB5712512F738C851F987EF5A330C732E81B1FAB184C7A4DCD0F644AA9F9CAA` |
| `_qa_final_docs_2026-12-30.py` | 18,624 | `4303AF9FED47E99758003DD0BA455076A5F0DEB2742D26A5DA2AFC974B5575BE` |
| `_qa_final_docs_2026-12-30.log` | 6,661 | `EFA890302128E5B26C16F9DC6A9BF001B821C9DE74F60D70F79DD0CB52390C3F` |
| `_consistency_check_2026-12-30.log` | 4,377 | `7EA0C4ECBCF2FDE82BA7D480818FE378972D8AC231A97B0945537F2720BC8064` |
| `_secret_scan_2026-12-30.log` | 884 | `2D588E633E79004E9CE0BCE8F3EA89987872EE487228152491F9CB8C668BBB7C` |

Recorded Phase 2 execution baseline:

| Check | Recorded result | Evidence |
|---|---|---|
| Backend tests | `120 passed, 1 warning in 30.44s`; 0 failed | `_corvus_pytest_2026-12-30_final.log` |
| Frontend build | 1,507 modules transformed; built in 4.79s; Browserslist warning only | `_corvus_frontend_build_2026-12-30.log` |
| Consistency scanner | `TOTAL PASS=67 FAIL=0 WARN=2` | `_consistency_check_2026-12-30.log` |
| Document QA | `TOTAL PASS=153 FAIL=0` (expected Phase 2 package folder names) | `_qa_final_docs_2026-12-30.log` |
| Secret scan | 585 text files scanned; 1 `.env` excluded unread; 7 pattern hits in synthetic test fixtures; 0 real credentials | `_secret_scan_2026-12-30.log` |
| Test files | 19 `tests/test_*.py` files | repository listing |

## 5. Baseline Document Structure

| Document | Pages | Empty pages | Structure / notes |
|---|---:|---:|---|
| `TA DARREL .pdf` | 106 | 0 | 676 paragraphs, 34 tables, 16 inline shapes per Phase 2 report |
| `draft_conference_english.pdf` | 6 | 0 | A4 595.32 x 841.92 pt; 100 paragraphs, 3 tables, 3 images; refs [1]-[30] |
| `draft_conference_indo.pdf` | 6 | 0 | A4 595.32 x 841.92 pt; 100 paragraphs, 3 tables, 3 images; refs [1]-[30] |
| `Audit_Klarifikasi_15_Pertanyaan.pdf` | 6 | 0 | Phase 2 report records 57 paragraphs and 9 tables |
| `Validation_Report.pdf` | 5 | 0 | Phase 2 report records 57 paragraphs and 11 tables |

Both conference PDFs had embedded font bytes for every listed font, zero annotations, zero text blocks outside the page box, no comments part, zero tracked insertions/deletions, and no target or venue name in the body text. The paper metadata `subject` did contain the venue name, and both papers stated that written authorization exists; these were carried forward as Phase 3 preflight/evidence issues.

## 6. Baseline Phase 2 Package

`D:\jurnal\conference\output\final_submission` contained **37 files**: one README and 36 files in eight folders.

| Folder | Files |
|---|---:|
| `01_Thesis` | 2 |
| `02_Paper_EN` | 2 |
| `03_Paper_ID` | 2 |
| `04_Audit_Report` | 2 |
| `05_Validation_Report` | 2 |
| `06_Documentation` | 16 |
| `07_Evidence` | 4 |
| `08_Quality_Assurance` | 6 |
| Package root `FINAL_SUBMISSION_README.md` | 1 |

This Phase 2 package remains a valid historical snapshot. Its `README` hash is listed above. Phase 3 renames the package folders to the requested Phase 3 structure and preserves a copy of the Phase 2 package under `output/work_files/pre_phase3_package_backup_2026-12-30/` before rebuilding.

## 7. Baseline Status and Open Items

| Item | Baseline status | Evidence / reason |
|---|---|---|
| Q1 author email/ORCID | `PARTIALLY VERIFIED` | Corresponding email present; no ORCID; no independent verification |
| Q13 authorship/approval | `PARTIALLY VERIFIED` | Author order and corresponding label present; no written approval/contribution record |
| Q14 prior publication | `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING` | Official site has no thesis-specific clause; email not sent |
| Q12 Turnitin | `NOT AVAILABLE - INTENTIONALLY DEFERRED` | No similarity report; intentionally excluded |
| Human ground truth | `HUMAN_GROUND_TRUTH_PENDING` / `NOT_AVAILABLE` | 44/44 `INCONCLUSIVE`; immutable worksheet has 0 labels |
| HTTP Phase 10 | `NOT_AVAILABLE` | No human-labeled HTTP dataset; metrics `null` |
| Author identity/approvals/declarations | `AUTHOR ACTION REQUIRED` | No verified ORCID, written co-author/supervisor approval, COI/ethics/funding/AI-use/data availability confirmation |
| Written target authorization | `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND` | Only oral attestation is in the accessible repository; paper claims written authorization |
| PDF eXpress `73781X` | `NOT_EXECUTED` | No official conversion result; no PASS claimed |
| EDAS `N35125` | `NOT_EXECUTED` / `NOT_VERIFIED` | No submission ID/receipt; unauthenticated request redirected to login |

## 8. Baseline Conclusion

Phase 0 verified the Phase 2 baseline as internally hash-consistent and reproducible from its recorded artifacts. The baseline is technically verifiable but **not submission-ready**. Phase 3 proceeds from this snapshot without altering the immutable thesis, paper, audit, validation, model, dataset, or historical worksheet artifacts unless a later documented author action requires a new version with preserved evidence.

**Phase 0 status:** `VERIFIED - BASELINE CAPTURED`  
**Overall status remains:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`
