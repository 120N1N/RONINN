# Kontrak Ringkasan API (`ai_summary`) — Schema v2

Berlaku untuk `GET /scan/{scan_id}` (dan endpoint ringkasan yang memakai `ensure_ai_summary`/`_augment_summary_validation_states` di `backend/api/routes.py`). Ringkasan historis tidak ditimpa di database: representasi terkoreksi dibuat saat respons dan nilai lama dipertahankan di `legacy_summary`.

## 1. Prinsip

- `validated_count` **hanya** menghitung keputusan akhir AI (`validated_confirmed + validated_rejected`). Manual Review **bukan** validated.
- `tp_count`/`fp_count` dihitung dengan `count_verdicts()`: hanya verdict LLM eksplisit valid. RF, composite confidence, dan prediksi model tidak pernah menambah `tp_count`/`fp_count`.
- `validation_error` adalah dimensi operasional terpisah; error parse/skema bukan Manual Review dan bukan False Positive.
- Ringkasan tidak mengklaim ground truth manual; field `ground_truth_note` disertakan.

## 2. Field schema v2

| Field | Tipe | Keterangan |
|---|---|---|
| `summary_schema_version` | int | `2` untuk representasi terkoreksi |
| `summary_corrected` | bool | `true` bila hasil augmentasi ringkasan legacy |
| `total_findings` | int | Jumlah temuan final scan |
| `validated_confirmed` | int | Temuan dengan verdict LLM valid True Positive |
| `validated_rejected` | int | Temuan dengan verdict LLM valid False Positive |
| `validated_total` | int | `validated_confirmed + validated_rejected` |
| `manual_review_required` | int | Temuan yang masuk antrean Manual Review |
| `unvalidated` | int | Belum ada verdict/fallback tanpa error |
| `validation_error` | int | Error parse/skema/unavailable/exception |
| `validated_count` | int | Legacy key; kini = `validated_total` (bukan jumlah manual review) |
| `tp_count` | int | Legacy key; = `validated_confirmed` untuk verdict valid |
| `fp_count` | int | Legacy key; = `validated_rejected` untuk verdict valid |
| `manual_review_count` | int | Legacy key; = jumlah Manual Review |
| `unvalidated_count` | int | Legacy key; = `unvalidated + validation_error` (semua temuan tanpa verdict akhir) |
| `validation_error_count` | int | = `validation_error` |
| `avg_confidence` / `avg_ai_confidence` | float | Rata-rata confidence LLM yang memiliki payload validasi (bukan bukti validasi) |
| `ai_reviewed_count` | int | Jumlah temuan dengan payload AI-BRAIN (termasuk Manual Review) |
| `ground_truth_note` | string | Penegasan bukan ground truth |
| `executive_summary` | string | Ringkasan eksekutif |
| `legacy_summary` | object | Nilai historis yang dipertahankan: `validated_count`, `tp_count`, `fp_count`, `manual_review_count`, `unvalidated_count`, `avg_confidence`, `executive_summary` |
| `timestamp` | string/null | Waktu scan (bila tersedia) |

## 3. Aturan augmentasi

- Jika ringkasan sudah memiliki `validated_confirmed` dan `validation_error` (ringkasan v2 baru), fungsi mengembalikan ringkasan apa adanya.
- Jika ringkasan legacy (mis. `validated_count=24`, `manual_review_count=24`, `unvalidated_count=20` pada live v7) dibaca, fungsi:
  1. menyalin key legacy ke `legacy_summary`;
  2. menghitung ulang `validated_confirmed/validated_rejected/manual_review_required/unvalidated/validation_error` dari `scan.findings` dengan `count_validation_states`;
  3. menghitung ulang `tp_count/fp_count/manual_review_count` dengan `count_verdicts`;
  4. mengatur `validated_count = validated_total`, `unvalidated_count = states.unvalidated`, `validation_error_count = states.validation_error`.
- Untuk live v7 (44 temuan, 0 confirmed, 0 rejected, 24 manual review, 19 unvalidated, 1 validation_error): representasi terkoreksi menjadi `validated_count=0`, `tp_count=0`, `fp_count=0`, `manual_review_count=24`, `unvalidated_count=20`, `validation_error_count=1`, `manual_review_required=24`, `unvalidated=19`, `validation_error=1`. Data historis di database tidak diubah.

## 4. Catatan kompatibilitas frontend/PDF

- `backend/utils/pdf_generator.py` fallback summary memakai `count_validation_states` dan `count_verdicts`; tidak lagi `len(validated_findings)` untuk `validated_count`.
- Frontend helper (`findingHelper.js`) memprioritaskan `validation_status`/`ai_brain_validation_error`; `getFindingConfidenceScore` boleh memakai `rf.confidence_pct` hanya untuk tampilan confidence, bukan untuk validasi.
- RF ditampilkan melalui field advisory (`rf_validation`/`rf_advisory`) dan tidak pernah menjadi `isFindingTruePositive`.
