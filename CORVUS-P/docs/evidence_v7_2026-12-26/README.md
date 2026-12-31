# Arsip Reproduksi & Provenance v7 (26 Desember 2026)

Direktori ini mengarsipkan skrip dan hasil reproduksi yang **tersedia** untuk
evaluasi model dan provenance benchmark CORVUS. Dokumen ini melengkapi
`docs/benchmark_provenance.md` dan tidak mengubah klaim apa pun.

> **Batas penting.** Arsip ini hanya memuat bukti yang benar-benar ada. Skrip
> batch asli DS-05 (30.000 rekaman / split 24.000–6.000 / akurasi 92,80%),
> generator asli `docs/100_sampel_verifikasi_manual_bab4.csv`, dan validasi
> eksternal model pada temuan HTTP **tidak ditemukan/tidak tersedia** dan
> tidak diklaim. Semua angka di bawah adalah reproduksi dari artefak yang ada,
> bukan data lapangan dan bukan ground truth manual.

## 1. Isi arsip

| Berkas | Ukuran (B) | SHA-256 |
|---|---:|---|
| `_repro_split.py` | 3.858 | `5FAB9F289A7E997D352BFD3D936ADFB1F0ADCEDC4D752A2A9E03C5472106AE69` |
| `_repro_split_result.json` | 463 | `D519AC09F1C2A447B46F5828EEF518CEE16D0CDBB56A73FD69458A18D22DFCF3` |
| `_repro_ds5.py` | 2.742 | `27F8AB2C15108ACBB3B3BE089F8DB86DA0145B80AAD68642D2FE0827D9DD9878` |
| `_repro_ds5_result.json` | 890 | `F6DF792B8F3F104606BE73281C06F83034C01F0972724F5C3671B67346DFB640` |

Skrip disalin **verbatim** dari `D:\jurnal\conference\output\work_files\`
(disalin 26 Desember 2026). Skrip masih memuat path absolut lingkungan asli
(`D:\folsrc\RONINN\CORVUS-P`, `D:\jurnal\conference\output\work_files`) dan
menulis hasil ke `work_files`; menjalankannya memerlukan berkas masukan di
bawah dan akan menimpa `_repro_*_result.json` serta membuat
`_repro_ds5_refit.pkl` di work_files. Waktu baca/fit di JSON dapat berbeda
sedikit antar-run; angka deterministik (split, prediksi, metrik) yang menjadi
acuan.

## 2. Artefak masukan (di repositori, tidak diubah)

| Artefak | Ukuran (B) | SHA-256 |
|---|---:|---|
| `datasets/diversevul_20230702.json` | 736.915.162 | `7937C26003C4C24A396747432487E8ABDD1C4622B5547AE93855BEE15266BD57` |
| `datasets/preprocessed/323383750fb840628f27d7f0eb49e88e_train.csv` | 11.584.996 | `005FC74158D6CFECE9278B72D9B43F6101942B24D79A56D3F36B930F3DA3FC55` |
| `datasets/preprocessed/323383750fb840628f27d7f0eb49e88e_test.csv` | 2.896.643 | `36E521DAF272F264C61D506E17BE2EDA4A27D218F2369F8F5F7C741F19B2FE2C` |
| `models/rf_ds5_est100.pkl` | 6.441.161 | `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1` |
| `docs/100_sampel_verifikasi_manual_bab4.csv` | 12.678 | `871EC9CE231B37D0CA9C3AA8B7CE46517587AD5BE076A6F383D8CEBEC3EA93C9` |
| `scripts/generate_bab4_dataset.py` | 5.019 | `9DAFCC16793583F1BDB16DA271BFABBB945B5AF5D6CEB44B5E3BFCE60935669D` |
| `datasets/benchmark_v2/benchmark_100_seed42.csv` | 13.383 | `B3241DA1C4384B1D96C2D7D4E1A46F63512C88CE5DEC9D1B3C322FF498D2DF58` |
| `datasets/benchmark_v2/benchmark_100_seed42.manifest.json` | 1.849 | `B604CADAF5170E55AF01CBD93C92041AE10649D511BBE579899F91A82A9C5A56` |

## 3. Hasil reproduksi (26 Desember 2026)

### 3.1 Split dan praproses 14 fitur (`_repro_split.py`)

- Baris mentah: 330.492; positif: 18.945; kategori CWE unik: 626; waktu baca
  tercatat 6,69 detik (bervariasi antar-run).
- Split berstrata 80:20 `random_state=42` menghasilkan train 264.393 × 15 dan
  test 66.099 × 15.
- `train_equal`, `test_equal`, `train_labels_equal`, `test_labels_equal`,
  `train_cat_equal`, `test_cat_equal` semuanya `true` terhadap CSV tersimpan.

### 3.2 Refit dan evaluasi DS-05 (`_repro_ds5.py`)

- Konfigurasi: `RandomForestClassifier(n_estimators=100, max_depth=15,
  class_weight='balanced', random_state=42)`; `criterion='gini'`;
  `sklearn_version='1.8.0'`; fit 27,5 detik.
- Metrik pada 66.099 baris uji: accuracy 0,58658981225132; precision
  0,07216344930381358; recall 0,523884930060702; F1 0,12685327198364008;
  FPR 0,4095971754132563; CM TN 36.788, FP 25.522, FN 1.804, TP 1.985.
- Prediksi refit identik dengan model tersimpan untuk seluruh 66.099 baris
  (`pred_equal_to_saved=true`, `pred_disagreements=0`); feature importance
  identik (`max_abs_diff=0.0`).
- Berkas `.pkl` refit berbeda byte dari artefak karena perbedaan versi/library
  (`refit_sha256_16=4D023762363B6F28`, `saved_sha256_16=A9C8DC0138E929C8`;
  `saved_sklearn_version_attr=null`).

## 4. Yang tidak tersedia / tidak diklaim

1. **DS-05 30.000 rekaman, split 24.000/6.000, akurasi 92,80%.** Tidak ada
   berkas atau skrip batch asli yang ditemukan; angka itu tetap ditarik.
   `scripts/preprocess_and_train_all.py` hanya mengonfigurasi empat dataset
   (DS-01–DS-04) dan tidak mencakup DS-05.
2. **Generator asli `docs/100_sampel_verifikasi_manual_bab4.csv`.** Provenance
   CSV tidak diketahui. `scripts/generate_bab4_dataset.py` (SHA-256
   `9DAFCC16…`) menghasilkan skema 10 kolom, distribusi tool/severity berbeda,
   1/100 skor sama pada 3 desimal, dan tidak memuat nilai 0,744 yang muncul 5×
   di CSV legacy; skrip ini tidak mereproduksi artefak legacy.
3. **Benchmark v2** (`benchmark_100_seed42.csv`) adalah simulasi sintetis
   yang reproducible (seed 42, threshold 0,70), bukan data lapangan dan bukan
   pengganti artefak legacy.
4. **Validitas eksternal.** Model dilatih pada DiverseVul (kode sumber statis
   C/C++), bukan temuan HTTP/DAST. Tidak ada evaluasi berlabel independen pada
   output DAST atau data lapangan; angka 58,66% tidak boleh diklaim sebagai
   pengurangan false positive pada temuan HTTP.
5. **Ground truth manual live v7.** 44 temuan E2E live v7 belum dilabeli
   manual; lihat lembar kerja kosong
   `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` dan panduan
   `docs/PANDUAN_VERIFIKASI_MANUAL_LIVE_V7.md`.

## 5. Kaitan dengan status

Q9 berstatus **VERIFIED untuk integrasi teknis** (65 test lulus dan E2E live
v7 pada `https://suarapipa.com`), bukan validasi lapangan/ground truth. Status
keseluruhan tetap **NOT READY FOR SUBMISSION**; Q11 VERIFIED dari situs resmi
(Full Paper 15 Januari 2027; PDF eXpress ID 73781X), Q12 NOT AVAILABLE, Q14
PARTIALLY VERIFIED (penulis memutuskan lanjut berdasarkan merit riset;
kebijakan prior publication belum eksplisit). Naskah TA telah diselaraskan ke v7 pada
26 Desember 2026 (105 halaman PDF); kedua paper conference juga telah
diselaraskan ke v7 pada 29–30 Desember 2026 dan dibangun ulang dari template
IEEE A4 resmi untuk ICSINTEXA 2027 (masing-masing 6 halaman; 65 test, E2E live
v7 44 temuan, arsip, lembar manual kosong, pengungkapan tunnel). Riwayat bahwa
paper v5 sempat memuat klaim 48 test/lab lokal dicatat eksplisit di dokumen
audit dan repositori; venue ICSINTEXA 2027 terverifikasi dari situs resmi
(`https://icsintexa.uniba-bpn.ac.id/`): Full Paper 15 Januari 2027, Acceptance
15 Februari 2027, Registration 1 Maret 2027, Camera-ready 10 Maret 2027,
Conference 14–15 April 2027, ID PDF eXpress 73781X. Q14: TA belum dipublikasikan
(pernyataan penulis); kebijakan prior publication untuk TA/paper lanjutan belum
dinyatakan eksplisit, dan penulis memutuskan melanjutkan berdasarkan merit riset
dengan menerima risiko.

## Pemetaan OWASP Top 10 2021 (AI-assisted, 30 Desember 2026)

Dokumen `docs/validasi_owasp_top10_v7_2026-12-30.md` (34.097 B; SHA-256 `23F21192FFC07A187F3F1B9E3156FB037CD64A8D33B5D395C066D9AF00860BC0`) dan `output/work_files/_owasp_mapping_v7_2026-12-30.csv` (44 baris; SHA-256 `81D2F2BF742FD5F91430E79F47CD9E88AB9831DBEA3480DF6A89B80BDEA0FDBB`) disusun oleh subagent sebagai **AI-assisted desk review**, bukan ground truth manual dan tanpa request jaringan. Distribusi usulan: A01 1, A02 2, A03 3, A04 1, A05 29, A06 1, A07 1, A08 1, A09 0, A10 0, Unknown 5; keyakinan Medium 8, Low 31, Unknown 5, High 0. Lembar kerja manual 44 temuan tidak diubah dan tetap kosong.
