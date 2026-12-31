# Audit Inferensi Random Forest v7

Tanggal: 2026-12-30
Model: `models/rf_ds5_est100.pkl`
SHA-256 model: `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1`
Data latih/uji: `datasets/preprocessed/323383750fb840628f27d7f0eb49e88e_{train,test}.csv`
SHA-256 train: `005FC74158D6CFECE9278B72D9B43F6101942B24D79A56D3F36B930F3DA3FC55`
SHA-256 test: `36E521DAF272F264C61D506E17BE2EDA4A27D218F2369F8F5F7C741F19B2FE2C`
Sumber temuan: `findings.json` v7 (`A11AFD35...972F`, 44 temuan).

## 1. Pertanyaan audit dan jawaban singkat

| Pertanyaan | Jawaban berbasis bukti |
|---|---|
| Kenapa semua 44 "False Positive"? | Bukan karena `model.predict`. `orchestrator.py` menetapkan `predicted_class = "Valid Finding" if cs >= 0.70 else "False Positive"`, dengan `cs = 0.50*p_rf + 0.30*s_tool + 0.20*v_dom`. Pada v7, ceiling `cs` adalah 0.66, sehingga label FP dijamin untuk semua temuan. |
| Apakah model menerima data scanner? | Ya. 14 fitur diekstrak dari temuan nyata (`extract_finding_features`), termasuk `owasp_code`, severity, endpoint depth, has_payload, source; bukan fallback seragam. Namun 13 dari 14 fitur memiliki importance 0.0 dan nilai training-nya konstan; hanya `owasp_category` yang menentukan probabilitas. |
| Apakah `p_rf` tersimpan cocok dengan model? | Ya. Rekomputasi `predict_proba` dari `rf_ds5_est100.pkl` untuk 44 temuan cocok persis dengan `rf_validation.p_rf` tersimpan. |
| Apakah model memakai label/Encoding yang konsisten? | Peta label training 0/1; kelas model 0/1. `predicted_class` legacy adalah label turunan ambang composite, bukan kelas model. `model.predict` kelas 1 untuk 35 temuan (A05+A08) dan kelas 0 untuk 9 temuan. |
| Apakah RF mengubah `valid`/`severity`/`confidence`? | RF tidak mengubah `severity` final. RF hanya advisory; `confidence_score`/`confidence_level` v7 dihitung dari composite `cs` legacy (43 LOW, 1 MEDIUM), bukan probabilitas model murni. `adjusted_severity` AI-validator tidak mengubah `severity` dan di v7 tidak ada yang berbeda. |
| Apakah semua 44 FP? | **Tidak.** Tidak ada dasar untuk menyimpulkan demikian. Semua 44 tetap `INCONCLUSIVE` dan belum tervalidasi manual. |

## 2. Artefak model

- Tipe: `RandomForestClassifier` (100 estimator, `max_depth=15`, `class_weight='balanced'`, `random_state=42`, criterion gini).
- `feature_names_in_` (14): `severity_score`, `tool_source`, `owasp_category`, `endpoint_depth`, `has_payload`, `response_length`, `caido_request_verb`, `caido_param_count`, `caido_auth_headers_present`, `caido_content_type`, `caido_response_size_mean`, `caido_response_size_std`, `caido_status_codes_seen`, `caido_endpoint_depth`.
- `feature_importances_`:
  - `owasp_category = 1.0`
  - 13 fitur lainnya = `0.0` (presisi 4 desimal; nilai eksak 0.0).

Implikasi: keputusan pohon hanya bercabang pada `owasp_category`. Fitur seperti `severity_score`, `has_payload`, `caido_response_size_mean`, dan `tool_source` tidak memengaruhi `predict_proba` pada model ini.

## 3. Skema training vs inference

### Training (DS5)

- Train: 264.393 baris × 15 kolom (14 fitur + `label`); label train `{0: 249237, 1: 15156}`.
- Test: 66.099 baris × 15 kolom; label test `{0: 62310, 1: 3789}`.
- Semua fitur non-OWASP konstan di train dan test:

| Fitur | Nilai konstan train/test |
|---|---|
| `severity_score` | 1.0 |
| `tool_source` | 1 |
| `endpoint_depth` | 0 |
| `has_payload` | 0 |
| `response_length` | 0 |
| `caido_request_verb` | 1 |
| `caido_param_count` | 0 |
| `caido_auth_headers_present` | 0 |
| `caido_content_type` | 1 |
| `caido_response_size_mean` | 1000.0 |
| `caido_response_size_std` | 100.0 |
| `caido_status_codes_seen` | 1 |
| `caido_endpoint_depth` | 1 |

- `owasp_category` bervariasi: 623 nilai unik di train (rentang 1–626), 576 di test.
- `map_labels` pada `backend/core/preprocess.py` memetakan string positif (`1`, `true`, `malicious`, `attack`, `vuln`, `yes`, `danger`, `truepositive`, `tp`) ke 1; sisanya/NaN ke 0. Label DS5 numerik 0/1.

### Inference (`backend/core/confidence.py`)

- `extract_finding_features(finding, feature_names)` memetakan field temuan ke 14 nama fitur yang sama:
  - `severity_score` dari `cvss` atau peta severity (Critical 9.0, High 7.5, Medium 5.5, Low 3.0, lainnya 1.0);
  - `tool_source` = hash bucket MD5 dari `source`;
  - `owasp_category` = hash bucket MD5 dari `owasp_code`/`category`;
  - `endpoint_depth` = jumlah segmen path;
  - `has_payload` = 1 bila `payload`/`evidence` ada;
  - `response_length` = `caido_response_size_mean`, fallback panjang evidence atau 1000.0;
  - fitur `caido_*` dari field `caido_*` temuan (lihat `docs/v7-evidence-provenance-audit.md`).
- Hash bucket deterministik MD5 mod 100; konsisten lintas proses. Namun nilai hash inferensi (mis. `A05:2021`) tidak harus identik dengan nilai numerik 1–626 pada CSV training yang dihasilkan pipeline preprocessing lain. Karena pohon hanya memakai `owasp_category`, perbedaan skema encoding ini adalah risiko utama: model belajar pemetaan bucket tertentu dan menerapkannya ke bucket hasil hash berbeda.
- Tidak ada missing-value crash: setiap fitur punya default. Namun default (mis. `caido_response_size_mean=1000.0`, `std=100.0`, `status=[200]` di normalizer/LLM) adalah placeholder, bukan pengukuran.

## 4. Rekomputasi probabilitas v7

Rekomputasi dengan model tersimpan untuk 44 temuan:

| OWASP | Jumlah | `p_rf` (kelas 1) | `model.predict` |
|---|---:|---:|---|
| A02 | 2 | 0.1145 | 0 |
| A03 | 3 | 0.0102 | 0 |
| A04 | 2 | 0.4366 | 0 |
| A05 | 34 | 0.6409 | 1 |
| A06 | 1 | 0.3121 | 0 |
| A07 | 1 | 0.0 | 0 |
| A08 | 1 | 0.7849 | 1 |
| **Total** | **44** | — | **35 kelas 1, 9 kelas 0** |

- Semua `p_rf` tersimpan cocok dengan hasil rekomputasi (0 selisih).
- `s_tool`: 40 temuan = 0.2 (satu tool), 4 temuan = 0.0 (tidak ada token tool, umumnya temuan heuristic-core source `None`).
- `v_dom`: 43 temuan = 0.5, 1 temuan = 0.0 (`COR-84FC60`, XSS potensial dengan `dom_validation` skor 0).
- Composite: `cs = 0.50*p_rf + 0.30*s_tool + 0.20*v_dom`. Ceiling dengan `p_rf=1`:
  - `s_tool=0.2, v_dom=0.5`: `0.50 + 0.06 + 0.10 = 0.66`
  - `s_tool=0.0, v_dom=0.5`: `0.50 + 0 + 0.10 = 0.60`
  - `s_tool=0.2, v_dom=0.0`: `0.50 + 0.06 + 0 = 0.56`
  Semua < ambang 0.70. Karena itu `predicted_class` legacy = `"False Positive"` untuk 44/44, meskipun `model.predict` memberikan 35 kelas 1.

Contoh: `COR-486FB8` (A05, `p_rf=0.6409`, `s_tool=0.2`, `v_dom=0.5`) → `cs = 0.5*0.6409 + 0.3*0.2 + 0.2*0.5 = 0.32045 + 0.06 + 0.10 = 0.48045` → `confidence_score` 0.4805 (48.0%). `COR-E3FF05` (A08, `p_rf=0.7849`) → `cs=0.39245+0.06+0.10=0.55245` → 55.2% `MEDIUM`, tetapi tetap `<0.70` sehingga `predicted_class` `"False Positive"`.

## 5. Evaluasi model pada DS5 (bukan performa live v7)

Dari refit yang terdokumentasi di `docs/evidence_v7_2026-12-26/_repro_ds5_result.json` (train/test DS5, 100 estimator, parameter sama):

| Metrik | Nilai |
|---|---:|
| Accuracy | 0.5865898 |
| Precision | 0.0721634 |
| Recall | 0.5238849 |
| F1 | 0.1268533 |
| FPR | 0.4095972 |
| TN / FP / FN / TP | 36.788 / 25.522 / 1.804 / 1.985 |

- Prediksi refit identik dengan model tersimpan (`pred_equal_to_saved=true`, 0 disagreement), importance sama (`max_abs_diff=0.0`).
- Angka ini adalah evaluasi dataset DS5, **bukan** evaluasi terhadap 44 temuan live v7. Tidak ada ground truth manual v7; klaim precision/recall/F1 live tidak boleh dibuat.

## 6. Kesimpulan dan tindakan

1. Label "44 False Positive" adalah artefak ambang composite legacy, bukan keluaran model dan bukan temuan faktual.
2. Model secara teknis hanya belajar dari `owasp_category`; 13 fitur lain tidak informatif pada artefak ini. Skema encoding OWASP inference (hash bucket) berisiko tidak selaras dengan skema training (nilai 1–626).
3. RF harus tetap advisory-only (`advisory_only=true`, `used_for_validation=false`, `ground_truth_for_http=false`). Prediksi historis tidak diubah manual; rekonsiliasi menampilkan `analysis_rf_legacy_predicted_class`, `analysis_rf_model_predict_class`, `analysis_rf_p_rf_recomputed`, dan alasan ceiling 66%.
4. Tidak ada dasar untuk menyatakan 44 temuan False Positive. Semua 44 tetap `INCONCLUSIVE` sampai ada bukti independen/manual.
