# Catatan Pekerjaan Proyek CORVUS - 30 Desember 2026

**Status keseluruhan akhir hari:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`
**Q12 (Turnitin/similarity):** `NOT AVAILABLE - INTENTIONALLY DEFERRED`
**Q14 (prior publication TA):** `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`

Catatan ini merangkum pekerjaan finalisasi 30 Desember 2026 (Phase 2 dan Phase 3). Semua angka dan status diambil dari artefak nyata yang dapat diverifikasi; tidak ada data, metrik, referensi, persetujuan, atau hasil eksternal yang dikarang. Tidak ada retraining model, live scan eksternal baru, destructive testing, git commit/push, atau perubahan template IEEE resmi.

## 1. Baseline Audit dan Canonical Metrics

- `docs/development/phase2-baseline-audit-2026-12-30.md` mencatat kondisi awal, artefak immutable, dan rencana Phase 2.
- `docs/development/canonical-metrics-2026-12-30.json` menjadi sumber angka final, mencakup backend tests, frontend build, E2E live v7, telemetri, deduplikasi, RF, benchmark 100, HTTP experiment, human ground truth, Q12/Q14, venue, hash paper/TA/Audit/VR/model/worksheet, dan `final_submission`.
- Angka kunci: 120 passed/1 warning; frontend build 1507 modules; live v7 44 temuan (44/44 `INCONCLUSIVE`, 0 validated/24 manual review/19 unvalidated/1 `validation_error`); RF `ADVISORY_ONLY` dengan metrik DiverseVul source-domain (acc 58,66%, prec 7,22%, recall 52,39%, F1 12,69%, FPR 40,96%); HTTP `NOT_AVAILABLE`; human ground truth `NOT_AVAILABLE`.

## 2. Sinkronisasi Tugas Akhir

- `D:\jurnal\conference\TA DARREL .docx` direvisi dari backup pra-revisi melalui `_revise_ta_final_2026-12-30.py`: 49 paragraf diganti, 8 paragraf sisipan (4 Bab III + 4 Bab IV), 10 sel tabel diperbarui, 5 tabel cuplikan kode diselaraskan (T10, T11, T14, T17, T32), 2 paragraf page-break kosong dihapus dan page-break dipindah, TOC/TOF di-refresh via `_word_refresh_and_pdf.ps1`.
- Struktur final: 676 paragraf, 34 tabel, 16 inline shape, 106 halaman PDF, 0 halaman kosong.
- Hash final: DOCX `769252444F12D73C69BE78818E4F500D8543397ABDE62A1040EE698255E73CB1` (1.181.813 B); PDF `9EB6958C8611C2A1FB48C7D2D1B4968B56C1872716A472921656A2F2FFF166B9` (1.693.842 B).
- Backup pra-revisi: `output/work_files/pre_final_ta_backup_2026-12-30/TA DARREL .docx` (1.065.216 B, SHA-256 `380F355D900FF16A4CF817D12EAD0642F09207D33797A1FB93459EDE72790C40`).
- Laporan: `docs/development/ta-final-consistency-and-hash-report-2026-12-30.md` (diperbarui ke hash/struktur final).

## 3. Audit Report dan Validation Report

- Generator lama (`_ar_*.py`, `build_validation.py`, laporan lama) diarsipkan ke `output/work_files/pre_final_reports_2026-12-30/` dan tidak dipakai sebagai sumber aktif.
- Library bersama `_final_report_lib.py`; generator final `build_audit_final_2026-12-30.py` dan `build_validation_final_2026-12-30.py` membaca `canonical-metrics-2026-12-30.json`.
- Audit Report dibangun ulang setelah koreksi (106 halaman, hash penuh di manifest/readiness): DOCX 47.899 B SHA `48BD7FF97825E7517B23FA8A8DFABBB487DEB785EF93F36537286B3239EDC95E`; PDF 390.213 B SHA `5E1B1741269DD95084CECED79BA880C592F5A62387D7B404C3D972DEA8E8811B`; 6 halaman; memuat 11 VERIFIED/3 PARTIALLY VERIFIED, 120 passed, 676 paragraf, 106 halaman.
- Validation Report: DOCX 47.137 B SHA `ABDD1B44B23C271ADBDCB4BCBBBDADAA583E2256F614AF3ABABC9864DD5E90CE`; PDF 345.970 B SHA `DD991819D25CD1C5C8321687906BF4612A26681F0F71198E8F9D40ACEE6741FB`; 5 halaman; 44/44 `INCONCLUSIVE`, RF `ADVISORY_ONLY`, HTTP `NOT_AVAILABLE`.

## 4. Ground Truth, RF Advisory, Q14, dan Verifikasi Administratif

- Template worksheet manual review `docs/verifikasi_manual_temuan_live_v7_TEMPLATE_2026-12-30.csv` (44 baris, 20 kolom, keputusan kosong); worksheet historis `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` tetap immutable (SHA `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D`, 0 label).
- `human-ground-truth-completion-plan-2026-12-30.md` dan `human-labeling-and-review-protocol-2026-12-30.md` disiapkan untuk penulis; tidak ada label yang diisi asisten.
- `rf-advisory-audit-2026-12-30.md`: formula legacy `CS = 0,50*P_RF + 0,30*S_tool + 0,20*S_DOM` ambang 0,70 ceiling single-tool 0,66 menyebabkan 44/44 `predicted_class="False Positive"`; raw argmax kelas 1 untuk 35/44; keduanya diagnostik legacy, bukan status validasi. `scripts/inject_reports.py` (baris 102) diaudit sebagai helper demo/benchmark sintetis non-produksi dan tidak diubah (dicatat di `known-limitations-2026-12-30.md`).
- `q14-prior-publication-investigation-2026-12-30.md` (decision record `Q14-DR-2026-12-30`) dan `author-action-q14-organizer-email-2026-12-30.md` (4 pertanyaan spesifik ke `icsintexa@uniba-bpn.ac.id`, belum dikirim): status tetap `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`.
- `author-administrative-verification-2026-12-30.md`: nama/afiliasi/email/ORCID/persetujuan tertulis/COI/ethical/funding/AI-use/data availability belum terverifikasi; surat izin tertulis tidak ditemukan (`AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND`; hanya ada `docs/authorizations/USER_ATTESTATION_2026-12-26.md` yang mencatat izin lisan dan surat tertulis masih diproses).
- Rekap Q final: 11 VERIFIED (Q2-Q11, Q15; Q9 integrasi teknis, Q15 desain final), 3 PARTIALLY VERIFIED (Q1, Q13, Q14), 1 NOT AVAILABLE (Q12).

## 5. Audit Paper, QA, dan Konsistensi

- Paper EN/ID final 6 halaman, 100 paragraf, 3 tabel, 3 gambar, 30 referensi semua `[1]`-`[30]` tersitasi; tanpa nama/domain target/venue di naskah; hash tetap: EN DOCX `60ABE9D83C7D2AE792220E7F5E7868C890EAB9528D05B9C23A6875DA4E4B7020`, EN PDF `17CC441D3522F177F48AFC837B3AABC90DB45468466135E93FE0AEBD4829450A`, ID DOCX `9A6A308B8F152D8C1BA43F1A4648903E703402CB95476212B89910A53B9A0B39`, ID PDF `592B17080EA1C861464610ACD84585F9CAF6D83EEF702976AC440921B59A5042`.
- `paper-consistency-and-hash-report-2026-12-30.md` selesai.
- `docs/BAB_IV_HASIL_DAN_PEMBAHASAN.md` dan `docs/BAB_V_KESIMPULAN_DAN_SARAN.md` (pendukung repositori) diperbarui ke bukti final 120 test, TA 106 halaman, status Q terbaru, dan penarikan klaim eksplisit.
- Automated consistency scanner `scripts/check_document_consistency_2026-12-30.py`: block-aware (paragraf/baris tabel + konteks pengantar/legenda tabel), cek canonical metrics, hash paper/TA/Audit/VR/model/worksheet, istilah wajib, larangan nama target/venue di paper, status Q12/Q14. Hasil akhir **PASS=67 FAIL=0 WARN=2**; log `output/work_files/_consistency_check_2026-12-30.log`; laporan `cross-document-consistency-report-2026-12-30.md`.
- QA dokumen final `_qa_final_docs_2026-12-30.py`: **PASS=153 FAIL=0**; log `_qa_final_docs_2026-12-30.log`; laporan `document-qa-report-2026-12-30.md`. QA lama `_qa_v7_docs_2026-12-26.py` (188 PASS pra-final) tidak dipakai sebagai bukti final dan tidak diubah.

## 6. QA Final, Keamanan, dan Paket Submisi

- Backend pytest: `python -m pytest -o addopts= -q` -> **120 passed, 0 failed, 1 warning (StarletteDeprecationWarning) in 30.44s**, exit 0; log `_corvus_pytest_2026-12-30_final.log`; 19 berkas uji.
- Frontend build: `npm run build` -> 1507 modules, built 4.79s, hanya warning Browserslist; log `_corvus_frontend_build_2026-12-30.log`.
- Secret scan baru `scripts/secret_scan_2026-12-30.py`: 585 file teks dipindai; 1 `.env` dikecualikan dan tidak dibaca; 7 hit pola semuanya fixture sintetis di `tests/`; 0 credential nyata; log `_secret_scan_2026-12-30.log`.
- `integration-security-regression-report-2026-12-30.md` mencatat status jujur: tests/build/secret scan `PASSED`; live scan eksternal baru, destructive testing, PDF eXpress, EDAS `NOT_EXECUTED`; Turnitin `NOT_AVAILABLE`.
- `output/final_submission/` dibuat oleh `_build_final_submission_2026-12-30.py` dengan subfolder `01_Thesis/`, `02_Paper_EN/`, `03_Paper_ID/`, `04_Audit_Report/`, `05_Validation_Report/`, `06_Documentation/`, `07_Evidence/`, `08_Quality_Assurance/`, dan `FINAL_SUBMISSION_README.md` (daftar file, ukuran, SHA-256, status, tujuan, batasan, butir yang menunggu penulis). Paket tidak memuat draft lama, `.env`, database, model, dataset, atau bukti mentah target.
- `turnitin-exclusion-checklist-2026-12-30.md` disusun: Q12 `NOT AVAILABLE - INTENTIONALLY DEFERRED`, prosedur dan kriteria bila laporan resmi tersedia, larangan mengarang skor.
- `final-project-readiness-report.md` ditulis ulang dengan 27 bagian dan tabel gate (Turnitin `EXCLUDED`).
- `submission-checklist-2026-12-30.md` dan `known-limitations-2026-12-30.md` diperbarui ke status terbaru.
- Manifest SHA-256 `_manifest_refresh_2026-12-26.py` diperluas (TA + backup + skrip revisi, generator final, canonical JSON, template CSV, dokumen baru, log, arsip `pre_final_reports_2026-12-30`, `pre_final_ta_backup_2026-12-30`, dan seluruh isi `final_submission`) lalu dijalankan ulang; hasil di `output/work_files/_manifest_hash_2026-12-26.txt` dengan **395 entri** dan **0 MISSING** (baris `TOTAL_ENTRIES=395  OK=395  MISSING=0`).

## 7. Yang Tidak Dilakukan / Batas Kejujuran

- Tidak ada retraining model, live scan eksternal baru, destructive testing, git commit/push, atau perubahan template IEEE resmi.
- Q12 Turnitin tidak dikerjakan (sengaja ditunda); tidak ada skor similarity yang diklaim.
- Tidak ada label ground truth manual yang dibuat asisten; 44 temuan live v7 tetap `INCONCLUSIVE`; 24 `manual_review_required` bukan 24 temuan tervalidasi.
- Tidak ada dataset HTTP berlabel manusia; metrik HTTP `null`/`NOT_AVAILABLE`.
- Tidak ada email Q14 yang dikirim dan tidak ada balasan organizer yang diterima; status Q14 tidak dinaikkan.
- Tidak ada surat izin tertulis yang ditemukan/diverifikasi asisten; pernyataan paper tentang "written authorization" mengacu atestasi penulis dan harus dipastikan penulis.
- Provenance DB live PostgreSQL dan skrip batch asli DS5 tidak tersedia lokal; reproduksi memakai arsip `_repro_split.py`/`_repro_ds5.py` (refit 0 prediksi berbeda).
- Semua perubahan sesi 30 Des 2026 tersimpan sebagai berkas kerja (tidak ada commit/push).

## 8. Tindakan Penulis yang Tersisa (AUTHOR ACTION REQUIRED)

1. Isi ground truth manual 44 temuan v7 dengan bukti langsung (prioritaskan High SQLi `COR-C6200D` dan 24 manual review); jalankan eksperimen HTTP Phase 10 sesuai protokol.
2. Kirim 4 pertanyaan Q14 ke organizer dan simpan balasan resmi.
3. Verifikasi identitas/afiliasi/email/ORCID/persetujuan tertulis seluruh penulis dan pernyataan COI/ethical/funding/AI-use/data availability.
4. Sediakan surat izin tertulis target dan lampirkan; pastikan pernyataan paper akurat.
5. Jalankan IEEE PDF eXpress (`73781X`) dan submisi EDAS (`N35125`).
6. Jalankan Turnitin melalui prosedur resmi dan simpan laporan similarity (<=30% sesuai ketentuan venue).

Status keseluruhan tetap **NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED** sampai seluruh butir di atas selesai dan Q12/Q14 memiliki bukti resmi.

## 9. Phase 3 - CORVUS Final Author Action & Submission Closure (30 Desember 2026)

- **Status keseluruhan:** tetap `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`.
- **Phase 0 baseline:** manifest Phase 2 diverifikasi ulang read-only: 395 entri, 395 OK, 0 MISSING, 0 mismatch. Dokumen: `phase3-baseline-verification-2026-12-30.md`.
- **Phase 1 Q1/Q13:** status tetap `PARTIALLY VERIFIED`; ORCID/email/afiliasi belum terverifikasi independen, persetujuan tertulis penulis/pembimbing dan catatan kontribusi belum ditemukan. Dokumen: `phase3-q1-q13-reassessment-2026-12-30.md`.
- **Phase 2 ground truth:** `HUMAN_GROUND_TRUTH_PENDING`; 44/44 `INCONCLUSIVE`; worksheet immutable 0 label; template kerja 44 baris/20 kolom dengan kolom keputusan kosong; 24 `manual_review_required` bukan 24 tervalidasi. Dokumen: `phase3-human-validation-readiness-2026-12-30.md`.
- **Phase 3 HTTP Phase 10:** `NOT_AVAILABLE`; evaluator mengembalikan exit code 2 dengan `metrics: null` karena `human_labeled_http_findings.csv` tidak ada; 6 unit test Phase 10 lulus memakai fixture sintetis. Dokumen: `phase3-phase-10-http-experiment-status-2026-12-30.md`.
- **Phase 4 sumber resmi dan Q14:** situs `https://icsintexa.uniba-bpn.ac.id/` diakses 30 Desember 2026 05:07 UTC mengonfirmasi ICSINTEXA 2027, IEEE `73781X`, EDAS `N35125`, deadline full paper 15 Januari 2027, maks. 6 halaman, bahasa Inggris, template IEEE, similarity <=30%, PDF eXpress `73781X`, email `icsintexa@uniba-bpn.ac.id`. EDAS tanpa login hanya redirect 260 byte ke halaman login; PDF eXpress belum dijalankan; halaman IEEE listing 404. Tidak ada klausul eksplisit tentang TA institusional yang belum dipublikasikan; email Q14 belum dikirim. Q14 tetap `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`; status email `AUTHOR ACTION REQUIRED - EMAIL NOT SENT`. Dokumen: `phase3-official-policy-verification-2026-12-30.md`.
- **Phase 5-7 administrasi:** tabel identitas/email/ORCID/kontribusi/COI/persetujuan memakai placeholder `[AUTHOR TO CONFIRM]`; deklarasi publikasi berstatus `DRAFT - AUTHOR CONFIRMATION REQUIRED`; tidak ada tanda tangan atau pernyataan yang dibuat atas nama penulis. Dokumen: `phase3-author-identity-and-approval-2026-12-30.md`, `phase3-publication-declarations-draft-2026-12-30.md`.
- **Izin tertulis:** hanya `docs/authorizations/USER_ATTESTATION_2026-12-26.md` (izin lisan; surat tertulis masih diproses). Kontradiksi lingkup: atestasi menyatakan hanya baseline non-intrusif, sedangkan `docs/TARGET_AUTHORIZATION.md` mencatat scan aktif 26 Desember 2026 (scan `57a83320-32a6-4375-9338-8aad5a2a303c`, 494,833 detik, 44 temuan scanner) dan live v7 memakai lima scanner. Status `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND`; pernyataan paper/TA tentang izin tertulis belum terverifikasi. Dokumen: `phase3-written-authorization-audit-2026-12-30.md`.
- **Phase 8 preflight PDF lokal:** kedua paper 6 halaman, 0 halaman kosong, A4 595,32 x 841,92 pt, seluruh font terdaftar ter-embed, 0 blok teks di luar halaman, 0 anotasi, 0 komentar/tracked changes/hidden text, 3 tabel, 3 gambar, 30 referensi `[1]`-`[30]`; tidak ada nama venue/target di body. Isu terbuka: pernyataan izin tertulis belum terverifikasi, metadata `subject` memuat nama venue, tidak ada ORCID, inspeksi visual manusia belum dilakukan. Bukan PASS PDF eXpress. Dokumen: `pdf-express-readiness-2026-12-30.md`; status resmi `NOT_EXECUTED`.
- **Phase 9 EDAS:** `NOT_EXECUTED`; verifikasi record tanpa login `NOT_VERIFIED - LOGIN REQUIRED`; tidak ada submission ID, receipt, copyright, registrasi, atau pembayaran. Draf metadata (judul, penulis, afiliasi, email, abstract, 5 keyword, track) disiapkan. Dokumen: `edas-submission-readiness-2026-12-30.md`.
- **Phase 10 integritas paper/TA:** semua hash utama cocok canonical; consistency scanner Phase 3 `PASS=67 FAIL=0 WARN=2`; integritas numerik/struktural lulus dengan satu eksepsi evidensial material (pernyataan izin tertulis). Dokumen: `phase3-paper-thesis-integrity-verification-2026-12-30.md`.
- **Phase 11 regresi software:** tanpa perubahan kode aplikasi. pytest Phase 3 `120 passed, 1 warning in 31.26s`; build frontend `1507 modules`, `built in 3.68s`; consistency `PASS=67 FAIL=0 WARN=2`; secret scan Phase 3 599 file teks, 1 `.env` dikecualikan, 9 hit pola (7 fixture sintetis + 2 baris deskripsi pola dokumentasi), 0 credential nyata. Log Phase 3: `_corvus_pytest_2026-12-30_phase3.log`, `_corvus_frontend_build_2026-12-30_phase3.log`, `_consistency_check_2026-12-30_phase3.log`, `_secret_scan_2026-12-30_phase3.log`. Catatan: percobaan pertama build di root repo gagal ENOENT karena `package.json` berada di `frontend/`; build ulang di `frontend/` sukses; log Phase 3 ditimpa dengan hasil sukses. Log Phase 2 tidak diubah. Dokumen: `phase3-software-regression-verification-2026-12-30.md`.
- **Phase 12 paket:** paket Phase 2 (37 berkas) dibackup ke `output/work_files/pre_phase3_package_backup_2026-12-30/`; QA lama (script/log/laporan) dibackup ke `output/work_files/pre_phase3_qa_backup_2026-12-30/`. Paket `output/final_submission/` dibangun ulang oleh `_build_final_submission_phase3_2026-12-30.py` dengan folder `01_Thesis`, `02_Conference_English`, `03_Conference_Indonesian`, `04_Audit_Report`, `05_Validation_Report`, `06_Administrative`, `07_Research_Evidence`, `08_Quality_Assurance`: **63 berkas** (62 baris README + README), README 17.097 B SHA-256 `2317EAD75C39B9A53F36DB07FE97E1EC71C30EC58F71F25C9F68E7AF5FAFD14C`; tanpa folder Phase 2 lama, tanpa `.env`/database/model/dataset/bukti mentah/worksheet CSV/berkas 0 byte. Dokumen: `phase3-submission-package-verification-2026-12-30.md`.
- **QA Phase 3:** `_qa_final_docs_2026-12-30.py` (nama folder baru) `PASS=153 FAIL=0`; `_qa_phase3_closure_2026-12-30.py` `PASS=170 FAIL=0`; laporan `phase3-qa-report-2026-12-30.md`, log `_qa_phase3_closure_2026-12-30.log`. Paket mencapai fixed point (README SHA stabil 3 putaran build/QA).
- **Laporan penutupan:** `phase3-final-submission-closure-report.md` memuat 24 bagian wajib, dua penilaian kesiapan terpisah (`Technical and Research Readiness`: `PARTIALLY VERIFIED - TECHNICAL BASELINE VERIFIED; HUMAN/HTTP RESEARCH VALIDATION PENDING`; `Submission and Author Readiness`: `NOT READY - AUTHOR ACTION REQUIRED`), Q12 `NOT AVAILABLE - INTENTIONALLY DEFERRED` (`EXCLUDED`), Q14 `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`, dan daftar blocker.
- **Manifest Phase 3:** `_manifest_refresh_2026-12-26.py` diperluas dengan backup Phase 3, dokumen Phase 3, log/script Phase 3, dan paket baru; hasil `TOTAL_ENTRIES=483  OK=483  MISSING=0`. Manifest tidak memuat dirinya sendiri; hash dihitung langsung dari berkas.
- **Yang tidak dilakukan pada Phase 3:** tidak ada retraining, live scan eksternal baru, destructive testing, git commit/push, perubahan template IEEE, perubahan artefak immutable, pengisian label manual, atau pengiriman email/submission. Tidak ada klaim READY.

## Phase 5 - Final Submission Completion (30 Desember 2026)

- **Baseline:** tidak ada laporan Phase 4 aktual; baseline Phase 3 terverifikasi read-only (manifest 483/483, paket 63 file, hash canonical cocok). Backup sebelum perubahan: `pre_phase5_papers_backup_2026-12-30/` (9), `pre_phase5_ta_reports_backup_2026-12-30/` (10), `pre_phase5_docs_backup_2026-12-30/` (45), `pre_phase5_package_backup_2026-12-30/` (63), `pre_phase5_qa_backup_2026-12-30/` (18), `archive_pre_phase5_2026-12-30/`.
- **Revisi terkontrol izin & metadata:** `_revise_phase5_authorization_2026-12-30.py` menambal `content_en.py`, `content_id.py`, `build_papers.py`, `_revise_ta_final_2026-12-30.py`, `build_audit_final_2026-12-30.py`: klaim "written authorization" -> izin lisan yang diatribusikan penulis (surat tertulis belum tersedia/terverifikasi); metadata subject paper tanpa nama venue; metadata title/keywords TA diselaraskan; Q9 Audit Report disinkronkan. Regenerasi paper EN/ID dan TA (Word COM; TOC refresh; TA 107 halaman) serta Audit Report. Register: `_phase5_controlled_revision_register_2026-12-30.json`; canonical hash diperbarui.
- **Audit 44 temuan:** `scripts/audit_human_ground_truth_phase5_2026-12-30.py` -> `phase5-human-ground-truth-audit-2026-12-30.md` + `_phase5_human_ground_truth_audit_2026-12-30.json`: 44/44 `INCONCLUSIVE`, 0 label, Reviewer A/B/adjudikasi `PENDING_NOT_ASSIGNED/PENDING`, WSTG/ASVS/CWE `NOT_AVAILABLE`, CVSS hanya metadata scanner, `COR-C6200D` tetap `INCONCLUSIVE`.
- **Dataset HTTP Phase 5:** schema 17 field (`PHASE5_DATASET_SCHEMA.md`), template 17 kolom 0 baris, inventory (`phase5_dataset_inventory.json`), validator `scripts/validate_http_dataset_phase5.py` (exit 0 `NOT_AVAILABLE`); evaluator Phase 10 exit 2 `NOT_AVAILABLE`/`metrics: null`; `human_labeled_http_findings.csv` sengaja tidak dibuat.
- **Dokumen submisi:** `phase5-target-authorization-status-2026-12-30.md` (status + draft permintaan izin belum dikirim), `phase5-q14-status-2026-12-30.md`, `phase5-author-identity-and-approval-2026-12-30.md`, `phase5-publication-declarations-2026-12-30.md`, `phase5-pdf-express-and-edas-status-2026-12-30.md`, `phase5-submission-checklist-2026-12-30.md`, `phase5-known-limitations-2026-12-30.md`.
- **Preflight lokal:** `scripts/preflight_pdf_phase5_2026-12-30.py` -> 5 dokumen PASS (paper EN/ID 6 halaman, TA 107, Audit 6, VR 5; A4; font tertanam; 0 overflow; 0 kosong; tanpa komentar/tracked changes; paper tanpa nama target/venue); PDF eXpress/EDAS tetap `NOT_EXECUTED`.
- **Integritas & regresi:** `phase5-thesis-and-paper-integrity-audit-2026-12-30.md`; `phase5-software-regression-and-security-2026-12-30.md`: pytest 120 passed/1 warning, frontend 1507 modules, secret scan 9 hit non-kredensial, consistency 67/0/2, API validation PASS (40 path, health 200, `/api/auth/me` 401), model artifact PASS (metrik DS5 tereproduksi), HTTP dataset validator/evaluator NOT_AVAILABLE; temuan: npm audit 16 kerentanan (1 critical/8 high/6 moderate/1 low) dan pip check conflict numpy 1.26.4 vs contourpy>=2.0; `pip-audit` tidak terpasang.
- **Paket Phase 5:** `_build_final_submission_phase5_2026-12-30.py` -> `output/final_submission/` 8 folder (`01_Thesis` ... `08_Quality_Assurance`) + `FINAL_SUBMISSION_README.md`; QA closure Phase 5 `_qa_phase5_closure_2026-12-30.py` terpisah dari QA Phase 3; laporan `phase5-qa-report-2026-12-30.md`, `phase5-submission-package-verification-2026-12-30.md`.
- **Manifest & laporan penutupan:** manifest diperluas dengan Phase 5 docs/scripts/log/backup/paket dan diverifikasi 0 MISSING; laporan 17 bagian `phase5-final-submission-closure-report.md`; keputusan akhir tetap `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED` dengan pemisahan readiness riset/teknis dan submisi/penulis.
- **Yang tidak dilakukan pada Phase 5:** tidak ada pengiriman email Q14/izin, tidak ada submission/upload/bayar/daftar PDF eXpress/EDAS, tidak ada Turnitin, tidak ada live scan baru, tidak ada perubahan dataset/model/hasil eksperimen/template IEEE, tidak ada git commit/push, tidak ada perubahan expected agar QA PASS.
