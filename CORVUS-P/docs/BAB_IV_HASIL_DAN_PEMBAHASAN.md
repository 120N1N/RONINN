# BAB IV
# HASIL DAN PEMBAHASAN

> **Status dokumen (revisi finalisasi 30 Desember 2026).** Dokumen ini adalah dokumen pendukung repositori, bukan naskah Tugas Akhir (TA) atau paper conference. Bukti terbaru: **120 unit/component/integration test lulus (1 warning)** setelah finalisasi Phase 1-12, dan **E2E live v7** (scan `f4c63427-0bd9-492e-a0d2-102a1aab4d5b`, 704,957 dtk, 44 temuan, 135 log, 11 kunci tool_outputs; seluruh 44 temuan `INCONCLUSIVE`). Kedua paper conference telah direvisi dan dibangun ulang pada 30 Desember 2026 (masing-masing tetap 6 halaman; 120 test, validasi berbasis bukti 4 status, RF `ADVISORY_ONLY`, ringkasan terkoreksi 0 validated/24 manual review/19 unvalidated/1 validation_error, pengungkapan batas). Naskah TA pada `D:\jurnal\conference\TA DARREL .docx` telah **diselaraskan ke finalisasi 30 Desember 2026** (49 paragraf diganti, 8 paragraf disisipkan, 10 sel tabel diperbarui, 5 tabel cuplikan kode diselaraskan, 2 paragraf page-break kosong dihapus; TOC/PDF di-refresh; 676 paragraf, 34 tabel, 16 gambar; 106 halaman PDF; hash di laporan konsistensi TA; backup pra-revisi tersimpan). Q9 berstatus **VERIFIED untuk integrasi teknis**, bukan ground truth manual/data lapangan tervalidasi. Q12 tetap **NOT AVAILABLE**. Keputusan keseluruhan tetap **NOT READY FOR SUBMISSION**.

## 4.0 Riwayat Revisi Dokumen

Dokumen ini menggantikan narasi v5 (26 Desember 2026) dan salinan pra-audit (20 November 2026). Salinan pra-audit tetap disimpan di `docs/_archive_pre_audit_2026-12-25/`; versi v5 tidak dihapus dari riwayat audit.

Klaim berikut **telah ditarik** dan tidak boleh dipakai sebagai hasil:

- DS-05 sebanyak 30.000 rekaman, split 24.000/6.000, 6.000 data uji independen, dan akurasi 92,80% (ditarik).
- Verifikasi manual 100 sampel empiris dan klaim 3 target/142 endpoint/384 alert.
- Tujuh fitur heuristik sebagai deskripsi model tersimpan dan `max_depth=None`.
- Tabel 4.16, distribusi konsensus 40 vs 38, dan korelasi konsensus multi-tool.
- Estimasi waktu sebagai hasil pengukuran (61,00%/58,66%) tanpa log.
- Llm sebagai "hanya penjelasan" dan klaim bahwa Phase 6.5 AI-BRAIN tidak aktif.
- Klaim bahwa model telah tervalidasi untuk domain temuan HTTP.

Riwayat ringkas:

| Versi | Tanggal | Isi utama | Status |
|---|---|---|---|
| Pra-audit | 20 Nov 2026 | Narasi lama dengan klaim DS-05, 7 fitur, verifikasi manual 100 sampel, konsensus, dan waktu terukur. | Diarsipkan di `docs/_archive_pre_audit_2026-12-25/`; klaim ditarik. |
| v5 | 26 Des 2026 | 48 test, bukti lab lokal Docker terisolasi, koreksi metrik DiverseVul, penarikan DS-05/92,80%. | Digantikan oleh v7; tetap menjadi riwayat. |
| v7 | 26 Des 2026 | 65 test, E2E live v7, perbaikan v6/v7, arsip bukti dan lembar verifikasi manual; finalisasi 30 Des 2026: 120 test, Phase 2-12. | Riwayat; dokumen ini diperbarui 30 Des 2026. |
| v7 + migrasi ICSINTEXA | 29–30 Des 2026 | Paper English/Indonesia diselaraskan ke v7 dan dibangun ulang dari template IEEE A4 resmi untuk ICSINTEXA 2027 (masing-masing 6 halaman; 30 referensi; 3 tabel; 3 gambar); venue diperbarui dari ISRITI ke ICSINTEXA 2027. | Dokumen aktif ini (diperbarui 30 Des 2026). |

---

## 4.1 Gambaran Umum Hasil Penelitian

Penelitian ini merancang dan mengimplementasikan orkestrasi multi-tools Dynamic Application Security Testing (DAST) pada platform CORVUS, dengan dukungan engine validasi temuan berbasis bukti empat status (`CONFIRMED`/`LIKELY`/`INCONCLUSIVE`/`REJECTED`), klasifikasi Random Forest berstatus `ADVISORY_ONLY`, Confidence Score diagnostik, validasi DOM Playwright, Redis/Celery, serta AI-BRAIN terstruktur (validasi tambahan berbasis skema JSON dengan retry korektif maksimum 2 dan kode galat aman; keluarannya bukan ground truth). Bukti yang tersedia dibedakan secara eksplisit menjadi:

1. **Bukti implementasi dan pengujian otomatis:** 120 unit/component/integration test lulus (0 failed, 1 warning) dan bukti E2E lab lokal Docker terisolasi.
2. **Bukti E2E live berizin:** scan v7 pada `https://suarapipa.com` yang membuktikan integrasi teknis lima scanner, Redis/Celery, Playwright, dan LLM.
3. **Bukti evaluasi model:** reproduksi split dan prediksi model `rf_ds5_est100.pkl` pada dataset DiverseVul.
4. **Bukti yang belum tersedia:** ground truth manual independen untuk 44 temuan live v7, laporan Turnitin (Q12), dan pernyataan eksplisit kebijakan prior publication venue (Q14). Surat izin tertulis dipegang penulis (tidak ditunjukkan ke asisten; akan dilampirkan pada lampiran TA), sehingga tidak diverifikasi oleh asisten.

Hasil utama tidak boleh ditafsirkan sebagai bukti bahwa CORVUS menurunkan false positive pada temuan HTTP lapangan atau bahwa 44 temuan live sudah terkonfirmasi sebagai kerentanan nyata.

---

## 4.2 Hasil Implementasi dan Deployment Sistem

### 4.2.1 Arsitektur layanan

Platform CORVUS terdiri atas backend FastAPI, frontend React 18 (tidak diubah pada v5–v7), PostgreSQL, Redis, Celery worker, serta scanner Nuclei, Dalfox, FFuf, SQLMap, dan adapter kompatibel-Loxs (`scripts/loxs_cli.py`, dipasang sebagai `/usr/local/bin/loxs`; **bukan binary upstream Loxs**). Katana digunakan untuk penemuan endpoint, dan Playwright Chromium untuk validasi DOM. AI-BRAIN Phase 6.5 berjalan sebagai validator terstruktur tambahan: JSON wajib memuat verdict, is_valid, dan confidence_score; validasi skema; retry korektif maksimum 2 percobaan; kode galat aman; refusal diarahkan ke Manual Review tanpa error. Keluaran AI-BRAIN bukan ground truth dan tidak menetapkan status validasi bukti; pemetaan OWASP yang dihasilkannya bersifat AI-assisted, bukan validasi independen.

Perbaikan kode v6/v7 yang relevan (semuanya di repositori, belum di-commit):

- `backend/db/models.py`: `MutableDict.as_mutable(JSON)` agar pembaruan `tool_outputs` tersimpan.
- `backend/core/orchestrator.py`: Dalfox dibatasi same-origin dengan payload terbatas dan batas waktu; SQLMap dibatasi 3 endpoint same-origin; Phase 5.9 menambahkan probe DOM Playwright ke `tool_outputs["DOM Validation (Playwright)"]`.
- `backend/core/scan_probes.py` dan `backend/core/dom_validator.py`: probe DOM dengan canary `<b>crvdom-…</b>` dan penanganan validasi DOM.
- `backend/queue/celery_app.py`: `include=["backend.queue.tasks"]` agar task Celery terdaftar; `requirements.txt` mematok `kombu==5.3.6`.
- Worker Celery dijalankan melalui `sh -c` agar `/go/bin` tetap ada di PATH.

### 4.2.2 Pengujian otomatis

Total **120 unit/component/integration test lulus, 0 failed, 1 warning** (log `_corvus_pytest_2026-12-30_final.log`; peringatan `StarletteDeprecationWarning` dari `starlette.testclient`):

| Berkas/kelompok uji | Jumlah lulus |
|---|---:|
| `test_ai_verdict.py` | 8 |
| `test_auth.py` | 3 |
| `test_benchmark_generator.py` | 5 |
| `test_celery_task_registration.py` | 1 |
| `test_confidence_engine.py` | 6 |
| `test_dom_validator.py` | 6 |
| `test_finding_validation.py` | 17 |
| `test_integrations.py` | 9 |
| `test_lab_allowlist.py` | 4 |
| `test_loxs_adapter.py` | 3 |
| `test_phase10_http_experiment.py` | 6 |
| `test_phase2_phase3_ai_rf.py` | 14 |
| `test_phase4_phase7_reconciliation.py` | 12 |
| `test_project_tooling.py` | 8 |
| `test_scan_outputs_persistence.py` | 1 |
| `test_scan_pipeline_integration.py` | 1 |
| `test_scan_probes.py` | 7 |
| `test_security.py` | 4 |
| `test_v7_forensic_fixes.py` | 5 |
| **Total** | **120** |

Dari 6 test `dom_validator`, 4 di antaranya memakai Chromium nyata via Playwright terhadap server HTTP lokal tanpa mock. Integration test pipeline quick-scan memakai FastAPI/SQLite nyata dan target loopback dengan LLM dinonaktifkan. Angka 48 test (v3), 55 test (v5), dan 65 test (v7 pra-final) hanya riwayat; angka final adalah 120 test.

### 4.2.3 Bukti E2E lab lokal (bukan data lapangan)

- Quick pra-perbaikan: 5,479 detik, 9 temuan.
- Core pra-perbaikan: 54,558 detik, 13 temuan; Dalfox timeout membatalkan FFuf/SQLMap/Loxs.
- Core pasca-perbaikan `orchestrator.py`: 68,602 detik, 22 temuan; Dalfox timeout dicatat tanpa membatalkan tool lain, FFuf 6 jalur, adapter kompatibel-Loxs 3 temuan/24 request, SQLMap orkestrator pada `/redirect` tanpa injeksi, Nuclei tanpa template.
- SQLMap CLI langsung mengonfirmasi injeksi boolean-blind SQLite pada `/item?id=1` (51 request).
- Uji v3: Nuclei memuat 7.147 template dan selesai 122,84 detik tanpa match; Dalfox 2 POC pada `/search?q=hello`; SQLMap mengonfirmasi 1 temuan pada `/item?id=1`.

Seluruh bukti di atas adalah **lab lokal Docker terisolasi**, bukan data lapangan dan bukan ground truth manual.

### 4.2.4 Bukti E2E live v7 pada `https://suarapipa.com`

Scan final:

| Field | Nilai |
|---|---|
| Scan ID | `f4c63427-0bd9-492e-a0d2-102a1aab4d5b` |
| Target | `https://suarapipa.com` |
| Mode | `core` |
| Transport | `CELERY` |
| Status | `COMPLETED` |
| Waktu | 2026-12-26T12:04:10Z–12:15:55Z |
| Durasi | 704,957 detik |
| Temuan | 44 |
| Log | 135 |
| Layanan | hanya `corvus_api`, `corvus_db`, `corvus_redis` (tanpa lab, tunnel, web, flower) |

Bukti operasional: auth gate lulus atas `docs/authorizations/USER_ATTESTATION_2026-12-26.md` (attestation lama saat run; izin tertulis dipegang penulis, tidak ditunjukkan ke asisten, akan dilampirkan di lampiran TA; scan non-destruktif), `USE_LOCAL_TASK_RUNNER=false`, `REDIS_URL=redis://redis:6379/0`, Redis `PONG`, Celery 5.3.6, task `run_orchestrator_task` diterima 12:04:10.297 dan sukses 12:15:55.399 (705,101 detik) tanpa ERROR/Traceback, `driver_rc=0`, `collector_rc=0`, `ps` final kosong, pemeriksaan tunnel kosong, dan container dihapus di akhir. Image final `corvus-p-api:latest` SHA-256 `9b301b4c2ea5f328ececc08a59780a451ce047bbf83ba448bee80b69a2c9fc4d`.

`tool_outputs` tersimpan 11 kunci:

| Komponen | Hasil |
|---|---|
| Katana | 523 endpoint |
| Nuclei | 0 kerentanan |
| Dalfox | 0 XSS dari 2 endpoint (payload terbatas, same-origin) |
| FFuf | 33 jalur |
| SQLMap | 0 SQLi dari 3 endpoint (`tri`, `berita_det&id=12`, `berita_det&id=10`) |
| Adapter kompatibel-Loxs | 1 temuan parameter |
| Heuristic | 10 modul |
| Static JS | 0 kredensial, 0 rute API |
| VulnCore | 8 modul |
| DOM Validation (Playwright) | 2/2 probe; Chromium `159.0.8154.6`; `state=none`, skor 0,0, error `None` |
| `ai_brain_summary` (terkoreksi) | 0 tervalidasi; 0 TP; 0 FP; 24 manual review; 19 belum tervalidasi; 1 `validation_error` (`COR-20ECFC`); avg confidence 0,3962. Ringkasan legacy: 44 total; 24 validated; 0 TP; 0 FP; 24 Manual Review; 20 unvalidated (tidak dipakai lagi). |

Distribusi 44 temuan: **Informational 27, Low 9, Medium 7, High 1**. Satu temuan High adalah `Sql Injection` dari adapter kompatibel-Loxs pada `https://suarapipa.com` (parameter `email`, payload `'`); temuan ini **belum diverifikasi manual** dan tidak boleh disebut kerentanan terkonfirmasi tanpa verifikasi independen.

Catatan LLM: uji API 9router berhasil (HTTP 200, 612 ms, `custom:9router`). Pada scan v7, 24 temuan memiliki `ai_brain_validation`; satu percobaan validasi gagal parse JSON (endpoint `.well-known/acme-challenge`, `COR-20ECFC`) dan berstatus `validation_error` (`ai_brain_validation_error=True`), 19 temuan lain belum tervalidasi, dan 24 temuan berstatus manual review. **Seluruh 44 temuan berstatus validasi engine bukti `INCONCLUSIVE`**; pemetaan OWASP bersifat AI-assisted, bukan validasi independen. Hasil LLM bukan bukti akurasi dan bukan ground truth.

Bukti tersimpan di `_corvus_evidence_live_suarapipa_v7_2026-12-26/scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b` (24 berkas; `scan.json` 230.814 B SHA-256 `5403ffb2…`, `findings.json` 203.083 B SHA-256 `a11afd35…`), log runner/worker, JSON API, dan diverifikasi `_verify_v7_live_2026-12-26.py` dengan hasil **VERDICT ALL_PASS**. Run v6 (`9e93db7f-c6f7-4250-896e-1ec839700fed`, 620,935 detik, 45 temuan, local runner, `tool_outputs` belum tersimpan) dan percobaan v7 gagal (`1ff4906d-deee-45b6-8fc9-3fb12a0f7b48`, 312,378 detik, 11 temuan, masalah PATH dan registrasi task) hanya riwayat pendukung, bukan dasar penutupan Q9.

Pemetaan OWASP Top 10 2021 (AI-assisted, 30 Desember 2026): subagent melakukan desk review lokal atas 44 temuan (bukan ground truth manual, tanpa request jaringan). Usulan kategori: A01 1, A02 2, A03 3, A04 1, A05 29, A06 1, A07 1, A08 1, A09 0, A10 0, Unknown 5; keyakinan Medium 8, Low 31, Unknown 5, High 0; tidak ada label TP/FP/manual. Artefak: `docs/validasi_owasp_top10_v7_2026-12-30.md` (SHA-256 `23F21192FFC07A18`) dan `output/work_files/_owasp_mapping_v7_2026-12-30.csv` (SHA-256 `81D2F2BF742FD5F9`). Temuan High `COR-C6200D` tetap belum terverifikasi; lembar kerja manual tidak diubah.

### 4.2.5 Kejadian operasional yang didisklosikan

Pada 26 Desember 2026, perintah `docker compose` tanpa argumen layanan sempat menyalakan `corvus_web`, `corvus_tunnel`, dan `corvus_flower` saat pengumpulan bukti lab. `corvus_tunnel` aktif sekitar 07:11:01–07:11:27Z (≈26 detik), lalu aktif kembali sekitar 07:12:35–07:13:39Z (≈1 menit) karena kebijakan restart sampai container dihapus. Total paparan ≈1,5 menit. Seluruh pengujian lab memakai target internal `http://lab:8888`/`http://127.0.0.1:8888`, log API tidak mencatat permintaan tak dikenal, dan tidak ada bukti akses lab melalui tunnel. Kejadian ini tetap dicatat sebagai pelanggaran prosedur operasional.

---

## 4.3 Evaluasi Model Random Forest

### 4.3.1 Artefak dan reproduksi

Artefak `models/rf_ds5_est100.pkl` (SHA-256 `A9C8DC0138E929C83CCFD21CA7161C861D0380FC23240A76C67B39C210E236D1`, 6.441.161 B) tertaut di `CORVUSTEST/corvus_red.db` ke `dataset_id 5` "DiverseVul Dataset" (330.492 baris, 14 fitur), dengan 100 pohon, Gini, `class_weight=balanced`, `max_depth=15`, `random_state=42`, dan 14 fitur artefak.

Reproduksi 26 Desember 2026 dari berkas mentah `datasets/diversevul_20230702.json` (736.915.162 B, SHA-256 `7937C26003C4C24A396747432487E8ABDD1C4622B5547AE93855BEE15266BD57`) menggunakan logika praproses 14 fitur dan split berstrata 80:20 `random_state=42` menghasilkan 264.393 baris latih dan 66.099 baris uji yang identik dengan berkas artefak. Refit model pada split tersebut menghasilkan **0 perbedaan prediksi** untuk seluruh 66.099 baris dan feature importance identik. Serialisasi pkl refit berbeda byte karena perbedaan versi library.

| Metrik | Nilai |
|---|---:|
| Accuracy | 58,66% (58,6589%) |
| Precision (kelas positif) | 7,22% (7,2163%) |
| Recall (kelas positif) | 52,39% (52,3885%) |
| F1 (kelas positif) | 12,69% (12,6853%) |
| FPR | 40,96% (40,9597%) |
| Confusion matrix | TN 36.788; FP 25.522; FN 1.804; TP 1.985 (N 66.099) |

Hash data turunan: train `005FC74158D6CFECE9278B72D9B43F6101942B24D79A56D3F36B930F3DA3FC55` (11.584.996 B), test `36E521DAF272F264C61D506E17BE2EDA4A27D218F2369F8F5F7C741F19B2FE2C` (2.896.643 B).

Skrip reproduksi dan hasilnya diarsipkan di `docs/evidence_v7_2026-12-26/`. **Batas penting:** DS-05 30.000 rekaman dan akurasi 92,80% tetap ditarik karena berkas dan skrip batch aslinya tidak ditemukan; `preprocess_and_train_all.py` hanya mencakup DS-01–DS-04. Domain DiverseVul adalah kode sumber statis C/C++, bukan temuan HTTP, sehingga metrik 58,66% tidak dapat diklaim sebagai validasi pengurangan false positive pada output DAST.

### 4.3.2 Benchmark 100 temuan historis (ilustratif), ambang, dan waktu

CSV `docs/100_sampel_verifikasi_manual_bab4.csv` (12.678 B, SHA-256 `871EC9CE231B37D0CA9C3AA8B7CE46517587AD5BE076A6F383D8CEBEC3EA93C9`) berisi 100 baris dan 9 kolom, dengan 38 label valid dan 62 false positive. Provenance CSV **tidak diketahui**; `scripts/generate_bab4_dataset.py` (5.019 B, SHA-256 `9DAFCC16793583F1BDB16DA271BFABBB945B5AF5D6CEB44B5E3BFCE60935669D`) menghasilkan skema 10 kolom, komposisi alat berbeda, 1/100 skor sama pada 3 desimal, dan tidak memuat nilai 0,744 yang muncul 5× di CSV. Atribusi generator/seed 42 tetap ditarik.

CSV 100 temuan adalah benchmark sintetis historis berprovenance tidak diketahui dan **hanya dianalisis secara ilustratif**; angka di bawah bukan kinerja mesin validasi berbasis bukti final maupun RF advisori. Pada ambang operasional tau=0,70, CSV menghasilkan 39 lolos (TP 35, FP 4, FN 3, TN 58), FP ratio 10,26% (dari 62,00%), presisi 89,74%, recall 92,11%, F1 90,91%, akurasi 93,00%, dan FPR operasional 6,45%. tau=0,70 adalah pilihan desain pada CSV yang sama, bukan ambang tervalidasi independen; tau=0,50 memberi F1 lebih tinggi (91,6%) pada CSV yang sama.

Tabel konsensus multi-tool dan distribusi 40 vs 38 ditarik karena CSV tidak memuat jumlah alat pengonfirmasi. Estimasi waktu 341,0 detik, 1,45 menit/alert, 0,8 detik, dan 2,4 detik tetap dicatat sebagai **asumsi tanpa log pengukuran**, bukan hasil pengukuran.

---

## 4.4 Pembahasan dan Status Bukti

### 4.4.1 Yang sudah terverifikasi

- **Implementasi dan integrasi teknis:** 120 test lulus (1 warning) setelah finalisasi Phase 1-12; perbaikan persistensi `tool_outputs`, probe DOM Playwright, batas Dalfox/SQLMap, registrasi task Celery, dan `kombu==5.3.6` terverifikasi oleh test dan kode.
- **E2E live v7:** lima scanner, Redis/Celery, Playwright 2/2 probe, LLM 9router, dan `tool_outputs` 11 kunci berjalan pada target berizin dengan hanya layanan `corvus_api`/`corvus_db`/`corvus_redis`.
- **Reproduksi model:** split 264.393/66.099 dan 66.099 prediksi identik dengan artefak; hash data mentah, data turunan, model, CSV, dan generator tercatat.
- **Repo docs dan arsip:** `BAB_IV`/`BAB_V` ini, `docs/evidence_v7_2026-12-26/`, dan lembar verifikasi manual live v7 tersedia; salinan pra-audit tetap diarsipkan.

### 4.4.2 Yang belum tersedia atau masih terbuka

1. **Ground truth manual:** 44 temuan live v7 belum dilabeli manual. Lembar `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` sengaja dibiarkan kosong pada kolom label; tidak ada TP/FP yang diklaim. Ringkasan terkoreksi: 0 tervalidasi, 0 TP, 0 FP, 24 manual review, 19 belum tervalidasi, 1 `validation_error` (`COR-20ECFC`), dan seluruh 44 temuan `INCONCLUSIVE`. Temuan High `Sql Injection` dari adapter kompatibel-Loxs belum terverifikasi.
2. **Q11:** situs resmi ICSINTEXA 2027 (`https://icsintexa.uniba-bpn.ac.id/`) sudah terverifikasi pada 28 Desember 2026: ICSINTEXA 2027 (inaugural), 14–15 April 2027, Balikpapan, East Kalimantan, hybrid, diselenggarakan Universitas Balikpapan dan disponsori IEEE Indonesia Section; paper wajib berbahasa Inggris, memakai template IEEE A4 resmi, submisi via EDAS `https://edas.info/N35125`, similarity score ≤30%, maksimal 6 halaman, diteruskan ke IEEE Xplore sesuai scope/quality, presentasi oral wajib. Jadwal situs: Full Paper 15 Januari 2027, Acceptance 15 Februari 2027, Registration 1 Maret 2027, Camera-ready 10 Maret 2027, Conference 14–15 April 2027. Acuan mengikuti situs resmi: ID PDF eXpress 73781X dan tenggat Full Paper 15 Januari 2027; status submisi mengikuti ketentuan situs resmi.
3. **Q12:** laporan Turnitin/iThenticate belum ada; batas similarity ICSINTEXA ≤30% belum dapat diverifikasi.
4. **Q14:** TA belum dipublikasikan dan belum diunggah ke repositori kampus (pernyataan penulis; tidak ada DOI/preprint); situs resmi ICSINTEXA mensyaratkan paper original, unpublished tetapi belum menjelaskan apakah TA yang belum lulus atau paper lanjutan TA dianggap prior publication. Penulis memutuskan melanjutkan berdasarkan merit riset dan menerima risiko; kebijakan resmi tetap belum eksplisit sehingga Q14 tetap PARTIALLY VERIFIED.
5. **Izin tertulis:** penulis menyatakan surat izin tertulis sudah dipegang dan akan dilampirkan pada lampiran TA; surat tidak ditunjukkan ke asisten sehingga tidak dapat diverifikasi atau diarsipkan oleh asisten. Paper tidak menyebut nama/domain target.
6. **Validitas eksternal dan provenance benchmark:** validitas eksternal adalah sejauh mana metrik model (DiverseVul, kode sumber statis C/C++) dapat digeneralisasi ke temuan HTTP CORVUS; provenance benchmark adalah asal-usul dan keterlacakan CSV 100 temuan (generator yang ada tidak mereproduksi CSV). Ambang 0,70 belum tervalidasi independen; waktu masih asumsi.
7. **Naskah TA/paper:** kedua paper conference telah direvisi dan dibangun ulang pada 30 Desember 2026 dari template IEEE A4 resmi untuk ICSINTEXA 2027 (masing-masing 6 halaman; 120 test, validasi berbasis bukti 4 status, RF `ADVISORY_ONLY`, AI-BRAIN terstruktur dengan retry terbatas dan galat aman, 44/44 `INCONCLUSIVE`, ringkasan 0 validated/24 manual/19 unvalidated/1 validation_error, pengungkapan batas; 30 referensi; 3 tabel; 3 gambar). Paper English adalah kandidat submisi; paper Indonesia adalah terjemahan rujukan dengan substansi identik. **Naskah TA `TA DARREL .docx` telah disinkronkan ke finalisasi 30 Desember 2026** (49 paragraf diganti, 8 sisipan, 10 sel tabel, 5 tabel cuplikan kode diselaraskan, 2 paragraf page-break kosong dihapus; TOC/PDF di-refresh; 676 paragraf, 34 tabel, 16 gambar; 106 halaman) dan diverifikasi konsistensinya; backup pra-revisi diarsipkan di `output/work_files/pre_final_ta_backup_2026-12-30/`.

### 4.4.3 Kesimpulan bab

Bukti v7 cukup untuk menaikkan Q9 menjadi **VERIFIED untuk integrasi teknis** dan menutup keberatan "tidak ada E2E live", tetapi tidak cukup untuk mengklaim akurasi, validasi lapangan, atau ground truth manual. Keputusan keseluruhan tetap **NOT READY FOR SUBMISSION — AUTHOR ACTION REQUIRED** dengan rekap **11 VERIFIED (Q2–Q11 dan Q15; Q9 terverifikasi untuk integrasi teknis, Q15 untuk desain final), 3 PARTIALLY VERIFIED (Q1, Q13, Q14), 1 NOT AVAILABLE (Q12)**.

## 4.7 Ringkasan Finalisasi 30 Desember 2026 (Phase 1-12)

Finalisasi menambahkan: (1) AI-BRAIN terstruktur dengan skema JSON ketat, retry korektif maksimum 2 percobaan, kode galat aman, dan refusal tanpa error; (2) RF sebagai payload `ADVISORY_ONLY` yang tidak pernah menetapkan verdict atau ground truth HTTP; (3) redaksi rahasia pada bukti setelah validasi; (4) metadata adapter dan modul rekonsiliasi scanner; (5) frontend netral untuk RF advisory dan panel Evidence & Provenance; (6) harness eksperimen HTTP Phase 10 yang menolak kolom RF/AI dan mengembalikan `NOT_AVAILABLE` tanpa dataset berlabel manusia; (7) dokumentasi arsitektur, skema data, kontrak API summary, dan laporan kesiapan. Seluruh 120 test lulus (1 warning). Tidak ada metrik HTTP berlabel manusia yang diklaim.
