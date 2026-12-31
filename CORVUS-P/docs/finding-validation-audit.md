# Audit Validasi Temuan CORVUS

Tanggal audit: 30 Desember 2026. Lingkup: alur validasi temuan, bukti, baseline/soft-404, deduplikasi, confidence vs severity, dan status validasi `CONFIRMED` / `LIKELY` / `INCONCLUSIVE` / `REJECTED`. Tidak ada scan aktif ke target eksternal dalam audit ini.

## 1. Ringkasan eksekutif

Validasi temuan CORVUS saat ini **belum berbasis bukti yang dapat diaudit**. Kelas utama masalah:

1. **Status validasi biner dan mencampur severity/confidence/RF.** Temuan hanya dihitung True Positive / False Positive / Manual Review / Unvalidated. `isFindingTruePositive` di frontend menganggap temuan valid bila `rf_validation.predicted_class == "Valid Finding"` atau `confidence_score >= 50`, walaupun tidak ada bukti HTTP.
2. **Bukti mentah sering hilang di parser dan modul scanner.** FFuf hanya menyimpan URL/status/length; Loxs adapter hanya menyimpan satu baris `[VULN]`; security header/cookie/HSTS tidak menyimpan dump header atau `Set-Cookie`; XSS tidak menyimpan konteks refleksi.
3. **Soft-404/baseline tidak andal dan dapat membuang temuan tanpa status.** `ExistenceChecker` memakai MD5 2000 karakter pertama, satu path acak, dan mengembalikan `False` juga saat error/non-200. Orkestrator lalu menghapus temuan tersebut tanpa jejak `INCONCLUSIVE`.
4. **Deduplikasi dangkal.** Hash `endpoint|type|parameter` belum menormalkan alias tipe (`directory_discovery` vs `Exposed Directory or File`, varian header/cookie) dan tidak mengelompokkan temuan terkait (mis. tiga temuan cookie `PHPSESSID`, tiga temuan header).
5. **RF diperlakukan seperti ground truth HTTP.** Model dilatih pada DiverseVul (kode sumber statis C/C++), metrik yang jujur adalah accuracy 58,66% / F1 12,69% pada domain tersebut; ia tidak boleh menentukan status validitas temuan HTTP.
6. **Klaim LLM tidak selalu berbasis bukti.** Jalur refusal LLM menetapkan `ai_brain_valid=True`, confidence 0,75, verdict `True Positive`; `is_tp = val_json.is_valid or rf_is_valid`; `adjusted_severity` dari LLM menimpa `severity` temuan.

## 2. Bukti audit per berkas

| Area | Berkas / baris | Temuan |
|---|---|---|
| Klasifikasi biner | `backend/core/ai_verdict.py:103-168` | Hanya TP/FP/Manual/Unvalidated; tidak ada `CONFIRMED/LIKELY/INCONCLUSIVE/REJECTED`. |
| Frontend | `frontend/src/utils/findingHelper.js:6-25` | RF `predicted_class` atau skor >= 50 dianggap TP; tidak ada status validasi. |
| Kartu AI | `frontend/src/components/AIBrainValidationCard.jsx:10-11,34-42` | Default `isValid=true`, confidence 0,85; non-valid selalu ditampilkan "False Positive", termasuk yang belum dapat diputuskan. |
| Orkestrator: AI | `backend/core/orchestrator.py:1024-1052` | Refusal -> TP tanpa bukti; `is_tp` = LLM valid **atau** RF valid; confidence = max(LLM, RF); `adjusted_severity` menimpa severity. |
| Orkestrator: FP filter | `backend/core/orchestrator.py:688-704` | `ExistenceChecker.is_really_vulnerable` menghapus temuan (bukan memberi status `INCONCLUSIVE`). |
| ExistenceChecker | `backend/utils/existence_checker.py:12-109` | Hash MD5 konten 2000 karakter; baseline satu path; error/exception/non-200 -> `False`; tipe pasif selalu `True`. |
| Dedup | `backend/utils/normalizer.py:14-33,36-143` | Hash tidak menormalkan alias tipe; fallback Caido mengarang ukuran respons 1000/100; tidak ada korelasi temuan terkait. |
| Parser FFuf | `backend/utils/parser.py:91-126` | Tidak menyimpan baseline soft-404, body, header, atau redirect; `-ac` tidak dipakai di perintah FFuf. |
| Parser Loxs | `backend/utils/parser.py:154-183` | Setiap baris dengan `[VULN]`/`found` menjadi temuan; tidak ada request/response/diferensial. |
| Parser Nuclei/Dalfox/SQLMap | `backend/utils/parser.py:10-89,128-152` | Nuclei menyimpan `raw` tetapi tidak mengekstrak request/response; Dalfox tidak menyimpan konteks refleksi; SQLMap menyimpan output di `raw` (sudah lebih baik). |
| Custom checks | `backend/core/vuln_custom.py:9-204` | Header/cookie/HSTS/CORS/clickjacking hanya menyimpan deskripsi; `Set-Cookie` mentah tidak disimpan; admin panel memakai HEAD tanpa body; XXE hanya heuristik form. |
| VulnCore | `backend/core/VulnCore/a02_cryptographic_failures.py:41-74`, `a03_injection.py:54-118`, `a05_security_misconfiguration.py:29-118` | Temuan tidak membawa `response_headers`, `set_cookie`, `http_status`, `raw_response`, konteks refleksi, atau bukti diferensial. |
| RF | `backend/core/confidence.py:124-324`, `docs/benchmark_provenance.md`, `docs/BAB_IV_HASIL_DAN_PEMBAHASAN.md:145-166` | Fitur HTTP dipetakan ke model DiverseVul; `predicted_class` dinamai "Valid Finding"/"False Positive" seolah ground truth HTTP. |
| CSV live v7 | `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` | 44 baris; kolom manual kosong; bukti hanya ringkasan teks (status/length/deskripsi), tanpa header/body mentah, baseline, atau request/response. |

## 3. Audit 44 temuan live v7 (ringkas)

Sumber: `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` (SHA-256 `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D`, 16.322 byte, dibaca saja; tidak diubah).

- Distribusi sumber: ffuf 31, VulnCore 8, tanpa source 5; severity: Informational 27, Low 9, Medium 7, High 1.
- 8 temuan ffuf berstatus 403, 17 berstatus 301 (mayoritas redirect trailing-slash), 2 berstatus 401, 1 berstatus 302, 3 berstatus 200. Tidak ada body/header/baseline tersimpan.
- Satu-satunya High: `COR-C6200D` SQL Injection dari adapter kompatibel-Loxs, hanya satu baris `[VULN] ... (param=email; payload="'")` tanpa request/response/diferensial.
- 24 temuan berstatus `Manual Review` LLM, 1 gagal parse JSON, 20 belum tervalidasi; 0 TP/0 FP LLM bukan hasil validasi.
- Dua temuan VulnCore berada di luar host target: `COR-84FC60` (`fonts.googleapis.com`) dan `COR-6B1448` (`smpbptahfidzattaubah.sch.id`); keduanya perlu peringatan cakupan.
- Kesimpulan triage awal: tanpa bukti mentah, **tidak ada temuan yang dapat di-`CONFIRMED` atau di-`REJECTED`**; semua berstatus `INCONCLUSIVE` dengan daftar bukti yang hilang. Ini bukan label manual TP/FP.

## 4. Rencana implementasi

1. **Modul baru `backend/core/finding_validation.py`** (deterministik, tanpa jaringan):
   - Empat status: `CONFIRMED`, `LIKELY`, `INCONCLUSIVE`, `REJECTED`; `validation_confidence` terpisah dari `severity`.
   - Aturan per kategori: directory/FFuf (403/401/301/302/200 + baseline soft-404), SQLi (butuh output SQLMap terkonfirmasi/diferensial), security headers/HSTS/clickjacking (butuh header mentah), cookie (butuh `Set-Cookie` mentah), reflected XSS (butuh payload + konteks/body/DOM), IDOR/BOLA (butuh bukti akses tanpa otorisasi), XXE, rate limiting, tech disclosure, SRI, info disclosure, generic.
   - Bukti yang hilang selalu `INCONCLUSIVE`, bukan `REJECTED`; `REJECTED` hanya bila ada bukti yang menentang klaim (header/flag ada, payload ter-escape, cocok baseline soft-404, akses ditolak).
   - Tidak pernah membuat request/response/header/evidence baru; hanya membaca field yang ada.
   - RF hanya dilaporkan sebagai `rf_advisory` (`advisory_only=true`, `ground_truth_for_http=false`) dan tidak memengaruhi status.
   - Korelasi temuan: `correlation_key`, `correlation_group`, `related_finding_ids` untuk temuan terkait (cookie, header, endpoint sama); dedup Normalizer tetap untuk duplikat persis.
2. **Normalizer & parser**: normalisasi alias tipe, mempertahankan bukti mentah dari parser, menyimpan `http_status`/`length`/`redirect` untuk FFuf, parameter/payload untuk Loxs, `request`/`response` Nuclei, `-ac` pada FFuf.
3. **Evidence collection**: custom checks dan modul VulnCore menyimpan `http_status`, `response_headers`, `set_cookie`, `raw_response` (cuplikan), `dom_validation`, dan bukti terstruktur (rate limit, dll.) tanpa request tambahan yang berlebihan.
4. **Orkestrator**: hentikan penghapusan temuan oleh `ExistenceChecker`; jalankan engine setelah dedup; refusal LLM tidak lagi mengklaim TP; severity tidak ditimpa `adjusted_severity`; confidence tidak diambil dari RF; ringkasan menyertakan hitungan status validasi.
5. **Backend helper & frontend**: `ai_verdict`/`findingHelper` memprioritaskan `validation_status`; UI menampilkan 4 status, alasan, bukti hilang, dan RF sebagai advisory.
6. **Triage**: modul `backend/core/finding_triage.py` + skrip `scripts/triage_findings_validation.py` membaca CSV secara read-only dan menulis laporan terpisah di `output/work_files/`.
7. **Tes**: `tests/test_finding_validation.py` untuk 14 kasus wajib; tanpa scan jaringan eksternal.
8. **Dokumentasi**: `docs/finding-validation-methodology.md`, `docs/finding-validation-test-report.md`, `output/work_files/finding-validation-triage-report.md`.

## 4a. Status implementasi (30 Desember 2026)

- [x] `backend/core/finding_validation.py`: engine deterministik 4 status, aturan per kategori, baseline soft-404, `rf_advisory`, `scope_warning`, korelasi temuan.
- [x] `backend/core/finding_triage.py` + `scripts/triage_findings_validation.py`: triage CSV read-only + verifikasi SHA-256; artefak di `output/work_files/`.
- [x] `backend/core/orchestrator.py`: FP-filter tidak lagi menghapus temuan; Phase 6.55 menjalankan engine; refusal LLM tidak lagi TP; RF tidak lagi promosi; `adjusted_severity` tidak menimpa severity (disimpan `ai_suggested_severity`); ringkasan menyertakan `validation_summary`.
- [x] `backend/utils/normalizer.py`: alias tipe kanonik + penggabungan field bukti mentah tanpa fabrikasi.
- [x] `backend/utils/parser.py`: FFuf menyimpan `http_status`/`redirect`/`content_type`; Loxs mengekstrak `parameter`/`payload`.
- [x] `frontend/src/utils/findingHelper.js` + `AIBrainValidationCard.jsx`: prioritas `validation_status`, hanya `CONFIRMED` = TP, kartu menampilkan status/alasan/bukti hilang/RF advisory, tidak default True Positive/False Positive.
- [x] `tests/test_finding_validation.py`: 17 test untuk 14 kasus wajib + tambahan; total suite 82 passed; build frontend sukses.
- [x] Dokumen: `docs/finding-validation-methodology.md`, `docs/finding-validation-test-report.md`, `output/work_files/finding-validation-triage-report.md` (+ CSV triage terpisah).
- [ ] Tindak lanjut (di luar audit ini): collector bukti mentah di VulnCore/custom checks, `-ac` FFuf, penggantian `ExistenceChecker` dengan baseline multi-path, dan pelabelan manual baru oleh reviewer manusia.

## 5. Batasan dan hal yang sengaja tidak diubah

- CSV lembar kerja manual, `docs/100_sampel_verifikasi_manual_bab4.csv`, dataset DiverseVul, model `.pkl`, dokumen paper/TA, dan hasil historis tidak diubah.
- Tidak ada klaim akurasi, presisi, recall, F1, atau penurunan false positive dari live v7.
- Tidak ada scan aktif ke target eksternal; seluruh verifikasi memakai unit test dengan data contoh/lokal.

## 6. Pembaruan 30 Desember 2026 (Phase 2, 3, 4, 7, 8, 10)

Audit ini tetap menjadi catatan kondisi saat itu (02:21 WIB, suite 82 passed). Setelahnya dikerjakan pengembangan incremental yang tidak mengubah artefak historis v7:

- **Phase 2 (AI-BRAIN):** parse/skema ketat, kode error aman, retry korektif maksimum 1 kali (`request_validation`), status `validation_error` terpisah; Manual Review tidak dihitung `validated_count`.
- **Phase 3 (RF advisory-only):** `build_rf_advisory` memisahkan `advisory_status`, `raw_model_prediction`, `model_confidence`, `evidence_validation_status`; `predicted_class` hanya label kompatibilitas dari argmax. RF tidak dipakai engine bukti atau LLM untuk memutuskan validitas.
- **Phase 4 (redaksi):** `backend/utils/redaction.py` meredaksi token/kredensial/cookie pada salinan hasil validasi tanpa mengubah verdict.
- **Phase 7 (rekonsiliasi):** `backend/core/scanner_reconciliation.py` memetakan setiap record raw ke temuan kanonik atau memberi `exclusion_reason`; parser menyimpan `adapter_version`/`parsing_status`/`raw_scanner_reference`.
- **Phase 8 (frontend):** kartu RF dinetralkan menjadi advisory; panel Evidence & Provenance ditambahkan di modal detail.
- **Phase 10 (eksperimen terpisah):** harness `backend/core/http_validation_experiment.py` + `scripts/evaluate_http_validation_experiment.py`; dataset berlabel manusia belum tersedia sehingga status `NOT_AVAILABLE` tanpa metrik.
- **Verifikasi:** suite backend **120 passed, 1 warning** (`_corvus_pytest_2026-12-30_phase1_10.log`); build frontend sukses.
- **Dokumentasi:** `docs/development/` (arsitektur, skema data, kontrak ringkasan API, RF advisory, redaksi/rekonsiliasi, status Phase 10, keterbatasan, changelog).
- **Tidak berubah:** CSV manual v7, `findings.json`/`scan.json` v7, dataset DiverseVul, model DS5, paper/Audit/VR, status **NOT READY FOR SUBMISSION**, Q12 **NOT AVAILABLE**.
