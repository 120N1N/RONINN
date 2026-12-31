# Phase 5 - Verifikasi Baseline Phase 4 (Read-Only, 30 Desember 2026)

**Catatan:** tidak ditemukan laporan Phase 4 aktual di repositori (`*phase4*` kosong; laporan penutupan terbaru yang tersedia adalah Phase 3). Verifikasi baseline dilakukan terhadap state final Phase 3 (yang menjadi baseline resmi sebelum perubahan Phase 5), sebelum revisi terkontrol dan rebuild paket.

## 1. Verifikasi Baseline

| Item | Expected | Actual | Evidence | Status |
|---|---|---|---|---|
| Laporan Phase 4 | Ada | Tidak ada; laporan terbaru Phase 3 | Pencarian `*phase4*` di repo kosong | `NOT AVAILABLE` |
| Manifest SHA-256 | 483 entri, 0 missing, hash `F528E76A912CB189F782251059C73E1DEB45A5730DB7D7D008C900049693172C` | 483/483 OK, 0 missing | `output/work_files/_manifest_hash_2026-12-26.txt` (84.672 B) | `VERIFIED` |
| Paket submisi Phase 3 | 63 file, struktur lama 8 folder, README SHA `2317E...FD14C` | 63 file; `02_Conference_English`, `03_Conference_Indonesian`, `06_Administrative`, `07_Research_Evidence`; README ada | `output/final_submission/`; backup `pre_phase5_package_backup_2026-12-30/` | `VERIFIED` |
| Hash paper EN/ID (pra-revisi) | Cocok canonical | EN DOCX `60ABE9D8...7020`; EN PDF `17CC441D...450A`; ID DOCX `9A6A308B...0B39`; ID PDF `592B1708...5042` | Backup `pre_phase5_papers_backup_2026-12-30/` | `VERIFIED` |
| Hash TA (pra-revisi) | Cocok canonical | TA DOCX `76925244...73CB1`; TA PDF `9EB6958C...6B9` | Backup `pre_phase5_ta_reports_backup_2026-12-30/` | `VERIFIED` |
| Hash Audit/Validation (pra-revisi) | Cocok canonical | Audit DOCX `48BD7FF9...C95E`/PDF `5E1B1741...811B`; VR DOCX `ABDD1B44...90CE`/PDF `DD991819...41FB` | Backup `pre_phase5_ta_reports_backup_2026-12-30/` | `VERIFIED` |
| Artefak immutable | Cocok canonical | Model `A9C8DC01...36D1` (6.441.161 B); worksheet `590DA86C...A3D`; findings v7 `A11AFD35...972F`; scan v7 `5403FFB2...856C` | `models/rf_ds5_est100.pkl`; `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv`; evidence folder | `VERIFIED` |
| Backend tests (baseline) | 120 passed, 1 warning | 120 passed, 1 warning | `_corvus_pytest_2026-12-30_phase3.log` | `VERIFIED` |
| Frontend build (baseline) | Sukses, 1507 modules | 1507 modules transformed | `_corvus_frontend_build_2026-12-30_phase3.log` | `VERIFIED` |
| Consistency scanner (baseline) | 67 PASS, 0 FAIL, 2 WARN | 67/0/2 | `_consistency_check_2026-12-30_phase3.log` | `VERIFIED` |
| QA dokumen (baseline) | PASS=153, FAIL=0 | 153/0 | `_qa_final_docs_2026-12-30.log` | `VERIFIED` |
| QA closure Phase 3 (baseline) | PASS=170, FAIL=0 | 170/0 | `_qa_phase3_closure_2026-12-30.log` | `VERIFIED` |
| Ground truth 44 temuan (baseline) | Tidak ada label manusia | Worksheet 44 baris/0 label; reconciliation 44/44 INCONCLUSIVE; `manual_label` kosong | `v7-finding-reconciliation.csv`; worksheet | `VERIFIED` |
| Dataset HTTP berlabel (baseline) | Tidak ada | `human_labeled_http_findings.csv` tidak ada; template 14 kolom/0 baris | `experiments/http_validation/` | `VERIFIED` |
| Izin target (baseline) | Surat tertulis | Hanya `USER_ATTESTATION_2026-12-26.md` (izin lisan, baseline non-intrusif) | `docs/authorizations/` | `BLOCKED` |
| Q14 (baseline) | Konfirmasi organizer | `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`; email belum dikirim | `docs/development/author-action-q14-organizer-email-2026-12-30.md` | `PARTIALLY VERIFIED` |
| Q12 Turnitin (baseline) | Dikecualikan | `NOT AVAILABLE` (INTENTIONALLY DEFERRED) | Canonical metrics | `NOT AVAILABLE` |

## 2. Backup Sebelum Perubahan Phase 5

Dibuat sebelum revisi terkontrol (`output/work_files/_phase5_backup_verification_2026-12-30.json`):

| Backup | Isi | Status |
|---|---|---|
| `pre_phase5_papers_backup_2026-12-30/` | 9 file (paper EN/ID DOCX+PDF, `content_en.py`, `content_id.py`, `build_papers.py`, `_revise_papers_final_2026-12-30.py`, `_trim_papers_final_2026-12-30.py`) | `VERIFIED` (hash cocok pra-revisi) |
| `pre_phase5_ta_reports_backup_2026-12-30/` | 10 file (TA, Audit, Validation DOCX/PDF + generator) | `VERIFIED` |
| `pre_phase5_docs_backup_2026-12-30/` | 45 file docs/development + authorizations + TARGET_AUTHORIZATION | `VERIFIED` |
| `pre_phase5_package_backup_2026-12-30/` | 63 file paket Phase 3 | `VERIFIED` |
| `pre_phase5_qa_backup_2026-12-30/` | 18 file QA/script/log lama | `VERIFIED` |
| `archive_pre_phase5_2026-12-30/` | README arsip | `VERIFIED` |

## 3. Kesimpulan Baseline

Baseline Phase 3 terverifikasi dan lengkap sebagai titik awal Phase 5; tidak ada laporan Phase 4 aktual, sehingga kolom "Phase 4 Baseline Verification" pada laporan penutupan merujuk pada verifikasi baseline Phase 3 ini dengan status laporan Phase 4 = `NOT AVAILABLE`.
