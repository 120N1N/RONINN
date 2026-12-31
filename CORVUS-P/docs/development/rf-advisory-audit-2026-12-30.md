# Audit RF Advisory — CORVUS (30 Desember 2026)

**Status:** `ADVISORY_ONLY` — bukan validator temuan HTTP, bukan ground truth, tidak dipakai untuk klaim pengurangan false positive HTTP.
**Bukti pendukung:** `docs/v7-rf-master-audit-a-g.md`, `docs/v7-rf-inference-audit.md`, `docs/development/rf-source-domain-evaluation-2026-12-30.md`, `docs/development/rf-advisory-integration-2026-12-30.md`, `output/work_files/v7-finding-reconciliation.csv`.

## 1. Artefak Model (tidak diubah)

| Item | Nilai |
|---|---|
| Berkas | `models/rf_ds5_est100.pkl` |
| Ukuran | 6.441.161 B |
| SHA-256 | `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1` |
| Tautan DB snapshot | `CORVUSTEST/corvus_red.db` `trained_models` id 4 → `preprocessed_datasets` id 5 "DiverseVul Dataset" |
| Dataset | DiverseVul Dataset: 330.492 baris, 14 fitur |
| Split | Berstrata 80:20 `random_state=42` → 264.393 train / 66.099 test |
| Konfigurasi | 100 pohon, Gini, `class_weight=balanced`, `max_depth=15`, `random_state=42`, kelas `[0,1]` |
| Retraining | **TIDAK dilakukan**; artefak historis immutable |

## 2. Catatan Kritis Hasil Audit

1. **Domain tidak cocok:** label pelatihan adalah kerentanan kode sumber C/C++ DiverseVul, bukan validitas temuan HTTP/DAST.
2. **Fitur hampir seluruhnya mati:** dari 14 fitur, 13 konstan dengan importance 0,0; hanya `owasp_category` yang dominan (≈1,0).
3. **Encoding tidak konsisten:** training memakai kode kategori CWE 1–626; inferensi live memetakan `owasp_category` ke hash bucket MD5. Prediksi live tidak dapat ditafsirkan secara semantik.
4. **Metrik internal lemah (domain sumber, N=66.099):**

| Metrik | Nilai |
|---|---|
| Accuracy | 0,58658981225132 (58,66%) |
| Precision | 0,07216344930381358 (7,22%) |
| Recall | 0,523884930060702 (52,39%) |
| F1 | 0,12685327198364008 (12,69%) |
| FPR | 0,4095971754132563 (40,96%) |
| Confusion matrix | TN 36.788; FP 25.522; FN 1.804; TP 1.985 |
| Baseline mayoritas | 94,27% (**di atas** akurasi model) |
| Reproduksi | Refit 0 prediksi berbeda; skrip `_repro_split.py`/`_repro_ds5.py`; skrip batch asli DS5 14 fitur tidak ditemukan |

5. **Perilaku live v7 (diagnostik legacy):** formula komposit `CS = 0.50*P_RF + 0.30*S_tool + 0.20*S_DOM` ambang 0,70 memiliki ceiling 0,66 untuk temuan single-tool → 44/44 `predicted_class` legacy "False Positive"; raw argmax RF justru 35/44 kelas 1 (`class_1_valid`), 9/44 kelas 0 (`class_0_not_valid`). Keduanya **bukan** status validasi; status validasi seluruh 44 temuan adalah `INCONCLUSIVE` dari engine bukti.
6. **Klaim yang ditarik:** DS-05 30.000 rekaman; akurasi 92,80% (split 24.000/6.000); 7 fitur heuristik; reduksi false positive HTTP oleh RF; RF sebagai validator temuan.

## 3. Verifikasi Implementasi

| Pemeriksaan | Bukti | Status |
|---|---|---|
| Payload advisory | `backend/core/confidence.py::build_rf_advisory()`: `advisory_status="ADVISORY_ONLY"`, `used_for_validation=false`, `ground_truth_for_http=false`, `raw_model_prediction`, `model_confidence`, `advisory_label`, `evidence_validation_status`, `domain_note` | VERIFIED |
| Orkestrator | `backend/core/orchestrator.py`: RF hanya diagnostik; tidak ada lagi `pred_class = "Valid Finding" if cs >= 0.70 else "False Positive"` yang menentukan validasi | VERIFIED |
| Engine bukti | `backend/core/finding_validation.py`: `rf_advisory` non-otoritatif; status validasi dari bukti | VERIFIED |
| Verdict LLM | `backend/core/ai_verdict.py::is_tp_finding()` hanya menerima verdict LLM valid eksplisit; RF/confidence tidak mempromosikan TP | VERIFIED |
| Ringkasan API | `backend/api/routes.py::_augment_summary_validation_states()` menghitung `tp_count`/`fp_count` dari verdict; RF tidak menambah hitungan | VERIFIED |
| Frontend | `VulnDetailModal.jsx`, `AIBrainValidationCard.jsx`, `findingHelper.js`: label netral "Random Forest Advisory (ADVISORY_ONLY)" | VERIFIED |
| Test | `tests/test_phase2_phase3_ai_rf.py` (14 test) termasuk penolakan RF sebagai validator; total suite 120 passed, 1 warning | VERIFIED |
| Harness Phase 10 | `http_validation_experiment.py` menolak kolom RF/AI sebagai prediktor/ground truth | VERIFIED |

## 4. Bukti Per Temuan v7 (ringkas)

- 44/44 `analysis_rf_legacy_predicted_class = "False Positive"` (legacy ceiling).
- 35/44 `analysis_rf_model_predict_class = "class_1_valid"`; 9/44 `class_0_not_valid`.
- 0 temuan mendapat status validasi dari RF; seluruhnya `INCONCLUSIVE`; 0 `CONFIRMED`/`LIKELY`/`REJECTED`.

## 5. Keputusan Final

1. RF tetap `ADVISORY_ONLY`; tidak boleh dipakai untuk validasi HTTP, skor risiko otoritatif, atau klaim pengurangan false positive.
2. Evaluasi internal DiverseVul hanya dilaporkan sebagai **evaluasi domain sumber yang lemah**, dengan baseline mayoritas 94,27% ditampilkan sebagai pembanding.
3. Metrik HTTP berlabel manusia tetap `NOT_AVAILABLE` sampai eksperimen Phase 10 dijalankan dengan label manusia.
4. Legacy `scripts/inject_reports.py` (baris `predicted_class` ambang 0,70) adalah helper demo/benchmark sintetis, bukan jalur produksi/validasi; tetap diarsipkan apa adanya dan tidak boleh dijadikan dasar klaim.
5. Tidak ada perubahan pada model, dataset, atau prediksi historis.
