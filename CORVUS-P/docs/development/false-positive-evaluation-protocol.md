# False Positive Evaluation Protocol

**Status kesiapan:** `FALSE_POSITIVE_EVALUATION_READY = NO`

## 1. Tujuan

Mengevaluasi kemampuan sistem (validator deterministik, Random Forest advisory, scanner) menandai false positive **terhadap ground truth yang sah**, bukan terhadap klaim scanner atau heuristik.

## 2. Prasyarat (semua wajib)

| Prasyarat | Status saat ini |
|---|---|
| Raw HTTP evidence per finding (`EVIDENCE_COLLECTION_COMPLETE`) | NO — 0/44 |
| Completeness dinilai per kategori | YES — 44/44 dinilai |
| Dua reviewer manusia independen (`HUMAN_GROUND_TRUTH_COMPLETE`) | NO — 0 finding dengan 2 reviewer |
| Dataset HTTP berlabel (`HTTP_DATASET_READY`) | NO |
| Adjudikasi untuk disagreement | NO |

Tanpa prasyarat ini, evaluasi apa pun hanya bersifat *advisory* dan tidak boleh diklaim sebagai evaluasi false positive yang sah.

## 3. Definisi label evaluasi

Ground truth label ∈ {`CONFIRMED`, `REJECTED`, `LIKELY`, `INCONCLUSIVE`}.

- `CONFIRMED` → positif nyata.
- `REJECTED` → false positive (klaim kerentanan tidak benar).
- `LIKELY` dan `INCONCLUSIVE` dipisahkan dari metrik biner; jangan dipaksa menjadi positif/negatif.
- Evaluasi utama memakai pasangan reviewer tetap (dua reviewer independen) dengan adjudikasi untuk disagreement.

## 4. Protokol evaluasi (saat prasyarat terpenuhi)

1. Bekukan dataset: hanya finding dengan `ground_truth_ready = true` (agreement atau adjudicated).
2. Laporkan `n`, distribusi label, dan jumlah `INCONCLUSIVE` yang dieksklusi.
3. Bandingkan prediksi terhadap ground truth:
   - validator deterministik (`finding_validation.py`): `CONFIRMED/LIKELY` dianggap prediksi positif, `REJECTED` prediksi negatif, `INCONCLUSIVE` dieksklusi atau dilaporkan terpisah.
   - RF `ADVISORY_ONLY`: **tidak boleh** dijadikan ground truth atau prediktor utama; hanya pembanding sekunder dengan catatan domain (DiverseVul C/C++ source, bukan HTTP).
   - scanner output: hanya untuk mengukur false positive rate scanner, bukan validasi.
4. Metrik: confusion matrix, precision/recall/F1 untuk kelas positif, specificy false-positive rate, dengan interval kepercayaan; laporkan juga abstain rate.
5. Jangan memilih threshold berdasarkan dataset evaluasi yang sama (hindari leakage); gunakan split/validasi terpisah.
6. Laporkan semua exclusion dan keterbatasan.

## 5. Larangan

- Memakai label Phase 5 single-reviewer sebagai ground truth final.
- Menghitung akurasi terhadap 44 findings `INCONCLUSIVE` sebagai "100% akurat".
- Mengubah verdict resmi (TP 6, FP 0, IC 8, OOS 2, BLOCKED 1) menjadi metrik evaluasi baru.
- Memakai RF untuk melabeli data lalu mengevaluasi RF terhadap label buatannya sendiri.
- Mengklaim `FALSE_POSITIVE_EVALUATION_READY = YES` selama gerbang lain masih NO.

## 6. Status saat ini

Evaluasi false positive **belum dapat dijalankan secara sah**. Yang dapat dilaporkan hanya:
- completeness 44/44 `NOT_CAPTURED_BY_SOURCE`;
- 44/44 ground truth `INCONCLUSIVE`;
- 17 label single-reviewer sebagai konteks non-final;
- semua metrik lain menunggu raw evidence dan reviewer kedua.
