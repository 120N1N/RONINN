# Rencana Penyelesaian Ground Truth Manual ? 44 Temuan Live v7 (30 Desember 2026)

**Status saat ini:** `NOT_AVAILABLE` ? worksheet historis `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` (SHA-256 `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D`) berisi 44 baris dengan **0 label terisi**.
**Template kerja baru:** `docs/verifikasi_manual_temuan_live_v7_TEMPLATE_2026-12-30.csv` (44 baris, kolom lengkap; kolom peninjau masih kosong).
**Pemilik tindakan:** penulis/pelabel manusia (AUTHOR ACTION REQUIRED). Asisten tidak boleh mengisi label tanpa pemeriksaan langsung.

## 1. Tujuan dan Batas
- Menetapkan, untuk setiap dari 44 temuan live v7, status validasi berbasis bukti: `CONFIRMED`, `LIKELY`, `INCONCLUSIVE`, atau `REJECTED`.
- Menyediakan ground truth manual yang dapat dipakai untuk mengevaluasi engine validasi CORVUS **hanya setelah** label manusia lengkap dan diaudit.
- **Dilarang:** mengisi label dari prediksi RF, verdict AI-BRAIN, confidence score, atau opini tanpa bukti; memaksa semua temuan menjadi positif/negatif; mengubah worksheet historis (immutable); mempublikasikan kredensial/cookie/token mentah.
- Ground truth ini **tidak sama** dengan dataset HTTP berlabel manusia Phase 10: dataset Phase 10 memerlukan scan baru berizin dengan sample freeze dan dua peninjau blinded. Rencana ini menutup 44 temuan v7 sebagai studi kasus historis.

## 2. Protokol Singkat (mengacu `docs/development/human-labeling-and-review-protocol-2026-12-30.md`)
1. **Inklusi:** 44 temuan final pada `v7-finding-reconciliation.csv`; dua temuan out-of-scope (`COR-84FC60`, `COR-6B1448`) tetap dicatat dan diputuskan berdasarkan cakupan otorisasi.
2. **Sumber bukti:** raw scanner output, `findings.json`/`scan.json` v7 (hash tetap), log, bukti DOM, respons HTTP yang tersedia; bukti tidak tersedia ditulis `NOT_AVAILABLE`/`MISSING`.
3. **Peninjau 1:** mengisi `reproduction_result`, `reviewer_decision`, `reviewer_notes`, `review_timestamp`, `reviewer_identity`.
4. **Peninjau 2 (independen, blinded):** mengisi `second_reviewer_decision`, `second_reviewer_identity`, `second_review_timestamp` tanpa melihat keputusan peninjau 1.
5. **Adjudikasi:** bila berbeda, peninjau ketiga mengisi `final_adjudication`, `adjudicator_identity`, `adjudication_notes`; bila sepakat, `final_adjudication` mengikuti keputusan bersama.
6. **Audit mutu:** 100% baris `CONFIRMED`/`REJECTED` diaudit ulang; minimal 10% baris lain; kesepakatan antar-peninjau dilaporkan sebagai persentase dan (bila memungkinkan) Cohen's kappa tanpa mengarang angka.
7. **Kunci:** hash CSV final dihitung dan dikunci; perubahan berikutnya = versi baru.
8. **Pelaporan:** metrik hanya untuk temuan yang diputuskan; `LIKELY`/`INCONCLUSIVE` dihitung sebagai abstain dan dilaporkan sebagai coverage.

## 3. Kriteria Keputusan per Jenis
| Jenis | CONFIRMED memerlukan | REJECTED bila | Selain itu |
|---|---|---|---|
| SQL Injection (`COR-C6200D`, High) | Reproduksi payload + respons pembanding + bukti dampak (boolean/error/time-based) + otorisasi | Bukti menunjukkan parameter tidak memengaruhi query atau temuan tidak dapat direproduksi | `LIKELY` bila indikasi kuat tanpa dampak lengkap; `INCONCLUSIVE` bila bukti kurang |
| Directory/file discovery (FFuf, 31) | Isi berkas/path nyata, baseline soft-404, kontrol negatif, bukan halaman generik | Respons generik/403/redirect yang bukan temuan | `INCONCLUSIVE` bila hanya status/panjang tanpa isi terverifikasi (kondisi saat ini) |
| XSS / header / cookie / CORS / clickjacking / rate limit / tech disclosure / IDOR / XXE (VulnCore & heuristic-core) | Bukti teknis sesuai jenis (refleksi+eksekusi, header respons, pembanding, otorisasi) | Temuan tidak valid/tidak dapat dipertahankan | `LIKELY`/`INCONCLUSIVE` sesuai kelengkapan bukti |
| Out-of-scope (`COR-84FC60`, `COR-6B1448`) | Hanya jika otorisasi baru mencakup; jika tidak, catat `REJECTED`/out-of-scope dengan alasan | Tidak ada dasar dalam cakupan | Jangan promosikan tanpa otorisasi baru |

## 4. Daftar Periksa 44 Temuan (status awal semuanya `INCONCLUSIVE`)
Kolom keputusan (`R1`, `R2`, `Adj`) sengaja kosong untuk diisi peninjau manusia. Ringkasan awal: 0 `CONFIRMED`, 0 `LIKELY`, 44 `INCONCLUSIVE`, 0 `REJECTED`; status operasional: 24 `manual_review_required`, 19 `unvalidated`, 1 `validation_error` (`COR-20ECFC`); provenance telemetri: 0 `ACTUAL_TELEMETRY`, 14 `HEURISTIC_PROFILE`, 30 `PLACEHOLDER_DEFAULT`.

| # | Finding ID | Tipe | Severity | Sumber | Path | Status awal | Status operasional | Provenance | R1 | R2 | Adj |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | COR-0274C1 | cookie_missing_secure | Medium | VulnCore | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 2 | COR-0384AD | directory_discovery | Low | ffuf | `/sms` | INCONCLUSIVE | unvalidated | PLACEHOLDER_DEFAULT |  |  |  |
| 3 | COR-03A1B6 | cookie_missing_httponly | Medium | VulnCore | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 4 | COR-08B561 | directory_discovery | Medium | ffuf | `/server-info` | INCONCLUSIVE | unvalidated | PLACEHOLDER_DEFAULT |  |  |  |
| 5 | COR-10651C | directory_discovery | Informational | ffuf | `/display` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 6 | COR-20ECFC | directory_discovery | Low | ffuf | `/.well-known/acme-challenge` | INCONCLUSIVE | validation_error | PLACEHOLDER_DEFAULT |  |  |  |
| 7 | COR-216D6D | directory_discovery | Informational | ffuf | `/images` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 8 | COR-247CF7 | directory_discovery | Informational | ffuf | `/old` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 9 | COR-27A3C1 | directory_discovery | Informational | ffuf | `/function` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 10 | COR-27AE1B | directory_discovery | Informational | ffuf | `/cachemgr.cgi` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 11 | COR-284BB3 | directory_discovery | Informational | ffuf | `/phpMyAdmin` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 12 | COR-3258F8 | directory_discovery | Informational | ffuf | `/AT-admin.cgi` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 13 | COR-3310F2 | directory_discovery | Informational | ffuf | `/document` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 14 | COR-33CF72 | clickjacking | Medium | heuristic-core | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 15 | COR-34B966 | directory_discovery | Informational | ffuf | `/.htpasswd` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 16 | COR-3D69B9 | directory_discovery | Informational | ffuf | `/misc` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 17 | COR-486FB8 | directory_discovery | Informational | ffuf | `/cgi-bin/` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 18 | COR-4B8E4D | directory_discovery | Informational | ffuf | `/index.php` | INCONCLUSIVE | manual_review_required | HEURISTIC_PROFILE |  |  |  |
| 19 | COR-4D7A10 | directory_discovery | Informational | ffuf | `/css` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 20 | COR-577351 | xxe_potential | Informational | heuristic-core | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 21 | COR-598504 | technology_version_disclosure | Low | VulnCore | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 22 | COR-62E60E | directory_discovery | Informational | ffuf | `/admin.cgi` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 23 | COR-62F3FF | directory_discovery | Informational | ffuf | `/js` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 24 | COR-6B1448 | predictable_resource_id | Low | VulnCore | `http://smpbptahfidzattaubah.sch.id/read/333/day-21-tolak-ukur-keberhasilan-ramadhan` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 25 | COR-7DAF1B | directory_discovery | Low | ffuf | `/webmail` | INCONCLUSIVE | unvalidated | PLACEHOLDER_DEFAULT |  |  |  |
| 26 | COR-84FC60 | reflected_xss_potential | Medium | VulnCore | `https://fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 27 | COR-85921E | directory_discovery | Informational | ffuf | `/mc` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 28 | COR-933E82 | directory_discovery | Informational | ffuf | `/pdf` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 29 | COR-AA4795 | directory_discovery | Low | ffuf | `/pma` | INCONCLUSIVE | unvalidated | PLACEHOLDER_DEFAULT |  |  |  |
| 30 | COR-AC8764 | directory_discovery | Informational | ffuf | `/.hta` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 31 | COR-B58C43 | directory_discovery | Informational | ffuf | `/.well-known/pki-validation` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 32 | COR-B6B5FE | missing_security_headers | Informational | heuristic-core | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 33 | COR-BF184E | directory_discovery | Informational | ffuf | `/comment-page-1` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 34 | COR-C6200D | sql_injection | High | loxs | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 35 | COR-C8BA65 | cookie_security | Low | heuristic-core | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 36 | COR-C8FE30 | directory_discovery | Informational | ffuf | `/.env` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 37 | COR-D75479 | missing_hsts_header | Medium | VulnCore | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 38 | COR-DB4E4B | directory_discovery | Low | ffuf | `/radmind-1` | INCONCLUSIVE | unvalidated | PLACEHOLDER_DEFAULT |  |  |  |
| 39 | COR-E03F49 | directory_discovery | Medium | ffuf | `/server-status` | INCONCLUSIVE | unvalidated | PLACEHOLDER_DEFAULT |  |  |  |
| 40 | COR-E3FF05 | missing_subresource_integrity | Low | VulnCore | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 41 | COR-EE18FB | directory_discovery | Informational | ffuf | `/config` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 42 | COR-EE9CEC | rate_limiting | Informational | heuristic-core | `/` | INCONCLUSIVE | unvalidated | HEURISTIC_PROFILE |  |  |  |
| 43 | COR-FA9BA7 | directory_discovery | Informational | ffuf | `/fonts` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |
| 44 | COR-FEA304 | directory_discovery | Informational | ffuf | `/.htaccess` | INCONCLUSIVE | manual_review_required | PLACEHOLDER_DEFAULT |  |  |  |

## 5. Checklist Penyelesaian
- [ ] Penulis menunjuk minimal dua peninjau manusia dan mencatat identitasnya.
- [ ] Semua 44 baris template diisi `reproduction_result` dan keputusan R1.
- [ ] R2 blinded terisi untuk 44 baris; kesepakatan dihitung.
- [ ] Adjudikasi selesai untuk semua baris yang berbeda.
- [ ] Audit minimal 10% + 100% `CONFIRMED`/`REJECTED` selesai.
- [ ] CSV final dikunci dengan SHA-256 dan disimpan di repositori.
- [ ] Hasil dilaporkan di dokumen terpisah; worksheet historis dan angka v7 tidak dimutasi.
- [ ] Dataset HTTP Phase 10 (scan baru berizin) dikerjakan terpisah sesuai `experiments/http_validation/HUMAN_LABELING_PROTOCOL.md`.

## 6. Ringkasan Temuan yang Perlu Perhatian Khusus
- `COR-C6200D` ? `sql_injection`, High, adapter kompatibel-Loxs, tetap `INCONCLUSIVE`; prioritas verifikasi manual.
- `COR-20ECFC` ? `directory_discovery`, Low, `validation_error` (kegagalan parse JSON AI-BRAIN); bukan bukti kerentanan.
- `COR-84FC60`, `COR-6B1448` ? out-of-scope; jangan dipromosikan tanpa otorisasi baru.
- 30 temuan FFuf dengan provenance `PLACEHOLDER_DEFAULT`: bukti belum memadai untuk `CONFIRMED`.

**Status setelah dokumen ini:** ground truth manual tetap **`NOT_AVAILABLE`** sampai seluruh checklist di atas selesai dengan bukti manusianya.
