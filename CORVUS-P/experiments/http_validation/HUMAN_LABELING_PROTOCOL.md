# Prosedur Pelabelan Manusia, Tinjauan Independen, dan Pengumpulan Bukti

Status: **PROTOCOL READY — DATASET BELUM ADA (NOT_AVAILABLE)**
Berlaku untuk Phase 10 (`backend/core/http_validation_experiment.py`, `scripts/evaluate_http_validation_experiment.py`). Dokumen ini tidak membuat atau mengisi label; semua label harus diisi manusia.

## 1. Tujuan dan batas

Protokol ini menetapkan cara membangun dataset HTTP berlabel manusia yang independen dari 44 temuan live v7 dan dari dataset sumber DiverseVul. Metrik eksperimen tetap `NOT_AVAILABLE` sampai dataset lengkap, diaudit, dan bebas dari kolom prediksi RF/AI.

Larangan:
- Tidak menyalin atau melabeli ulang 44 temuan v7 sebagai dataset eksperimen.
- Tidak memakai luaran LLM/AI sebagai `human_label` atau `reviewer_id`.
- Tidak memakai RF (`rf_prediction`, `rf_validation`, `rf_advisory`) sebagai fitur, label, atau dasar keputusan.
- Tidak mengisi label tanpa bukti yang dapat diperiksa.
- Tidak mengekspos token, cookie, kredensial, atau data pribadi di bukti.

## 2. Pemilihan sampel

1. Tentukan target berizin (surat izin tertulis) atau lab lokal terkontrol; catat `scan_id`, tanggal, mode, dan daftar scanner.
2. Kumpulkan temuan kandidat sebelum dan sesudah deduplikasi; satu baris = satu `finding_id` unik.
3. Simpan bukti mentah (request/response, screenshot, log) di direktori bukti terpisah dengan hash SHA-256.
4. Tetapkan aturan inklusi/eksklusi sebelum pelabelan (misalnya duplikat, temuan di luar cakupan, error scanner).
5. bekukan daftar sampel (`dataset_manifest.json`: `finding_id`, `scan_id`, `source_tool`, `finding_type`, `endpoint`, hash bukti) sebelum pelabelan dimulai.

## 3. Pengumpulan bukti

Untuk setiap temuan, kumpulkan minimal:
- request dan response HTTP mentah yang relevan (header + body), atau rekaman proxy/CLI;
- status HTTP, panjang respons, redirect, dan bila relevan baseline soft-404;
- untuk XSS: konteks refleksi dan hasil eksekusi DOM (browser) bila ada;
- untuk SQLi/XXE/IDOR/rate limit: payload, respons pembanding, dan bukti dampak/penolakan;
- untuk exposed file/directory: path, status, isi berkas (teredaksi), dan bukti bukan soft-404;
- untuk header/cookie/clickjacking: header `Set-Cookie` dan respons lengkap;
- screenshot atau log tools bila tersedia.

Redaksi wajib memakai `backend/utils/redaction.py` atau aturan setara: samarkan nilai `Authorization`, `Cookie`, `Set-Cookie` (nama dan flag dipertahankan), API key, token, JWT, dan data pribadi. Bukti yang tidak dapat diredaksi dengan aman tidak boleh dimasukkan ke dataset; catat sebagai `EXCLUDED`.

## 4. Pelabelan buta (blinded)

Pelabel adalah manusia yang tidak melihat verdict CORVUS, RF advisory, atau label pelabel lain.
Untuk setiap baris, pelabel mengisi:
- `human_label`: `TRUE_POSITIVE`, `FALSE_POSITIVE`, `UNCERTAIN`, atau `EXCLUDED`;
- `human_label_evidence`: ringkasan bukti yang dapat diverifikasi (path bukti + alasan singkat);
- `reviewer_id`: identitas manusia (bukan `ai`, `llm`, `model`, `bot`);
- `reviewed_at`: tanggal ISO-8601;
- `label_provenance`: `HUMAN_MANUAL_REVIEW`;
- `dataset_origin`: `HUMAN_LABELED_HTTP_DATASET` (data lapangan/lab) atau `SYNTHETIC_TEST_FIXTURE` (hanya unit test).

Definisi label:
- `TRUE_POSITIVE`: klaim terbukti dapat dieksploitasi/direproduksi dan relevan dengan dampak keamanan;
- `FALSE_POSITIVE`: bukti menunjukkan klaim tidak benar (misalnya soft-404, header sudah ada, payload ter-escape, akses ditolak);
- `UNCERTAIN`: bukti tidak cukup untuk memutuskan;
- `EXCLUDED`: di luar cakupan, duplikat, error scanner, atau bukti tidak aman dipublikasikan.

`corvus_validation_status` diisi terpisah dari output engine (`CONFIRMED|LIKELY|INCONCLUSIVE|REJECTED`) dan tidak boleh dilihat pelabel sebelum label dikunci.
`baseline_scanner_verdict` diisi `ALERT` untuk temuan yang dilaporkan scanner (`NO_ALERT` hanya untuk kontrol negatif bila ada).

## 5. Tinjauan independen dan adjudikasi

1. Minimal dua peninjau manusia melabeli setiap baris secara independen (blinded satu sama lain).
2. Hitung kesepakatan (misalnya persentase persetujuan dan Cohen's kappa) dan laporkan apa adanya; jangan mengarang nilai.
3. Baris yang berbeda diadjudikasi oleh peninjau ketiga atau diskusi terdokumentasi; keputusan akhir dicatat di `human_label_evidence`.
4. Baris yang tetap tidak sepakat ditandai `UNCERTAIN` dan tidak dihitung dalam metrik utama.
5. Audit sampel: peninjau senior memeriksa minimal 10% baris atau seluruh baris `CONFIRMED`/`REJECTED` (mana yang lebih besar).
6. Kunci dataset (`dataset_manifest.json`, hash CSV) sebelum menjalankan harness; perubahan setelah kunci memerlukan versi baru.

## 6. Menjalankan evaluasi

```powershell
python scripts/evaluate_http_validation_experiment.py \
  --dataset experiments/http_validation/human_labeled_http_findings.csv \
  --out experiments/http_validation/results/current.json
```

Harness menolak kolom RF/AI, baris tanpa label manusia, dan provenance non-manusia. Bila dataset belum ada/kosong, hasil wajib `NOT_AVAILABLE` dengan `metrics: null`. Jangan menulis metrik manual di luar output harness.

## 7. Daftar tugas penulis (AUTHOR ACTION REQUIRED)

- [ ] Siapkan target berizin atau lab terkontrol dan scan baru (bukan v7).
- [ ] Kumpulkan serta redaksi bukti mentah; simpan hash.
- [ ] Bekukan daftar sampel.
- [ ] Tunjuk dua peninjau manusia independen; isi label blinded.
- [ ] Adjudikasi perbedaan; hitung kesepakatan.
- [ ] Kunci dataset dan jalankan harness; simpan `results/current.json`.
- [ ] Laporkan coverage, abstain, dan metrik paired baseline apa adanya.
