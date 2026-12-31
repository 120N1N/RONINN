# Keterbatasan yang Diketahui - Revisi Phase 5 (30 Desember 2026)

**Status keseluruhan:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`
**Menggantikan:** `known-limitations-2026-12-30.md` (versi pra-revisi; backup di `output/work_files/pre_phase5_docs_backup_2026-12-30/`).

## Ilmiah / evaluasi
- **Tidak ada evaluasi akurasi validasi HTTP berlabel manusia.** Dataset HTTP Phase 5 `NOT_AVAILABLE` (0 baris); Phase 10 `NOT_AVAILABLE` dengan `metrics: null`; tidak ada klaim precision/recall/F1/FPR/akurasi HTTP.
- **Angka DS5 adalah metrik source-domain DiverseVul** (kode sumber C/C++): accuracy 58,66%; precision 7,22%; recall 52,39%; F1 12,69%; FPR 40,96%; baseline mayoritas 94,27%. Tidak berlaku untuk validasi temuan HTTP.
- **RF adalah `ADVISORY_ONLY`**, bukan validator HTTP, bukan pengurang false positive HTTP, bukan ground truth. Klaim DS-05 92,80% tetap ditarik; benchmark 100 temuan historis sintetis berprovenance tidak diketahui bukan kinerja lapangan.
- **Live v7:** 44 temuan (27 Informational, 9 Low, 7 Medium, 1 High); 44/44 `INCONCLUSIVE`; 0 validated, 24 manual review, 19 unvalidated, 1 `validation_error` (`COR-20ECFC`); 0 confirmed/rejected. Tidak ada bukti HTTP mentah; `COR-C6200D` (High SQLi, loxs, parameter email) tetap `INCONCLUSIVE`; `sqlmap` tidak sebanding.
- **Provenance telemetri v7:** 0 `ACTUAL_TELEMETRY`, 14 `HEURISTIC_PROFILE`, 30 `PLACEHOLDER_DEFAULT`; field `caido_*` adalah placeholder/heuristik, bukan telemetri aktual.
- **RF live v7:** formula legacy `CS = 0.50*P_RF + 0.30*S_tool + 0.20*S_DOM` ambang 0,70 (ceiling single-tool 0,66) menyebabkan semua 44 temuan berlabel legacy "False Positive"; argmax model 35/44 kelas 1; 13/14 fitur konstan (importance `owasp_category` ~1,0); encoding training CWE 1-626 vs inference MD5 hash bucket. Legacy `predicted_class` hanya diagnostik.
- **Q12 similarity/Turnitin:** `NOT AVAILABLE - INTENTIONALLY DEFERRED` (bukan blocker Phase 5; tidak dijalankan).

## Otorisasi target
- **Surat izin tertulis target tidak tersedia.** Satu-satunya bukti adalah `docs/authorizations/USER_ATTESTATION_2026-12-26.md` (atestasi izin lisan penulis) yang menyatakan baseline non-intrusif, sementara `docs/TARGET_AUTHORIZATION.md` mencatat scan aktif `57a83320-32a6-4375-9338-8aad5a2a303c` 494.833 dtk (44 temuan) dan live v7 lima scanner. Kontradiksi ruang lingkup belum terselesaikan.
- Klaim "written authorization" di paper EN/ID dan TA sudah dikoreksi terkontrol ke izin lisan yang diatribusikan penulis (surat tertulis belum tersedia untuk verifikasi); draft permintaan izin tersedia tetapi belum dikirim (`phase5-target-authorization-status-2026-12-30.md`).

## Administratif / submisi
- **Q14:** `PARTIALLY VERIFIED - ORGANIZER CONFIRMATION PENDING`; email 4 pertanyaan belum dikirim; tidak ada balasan resmi organizer; situs resmi tidak memuat klausul khusus TA.
- **Q1/Q13:** `PARTIALLY VERIFIED`; ORCID, verifikasi email, email co-author, persetujuan tertulis co-author/pembimbing, dan CRediT belum tersedia; data identitas yang tercantum di dokumen belum diverifikasi independen.
- **Publication declarations:** COI, etik, funding, AI-use, data availability, kode/lisensi belum dideklarasikan (AUTHOR ACTION REQUIRED).
- **PDF eXpress (`73781X`) dan EDAS (`N35125`):** `NOT_EXECUTED`/`NOT_VERIFIED`; tidak ada PASS resmi, submission ID, receipt, pembayaran, atau copyright.
- **Metadata:** paper EN/ID dan TA sudah dibersihkan dari nama venue/klaim judul lama; metadata TA `last_modified_by` tetap `Dhinda AC`.

## Teknis
- Collector lama belum menyimpan seluruh header/body/`Set-Cookie`/baseline mentah; temuan tanpa bukti mentah abstain (`INCONCLUSIVE`) sampai dipindai ulang dengan collector yang menyimpan bukti.
- Parser FFuf belum memakai `-ac`/auto-calibration penuh; baseline soft-404 belum tersedia untuk semua scan.
- `ExistenceChecker` lama masih advisory; baseline multi-path yang lebih kuat belum diimplementasikan.
- Hash dedup kanonik `rstrip("/").lower()` masih berkontribusi pada `is_duplicate=true` 43/44 cross-scan (44 hash unik); kandidat perbaikan lanjutan.
- Ringkasan legacy di database tidak dimigrasikan; koreksi saat pembacaan (`legacy_summary` dipertahankan).
- `scripts/inject_reports.py` baris 102 masih memuat logika legacy `predicted_class` ambang 0,70; helper demo sintetis non-produksi, tidak diubah.
- Provenance DB live PostgreSQL dan skrip batch asli DS5 14 fitur tidak tersedia lokal; reproduksi via `_repro_split.py`/`_repro_ds5.py` dan verifikasi model Phase 5.
- **Dependensi:** `npm audit` melaporkan 16 kerentanan (1 low, 6 moderate, 8 high, 1 critical) pada dependensi frontend (termasuk Vite dev server, axios, postcss, react-router-dom); `pip-audit` tidak terpasang; `pip check` melaporkan konflik contourpy 1.4.0 vs numpy 1.26.4. Belum diperbaiki; keputusan pemilik proyek diperlukan.
- `.env` lokal berisi API key dan tidak dibaca/dicetak/di-package/dimasukkan manifest.
