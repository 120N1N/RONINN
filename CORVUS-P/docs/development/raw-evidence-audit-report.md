# Raw Evidence Audit Report

**Tanggal audit:** 2026-12-31  
**Repo:** `D:\folsrc\RONINN\CORVUS-P`  
**Artefak sumber (read-only):** `D:\jurnal\conference\output\work_files\_corvus_evidence_live_suarapipa_v7_2026-12-26\scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b\`  
**Scan ID:** `f4c63427-0bd9-492e-a0d2-102a1aab4d5b`  
**Target:** `https://suarapipa.com` (scan historis, bukan scan baru)  
**Mode audit:** read-only; 0 network request.

## 1. Tujuan

Audit ini menjawab satu pertanyaan: **bukti mentah apa yang benar-benar tersedia dari sumber, apa yang diekstrak oleh adapter CORVUS, apa yang disimpan, dan apa yang hilang?** Audit ini tidak menilai validitas vulnerability dan tidak mengubah verdict resmi.

Verdict audit resmi tetap: **TP 6, FP 0, IC 8, OOS 2, BLOCKED 1**. Status recovery 17 finding `suarapipa.com` tetap `FOUND 3 / PARTIAL 11` dan tidak dicampur dengan 44 findings historis ini.

## 2. Inventaris artefak sumber

| Artefak | Ukuran | Isi | Status raw HTTP |
|---|---:|---|---|
| `findings.json` | 203.083 B | 44 findings | Tidak ada raw HTTP request/response |
| `scan.json` | 230.814 B | metadata scan, findings, logs, tool_outputs | Tidak ada raw HTTP |
| `logs.txt` | 12.051 B | log eksekusi | Log saja |
| `manifest.json` | 9.886 B | daftar file & hash paket | Manifest |
| `tools_output/nuclei.txt` | 1.387 B | command, exit, duration, STDERR banner | 0 JSON finding line (`template-id` = 0) |
| `tools_output/dalfox.txt` | 414 B | command, exit, duration, output | 0 `[POC]`/`[VULN]` line |
| `tools_output/dalfox_payloads.txt` | 52 B | daftar payload yang dicoba | Payload list, bukan bukti eksekusi |
| `tools_output/loxs.txt` | 300 B | command + 1 baris ringkasan `[VULN]` | Tidak ada request/response |
| `tools_output/ffuf.json` | 12.302 B | 33 hasil metadata per path | Tidak ada header/body per path |
| `tools_output/ffuf.txt` | 562 B | command + daftar path | Tidak ada header/body |
| `tools_output/sqlmap.txt` | 2.346 B | command, log sqlmap | `all tested parameters do not appear to be injectable` |
| `tools_output/sqlmap/target*/` | — | `target.txt`, `session.sqlite`, `log` | Log 0 byte; bukan raw HTTP |
| `tools_output/caido_profile.json` | 196.736 B | profil konfigurasi | Bukan capture untuk 44 findings |
| `tools_output/katana.txt` | 1.176.837 B | output crawling | Bukan raw HTTP |
| `tools_output/parameters.json` | 277 B | parameter kandidat | Bukan bukti |

Semua file di atas tetap tidak diubah. Enrichment hanya membaca dan menyalin hasil ekstraksi ke store immutable di dalam repo.

## 3. Matriks per scanner

| Scanner | Findings | Artefak tersedia | Diekstrak sebagai `scanner_finding_record` | Raw request | Raw response headers | Raw response body | Payload | Korelasi finding→baris | Timestamp | Raw tool output | Kehilangan akibat adapter |
|---|---:|---|---|---|---|---|---|---|---|---|---|
| **Nuclei** | 0 findings | `nuclei.txt` | Tidak berlaku | 0 | 0 | 0 | 0 | Tidak ada finding | `started_at`/`completed_at` scan | Ada (`nuclei.txt` disimpan utuh) | Parser menyimpan raw JSON object untuk finding, tetapi run ini tidak menghasilkan finding; tidak ada loss finding |
| **Dalfox** | 0 findings | `dalfox.txt`, `dalfox_payloads.txt` | Tidak berlaku | 0 | 0 | 0 | Hanya daftar payload uji, bukan payload finding | Tidak ada finding | Timestamp scan | Ada (`dalfox.txt` utuh) | `parse_dalfox` hanya best-effort text; tanpa finding tidak ada korelasi |
| **Loxs** | 1 (`COR-C6200D`, SQL injection) | `loxs.txt` | Ya — 1 baris ringkasan | 0 | 0 | 0 | Teks `payload="'"` di dalam ringkasan, bukan HTTP payload capture | Baris tunggal di `loxs.txt` (satu-satunya non-empty line) | Timestamp scan | Ada (`loxs.txt` utuh) | **Loss utama:** adapter hanya menyimpan string ringkasan `[VULN] ...`; raw HTTP request/response tidak pernah diproduksi/disimpan scanner |
| **FFuf** | 31 `directory_discovery` | `ffuf.txt`, `ffuf.json` (33 result) | Ya — metadata item `ffuf.json` bila `result_index` tersedia, fallback `finding.raw` | 0 | 0 | 0 | 0 | Ada `result_index`/metadata path | Timestamp scan | Ada (`ffuf.txt` utuh) | **Loss utama:** `ffuf.json` hanya `input/position/status/length/words/lines/content-type/redirectlocation/duration/resultfile/url/host`; tidak ada header/body, tidak ada soft-404 baseline |
| **SQLMap** | 0 findings | `sqlmap.txt` | Tidak berlaku | 0 | 0 | 0 | 0 | Tidak ada finding | Timestamp scan | Ada (`sqlmap.txt` utuh) | Run berakhir `all tested parameters do not appear to be injectable`; tidak komparabel dengan klaim Loxs |
| **VulnCore / heuristic-core** | 12 (8 VulnCore + 4 heuristic) | `scan.json`/`findings.json` field `raw` (JSON/string), `vulncore.txt` log | Ya — `finding.raw` | 0 | 0 | 0 | Sebagian `payload`/field probe ada di `raw` tapi bukan raw HTTP | Field finding → record | Timestamp scan | Ada bila file log tool tersedia; `vulncore.txt` tidak ada di arsip ini | Modul hanya menyimpan hasil observasi terstruktur (`observed_evidence`), bukan raw request/response |

Catatan: untuk `VulnCore-Module-*` dan `heuristic-core`, `scan.json` menyimpan ringkasan probe (mis. daftar header hilang) tetapi **tidak** menyimpan respons HTTP mentah. Evidence engine mencatatnya sebagai `NOT_CAPTURED_BY_SOURCE` untuk item HTTP, bukan mengarang header/body.

## 4. Ringkasan ketersediaan raw HTTP

| Item bukti | Tersedia untuk 44 findings | Status |
|---|---:|---|
| Raw HTTP request | 0 / 44 | `NOT_CAPTURED_BY_SOURCE` |
| Raw HTTP response headers | 0 / 44 | `NOT_CAPTURED_BY_SOURCE` |
| Raw HTTP response body | 0 / 44 | `NOT_CAPTURED_BY_SOURCE` |
| Soft-404 / negative-control baseline | 0 / 44 | `NOT_CAPTURED_BY_SOURCE` |
| Differential proof (SQLi/XSS/XXE/rate-limit) | 0 / 44 | `NOT_CAPTURED_BY_SOURCE` |
| Scanner finding record | 43 / 44 (lihat catatan) | `COMPLETE` bila `raw`/baris tersedia; selain itu eksplisit missing |
| Raw tool execution log | 44 / 44 | `COMPLETE` (file `tools_output/<tool>.txt` disimpan utuh) |

**Catatan 43/44:** `COR-84FC60` (`reflected_xss_potential`) memiliki `raw = null`, dan `vulncore.txt` tidak ada di arsip, sehingga scanner record-nya juga `NOT_CAPTURED_BY_SOURCE`. Ini dilaporkan apa adanya.

## 5. Kesenjangan adapter yang teridentifikasi

1. **`Executor.run`** menyimpan `<tool>.txt` berisi command/exit/duration/stdout/stderr, bukan capture HTTP per-request.
2. **`Parser.parse_ffuf_json`** hanya mempertahankan metadata hasil ffuf; tidak ada header, body, atau baseline soft-404.
3. **`Parser.parse_loxs`** best-effort terhadap baris teks; payload dan parameter hanya muncul sebagai string ringkasan, bukan request/response mentah.
4. **`Parser.parse_nuclei`** menyimpan raw JSON object bila ada finding, tetapi run historis ini tidak menghasilkan finding dan `nuclei.txt` hanya berisi STDERR/banner.
5. **`Parser.parse_sqlmap`** hanya menyimpan potongan output (`output[-4000:]`) dan regex; run ini 0 confirmed.
6. **`Orchestrator.run_scan`** mereset `scan.tool_outputs = {}` di awal; raw log tetap ada di file eksternal `tools_output/<scan_id>/<tool>.txt`, tetapi tidak dikorelasikan per finding.
7. **Tidak ada timestamp per finding.** Evidence engine memakai basis waktu `scan.finished_at/created_at` dan mencatat `timestamp_basis` di provenance; bila tidak ada, `captured_at = null` dan itu jujur.

## 6. Tindakan yang dilakukan (bukan perbaikan data historis)

- Menambahkan `EvidenceStore` content-addressed (SHA-256) untuk raw dan direktori terpisah untuk normalized preview.
- Menambahkan `EvidenceCollectionEngine` yang mengekstrak apa adanya:
  - baris/objek scanner dari file output bila referensi tersedia (mis. `ffuf.json result_index`, `line_index` log),
  - fallback `finding.raw` bila ada,
  - atau `NOT_CAPTURED_BY_SOURCE` tanpa fabrikasi.
- Menambahkan registry completeness per kategori (lihat `evidence-completeness-protocol.md`).
- Menjalankan enrichment read-only 44 findings → `historical-44-findings-evidence-audit.md`, JSON, CSV.

## 7. Kesimpulan

**EVIDENCE_COLLECTION_COMPLETE = NO.** Untuk 44 findings historis, tidak satu pun memiliki raw HTTP request, response header, response body, baseline soft-404, atau bukti diferensial di arsip sumber. Yang tersedia hanyalah metadata scanner dan log eksekusi. Karena itu seluruh 44 findings tetap `INCONCLUSIVE` dan tidak ada dasar untuk mengubah verdict resmi.
