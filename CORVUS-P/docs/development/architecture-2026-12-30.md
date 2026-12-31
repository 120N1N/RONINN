# Arsitektur Pipeline CORVUS (pasca-Phase 1–7, 30 Desember 2026)

Dokumen ini melengkapi `docs/finding-validation-methodology.md` dan menggambarkan alur yang berlaku setelah implementasi Phase 2, 3, 4, dan 7. Pipeline berjalan pada scan baru; arsip v7 tidak diproses ulang secara mutatif.

## 1. Urutan phase relevan

```
Phase 0    Validasi target & Anti-SSRF
Phase 0.5  AI-BRAIN pre-scan advisor (deep mode)
Phase 2    Discovery / crawl / passive Caido profiler
Phase 4    Asset analyst (JS secret & hidden routes)
Phase 5    Custom safe heuristic checks + VulnCore OWASP
Phase 6    RF advisory engine (ADVISORY_ONLY, bukan validasi)
Phase 6.4  Normalizer.deduplicate (hash semantik + provenance + duplicate group)
Phase 6.5  AI-BRAIN validation terstruktur (request_validation, retry <= 2)
Phase 6.5b Scanner reconciliation (raw -> normalized report)
Phase 6.55 Evidence-based validation (4 status) + korelasi temuan
Phase 6.6  Ringkasan AI-BRAIN (summary_schema_version=2) + eksekutif
```

Catatan: penomoran log orkestrator historis dapat menampilkan "Phase 6.5" untuk AI-BRAIN dan "Phase 6.55" untuk evidence engine; dokumen ini memakai penanda yang sama dengan kode/log.

## 2. Modul dan tanggung jawab

| Modul | Tanggung jawab | Tidak boleh |
|---|---|---|
| `backend/core/orchestrator.py` | Orkestrasi scan, memanggil phase, menyimpan `scan.findings`, `scan.ai_summary`, `tool_outputs` | Menetapkan status validasi dari RF atau skor komposit |
| `backend/core/ai_brain.py` | Prompt validasi, `parse_validation_response`, `validate_validation_schema`, `request_validation`, `safe_error_summary` | Mengarang bukti; memakai `remediation` sebagai bukti; mengembalikan konten mentah di error |
| `backend/core/ai_verdict.py` | Klasifikasi state validasi (`CONFIRMED/LIKELY/INCONCLUSIVE/REJECTED`, operasional terpisah), penghitungan verdict | Menghitung manual review sebagai validated |
| `backend/core/confidence.py` | Loader model RF, ekstraksi fitur, `build_rf_advisory`, `analyze_findings` | Menjadikan output RF dasar validasi/penolakan temuan HTTP |
| `backend/core/finding_validation.py` | Validasi berbasis bukti tanpa jaringan, 4 status, korelasi, `rf_advisory`, redaksi salinan hasil | Menambah bukti yang tidak ada; memutasi input |
| `backend/core/scanner_reconciliation.py` | Rekonsiliasi raw record → canonical finding + alasan eksklusi | Menghapus record tanpa jejak |
| `backend/utils/normalizer.py` | Hash duplikasi, provenance Caido, group duplikat, penggabungan bukti tanpa fabrikasi | Menganggap cross-scan match sebagai duplikat terkonfirmasi |
| `backend/utils/parser.py` | Parser scanner dengan metadata `adapter_version`, `parsing_status`, `raw_scanner_reference` | Mengisi status/severity melebihi bukti output scanner |
| `backend/utils/redaction.py` | Redaksi kredensial/token/cookie pada bukti | Menghapus struktur yang dibutuhkan validasi (nama header/flag) |
| `backend/core/http_validation_experiment.py` | Harness eksperimen HTTP berlabel manusia terpisah | Mencampur data v7/DiverseVul atau mengklaim fixture sintetis sebagai data lapangan |

## 3. Pemisahan tiga lapisan evaluasi

1. **Source-domain model evaluation** — DiverseVul/DS5 (RF) diuji pada domain kode sumber C/C++; metrik historis tetap di arsip. RF tidak dievaluasi sebagai validator HTTP.
2. **Integrasi teknis end-to-end** — scan pada lab lokal terkontrol (integration test) dan arsip live v7 sebagai bukti perilaku pipeline. Bukan bukti akurasi HTTP.
3. **Validasi HTTP berbasis bukti** — engine deterministik 4 status; hasil live v7 semuanya `INCONCLUSIVE` karena tidak ada bukti mentah. Eksperimen berlabel manusia (Phase 10) adalah lapisan evaluasi kuantitatif terpisah yang belum berjalan.

## 4. Aliran data satu temuan

```
raw scanner output
  -> parser (adapter_version, parsing_status, raw_scanner_reference)
  -> raw_findings
  -> normalizer (canonical hash, provenance Caido, duplicate group)
  -> finding + rf_validation (advisory)
  -> AI-BRAIN validation (opsional; status terstruktur)
  -> scanner reconciliation (provenance raw -> canonical)
  -> evidence validation (validation_status, missing_evidence, rf_advisory)
  -> correlation (correlation_group, related_finding_ids)
  -> summary (count_validation_states + count_verdicts)
```

## 5. Prinsip keamanan data

- Bukti mentah ditulis ke temuan hanya bila scanner benar-benar menyediakannya; jika tidak ada, `MISSING`/`UNKNOWN`.
- Redaksi dijalankan pada salinan hasil validasi; nilai rahasia tidak disimpan di temuan/ringkasan.
- `caido_*` heuristic/placeholder tetap diberi provenance non-telemetry dan tidak masuk prompt LLM sebagai bukti aktual.
- Seluruh pengujian berjalan offline atau terhadap server loopback lokal; tidak ada scan aktif ke target eksternal dalam pengembangan ini.
