# Redaksi Bukti, Provenance, Dedup, dan Rekonsiliasi Scanner (Phase 4 & 7)

## 1. Redaksi bukti (`backend/utils/redaction.py`)

Prinsip: bukti harus tetap dapat dipakai untuk validasi struktur (status code, kehadiran header, nama cookie + flag, signature soft-404, refleksi payload) tetapi kredensial tidak boleh tersimpan dalam teks jelas.

Fungsi:

- `redact_text(text)`: meredaksi Bearer token, JWT, API key (`sk-`, `ghp_`, `AIza`, `AKIA`, dll.), string hex panjang (≥32), header sensitif (`Authorization`, `Cookie`, `X-API-Key`, `X-Auth-Token`, `X-Session-Token`, dll.), parameter query/form sensitif (`password`, `token`, `api_key`, `session`, dll.), dan nilai JSON sensitif. Untuk baris `Set-Cookie`, hanya nilai cookie yang diganti `[REDACTED]`; nama cookie dan flag (`Path`, `HttpOnly`, `Secure`, `SameSite`) dipertahankan.
- `redact_value(value)`: rekursif untuk dict/list; key `set-cookie`/`set_cookie` diredaksi dengan mempertahankan flag; key header/JSON sensitif → `[REDACTED]`.
- `redact_evidence_fields(container)`: meredaksi field bukti (`raw_request`, `raw_response`, `raw_response_body`, `raw_response_headers`, `response_headers`, `request_headers`, `raw_tool_output`, `set_cookie`, `evidence`, `raw`, `body`, `headers`) tanpa menambah key baru.
- `contains_unredacted_secret(container)`: detektor best-effort untuk QA/test.

Integrasi: `finding_validation.validate_finding()` memvalidasi salinan temuan terlebih dahulu (memakai bukti asli di memori), lalu memanggil `redact_evidence_fields(result)` sebelum dikembalikan. Input asli tidak dimutasi; verdict validasi tidak berubah oleh redaksi.

## 2. Provenance Caido (dari pekerjaan sebelumnya, dipertahankan)

`normalizer.py` menentukan provenance dari `tools_output/<scan_id>/caido_profile.json`:

- `source` ∈ (`caido`, `caido_cli`, `caido-cli`, `http_telemetry`, `actual`) → `ACTUAL_TELEMETRY`, `evidence_source="caido_profile:<source>"`.
- `source == heuristic` → `HEURISTIC_PROFILE`, `evidence_source="caido_profile:heuristic"`.
- Tidak ada profil → nilai netral placeholder (1000/100/[200]) dengan `PLACEHOLDER_DEFAULT`, `caido_evidence_is_placeholder=True`.
- Profil heuristic/placeholder bukan telemetry; orkestrator hanya mengirim profil dengan `evidence_provenance == "ACTUAL_TELEMETRY"` ke prompt LLM sebagai konteks Caido.

## 3. Dedup semantik dan relasi duplikat (`normalizer.py`)

Hash kanonik: `sha256(endpoint.rstrip("/").lower() + "|" + tipe_kanonik + "|" + parameter.lower())`. Alias tipe dinormalkan: `directory_discovery` (termasuk `Exposed Directory or File`/`directory_listing`), `missing_security_headers`, `clickjacking`, `cors_misconfiguration`, `rate_limiting`, `cookie_security`.

Semantik field:

- `is_duplicate=True`: temuan kanonik menyerap duplikat **dalam scan yang sama**; `duplicate_group_id`, `duplicate_group_size`, `duplicate_source_ids`, `canonical_finding_id`.

  Catatan audit v7: tabrakan hash historis `endpoint.rstrip("/").lower()` menggabungkan `/cgi-bin` vs `/cgi-bin/` dan `/phpmyadmin` vs `/phpMyAdmin`; 47 raw menjadi 44 final (FFuf 33→31, VulnCore 8→7 karena A05 `missing_security_headers` melebur, heuristic-core 5, Loxs 1). Perilaku hash ini dipertahankan untuk kompatibilitas dan didokumentasikan; lihat `docs/v7-deduplication-audit.md`.

- `duplicate_candidate=True` + `deduplication_status="CROSS_SCAN_CANDIDATE"`: hash cocok dengan fingerprint scan sebelumnya (`last_seen_scan_id != scan_id`); ini **kandidat**, bukan duplikat terkonfirmasi, `canonical_finding_id=None`, `original_scan_id`/`canonical_scan_id` diisi scan pertama.
- `deduplication_status="UNIQUE"` untuk temuan baru tanpa duplikat; `"CANONICAL_WITH_DUPLICATES"` bila menyerap duplikat dalam scan.
- Bukti mentah dari duplikat (payload, evidence, raw, raw_request, raw_response, headers, set_cookie, baseline, dll.) hanya mengisi field kanonik yang masih kosong; tidak pernah menimpa atau mengarang.

## 4. Rekonsiliasi scanner (`backend/core/scanner_reconciliation.py`)

Semua record raw scanner harus dapat ditelusuri. `reconcile_findings(raw_findings, normalized_findings, target)`:

1. Menghitung hash normalizer untuk tiap raw record dan mencocokkannya dengan temuan kanonik.
2. Tiap raw record diberi `normalization_status`:
   - `FORWARDED_CANONICAL` — menjadi temuan kanonik pertama untuk hash tersebut; `exclusion_reason=None`;
   - `MERGED_AS_DUPLICATE` — duplikat dalam scan yang dilebur ke kanonik; `exclusion_reason="WITHIN_SCAN_DUPLICATE_MERGED"`;
   - `DROPPED` — tidak ada di output final; `exclusion_reason="NOT_IN_FINAL_OUTPUT"` (tidak boleh hilang diam-diam).
3. Laporan berisi `raw_records_total`, `normalized_findings_total`, `forwarded_canonical`, `merged_as_duplicate`, `dropped`, `reconciliation_ok` (forwarded == normalized dan total terhitung lengkap dan dropped == 0), `adapters` (per adapter: versi, jumlah raw/forwarded/merged/dropped, parsing status), dan `records` (semua field per raw record termasuk `raw_scanner_reference` dengan indeks record, digest prefix, retensi raw).
4. Temuan kanonik diperkaya: `source_tool`, `adapter_version`, `parsing_status`, `reconciliation_status` (`FORWARDED_CANONICAL`/`CANONICAL_WITH_MERGED_DUPLICATES`), `normalization_status="FORWARDED_CANONICAL"`, `merged_raw_record_indices`, dan `raw_scanner_reference` (tool, adapter_version, records, record_count, duplicate_record_indices, metadata parser).
5. Disimpan di `scan.tool_outputs["scanner_reconciliation"]`; log orkestrator menampilkan ringkasan `[reconciliation] raw=... normalized=... forwarded=... merged_duplicates=... dropped=... ok=...`.

`adapter_key_for()` memprioritaskan `source` asli di atas `tools_detected` yang digabung saat dedup, sehingga raw heuristic-core tidak salah diklasifikasi sebagai vulncore hanya karena konsensus tools.

## 5. Metadata parser (`backend/utils/parser.py`)

| Parser | `adapter_version` | `raw_scanner_reference` |
|---|---|---|
| Nuclei JSONL | `nuclei-jsonl-adapter/1.0` | `tool`, `line_index`, `matched_at`, `template_id` |
| Dalfox JSON/text | `dalfox-json-text-adapter/1.0` | `tool`, `line_index`, `endpoint`, `format` |
| FFuf JSON | `ffuf-json-adapter/1.1` | `tool`, `result_index`, `url`, `status`, `length`, `position` |
| SQLMap text | `sqlmap-text-adapter/1.0` | `tool`, `endpoint`, `parameter`, `output_excerpt_chars` |
| Loxs text | `loxs-text-adapter/1.1` | `tool`, `line_index`, `line_excerpt` |

Parser tidak mengarang bukti; hanya menyimpan field yang tersedia di output scanner. FFuf 403/401 dan 301/302 tetap severity netral (bukan bukti eksposur); validasi ditentukan engine bukti.
