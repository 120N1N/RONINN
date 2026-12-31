# Phase 5 - Laporan Penutupan Submisi Final CORVUS (30 Desember 2026)

**Putusan akhir:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`
**Cakupan:** Phase 5 Final Submission Completion; Turnitin (Q12) dikecualikan dan bukan blocker.
**Dasar angka:** `docs/development/canonical-metrics-2026-12-30.json` dan register revisi terkontrol `output/work_files/_phase5_controlled_revision_register_2026-12-30.json`.

## 1. Executive Summary

Phase 5 menyelesaikan seluruh pekerjaan yang dapat dilakukan tanpa mengarang bukti: audit 44 temuan, schema/inventory/validator dataset HTTP 17 field, revisi terkontrol klaim izin tertulis dan metadata, draft permintaan izin target, dokumen Q14/identitas/deklarasi/PDF eXpress/EDAS, preflight PDF lokal, rebuild paket 8 folder, regression/QA, dan manifest. Klaim "written authorization" yang tidak terverifikasi sudah dikoreksi ke izin lisan yang diatribusikan penulis (surat tertulis belum tersedia) pada paper EN/ID, TA, dan baris Q9 Audit Report; semua versi lama dibackup.

Tidak ada bukti baru yang mengubah status ilmiah atau administratif: 44/44 temuan tetap `INCONCLUSIVE`; 0 label manusia; dataset HTTP/Phase 10 tetap `NOT_AVAILABLE` (`metrics: null`); RF tetap `ADVISORY_ONLY`; Q14 tetap `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`; Q12 `NOT AVAILABLE`; izin tertulis target, ORCID/persetujuan penulis, deklarasi publikasi, PDF eXpress, dan EDAS tetap memerlukan tindakan pemilik proyek. Keputusan jujur: **`NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`** dengan pemisahan readiness riset/teknis dan submisi/penulis pada Bagian 17.

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Verifikasi baseline Phase 4 | Laporan Phase 4 tidak ada; baseline Phase 3 terverifikasi (manifest 483/483, paket 63 file, hash canonical cocok) | Bagian 2; `phase5-baseline-verification-2026-12-30.md` | `NOT AVAILABLE` (Phase 4) / `VERIFIED` (baseline Phase 3) | Tidak ada |
| Audit human ground truth 44 temuan | 44/44 `INCONCLUSIVE`; 0 label; Reviewer A/B/adjudikasi pending; WSTG/ASVS/CWE NOT_AVAILABLE; `COR-C6200D` tetap INCONCLUSIVE | Bagian 3; `phase5-human-ground-truth-audit-2026-12-30.md`; JSON mesin | `HUMAN_GROUND_TRUTH_PENDING` | Pelabelan manusia dua reviewer + adjudikasi |
| Dataset HTTP Phase 5 17 field | Schema/template/inventory/validator dibuat; 0 baris; dataset berlabel tidak dibuat | Bagian 4; `experiments/http_validation/` | `NOT_AVAILABLE` | Kumpulkan data berlabel berbasis bukti jika ingin Phase 10 |
| Evaluasi Phase 10 | Evaluator exit 2: `NOT_AVAILABLE`, `metrics: null` | Bagian 5; log evaluator | `NOT_AVAILABLE` | Menunggu dataset lolos gate |
| Otorisasi target | Surat tertulis tidak tersedia; klaim dikoreksi terkontrol (8 artefak, backup, hash lama/baru); draft permintaan izin dibuat belum dikirim | Bagian 6; `phase5-target-authorization-status-2026-12-30.md`; register revisi | `BLOCKED` / `AUTHOR ACTION REQUIRED` | Kirim draft izin, simpan bukti, atau putuskan pemakaian data live v7 |
| Q14 ICSINTEXA | Situs/venue diverifikasi ulang; tidak ada klausul khusus TA; email 4 pertanyaan belum dikirim | Bagian 7; `phase5-q14-status-2026-12-30.md`; draft email | `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING` | Setujui & kirim email; simpan balasan resmi |
| Identitas & persetujuan penulis | Data aktual dokumen dicatat; ORCID/email/persetujuan tertulis/CRediT belum ada | Bagian 8; `phase5-author-identity-and-approval-2026-12-30.md` | `PARTIALLY VERIFIED` (Q1/Q13) | Konfirmasi identitas, ORCID, persetujuan tertulis |
| Deklarasi publikasi | Tidak ada klaim COI/etik/funding/AI/data/lisensi tanpa bukti; placeholder disiapkan | Bagian 9; `phase5-publication-declarations-2026-12-30.md` | `NOT_DECLARED - AUTHOR ACTION REQUIRED` | Isi deklarasi faktual dan revisi terkontrol |
| Audit integritas tesis & paper | Preflight 5 dokumen PASS; consistency 67/0/2; klaim terlarang terkendali; metadata bersih | Bagian 10; `phase5-thesis-and-paper-integrity-audit-2026-12-30.md` | `PASS` (lokal) | Review manusia & format akhir |
| IEEE PDF eXpress | Preflight lokal PASS; tidak ada upload/PASS resmi | Bagian 11; `phase5-pdf-express-and-edas-status-2026-12-30.md` | `NOT_EXECUTED - NOT_VERIFIED` | Penulis upload ke ID `73781X`, simpan laporan PASS |
| EDAS | Halaman EDAS redirect login; belum ada submission ID/receipt/bayar/copyright | Bagian 12; `phase5-pdf-express-and-edas-status-2026-12-30.md` | `NOT_EXECUTED - NOT_VERIFIED` | Penulis submit via `N35125` setelah all-clear |
| Paket submisi final | Rebuild 8 folder Phase 5 + README hash; tanpa `.env`/DB/model/dataset/evidence mentah/draft lama; QA paket | Bagian 13; `phase5-submission-package-verification-2026-12-30.md`; QA log | `PASS` (paket) | Tidak ada untuk paket; submit hanya setelah blocker selesai |
| Regression & QA keamanan | pytest 120 passed/1 warning; frontend 1507 modules; secret scan 9 non-kredensial; API/model/dataset PASS; consistency 67/0/2; npm audit 16 kerentanan + pip check conflict | Bagian 14; `phase5-software-regression-and-security-2026-12-30.md`; log | `PASS WITH FINDINGS` | Putuskan perbaikan dependensi frontend/Python |
| Manifest SHA-256 | Diperbarui dengan Phase 5 docs/scripts/logs/backup/paket; diverifikasi 0 MISSING | Bagian 15; `output/work_files/_manifest_hash_2026-12-26.txt` | `VERIFIED` | Tidak ada |

## 2. Phase 4 Baseline Verification

Tidak ditemukan laporan Phase 4 aktual (`*phase4*` kosong; laporan penutupan terbaru adalah Phase 3). Verifikasi baseline dilakukan read-only terhadap state final Phase 3 sebelum perubahan Phase 5.

| Item | Expected | Actual | Evidence | Status |
|---|---|---|---|---|
| Laporan Phase 4 | Ada | Tidak ada | Pencarian repo `*phase4*` kosong | `NOT AVAILABLE` |
| Manifest baseline | 483 entri, 0 missing, SHA `F528E76A...693172C` | 483/483 OK, 0 missing | `output/work_files/pre_phase5_qa_backup_2026-12-30/_manifest_hash_2026-12-26.txt` | `VERIFIED` |
| Paket baseline | 63 file, struktur Phase 3 | 63 file; backup lengkap | `pre_phase5_package_backup_2026-12-30/` | `VERIFIED` |
| Hash dokumen pra-revisi | Cocok canonical | EN `60ABE9D8...7020`; ID `9A6A308B...0B39`; TA `76925244...73CB1`; Audit `48BD7FF9...C95E`; VR `ABDD1B44...90CE` (+ PDF) | Backup `pre_phase5_papers_backup_2026-12-30/`, `pre_phase5_ta_reports_backup_2026-12-30/` | `VERIFIED` |
| Artefak immutable | Cocok canonical | model `A9C8DC01...36D1` 6.441.161 B; worksheet `590DA86C...A3D`; findings v7 `A11AFD35...972F`; scan v7 `5403FFB2...856C` | Hash file aktual | `VERIFIED` |
| Baseline tests/build/QA | 120 passed/1 warning; 1507 modules; consistency 67/0/2; QA 153/0; closure 170/0 | Sesuai | Log backup `pre_phase5_qa_backup_2026-12-30/` | `VERIFIED` |
| Ground truth/HTTP/izin baseline | 0 label; dataset tidak ada; hanya atestasi lisan | Sesuai | Reconciliation CSV, worksheet, `docs/authorizations/` | `VERIFIED` (status belum berubah) |

## 3. Human Ground Truth Status

**Status:** `HUMAN_GROUND_TRUTH_PENDING`. Audit lengkap 44 temuan ada di `phase5-human-ground-truth-audit-2026-12-30.md` (tabel ringkas + detail per temuan + JSON mesin `_phase5_human_ground_truth_audit_2026-12-30.json`), dihasilkan `scripts/audit_human_ground_truth_phase5_2026-12-30.py` secara read-only dari reconciliation CSV dan `findings.json`.

| Aspek | Hasil | Bukti |
|---|---|---|
| Total temuan | 44 | JSON audit `summary.total=44` |
| Status validasi final | 44 `INCONCLUSIVE`; 0 `CONFIRMED`; 0 `LIKELY`; 0 `REJECTED` | Reconciliation `analysis_validation_status` |
| Label manusia | 0/44 (`manual_label`, `manual_notes`, `reviewer`, `reviewed_at` kosong) | CSV; worksheet 0 label |
| Reviewer A / Reviewer B / adjudikasi | `PENDING_NOT_ASSIGNED` / `PENDING_NOT_ASSIGNED` / `PENDING` | Audit JSON (tidak ada identitas dikarang) |
| OWASP WSTG / ASVS / CWE | `NOT_AVAILABLE` untuk 44/44 (tidak diturunkan dari severity/scanner/kategori) | Audit JSON & MD |
| CVSS | Nilai scanner dicatat apa adanya (mis. `COR-C6200D` 7.5) sebagai metadata scanner, bukan bukti tervalidasi | Kolom `cvss` reconciliation |
| Provenance telemetri | `PLACEHOLDER_DEFAULT` 30; `HEURISTIC_PROFILE` 14; `ACTUAL_TELEMETRY` 0 | Reconciliation |
| Status operasional | `manual_review_required` 24; `unvalidated` 19; `validation_error` 1 (`COR-20ECFC`); 0 validated/TP/FP | Canonical `e2e_v7` |
| Severity/scanner | Informational 27/Low 9/Medium 7/High 1; ffuf 31/vulncore 7/heuristic-core 5/loxs 1 | Audit summary |
| `COR-C6200D` | High SQL Injection, loxs, endpoint `https://suarapipa.com`, parameter `email`; payload apostrophe; tanpa status/length; missing raw request/response body/headers/soft-404/differential proof; `analysis_sqlmap_comparability=NOT_COMPARABLE` | Audit detail; reconciliation |
| Dedup | `is_duplicate=true` 43/44 cross-scan; canonical lintas-scan; 44 hash unik | Reconciliation |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Audit 44 temuan | Semua kolom wajib per temuan terisi; 44/44 INCONCLUSIVE; reviewer/WSTG/ASVS/CWE pending/NOT_AVAILABLE | MD 95 KB + JSON 109 KB; QA checks PASS | `HUMAN_GROUND_TRUTH_PENDING` | Reviewer manusia A/B, adjudikasi, bukti HTTP mentah; jangan promosikan status tanpa bukti |

## 4. HTTP Dataset Status

**Status:** `NOT_AVAILABLE`. Schema 17 field Phase 5 (`record_id` ... `provenance_status`) defined in `experiments/http_validation/PHASE5_DATASET_SCHEMA.md`; template 17 kolom 0 baris `TEMPLATE_phase5_human_labeled_http_findings.csv`; inventory `phase5_dataset_inventory.json`; validator `scripts/validate_http_dataset_phase5.py`. File `human_labeled_http_findings.csv` sengaja tidak dibuat.

| Kategori | Baris | Aturan |
|---|---:|---|
| `HISTORICAL_REAL_EVIDENCE` | 0 | Butuh raw HTTP request/response + provenance/lisensi; 44 temuan v7 tidak memenuhi |
| `PUBLIC_LICENSED_DATASET` | 0 | Butuh lisensi eksplisit |
| `AUTHORIZED_LAB_BENCHMARK` | 0 | Butuh otorisasi lab + setup reproducible |
| `SYNTHETIC` | 0 | Wajib `SYNTHETIC_NOT_GROUND_TRUTH`; tidak boleh menjadi ground truth nyata |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Schema/template/inventory/validator 17 field | Dibuat; validator exit 0 `STATUS=NOT_AVAILABLE ROWS=0 ERRORS=0` | `PHASE5_DATASET_SCHEMA.md`; template; inventory; `_phase5_http_dataset_validator_2026-12-30.log` | `NOT_AVAILABLE` | Isi dataset hanya dengan bukti sah, dua reviewer, adjudikasi, lisensi, tanpa leakage split |
| Pemisahan kategori & synthetic | Terdokumentasi; validator menolak SYNTHETIC sebagai ground truth nyata dan mendeteksi leakage split | Validator code + schema | `VERIFIED` (desain) | — |

## 5. Phase 10 Evaluation Status

**Status:** `NOT_AVAILABLE`; `metrics: null`; RF tetap `ADVISORY_ONLY` (`used_for_validation=false`, `ground_truth_for_http=false`).

| Gate | Status | Bukti |
|---|---|---|
| Label berbasis evidence | `FAIL` | 0 label; 44 temuan INCONCLUSIVE tanpa raw HTTP |
| Provenance/lisensi jelas | `FAIL` | Tidak ada dataset |
| Tanpa duplikasi/leakage lintas split | `PASS` (vakum, validator siap) | Validator 0 error |
| Dataset reproducible | `FAIL` | Tidak ada file dataset |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Jalankan evaluator Phase 10 | Exit 2; `{"status":"NOT_AVAILABLE","reason":"human_labeled_dataset_file_not_found","metrics":null}` | `_phase5_http_experiment_evaluator_2026-12-30.log` | `NOT_AVAILABLE` | Ulangi hanya setelah dataset lolos validator; jangan pakai angka sintetis sebagai hasil bidang |

## 6. Target Authorization Status

**Status:** `WRITTEN AUTHORIZATION NOT AVAILABLE - AUTHOR ACTION REQUIRED`. Bukti satu-satunya: `docs/authorizations/USER_ATTESTATION_2026-12-26.md` (izin lisan penulis; menyatakan baseline non-intrusif), kontradiksi dengan `docs/TARGET_AUTHORIZATION.md` yang mencatat scan aktif `57a83320-32a6-4375-9338-8aad5a2a303c` 494.833 dtk 44 temuan dan live v7 lima scanner.

Revisi terkontrol (generator `_revise_phase5_authorization_2026-12-30.py`; register `_phase5_controlled_revision_register_2026-12-30.json`) mengganti klaim "granted written authorization / letter held by author" dan padanan Indonesia/TA menjadi izin lisan yang diatribusikan penulis + surat tertulis belum tersedia untuk verifikasi; metadata subject paper dibersihkan dari nama venue; metadata title/keywords TA diselaraskan; baris Q9 Audit Report diperbarui. Backup dan hash lama/baru lengkap (Bagian 15 & dokumen status).

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Backup versi pra-revisi | 5 folder backup + arsip README; hash cocok | `_phase5_backup_verification_2026-12-30.json` | `VERIFIED` | — |
| Koreksi klaim izin paper EN/ID, TA, Audit Report | 8 artefak berubah; ukuran/halaman tercatat (TA 107 hal); regenerasi Word COM; TOC TA refresh | Register revisi; hash baru di canonical | `VERIFIED` (terkontrol) | Review penulis atas wording final |
| Draft permintaan izin tertulis target | Draft surat/email 4 pertanyaan tersedia; BELUM DIKIRIM | `phase5-target-authorization-status-2026-12-30.md` Bagian 4 | `AUTHOR ACTION REQUIRED - NOT SENT` | Isi data benar, kirim, simpan bukti; lampirkan surat bila diperoleh |
| Kontradiksi scope izin lisan vs scan aktif | Masih terbuka; tidak ada bukti tertulis | `USER_ATTESTATION` vs `TARGET_AUTHORIZATION.md` | `BLOCKED` | Selesaikan dengan konfirmasi tertulis atau keputusan pemakaian data live v7 |

## 7. ICSINTEXA Q14 Status

**Status:** `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`. Email **belum dikirim** (`AUTHOR ACTION REQUIRED - EMAIL NOT SENT`).

| Item | Expected | Actual | Evidence | Status |
|---|---|---|---|---|
| Venue/tenggat | ICSINTEXA 2027, IEEE 73781X, Balikpapan 14-15 Apr 2027; Full paper 15 Jan 2027, Acceptance 15 Feb 2027, Registration 1 Mar 2027, Camera-ready 10 Mar 2027 | Sesuai | Situs resmi, verifikasi ulang 30 Des 2026 | `VERIFIED` |
| Aturan naskah | Original/unpublished, template IEEE, Inggris, similarity <=30% (final <30%), maks. 6 halaman, 1 registrasi = 1 paper | Sesuai | Situs resmi | `VERIFIED` |
| Konversi/upload | PDF eXpress `73781X`, EDAS `N35125` | Sesuai | Situs resmi; EDAS redirect login | `VERIFIED` (ID/URL) |
| Klausul khusus TA | Ada pernyataan | Tidak ditemukan | Situs resmi | `PARTIALLY VERIFIED` (tidak ada klausul bukan berarti diizinkan) |
| Email 4 pertanyaan | Terkirim + balasan resmi | Draft ada, belum dikirim, belum ada balasan | `author-action-q14-organizer-email-2026-12-30.md`; `phase5-q14-status-2026-12-30.md` | `PARTIALLY VERIFIED - PENDING` |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Verifikasi ulang kebijakan resmi | Fakta venue/tenggat/aturan/ID terkonfirmasi; tidak ada klausul TA | `phase5-q14-status-2026-12-30.md` | `PARTIALLY VERIFIED` | Kirim email 4 pertanyaan ke `icsintexa@uniba-bpn.ac.id` dari email resmi; simpan bukti kirim/balasan |
| Status Q14 | Tidak diubah tanpa balasan resmi | Canonical | `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING` | Perbarui hanya setelah balasan eksplisit |

## 8. Author Identity and Approval Status

**Status:** Q1 dan Q13 `PARTIALLY VERIFIED - AUTHOR CONFIRMATION/APPROVAL REQUIRED`.

| Field | Nilai tercantum aktual | Sumber | Status |
|---|---|---|---|
| Penulis 1 / korespondensi | Darrel Khayru Adityansah; NIM 2311102122; `darrelkhayru@student.telkomuniversity.ac.id` | Paper EN/ID, TA | `PARTIALLY VERIFIED` (belum diverifikasi independen; email belum diverifikasi) |
| Penulis 2 / 3 | Rakhmad Maulidi; Dedi Agung Prabowo | Paper EN/ID (halaman judul + metadata author) | `PARTIALLY VERIFIED` (perlu konfirmasi & persetujuan tertulis) |
| Afiliasi | Telkom University, Purwokerto Campus / Universitas Telkom Kampus Purwokerto | Paper, TA | `PARTIALLY VERIFIED` |
| ORCID | Tidak dicantumkan | Tidak ada | `NOT AVAILABLE` |
| Email penulis 2/3 | Tidak dicantumkan | Paper | `NOT AVAILABLE` |
| Persetujuan tertulis co-author/pembimbing | Tidak ada | Tidak ada di repo | `BLOCKED` |
| CRediT / kontribusi | Tidak ada | Paper/TA | `BLOCKED` |
| Metadata TA last_modified_by | `Dhinda AC` | Core properties TA | Dicatat faktual; bukan penulis yang diklaim |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Audit identitas & persetujuan | Tabel field aktual + placeholder; tidak ada ORCID/email/persetujuan dikarang | `phase5-author-identity-and-approval-2026-12-30.md` | `PARTIALLY VERIFIED` | Konfirmasi nama/urutan/afiliasi/email; kumpulkan ORCID, verifikasi email, persetujuan tertulis penulis 2/3 & pembimbing, CRediT |

## 9. Publication Declaration Status

**Status:** `NOT_DECLARED - AUTHOR ACTION REQUIRED`. Tidak ada pernyataan COI, etik, funding, AI-use, ketersediaan data, kode/lisensi di paper/TA/Audit/VR revisi; dokumen tidak membuat klaim tersebut.

| Deklarasi | Klaim saat ini | Status | Tindakan |
|---|---|---|---|
| COI | Tidak ada | `NOT_DECLARED` | Konfirmasi faktual lalu isi |
| Etik/ethical approval | Tidak ada | `NOT_DECLARED` | Konfirmasi kebutuhan etik |
| Funding | Tidak ada | `NOT_DECLARED` | Nyatakan sumber dana/tidak ada hanya jika benar |
| Publikasi sebelumnya | Manuskrip konferensi; TA belum dipublikasikan | `PARTIALLY VERIFIED` | Tunggu balasan Q14 |
| AI generatif | Tidak ada | `NOT_DECLARED` | Ikuti pedoman IEEE/venue, deklarasikan jika wajib |
| Data availability | Tidak ada | `NOT_DECLARED` | Jujur soal keterbatasan izin target |
| Kode/lisensi | Tidak ada | `NOT_DECLARED` | Tetapkan lisensi/pernyataan ketersediaan kode |
| Consent partisipan | Tidak ada | `NOT_APPLICABLE_PENDING_CONFIRMATION` | Konfirmasi ada/tidak data personal |
| Acknowledgment | Tidak ada | `NOT_DECLARED` | Jangan sebut pihak tanpa izin |
| CRediT | Tidak ada | `NOT_DECLARED` | Lengkapi bersama persetujuan penulis |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Audit deklarasi | 10 deklarasi dipetakan; placeholder disiapkan; tidak ada klaim tanpa bukti | `phase5-publication-declarations-2026-12-30.md` | `NOT_DECLARED` | Penulis konfirmasi & isi; revisi terkontrol baru bila teks ditambahkan |

## 10. Thesis and Paper Integrity Audit

**Status:** `PASS - LOCAL INTEGRITY AUDIT` (bukan pengganti review manusia, similarity, atau PDF eXpress resmi).

| Item | Expected | Actual | Evidence | Status |
|---|---|---|---|---|
| Paper EN/ID | 6 halaman; A4; font tertanam; 0 overflow; 0 kosong; 3 tabel; 3 gambar; 30 referensi [1]-[30]; tanpa komentar/tracked changes | Sesuai | `_phase5_pdf_preflight_2026-12-30.json`; `build_papers.py` 30 cited 0 uncited | `VERIFIED` |
| Paper tanpa nama target/venue | 0 hit | 0 hit di teks & metadata; subject EN `Conference manuscript (camera-ready candidate)`, ID `Terjemahan referensi paper konferensi (versi Indonesia)` | Preflight | `VERIFIED` |
| TA | 676 paragraf; 34 tabel; 16 inline shape; 107 halaman; 0 kosong; A4 portrait/landscape tabel; title terkoreksi | Sesuai | Preflight | `VERIFIED` |
| Audit/VR | 6/5 halaman; A4; font tertanam; 0 overflow; 0 kosong | Sesuai | Preflight | `VERIFIED` |
| Konsistensi lintas dokumen | 0 FAIL | `TOTAL PASS=67 FAIL=0 WARN=2` (2 WARN = hash findings/scan didelegasikan ke manifest) | `_consistency_check_2026-12-30_phase5.log` | `VERIFIED` |
| RF advisory | `ADVISORY_ONLY`; bukan validator/pengurang FP HTTP; `used_for_validation=false`; `ground_truth_for_http=false` | Sesuai di semua dokumen | Canonical; consistency scanner | `VERIFIED` |
| DS5 metrics | Acc 58,66%; Prec 7,22%; Recall 52,39%; F1 12,69%; FPR 40,96%; baseline 94,27%; TN 36.788/FP 25.522/FN 1.804/TP 1.985 | Tereproduksi dari model & test split | `_phase5_model_artifact_2026-12-30.log` | `VERIFIED` |
| 13/14 fitur konstan & encoding | Dijelaskan; `owasp_category` dominan; training CWE 1-626 vs inference MD5 hash bucket | Sesuai canonical & dokumen | Canonical `rf`; `phase5-known-limitations` | `VERIFIED` |
| Klaim ditarik | 92,80% DS-05 ditarik; benchmark 100 sintetis bukan field performance; 24 validated bukan klaim aktif; RF bukan pengurang FP HTTP | Semua kemunculan dalam konteks penarikan/legacy | Consistency scanner context-aware PASS | `VERIFIED` |
| 44 temuan | Bukan 44 confirmed; 44/44 INCONCLUSIVE; `caido_*` bukan telemetri aktual | Sesuai | Audit 44 temuan; canonical telemetry | `VERIFIED` |
| DOI/referensi | Tidak ada referensi/DOI palsu | 30 referensi sama seperti sebelumnya; build cited 30 uncited 0 | `build_papers.py` output | `VERIFIED` (otomatis) |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Audit integritas ilmiah & format | Semua pemeriksaan lokal PASS; tidak ada perubahan data/model/angka | `phase5-thesis-and-paper-integrity-audit-2026-12-30.md` | `PASS` (lokal) | Review manusia independen dan format akhir oleh penulis |

## 11. IEEE PDF eXpress Status

**Status:** `NOT_EXECUTED - NOT_VERIFIED` (Conference ID `73781X`). Preflight lokal PASS untuk paper EN/ID (6 halaman, A4, font tertanam, 0 overflow, referensi lengkap, metadata bersih); ini bukan hasil resmi PDF eXpress. Tidak ada upload, submission ID, atau laporan PASS resmi.

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Preflight lokal | 5 dokumen PASS | `_phase5_pdf_preflight_2026-12-30.json`; `phase5-pdf-express-and-edas-status-2026-12-30.md` | `PASS` (lokal) | — |
| PDF eXpress `73781X` | Belum dijalankan; tidak ada klaim PASS | Dokumen status PDF eXpress/EDAS | `NOT_EXECUTED` | Penulis unggah paper EN final ke PDF eXpress, unduh laporan PASS + PDF bersertifikat, simpan bukti |

## 12. EDAS Status

**Status:** `NOT_EXECUTED - NOT_VERIFIED` (`https://edas.info/N35125`). Akses redirect ke login; tidak ada submission ID, receipt, pembayaran, atau copyright form.

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| EDAS `N35125` | Belum submit/daftar/bayar | `phase5-pdf-express-and-edas-status-2026-12-30.md` | `NOT_EXECUTED` | Setelah blocker selesai: login penulis, periksa metadata, unggah paper, simpan receipt |

## 13. Final Submission Package Verification

Paket `output/final_submission/` dibangun ulang oleh `_build_final_submission_phase5_2026-12-30.py` dengan 8 folder wajib: `01_Thesis`, `02_Conference_Paper`, `03_Audit_Report`, `04_Validation_Report`, `05_Research_Evidence`, `06_Submission_Documents`, `07_Project_Documentation`, `08_Quality_Assurance`. Draft lama dan backup Phase 3 disimpan di `output/work_files/pre_phase5_package_backup_2026-12-30/` dan `archive_pre_phase5_2026-12-30/` (tidak dihapus). Verifikasi rinci ada di `phase5-submission-package-verification-2026-12-30.md`.

| Item | Expected | Actual | Evidence | Status |
|---|---|---|---|---|
| Struktur folder | 8 folder Phase 5 persis | 8 folder sesuai; tidak ada folder lain | QA script; README | `VERIFIED` |
| Jumlah file | Semua dokumen final Phase 5 + README | 63 file (62 baris README + README); rincian & hash per file ada di README dan `phase5-submission-package-verification-2026-12-30.md` | README; QA log | `VERIFIED` |
| Integritas README | Setiap file tercantum dengan ukuran + SHA-256 cocok; tanpa baris hilang | 62/62 baris cocok; QA closure `TOTAL PASS=141 FAIL=0` | `_qa_phase5_closure_2026-12-30.log` | `VERIFIED` |
| File terlarang | Tidak ada `.env`, DB, model, dataset, kredensial, raw evidence, CSV berlabel | Tidak ada; template 17-field 0 baris dan atestasi lisan adalah satu-satunya CSV/evidence terkait | QA script | `VERIFIED` |
| Zero-byte / file hilang | 0 | 0 | QA script | `VERIFIED` |
| Draft lama | Diarsipkan, bukan dihapus | Backup 63 file + arsip Phase 5 | `_phase5_backup_verification_2026-12-30.json` | `VERIFIED` |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Rebuild paket Phase 5 | 8 folder; README status + hash; tanpa file terlarang | README; QA log | `PASS` | Jangan submit paket ini sebagai pengganti submisi EDAS; ikuti sisa tindakan penulis |

## 14. Regression and Security QA

| Pemeriksaan | Baseline Phase 3 | Hasil Phase 5 | Status |
|---|---|---|---|
| Backend pytest | 120 passed, 1 warning | 120 passed, 1 warning (61,72 dtk) | `PASS` |
| Frontend build | 1507 modules | 1507 modules (11,64 dtk) | `PASS` |
| Consistency scanner | 67/0/2 | 67/0/2 | `PASS` |
| Secret scan | 9 hit non-kredensial; 0 kredensial nyata | 9 hit non-kredensial; 0 kredensial nyata; `.env` dikecualikan | `PASS` |
| API validation | implisit di pytest | OpenAPI 200 (40 path); `/api/health` 200 (unhealthy karena Redis/alat absen); `/api/auth/me` 401 | `PASS` |
| Dataset schema validation | belum ada | Validator 17 field exit 0 `NOT_AVAILABLE` 0 baris 0 error; evaluator exit 2 `NOT_AVAILABLE` null | `PASS` |
| Model artifact verification | implisit | Hash/ukuran/14 fitur/100 estimator/66.099 baris cocok; metrik DS5 tereproduksi | `PASS` |
| PDF integrity | preflight manual | 5 dokumen PASS | `PASS` |
| Package verification | QA Phase 3 terpisah | QA Phase 5 lulus semua check | `PASS` |
| Dependency security | tidak tercatat | `npm audit`: 16 kerentanan (1 low, 6 moderate, 8 high, 1 critical); `pip check`: contourpy 1.4.0 butuh numpy>=2.0, terpasang 1.26.4; `pip-audit` tidak terpasang | `FINDING - AUTHOR ACTION REQUIRED` |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Jalankan seluruh regression/QA | Semua tes/build/validasi/QA PASS; temuan dependensi dicatat jujur tanpa mengubah expected | `phase5-software-regression-and-security-2026-12-30.md`; log Phase 5; QA log | `PASS WITH FINDINGS` | Putuskan pemutakhiran dependensi frontend/Python dan uji ulang |
| QA closure Phase 5 | Skrip QA terpisah dari QA Phase 3; tidak melemahkan expected | `_qa_phase5_closure_2026-12-30.py`; `_qa_phase5_closure_2026-12-30.log` | `PASS` | — |

## 15. Updated SHA-256 Manifest

Generator `output/work_files/_manifest_refresh_2026-12-26.py` diperluas dengan blok Phase 5 (dokumen/script/log/JSON Phase 5, backup `pre_phase5_*`, `archive_pre_phase5_2026-12-30`, dan paket `final_submission/`) lalu dijalankan ulang. Semua hash dihitung langsung dari file aktual, bukan disalin dari versi lama.

| Item | Expected | Actual | Evidence | Status |
|---|---|---|---|---|
| Manifest Phase 5 | Diperluas; 0 MISSING; hash aktual | `TOTAL_ENTRIES=670 OK=670 MISSING=0`; hash dihitung langsung dari file aktual termasuk paket `final_submission/` (63 file) dan 6 backup/arsip Phase 5 | `output/work_files/_manifest_hash_2026-12-26.txt`; output generator | `VERIFIED` |
| Backup/historis | Tidak dihapus; masuk manifest | `pre_phase5_*` + `archive_pre_phase5_2026-12-30` | Manifest | `VERIFIED` |
| Paket final | Semua file paket di manifest | `output/final_submission/` masuk DIRS | Manifest | `VERIFIED` |

Hash baru dokumen revisi (tercatat di canonical & register):

| Artefak | SHA-256 baru | Ukuran (B) |
|---|---|---:|
| Paper EN DOCX | `1C7AA6986E814A54F5710DD4D30D858ED7A070853FC2505A7A403E957B6BC86B` | 268.946 |
| Paper EN PDF | `84C355C6CF5E1B8FD781D958571A6F887333498CE611194D037D6FC6B91ED1EC` | 366.975 |
| Paper ID DOCX | `D2DBC4E53B0A2A2242D8E3F1C8371BF08FC7934A90690B5C628062002C4A17C3` | 265.102 |
| Paper ID PDF | `84425ED81F19C691B1B6FC51F66FFE08A05ED94613F16AC4B26FC87C97095244` | 363.345 |
| TA DOCX | `821EE259D08C481CC198950DB11CCF525E1C483943E5E6FA7C052C3B7038F176` | 1.180.981 |
| TA PDF | `E9B1D589EAAEA62D15D6C5552E0BFE87AF0C0304ADD4DFF0B0503A64CF0BA4B0` | 1.695.415 |
| Audit DOCX | `223E6BD3ECB5BA9D5C7522A99F0ABE339A0A820A2877AF43739E52DE4DFE50D9` | 47.939 |
| Audit PDF | `93F619AF7D5E24133F5F2EBE95FC361DA604006F886A8A7F1D033DD3947F912C` | 390.268 |
| Validation DOCX/PDF | Tidak berubah (`ABDD1B44...90CE` / `DD991819...41FB`) | 47.137 / 345.970 |

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Perluas & jalankan manifest | Semua entri dihitung ulang; 670 OK; 0 MISSING; SHA-256 manifest final dilaporkan di output penutupan (manifest tidak memuat hash dirinya sendiri) | `_manifest_hash_2026-12-26.txt`; output generator | `VERIFIED` | — |

## 16. Remaining Author Actions

Semua item berikut `AUTHOR ACTION REQUIRED`; tidak ada yang boleh ditandai selesai tanpa bukti.

1. **Izin tertulis target:** kirim draft permintaan (`phase5-target-authorization-status-2026-12-30.md`), simpan bukti; bila diperoleh simpan di `docs/authorizations/` dan revisi terkontrol; bila tidak, putuskan pemakaian data live v7 di TA/paper.
2. **Q14:** setujui dan kirim email 4 pertanyaan ke `icsintexa@uniba-bpn.ac.id` dari email resmi; simpan bukti kirim/balasan; perbarui status hanya setelah balasan eksplisit.
3. **Ground truth 44 temuan:** tugaskan Reviewer A dan B manusia, lakukan adjudikasi, lampirkan bukti; jangan mengisi worksheet tanpa pemeriksaan; status tetap `HUMAN_GROUND_TRUTH_PENDING` sampai selesai.
4. **Dataset HTTP / Phase 10 (opsional):** bila ingin metrik HTTP nyata, kumpulkan data berlabel berbasis bukti sesuai schema 17 field dan protokol; sampai itu, `NOT_AVAILABLE`/`null`.
5. **Identitas & persetujuan:** konfirmasi nama/urutan/afiliasi/email; lengkapi ORCID, verifikasi email korespondensi, persetujuan tertulis penulis 2/3 dan pembimbing, CRediT; perbarui Q1/Q13 hanya dengan bukti.
6. **Deklarasi publikasi:** isi COI, etik, funding, AI-use, data availability, kode/lisensi secara faktual; revisi terkontrol baru + backup/hash bila menambah teks.
7. **PDF eXpress (`73781X`):** unggah paper EN final, simpan laporan PASS resmi dan PDF bersertifikat; jangan klaim PASS sebelumnya.
8. **EDAS (`N35125`):** setelah semua blocker selesai dan penulis menyetujui, login, periksa metadata, submit, simpan receipt/copyright/pembayaran; jangan daftar/bayar/submit tanpa persetujuan eksplisit.
9. **Dependensi:** putuskan perbaikan `npm audit` (16 kerentanan termasuk Vite critical, axios/postcss high, react-router-dom moderate) dan konflik `pip check` (contourpy vs numpy 1.26.4); jalankan ulang pytest/build/model verification.
10. **Q12 Turnitin:** `NOT AVAILABLE - INTENTIONALLY DEFERRED`; bila nanti dijalankan, pastikan similarity <=30% (final <30%); tidak boleh menjadi blocker Phase 5 dan tidak boleh diklaim tanpa laporan resmi.

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Rekap tindakan penulis | 10 kelompok tindakan terdaftar dengan bukti/status | Dokumen ini; checklist Phase 5 | `AUTHOR ACTION REQUIRED` | Pemilik proyek mengeksekusi dan mengarsipkan bukti |

## 17. Final Readiness Decision

**Keputusan:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`. Blocker substantif pada kesiapan submisi/penulis belum selesai; kesiapan riset/teknis ada pada level bukti yang ada tetapi tidak mengklaim lebih dari bukti.

### A. Research and Technical Readiness

| Item | Status | Bukti / Catatan |
|---|---|---|
| Kode & tes | `READY` | 120 passed, 1 warning; frontend build 1507 modules; API validation PASS |
| Model artifact & evaluasi source-domain | `READY` (dengan batas) | Hash & metrik DS5 tereproduksi; RF `ADVISORY_ONLY`; metrik di bawah baseline mayoritas; bukan evaluasi HTTP |
| Validasi temuan live v7 | `PARTIAL - EVIDENCE-LIMITED` | 44/44 `INCONCLUSIVE`; 0 label; tanpa bukti HTTP mentah; `COR-C6200D` INCONCLUSIVE; 24 manual review/19 unvalidated/1 error |
| Evaluasi HTTP Phase 10 | `NOT AVAILABLE` | Dataset 0 baris; `metrics: null`; schema/validator siap |
| Integritas dokumen ilmiah | `READY` (lokal) | Preflight 5 dokumen PASS; consistency 67/0/2; klaim terlarang terkendali; metadata bersih |
| Keterbatasan terdokumentasi | `READY` | `phase5-known-limitations-2026-12-30.md`; audit 44 temuan |
| Keamanan dependensi | `FINDING` | 16 kerentanan npm (1 critical/8 high/6 moderate/1 low) + konflik pip; perlu keputusan pemilik |

### B. Submission and Author Readiness

| Item | Status | Bukti / Catatan |
|---|---|---|
| Izin tertulis target | `BLOCKED` | Tidak ada surat; hanya atestasi lisan dengan kontradiksi scope; klaim dokumen sudah dikoreksi |
| Q14 kebijakan TA | `PARTIALLY VERIFIED - PENDING` | Email belum dikirim; belum ada balasan organizer |
| Identitas/ORCID/persetujuan penulis (Q1/Q13) | `PARTIALLY VERIFIED` | ORCID/email/persetujuan tertulis/CRediT belum ada |
| Deklarasi publikasi | `NOT DECLARED` | COI/etik/funding/AI/data/kode belum diisi |
| IEEE PDF eXpress | `NOT EXECUTED` | Preflight lokal PASS; tidak ada PASS resmi |
| EDAS submission | `NOT EXECUTED` | Tidak ada submission ID/receipt/payment/copyright |
| Paket submisi | `READY AS ARCHIVE` | 8 folder + README hash; tidak ada file terlarang |
| Q12 Turnitin | `NOT AVAILABLE - INTENTIONALLY DEFERRED` | Dikecualikan, bukan blocker |

**Alasan belum READY:** blocker administratif/evidensial substantif (izin tertulis target, Q14, identitas/persetujuan penulis, deklarasi publikasi, PDF eXpress, EDAS) belum selesai; temuan dependensi juga perlu keputusan. Status akan berubah menjadi `READY FOR SUBMISSION` hanya jika seluruh blocker pada Bagian 16 (kecuali Q12 yang dikecualikan dan item opsional Phase 10) selesai dengan bukti yang dapat diverifikasi dan QA Phase 5 dijalankan ulang.

---

## Addendum - Pembaruan Terkontrol 31 Desember 2026 (Label Ground Truth AUTHOR-PROVIDED)

**Status label:** `PARTIAL_SINGLE_REVIEWER_LABELS - REVIEWER B / ADJUDICATION PENDING`
**Putusan akhir tidak berubah:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`

Pada 31 Desember 2026 pemilik proyek memberikan label manual untuk 17 temuan non-Informational live v7 (10 `TRUE_POSITIVE`, 7 `FALSE_POSITIVE`; 27 temuan Informational tidak dilabeli karena tidak memengaruhi evaluasi TP/FP). Label dicatat pada file baru `docs/verifikasi_manual_temuan_live_v7_LABELED_2026-12-31.csv` (44 baris; 17 berlabel) dengan ringkasan `docs/development/phase5-human-ground-truth-labels-2026-12-31.md` dan data mesin `docs/development/phase5-human-ground-truth-labels-2026-12-31.json`. Worksheet historis 26 Des 2026 dan template 30 Des 2026 tidak diubah.

| Item | Nilai |
|---|---|
| Total temuan live v7 | 44 |
| Dilabeli | 17 (non-Informational) |
| `TRUE_POSITIVE` | 10 |
| `FALSE_POSITIVE` | 7 (catatan asli: `BLOCKED` 1, `OOS` 2, `IC` 4) |
| Tidak dilabeli (Informational) | 27 (`INFORMATIONAL_NOT_LABELED`) |
| `reviewer_identity` | `AUTHOR-PROVIDED` (nama/kredensial tidak dicantumkan; tidak dikarang) |
| Tanggal review | 2026-12-31 |
| Reviewer B / adjudikasi | `PENDING_NOT_ASSIGNED` / `PENDING` |
| Bukti HTTP mentah disertakan | Tidak (tidak ada bukti baru; tidak dikarang) |

Catatan: `COR-598504` ber-severity Low (VulnCore, technology version disclosure), dilabeli `TRUE_POSITIVE` dengan catatan pemilik `TP (Informational)`; `COR-C6200D` (High SQLi) dilabeli `FALSE_POSITIVE` dengan catatan `BLOCKED`. Kode asli direkam apa adanya di `reviewer_notes`.

| Task | Result | Evidence | Status | Remaining Action |
|---|---|---|---|---|
| Mencatat label AUTHOR-PROVIDED | 17/44 berlabel (10 TP, 7 FP); 27 Informational tidak dilabeli; worksheet historis & template tidak diubah | CSV LABELED; MD/JSON label; backup `pre_phase5_labels_update_backup_2026-12-31` | `PARTIAL_SINGLE_REVIEWER_LABELS` | Reviewer B independen + adjudikasi + bukti HTTP mentah |
| Integrasi terkontrol | Canonical metrics, addendum audit 44 temuan, addendum laporan ini, register, builder/QA baru, paket, manifest diperbarui | Register `_phase5_labels_update_register_2026-12-31.json`; QA `_qa_phase5_closure_2026-12-31.log` (`TOTAL PASS=176 FAIL=0`); manifest `TOTAL_ENTRIES=753 OK=753 MISSING=0` | `VERIFIED` | — |
| Status ilmiah/teknis | Tidak berubah: 44/44 `INCONCLUSIVE`; ground truth dua-reviewer `NOT_AVAILABLE` (worksheet 0 label); Phase 10 `NOT_AVAILABLE` (`metrics: null`); RF `ADVISORY_ONLY` | Canonical metrics; audit JSON 30 Des 2026 | `UNCHANGED` | Jangan promosikan label satu peninjau menjadi ground truth dua-reviewer |

Tindakan penulis Bagian 16 butir 3 diperbarui: label satu peninjau (`AUTHOR-PROVIDED`) untuk 17 temuan non-Informational sudah dicatat; Reviewer B independen yang blinded, adjudikasi, dan bukti HTTP mentah tetap diperlukan sebelum label dapat menjadi ground truth dua-reviewer. Status kesiapan submisi tidak berubah.
