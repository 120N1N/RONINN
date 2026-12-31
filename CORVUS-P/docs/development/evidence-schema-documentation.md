# Evidence Schema Documentation

**Skema:** `evidence-record/1.0`, `evidence-provenance/1.0`, `evidence-completeness/1.0`  
**Implementasi:** `backend/db/models.py`, migrasi Alembic `e7f8a9b0c1d2_evidence_engine.py` (revises `d5a1b2c3e4f6`), `backend/core/evidence_collection.py`

## 1. Tabel

### `evidence_collection_runs`
Satu pass koleksi untuk sebuah scan/finding set.

| Kolom | Tipe | Catatan |
|---|---|---|
| `id` | String PK | UUID |
| `scan_id` | FK `scans.id` | nullable |
| `target` | String(512) | target scan |
| `policy` | String(64) | `PASSIVE_COLLECTION` / `ACTIVE_COLLECTION` |
| `status` | String(32) | `RUNNING`, `COMPLETED`, `COMPLETED_WITH_ERRORS` |
| `collector` | String(120) | `evidence-collection-engine/1.0` |
| `created_by` | FK `users.id` | nullable |
| `network_requests` | Integer | default 0 |
| `summary` | JSON | total/processed/status_counts/errors |
| `error` | String(1024) | nullable |
| `started_at`, `completed_at` | DateTime | UTC |

### `evidence_records`
Record evidence immutable; raw **tidak** disimpan di DB.

| Kolom | Tipe | Catatan |
|---|---|---|
| `id` | String PK | UUID |
| `finding_id` | String(128), index | id finding |
| `scan_id` | FK `scans.id`, index | nullable |
| `run_id` | FK `evidence_collection_runs.id` | nullable |
| `source_tool` | String(80) | ffuf, loxs, sqlmap, nuclei, dalfox, vulncore, heuristic-core |
| `source_type` | String(64) | asal record |
| `evidence_type` | String(64) | lihat §3 |
| `status` | String(40) | `COMPLETE`, `PARTIAL`, `NOT_CAPTURED_BY_SOURCE`, `COLLECTION_FAILED`, `NOT_APPLICABLE` |
| `raw_path` | String(1024) | path objek immutable, null bila missing |
| `raw_sha256` | String(64), index | digest SHA-256 raw |
| `raw_size` | Integer | ukuran byte |
| `normalized` | JSON | salinan turunan non-otoritatif (redacted preview) |
| `metadata` (attr `extra_metadata`) | JSON | metadata record |
| `provenance` | JSON | asal-usul ekstraksi |
| `captured_at` | DateTime | waktu observasi; null bila tidak tersedia |
| `collected_at` | DateTime | waktu engine mengekstrak |
| `immutable` | Boolean | selalu true |
| `version` | Integer | mulai 1; naik bila isi berbeda untuk key yang sama |
| `created_at` | DateTime | |

### `evidence_metadata`
EAV ringan untuk metadata: `evidence_id` FK, `key`, `value` JSON, `created_at`.

### `evidence_relationships`
Relasi evidence ke entitas lain: `evidence_id` FK, `related_type`, `related_id`, `relation`, `metadata`, `created_at`.

Relasi yang dibuat engine:
- `finding / <finding_id> / EVIDENCE_FOR_FINDING`
- `collection_run / <run_id> / COLLECTED_IN_RUN`
- `scan / <scan_id> / BELONGS_TO_SCAN`
- `tool / <tool> / PRODUCED_BY_TOOL`
- `source_file / <path> / EXTRACTED_FROM`

### `evidence_completeness_results`
| Kolom | Tipe | Catatan |
|---|---|---|
| `id` | String PK | UUID |
| `finding_id` | String(128) | |
| `scan_id`, `run_id` | FK | nullable |
| `category` | String(64) | kategori temuan / registry |
| `status` | String(40) | `COMPLETE` / `PARTIAL` / `NOT_CAPTURED_BY_SOURCE` |
| `score` | Float | rasio item hadir |
| `required` | JSON | daftar item + deskripsi + status |
| `present`, `missing` | JSON | item hadir / tidak |
| `notes` | JSON | catatan non-validity |
| `version` | Integer | versi penilaian |
| `assessed_at` | DateTime | |

### `reviewer_assignments`
`id`, `finding_id`, `scan_id`, `reviewer_id` (FK users), `reviewer_role` (`REVIEWER_A`/`REVIEWER_B`/`ADJUDICATOR`), `status`, `assigned_by`, `assigned_at`, `completed_at`.

### `reviewer_decisions`
`id`, `assignment_id`, `finding_id`, `scan_id`, `reviewer_id`, `reviewer_role`, `decision` (hanya `CONFIRMED`/`REJECTED`/`LIKELY`/`INCONCLUSIVE`), `confidence` 0..1, `rationale`, `evidence_refs` JSON, `version`, `superseded_by` (self ref untuk versi lama), `created_at`.

### `adjudication_records`
`id`, `finding_id`, `scan_id`, `adjudicator_id`, `final_label`, `rationale`, `reviewer_a_decision_id`, `reviewer_b_decision_id`, `disagreement`, `version`, `created_at`.

### `evidence_audit_logs`
`id`, `evidence_id`, `finding_id`, `scan_id`, `actor_id`, `action`, `details` JSON, `created_at`. Aksi: `COLLECT_START`, `COLLECT_COMPLETED`, `COLLECT_COMPLETED_WITH_ERRORS`, `EVIDENCE_RECORD_CREATED`, `REVIEWER_ASSIGNED`, `REVIEW_SUBMITTED`, `ADJUDICATION_RECORDED`.

### Perubahan `users`
Kolom baru `role` String(32), default `analyst` (`server_default='analyst'`). Nilai yang dipakai: `analyst`, `reviewer`, `admin`.

## 2. Bentuk JSON record (API)

```json
{
  "id": "<uuid>",
  "finding_id": "COR-...",
  "scan_id": "<uuid>",
  "run_id": "<uuid|null>",
  "source_tool": "ffuf",
  "source_type": "ffuf",
  "evidence_type": "scanner_finding_record",
  "status": "COMPLETE",
  "sha256": "<64 hex>",
  "raw_sha256": "<64 hex>",
  "raw_size": 123,
  "integrity": {"algorithm": "SHA-256", "stored_sha256": "<64 hex>", "immutable": true},
  "metadata": {"finding_id": "...", "scan_id": "...", "category": "...", "endpoint": "...", "scanner": "...", "hash_algorithm": "SHA-256", "collection_policy": "PASSIVE_COLLECTION"},
  "provenance": {"schema": "evidence-provenance/1.0", "source_path": "...", "source_file_sha256": "...", "extraction": {...}, "captured_at": "...", "timestamp_basis": "scan.finished_at/created_at", "immutable": true},
  "normalized": {"schema": "evidence-normalized/1.0", "evidence_type": "...", "status": "...", "redaction_applied": true, "raw_preview_redacted": "..."},
  "relationships": [{"related_type": "finding", "related_id": "...", "relation": "EVIDENCE_FOR_FINDING"}],
  "captured_at": "ISO-8601 atau null",
  "collected_at": "ISO-8601",
  "version": 1,
  "raw_available": true,
  "raw_access": "REDACTED_ONLY",
  "raw_preview_redacted": "Bearer [REDACTED]...",
  "redaction_applied": true
}
```

Untuk raw unredacted (`/evidence/{id}/raw` atau `include_raw=true` oleh reviewer/admin): menambahkan `raw_content`, `redaction_applied=false`, `raw_original_intact=true`.

## 3. Tipe evidence

`scanner_finding_record`, `tool_output_log`, `http_request`, `http_response_headers`, `http_response_body`, `set_cookie_header`, `soft_404_baseline`, `differential_proof`, `reflection_context`, `paired_access_control_test`, `payload`.

## 4. Aturan integritas

- `raw_sha256` wajib untuk status `COMPLETE`/`PARTIAL` yang punya konten; diverifikasi ulang saat dibaca.
- `raw_path` tidak boleh ditimpa; objek baru ditulis atomik dengan nama digest.
- Normalized hanya turunan; tidak pernah menjadi sumber verifikasi.
- `immutable=true` dan tidak ada endpoint update/delete raw.
- Bila `raw_sha256` null → `raw_available=false`, API mengembalikan `raw_content=null` dengan status asli (mis. `NOT_CAPTURED_BY_SOURCE`).
