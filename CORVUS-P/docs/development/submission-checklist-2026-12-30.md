# Checklist Submisi ICSINTEXA 2027 (Status per 30 Desember 2026)

**Status keseluruhan paket:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`
**Q12 (Turnitin/similarity):** `NOT AVAILABLE - INTENTIONALLY DEFERRED`
**Q14 (prior publication TA):** `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`

## Venue dan tenggat (terverifikasi dari situs resmi)
- Conference: ICSINTEXA 2027, Universitas Balikpapan, 14-15 April 2027 (hybrid).
- Full Paper deadline: 15 Januari 2027; Acceptance: 15 Februari 2027; Registration: 1 Maret 2027; Camera-ready: 10 Maret 2027.
- IEEE Conference Record Number: 73781X; PDF eXpress ID: 73781X; EDAS: N35125.
- Batas halaman: maksimal 6 halaman; template IEEE A4; bahasa Inggris; similarity score <= 30% (situs resmi).

## Paket naskah dan dokumen final
- [x] `draft_conference_english.docx` / `.pdf` final 30 Desember 2026; 6 halaman; 3 tabel; 3 gambar; 30 referensi tersitasi; tanpa nama/domain target/venue.
- [x] `draft_conference_indo.docx` / `.pdf` final 30 Desember 2026; 6 halaman; substansi selaras dengan versi Inggris (100 paragraf/3 tabel/3 gambar/30 referensi).
- [x] Tugas Akhir `TA DARREL .docx` / `.pdf` disinkronkan 30 Desember 2026: 49 paragraf diganti, 8 sisipan, 10 sel tabel, 5 tabel cuplikan kode diselaraskan, 2 paragraf page-break kosong dihapus; 676 paragraf, 34 tabel, 16 gambar, 106 halaman PDF, 0 halaman kosong; laporan `ta-final-consistency-and-hash-report-2026-12-30.md`.
- [x] Audit Report `Audit_Klarifikasi_15_Pertanyaan.docx` / `.pdf` dibangun ulang dari canonical metrics (6 halaman; 11 VERIFIED / 3 PARTIALLY VERIFIED / 1 NOT AVAILABLE; 120 passed).
- [x] Validation Report `Validation_Report.docx` / `.pdf` dibangun ulang dari canonical metrics (5 halaman; 44/44 INCONCLUSIVE; RF ADVISORY_ONLY; HTTP NOT_AVAILABLE).
- [x] Generator lama `_ar_*.py` dan `build_validation.py` diarsipkan di `output/work_files/pre_final_reports_2026-12-30/`; generator final `build_audit_final_2026-12-30.py` dan `build_validation_final_2026-12-30.py` membaca `canonical-metrics-2026-12-30.json`.
- [x] Automated consistency scanner `scripts/check_document_consistency_2026-12-30.py` dijalankan; laporan `cross-document-consistency-report-2026-12-30.md`; log `_consistency_check_2026-12-30.log`.
- [ ] Konversi final melalui IEEE PDF eXpress (`73781X`) - `NOT_EXECUTED`, AUTHOR ACTION REQUIRED setelah naskah dibekukan.
- [ ] Submisi via EDAS (`N35125`) - `NOT_EXECUTED`, AUTHOR ACTION REQUIRED.
- [ ] Pemeriksaan akhir format IEEE oleh penulis - AUTHOR ACTION REQUIRED.

## Metadata penulis (jangan dikarang)
- Penulis yang tercantum pada builder paper: Darrel Khayru Adityansah; Rakhmad Maulidi; Dedi Agung Prabowo.
- Afiliasi: Program Studi Teknik Informatika, Universitas Telkom, Kampus Purwokerto, Purwokerto, Indonesia.
- Email korespondensi pada builder: `darrelkhayru@student.telkomuniversity.ac.id`.
- [ ] AUTHOR ACTION REQUIRED: verifikasi ulang nama, urutan penulis, afiliasi, email, dan persetujuan tertulis seluruh penulis.
- [ ] AUTHOR ACTION REQUIRED: ORCID belum tersedia/diverifikasi; jangan mencantumkan ORCID tanpa data penulis.
- [ ] AUTHOR ACTION REQUIRED: lengkapi pernyataan COI/ethical/funding/AI-use/data availability sesuai permintaan venue (lihat `author-administrative-verification-2026-12-30.md`).

## Kepatuhan ilmiah dan bukti
- [x] Klaim yang ditarik (DS-05/92,80%, benchmark sintetis sebagai kinerja lapangan, RF sebagai pengurang false positive HTTP, 24 validated, validator hibrida AI-BRAIN) sudah dihapus/diposisikan benar di paper EN/ID, TA, Audit/VR, serta `docs/BAB_IV...md`/`docs/BAB_V...md`.
- [x] RF dinyatakan `ADVISORY_ONLY`; validasi temuan memakai engine bukti 4 status; AI-BRAIN terstruktur dengan retry terbatas dan kode galat aman.
- [x] Angka historis v7 dipertahankan: 44 temuan, 704,957 dtk, 135 log, 11 tool_outputs; seluruh 44 `INCONCLUSIVE`; 0 validated / 24 manual review / 19 unvalidated / 1 `validation_error` (`COR-20ECFC`); High SQLi `COR-C6200D` tetap `INCONCLUSIVE`.
- [x] Test suite final: **120 passed, 0 failed, 1 warning** (`StarletteDeprecationWarning`); log `output/work_files/_corvus_pytest_2026-12-30_final.log`.
- [x] Frontend build final: sukses (1507 modules, 4,79 dtk; hanya warning Browserslist); log `output/work_files/_corvus_frontend_build_2026-12-30.log`.
- [x] Harness eksperimen HTTP Phase 10 tersedia; tanpa dataset berlabel manusia hasilnya `NOT_AVAILABLE` / `metrics: null`.
- [x] Worksheet manual historis tetap kosong (0 label; SHA-256 `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D`); template kerja `docs/verifikasi_manual_temuan_live_v7_TEMPLATE_2026-12-30.csv` (44 baris, keputusan kosong); rencana `human-ground-truth-completion-plan-2026-12-30.md`.
- [ ] AUTHOR ACTION REQUIRED: isi lembar verifikasi manual 44 temuan v7 dengan bukti (jangan mengisi tanpa pemeriksaan).
- [ ] AUTHOR ACTION REQUIRED: jalankan eksperimen HTTP berlabel manusia sesuai `experiments/http_validation/HUMAN_LABELING_PROTOCOL.md`.
- [ ] AUTHOR ACTION REQUIRED: kirim 4 pertanyaan Q14 ke `icsintexa@uniba-bpn.ac.id` (draf: `author-action-q14-organizer-email-2026-12-30.md`) dan simpan bukti kirim/balasan.
- [ ] AUTHOR ACTION REQUIRED: sediakan surat izin tertulis target (tidak ditemukan di berkas yang dapat diakses asisten) dan lampirkan pada lampiran TA; pastikan pernyataan "written authorization" di paper akurat.
- [ ] Q12 Turnitin: **NOT AVAILABLE** - laporan similarity tidak tersedia; sengaja ditunda (INTENTIONALLY DEFERRED); jangan membuat laporan palsu atau mengklaim lolos <=30%.
- [ ] Q14: **PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING** - situs resmi mensyaratkan paper original, unpublished, similarity <=30%; tidak ditemukan klausa khusus TA; status hanya berubah setelah balasan resmi organizer.

## Paket akhir
- [x] `output/final_submission/` dibuat dengan subfolder `01_Thesis` ... `08_Quality_Assurance` + `FINAL_SUBMISSION_README.md` (daftar file, versi, status, hash, batasan; tanpa draft lama, `.env`, atau data sensitif).
- [x] QA dokumen final `_qa_final_docs_2026-12-30.py` dijalankan; laporan `document-qa-report-2026-12-30.md`.
- [x] Manifest SHA-256 diperluas dan dihitung ulang; 0 MISSING (lihat `output/work_files/_manifest_hash_2026-12-26.txt`).
- [x] Laporan integrasi/keamanan/regresi, laporan kesiapan 27 bagian, dan worklog 30 Desember 2026 ditulis.

## Status keseluruhan
**NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED.** Jangan mengirim sampai seluruh butir AUTHOR ACTION REQUIRED di atas selesai dan Q12/Q14 memiliki bukti resmi. Butir yang sudah selesai (TA, Audit/VR, QA, manifest, paket final) tidak boleh diulang sebagai pekerjaan terbuka.
