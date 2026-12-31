# Evidence Engine Regression Report

**Tanggal:** 2026-12-31  
**Repo:** `D:\folsrc\RONINN\CORVUS-P`

## 1. Ringkasan

| Pemeriksaan | Baseline | Setelah perubahan | Status |
|---|---:|---:|---|
Backend pytest | 120 passed | **129 passed** | PASS (+9 tes evidence engine) |
Frontend `npm run build` | 1507 modules | **1508 modules** | PASS (+1 modul `EvidenceViewer.jsx`) |
Document consistency scanner | PASS 67 / FAIL 0 / WARN 2 | **PASS 67 / FAIL 0 / WARN 2** | PASS (tidak berubah) |
Document QA | PASS 153 / FAIL 0 | **tidak dijalankan ulang** — harness QA dokumen tidak tersedia di repo; tidak ada dokumen skripsi/paper yang diubah | UNVERIFIED |
Enrichment 44 findings | belum ada | 44 baris, 44 `INCONCLUSIVE`, 0 raw HTTP | PASS |
Secret scanning | — | tidak ada token/secret di file baru; raw preview selalu redacted | PASS (review manual + tes) |

## 2. Perintah yang dijalankan

```powershell
cd D:\folsrc\RONINN\CORVUS-P
python -m pytest -q
python scripts\enrich_historical_44_evidence.py
cd frontend; npm run build
cd ..; python scripts\check_document_consistency_2026-12-30.py
```

## 3. Cakupan tes baru (`tests/test_evidence_engine.py`, 9 tes)

1. `test_store_is_content_addressed_immutable_and_separate_from_normalized` — SHA-256, idempotensi, penolakan expected hash salah, normalized terpisah, verifikasi store.
2. `test_extract_scanner_record_reads_exact_line_from_saved_tool_log` — ekstraksi baris persis dari `loxs.txt` beserta hash file sumber.
3. `test_passive_collection_preserves_raw_without_secrets_leaking_to_normalized` — 0 network request, raw byte-for-byte, digest cocok, preview redacted, raw tidak teredaksi.
4. `test_missing_http_evidence_is_explicit_not_fabricated` — `NOT_CAPTURED_BY_SOURCE` eksplisit, tanpa raw path/hash, completeness `NOT_CAPTURED_BY_SOURCE`.
5. `test_active_collection_refused_without_authorized_scope` — active tanpa scope dan host di luar scope → `PermissionError`.
6. `test_completeness_registry_is_per_category_not_global` — requirement berbeda per kategori; `security_headers` vs `directory_discovery` vs `sql_injection`.
7. `test_reviewer_workflow_independence_versioning_and_adjudication` — label invalid ditolak, single reviewer bukan ground truth, versi lama tersimpan (`superseded_by`), Reviewer B independen, reviewer ketiga ditolak, self-adjudication ditolak, adjudikasi pihak ketiga menghasilkan ground truth.
8. `test_api_auth_redaction_role_gate_and_collection` — auth, passive collection via API, active 403, analyst tidak boleh raw, reviewer boleh raw, isolasi scan, invalid label 400.
9. `test_historical_44_enrichment_is_conservative_and_keeps_cor_c6200d_inconclusive` — 44 baris, 44 `INCONCLUSIVE`, 0 raw HTTP request, 17 label single-reviewer context-only, `COR-C6200D` tetap `INCONCLUSIVE` + flag audit.

## 4. Perubahan konfigurasi test

- `tests/conftest.py`: menetapkan `CORVUS_EVIDENCE_DIR` ke direktori temporer agar objek evidence dari integration test tidak mengotori repo.
- `tests/test_evidence_engine.py`: `_ensure_tables()` memanggil `Base.metadata.create_all` untuk tes yang memakai `SessionLocal()` langsung.

## 5. Regresi yang dicek dan hasilnya

- Pipeline scan integrasi (`test_quick_scan_pipeline_end_to_end`) tetap lulus setelah hook evidence collection ditambahkan ke orchestrator (`network_requests=0`, error koleksi tidak menggagalkan scan).
- Semua 120 tes lama tetap lulus.
- Build frontend lulus; `EvidenceViewer` terpasang di `VulnDetailModal` dan `scanId` diteruskan dari `Dashboard`.
- Consistency scan dokumen tetap PASS 67/FAIL 0/WARN 2.

## 6. Keterbatasan verifikasi

- **Document QA PASS 153/FAIL 0 tidak dijalankan ulang** karena skrip/harness-nya tidak ada di repo; baseline dicatat, status UNVERIFIED pada run ini.
- Belum ada tes browser/E2E untuk Evidence Viewer; verifikasi UI terbatas pada build Vite yang sukses.
- Active collection tidak diuji terhadap target eksternal (dilarang tanpa izin tertulis); hanya perilaku penolakan yang diuji.
