# Laporan Kesiapan Akhir Proyek CORVUS

**Tanggal:** 30 Desember 2026
**Status keseluruhan:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`
**Q12 (Turnitin/similarity):** `NOT AVAILABLE - INTENTIONALLY DEFERRED`
**Q14 (prior publication TA):** `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`
**Prinsip:** tidak ada data, metrik, bukti, DOI, kebijakan, persetujuan, atau hasil eksternal yang dikarang. Setiap status merujuk artefak nyata di repositori/arsip; yang tidak tersedia ditulis `NOT_AVAILABLE`, `NOT_EXECUTED`, `NOT_VERIFIED`, atau `AUTHOR ACTION REQUIRED`.

## 1. Ringkasan Eksekutif

Finalisasi 30 Desember 2026 telah menyelesaikan pekerjaan teknis dan dokumentasi yang menjadi kewenangan asisten: sinkronisasi Tugas Akhir, rebuild Audit Report dan Validation Report dari canonical metrics, protokol dan rencana ground truth manual, audit RF advisory, investigasi Q14, verifikasi administratif penulis, audit paper EN/ID, scanner konsistensi lintas dokumen otomatis, QA dokumen final, manifest SHA-256, paket `output/final_submission/`, checklist Turnitin, dan laporan ini.

Paket **belum siap submit** karena butir yang menjadi kewenangan penulis dan/atau memerlukan bukti eksternal belum tersedia: Q12 Turnitin (sengaja ditunda), balasan resmi organizer Q14, ground truth manual 44 temuan v7 dan dataset HTTP berlabel manusia (metrik HTTP `NOT_AVAILABLE`), verifikasi identitas/ORCID/persetujuan penulis, surat izin tertulis target, serta konversi PDF eXpress dan submisi EDAS.

## 2. Tujuan, Ruang Lingkup, dan Prinsip Bukti

- Tujuan: memastikan seluruh artefak CORVUS (kode, test, data/model, TA, paper EN/ID, Audit/VR, dokumen pendukung) konsisten, dapat dilacak, dan tidak memuat klaim yang ditarik, sebelum penulis menyelesaikan butir administratif dan eksternal.
- Ruang lingkup: repositori `D:\folsrc\RONINN\CORVUS-P` dan folder `D:\jurnal\conference` (TA, paper, laporan, work_files).
- Prinsip: Claim -> Evidence -> Source Artifact -> Verification Method. Tidak ada retraining model, live scan eksternal baru, destructive testing, git commit/push, perubahan template IEEE, atau penulisan label manual oleh asisten.

## 3. Artefak dan Hash Final

| Berkas | Ukuran | SHA-256 | Status |
|---|---:|---|---|
| `TA DARREL .docx` | 1.181.813 B | `769252444F12D73C69BE78818E4F500D8543397ABDE62A1040EE698255E73CB1` | Final, 676 paragraf/34 tabel/16 gambar |
| `TA DARREL .pdf` | 1.693.842 B | `9EB6958C8611C2A1FB48C7D2D1B4968B56C1872716A472921656A2FFF166B9` | Final, 106 halaman, 0 halaman kosong |
| `draft_conference_english.docx` | 268.868 B | `60ABE9D83C7D2AE792220E7F5E7868C890EAB9528D05B9C23A6875DA4E4B7020` | Final, 6 halaman |
| `draft_conference_english.pdf` | 366.648 B | `17CC441D3522F177F48AFC837B3AABC90DB45468466135E93FE0AEBD4829450A` | Final, 6 halaman |
| `draft_conference_indo.docx` | 265.031 B | `9A6A308B8F152D8C1BA43F1A4648903E703402CB95476212B89910A53B9A0B39` | Final, 6 halaman |
| `draft_conference_indo.pdf` | 363.192 B | `592B17080EA1C861464610ACD84585F9CAF6D83EEF702976AC440921B59A5042` | Final, 6 halaman |
| `Audit_Klarifikasi_15_Pertanyaan.docx` | 47.899 B | `48BD7FF97825E7517B23FA8A8DFABBB487DEB785EF93F36537286B3239EDC95E` | Rebuild final, 6 halaman PDF |
| `Audit_Klarifikasi_15_Pertanyaan.pdf` | 390.213 B | `5E1B1741269DD95084CECED79BA880C592F5A62387D7B404C3D972DEA8E8811B` | Final |
| `Validation_Report.docx` | 47.137 B | `ABDD1B44B23C271ADBDCB4BCBBBDADAA583E2256F614AF3ABABC9864DD5E90CE` | Rebuild final, 5 halaman PDF |
| `Validation_Report.pdf` | 345.970 B | `DD991819D25CD1C5C8321687906BF4612A26681F0F71198E8F9D40ACEE6741FB` | Final |

Artefak immutable (tidak diubah): model `rf_ds5_est100.pkl` `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1` (6.441.161 B); worksheet manual `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D` (0 label); `findings.json` v7 `A11AFD359BE2C11CD77AC9C4A3699E1A9815B430A0EBED47E8E12C4AAC27972F`; `scan.json` v7 `5403FFB2A862F0AECA6055D2344ED9674E2E2AC99E4B4FEF918150850943856C`. Sumber angka: `docs/development/canonical-metrics-2026-12-30.json`.

## 4. Status Repositori dan Lingkungan

- Repositori utama `D:\folsrc\RONINN\CORVUS-P` (backend FastAPI, frontend React/Vite, tests, scripts, experiments, docs, models).
- Folder keluaran `D:\jurnal\conference` berisi TA DOCX/PDF, `output/` (paper, Audit/VR, `work_files/`), dan template IEEE A4 resmi `conference-template-a4.docx` (tidak diubah).
- Tidak ada commit/push git pada sesi ini; seluruh perubahan 30 Des 2026 tersimpan sebagai berkas kerja dan dicatat di manifest.
- `.env` lokal berisi kredensial dan tidak dimasukkan ke manifest, paket final, atau dokumen.

## 5. Backend dan API

Kode final mencakup orkestrasi lima scanner DAST (Nuclei, Dalfox, adapter kompatibel-Loxs, FFuf, SQLMap), Katana, probe DOM Playwright, normalisasi/deduplikasi, rekonsiliasi scanner (`backend/core/scanner_reconciliation.py`), engine validasi temuan berbasis bukti (`backend/core/finding_validation.py`), AI-BRAIN terstruktur (`backend/core/ai_brain.py`), payload RF advisory (`backend/core/confidence.py`), redaksi bukti (`backend/utils/redaction.py`), dan harness eksperimen HTTP Phase 10 (`backend/core/http_validation_experiment.py` + `scripts/evaluate_http_validation_experiment.py`). Perbaikan persistensi `tool_outputs` (`MutableDict.as_mutable(JSON)`), registrasi task Celery (`include=["backend.queue.tasks"]`, `kombu==5.3.6`), dan batas Dalfox/SQLMap terverifikasi lewat test.

## 6. Frontend

Frontend React/Vite sudah memakai label netral untuk RF advisory (`AIBrainValidationCard.jsx`, `VulnDetailModal.jsx`, `findingHelper.js`) dan panel Evidence & Provenance. `npm run build` sukses; tidak ada build error. Pengujian browser E2E baru tidak dijalankan pada finalisasi ini (`NOT_EXECUTED`).

## 7. Pengujian Otomatis dan Build (Bukti Eksekusi)

- Backend: `python -m pytest -o addopts= -q` -> **120 passed, 0 failed, 1 warning (StarletteDeprecationWarning) in 30.44s**; 19 berkas uji; log `output/work_files/_corvus_pytest_2026-12-30_final.log`. Tidak ada test yang dinonaktifkan.
- Frontend: `npm run build` -> **1507 modules transformed, built in 4.79s**; hanya warning Browserslist; log `output/work_files/_corvus_frontend_build_2026-12-30.log`.
- Cakupan regresi mencakup Phase 2/3 AI/RF (14 test), Phase 4/7 rekonsiliasi (12), Phase 10 harness HTTP (6), validasi temuan (17), perbaikan forensik v7 (5), integrasi pipeline scan (1), dan keamanan (4).

## 8. Validasi Temuan Berbasis Bukti

Engine validasi menetapkan empat status bukti: `CONFIRMED`, `LIKELY`, `INCONCLUSIVE`, `REJECTED`. Status operasional dipisahkan: `MANUAL_REVIEW_REQUIRED`, `UNVALIDATED`, `VALIDATION_ERROR`. Severity, confidence, prediksi RF, status manual review, dan pemetaan OWASP AI-assisted tidak menetapkan status validasi bukti. Pada seluruh 44 temuan live v7, status validasi adalah `44/44 INCONCLUSIVE` (0 `CONFIRMED`, 0 `LIKELY`, 0 `REJECTED`).

## 9. AI-BRAIN Terstruktur

AI-BRAIN Phase 6.5 berjalan dengan skema JSON wajib (verdict, is_valid, confidence_score 0,0-1,0), validasi skema, retry korektif maksimum 2 percobaan, kode galat aman, dan refusal diarahkan ke Manual Review tanpa error. Jalur lama `is_tp = is_valid_LLM OR valid_RF` dan `ai_brain_valid = True` pada refusal telah ditarik. Ringkasan operasional terkoreksi v7: 0 validated, 0 TP, 0 FP, 24 `manual_review_required`, 19 `unvalidated`, 1 `validation_error` (`COR-20ECFC`, avg confidence 0,3962); angka 24 bukan 24 temuan tervalidasi.

## 10. Random Forest Advisory dan Evaluasi Source-Domain

- Status: `ADVISORY_ONLY`; `used_for_validation=false`; `ground_truth_for_http=false`; tidak menetapkan verdict/TP/FP dan tidak mengurangi false positive HTTP.
- Model `rf_ds5_est100.pkl` (14 fitur, 100 pohon, `max_depth=15`, `class_weight=balanced`, `random_state=42`) tertaut ke DiverseVul Dataset (330.492 baris, 14 fitur), split 264.393/66.099, refit 0 prediksi berbeda.
- Metrik source-domain (N=66.099, kode sumber C/C++): accuracy 58,66%; precision 7,22%; recall 52,39%; F1 12,69%; FPR 40,96%; CM TN 36.788, FP 25.522, FN 1.804, TP 1.985; baseline mayoritas 94,27% berada di atas akurasi model.
- 13 dari 14 fitur konstan/0,0; importance didominasi `owasp_category` (~1,0); encoding training (kode CWE 1-626) tidak cocok dengan inference (hash bucket MD5).
- Klaim DS-05 (30.000 rekaman) dan akurasi 92,80% ditarik karena dataset/skrip tidak ditemukan dan bertentangan dengan rekaman DB.

## 11. Audit Forensik RF pada Live v7

Formula komposit legacy `CS = 0,50*P_RF + 0,30*S_tool + 0,20*S_DOM` dengan ambang 0,70 memiliki ceiling 0,66 untuk single-tool, sehingga 44/44 temuan berlabel legacy `predicted_class="False Positive"`; raw argmax RF memprediksi kelas 1 untuk 35/44. Keduanya adalah diagnostik legacy, bukan status validasi. Temuan ini dicatat di `rf-advisory-audit-2026-12-30.md`; `scripts/inject_reports.py` (baris 102) yang masih memuat logika legacy sudah diaudit sebagai helper demo/benchmark sintetis non-produksi dan tidak diubah (lihat `known-limitations-2026-12-30.md`).

## 12. Hasil E2E Live v7 (Artefak Historis 26 Des 2026)

- Scan `f4c63427-0bd9-492e-a0d2-102a1aab4d5b`, mode `core`, transport `CELERY`, 704,957 detik, 47 raw findings -> 44 final findings, 135 log, 11 kunci `tool_outputs`.
- Distribusi sumber: FFuf 31, VulnCore 7, heuristic-core 5, adapter kompatibel-Loxs 1. Severity: Informational 27, Low 9, Medium 7, High 1.
- Validasi: 44/44 `INCONCLUSIVE`. Temuan High SQLi `COR-C6200D` tetap `INCONCLUSIVE` dan bukan kerentanan terkonfirmasi. Dua temuan out-of-scope: `COR-84FC60`, `COR-6B1448`.
- Telemetri: 0 `ACTUAL_TELEMETRY`, 14 `HEURISTIC_PROFILE`, 30 `PLACEHOLDER_DEFAULT`; atribut `caido_*` bukan telemetri HTTP aktual.
- Deduplikasi: `is_duplicate=true` pada 43/44 temuan berasal dari riwayat lintas-scan, bukan duplikasi dalam hasil final; 44 hash temuan unik.
- Pemetaan OWASP Top 10 2021 bersifat AI-assisted (bukan validasi independen/ground truth); worksheet manual tidak diubah.
- Kejadian paparan tunnel Cloudflare sekitar 1,5 menit pada 26 Des 2026 telah didisklosikan sebagai pelanggaran prosedur operasional; bukti live v7 adalah artefak historis, bukan hasil scan baru 30 Des 2026.

## 13. Ground Truth Manual 44 Temuan

Worksheet historis `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` tetap 0 label (SHA-256 `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D`, immutable). Template kerja `docs/verifikasi_manual_temuan_live_v7_TEMPLATE_2026-12-30.csv` berisi 44 baris dengan kolom keputusan peninjau kosong; protokol dan kriteria ada di `human-ground-truth-completion-plan-2026-12-30.md` dan `human-labeling-and-review-protocol-2026-12-30.md`. Status: `NOT_AVAILABLE`; tidak ada 44 kerentanan terkonfirmasi dan tidak ada 24 temuan tervalidasi.

## 14. Benchmark 100 Temuan Historis

CSV 100 temuan (38 valid, 62 false positive) berprovenance tidak diketahui dan hanya ilustratif. Pada ambang 0,70, FP ratio turun dari 62,00% menjadi 10,26% (presisi 89,74%, recall 92,11%, F1 90,91%, akurasi 93,00%) - ini perilaku CSV sintetis, bukan kinerja lapangan, mesin bukti, atau RF. Atribusi generator/seed 42, konsensus 40 vs 38, dan estimasi waktu sebagai hasil pengukuran tetap ditarik.

## 15. Eksperimen HTTP Phase 10

Harness `backend/core/http_validation_experiment.py` dan `scripts/evaluate_http_validation_experiment.py` menolak kolom prediksi RF/AI dan mensyaratkan dataset berlabel manusia (sample freeze, bukti mentah teredaksi, minimal dua peninjau blinded, adjudikasi, hash terkunci). Tanpa dataset tersebut statusnya `NOT_AVAILABLE` dan `metrics: null`; tidak ada klaim precision/recall/F1/FPR HTTP.

## 16. Redaksi Bukti, Rekonsiliasi Scanner, dan Keamanan

- Redaksi token/cookie/credential tersedia di `backend/utils/redaction.py` dan diuji; rekonsiliasi scanner mencatat `FORWARDED_CANONICAL`/`MERGED_AS_DUPLICATE`/`DROPPED` beserta alasan.
- Secret scan (`scripts/secret_scan_2026-12-30.py`, log `_secret_scan_2026-12-30.log`): 585 file teks dipindai; 1 `.env` dikecualikan dan tidak dibaca; 7 hit pola semuanya fixture sintetis di `tests/`; 0 credential nyata.
- Tidak ada destructive testing, live scan eksternal baru, atau eksposur kredensial pada finalisasi ini.

## 17. Tugas Akhir

`TA DARREL .docx` / `.pdf`: 49 paragraf diganti, 8 sisipan, 10 sel tabel, 5 tabel cuplikan kode diselaraskan (orchestrator, normalizer, confidence, analyze_findings, DOMValidator), 2 paragraf page-break kosong dihapus; hasil akhir 676 paragraf, 34 tabel, 16 gambar, 106 halaman PDF, 0 halaman kosong; TOC/TOF di-refresh. Istilah stale (`65 test`, `24 validated`, `20 unvalidated`, `validator hibrida`, `is_tp = is_valid_LLM`, `ai_brain_valid = True`, `92,80`, `p_val >= 0.50`, `41,20 detik`) hanya muncul dalam konteks riwayat/ditarik/legacy. Backup pra-revisi: `output/work_files/pre_final_ta_backup_2026-12-30/TA DARREL .docx` (1.065.216 B, SHA-256 `380F355D900FF16A4CF817D12EAD0642F09207D33797A1FB93459EDE72790C40`). Laporan: `ta-final-consistency-and-hash-report-2026-12-30.md`. Persetujuan pembimbing di luar lingkup verifikasi.

## 18. Paper Conference EN/ID

Kedua paper final 6 halaman (batas 6), 100 paragraf, 3 tabel, 3 gambar, 30 referensi dengan semua `[1]`-`[30]` tersitasi dan 0 sitasi di luar rentang; template IEEE A4 resmi tidak diubah; tanpa nama/domain target (`suarapipa`) maupun venue target (`icsintexa`) di dalam naskah. Klaim sesuai canonical: 120 test, 44/44 `INCONCLUSIVE`, 0 validated/24 manual review/19 unvalidated/1 validation_error, RF `ADVISORY_ONLY`, metrik DiverseVul source-domain, benchmark ilustratif, HTTP `NOT_AVAILABLE`, OWASP mapping AI-assisted, pengungkapan pelanggaran prosedural tunnel. Penulis tercantum: Darrel Khayru Adityansah (corresponding), Rakhmad Maulidi, Dedi Agung Prabowo; verifikasi identitas/ORCID/persetujuan tetap `AUTHOR ACTION REQUIRED`. Paper menyebut "written authorization" berdasarkan atestasi penulis; surat tertulis tidak ditemukan untuk diverifikasi asisten. Laporan: `paper-consistency-and-hash-report-2026-12-30.md`.

## 19. Audit Report dan Validation Report

- Audit Report (`Audit_Klarifikasi_15_Pertanyaan.docx/.pdf`, 6 halaman) dibangun ulang dari canonical metrics oleh `build_audit_final_2026-12-30.py`; memuat 11 VERIFIED / 3 PARTIALLY VERIFIED / 1 NOT AVAILABLE, status TA terbaru (106 halaman, 676 paragraf), dan baris "hash penuh di manifest dan readiness report".
- Validation Report (`Validation_Report.docx/.pdf`, 5 halaman) dibangun ulang oleh `build_validation_final_2026-12-30.py`; memuat 44/44 INCONCLUSIVE, RF ADVISORY_ONLY, metrik HTTP NOT_AVAILABLE.
- Generator lama (`_ar_*.py`, `build_validation.py`) dan laporan lama diarsipkan di `output/work_files/pre_final_reports_2026-12-30/`; tidak dipakai sebagai sumber aktif.

## 20. Rekap 15 Pertanyaan Klarifikasi

Rekap final: **11 VERIFIED** (Q2-Q11 dan Q15; Q9 terverifikasi untuk integrasi teknis, Q15 untuk desain final), **3 PARTIALLY VERIFIED** (Q1, Q13, Q14), **1 NOT AVAILABLE** (Q12). Q1 (email/ORCID penulis) dan Q13 (persetujuan tertulis/verifikasi ulang metadata penulis) diturunkan menjadi PARTIALLY VERIFIED karena ORCID, persetujuan tertulis, dan verifikasi ulang metadata penulis belum ada.

## 21. Q14 - Kebijakan Prior Publication TA

Status: `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`. Investigasi 30 Des 2026 atas situs resmi ICSINTEXA 2027, halaman kontak, WordPress REST pages, dan kebijakan IEEE menemukan syarat paper original/unpublished dan similarity <=30%, tetapi tidak ada klausa eksplisit tentang TA yang belum dipublikasikan. Empat pertanyaan spesifik dan draf email ke `icsintexa@uniba-bpn.ac.id` tersedia di `q14-prior-publication-investigation-2026-12-30.md` (decision record `Q14-DR-2026-12-30`) dan `author-action-q14-organizer-email-2026-12-30.md`; email belum dikirim dan balasan resmi belum ada. Status tidak dinaikkan tanpa balasan tertulis.

## 22. Verifikasi Administratif Penulis dan Surat Izin Tertulis

`author-administrative-verification-2026-12-30.md` mencatat: nama/urutan penulis/afiliasi/email baru tercantum di builder paper dan belum diverifikasi ulang terhadap dokumen resmi; ORCID `PENDING/NOT_AVAILABLE`; persetujuan tertulis seluruh penulis `NOT_FOUND`; persetujuan pembimbing `NOT_FOUND`; COI/ethical/funding/AI-use/data availability `PENDING`. Surat izin tertulis target tidak ditemukan di berkas yang dapat diakses asisten; satu-satunya bukti adalah `docs/authorizations/USER_ATTESTATION_2026-12-26.md` yang mencatat izin lisan dan surat tertulis masih diproses pada 26 Des 2026. Status: `AUTHOR ACTION REQUIRED - WRITTEN AUTHORIZATION EVIDENCE NOT FOUND`.

## 23. Q12 - Turnitin dan Pengecualian

Q12 berstatus `NOT AVAILABLE - INTENTIONALLY DEFERRED`. Tidak ada laporan similarity; tidak ada klaim lolos <=30%. Checklist pengecualian dan prosedur penulis ada di `turnitin-exclusion-checklist-2026-12-30.md`. Q12 adalah satu-satunya butir yang boleh dikecualikan dari target "READY FOR SUBMISSION - EXCEPT TURNITIN", tetapi tidak dihitung selesai; status keseluruhan tetap `NOT READY FOR SUBMISSION`.

## 24. Integrasi, Keamanan, dan Regresi

`integration-security-regression-report-2026-12-30.md` mencatat status jujur: backend tests `PASSED` (120 passed, 0 failed, 1 warning), frontend build `PASSED` (1507 modules), secret scan `PASSED` (0 credential nyata; 7 hit sintetis), regresi Phase 2-12 `PASSED`. Yang tidak dijalankan: live scan eksternal baru `NOT_EXECUTED` (bukti live v7 historis), destructive testing `NOT_EXECUTED`, PDF eXpress `NOT_EXECUTED`, EDAS `NOT_EXECUTED`, Turnitin `NOT_AVAILABLE`. Aktivitas `NOT_EXECUTED` tidak dihitung sebagai lulus.

## 25. QA Dokumen, Konsistensi, Manifest, dan Paket Final

- Automated consistency scanner: `scripts/check_document_consistency_2026-12-30.py`; memeriksa canonical metrics, kehadiran angka/istilah wajib, konteks istilah yang ditarik (block-aware per paragraf/baris tabel), larangan nama target/venue di paper, dan hash paper/TA/model/worksheet/Audit/VR terhadap canonical JSON. Log `output/work_files/_consistency_check_2026-12-30.log`; laporan `cross-document-consistency-report-2026-12-30.md`.
- QA dokumen final: `output/work_files/_qa_final_docs_2026-12-30.py`; memeriksa keberadaan, ukuran, hash, jumlah paragraf/tabel/gambar, halaman PDF, halaman kosong, sitasi `[1]`-`[30]`, istilah wajib, dan keutuhan paket `final_submission`. Log `_qa_final_docs_2026-12-30.log`; laporan `document-qa-report-2026-12-30.md`.
- Manifest SHA-256: `output/work_files/_manifest_refresh_2026-12-26.py` diperluas untuk seluruh artefak final 30 Des 2026 (TA + backup + skrip revisi, generator final, canonical JSON, template CSV, dokumen baru, log, arsip `pre_final_reports_2026-12-30`, dan paket `final_submission`), lalu dijalankan ulang; hasil di `_manifest_hash_2026-12-26.txt` dengan status 0 MISSING.
- Paket final: `D:\jurnal\conference\output\final_submission\` dengan subfolder `01_Thesis/`, `02_Paper_EN/`, `03_Paper_ID/`, `04_Audit_Report/`, `05_Validation_Report/`, `06_Documentation/`, `07_Evidence/`, `08_Quality_Assurance/`, dan `FINAL_SUBMISSION_README.md`; hanya berisi artefak final (tanpa draft lama, `.env`, dataset/model besar, atau data sensitif).

## 26. Gap, Risiko Tersisa, dan AUTHOR ACTION REQUIRED

1. **Ground truth manual 44 temuan v7** belum ada (`NOT_AVAILABLE`); isi worksheet/template dengan bukti langsung, prioritaskan High SQLi `COR-C6200D` dan 24 manual review.
2. **Dataset HTTP berlabel manusia** belum ada; jalankan protokol Phase 10; sampai itu metrik HTTP `NOT_AVAILABLE`.
3. **Q14** menunggu balasan resmi organizer; kirim 4 pertanyaan spesifik dan simpan bukti.
4. **Identitas/ORCID/persetujuan penulis** dan pernyataan COI/ethical/funding/AI-use/data availability belum diverifikasi.
5. **Surat izin tertulis** tidak ditemukan untuk diverifikasi asisten; lampirkan dan pastikan pernyataan paper akurat.
6. **PDF eXpress (`73781X`) dan EDAS (`N35125`)** belum dijalankan (`NOT_EXECUTED`).
7. **Q12 Turnitin** `NOT AVAILABLE - INTENTIONALLY DEFERRED`; jalankan melalui prosedur resmi sebelum submisi.
8. **Provenance DB live PostgreSQL** dan skrip batch asli DS5 tidak tersedia lokal; reproduksi memakai arsip `_repro_split.py`/`_repro_ds5.py` (refit 0 prediksi berbeda).
9. **Model RF** lemah pada domain sumber (di bawah baseline mayoritas) dan encoding training-inference tidak cocok; tetap `ADVISORY_ONLY`, tidak boleh diklaim sebagai validator HTTP.

## 27. Gate Kesiapan Final

| Gate | Status | Bukti / Catatan |
|---|---|---|
| Software (implementasi) | `PASS` | Kode Phase 1-12, validasi 4 status, AI-BRAIN terstruktur, RF advisory, harness HTTP |
| Backend QA | `PASS` | 120 passed, 0 failed, 1 warning; log final 30 Des 2026 |
| Frontend QA | `PASS` (build) | 1507 modules, 4.79s; warning Browserslist; browser E2E baru `NOT_EXECUTED` |
| Integration | `PASS` | Pipeline integration test lulus; E2E live v7 historis terverifikasi (artefak immutable) |
| TA | `PASS` (konsistensi internal) | 676 paragraf/34 tabel/16 gambar/106 halaman; 0 halaman kosong; hash final |
| Paper EN | `PASS` (konsistensi internal) | 6 halaman; 30 referensi tersitasi; hash final; tanpa nama target/venue |
| Paper ID | `PASS` (konsistensi internal) | 6 halaman; selaras dengan EN; hash final |
| Audit Report | `PASS` | Rebuild dari canonical; 6 halaman; hash final |
| Validation Report | `PASS` | Rebuild dari canonical; 5 halaman; hash final |
| RF evaluation | `PASS` (source-domain) | DiverseVul 66.099 uji, metrik terverifikasi; `ADVISORY_ONLY`; bukan metrik HTTP |
| HTTP ground truth | `NOT_AVAILABLE` | Dataset berlabel manusia belum ada; `metrics: null`; AUTHOR ACTION REQUIRED |
| Q14 | `PARTIALLY VERIFIED` | Organizer confirmation pending; email belum dikirim |
| Author identity | `AUTHOR ACTION REQUIRED` | Nama/afiliasi/email/ORCID/persetujuan belum terverifikasi |
| Written permission | `AUTHOR ACTION REQUIRED` | `WRITTEN AUTHORIZATION EVIDENCE NOT FOUND` di berkas yang dapat diakses asisten |
| PDF eXpress | `NOT_EXECUTED` | ID `73781X`; hasil konversi belum ada |
| EDAS | `NOT_EXECUTED` | `N35125`; receipt submisi belum ada |
| Turnitin | `EXCLUDED` | Q12 `NOT AVAILABLE - INTENTIONALLY DEFERRED`; tidak dihitung lulus |

**Kesimpulan kesiapan:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`. Pekerjaan ilmiah, kode, pengujian, paper EN/ID, TA, Audit/VR, QA, dan manifest telah selesai serta konsisten, tetapi gate `HTTP ground truth`, `Q14`, `Author identity`, `Written permission`, `PDF eXpress`, `EDAS`, dan `Turnitin` belum tertutup. Status dapat berubah menjadi `READY FOR SUBMISSION - EXCEPT TURNITIN` hanya setelah gate penulis/eksternal selain Turnitin dipenuhi dengan bukti yang dapat diverifikasi; `READY FOR SUBMISSION` penuh hanya setelah Q12 juga tersedia dan memenuhi ambang resmi.
