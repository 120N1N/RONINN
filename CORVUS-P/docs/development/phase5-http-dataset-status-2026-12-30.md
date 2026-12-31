# Phase 5 - Status Dataset HTTP dan Evaluasi Phase 10 (30 Desember 2026)

**Status dataset:** `NOT_AVAILABLE` (0 baris berlabel manusia)
**Status Phase 10:** `NOT_AVAILABLE`; `metrics: null`
**RF:** tetap `ADVISORY_ONLY`; bukan validator false positive HTTP; bukan ground truth.

## 1. Schema 17 Field Phase 5

| # | Field | Keterangan |
|---|---|---|
| 1 | `record_id` | ID unik baris |
| 2 | `finding_id` | ID temuan sumber |
| 3 | `source_dataset` | `HISTORICAL_REAL_EVIDENCE` / `PUBLIC_LICENSED_DATASET` / `AUTHORIZED_LAB_BENCHMARK` / `SYNTHETIC` |
| 4 | `source_reference` | URL/DOI/arsip/sitasi/bukti internal |
| 5 | `source_license` | Lisensi/izin eksplisit; `UNKNOWN` tidak diterima untuk ground truth nyata |
| 6 | `vulnerability_type` | Tipe kerentanan ternormalisasi |
| 7 | `endpoint_context` | Metode + path/parameter (boleh diredaksi, scope jelas) |
| 8 | `request_evidence` | Request verbatim (rahasia diredaksi) atau referensi bukti |
| 9 | `response_evidence` | Response verbatim atau referensi bukti |
| 10 | `evidence_reference` | Path/URL/hash artefak bukti |
| 11 | `validation_method` | Cara label ditetapkan |
| 12 | `reviewer_a_label` | `TRUE_POSITIVE`/`FALSE_POSITIVE`/`UNCERTAIN`/`EXCLUDED` |
| 13 | `reviewer_b_label` | Independen dari Reviewer A |
| 14 | `adjudication_label` | Keputusan konsensus/adjudikasi |
| 15 | `split_group` | Kunci grup untuk mencegah kebocoran lintas split |
| 16 | `dataset_version` | Tag versi immutable |
| 17 | `provenance_status` | `VERIFIED`/`PARTIALLY_VERIFIED`/`UNVERIFIED`/`SYNTHETIC_NOT_GROUND_TRUTH` |

## 2. Artefak yang Dibuat

| Artefak | Path | Status |
|---|---|---|
| Schema doc | `experiments/http_validation/PHASE5_DATASET_SCHEMA.md` | Dibuat |
| Template 17 kolom | `experiments/http_validation/TEMPLATE_phase5_human_labeled_http_findings.csv` (header 17 kolom, 0 baris) | Dibuat |
| Inventory | `experiments/http_validation/phase5_dataset_inventory.json` | Dibuat (`status=NOT_AVAILABLE`, `metrics=null`) |
| Validator | `scripts/validate_http_dataset_phase5.py` | Dibuat; dijalankan exit 0 `STATUS=NOT_AVAILABLE ROWS=0 ERRORS=0` |
| Evaluator Phase 10 | `scripts/evaluate_http_validation_experiment.py` | Dijalankan exit 2 `status=NOT_AVAILABLE`, reason `human_labeled_dataset_file_not_found`, `metrics=null` |
| Dataset berlabel | `experiments/http_validation/human_labeled_http_findings.csv` | Sengaja TIDAK dibuat |

Log: `output/work_files/_phase5_http_dataset_validator_2026-12-30.log`; `output/work_files/_phase5_http_experiment_evaluator_2026-12-30.log`.

## 3. Pemisahan Kategori Data

| Kategori | Jumlah baris | Aturan |
|---|---|---|
| Historical real evidence | 0 | Hanya dengan raw request/response dan provenance/lisensi jelas; 44 temuan v7 tidak memenuhi (tidak ada bukti HTTP mentah, tidak ada label) |
| Public licensed dataset | 0 | Hanya dengan lisensi eksplisit |
| Authorized lab benchmark | 0 | Hanya dengan dokumen otorisasi lab dan setup reproducible |
| Synthetic | 0 | Tidak boleh menjadi ground truth dunia nyata; wajib `SYNTHETIC_NOT_GROUND_TRUTH`; validator menolak jika dipakai sebagai data nyata |

## 4. Gerbang Kelayakan Phase 10

| Gate | Status | Bukti |
|---|---|---|
| Label berbasis bukti | `FAIL` | 0 label; 44 temuan INCONCLUSIVE tanpa raw HTTP |
| Provenance/lisensi jelas | `FAIL` | Tidak ada dataset |
| Tidak ada duplikasi/kebocoran lintas split | `PASS` (vakum; validator siap memeriksa) | Validator 0 error pada 0 baris |
| Dataset reproducible | `FAIL` | Tidak ada file dataset |

Karena minimal satu gate gagal, Phase 10 tidak dijalankan dan tetap `NOT_AVAILABLE` dengan `metrics: null`; RF tetap `ADVISORY_ONLY`.

## 5. Tindakan Pemilik Proyek (`AUTHOR ACTION REQUIRED`)

1. Bila ingin menjalankan Phase 10: kumpulkan bukti HTTP mentah (request/response) yang sah untuk sekumpulan temuan, tetapkan label oleh dua reviewer manusia independen beserta adjudikasi, isi 17 field sesuai schema, pastikan lisensi/izin dan tidak ada kebocoran split.
2. Jangan membuat/mengisi dataset dengan data sintetis sebagai ground truth.
3. Sampai dataset tersedia dan lolos validator, pertahankan `NOT_AVAILABLE`/`null` di semua dokumen.
