# Evidence Collection Engine Design

**Versi engine:** `evidence-collection-engine/1.0`  
**Modul:** `backend/core/evidence_collection.py`, `backend/core/evidence_storage.py`, `backend/core/evidence_completeness.py`, `backend/core/evidence_review.py`  
**Status:** diimplementasikan dan diuji (lihat `evidence-engine-regression-report.md`).

## 1. Prinsip desain

1. **Collection ≠ validation ≠ ground truth.**
   - Collection: mengumpulkan artefak mentah yang sudah ada.
   - Completeness: menilai kelengkapan item bukti per kategori.
   - Validation: `finding_validation.py` (deterministik, offline).
   - Ground truth: hanya lewat reviewer independen (`evidence_review.py`).
2. **Tidak ada fabrikasi.** Bila sumber tidak pernah menangkap request/response/header/body, record dibuat dengan status `NOT_CAPTURED_BY_SOURCE` dan `raw_path = null`.
3. **Raw immutable.** Raw disimpan sekali berdasarkan SHA-256, file read-only, diverifikasi ulang setiap kali dibaca.
4. **Normalized terpisah.** Preview redacted disimpan sebagai turunan di `evidence_store/normalized/` atau field JSON; sinkronisasi normalized tidak pernah menimpa raw.
5. **Passive by default.** `PASSIVE_COLLECTION` tidak melakukan request jaringan (`network_requests = 0`).
6. **Active hanya dengan izin.** `ACTIVE_COLLECTION` ditolak (`PermissionError`) tanpa `authorized_scope` tertulis; engine offline ini juga tidak punya adapter probing generik.
7. **Redaksi di presentation layer.** Raw utuh hanya untuk role `reviewer`/`admin`; respons API default selalu redacted.

## 2. Arsitektur

```
finding dict / scan
       │
       ▼
EvidenceCollectionEngine
  ├─ scanner_key(finding) ──► pilih adapter tool (ffuf/loxs/sqlmap/nuclei/dalfox/vulncore/heuristic)
  ├─ extract_scanner_record ─► file tools_output/<scan>/<tool>.txt|json → finding.raw → NOT_CAPTURED
  ├─ extract_tool_output_log ─► tools_output/<scan>/<tool>.txt utuh
  └─ extract_http_evidence ──► field HTTP yang benar-benar ada di finding; sisanya NOT_CAPTURED
       │
       ▼
EvidenceStore.put_raw(bytes)  ──► SHA-256, atomic create, read-only, integrity verify
       │
       ▼
EvidenceRecord + EvidenceMetadata + EvidenceRelationship + EvidenceAuditLog
       │
       ▼
EvidenceCompletenessResult (registry per kategori; bukan validity)
```

## 3. Kebijakan koleksi

| Policy | Network | Syarat | Perilaku |
|---|---:|---|---|
| `PASSIVE_COLLECTION` (default) | 0 | — | Ekstraksi dari finding & `tools_output` |
| `ACTIVE_COLLECTION` | ditolak | `authorized_scope` non-kosong & sesuai host | Ditolak oleh engine offline; capture active harus lewat runner lab/berizin eksplisit |

`authorized_scope` dicocokkan terhadap host endpoint (`host == scope` atau subdomain). Meski cocok, engine tetap menolak karena tidak ada probing adapter generik — ini mencegah scan liar tanpa izin.

## 4. Adapter ekstraksi

| Fungsi | Sumber | Hasil |
|---|---|---|
| `extract_scanner_record` | `ffuf.json` (`result_index`), log `.txt` (`line_index`), `finding.raw`, atau `NOT_CAPTURED_BY_SOURCE` | `scanner_finding_record` |
| `extract_tool_output_log` | `tools_output/<scan>/<tool>.txt` (utuh); fallback JSON | `tool_output_log` |
| `extract_http_evidence` | field `raw_request`, `raw_response_headers`, `raw_response_body`, `set_cookie`, `soft_404_baseline`, `differential_proof`, `reflection_context`, `paired_access_control_test`, `payload`, serta `raw.request`/`raw.response` untuk Nuclei | record per tipe; yang tidak ada → `NOT_CAPTURED_BY_SOURCE` |

Status evidence: `COMPLETE`, `PARTIAL`, `NOT_CAPTURED_BY_SOURCE`, `COLLECTION_FAILED`, `NOT_APPLICABLE`.

`reflection_context` tidak diisi dari `dom_validation.state = "none"` karena itu justru bukti tidak adanya refleksi; hanya `reflection_context`/`xss_evidence` eksplisit yang dihitung.

## 5. Penyimpanan immutable

- Root default: `evidence_store/` (env `CORVUS_EVIDENCE_DIR`), di-gitignore.
- Raw: `evidence_store/raw/<2>/<2>/<sha256>.bin`.
- Normalized: `evidence_store/normalized/<sha256>.json`.
- `put_raw`: hitung SHA-256, validasi `expected_sha256` bila ada, tulis via file sementara + `os.link` atomik (tidak menimpa objek yang ada), set read-only.
- `read_raw`: verifikasi SHA-256 setiap baca; mismatch → `EvidenceIntegrityError` → API 500.
- Idempotensi record: jika `(finding_id, evidence_type, source_tool, scan_id)` sudah ada dengan `raw_sha256` sama, record lama dipakai ulang; bila isi berbeda, versi baru dibuat (versioning, bukan overwrite).

## 6. Integrasi pipeline

`Orchestrator.run_scan` memanggil `EvidenceCollectionEngine(db).collect_scan(scan, policy="PASSIVE_COLLECTION")` setelah findings dan reconciliation disimpan. Ringkasan non-sensitif (`run_id`, `policy`, jumlah, `status_counts`, `network_requests=0`, errors) ditulis ke `scan.tool_outputs["evidence_collection"]` dan `ai_summary`. Kegagalan koleksi dicatat sebagai log dan tidak menggagalkan scan.

## 7. API

Router `backend/api/evidence.py` (prefix `/api`):

| Method | Path | Auth | Fungsi |
|---|---|---|---|
| GET | `/scans/{scan_id}/findings/{finding_id}/evidence` | owner/admin/reviewer | Evidence + completeness + review state (redacted) |
| GET | `/findings/{finding_id}/evidence?scan_id=` | owner/admin/reviewer | Sama tanpa scan di path |
| POST | `/scans/{scan_id}/findings/{finding_id}/evidence/collect` | owner/admin | Passive collection; active tanpa izin → 403 |
| GET | `/scans/{scan_id}/findings/{finding_id}/evidence/completeness` | owner/admin/reviewer | Completeness saja |
| GET | `/scans/{scan_id}/evidence/completeness` | owner/admin/reviewer | Ringkasan completeness seluruh findings |
| GET | `/evidence/{evidence_id}?include_raw=` | owner/admin/reviewer | Detail record; `include_raw=true` butuh role reviewer/admin |
| GET | `/evidence/{evidence_id}/raw` | reviewer/admin | Raw unredacted utuh + SHA-256 |
| GET | `/evidence/collection-runs/{run_id}` | owner/admin/reviewer | Ringkasan run koleksi |
| GET | `/findings/{finding_id}/review` | owner/admin/reviewer | Review state |
| POST | `/scans/{scan_id}/findings/{finding_id}/review/assign` | owner/admin | Assign reviewer |
| POST | `/findings/{finding_id}/review` | reviewer independen | Submit keputusan |
| POST | `/findings/{finding_id}/adjudication` | adjudicator independen | Adjudikasi |

Otorisasi scan: `admin`/`reviewer` boleh membaca semua scan; analyst hanya scan miliknya. `include_raw` dan `/raw` tetap mensyaratkan role `reviewer`/`admin`.

## 8. Batasan yang disengaja

- Engine tidak melakukan HTTP request ke target.
- Engine tidak mengarang raw request/response.
- Engine tidak mengubah findings, verdict validasi, atau label Phase 5.
- Completeness tidak pernah mempromosikan finding menjadi `CONFIRMED`.
- Active capture di luar engine harus menyediakan raw evidence eksplisit dari runner berizin.
