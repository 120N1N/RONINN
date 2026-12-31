# Status Eksperimen HTTP Berlabel Manusia (Phase 10)

Tanggal: 30 Desember 2026.

## Status

**BELUM ADA DATASET BERLABEL MANUSIA — eksperimen belum dijalankan.**

Perintah default:

```powershell
python scripts/evaluate_http_validation_experiment.py
```

Keluaran saat ini:

```json
{
  "status": "NOT_AVAILABLE",
  "reason": "human_labeled_dataset_file_not_found",
  "dataset_path": "D:\\folsrc\\RONINN\\CORVUS-P\\experiments\\http_validation\\human_labeled_http_findings.csv",
  "metrics": null
}
```

Tidak ada metrik precision/recall/F1/FPR/akurasi yang dihasilkan atau diklaim.

## Yang sudah tersedia

- `backend/core/http_validation_experiment.py`:
  - skema kolom wajib dan validasi ground truth manusia (menolak label AI, reviewer `ai/llm/model/bot`, kolom prediksi RF, ID duplikat, field kosong, nilai enum tidak valid);
  - `compute_binary_metrics()` untuk CM dan metrik (nilai `None` bila penyebut nol);
  - `evaluate_rows()` dengan aturan pre-registered: CORVUS `CONFIRMED`→positif, `REJECTED`→negatif, `LIKELY`/`INCONCLUSIVE`→abstain; baseline scanner `ALERT`→positif; melaporkan coverage, jumlah abstain, baseline overall, dan baseline pada subset decided CORVUS (paired);
  - `dataset_readiness()`/`run_experiment()` mengembalikan `NOT_AVAILABLE` untuk file tidak ada, dataset kosong, kolom kurang, atau validasi gagal.
- `scripts/evaluate_http_validation_experiment.py` (CLI offline; exit code 2 jika belum siap).
- `experiments/http_validation/README.md` (protokol lengkap: pengumpulan data, ground truth manusia, aturan keputusan, metrik, split, keterbatasan).
- `experiments/http_validation/TEMPLATE_human_labeled_http_findings.csv` (header saja, tanpa baris).
- `tests/test_phase10_http_experiment.py` (6 test dengan fixture sintetis terkontrol; **bukan** data lapangan).

## Yang belum tersedia / wajib dilakukan manusia

1. Dataset HTTP berlabel manusia (`experiments/http_validation/human_labeled_http_findings.csv`) dari scan baru pada target berizin/lab, bukan salinan v7.
2. Pengisian `human_label`, `human_label_evidence`, `reviewer_id`, `reviewed_at`, `label_provenance`, `baseline_scanner_verdict`, `corvus_validation_status` oleh peninjau manusia.
3. Audit independen atas label dan hash dataset sebelum hasil dilaporkan.
4. Bila hasil akan masuk paper/tesis, revisi naskah dilakukan setelah eksperimen selesai dan diaudit; angka historis v7/DiverseVul tetap terpisah.

## Keterbatasan yang harus disebut dalam pelaporan

- Data lab/simulasi bukan hasil lapangan.
- Hasil hanya berlaku pada sampel, target, dan konfigurasi scanner yang dievaluasi.
- Abstain bukan false positive; laporkan coverage bersama metrik.
- RF bukan predictor dan bukan ground truth.
- Tidak ada klaim akurasi HTTP dari angka DS5 atau 44 temuan v7.
