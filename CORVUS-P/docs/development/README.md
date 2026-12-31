# Dokumentasi Pengembangan CORVUS — Phase 1–10 (30 Desember 2026)

Direktori ini mencatat implementasi incremental pasca-audit v7. **Tidak ada artefak historis v7 yang diubah** (dataset, model `rf_ds5_est100.pkl`, `findings.json`, `scan.json`, lembar manual worksheet, angka historis). Paper, Audit, dan Validation Report **belum direvisi** pada tahap ini; status keseluruhan tetap **NOT READY FOR SUBMISSION** dan Q12 similarity/Turnitin tetap **NOT AVAILABLE**.

## Daftar dokumen

| Dokumen | Isi |
|---|---|
| `phase-1-10-changelog-2026-12-30.md` | Ringkasan perubahan per phase, file yang diubah/ditambah, status verifikasi |
| `architecture-2026-12-30.md` | Arsitektur pipeline pasca-Phase 1–7: urutan phase, modul baru, pemisahan tanggung jawab |
| `data-schema-2026-12-30.md` | Field temuan: validasi 4 level, status operasional, AI-BRAIN v2, RF advisory, provenance, reconciliation |
| `api-summary-contract-2026-12-30.md` | Kontrak ringkasan API (`ai_summary` v2, legacy preservation, counter yang dikoreksi) |
| `rf-advisory-integration-2026-12-30.md` | Integrasi RF sebagai `ADVISORY_ONLY`; pemisahan output dan batas ilmiahnya |
| `evidence-redaction-and-reconciliation-2026-12-30.md` | Redaksi bukti, provenance Caido, dedup semantik, rekonsiliasi raw → normalized |
| `phase-10-http-experiment-status-2026-12-30.md` | Status eksperimen HTTP berlabel manusia (belum ada dataset; harness siap) |
| `known-limitations-2026-12-30.md` | Keterbatasan teknis dan ilmiah yang tersisa |

## Status verifikasi

- Suite backend: **120 passed, 1 warning** (`_corvus_pytest_2026-12-30_phase1_10.log`).
- Build frontend: **sukses** (Vite 5.4.21, 1507 modul).
- Harness eksperimen Phase 10 tanpa dataset: `status: NOT_AVAILABLE` (tidak mengarang metrik).
- Artefak final paper/Audit/VR dan lembar manual v7: tidak diubah.
