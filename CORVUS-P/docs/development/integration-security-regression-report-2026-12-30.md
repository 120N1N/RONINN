# Laporan Integrasi, Keamanan, dan Regresi - CORVUS (30 Desember 2026)

**Status keseluruhan:** `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED` (pekerjaan teknis final lulus; butir penulis dan eksternal tetap terbuka)
**Prinsip:** hanya status `PASSED` bila ada eksekusi/log nyata; aktivitas yang tidak dijalankan ditulis `NOT_EXECUTED` dan tidak dihitung sebagai lulus.

## 1. Ringkasan Eksekusi

| Pemeriksaan | Status | Bukti |
|---|---|---|
| Backend unit/component/integration tests | `PASSED` | 120 passed, 0 failed, 1 warning (`StarletteDeprecationWarning`); log `output/work_files/_corvus_pytest_2026-12-30_final.log` |
| Frontend production build | `PASSED` | `npm run build` sukses; 1507 modules; 4,79 dtk; hanya warning Browserslist; log `output/work_files/_corvus_frontend_build_2026-12-30.log` |
| Secret scan repositori | `PASSED (0 credential nyata)` | 585 file teks dipindai; 1 `.env` dikecualikan dan tidak dibaca; 7 hit pola semuanya fixture sintetis di `tests/`; log `output/work_files/_secret_scan_2026-12-30.log` |
| Regresi Phase 2-12 via pytest | `PASSED` | Termasuk di dalam 120 test: Phase 2/3 AI/RF 14, Phase 4/7 rekonsiliasi 12, Phase 10 harness HTTP 6, validasi temuan 17, perbaikan forensik v7 5, integrasi pipeline scan 1, keamanan 4 |
| Live scan eksternal baru | `NOT_EXECUTED` | Finalisasi 30 Des 2026 tidak menjalankan scan eksternal baru; bukti live v7 adalah artefak historis 26 Des 2026 yang diverifikasi ulang, bukan scan baru |
| Destructive testing | `NOT_EXECUTED` | Tidak ada pengujian destruktif yang dijalankan |
| Konversi IEEE PDF eXpress (`73781X`) | `NOT_EXECUTED` | Belum ada hasil konversi/laporan; tindakan penulis |
| Submisi EDAS (`N35125`) | `NOT_EXECUTED` | Belum ada receipt EDAS; tindakan penulis |
| Turnitin / similarity (Q12) | `NOT_AVAILABLE` | Sengaja ditunda (INTENTIONALLY DEFERRED); bukan PASS |

## 2. Backend: Hasil pytest

- Perintah: `python -m pytest -o addopts= -q` dari root repositori `D:\folsrc\RONINN\CORVUS-P` (override `addopts=-q` di `pytest.ini` agar baris ringkasan tercatat di log).
- Hasil: **120 passed, 1 warning in 30.44s**; exit code 0.
- Satu-satunya peringatan: `StarletteDeprecationWarning` pada `tests/test_scan_pipeline_integration.py::test_quick_scan_pipeline_end_to_end` (pemakaian `httpx` dengan `starlette.testclient`).
- Tidak ada test yang di-skip/di-nonaktifkan untuk membuat hasil hijau.
- Cakupan file (19 berkas, total 120):

| Berkas uji | Lulus |
|---|---:|
| `test_ai_verdict.py` | 8 |
| `test_auth.py` | 3 |
| `test_benchmark_generator.py` | 5 |
| `test_celery_task_registration.py` | 1 |
| `test_confidence_engine.py` | 6 |
| `test_dom_validator.py` | 6 |
| `test_finding_validation.py` | 17 |
| `test_integrations.py` | 9 |
| `test_lab_allowlist.py` | 4 |
| `test_loxs_adapter.py` | 3 |
| `test_phase10_http_experiment.py` | 6 |
| `test_phase2_phase3_ai_rf.py` | 14 |
| `test_phase4_phase7_reconciliation.py` | 12 |
| `test_project_tooling.py` | 8 |
| `test_scan_outputs_persistence.py` | 1 |
| `test_scan_pipeline_integration.py` | 1 |
| `test_scan_probes.py` | 7 |
| `test_security.py` | 4 |
| `test_v7_forensic_fixes.py` | 5 |
| **Total** | **120** |

## 3. Frontend: Build Produksi

- Perintah: `npm run build` di `frontend/`.
- Hasil: `vite v5.4.21 building for production`, `1507 modules transformed`, `built in 4.79s`; aset keluaran `dist/index.html` (1,02 kB), `logo-*.png` (43,45 kB), `index-*.css` (77,83 kB), `index-*.js` (443,11 kB).
- Satu-satunya peringatan: data Browserslist/caniuse-lite berumur 8 bulan; tidak memengaruhi keberhasilan build.
- Build ini hanya memvalidasi kompilasi; tidak ada pengujian browser E2E baru pada finalisasi 30 Des 2026.

## 4. Secret Scan

- Skrip: `scripts/secret_scan_2026-12-30.py`; log: `output/work_files/_secret_scan_2026-12-30.log`.
- Cakupan: 585 file teks pada ekstensi kode/dokumen/konfigurasi (`.py`, `.js`, `.jsx`, `.json`, `.md`, `.txt`, `.yml`, `.ini`, `.sh`, `.ps1`, `.csv`, `.html`, `.css`, `.sql`, `.example`, dll.) di bawah repositori; direktori biner/besar (`.git`, `node_modules`, `datasets`, `models`, `logs`, `uploads`, `wordlists`, direktori build/cache) dilewati; file > 2 MB dan file biner dilewati.
- File `.env` nyata (1 berkas) **tidak dibaca, tidak dicetak, dan tidak dimasukkan ke manifest/deliverable**; `.env.example` tetap dipindai.
- Pola yang dicari: AWS access key, blok private key, Google API key, `sk-...`, GitHub token, Slack token, JWT-like, `Bearer ...`, dan assignment rahasia (`api_key`/`secret`/`password`/`token` = nilai panjang).
- Hasil: **7 hit, seluruhnya di berkas uji dan terverifikasi sebagai fixture sintetis**:
  - `tests/test_phase2_phase3_ai_rf.py` baris 44, 138, 221: token fixture (`pk-fixture...`, `Bearer abcdef123456`, `api_key=XYZ123456`) untuk menguji redaksi;
  - `tests/test_phase4_phase7_reconciliation.py` baris 35, 58: contoh JWT publik jwt.io (`eyJhbGci...`) dan `Bearer abcdef1234567890` untuk menguji redaksi;
  - `tests/test_scan_pipeline_integration.py` baris 114: `TestPassw0rd!` untuk pengujian autentikasi.
- Kesimpulan: **0 credential nyata ditemukan** pada berkas yang dipindai; nilai hit tidak dicetak utuh di log.

## 5. Regresi dan Integritas

- Perubahan finalisasi 30 Des 2026 mencakup TA (teks + cuplikan kode), Audit Report (baris status TA), dan dokumen pendukung; perubahan tersebut tidak menyentuh kode backend/frontend, sehingga hasil 120 test dan build frontend tetap berlaku untuk kode yang sama.
- Artefak immutable tidak diubah: model `rf_ds5_est100.pkl` (SHA-256 `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1`), worksheet manual (`590DA86C...`), `findings.json` (`A11AFD35...`), `scan.json` (`5403FFB2...`).
- Tidak dilakukan: retraining model, live scan eksternal baru, destructive testing, git commit/push, perubahan template IEEE resmi.
- Semua perubahan sesi 30 Des 2026 belum di-commit (repositori tidak berada dalam mode git untuk commit/push).

## 6. Keterbatasan dan Status yang Tidak Boleh Diklaim

- Lulus 120 test adalah bukti fungsional software, **bukan** bukti akurasi deteksi atau ground truth kerentanan.
- Live v7 (44 temuan) tetap seluruhnya `INCONCLUSIVE`; tidak ada klaim 44 kerentanan terkonfirmasi.
- Eksperimen HTTP berlabel manusia belum ada: `NOT_AVAILABLE`, `metrics: null`.
- PDF eXpress, EDAS, Turnitin, balasan Q14, verifikasi penulis, dan surat izin tertulis tetap terbuka untuk penulis (`AUTHOR ACTION REQUIRED`).
- Status keseluruhan: `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`; Q12 `NOT AVAILABLE - INTENTIONALLY DEFERRED`.
