# Menghubungkan 9router ke CORVUS (Custom API)

Dokumen ini hanya berisi konfigurasi **non-rahasia**. Jangan menulis API key di
repo, dokumen, log, atau chat. Simpan key melalui UI Integrations/Custom API
(tersimpan terenkripsi di database lokal) atau variabel lingkungan lokal.

## Nilai yang dipakai pada uji 26 Desember 2026

- Nama: `9router`
- URL (dari dalam container Docker/WSL): `http://172.19.112.1:20128/v1/chat/completions`
- URL (dari host Windows, mis. uji cepat): `http://localhost:20128/v1/chat/completions`
- Model: `sinar/deepseek/deepseek-v4-1-flash`
- Auth header: `Authorization`, prefix `Bearer `
- Body template:

```json
{"model": "{{model}}", "messages": "{{messages}}", "stream": false}
```

- Response path: `choices.0.message.content`

`stream: false` penting: tanpa itu 9router dapat mengirim baris `data: [DONE]`
setelah JSON sehingga parser JSON CORVUS gagal.

## Catatan jaringan

`172.19.112.1` adalah gateway WSL pada mesin uji. Nilainya dapat berubah setelah
WSL/Windows restart. Cek dengan:

```bash
wsl -e bash -lc "hostname -I; ip route show default"
```

`localhost` di dalam container menunjuk container itu sendiri, bukan Windows;
karena itu gunakan gateway WSL (atau `host.docker.internal` bila Docker Desktop
memetakannya dengan benar). `ALLOW_PRIVATE_USER_API` harus `true` (default) agar
endpoint privat seperti ini diterima.

## Uji koneksi

Setelah konfigurasi disimpan, gunakan tombol **Test** di UI atau endpoint:

```
POST /api/api-keys/{id}/test
```

Respons yang diharapkan: `ok=true`, `model_used=custom:9router`, dan balasan
berisi teks (mis. `OK`).

## Bukti uji 26 Desember 2026

- Scan `40c51f3a-f12b-4a31-b51e-d8d2011df2d4`, mode `core`, 655,135 dtk, 24 temuan.
- Phase 6.5 memanggil LLM untuk 24/24 temuan; 0 fallback heuristik.
- Verdict LLM: 0 TP / 24 FP (semua confidence < 0,70; banyak `MANUAL_REVIEW_REQUIRED`).
- Artinya jalur hybrid LLM terbukti berjalan, tetapi kalibrasi ambang masih
  konservatif; hasil ini **bukan** klaim bahwa AI-BRAIN meningkatkan akurasi.
- Log: `output/work_files/_corvus_lab_core_llm_v4_2026-12-26.log`; bukti:
  `output/work_files/_corvus_evidence_lab_core_llm_v4_2026-12-26/`.

## Pembaruan 26 Desember 2026: perbaikan semantik verdict

Semantik verdict AI-BRAIN sebelumnya menghitung semua is_valid=false (termasuk MANUAL_REVIEW_REQUIRED) sebagai False Positive. Perbaikan 26 Desember 2026: backend/core/ai_verdict.py (dipakai orchestrator.py, routes.py, pdf_generator.py) memisahkan True Positive, False Positive, Manual Review, dan Unvalidated. Uji lab v5 dengan LLM aktif via Custom API 9router (scan 34c36d1b-069d-468d-82a6-56fd865c1f8d, mode core, 538.065 dtk/23 temuan): 23/23 temuan divalidasi LLM (0 fallback heuristik); ringkasan tersimpan 0 TP, 3 FP, 20 Manual Review, 0 Unvalidated; rata-rata confidence 45.2%. Reklasifikasi bukti v4 dengan aturan baru: 0 TP/2 FP/22 Manual Review. 55 unit/component/integration test lulus (48 test sebelumnya + 7 test baru tests/test_ai_verdict.py; log _corvus_pytest_2026-12-26_final_v5.log); py_compile OK. Tidak ada klaim peningkatan akurasi; Q15 tetap VERIFIED, Q9 tetap PARTIALLY VERIFIED; status total tidak berubah.

## Pembaruan 26 Desember 2026: uji live v7 pada https://suarapipa.com

- Target berizin lisan dari Bakrie Staff/Manager selama magang; attestation ada di `docs/authorizations/USER_ATTESTATION_2026-12-26.md`, surat tertulis masih diproses. Scan bersifat non-destruktif dengan hanya layanan `corvus_api`, `corvus_db`, dan `corvus_redis` (tanpa lab/tunnel/web/flower); container dihapus di akhir.
- Uji API 9router: `ok=true`, HTTP 200, 612 ms, `model_used=custom:9router`, balasan `OK` (`output/work_files/_corvus_live_suarapipa_v7_test_api.json`).
- Scan `f4c63427-0bd9-492e-a0d2-102a1aab4d5b`, mode `core`, transport CELERY, 2026-12-26T12:04:10Z–12:15:55Z, 704,957 dtk, 44 temuan, 135 log; task Celery `run_orchestrator_task` succeeded 705,101 dtk (`_corvus_live_suarapipa_v7_celery_worker.log`).
- LLM/AI-BRAIN: 26 percobaan `[AI-Analyst] Validating`, 25 baris `Verdict`; 24 temuan memiliki `ai_brain_validation`, `ai_brain_summary` mencatat total 44, validated 24, tp 0, fp 0, manual_review 24, unvalidated 20, avg_confidence 0,3962. Satu validasi gagal parse JSON (`.well-known/acme-challenge`, `Expecting ',' delimiter`) dan berstatus `Heuristic fallback` tanpa `ai_brain_validation`; 20 temuan belum tervalidasi. Ini bukan klaim peningkatan akurasi.
- Bukti: `output/work_files/_corvus_evidence_live_suarapipa_v7_2026-12-26/scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b/`; verifikasi `_verify_v7_live_2026-12-26.py` menghasilkan `VERDICT ALL_PASS`; 65 test lulus (log `_corvus_pytest_2026-12-26_final_v7b.log`).
