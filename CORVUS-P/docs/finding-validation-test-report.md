# Laporan Pengujian Validasi Temuan CORVUS

Tanggal: 30 Desember 2026. Lingkup: engine validasi berbasis bukti, integrasi orkestrator, helper frontend, dan triage arsip live v7. Tidak ada scan aktif ke target eksternal; seluruh pengujian memakai data contoh dalam memori, target HTTP loopback lokal untuk integration test yang sudah ada, dan pembacaan read-only CSV arsip.

## 1. Ringkasan hasil

| Pemeriksaan | Perintah | Hasil |
|---|---|---|
| Seluruh test backend | `python -m pytest -q` | **120 passed**, 0 failed (pembaruan 30 Des 2026; sebelumnya 82) |
| Test validasi temuan baru | `python -m pytest tests/test_finding_validation.py -q` | **17 passed**, 0 failed |
| Test Phase 2/3 AI + RF | `python -m pytest tests/test_phase2_phase3_ai_rf.py -q` | **14 passed**, 0 failed |
| Test Phase 4/7 redaksi + rekonsiliasi | `python -m pytest tests/test_phase4_phase7_reconciliation.py -q` | **12 passed**, 0 failed |
| Test Phase 10 harness eksperimen | `python -m pytest tests/test_phase10_http_experiment.py -q` | **6 passed**, 0 failed |
| Test regresi forensik v7 | `python -m pytest tests/test_v7_forensic_fixes.py -q` | lulus |
| Build frontend | `npm run build` (di `frontend/`) | **Sukses** (Vite 5.4.21, 1507 modul) |
| Triage arsip live v7 | `python scripts/triage_findings_validation.py` | 44 baris; `CONFIRMED=0, LIKELY=0, INCONCLUSIVE=44, REJECTED=0` |
| Integritas CSV sumber | SHA-256 sebelum/sesudah | `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D` (16.322 byte), tidak berubah |

Baseline sebelum pekerjaan ini: 65 passed. Penambahan 17 test baru tidak mengubah hasil test lama.

## 2. Cakupan 14 kasus wajib

Semua kasus diuji di `tests/test_finding_validation.py` tanpa jaringan:

| # | Kasus wajib | Test | Hasil |
|---:|---|---|---|
| 1 | FFuf 403 bukan eksposur | `test_ffuf_403_is_inconclusive_not_exposure` | `INCONCLUSIVE`, baseline diminta |
| 2 | FFuf 301 trailing-slash | `test_ffuf_301_is_inconclusive_normal_redirect` | `INCONCLUSIVE`, rule `redirect_trailing_slash` |
| 3 | FFuf 200 butuh body + baseline | `test_ffuf_200_needs_body_and_baseline_difference` | tanpa body `INCONCLUSIVE`; body signature `LIKELY`; baseline berbeda tetap `LIKELY`/`CONFIRMED` |
| 4 | Baseline soft-404 | `test_soft_404_baseline_match_is_rejected` | cocok baseline → `REJECTED`; body berbeda → `LIKELY` |
| 5 | SQLi tanpa bukti | `test_sqli_without_evidence_is_inconclusive` | `INCONCLUSIVE`, severity High tetap; output SQLMap → `CONFIRMED` (`test_sqli_with_sqlmap_confirmation_is_confirmed`) |
| 6 | Security headers butuh header mentah | `test_security_headers_need_raw_headers` | tanpa header `INCONCLUSIVE`; header mentah mengonfirmasi → `CONFIRMED`; semua header ada → `REJECTED`; clickjacking dengan XFO DENY → `REJECTED` |
| 7 | Cookie butuh `Set-Cookie` | `test_cookies_need_raw_set_cookie_header` | tanpa Set-Cookie `INCONCLUSIVE`; nilai cookie `secure_value` tidak menipu parsing atribut; flag lengkap → `REJECTED` |
| 8 | Reflected XSS butuh konteks | `test_reflected_xss_needs_context_not_just_payload` | tanpa konteks `INCONCLUSIVE`; ter-escape → `REJECTED`; mentah di body → `LIKELY`; DOM unescaped → `CONFIRMED`; canary alfanumerik → `INCONCLUSIVE` |
| 9 | IDOR butuh bukti akses tanpa otorisasi | `test_idor_needs_unauthorized_access_proof` | pola URL saja `INCONCLUSIVE`; proof akses + data → `CONFIRMED`; akses ditolak → `REJECTED` |
| 10 | Dedup + korelasi temuan terkait | `test_dedup_and_related_finding_correlation` | duplikat lintas tool digabung dengan konsensus; tiga temuan header di host sama masuk satu grup korelasi; host lain terpisah; tidak ada temuan dihapus oleh korelasi |
| 11 | Tidak ada bukti yang dikarang | `test_no_fabricated_evidence_added_or_input_mutated` | input tidak termutasi; tidak ada key `raw_request`/`raw_response`/`response_headers`/`set_cookie`/`baseline`/`dom_validation` yang ditambahkan; hanya key metadata validasi |
| 12 | RF inkompatibel bukan ground truth HTTP | `test_rf_is_not_http_ground_truth` | RF 99.9% + `Valid Finding` tidak menaikkan status (`INCONCLUSIVE`); `rf_advisory` menandai advisory-only dan domain DiverseVul; field historis dipertahankan |
| 13 | Label manual tidak tersentuh | `test_manual_labels_untouched_and_triage_read_only` | hash CSV sama sebelum/sesudah; 44 baris; kolom manual kosong; output triage terpisah tertulis; peringatan cakupan muncul untuk `COR-84FC60` dan `COR-6B1448` |
| 14 | Status validasi ≠ severity | `test_validation_status_is_independent_of_severity` | High tetap High walau `INCONCLUSIVE`; Low berstatus bukti kuat tetap Low |

Test tambahan:

- `test_archived_live_v7_is_inconclusive_without_raw_evidence`: arsip 44 temuan seluruhnya `INCONCLUSIVE`, tanpa `CONFIRMED`/`LIKELY`/`REJECTED`, setiap baris punya alasan dan bukti hilang.
- `test_rejected_only_when_evidence_contradicts_claim`: `REJECTED` hanya saat bukti menentang; `Set-Cookie` hilang tetap `INCONCLUSIVE`.

## 3. Verifikasi integrasi

- `tests/test_scan_pipeline_integration.py` (sudah ada) lulus: quick scan lokal tetap menghasilkan `missing_security_headers`, `clickjacking`, `rate_limiting`, RF confidence terisi, LLM offline fallback, durasi terukur. Artinya penghapusan FP-filter destruktif dan validasi pasca-dedup tidak merusak pipeline.
- `tests/test_ai_verdict.py` lulus: helper klasifikasi verdict lama tetap kompatibel; perubahan orkestrator (refusal tidak lagi TP, RF tidak lagi promosi) tidak mengubah kontrak helper tersebut.
- Build frontend sukses setelah perubahan `findingHelper.js` dan `AIBrainValidationCard.jsx`.

## 4. Hasil triage 44 temuan live v7

Artefak:

- `output/work_files/finding-validation-triage-report.md`
- `output/work_files/finding-validation-triage-2026-12-30.csv`
- CSV sumber `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` tidak diubah (SHA-256 terverifikasi).

Distribusi status: `INCONCLUSIVE=44`, status lain 0. Distribusi kategori validasi: `directory_discovery` 31, `cookie` 3, `security_headers` 3, `sql_injection` 1, `xss` 1, `idor` 1, `xxe` 1, `rate_limit` 1, `sri` 1, `tech_disclosure` 1. Distribusi severity tetap: High 1, Medium 7, Low 9, Informational 27.

Temuan yang **belum terverifikasi** (semua 44, prioritas utama):

1. `COR-C6200D` — SQLi High (Loxs): tidak ada request/response, status, atau bukti diferensial; hanya satu baris `[VULN]`.
2. `COR-0274C1`, `COR-03A1B6`, `COR-C8BA65` — cookie: tidak ada `Set-Cookie` mentah.
3. `COR-33CF72` (clickjacking), `COR-D75479` (HSTS), dan temuan missing security headers: tidak ada dump header mentah.
4. 31 FFuf: 403/401/301/302/200 tanpa body/header/baseline; status bukan bukti eksposur.
5. `COR-84FC60` (XSS) dan `COR-6B1448` (IDOR): endpoint di luar host target; perlu peringatan cakupan sebelum verifikasi.
6. `COR-577351` (XXE), `COR-EE9CEC` (rate limit), `COR-E3FF05` (SRI), `COR-598504` (version disclosure): heuristik tanpa bukti mentah.

## 5. Risiko sisa dan batasan

- Collector lama (custom checks/VulnCore/Loxs/FFuf) belum semuanya menyimpan header/body/`Set-Cookie`/baseline mentah; temuan dari pemindaian lama akan tetap `INCONCLUSIVE` sampai dipindai ulang dengan collector yang menyimpan bukti. Parser FFuf sekarang menyimpan `http_status`/`redirect`, parser Loxs mengekstrak `parameter`/`payload`, Normalizer mempertahankan field bukti mentah; namun FFuf belum memakai `-ac` dan VulnCore belum menyimpan dump header/body penuh.
- `ExistenceChecker` masih berjalan sebagai anomali advisory; ia tidak lagi menghapus temuan, tetapi belum diganti baseline multi-path yang lebih kuat.
- UI legacy `isFindingTruePositive` masih dipakai untuk filter `tp`/`fp` di beberapa halaman; untuk scan baru, hanya `CONFIRMED` yang dihitung TP dan sisanya masuk filter non-TP (termasuk `INCONCLUSIVE`), sehingga label "False Positive" pada halaman lama perlu dibaca sebagai "belum terkonfirmasi" sampai UI dipisah penuh.
- `caido_profile` fallback di Normalizer masih memakai nilai netral 1000/100 untuk fitur RF; nilai ini hanya memengaruhi skor advisory RF, bukan status validasi.
- Tidak ada klaim presisi, recall, F1, akurasi, atau penurunan false positive dari data live v7. Angka akurasi 58,66% / F1 12,69% yang ada di arsip berasal dari reproduksi DiverseVul (domain kode C/C++), bukan validasi HTTP.
- `.env` berisi kredensial aktif dan tidak disentuh/ditampilkan dalam pekerjaan ini; rotasi kredensial tetap tanggung jawab pengguna.

## 6. Kesesuaian untuk penelitian

Metodologi ini layak dipakai sebagai kerangka pelaporan yang jujur: pemisahan tegas antara severity, status validasi, dan RF advisory; aturan `REJECTED` hanya dengan bukti yang menentang klaim; `INCONCLUSIVE` tidak dihitung FP; serta jejak audit hash CSV. Untuk klaim evaluasi kuantitatif (presisi/recall/F1) diperlukan pelabelan manual baru pada salinan CSV dengan bukti mentah dan reviewer manusia; data saat ini belum memenuhi syarat tersebut.

## 7. Pembaruan 30 Desember 2026 (Phase 2, 3, 4, 7, 8, 10)

- Suite backend naik dari 82 menjadi **120 passed, 1 warning** (StarletteDeprecationWarning pada integration test). Log: `output/work_files/_corvus_pytest_2026-12-30_phase1_10.log` di work_files paket submisi.
- Cakupan baru:
  - AI-BRAIN structured output: JSON valid/fenced, invalid JSON, skema ketat, konsistensi verdict/is_valid, kode error aman tanpa konten mentah, retry maksimum 2 (invalid→valid, invalid→invalid, refusal/unavailable tanpa retry), error redaction, `MISSING` evidence + RF advisory-only pada prompt.
  - RF advisory-only: field terpisah, `predicted_class` dari argmax (bukan ambang CS), validasi bukti tidak berubah oleh RF 99,9%, `is_tp_finding` tidak terpengaruh RF/composite.
  - Ringkasan terkoreksi: legacy v7-like 24 manual + 19 unvalidated + 1 validation_error → `validated_count=0`, `manual_review_count=24`, `unvalidated_count=20`, `unvalidated=19`, `validation_error=1`; `legacy_summary` dipertahankan.
  - Redaksi bukti: Bearer/JWT/API key/hex, header sensitif, query/form/JSON secret, `Set-Cookie` (nama+flag dipertahankan), hasil validasi teredaksi tanpa mengubah verdict.
  - Parser & rekonsiliasi: metadata adapter, 7 raw → 4 canonical (3 merged, 0 dropped, `reconciliation_ok`), alasan eksklusi eksplisit, provenance placeholder Caido, kandidat duplikat lintas-scan bukan duplikat terkonfirmasi.
  - Phase 10: harness offline dengan fixture sintetis terkontrol (6 test); dataset berlabel manusia belum ada → `NOT_AVAILABLE` tanpa metrik.
- Build frontend (`npm run build`) sukses setelah penyesuaian `VulnDetailModal.jsx` dan `AIBrainValidationCard.jsx`.
- Tidak ada scan jaringan eksternal; tidak ada perubahan pada CSV manual, findings.json/scan.json v7, dataset DiverseVul, model DS5, paper/Audit/VR.
