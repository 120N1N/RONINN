# Finalisasi Random Forest: Evaluasi Source-Domain dan Status Advisory

Dokumen ini merangkum bukti final RF per 30 Desember 2026. RF **tidak** dipakai untuk memvalidasi temuan HTTP dan tidak boleh diklaim mengurangi false positive HTTP.

## 1. Artefak dan provenance
- Model: `models/rf_ds5_est100.pkl`, SHA-256 `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1`, 6.441.161 byte; identik byte-per-byte pada salinan repositori yang diperiksa.
- Tautan DB: `CORVUSTEST/corvus_red.db` `trained_models` id 4 (2026-05-29) ← `preprocessed_datasets` id 5 "DiverseVul Dataset".
- Dataset sumber: DiverseVul 330.492 baris, 14 fitur; split berstrata 80:20 `random_state=42` → 264.393 train / 66.099 test.
- Metrik DS-05 (30.000 rekaman, 92,80%) **ditarik** karena dataset, split, dan skrip pelatihan tidak tersedia.

## 2. Skema, pelatihan, inferensi, dan encoding label
- 100 pohon, impurity Gini, `class_weight=balanced`, `max_depth=15`, `random_state=42`, kelas `[0, 1]`.
- 14 fitur tersimpan: `severity_score`, `tool_source`, `owasp_category`, `endpoint_depth`, `has_payload`, `response_length`, `caido_request_verb`, `caido_param_count`, `caido_auth_headers_present`, `caido_content_type`, `caido_response_size_mean`, `caido_response_size_std`, `caido_status_codes_seen`, `caido_endpoint_depth`; skema 7 dan 12 fitur ditarik.
- Label training adalah label kerentanan kode sumber C/C++ pada DiverseVul (bukan validitas temuan HTTP).
- Importance fitur: hanya `owasp_category` yang penting (≈1,0); 13 fitur lain konstan/importance 0,0. Training memakai kode kategori CWE (1–626), sedangkan inference live memetakan `owasp_category` ke hash bucket MD5; pemetaan ini tidak konsisten secara semantik dan menjadi bukti bahwa prediksi live tidak dapat ditafsirkan sebagai validitas HTTP.

## 3. Evaluasi internal yang direproduksi
Confusion matrix 66.099 baris: TN = 36.788, FP = 25.522, FN = 1.804, TP = 1.985.

| Metrik | Nilai |
|---|---|
| Accuracy | 0,5866 (58,66%) |
| Precision | 0,0722 (7,22%) |
| Recall | 0,5239 (52,39%) |
| F1-score | 0,1269 (12,69%) |
| FPR | 0,4096 (40,96%) |

Baseline kelas mayoritas mencapai akurasi 94,27%, di atas model (58,66%). Refit dengan konfigurasi yang sama menghasilkan 0 prediksi berbeda dari 66.099 baris (hanya byte serialisasi yang berbeda). Skrip batch asli DS5 14 fitur tidak ditemukan; reproduksi memakai arsip `_repro_split.py`/`_repro_ds5.py`.

## 4. Perilaku pada live v7 (diagnostik legacy)
- Formula komposit legacy `CS = 0.50*P_RF + 0.30*S_tool + 0.20*S_DOM` dengan ambang 0,70 memiliki ceiling 0,66 untuk temuan single-tool, sehingga 44/44 temuan mendapat `predicted_class` legacy "False Positive".
- Raw RF argmax memprediksi kelas 1 untuk 35/44 temuan.
- Keduanya bukan status validasi: seluruh 44 temuan berstatus `INCONCLUSIVE` dari engine bukti.

## 5. Posisi final
- RF adalah `ADVISORY_ONLY`: `used_for_validation=false`, `ground_truth_for_http=false`, tidak menambah hitungan validated/TP/FP.
- Evaluasi internal DS5 sah hanya sebagai artefak source-domain yang lemah; evaluasi HTTP berlabel manusia adalah Phase 10 dan saat ini `NOT_AVAILABLE`.
- Prompt AI-BRAIN memberi label RF sebagai advisory, bukan bukti validasi HTTP; frontend menampilkan RF secara netral.
