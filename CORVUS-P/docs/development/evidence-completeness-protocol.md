# Evidence Completeness Protocol

**Modul:** `backend/core/evidence_completeness.py`  
**Skema:** `evidence-completeness/1.0`  
**Prinsip inti:** **completeness ≠ validity**. Penilaian ini hanya menjawab item bukti apa yang tertangkap untuk kategori kerentanan tertentu.

## 1. Definisi status

| Status | Arti |
|---|---|
`COMPLETE` | Semua item wajib kategori hadir sebagai evidence record/field eksplisit |
`PARTIAL` | Sebagian item wajib hadir, sebagian lain `NOT_CAPTURED_BY_SOURCE` |
`NOT_CAPTURED_BY_SOURCE` | Tidak ada item wajib yang tertangkap |
`COLLECTION_FAILED` | Error saat ekstraksi (mis. file scanner rusak) — dicatat di record, tidak dianggap hadir |

Item yang tidak ada **tidak pernah** diisi dengan asumsi, payload saja, status HTTP 200, severity, confidence scanner, nama vulnerability, OWASP mapping, atau prediksi Random Forest.

## 2. Registry per kategori

| Kategori registry | Item wajib |
|---|---|
`directory_discovery` | `raw_request`, `raw_response_headers`, `raw_response_body`, `soft_404_baseline` |
`sql_injection` | `raw_request`, `raw_response_headers`, `raw_response_body`, `differential_proof` |
`xss` | `raw_request`, `raw_response_headers`, `raw_response_body`, `payload`, `reflection_context` |
`security_headers` | `raw_response_headers` |
`cookie` | `raw_response_headers`, `raw_set_cookie_header` |
`tech_disclosure` | `raw_response_headers` |
`info_disclosure` | `raw_response_headers`, `raw_response_body`, `soft_404_baseline` |
`admin_exposure` | `raw_response_headers`, `raw_response_body`, `soft_404_baseline` |
`sri` | `raw_response_body` |
`cors` | `raw_request`, `raw_response_headers` |
`xxe` | `raw_request`, `raw_response_body`, `differential_proof` |
`idor` | `raw_request`, `raw_response_headers`, `raw_response_body`, `paired_access_control_test` |
`rate_limit` | `raw_request`, `raw_response_headers`, `differential_proof` |
`open_redirect` | `raw_request`, `raw_response_headers`, `raw_response_body` |
`ssti` | `raw_request`, `raw_response_body`, `differential_proof` |
`generic` | `raw_request`, `raw_response_headers`, `raw_response_body`, `soft_404_baseline` |

Finding dengan tipe yang dinormalisasi `finding_validation.normalize_category` ke `security_headers` (mis. `missing_hsts_header`, `clickjacking`, `missing_security_headers`) memakai requirement `security_headers`. Tipe `cookie_*` → `cookie`. Tipe yang tidak dikenal → `generic`.

## 3. Cara item dianggap hadir

1. **Dari finding** (`_present_from_finding`): hanya field eksplisit seperti `raw_request`, `raw_response_headers`, `raw_response_body`, `set_cookie`/`Set-Cookie` di header, `soft_404_baseline`, `differential`, `payload`/`poc`, `reflection_context`/`xss_evidence`, `paired_access_control_test`. Field `dom_validation` dengan `state=none` **tidak** dihitung sebagai reflection context.
2. **Dari evidence record** (`_present_from_records`): record dengan `evidence_type` yang dipetakan ke item (mis. `http_request → raw_request`) dan status `COMPLETE`/`PARTIAL`.

## 4. Perhitungan skor

- `score = jumlah item hadir / jumlah item wajib` (4 desimal).
- `status`:
  - semua hadir → `COMPLETE`
  - sebagian → `PARTIAL`
  - nol → `NOT_CAPTURED_BY_SOURCE`
- Hasil disimpan sebagai `EvidenceCompletenessResult` dengan `version` bertambah per penilaian.

## 5. Contoh

| Finding | Kategori | Bukti | Status | Skor |
|---|---|---|---|---:|
header hanya (`Server: Apache/2.4`) | `security_headers` | `raw_response_headers` | `COMPLETE` | 1.0 |
`directory_discovery` dengan request+headers+body, tanpa baseline | `directory_discovery` | 3/4 | `PARTIAL` | 0.75 |
`directory_discovery` hanya metadata ffuf | `directory_discovery` | 0/4 | `NOT_CAPTURED_BY_SOURCE` | 0.0 |
`sql_injection` dengan request+headers+body+differential | `sql_injection` | 4/4 | `COMPLETE` | 1.0 |
`reflected_xss_potential` dengan `dom_validation.state=none` | `xss` | 0/5 (payload/reflection tidak dihitung dari `none`) | `NOT_CAPTURED_BY_SOURCE` | 0.0 |

## 6. Yang sengaja TIDAK dilakukan

- Tidak memanggil validator (`finding_validation.py`) atau RF.
- Tidak mengubah `validation_status`, verdict, atau label Phase 5.
- Tidak menyimpulkan `CONFIRMED` dari `COMPLETE`; bukti lengkap tetap bisa menolak temuan (false positive).
- Tidak menambah item wajib berdasarkan nama vulnerability/OWASP mapping saja.

## 7. Kesalahan yang dihindari

- **Menganggap `COMPLETE` sebagai valid.** Status ini hanya kelengkapan item; keputusan validitas tetap di reviewer.
- **Menganggap scanner record sebagai bukti HTTP.** Untuk kategori yang butuh raw request/response, scanner record tidak memenuhi item tersebut.
- **Menghitung `dom_validation: {score: 0, state: none}` sebagai refleksi.** Sudah diuji regresi.
- **Menggunakan satu checklist global.** Registry berbeda per kategori dan diuji per kategori.

## 8. Status 44 findings historis

Hasil enrichment: **44/44 `NOT_CAPTURED_BY_SOURCE`**, `raw_request/headers/body` captured = 0. Artinya completeness assessment selesai, tetapi `EVIDENCE_COLLECTION_COMPLETE` tetap **NO**.
