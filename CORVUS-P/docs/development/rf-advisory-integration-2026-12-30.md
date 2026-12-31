# Integrasi Random Forest sebagai Advisory (Phase 3)

## 1. Latar belakang audit

Audit forensik v7 (`docs/v7-rf-inference-audit.md`, `docs/v7-rf-master-audit-a-g.md`) menunjukkan:

- Model `models/rf_ds5_est100.pkl` dilatih pada DiverseVul (label kerentanan kode sumber C/C++), dengan `class_weight=balanced`, 100 estimator, `max_depth=15`, 14 fitur. Hanya `owasp_category` yang memiliki importance 1,0; 13 fitur lainnya konstan/importance 0,0.
- Encoding training (kode kategori CWE 1–626) tidak cocok dengan inference live (hash bucket MD5 OWASP), sehingga prediksi live tidak dapat ditafsirkan sebagai validitas temuan HTTP.
- Pada live v7, formula komposit legacy `CS = 0.50*P_RF + 0.30*S_tool + 0.20*S_DOM` dengan ambang 0,70 tidak mungkin tercapai untuk temuan single-tool (ceiling 0,66), sehingga 44/44 temuan dilabeli `"False Positive"` meskipun argmax RF 35/44 adalah kelas 1.
- Metrik DS5 pada test set DiverseVul: accuracy 0,5866; precision 0,0722; recall 0,5239; F1 0,1269; FPR 0,4096 (TN 36.788, FP 25.522, FN 1.804, TP 1.985). Ini metrik domain kode sumber, **bukan** metrik validasi HTTP.

## 2. Keputusan desain

RF berstatus **`ADVISORY_ONLY`** untuk temuan HTTP:

- Bukan ground truth; tidak boleh menolak atau mengonfirmasi temuan.
- Tidak boleh menaikkan status validasi engine bukti atau verdict LLM.
- Tidak boleh dipakai sebagai predictor/ground truth eksperimen HTTP (Phase 10 menolak kolom RF).
- Prompt AI-BRAIN melabeli konteks RF sebagai `RF Advisory (ADVISORY_ONLY, bukan bukti validasi HTTP)`.

## 3. Pemisahan field

`build_rf_advisory()` di `backend/core/confidence.py` menghasilkan:

| Field | Nilai | Catatan |
|---|---|---|
| `advisory_status` | `"ADVISORY_ONLY"` | status advisory |
| `advisory_only` / `used_for_validation` / `ground_truth_for_http` | `true` / `false` / `false` | penanda tegas |
| `raw_model_prediction` | 0 atau 1 (argmax model) | prediksi mentah kelas pada domain kode sumber |
| `model_confidence` | probabilitas kelas terprediksi | `p_rf` bila argmax=1, `1-p_rf` bila argmax=0 |
| `advisory_label` | `RF_ADVISORY_LEAN_VALID` / `RF_ADVISORY_LEAN_INVALID` / `RF_ADVISORY_UNAVAILABLE` | label advisory netral |
| `evidence_validation_status` | `PENDING_ENGINE_VALIDATION` lalu disinkronkan ke `validation_status` | dimensi bukti terpisah |
| `p_rf`, `p_rf_pct` | probabilitas kelas 1 | diagnostik |
| `s_tool`, `v_dom`, `composite_score`, `confidence_pct`, `confidence_level` | diagnostik legacy | tidak dipakai validasi |
| `predicted_class` | `Valid Finding`/`False Positive` dari argmax | label kompatibilitas; bukan status validasi |
| `domain_note` | teks batas domain | DiverseVul bukan ground truth HTTP |
| `formula` | penanda formula legacy (tidak dipakai validasi) | transparansi |

`confidence.py::analyze_findings()` (endpoint `/confidence-analysis`) juga mengembalikan `advisory_status`, `advisory_only`, `used_for_validation`, `ground_truth_for_http`, `raw_model_prediction`, `model_confidence`, `domain_note` per temuan.

## 4. Integrasi orkestrator dan evidence engine

- Phase 6: `orchestrator.py` menghitung `p_rf`, `s_tool`, `v_dom`, dan `cs` hanya untuk diagnostik; `rf_validation` berisi payload advisory lengkap; tidak ada lagi `pred_class = "Valid Finding" if cs >= 0.70 else "False Positive"` yang menentukan validasi.
- Phase 6.55: `validate_findings()` menjalankan engine bukti; setelahnya `evidence_validation_status` pada `rf_validation`/`rf_advisory` disinkronkan dengan `validation_status`.
- `finding_validation.py::rf_advisory` memuat `present: true`, `advisory_only`, `advisory_status`, `used_for_validation`, `ground_truth_for_http`, `advisory_label`, `predicted_class`, `raw_model_prediction`, `model_confidence`, `confidence_pct`, `p_rf`, `evidence_validation_status`, `domain_note`.
- `ai_verdict.py::is_tp_finding()` hanya menerima verdict LLM valid eksplisit; RF dan `confidence_score` tidak pernah mempromosikan temuan menjadi True Positive.
- `routes.py::_augment_summary_validation_states()` menghitung ulang `tp_count`/`fp_count` dari `count_verdicts`; RF tidak menambah hitungan.

## 5. Frontend

- `VulnDetailModal.jsx` menampilkan kartu "Random Forest Advisory (ADVISORY_ONLY)" dengan gaya netral (bukan hijau/merah berdasarkan `predicted_class`), menampilkan `P_RF`, `raw_model_prediction`, `model_confidence`, `evidence_validation_status`, diagnostik komposit legacy, dan `domain_note`.
- `AIBrainValidationCard.jsx` menampilkan ringkasan `rf_advisory` (advisory-only, bukan ground truth) di samping status validasi bukti.
- `findingHelper.js` tidak memakai RF untuk `isFindingTruePositive`; fallback `rf.confidence_pct` hanya untuk tampilan skor confidence.

## 6. Batas ilmiah

- Evaluasi internal DS5 tetap dilaporkan sebagai artefak source-domain (VERIFIED sebagai artefak, lemah secara metrik).
- Klaim RF sebagai validator temuan HTTP / pengurang false positive tetap **NOT VERIFIED**.
- Klaim akurasi HTTP tidak boleh dibuat dari angka DS5. Evaluasi HTTP hanya dari eksperimen berlabel manusia Phase 10.
- Angka historis (DS5 metrik, 44 temuan v7) tidak diubah.
