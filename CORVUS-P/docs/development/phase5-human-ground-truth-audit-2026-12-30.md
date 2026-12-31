# Phase 5 - Audit Human Ground Truth 44 Temuan Live v7 (30 Desember 2026)

**Status:** `HUMAN_GROUND_TRUTH_PENDING`  
**Sumber take-off (read-only):** `D:\jurnal\conference\output\work_files\v7-finding-reconciliation.csv` dan `D:\jurnal\conference\output\work_files\_corvus_evidence_live_suarapipa_v7_2026-12-26\scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b\findings.json`  
**SHA-256 sumber:** reconciliation CSV `EAE8E7A30344FFE2BF6BACD60C8D2C71A82C3BA6A15B7F28B134A5C0BBCADA20`; findings.json `A11AFD359BE2C11CD77AC9C4A3699E1A9815B430A0EBED47E8E12C4AAC27972F`  
**Generator:** `scripts/audit_human_ground_truth_phase5_2026-12-30.py`  
**Data mesin:** `output/work_files/_phase5_human_ground_truth_audit_2026-12-30.json`

## 1. Ringkasan Eksekutif

- Total temuan: **44**; status validasi final: **44/44 `INCONCLUSIVE`** (0 `CONFIRMED`, 0 `LIKELY`, 0 `REJECTED`).
- Label manusia: **0/44**; `manual_label`, `manual_notes`, `reviewer`, dan `reviewed_at` di reconciliation CSV semuanya kosong.
- Reviewer A, Reviewer B, dan adjudikasi: **PENDING / belum ditugaskan** - tidak ada identitas reviewer yang dikarang.
- OWASP WSTG, ASVS, CWE: **NOT_AVAILABLE** untuk seluruh 44 temuan; tidak diturunkan dari nama scanner, severity, atau kategori OWASP A0x.
- CVSS: nilai yang dilaporkan scanner dicatat apa adanya sebagai metadata scanner, **bukan** bukti tervalidasi dan tidak dihitung ulang.
- Provenance telemetri: 0 `ACTUAL_TELEMETRY`, 14 `HEURISTIC_PROFILE`, 30 `PLACEHOLDER_DEFAULT`; `caido_*` bukan telemetri aktual.
- Status operasional engine: 24 `manual_review_required`, 19 `unvalidated`, 1 `validation_error` (`COR-20ECFC`).
- `COR-C6200D` (High SQL Injection, loxs, parameter `email`) tetap **`INCONCLUSIVE`** karena raw HTTP request/response, database error, dan bukti eksploitasi sah tidak tersedia; `sqlmap` tidak sebanding (3 GET `index.php?fuseaction=...` tanpa parameter `email`).

## 2. Distribusi

| Dimensi | Distribusi |
|---|---|
| Severity (scanner) | Informational 27; Low 9; Medium 7; High 1 |
| Scanner | ffuf 31; vulncore 7; heuristic-core 5; loxs 1 |
| Status final | INCONCLUSIVE 44 |
| Status operasional | manual_review_required 24; unvalidated 19; validation_error 1 |
| Provenance telemetri | PLACEHOLDER_DEFAULT 30; HEURISTIC_PROFILE 14; ACTUAL_TELEMETRY 0 |
| Label manusia | 0/44 |

## 3. Tabel Audit Per Temuan (44)

Kolom evidence berisi ringkasan verbatim; kolom WSTG/ASVS/CWE `NOT_AVAILABLE`; CVSS adalah angka scanner.

| ID | Kategori | Severity | Scanner | Endpoint / Parameter | Raw Evidence (ringkas) | Provenance | Metode Validasi | WSTG | ASVS | CWE | CVSS (scanner) | Reviewer A | Reviewer B | Adjudikasi | Final Status |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| COR-34B966 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/.htpasswd / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 78790849, "host": "suarapipa.com", "input": {"FFUFHASH": "` (status 403, len 239) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-C8FE30 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/.env / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 95557228, "host": "suarapipa.com", "input": {"FFUFHASH": "` (status 403, len 239) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-AC8764 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/.hta / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 97673651, "host": "suarapipa.com", "input": {"FFUFHASH": "` (status 403, len 239) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-20ECFC | Exposed Directory or File | Low | ffuf | https://suarapipa.com/.well-known/acme-challenge / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 110883734, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 297) | PLACEHOLDER_DEFAULT | validation_error / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-FEA304 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/.htaccess / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 219315010, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 403, len 239) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-B58C43 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/.well-known/pki-validation / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 124883051, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 297) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-3258F8 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/AT-admin.cgi / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 158467217, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 403, len 239) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-62E60E | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/admin.cgi / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 114837255, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 403, len 239) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-27AE1B | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/cachemgr.cgi / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 115109331, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 403, len 239) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-486FB8 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/cgi-bin/ / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 105127765, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 403, len 239) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-EE18FB | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/config / `-` | `{"content-type": "text/html; charset=UTF-8", "duration": 177036169, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24` (status 302, len 0) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-4D7A10 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/css / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 125137908, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 274) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-BF184E | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/comment-page-1 / `-` | `{"content-type": "text/html; charset=UTF-8", "duration": 1156157827, "host": "suarapipa.com", "input": {"FFUFHASH": "7a2` (status 200, len 121015) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-10651C | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/display / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 97611393, "host": "suarapipa.com", "input": {"FFUFHASH": "` (status 301, len 278) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-3310F2 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/document / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 90954468, "host": "suarapipa.com", "input": {"FFUFHASH": "` (status 301, len 279) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-FA9BA7 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/fonts / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 106904574, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 276) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-27A3C1 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/function / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 108814004, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 279) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-216D6D | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/images / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 103075412, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 277) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-4B8E4D | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/index.php / `-` | `{"content-type": "text/html; charset=UTF-8", "duration": 594982063, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24` (status 200, len 146743) | HEURISTIC_PROFILE | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-62F3FF | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/js / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 115600470, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 273) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-85921E | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/mc / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 116287574, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 273) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-3D69B9 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/misc / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 130729521, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 275) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-247CF7 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/old / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 132973617, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 274) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-933E82 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/pdf / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 98797081, "host": "suarapipa.com", "input": {"FFUFHASH": "` (status 301, len 274) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-284BB3 | Exposed Directory or File | Informational | ffuf | https://suarapipa.com/phpMyAdmin / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 124622779, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 281) | PLACEHOLDER_DEFAULT | manual_review_required / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-AA4795 | Exposed Directory or File | Low | ffuf | https://suarapipa.com/pma / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 116651064, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 274) | PLACEHOLDER_DEFAULT | unvalidated / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-DB4E4B | Exposed Directory or File | Low | ffuf | https://suarapipa.com/radmind-1 / `-` | `{"content-type": "text/html; charset=UTF-8", "duration": 541442381, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24` (status 200, len 121015) | PLACEHOLDER_DEFAULT | unvalidated / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-08B561 | Exposed Directory or File | Medium | ffuf | https://suarapipa.com/server-info / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 113195037, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 401, len 421) | PLACEHOLDER_DEFAULT | unvalidated / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-E03F49 | Exposed Directory or File | Medium | ffuf | https://suarapipa.com/server-status / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 128695139, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 401, len 421) | PLACEHOLDER_DEFAULT | unvalidated / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-0384AD | Exposed Directory or File | Low | ffuf | https://suarapipa.com/sms / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 562218425, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 274) | PLACEHOLDER_DEFAULT | unvalidated / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-7DAF1B | Exposed Directory or File | Low | ffuf | https://suarapipa.com/webmail / `-` | `{"content-type": "text/html; charset=iso-8859-1", "duration": 128037647, "host": "suarapipa.com", "input": {"FFUFHASH": ` (status 301, len 278) | PLACEHOLDER_DEFAULT | unvalidated / missing=raw_response_body;raw_response_headers;soft_404_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 3.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-C6200D | Sql Injection | High | loxs | https://suarapipa.com / `email` | `[VULN] SQL Injection https://suarapipa.com (param=email; payload="'")` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_request;raw_response_body;raw_response_headers;soft_404_baseline;differential_proof | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 7.5 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-B6B5FE | Missing Security Headers | Informational | heuristic-core | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_response_headers | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 1.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-33CF72 | Clickjacking Vulnerability | Medium | heuristic-core | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_response_headers | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 1.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-EE9CEC | Unrestricted Request Baseline (No Aggressive Throttling) | Informational | heuristic-core | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_rate_limit_responses;sensitive_endpoint_baseline | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 1.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-C8BA65 | Insecure Cookie Attributes | Low | heuristic-core | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_set_cookie_header | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 1.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-577351 | Potential XXE Vulnerability | Informational | heuristic-core | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=xml_endpoint_proof;xxe_payload;oob_or_error_evidence | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 1.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-D75479 | Missing Strict-Transport-Security (HSTS) | Medium | vulncore | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_response_headers | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.3 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-0274C1 | Sensitive Cookie Missing 'Secure' Flag | Medium | vulncore | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_set_cookie_header | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 5.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-84FC60 | Reflected Input Parameter (Potential XSS) | Medium | vulncore | https://fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7 / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_response_body;payload;reflection_context | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 6.1 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-6B1448 | Predictable Sequential Resource Identifier | Low | vulncore | http://smpbptahfidzattaubah.sch.id/read/333/day-21-tolak-ukur-keberhasilan-ramadhan / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=unauthorized_access_proof;baseline_authorized_response | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 4.3 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-598504 | Detailed Technology Version Disclosure in Server | Low | vulncore | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_response_headers | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 4.3 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-03A1B6 | Session Cookie Missing 'HttpOnly' Flag | Medium | vulncore | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_set_cookie_header | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 6.0 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |
| COR-E3FF05 | Missing Subresource Integrity (SRI) on External Scripts | Low | vulncore | https://suarapipa.com / `-` | `` (status -, len -) | HEURISTIC_PROFILE | unvalidated / missing=raw_response_body | NOT_AVAILABLE | NOT_AVAILABLE | NOT_AVAILABLE | 4.2 (scanner; bukan bukti tervalidasi) | PENDING_NOT_ASSIGNED | PENDING_NOT_ASSIGNED | PENDING | **INCONCLUSIVE** |

## 4. Detail Per Temuan

### COR-34B966 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/.htpasswd`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 78790849, "host": "suarapipa.com", "input": {"FFUFHASH": "7a2481a", "FUZZ": ".htpasswd"}, "length": 239, "lines": 8, "position": 26, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 403, "url": "https://suarapipa.com/.htpasswd", "words": 15}`; status_code=403; length=239; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-8048D5`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-C8FE30 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/.env`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 95557228, "host": "suarapipa.com", "input": {"FFUFHASH": "7a2487", "FUZZ": ".env"}, "length": 239, "lines": 8, "position": 7, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 403, "url": "https://suarapipa.com/.env", "words": 15}`; status_code=403; length=239; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-4E8182`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-AC8764 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/.hta`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 97673651, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24818", "FUZZ": ".hta"}, "length": 239, "lines": 8, "position": 24, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 403, "url": "https://suarapipa.com/.hta", "words": 15}`; status_code=403; length=239; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-A65645`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-20ECFC - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Low
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/.well-known/acme-challenge`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 110883734, "host": "suarapipa.com", "input": {"FFUFHASH": "7a2482a", "FUZZ": ".well-known/acme-challenge"}, "length": 297, "lines": 8, "position": 42, "redirectlocation": "https://suarapipa.com/.well-known/acme-challenge/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/.well-known/acme-challenge", "words": 15}`; status_code=301; length=297; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-B3714E`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `validation_error`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-FEA304 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/.htaccess`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 219315010, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24819", "FUZZ": ".htaccess"}, "length": 239, "lines": 8, "position": 25, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 403, "url": "https://suarapipa.com/.htaccess", "words": 15}`; status_code=403; length=239; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-C505FD`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-B58C43 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/.well-known/pki-validation`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 124883051, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24853", "FUZZ": ".well-known/pki-validation"}, "length": 297, "lines": 8, "position": 83, "redirectlocation": "https://suarapipa.com/.well-known/pki-validation/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/.well-known/pki-validation", "words": 15}`; status_code=301; length=297; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-2DA319`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-3258F8 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/AT-admin.cgi`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 158467217, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248c7", "FUZZ": "AT-admin.cgi"}, "length": 239, "lines": 8, "position": 199, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 403, "url": "https://suarapipa.com/AT-admin.cgi", "words": 15}`; status_code=403; length=239; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-9261B5`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-62E60E - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/admin.cgi`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 114837255, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248215", "FUZZ": "admin.cgi"}, "length": 239, "lines": 8, "position": 533, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 403, "url": "https://suarapipa.com/admin.cgi", "words": 15}`; status_code=403; length=239; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-D58D04`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-27AE1B - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/cachemgr.cgi`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 115109331, "host": "suarapipa.com", "input": {"FFUFHASH": "7a2483c2", "FUZZ": "cachemgr.cgi"}, "length": 239, "lines": 8, "position": 962, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 403, "url": "https://suarapipa.com/cachemgr.cgi", "words": 15}`; status_code=403; length=239; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-9B6DFD`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-486FB8 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/cgi-bin/`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 105127765, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248417", "FUZZ": "cgi-bin/"}, "length": 239, "lines": 8, "position": 1047, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 403, "url": "https://suarapipa.com/cgi-bin/", "words": 15}`; status_code=403; length=239; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-8821DC`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-EE18FB - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/config`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=UTF-8", "duration": 177036169, "host": "suarapipa.com", "input": {"FFUFHASH": "7a2484c4", "FUZZ": "config"}, "length": 0, "lines": 1, "position": 1220, "redirectlocation": "http://suarapipa.com:2222", "resultfile": "", "scraper": {}, "status": 302, "url": "https://suarapipa.com/config", "words": 1}`; status_code=302; length=0; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-0F16D5`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-4D7A10 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/css`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 125137908, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24853c", "FUZZ": "css"}, "length": 274, "lines": 8, "position": 1340, "redirectlocation": "https://suarapipa.com/css/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/css", "words": 15}`; status_code=301; length=274; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-F0A826`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-BF184E - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/comment-page-1`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=UTF-8", "duration": 1156157827, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248499", "FUZZ": "comment-page-1"}, "length": 121015, "lines": 1502, "position": 1177, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 200, "url": "https://suarapipa.com/comment-page-1", "words": 62786}`; status_code=200; length=121015; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-D8EF34`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-10651C - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/display`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 97611393, "host": "suarapipa.com", "input": {"FFUFHASH": "7a2485e9", "FUZZ": "display"}, "length": 278, "lines": 8, "position": 1513, "redirectlocation": "https://suarapipa.com/display/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/display", "words": 15}`; status_code=301; length=278; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-865090`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-3310F2 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/document`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 90954468, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248600", "FUZZ": "document"}, "length": 279, "lines": 8, "position": 1536, "redirectlocation": "https://suarapipa.com/document/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/document", "words": 15}`; status_code=301; length=279; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-F861D1`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-FA9BA7 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/fonts`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 106904574, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248735", "FUZZ": "fonts"}, "length": 276, "lines": 8, "position": 1845, "redirectlocation": "https://suarapipa.com/fonts/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/fonts", "words": 15}`; status_code=301; length=276; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-F429B8`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-27A3C1 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/function`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 108814004, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24877d", "FUZZ": "function"}, "length": 279, "lines": 8, "position": 1917, "redirectlocation": "https://suarapipa.com/function/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/function", "words": 15}`; status_code=301; length=279; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-C8399E`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-216D6D - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/images`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 103075412, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248887", "FUZZ": "images"}, "length": 277, "lines": 8, "position": 2183, "redirectlocation": "https://suarapipa.com/images/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/images", "words": 15}`; status_code=301; length=277; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-C5E615`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-4B8E4D - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/index.php`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=UTF-8", "duration": 594982063, "host": "suarapipa.com", "input": {"FFUFHASH": "7a2488a3", "FUZZ": "index.php"}, "length": 146743, "lines": 2023, "position": 2211, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 200, "url": "https://suarapipa.com/index.php", "words": 64460}`; status_code=200; length=146743; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-FEEAD9`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-62F3FF - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/js`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 115600470, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24893f", "FUZZ": "js"}, "length": 273, "lines": 8, "position": 2367, "redirectlocation": "https://suarapipa.com/js/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/js", "words": 15}`; status_code=301; length=273; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-B46C39`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-85921E - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/mc`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 116287574, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248a53", "FUZZ": "mc"}, "length": 273, "lines": 8, "position": 2643, "redirectlocation": "https://suarapipa.com/mc/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/mc", "words": 15}`; status_code=301; length=273; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-A9A758`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-3D69B9 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/misc`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 130729521, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248a94", "FUZZ": "misc"}, "length": 275, "lines": 8, "position": 2708, "redirectlocation": "https://suarapipa.com/misc/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/misc", "words": 15}`; status_code=301; length=275; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-5F5B52`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-247CF7 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/old`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 132973617, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248b63", "FUZZ": "old"}, "length": 274, "lines": 8, "position": 2915, "redirectlocation": "https://suarapipa.com/old/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/old", "words": 15}`; status_code=301; length=274; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-32A77C`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-933E82 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/pdf`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 98797081, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248bfc", "FUZZ": "pdf"}, "length": 274, "lines": 8, "position": 3068, "redirectlocation": "https://suarapipa.com/pdf/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/pdf", "words": 15}`; status_code=301; length=274; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-12C1B5`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-284BB3 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Informational
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/phpMyAdmin`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 124622779, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248c26", "FUZZ": "phpMyAdmin"}, "length": 281, "lines": 8, "position": 3110, "redirectlocation": "https://suarapipa.com/phpMyAdmin/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/phpMyAdmin", "words": 15}`; status_code=301; length=281; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-589EA3`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `manual_review_required`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-AA4795 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Low
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/pma`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 116651064, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248c6b", "FUZZ": "pma"}, "length": 274, "lines": 8, "position": 3179, "redirectlocation": "https://suarapipa.com/pma/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/pma", "words": 15}`; status_code=301; length=274; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-89AF5C`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-DB4E4B - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Low
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/radmind-1`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=UTF-8", "duration": 541442381, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248d62", "FUZZ": "radmind-1"}, "length": 121015, "lines": 1502, "position": 3426, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 200, "url": "https://suarapipa.com/radmind-1", "words": 62786}`; status_code=200; length=121015; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-ACD0FF`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-08B561 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Medium
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/server-info`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 113195037, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248e99", "FUZZ": "server-info"}, "length": 421, "lines": 13, "position": 3737, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 401, "url": "https://suarapipa.com/server-info", "words": 37}`; status_code=401; length=421; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-E0905D`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-E03F49 - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Medium
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/server-status`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 128695139, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248e9a", "FUZZ": "server-status"}, "length": 421, "lines": 13, "position": 3738, "redirectlocation": "", "resultfile": "", "scraper": {}, "status": 401, "url": "https://suarapipa.com/server-status", "words": 37}`; status_code=401; length=421; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-C3747D`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-0384AD - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Low
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/sms`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 562218425, "host": "suarapipa.com", "input": {"FFUFHASH": "7a248f22", "FUZZ": "sms"}, "length": 274, "lines": 8, "position": 3874, "redirectlocation": "https://suarapipa.com/sms/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/sms", "words": 15}`; status_code=301; length=274; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-FA19BE`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-7DAF1B - Exposed Directory or File (directory_discovery)

- **Kategori:** `directory_discovery` / `Exposed Directory or File`; **severity scanner:** Low
- **Scanner:** `ffuf`; **endpoint:** `https://suarapipa.com/webmail`; **parameter:** `-`
- **Raw evidence:** `{"content-type": "text/html; charset=iso-8859-1", "duration": 128037647, "host": "suarapipa.com", "input": {"FFUFHASH": "7a24811ae", "FUZZ": "webmail"}, "length": 278, "lines": 8, "position": 4526, "redirectlocation": "https://suarapipa.com/webmail/", "resultfile": "", "scraper": {}, "status": 301, "url": "https://suarapipa.com/webmail", "words": 15}`; status_code=301; length=278; raw response body captured=False; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; raw_response_headers; soft_404_baseline`
- **Provenance:** telemetri `PLACEHOLDER_DEFAULT` (sumber `placeholder_default`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-D4C1ED`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_body; raw_response_headers; soft_404_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 3.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-C6200D - Sql Injection (sql_injection)

- **Kategori:** `sql_injection` / `Sql Injection`; **severity scanner:** High
- **Scanner:** `loxs`; **endpoint:** `https://suarapipa.com`; **parameter:** `email`
- **Raw evidence:** `[VULN] SQL Injection https://suarapipa.com (param=email; payload="'")`; status_code=-; length=-; raw response body captured=False; raw response headers captured=False; raw request captured=False
- **Evidence yang hilang:** `raw_request; raw_response_body; raw_response_headers; soft_404_baseline; differential_proof`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-AF5BFE`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_request; raw_response_body; raw_response_headers; soft_404_baseline; differential_proof`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: NOT_COMPARABLE: loxs finding is https://suarapipa.com param=email (form/body-style adapter check); sqlmap.txt tested 3 GET endpoints index.php?fuseaction=... and no email parameter. Zero SQLMap findin
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 7.5 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-B6B5FE - Missing Security Headers (missing_security_headers)

- **Kategori:** `missing_security_headers` / `Missing Security Headers`; **severity scanner:** Informational
- **Scanner:** `heuristic-core`; **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_headers`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-614188`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_headers`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 1.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-33CF72 - Clickjacking Vulnerability (clickjacking)

- **Kategori:** `clickjacking` / `Clickjacking Vulnerability`; **severity scanner:** Medium
- **Scanner:** `heuristic-core`; **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_headers`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-6B2FB9`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_headers`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 1.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-EE9CEC - Unrestricted Request Baseline (No Aggressive Throttling) (rate_limiting)

- **Kategori:** `rate_limiting` / `Unrestricted Request Baseline (No Aggressive Throttling)`; **severity scanner:** Informational
- **Scanner:** `heuristic-core`; **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=True; raw request captured=True
- **Evidence yang hilang:** `raw_rate_limit_responses; sensitive_endpoint_baseline`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-F4FF7C`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_rate_limit_responses; sensitive_endpoint_baseline`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 1.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-C8BA65 - Insecure Cookie Attributes (cookie_security)

- **Kategori:** `cookie_security` / `Insecure Cookie Attributes`; **severity scanner:** Low
- **Scanner:** `heuristic-core`; **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=True; raw request captured=True
- **Evidence yang hilang:** `raw_set_cookie_header`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-93C6D8`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_set_cookie_header`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 1.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-577351 - Potential XXE Vulnerability (xxe_potential)

- **Kategori:** `xxe_potential` / `Potential XXE Vulnerability`; **severity scanner:** Informational
- **Scanner:** `heuristic-core`; **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=True; raw request captured=True
- **Evidence yang hilang:** `xml_endpoint_proof; xxe_payload; oob_or_error_evidence`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-2176C2`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `xml_endpoint_proof; xxe_payload; oob_or_error_evidence`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 1.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-D75479 - Missing Strict-Transport-Security (HSTS) (missing_hsts_header)

- **Kategori:** `missing_hsts_header` / `Missing Strict-Transport-Security (HSTS)`; **severity scanner:** Medium
- **Scanner:** `vulncore` (raw source `VulnCore-Module-A02:2021`); **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_headers`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-10C33B`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_headers`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.3 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-0274C1 - Sensitive Cookie Missing 'Secure' Flag (cookie_missing_secure)

- **Kategori:** `cookie_missing_secure` / `Sensitive Cookie Missing 'Secure' Flag`; **severity scanner:** Medium
- **Scanner:** `vulncore` (raw source `VulnCore-Module-A02:2021`); **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=True; raw request captured=True
- **Evidence yang hilang:** `raw_set_cookie_header`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-DCC348`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_set_cookie_header`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 5.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-84FC60 - Reflected Input Parameter (Potential XSS) (reflected_xss_potential)

- **Kategori:** `reflected_xss_potential` / `Reflected Input Parameter (Potential XSS)`; **severity scanner:** Medium
- **Scanner:** `vulncore` (raw source `VulnCore-Module-A03:2021`); **endpoint:** `https://fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=False; raw response headers captured=True; raw request captured=True
- **Evidence yang hilang:** `raw_response_body; payload; reflection_context`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=``; canonical=``; dedup=`UNIQUE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_body; payload; reflection_context`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 6.1 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-6B1448 - Predictable Sequential Resource Identifier (predictable_resource_id)

- **Kategori:** `predictable_resource_id` / `Predictable Sequential Resource Identifier`; **severity scanner:** Low
- **Scanner:** `vulncore` (raw source `VulnCore-Module-A04:2021`); **endpoint:** `http://smpbptahfidzattaubah.sch.id/read/333/day-21-tolak-ukur-keberhasilan-ramadhan`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=True; raw request captured=True
- **Evidence yang hilang:** `unauthorized_access_proof; baseline_authorized_response`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-6D6892`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `unauthorized_access_proof; baseline_authorized_response`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 4.3 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-598504 - Detailed Technology Version Disclosure in Server (technology_version_disclosure)

- **Kategori:** `technology_version_disclosure` / `Detailed Technology Version Disclosure in Server`; **severity scanner:** Low
- **Scanner:** `vulncore` (raw source `VulnCore-Module-A06:2021`); **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=False; raw request captured=True
- **Evidence yang hilang:** `raw_response_headers`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-536BCD`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_headers`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 4.3 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-03A1B6 - Session Cookie Missing 'HttpOnly' Flag (cookie_missing_httponly)

- **Kategori:** `cookie_missing_httponly` / `Session Cookie Missing 'HttpOnly' Flag`; **severity scanner:** Medium
- **Scanner:** `vulncore` (raw source `VulnCore-Module-A07:2021`); **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=True; raw response headers captured=True; raw request captured=True
- **Evidence yang hilang:** `raw_set_cookie_header`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-DFE67A`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_set_cookie_header`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 6.0 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

### COR-E3FF05 - Missing Subresource Integrity (SRI) on External Scripts (missing_subresource_integrity)

- **Kategori:** `missing_subresource_integrity` / `Missing Subresource Integrity (SRI) on External Scripts`; **severity scanner:** Low
- **Scanner:** `vulncore` (raw source `VulnCore-Module-A08:2021`); **endpoint:** `https://suarapipa.com`; **parameter:** `-`
- **Raw evidence:** ``; status_code=-; length=-; raw response body captured=False; raw response headers captured=True; raw request captured=True
- **Evidence yang hilang:** `raw_response_body`
- **Provenance:** telemetri `HEURISTIC_PROFILE` (sumber `caido_profile:heuristic`); original_scan=`57a83320-32a6-4375-9338-8aad5a2a303c`; canonical=`COR-2DC23F`; dedup=`CROSS_SCAN_FINGERPRINT_CANDIDATE`; manual_ground_truth=`UNVERIFIED_NO_MANUAL_LABEL`; independently_verified=`NO`
- **Metode validasi:** engine validasi deterministik berbasis bukti; state operasional `unvalidated`; missing evidence `raw_response_body`; OWASP mapping adalah AI-assisted dan `is_validation=false`; sqlmap comparability: 
- **OWASP WSTG:** `NOT_AVAILABLE`; **ASVS:** `NOT_AVAILABLE`; **CWE:** `NOT_AVAILABLE` (tidak diturunkan)
- **CVSS:** 4.2 (nilai scanner; bukan bukti tervalidasi)
- **Reviewer A:** `PENDING_NOT_ASSIGNED`; **Reviewer B:** `PENDING_NOT_ASSIGNED`; **Adjudikasi:** `PENDING`
- **Final status:** `INCONCLUSIVE`

## 5. Pernyataan Non-Klaim

- 44 temuan bukan 44 kerentanan terkonfirmasi; 44/44 `INCONCLUSIVE` bukan berarti 44 false positive.
- Tidak ada temuan yang dipromosikan ke `CONFIRMED`, `LIKELY`, atau `REJECTED` berdasarkan severity, nama scanner, payload, confidence, atau prediksi RF.
- Status `manual_review_required`, `unvalidated`, dan `validation_error` adalah status operasional engine, bukan label validasi dan bukan ground truth.
- WSTG/ASVS/CWE tidak tersedia dan tidak dikarang; pemetaan OWASP A0x dari scanner/AI bukan bukti validasi.

---

## Addendum - Pembaruan Terkontrol 31 Desember 2026 (Label AUTHOR-PROVIDED)

- Snapshot audit 30 Desember 2026 di atas **tidak diubah**: 44/44 `INCONCLUSIVE`, 0 label di worksheet historis, Reviewer A/B/adjudikasi `PENDING_NOT_ASSIGNED`, WSTG/ASVS/CWE `NOT_AVAILABLE`.
- Pada 31 Desember 2026 pemilik proyek memberikan label manual untuk **17 temuan non-Informational**: 10 `TRUE_POSITIVE`, 7 `FALSE_POSITIVE` (kode asli `BLOCKED`/`OOS`/`IC` direkam apa adanya di `reviewer_notes`; `COR-598504` ber-severity Low meskipun pemilik memberi catatan "TP (Informational)").
- **27 temuan Informational tidak dilabeli** (`INFORMATIONAL_NOT_LABELED`) karena tidak memengaruhi evaluasi TP/FP.
- Label dicatat terpisah di `docs/verifikasi_manual_temuan_live_v7_LABELED_2026-12-31.csv`; ringkasan `docs/development/phase5-human-ground-truth-labels-2026-12-31.md`; data mesin `docs/development/phase5-human-ground-truth-labels-2026-12-31.json`.
- **Status label:** `PARTIAL_SINGLE_REVIEWER_LABELS - REVIEWER B / ADJUDICATION PENDING`; `reviewer_identity=AUTHOR-PROVIDED` (nama/kredensial tidak dicantumkan); tanggal review 2026-12-31; tidak ada bukti HTTP mentah yang disertakan; Reviewer B dan adjudikasi `PENDING`.
- Label ini **tidak mengubah** status validasi engine (44/44 `INCONCLUSIVE`), status ground truth dua-reviewer (`human_ground_truth.status=NOT_AVAILABLE`, worksheet 0 label), maupun dataset HTTP Phase 10 (`NOT_AVAILABLE`, `metrics: null`).

