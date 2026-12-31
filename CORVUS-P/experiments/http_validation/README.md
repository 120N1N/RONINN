# Phase 10 — Eksperimen Validasi HTTP Berlabel Manusia (Terpisah dari v7)

Status: **NOT STARTED / BELUM ADA DATASET BERLABEL MANUSIA**.
Tidak ada metrik yang diklaim dari eksperimen ini sampai dataset dilabeli manusia dan diaudit.

Direktori ini sengaja dipisah dari:

- artefak live v7 (`findings.json`, `scan.json`, CSV worksheet manual v7, angka historis) yang **immutable**;
- dataset sumber DiverseVul / DS5 (domain kode C/C++) dan benchmark legacy `datasets/benchmark_v2`;
- paper, Audit, dan Validation Report.

## 1. Tujuan

Mengukur secara jujur performa **validasi temuan HTTP CORVUS** (engine berbasis bukti) terhadap **ground truth berlabel manusia**, dibandingkan baseline scanner, pada sampel temuan HTTP baru. Eksperimen ini tidak boleh memakai Random Forest sebagai predictor atau ground truth, dan tidak boleh memakai ulang angka v7.

## 2. Pertanyaan evaluasi

1. Dari temuan yang **diputuskan** CORVUS (CONFIRMED/REJECTED), berapa presisi, recall, F1, FPR, akurasi, spesifisitas?
2. Berapa **coverage** CORVUS (proporsi temuan yang berhasil diputuskan) dan berapa yang abstain (`LIKELY`/`INCONCLUSIVE`)?
3. Pada subset yang sama (temuan yang diputuskan CORVUS), bagaimana baseline scanner (semua alert dianggap positif) dibanding CORVUS?
4. Apakah CORVUS lebih baik dalam menolak false positive tanpa mengorbankan recall?

## 3. Desain pengumpulan data

- Sumber: scan baru pada target berizin atau lab lokal terkontrol. **Bukan** salinan 44 temuan live v7 dan **bukan** data sintetis yang diklaim sebagai data lapangan.
- Unit analisis: satu baris = satu temuan scanner kandidat (sebelum/sesudah dedup, `finding_id` unik).
- Kolom `corvus_validation_status` diisi dari output engine validasi berbasis bukti (`CONFIRMED|LIKELY|INCONCLUSIVE|REJECTED`) yang dijalankan pada temuan yang sama.
- Kolom `baseline_scanner_verdict` = `ALERT` untuk temuan yang dilaporkan scanner, `NO_ALERT` untuk kontrol negatif bila ada.
- Kolom prediksi RF **tidak boleh** ada di dataset eksperimen ini; harness menolak kolom `rf_prediction`, `rf_validation`, `rf_advisory` yang terisi.

## 4. Ground truth manusia

- `human_label`: `TRUE_POSITIVE`, `FALSE_POSITIVE`, `UNCERTAIN`, atau `EXCLUDED`.
- `human_label_evidence`: bukti terdokumentasi yang mendukung label (request/response teredaksi, alasan, tautan bukti).
- `reviewer_id`: identitas peninjau manusia. Nilai seperti `ai`, `llm`, `model`, `bot` ditolak.
- `label_provenance`: `HUMAN_MANUAL_REVIEW` (utama). Label AI-assisted **tidak boleh** dipakai untuk metrik utama; bila disimpan untuk analisis sekunder harus diberi penanda AI-assisted dan dievaluasi terpisah.
- `reviewed_at`: tanggal review format ISO-8601.
- `dataset_origin`: `HUMAN_LABELED_HTTP_DATASET` (data lapangan/lab) atau `SYNTHETIC_TEST_FIXTURE` (hanya untuk unit test; tidak boleh dilaporkan sebagai hasil lapangan).

## 5. Aturan keputusan yang sudah ditetapkan (pre-registered)

CORVUS:

| Status validasi | Keputusan biner |
|---|---|
| `CONFIRMED` | POSITIVE |
| `REJECTED` | NEGATIVE |
| `LIKELY` | ABSTAIN (manual review) |
| `INCONCLUSIVE` | ABSTAIN (manual review) |

Baseline scanner: `ALERT` → POSITIVE, `NO_ALERT` → NEGATIVE.

- Metrik CORVUS dihitung pada subset `decided` (CONFIRMED/REJECTED) dan dilaporkan bersama `coverage = decided / eligible` serta jumlah abstain.
- `UNCERTAIN`/`EXCLUDED` tidak masuk perhitungan metrik dan dilaporkan jumlahnya.
- Perbandingan adil: baseline dihitung ulang pada subset yang sama dengan subset `decided` CORVUS (paired subset).

## 6. Metrik

`TP, TN, FP, FN`; `precision = TP/(TP+FP)`; `recall = TP/(TP+FN)`; `F1 = 2TP/(2TP+FP+FN)`; `FPR = FP/(FP+TN)`; `accuracy = (TP+TN)/N`; `specificity = TN/(TN+FP)`. Bila penyebut nol, nilai dilaporkan `null` (tidak dikarang).

## 7. Split dan kebersihan evaluasi

- Engine validasi berbasis bukti bersifat deterministik dan tidak dilatih pada dataset ini; tidak ada train/test split untuk engine.
- Bila ambang atau aturan diubah berdasarkan data, perubahan harus memakai `dev` split terpisah dan `test` split tidak boleh dilihat sebelum aturan dibekukan.
- Bila kelak ada model yang dilatih (di luar lingkup; RF tetap bukan validator HTTP), split wajib per target/scan untuk mencegah kebocoran.
- Dataset eksperimen dan hash-nya dicatat di laporan; v7 dan DiverseVul tidak diubah.

## 8. Menjalankan harness

```powershell
python scripts/evaluate_http_validation_experiment.py \
  --dataset experiments/http_validation/human_labeled_http_findings.csv \
  --out experiments/http_validation/results/current.json
```

- Salin `TEMPLATE_human_labeled_http_findings.csv` menjadi `human_labeled_http_findings.csv` lalu isi oleh peninjau manusia.
- Bila file tidak ada, kosong, atau label belum lengkap, harness mengembalikan `status: NOT_AVAILABLE` dan **tidak** mengarang metrik.

## 9. Keterbatasan

- Hasil hanya berlaku untuk sampel, target, dan konfigurasi scanner yang dievaluasi.
- Data lab/simulasi adalah bukti terkontrol, bukan hasil lapangan; klaim harus menyebut asal data.
- Abstain bukan false positive; perbandingan tanpa melihat coverage dapat menyesatkan.
- Engine saat ini dibatasi bukti mentah yang tersedia dari collector; temuan tanpa bukti mentah akan abstain (`INCONCLUSIVE`).
- Angka historis v7 (44 temuan, semuanya `INCONCLUSIVE`; RF DS5 accuracy 58,66% / F1 12,69% pada DiverseVul) tetap apa adanya dan bukan hasil eksperimen ini.

## 10. Status saat ini

- Dataset berlabel manusia: **belum tersedia**.
- hasil eksperimen: **belum ada**.
- Harness dan unit test dengan fixture sintetis terkontrol sudah tersedia; fixture tersebut **bukan** data lapangan.
