# Evidence Engine Implementation Report

**Tanggal:** 2026-12-31  
**Repo:** `D:\folsrc\RONINN\CORVUS-P`  
**Lingkup:** Evidence-Based Ground Truth Establishment (evidence engine). Artefak historis di luar repo tidak diubah.

## 1. Latar belakang

Audit menemukan bahwa 44 findings historis hanya menyimpan metadata scanner (`ffuf.json`, `loxs.txt`, dsb.) dan log eksekusi; tidak ada raw HTTP request/response. Verdict resmi tetap **TP 6, FP 0, IC 8, OOS 2, BLOCKED 1**. Paket recovery 17 findings `suarapipa.com` terpisah (`FOUND 3 / PARTIAL 11`).

## 2. Yang dibangun

| Komponen | File | Fungsi |
|---|---|---|
Immutable store | `backend/core/evidence_storage.py` | SHA-256 content-addressed raw, atomic write, read-only, verifikasi tiap baca, normalized terpisah |
Collection engine | `backend/core/evidence_collection.py` | Ekstraksi per scanner, `PASSIVE_COLLECTION` default, `ACTIVE_COLLECTION` ditolak tanpa izin, provenance, `NOT_CAPTURED_BY_SOURCE` eksplisit |
Completeness | `backend/core/evidence_completeness.py` | Registry per kategori, skor, status; bukan validity |
Review workflow | `backend/core/evidence_review.py` | Reviewer A/B independen, versi, disagreement, adjudikasi, label 4 nilai |
Models & migrasi | `backend/db/models.py`, `backend/migrations/versions/e7f8a9b0c1d2_evidence_engine.py` | 9 tabel evidence + kolom `users.role` |
API | `backend/api/evidence.py`, `backend/app.py` | Endpoint evidence/completeness/review/adjudication, auth & role gate |
Orchestrator | `backend/core/orchestrator.py` | Passive collection otomatis pasca-scan, tercatat di `scan.tool_outputs` |
Enrichment | `scripts/enrich_historical_44_evidence.py` | Read-only 44 findings → JSON/CSV/MD |
Frontend | `frontend/src/components/EvidenceViewer.jsx`, `VulnDetailModal.jsx`, `Dashboard.jsx` | Evidence Viewer + reviewer form, redacted preview, completeness/review state |
Tests | `tests/test_evidence_engine.py`, `tests/conftest.py` | 9 tes baru |
Dokumentasi | `docs/development/*` (10 file) | Lihat §4 |

## 3. Perilaku kunci

- Raw disimpan byte-for-byte; normalized preview diredaksi (Authorization, Cookie, Set-Cookie, token, PII) dan tidak pernah menimpa raw.
- API default selalu redacted; `include_raw=true` dan `/raw` hanya untuk role `reviewer`/`admin`; analyst mendapat 403.
- Reviewer harus independen; satu reviewer → `SINGLE_REVIEW_PENDING_SECOND_REVIEW`; label `TRUE_POSITIVE/FALSE_POSITIVE` ditolak.
- RF tetap `ADVISORY_ONLY` dan tidak dipakai sebagai ground truth; validator deterministik tidak dipakai sebagai completeness/reviewer.
- `ACTIVE_COLLECTION` ditolak tanpa `authorized_scope`, dan engine offline tidak melakukan probing generik.

## 4. Daftar dokumen (10)

1. `raw-evidence-audit-report.md`
2. `evidence-collection-engine-design.md`
3. `evidence-schema-documentation.md`
4. `evidence-completeness-protocol.md`
5. `ground-truth-labeling-protocol.md`
6. `historical-44-findings-evidence-audit.md`
7. `ground-truth-dataset-readiness.md`
8. `false-positive-evaluation-protocol.md`
9. `evidence-engine-regression-report.md`
10. `evidence-engine-implementation-report.md` (dokumen ini)

Artefak pendukung: `historical_44_findings_evidence_enrichment.json`, `historical_44_findings_evidence_matrix.csv`.

## 5. Hasil enrichment 44 findings

| Metrik | Nilai |
|---|---:|
Total | 44 |
Ground truth `CONFIRMED` | 0 |
Ground truth `INCONCLUSIVE` | 44 |
Completeness `NOT_CAPTURED_BY_SOURCE` | 44 |
Completeness `COMPLETE`/`PARTIAL` | 0 |
Raw HTTP request captured | 0 |
Raw HTTP response headers captured | 0 |
Raw HTTP response body captured | 0 |
Label single-reviewer (konteks) | 17 |
Reviewer B / adjudikasi | 0 / 0 |

`COR-C6200D` (SQL injection, Loxs) tetap `INCONCLUSIVE`/`BLOCKED`: hanya ada baris ringkasan `[VULN] ...` tanpa raw HTTP; `sqlmap.txt` historis menyatakan parameter tidak injectable.

## 6. Status readiness (terpisah)

| Gerbang | Status |
|---|---|
`EVIDENCE_COLLECTION_COMPLETE` | **NO** |
`EVIDENCE_COMPLETENESS_ASSESSED` | **YES** |
`HUMAN_GROUND_TRUTH_COMPLETE` | **NO** |
`HTTP_DATASET_READY` | **NO** |
`FALSE_POSITIVE_EVALUATION_READY` | **NO** |

## 7. Verifikasi

| Pemeriksaan | Hasil |
|---|---|
Backend pytest | 129 passed (baseline 120) |
Frontend build | 1508 modules (baseline 1507) |
Document consistency | PASS 67 / FAIL 0 / WARN 2 (sama) |
Document QA | tidak dijalankan ulang (harness tidak tersedia); baseline PASS 153/FAIL 0 |
Enrichment | 44 baris tervalidasi |

## 8. Perubahan file

**Baru:**
- `backend/core/evidence_storage.py`
- `backend/core/evidence_completeness.py`
- `backend/core/evidence_collection.py`
- `backend/core/evidence_review.py`
- `backend/api/evidence.py`
- `backend/migrations/versions/e7f8a9b0c1d2_evidence_engine.py`
- `scripts/enrich_historical_44_evidence.py`
- `frontend/src/components/EvidenceViewer.jsx`
- `tests/test_evidence_engine.py`
- `docs/development/raw-evidence-audit-report.md`
- `docs/development/evidence-collection-engine-design.md`
- `docs/development/evidence-schema-documentation.md`
- `docs/development/evidence-completeness-protocol.md`
- `docs/development/ground-truth-labeling-protocol.md`
- `docs/development/historical-44-findings-evidence-audit.md`
- `docs/development/ground-truth-dataset-readiness.md`
- `docs/development/false-positive-evaluation-protocol.md`
- `docs/development/evidence-engine-regression-report.md`
- `docs/development/evidence-engine-implementation-report.md`
- `docs/development/historical_44_findings_evidence_enrichment.json`
- `docs/development/historical_44_findings_evidence_matrix.csv`

**Dimodifikasi:**
- `backend/db/models.py`
- `backend/db/schemas.py`
- `backend/app.py`
- `backend/core/orchestrator.py`
- `frontend/src/components/VulnDetailModal.jsx`
- `frontend/src/pages/Dashboard.jsx`
- `tests/conftest.py`
- `.gitignore` (tambah `evidence_store/`)

## 9. Remaining blockers

1. Tidak ada raw HTTP untuk 44 findings historis; perlu capture berizin (lab atau izin tertulis).
2. Tidak ada reviewer kedua independen dan adjudikasi; 27 findings belum berlabel.
3. `COR-C6200D` butuh bukti SQLi diferensial atau dinyatakan tidak terbukti.
4. Active collection belum diuji terhadap target eksternal (sengaja dilarang tanpa izin).
5. Document QA belum dijalankan ulang; tidak ada perubahan dokumen skripsi/paper pada pekerjaan ini.

## 10. Non-klaim

- Tidak mengubah verdict resmi, label Phase 5, `findings.json`, database/model historis, atau artefak recovery.
- Tidak mengklaim ground truth atau dataset HTTP siap.
- Tidak mengklaim RF atau validator sebagai ground truth.
- Tidak mengklaim tahap ground truth selesai hanya karena collection/completeness selesai.
