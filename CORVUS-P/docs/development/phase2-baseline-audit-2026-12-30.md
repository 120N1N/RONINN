# Phase 2 Baseline Audit — CORVUS (30 Desember 2026)

**Status keseluruhan:** `NOT READY FOR SUBMISSION — AUTHOR ACTION REQUIRED`
**Q12 (Turnitin):** `NOT AVAILABLE — INTENTIONALLY DEFERRED`
**Q14 (prior publication TA):** `PARTIALLY VERIFIED — ORGANIZER CONFIRMATION PENDING`

Dokumen ini adalah audit baseline sebelum eksekusi finalisasi Phase 2 (30 Desember 2026). Semua temuan di bawah diverifikasi langsung dari berkas di repositori `D:\folsrc\RONINN\CORVUS-P` dan folder keluaran `D:\jurnal\conference`.

## 1. Struktur Repositori (ditemukan)

| Lokasi | Isi utama | Status |
|---|---|---|
| `backend/core/` | `orchestrator.py`, `ai_brain.py`, `confidence.py`, `finding_validation.py`, `finding_triage.py`, `scanner_reconciliation.py`, `http_validation_experiment.py`, `dom_validator.py`, `scan_probes.py`, `VulnCore/` | Ada; final Phase 1–10 |
| `backend/utils/` | `parser.py`, `normalizer.py`, `redaction.py`, `pdf_generator.py` | Ada |
| `backend/api/`, `backend/db/`, `backend/queue/` | `routes.py`, `models.py`, `celery_app.py`, `tasks.py` | Ada |
| `frontend/src/components/` | `VulnDetailModal.jsx`, `AIBrainValidationCard.jsx`, `findingHelper.js` | Ada; label netral/advisory |
| `tests/` | 19 berkas `test_*.py` (termasuk Phase 2/3, Phase 4/7, Phase 10, integrasi, keamanan) | Ada; **120 passed, 1 warning** |
| `scripts/` | `evaluate_http_validation_experiment.py`, `triage_findings_validation.py`, `audit_v7_forensics.py`, `local_lab_server.py`, `inject_reports.py`, dll. | Ada |
| `experiments/http_validation/` | `HUMAN_LABELING_PROTOCOL.md`, `README.md`, `TEMPLATE_human_labeled_http_findings.csv` | Ada; dataset berlabel manusia belum ada |
| `models/` | `rf_ds5_est100.pkl` | Ada; immutable; `ADVISORY_ONLY` |
| `docs/` | laporan audit v7, BAB IV/V, worksheet manual, protokol, `development/` | Ada |
| `D:\jurnal\conference\output\work_files\` | 981 berkas bukti, log, skrip, rekonsiliasi, arsip | Ada |
| `.env` | API key lokal | **Ada; TIDAK dimasukkan ke manifest/deliverable** |

## 2. Berkas/Bukti yang Ditemukan vs Tidak Ditemukan

### 2.1 Ditemukan dan terverifikasi

| Bukti | Nilai/Status |
|---|---|
| `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` | SHA-256 `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D`; 16.322 B; 44 baris; **0 label terisi** |
| `findings.json` v7 | SHA-256 `A11AFD359BE2C11CD77AC9C4A3699E1A9815B430A0EBED47E8E12C4AAC27972F` |
| `scan.json` v7 | SHA-256 `5403FFB2A862F0AECA6055D2344ED9674E2E2AC99E4B4FEF918150850943856C` |
| `models/rf_ds5_est100.pkl` | SHA-256 `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1`; 6.441.161 B |
| Rekonsiliasi 44 temuan | `output/work_files/v7-finding-reconciliation.csv`: 44/44 `INCONCLUSIVE`; 0/24/19/1; 44 hash unik |
| `conference-template-a4.docx` | Template resmi IEEE A4; tidak diubah |
| Paper EN/ID 30 Des 2026 | 6 halaman; 30 referensi; 3 tabel; 3 gambar; hash di §5 |
| Audit Report & Validation Report | Dibangun ulang dari canonical metrics (30 Des 2026); hash di §5 |
| Tugas Akhir | `TA DARREL .docx` / `.pdf` direvisi 30 Des 2026; 676 paragraf, 34 tabel, 16 gambar; 106 halaman PDF; 0 halaman kosong |

### 2.2 Tidak ditemukan / belum tersedia

| Bukti | Status | Konsekuensi |
|---|---|---|
| Label manusia 44 temuan v7 | `NOT_AVAILABLE` | Tidak ada ground truth manual; bukan 44 kerentanan terkonfirmasi |
| Dataset HTTP berlabel manusia independen | `NOT_AVAILABLE` | Metrik HTTP harness Phase 10 = `metrics: null` |
| Laporan similarity Turnitin (Q12) | `NOT_AVAILABLE` | Sengaja ditunda; tidak ada klaim lolos ≤30% |
| Balasan resmi organizer Q14 | `NOT_AVAILABLE` | Q14 `PARTIALLY VERIFIED — ORGANIZER CONFIRMATION PENDING` |
| Surat izin tertulis penulis | `NOT_VERIFIED` oleh asisten | `AUTHOR ACTION REQUIRED — WRITTEN AUTHORIZATION EVIDENCE NOT FOUND` di berkas yang dapat diakses asisten |
| ORCID, persetujuan tertulis seluruh penulis | `NOT_VERIFIED` | `AUTHOR ACTION REQUIRED` |
| Hasil PDF eXpress / submisi EDAS | `NOT_EXECUTED` | Tidak diklaim lolos |
| Provenance DB live PostgreSQL | `NOT_AVAILABLE` lokal | Hanya snapshot `CORVUSTEST/corvus_red.db`; DS4 `is_active=1`, DS5 `is_active=0` |
| Skrip batch asli DS5 14 fitur | `NOT_FOUND` | Reproduksi melalui `_repro_split.py`/`_repro_ds5.py`; refit 0 prediksi berbeda |

## 3. Status Dokumen pada Baseline

| Dokumen | Kondisi awal 30 Des 2026 | Tindakan |
|---|---|---|
| `TA DARREL .docx/.pdf` | Belum disinkronkan (65 test, 24 validated, RF/validator hibrida, klaim 92,80%) | **Selesai**: revisi + refresh TOC/PDF; laporan `ta-final-consistency-and-hash-report-2026-12-30.md` |
| `draft_conference_english/indo.docx/.pdf` | Sudah 6 halaman edisi final | Diaudit ulang; hash dicatat; tidak diubah |
| `Audit_Klarifikasi_15_Pertanyaan.docx/.pdf` | Generator `_ar_*.py` masih stale (65 test, 24 validated, Q14 lama) | **Selesai**: generator lama diarsipkan, diganti `build_audit_final_2026-12-30.py`; rebuild DOCX+PDF |
| `Validation_Report.docx/.pdf` | Generator `build_validation.py` masih stale | **Selesai**: diganti `build_validation_final_2026-12-30.py`; rebuild DOCX+PDF |
| `docs/BAB_IV_...md`, `docs/BAB_V_...md` | Menyebut TA belum disinkronkan; rekap Q lama | Dipatch 30 Des 2026 |
| `docs/development/final-project-readiness-report.md` | Versi awal, belum 27 bagian | Ditulis ulang |
| `output/work_files/_manifest_hash_2026-12-26.txt` | 327 entri (sebelum TA final & dokumen baru) | Dihitung ulang di akhir |
| `_qa_v7_docs_2026-12-26.py` | QA 188 PASS pra-final | Diganti QA final `_qa_final_docs_2026-12-30.py` (skrip lama dipertahankan sebagai riwayat) |

## 4. Generator Stale dan Konflik yang Ditemukan

1. `_ar_lib.py`, `_ar_ab.py`, `_ar_c1.py`, `_ar_c2.py`, `_ar_d.py`, `_ar_ef.py`, `build_validation.py` memuat klaim aktif lama: 65 test, 24 validated, 20 unvalidated, `ai_brain_valid`, `is_tp = is_valid_LLM OR valid_RF`, validator hibrida, 92,80%, Q14 tanpa status pending. **Tindakan:** diarsipkan ke `output/work_files/pre_final_reports_2026-12-30/`; dokumen final dibangun dari `canonical-metrics-2026-12-30.json`.
2. `scripts/inject_reports.py` masih memuat baris legacy `'predicted_class': 'Valid Finding' if conf >= 0.70 else 'False Positive'` (baris 102). Skrip ini adalah helper demo/benchmark sintetis, tidak dipanggil oleh API, pipeline scan, pytest, maupun harness Phase 10; sudah dicatat di `docs/development/known-limitations-2026-12-30.md`. **Tidak diubah** agar artefak benchmark historis tidak termutasi; tidak boleh dipakai untuk klaim validasi HTTP.
3. `asisten` menemukan konflik angka pada dokumen lama (65 vs 120 test; 24 validated vs 24 manual review; DS-05 92,80% vs DiverseVul 58,66%; RF validator vs advisory). Semua dikoreksi dengan canonical metrics.
4. `ai_summary` legacy v7 (24 validated/20 unvalidated) tidak dipakai; representasi terkoreksi 0 validated/24 manual_review_required/19 unvalidated/1 validation_error.
5. Q1 dan Q13 sebelumnya ditulis VERIFIED; setelah audit bukti, keduanya **PARTIALLY VERIFIED** karena ORCID, persetujuan tertulis, dan verifikasi ulang metadata penulis belum ada.

## 5. Artefak yang Dilindungi (Immutable) dan Hash Final 30 Des 2026

| Artefak | SHA-256 |
|---|---|
| Worksheet manual v7 | `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D` |
| `findings.json` v7 | `A11AFD359BE2C11CD77AC9C4A3699E1A9815B430A0EBED47E8E12C4AAC27972F` |
| `scan.json` v7 | `5403FFB2A862F0AECA6055D2344ED9674E2E2AC99E4B4FEF918150850943856C` |
| Model DS5 | `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1` |
| TA DOCX final | `769252444F12D73C69BE78818E4F500D8543397ABDE62A1040EE698255E73CB1` |
| TA PDF final | `9EB6958C8611C2A1FB48C7D2D1B4968B56C1872716A472921656A2FFF166B9` |
| Paper EN DOCX | `60ABE9D83C7D2AE792220E7F5E7868C890EAB9528D05B9C23A6875DA4E4B7020` |
| Paper EN PDF | `17CC441D3522F177F48AFC837B3AABC90DB45468466135E93FE0AEBD4829450A` |
| Paper ID DOCX | `9A6A308B8F152D8C1BA43F1A4648903E703402CB95476212B89910A53B9A0B39` |
| Paper ID PDF | `592B17080EA1C861464610ACD84585F9CAF6D83EEF702976AC440921B59A5042` |
| Audit Report DOCX | `48BD7FF97825E7517B23FA8A8DFABBB487DEB785EF93F36537286B3239EDC95E` |
| Audit Report PDF | `5E1B1741269DD95084CECED79BA880C592F5A62387D7B404C3D972DEA8E8811B` |
| Validation Report DOCX | `ABDD1B44B23C271ADBDCB4BCBBBDADAA583E2256F614AF3ABABC9864DD5E90CE` |
| Validation Report PDF | `DD991819D25CD1C5C8321687906BF4612A26681F0F71198E8F9D40ACEE6741FB` |

Backup pra-revisi TA: `output/work_files/pre_final_ta_backup_2026-12-30/TA DARREL .docx` (1.065.216 B) SHA-256 `380F355D900FF16A4CF817D12EAD0642F09207D33797A1FB93459EDE72790C40`.

## 6. Rencana Perubahan dan Batasan

- **Dilakukan:** sinkronisasi TA (selesai), rebuild Audit/VR dari canonical metrics, sancak konsistensi lintas dokumen, protokol dan rencana ground truth, audit RF advisory, pembaruan Q14, verifikasi administratif penulis, audit paper, laporan integrasi/keamanan/regresi, QA dokumen, manifest, paket `output/final_submission/`, checklist Turnitin, laporan kesiapan 27 bagian, worklog.
- **Tidak dilakukan:** retraining model, live scan eksternal baru, destructive testing, penulisan label manual oleh asisten, git commit/push, perubahan template IEEE, klaim Turnitin/PDF eXpress/EDAS.
- **Prinsip:** setiap klaim diambil dari `docs/development/canonical-metrics-2026-12-30.json` atau artefak sumber; bukti yang tidak ada ditulis `NOT_AVAILABLE`/`NOT_EXECUTED`/`AUTHOR ACTION REQUIRED`.
