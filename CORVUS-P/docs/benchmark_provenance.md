# Benchmark Provenance (BAB IV)

Tanggal audit: 26 Desember 2026.

## 1. Artefak legacy: `docs/100_sampel_verifikasi_manual_bab4.csv`

| Properti | Nilai |
|---|---|
| Ukuran | 12.678 byte |
| Dimensi | 100 baris x 9 kolom |
| SHA-256 | `871EC9CE231B37D0CA9C3AA8B7CE46517587AD5BE076A6F383D8CEBEC3EA93C9` |
| Kolom | `id, scanner_tool, vulnerability_name, owasp_category, severity, rf_confidence_score, ai_prediction, ground_truth, evaluation_matrix` |
| Distribusi ground truth | 38 `Valid (True)`, 62 `False Alarm (Benign)` |
| Distribusi prediksi | 39 `Lolos (Valid)`, 61 `Dibuang (Noise)` |
| Confusion matrix | TP 35, FN 3, TN 58, FP 4 |
| Tool | FFuf 33, Nuclei 23, Loxs 21, Dalfox 19, SQLMap 4 |
| Severity | LOW 41, INFO 23, HIGH 22, MEDIUM 9, CRITICAL 5 |
| Score | 3 desimal; nilai `0.744` muncul 5 kali |

**Status provenance: TIDAK DIKETAHUI (unknown).**

- Tidak ada skrip/transformasi di repositori yang mereproduksi artefak ini.
- `scripts/generate_bab4_dataset.py` (dan salinan skrip yang diberikan pengguna)
  menghasilkan skema 10 kolom berbahasa Indonesia, skor 2 desimal, serta
  distribusi tool/severity yang berbeda; output-nya bukan artefak ini.
- Artefak ini **tidak diubah** dan tetap disimpan apa adanya sebagai bukti audit.
  Klaim provenance pada laporan/TA tetap berstatus belum terverifikasi sampai
  bukti pembentukan asli ditemukan.

## 2. Benchmark v2: sintetis dan reproducible

Skrip: `scripts/generate_benchmark_v2.py`

- Seed default: `42`; threshold operasional: `0.70`.
- Komposisi default: 38 temuan valid + 62 benign (TP 35, FN 3, TN 58, FP 4).
- Skor 3 desimal, skema 9 kolom yang sama dengan artefak legacy.
- Output default:
  - `datasets/benchmark_v2/benchmark_100_seed42.csv`
  - `datasets/benchmark_v2/benchmark_100_seed42.manifest.json`
- Manifest mencatat seed, parameter, SHA-256 CSV, SHA-256 skrip, ringkasan
  metrik, versi Python, dan fingerprint artefak legacy.

Contoh:

```bash
python scripts/generate_benchmark_v2.py --seed 42
```

**Batasan:** benchmark v2 adalah **simulasi sintetis**, bukan hasil scan
lapangan dan bukan pengganti artefak legacy. Karena itu ia tidak mengubah
status provenance artefak legacy maupun angka Bab IV yang sudah ada; ia hanya
menyediakan benchmark baru yang dapat direproduksi dan diaudit untuk eksperimen
pipeline berikutnya.
