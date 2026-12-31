# Changelog Pengembangan Phase 1–10 — 30 Desember 2026

Semua perubahan kode berada di repo pengembangan `D:\folsrc\RONINN\CORVUS-P`; tidak ada commit/push (bukan repo git). Artefak historis v7 dan dokumen paper/Audit/VR tidak diubah.

## Phase 1 — Inspeksi komponen

- Jalur utama diinspeksi: `orchestrator.py`, `ai_brain.py`, `ai_verdict.py`, `confidence.py`, `finding_validation.py`, `normalizer.py`, `parser.py`, `routes.py`, `pdf_generator.py`, `train.py`, helper frontend, kartu validasi, modal detail, laporan.
- Baseline sebelum perubahan sesi: 87 passed.

## Phase 2 — AI-BRAIN: validasi terstruktur, retry terbatas, error aman

**File:** `backend/core/ai_brain.py`, `backend/core/orchestrator.py`, `backend/core/ai_verdict.py`, `backend/api/routes.py`, `backend/utils/pdf_generator.py`

- Menghapus bukti karangan fallback (`"Detection confirmed by automated scanner signature match."`) dan pemakaian `remediation` sebagai bukti; bukti yang tidak ada ditulis eksplisit `MISSING: ...`.
- Prompt mewajibkan JSON valid dengan `verdict` (`TRUE_POSITIVE | FALSE_POSITIVE | MANUAL_REVIEW_REQUIRED`), `is_valid` boolean, `confidence_score` 0.0–1.0, `reasoning`; `verdict` dan `is_valid` harus konsisten. RF diberi label `RF Advisory (ADVISORY_ONLY, bukan bukti validasi HTTP)` dan bukan dasar verdict.
- `AIBrainValidator.parse_validation_response()`: status `ok` / `empty_response` / `invalid_json` / `schema_error`; hanya kode error aman (tanpa konten mentah atau rahasia) yang dikembalikan.
- `AIBrainValidator.validate_validation_schema()`: validasi tipe ketat (`is_valid` harus boolean; string `"true"`/`"false"` dinormalisasi; `confidence_score` numerik 0–1; `verdict` enum; konsistensi `verdict` vs `is_valid`; `adjusted_severity` enum). Hanya field ter-normalisasi yang dikembalikan.
- `AIBrainValidator.safe_error_summary()`: redaksi Bearer/token/api-key/hex panjang, satu baris, maksimum 180 karakter.
- `AIBrainValidator.request_validation()`: loop retry terbatas (`max_attempts=2`, awal + 1 retry korektif dengan echo assistant dan pengingat skema). Refusal dan LLM unavailable tidak di-retry.
- Status hasil di temuan:
  - sukses → `ai_brain_status="Validated"`, `ai_brain_validation_error=False`, `ai_brain_attempts`, `ai_brain_schema_version=1`;
  - gagal parse/skema → `ai_brain_status="Validation error: {error_type}"`, `ai_brain_validation_error=True`, `ai_brain_error_type`, `ai_brain_validation_errors[:5]`, `ai_brain_valid=None`;
  - refusal → `ai_brain_status="Refusal Detected"`, `ai_brain_verdict="Manual Review"`, `ai_brain_valid=None`, bukan TP;
  - LLM unavailable awal → status `"LLM unavailable, fallback to heuristic rule."`, `ai_brain_validation_error=True`, `error_type="llm_unavailable"`;
  - exception → `Validation error: {ExceptionType}` dengan ringkasan error teredaksi.
- `ai_verdict.py`: `is_tp_finding()` hanya menerima verdict LLM eksplisit valid (tidak lagi dari RF `predicted_class` atau `confidence_score`); `classify_validation_state()` memprioritaskan `validation_error`; `count_verdicts()` memisahkan `validated = tp + fp` dari `reviewed = tp + fp + manual`.
- Ringkasan API/PDF fallback tidak lagi menghitung Manual Review sebagai `validated_count`; `validated_count = validated_confirmed + validated_rejected`, `tp_count/fp_count` direkomputasi lewat `count_verdicts`.

## Phase 3 — RF advisory-only

**File:** `backend/core/confidence.py`, `backend/core/orchestrator.py`, `backend/core/finding_validation.py`, `frontend/src/components/VulnDetailModal.jsx`, `frontend/src/components/AIBrainValidationCard.jsx`

- `build_rf_advisory()` menggantikan label validasi lama. Field baru dipisahkan:
  - `advisory_status="ADVISORY_ONLY"`, `advisory_only=True`, `used_for_validation=False`, `ground_truth_for_http=False`;
  - `raw_model_prediction` (argmax 0/1), `model_confidence` (probabilitas kelas terprediksi), `advisory_label` (`RF_ADVISORY_LEAN_VALID` / `RF_ADVISORY_LEAN_INVALID` / `RF_ADVISORY_UNAVAILABLE`);
  - `evidence_validation_status` (disinkronkan dari Phase 6.55);
  - `p_rf`, `s_tool`, `v_dom`, `composite_score`, `confidence_pct` dipertahankan sebagai diagnostik legacy; `formula` menyatakan tidak dipakai untuk validasi.
- `predicted_class` legacy kini diturunkan dari argmax model, bukan dari ambang komposit `CS >= 0.70`; dengan demikian ceiling single-tool 0,66 tidak lagi memaksa semua temuan menjadi `"False Positive"`.
- `orchestrator.py` Phase 6 tidak lagi menetapkan kelas validasi dari skor komposit; hanya menyimpan `rf_validation` advisory dan `dom_validation` untuk XSS.
- `analyze_findings()` (`confidence.py`, endpoint `/confidence-analysis`) menandai output `ADVISORY_ONLY`, `raw_model_prediction`, `model_confidence`, `domain_note`; `predicted_class` hanya label kompatibilitas.
- `finding_validation.py::rf_advisory` menyertakan field advisory baru dan `evidence_validation_status`; engine bukti tetap tidak memakai RF untuk menaikkan status.
- Frontend `VulnDetailModal.jsx` tidak lagi mewarnai hijau/merah berdasarkan `Valid Finding`/`False Positive`; kartu berjudul "Random Forest Advisory (ADVISORY_ONLY)" menampilkan P_RF, raw prediction, model confidence, evidence validation, dan catatan domain. `AIBrainValidationCard.jsx` menampilkan advisory secara netral.
- `MLEngine.calculate_confidence_score()` dan test lama tetap dipertahankan untuk kompatibilitas.

## Phase 4 — Engine validasi berbasis bukti & redaksi

**File:** `backend/core/finding_validation.py`, `backend/utils/redaction.py` (baru)

- Engine 4 status (`CONFIRMED`, `LIKELY`, `INCONCLUSIVE`, `REJECTED`) sudah ada dari pekerjaan sebelumnya; seluruh 44 temuan live v7 tetap `INCONCLUSIVE` tanpa bukti mentah.
- Redaksi bukti baru: `backend/utils/redaction.py` meredaksi Bearer/JWT/API key/hex panjang/query & form/JSON secret, header sensitif, dan nilai cookie pada `Set-Cookie` sambil mempertahankan nama cookie dan flag (`HttpOnly`, `Secure`, `SameSite`).
- `validate_finding()` meredaksi field bukti pada salinan hasil setelah validasi struktur; input asli tidak dimutasi; keputusan validasi tidak berubah.
- Redaksi `set_cookie` top-level dan nested `set_cookie` ditangani; `contains_unredacted_secret()` tersedia untuk QA.

## Phase 5–6 — Validasi pipeline & dedup

- Sudah ada: `finding_triage.py`, `scripts/triage_findings_validation.py`, integrasi `correlate_findings()`/`validate_findings()` di Phase 6.55, dedup semantik di `normalizer.py`.
- Phase 6.55 menyinkronkan `evidence_validation_status` ke `rf_validation` dan `rf_advisory`; `validation_summary` disimpan di `scan.tool_outputs["ai_brain_summary"]`.

## Phase 7 — Rekonsiliasi scanner (raw → normalized)

**File:** `backend/core/scanner_reconciliation.py` (baru), `backend/utils/parser.py`, `backend/core/orchestrator.py`

- Parser menyimpan metadata adapter:
  - `adapter_version` (mis. `ffuf-json-adapter/1.1`, `loxs-text-adapter/1.1`, `sqlmap-text-adapter/1.0`, `dalfox-json-text-adapter/1.0`, `nuclei-jsonl-adapter/1.0`);
  - `parsing_status="PARSED"`;
  - `raw_scanner_reference` (indeks baris/result, URL/endpoint, status, panjang, excerpt terbatas).
- `reconcile_findings(raw_findings, normalized_findings, target)`:
  - merekonsiliasi setiap record raw: `normalization_status` (`FORWARDED_CANONICAL` / `MERGED_AS_DUPLICATE` / `DROPPED`), `exclusion_reason` (mis. `WITHIN_SCAN_DUPLICATE_MERGED`, `NOT_IN_FINAL_OUTPUT`), `normalized_finding_id`, `adapter_version`, `parsing_status`, `evidence_provenance`, `raw_scanner_reference`;
  - melaporkan `raw_records_total`, `normalized_findings_total`, `forwarded_canonical`, `merged_as_duplicate`, `dropped`, `reconciliation_ok`, statistik per adapter;
  - memperkaya temuan kanonik dengan `source_tool`, `adapter_version`, `parsing_status`, `raw_scanner_reference` (record_count, duplicate_record_indices), `reconciliation_status`, `normalization_status`, `merged_raw_record_indices`.
- Orkestrator menjalankan rekonsiliasi setelah `Normalizer.deduplicate` dan menyimpan laporannya di `scan.tool_outputs["scanner_reconciliation"]`.
- `adapter_key_for()` memprioritaskan `source` asli di atas `tools_detected` yang digabung saat dedup sehingga provenance adapter tidak tertukar (mis. heuristic-core vs VulnCore).

## Phase 8 — Frontend detail temuan

**File:** `frontend/src/components/VulnDetailModal.jsx`, `frontend/src/components/AIBrainValidationCard.jsx`; build ulang `frontend/dist`.

- Kartu AI-BRAIN dan RF advisory ditampilkan terpisah dan netral.
- Ditambahkan panel **Evidence & Provenance**:
  - kelengkapan bukti (raw request, response body, response headers, Set-Cookie, soft-404 baseline) dengan status ADA/MISSING, daftar `missing_evidence` dan `validation_rules`;
  - asal scanner (`source`, `tools_detected`, `source_tool`, `adapter_version`, `parsing_status`, `evidence_source`, `reconciliation_status`, ringkasan `raw_scanner_reference`) dan peringatan placeholder Caido;
  - relasi duplikat/korelasi (`deduplication_status`, `duplicate_candidate`, `duplicate_group_id`, `canonical_finding_id`, `duplicate_source_ids`, `correlation_group`, `related_finding_ids`);
  - riwayat tinjauan manual & AI-BRAIN (`ai_brain_status`, `ai_brain_attempts`, `ai_brain_error_type`, `ai_brain_verdict`, `manual_label`, `reviewer`, `reviewed_at`, `manual_notes`);
  - bukti mentah teredaksi yang dapat di-expand; bila tidak ada ditampilkan pesan `MISSING`.
- Tidak mengubah desain global/template; hanya menambah panel di dalam modal detail yang ada.

## Phase 9 — Regression tests

Test baru/terbaru:

- `tests/test_phase2_phase3_ai_rf.py`: parsing/skema ketat, kode error aman, retry terbatas (valid setelah retry, invalid dua kali, refusal/unavailable tanpa retry, retry yang berakhir refusal), error redaction, prompt `MISSING` + RF advisory, `build_rf_advisory` dan pemisahan dari validasi.
- `tests/test_phase4_phase7_reconciliation.py`: redaksi teks/value/field dan hasil validasi, parser metadata FFuf/Loxs, rekonsiliasi 7 raw → 4 normalized (3 merged, 0 dropped), anotasi canonical, provenance placeholder Caido, `adapter_key_for`, kandidat duplikat lintas-scan bukan duplikat terkonfirmasi.
- `tests/test_phase10_http_experiment.py`: metrik confusion matrix, abstain/coverage, baseline paired, penolakan label AI/kolom RF, dataset kosong → `NOT_AVAILABLE`.
- `tests/test_ai_verdict.py`: ekspektasi `validated`/`reviewed` diperbarui; RF/composite confidence tidak pernah menjadi TP.
- `tests/test_scan_pipeline_integration.py`: asersi log LLM unavailable disesuaikan (`LLM unavailable for`, `no validation decision recorded`).
- `tests/test_v7_forensic_fixes.py`, `tests/test_finding_validation.py`, `tests/test_confidence_engine.py`: tetap lulus.

## Phase 10 — Eksperimen HTTP berlabel manusia (terpisah)

- Ditambahkan `backend/core/http_validation_experiment.py`, `scripts/evaluate_http_validation_experiment.py`, `experiments/http_validation/README.md`, `experiments/http_validation/TEMPLATE_human_labeled_http_findings.csv`.
- Ground truth wajib manusia (`label_provenance`, `reviewer_id`); label AI dan kolom prediksi RF ditolak untuk analisis utama. Kolom `dataset_origin` memisahkan `HUMAN_LABELED_HTTP_DATASET` vs `SYNTHETIC_TEST_FIXTURE`.
- Aturan keputusan pre-registered: CORVUS `CONFIRMED` positif, `REJECTED` negatif, `LIKELY`/`INCONCLUSIVE` abstain; baseline scanner `ALERT` positif. Melaporkan CM, precision, recall, F1, FPR, accuracy, specificity, coverage, abstain, dan baseline pada subset yang sama.
- **Status: belum ada dataset berlabel manusia**; harness default mengembalikan `NOT_AVAILABLE` (`dataset_file_not_found`) dan tidak menghasilkan angka. Fixture sintetis hanya untuk unit test.
- Angka historis v7 dan metrik DiverseVul/DS5 tidak diubah dan bukan hasil eksperimen ini.

## Phase 12 — Dokumentasi

- Dokumen pengembangan baru di `docs/development/` (lihat `README.md`).
- Pembaruan ringkas `docs/finding-validation-methodology.md` dan `docs/finding-validation-test-report.md` untuk mencerminkan Phase 2/3/4/7/10 dan jumlah test 120.
- Manifest SHA256, worklog, dan log pytest akan diperbarui setelah dokumen final ditulis; paper/Audit/VR tidak diubah; QA dokumen v7 dijalankan ulang untuk memastikan status lama tetap utuh.

## Status yang sengaja belum diubah

- Paper EN/ID, `Audit_Klarifikasi_15_Pertanyaan`, `Validation_Report`, dokumen BAB IV/BAB V, panduan, dan arsip v7: tidak diubah.
- Q14: keputusan penulis VERIFIED belum diterapkan ke dokumen/generator; status dokumen tetap 13 VERIFIED / 1 PARTIALLY VERIFIED / 1 NOT AVAILABLE.
- Q12 similarity/Turnitin: tetap NOT AVAILABLE.
- Status keseluruhan paket submisi: **NOT READY FOR SUBMISSION**.
