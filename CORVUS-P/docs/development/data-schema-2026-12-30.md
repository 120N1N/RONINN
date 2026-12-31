# Skema Data Temuan CORVUS (pasca-Phase 2/3/7, 30 Desember 2026)

Dokumen ini merangkum field yang relevan untuk audit, API, dan frontend. Field historis tetap dipertahankan; penambahan bersifat aditif.

## 1. Status validasi (dimensi bukti, 4 level)

| Field | Nilai | Arti |
|---|---|---|
| `validation_status` | `CONFIRMED`, `LIKELY`, `INCONCLUSIVE`, `REJECTED` | Hasil engine validasi berbasis bukti |
| `validation_confidence` | 0.0–1.0 | Kekuatan bukti menurut engine (bukan probabilitas model) |
| `validation_category` | mis. `sql_injection`, `security_headers`, `cookie`, `directory_discovery` | Kategori kanonik yang dipakai validator |
| `validation_reason` | string | Alasan singkat berbahasa Indonesia |
| `validation_rules` | list[string] | Rule yang terpicu |
| `missing_evidence` | list[string] | Bukti yang tidak tersedia (mis. `raw_response_headers`) |
| `observed_evidence` | dict | Ringkasan kehadiran bukti (boolean/nilai teramati; cookie name, headers missing) |
| `validation_source` | string | Sumber validasi (evidence engine) |
| `validation_is_evidence_based` | boolean | Penanda bahwa status berasal dari bukti |
| `severity_label` | string | Cermin severity; severity tidak diubah engine |
| `scope_status` / `scope_warning` | string | Penanda temuan di luar scope target |
| `correlation_key`, `correlation_group`, `correlation_group_size`, `related_finding_ids` | mixed | Korelasi temuan terkait (tidak menggabungkan/menghapus) |

## 2. Status operasional (terpisah dari status validasi)

- `ai_brain_status`: `"Validated"`, `"Validation error: {error_type}"`, `"Refusal Detected"`, `"LLM unavailable, fallback to heuristic rule."` (historis), atau status legacy lain.
- `ai_brain_validation_error`: boolean — `True` untuk error parse/skema/unavailable/exception.
- `ai_brain_error_type`: `invalid_json`, `schema_error`, `empty_response`, `llm_unavailable`, `exception`, atau `None`.
- `ai_brain_attempts`: 1 atau 2 (batas retry).
- `ai_brain_validation_errors`: maksimum 5 kode error aman.
- `ai_brain_verdict`: label legacy (`True Positive`, `False Positive`, `Manual Review`, dll.) — **bukan** pengganti `validation_status`.
- `ai_brain_valid`: `True` hanya bila verdict LLM valid eksplisit; `False`/`None` untuk lainnya.
- `ai_brain_manual_review`: boolean.
- `ai_suggested_severity`: saran severity LLM, tidak menimpa `severity`.
- `ai_brain_schema_version`: `1` untuk output tervalidasi skema Phase 2.

Aturan baca: `count_validation_states()` memprioritaskan status validasi operasional (mis. `ai_brain_validation_error=True` → `validation_error`) dan tidak menghitung Manual Review sebagai validated.

## 3. AI-BRAIN validation payload (`ai_brain_validation`)

Hanya field ter-normalisasi:

```json
{
  "verdict": "TRUE_POSITIVE | FALSE_POSITIVE | MANUAL_REVIEW_REQUIRED",
  "is_valid": true,
  "confidence_score": 0.0,
  "reasoning": "...",
  "recommendation": "...",
  "adjusted_severity": "CRITICAL | HIGH | MEDIUM | LOW | INFORMATIONAL",
  "evidence_matched": "..."
}
```

`verdict` dan `is_valid` wajib konsisten: `TRUE_POSITIVE` ↔ `is_valid=true`; `FALSE_POSITIVE`/`MANUAL_REVIEW_REQUIRED` ↔ `is_valid=false`.

## 4. RF advisory (`rf_validation` / `rf_advisory`)

| Field | Arti |
|---|---|
| `advisory_status` | selalu `ADVISORY_ONLY` |
| `advisory_only` | `true` |
| `used_for_validation` | `false` |
| `ground_truth_for_http` | `false` |
| `advisory_label` | `RF_ADVISORY_LEAN_VALID`, `RF_ADVISORY_LEAN_INVALID`, `RF_ADVISORY_UNAVAILABLE` |
| `raw_model_prediction` | argmax model 0/1 (kelas pada domain kode sumber) |
| `model_confidence` | probabilitas kelas terprediksi (0.0–1.0) |
| `evidence_validation_status` | status engine bukti; terpisah dari output RF |
| `p_rf`, `p_rf_pct` | probabilitas kelas 1 (legacy diagnostic) |
| `s_tool`, `v_dom`, `composite_score`, `confidence_pct`, `confidence_level` | diagnostik legacy; tidak dipakai validasi |
| `predicted_class` | label kompatibilitas dari argmax (`Valid Finding`/`False Positive`), bukan status validasi |
| `domain_note` | catatan bahwa model dilatih pada DiverseVul (kode sumber C/C++) |
| `model_name`, `threshold`, `formula`, `tools_detected` | metadata |

`finding_validation.py` menyalinnya ke `rf_advisory` dengan `present: true` dan `evidence_validation_status` sinkron `validation_status`.

## 5. Provenance bukti & Caido

| Field | Nilai |
|---|---|
| `evidence_provenance` | `ACTUAL_TELEMETRY`, `HEURISTIC_PROFILE`, `PLACEHOLDER_DEFAULT`, `UNKNOWN` |
| `evidence_source` | mis. `caido_profile:caido`, `caido_profile:heuristic`, `placeholder_default` |
| `caido_profile_source` | sumber profil |
| `caido_evidence_is_placeholder` | `true` bila placeholder default (bukan telemetry) |
| `caido_request_verb`, `caido_param_count`, `caido_auth_headers_present`, `caido_content_type`, `caido_response_size_mean`, `caido_response_size_std`, `caido_status_codes_seen`, `caido_endpoint_depth` | fitur profil; hanya bernilai bukti bila provenance `ACTUAL_TELEMETRY` |

## 6. Dedup & rekonsiliasi

**Normalizer (dalam scan):**

- `is_duplicate`: `true` bila temuan kanonik menyerap duplikat dalam scan yang sama.
- `duplicate_candidate`: `true` bila hash cocok dengan fingerprint scan sebelumnya (belum duplikat terkonfirmasi).
- `deduplication_status`: `UNIQUE`, `CANONICAL_WITH_DUPLICATES`, `CROSS_SCAN_CANDIDATE`.
- `duplicate_group_id`, `duplicate_group_size`, `duplicate_source_ids`, `canonical_finding_id`, `original_scan_id`, `canonical_scan_id`.

**Reconciliation (Phase 7):**

- Per temuan kanonik: `source_tool`, `adapter_version`, `parsing_status`, `reconciliation_status` (`FORWARDED_CANONICAL` | `CANONICAL_WITH_MERGED_DUPLICATES`), `normalization_status`, `merged_raw_record_indices`, `raw_scanner_reference` (`tool`, `adapter_version`, `records`, `record_count`, `duplicate_record_indices`, metadata parser).
- Laporan: `scan.tool_outputs["scanner_reconciliation"]` dengan `schema_version`, `raw_records_total`, `normalized_findings_total`, `forwarded_canonical`, `merged_as_duplicate`, `dropped`, `reconciliation_ok`, `adapters` (statistik per adapter), `records` (setiap raw record: `raw_record_index`, `tool`, `adapter_version`, `parsing_status`, `evidence_provenance`, `raw_scanner_reference`, `normalized_finding_id`, `normalization_status`, `exclusion_reason`, `endpoint`, `type`).

Setiap raw finding harus muncul di `records` dengan status rekonsiliasi; record yang tidak menjadi canonical memiliki `exclusion_reason` eksplisit.

## 7. Ringkasan (`ai_summary`, schema v2)

Lihat `api-summary-contract-2026-12-30.md`.

## 8. Bukti mentah yang dibaca/dipertahankan

`raw_request`, `raw_response`, `raw_response_body`, `raw_response_headers`, `response_headers`, `set_cookie`, `baseline`/`soft_404_baseline`, `http_status`/`status_code`, `length`, `redirect`, `raw` (output tool), `dom_validation`, `reflection_context`, `access_control_test`/`idor_proof`, `xxe_proof`, `rate_limit_test`, `differential`/`sqli_evidence`, `ssti_proof`, `refuted`.

Field bukti pada salinan hasil validasi diredaksi; nama header/flag dipertahankan untuk keperluan audit.
