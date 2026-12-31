# Phase 5 - Regresi Perangkat Lunak dan QA Keamanan (30 Desember 2026)

**Status keseluruhan:** `PASS WITH FINDINGS - AUTHOR ACTION REQUIRED` (tes/build/validasi PASS; audit dependensi menemukan 16 kerentanan frontend dan konflik pip yang perlu keputusan pemilik proyek).

## 1. Perbandingan dengan Baseline Phase 3

| Pemeriksaan | Baseline Phase 3 | Hasil Phase 5 | Perubahan | Status |
|---|---|---|---|---|
| Backend pytest (`python -m pytest -o addopts= -q`) | 120 passed, 0 failed, 1 warning | 120 passed, 0 failed, 1 warning (61,72 dtk) | Tidak ada (expected dipertahankan) | `PASS` |
| Frontend production build (`npm run build`) | Sukses, 1507 modules | Sukses, 1507 modules (11,64 dtk; warning Browserslist) | Tidak ada | `PASS` |
| Consistency scanner | 67 PASS / 0 FAIL / 2 WARN | 67 PASS / 0 FAIL / 2 WARN | Tidak ada; canonical hash diperbarui ke dokumen revisi | `PASS` |
| Secret scan | 585 file teks; 9 hit pola non-kredensial; 0 kredit nyata | 9 hit pola non-kredensial; 0 kredensial nyata; `.env` dikecualikan tidak dibaca | Tidak ada | `PASS` |
| QA dokumen Phase 3 | 153 PASS / 0 FAIL | (dijalankan sebagai arsip; skrip lama tidak diubah) | QA Phase 5 dibuat terpisah | `NOT_APPLICABLE` |
| QA closure Phase 3 | 170 PASS / 0 FAIL | (arsip) | QA closure Phase 5 dibuat terpisah | `NOT_APPLICABLE` |
| Model artifact verification | (implisit di canonical) | Hash/ukuran cocok; 14 fitur; metrik & confusion matrix tereproduksi | Verifikasi eksplisit baru | `PASS` |
| API validation | (implisit di pytest) | OpenAPI 200 dengan 40 path; `/api/health` 200; `/api/auth/me` 401 tanpa token | Verifikasi eksplisit baru | `PASS` |
| Dataset schema validation (Phase 5, 17 field) | (belum ada) | Validator exit 0 `NOT_AVAILABLE`, 0 baris, 0 error; evaluator exit 2 `NOT_AVAILABLE`, `metrics: null` | Skema Phase 5 baru | `PASS` |
| PDF preflight lokal | (preflight manual) | 5 dokumen `PASS` (6/6/107/6/5 halaman; A4; font tertanam; 0 overflow; 0 kosong; tanpa komentar/tracked changes; paper tanpa nama venue) | Diperbarui untuk dokumen revisi | `PASS` |
| Dependency security (npm audit) | Tidak tercatat di baseline | **16 kerentanan: 1 low, 6 moderate, 8 high, 1 critical** (242 dependensi: 73 prod, 170 dev) | Temuan baru | `FINDING - AUTHOR ACTION REQUIRED` |
| Dependency check (pip) | Tidak tercatat | `pip-audit` tidak terpasang; `pip check` gagal: `contourpy 1.4.0` butuh `numpy>=2.0`, terpasang `numpy 1.26.4` | Temuan baru | `FINDING - AUTHOR ACTION REQUIRED` |

## 2. Detail Log Phase 5

| Pemeriksaan | Log | Hasil |
|---|---|---|
| Backend pytest | `output/work_files/_corvus_pytest_2026-12-30_phase5.log` | `120 passed, 1 warning in 61.72s`; exit 0; warning `StarletteDeprecationWarning` |
| Frontend build | `output/work_files/_corvus_frontend_build_2026-12-30_phase5.log` | `1507 modules transformed`; `built in 11.64s`; exit 0 |
| Secret scan | `output/work_files/_secret_scan_2026-12-30_phase5.log` | 9 hit pola (2 di `integration-security-regression-report...md`, 7 fixture sintetis di `tests/`); 0 kredensial nyata; exit 0 |
| Consistency | `output/work_files/_consistency_check_2026-12-30_phase5.log` | `TOTAL PASS=67 FAIL=0 WARN=2`; exit 0; 2 WARN adalah hash findings/scan yang didelegasikan ke manifest |
| API validation | `output/work_files/_phase5_api_validation_2026-12-30.log` | `PASS`: OpenAPI 200/40 path, health 200 (status `unhealthy` karena Redis error & tools partial di lingkungan ini), `/api/auth/me` 401 |
| Model artifact | `output/work_files/_phase5_model_artifact_2026-12-30.log` | `PASS`: SHA-256 `A9C8DC01...36D1`, 6.441.161 B, 14 fitur, 100 estimator, 66.099 test rows; metrik cocok canonical |
| HTTP dataset validator | `output/work_files/_phase5_http_dataset_validator_2026-12-30.log` | exit 0, `STATUS=NOT_AVAILABLE ROWS=0 ERRORS=0` |
| HTTP evaluator | `output/work_files/_phase5_http_experiment_evaluator_2026-12-30.log` | exit 2, `status=NOT_AVAILABLE`, reason `human_labeled_dataset_file_not_found`, `metrics=null` |
| PDF preflight | `output/work_files/_phase5_pdf_preflight_2026-12-30.json` | 5 dokumen `PASS` |
| npm audit | `output/work_files/_phase5_npm_audit_2026-12-30.json` | 16 kerentanan (lihat di bawah); exit 1 |
| pip check | (dicatat di laporan ini) | 1 konflik dependensi; `pip-audit` tidak terpasang |

## 3. Temuan Keamanan Dependensi (Jujur, Tidak Diperbaiki dalam Phase 5)

`npm audit` (total 16; metadata: prod 73, dev 170, optional 49, total 242):

- **Critical (1, direct):** `vite` <=6.4.5 (path traversal pada optimized deps `.map`, NTLMv2 hash disclosure via launch-editor UNC path; fix tersedia di vite 8.4.6, major).
- **High (8):** `axios` (direct; ReDoS cookie name + resource throttling), `postcss` (direct), `browserslist` (transitive), `follow-redirects` (transitive), `form-data` (transitive), `nanoid` (transitive), `source-map-js` (transitive), `react-router` (transitive via react-router-dom).
- **Moderate (6):** `@remix-run/router`, `baseline-browser-mapping`, `esbuild` (fix butuh vite 8 major), `postcss-selector-parser`, `react-router-dom` (direct), `semver`.
- **Low (1):** `@babel/core` (transitive).

`pip check`: `contourpy 1.4.0 has requirement numpy>=2.0, but you have numpy 1.26.4.` `pip-audit` tidak terpasang sehingga audit CVE Python tidak dapat dijalankan.

Dampak: ini adalah temuan keamanan dependensi proyek (terutama tooling build frontend); build produksi tetap berhasil dan tidak ada kredensial nyata yang ditemukan. Perbaikan (mis. `npm audit fix`, upgrade Vite major, penyelarasan numpy) berisiko mengubah lockfile/build/dependensi dan berada di luar perubahan dokumen Phase 5; keputusan dan pengujian ulang menjadi tindakan pemilik proyek.

## 4. Tindakan Pemilik Proyek (`AUTHOR ACTION REQUIRED`)

1. Putuskan pemutakhiran dependensi frontend (minimal `npm audit fix` non-breaking; evaluasi peningkatan Vite major) dan jalankan ulang `npm run build` serta pytest.
2. Putuskan apakah lingkungan Python perlu `pip-audit` dan penyelarasan versi `numpy`/`contourpy`; verifikasi model DS5 tetap mereproduksi metrik setelah perubahan.
3. Jangan menganggap status dependency bersih sampai temuan ditangani atau diterima secara terdokumentasi.
