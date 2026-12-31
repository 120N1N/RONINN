# Ground Truth Dataset Readiness

**Tanggal:** 2026-12-31  
**Sumber angka:** `docs/development/historical_44_findings_evidence_enrichment.json`, `docs/development/phase5-human-ground-truth-labels-2026-12-31.json`, audit resmi.

## 1. Gerbang kesiapan (dilaporkan terpisah)

| Gerbang | Status | Bukti / alasan |
|---|---|---|
`EVIDENCE_COLLECTION_COMPLETE` | **NO** | 0/44 findings historis punya raw HTTP request/response/header/body/baseline/diferensial. Hanya metadata scanner + log tool yang tersedia. |
`EVIDENCE_COMPLETENESS_ASSESSED` | **YES** | 44/44 dinilai dengan registry per kategori: 44 `NOT_CAPTURED_BY_SOURCE` (0 `COMPLETE`, 0 `PARTIAL`). |
`HUMAN_GROUND_TRUTH_COMPLETE` | **NO** | 17 label `AUTHOR-PROVIDED` single-reviewer (10 TP / 7 FP) untuk 17 finding; 27 unlabeled; Reviewer B `PENDING_NOT_ASSIGNED`; adjudikasi `PENDING`. |
`HTTP_DATASET_READY` | **NO** | Tidak ada dataset HTTP berlabel ganda yang tervalidasi; raw HTTP tidak tersedia. |
`FALSE_POSITIVE_EVALUATION_READY` | **NO** | Ground truth independen dan bukti raw belum cukup untuk evaluasi false positive yang sah. |

**Catatan:** `EVIDENCE_COMPLETENESS_ASSESSED = YES` tidak berarti koleksi lengkap atau ground truth siap. Empat gerbang lain tetap NO.

## 2. Ringkasan angka

| Metrik | Nilai |
|---|---:|
| Total findings historis | 44 |
| Ground truth `CONFIRMED` | 0 |
| Ground truth `INCONCLUSIVE` | 44 |
| Completeness `NOT_CAPTURED_BY_SOURCE` | 44 |
| Raw HTTP request captured | 0 |
| Raw HTTP response headers captured | 0 |
| Raw HTTP response body captured | 0 |
| Label single-reviewer (konteks) | 17 |
| Reviewer B tersedia | 0 |
| Adjudikasi selesai | 0 |

## 3. Sebaran kategori 44 findings

| Kategori | Jumlah |
|---|---:|
`directory_discovery` (ffuf) | 31 |
`reflected_xss_potential` | 1 |
`predictable_resource_id` | 1 |
`cookie_missing_secure` | 1 |
`missing_subresource_integrity` | 1 |
`cookie_missing_httponly` | 1 |
`technology_version_disclosure` | 1 |
`missing_hsts_header` | 1 |
`clickjacking` | 1 |
`missing_security_headers` | 1 |
`sql_injection` (`COR-C6200D`) | 1 |
`xxe_potential` | 1 |
`cookie_security` | 1 |
`rate_limiting` | 1 |

## 4. Verdict resmi vs recovery vs label

| Artefak | Nilai | Sifat |
|---|---|---|
Verdict audit resmi 17 findings | TP 6, FP 0, IC 8, OOS 2, BLOCKED 1 | final untuk audit tersebut |
Recovery 17 findings `suarapipa.com` | `FOUND 3 / PARTIAL 11` | recovery evidence, bukan perubahan verdict |
Label Phase 5 | 17 `AUTHOR-PROVIDED`: 10 TRUE_POSITIVE, 7 FALSE_POSITIVE; 27 unlabeled | single-reviewer, bukan ground truth |
Enrichment 44 findings | 44 `INCONCLUSIVE` | konservatif; tidak ada yang dipromosikan |

## 5. Yang dibutuhkan agar gerbang terbuka

1. **Izin tertulis** untuk koleksi tambahan (active scan) atau gunakan lab lokal berizin.
2. **Capture raw HTTP** (request, response headers, body, baseline soft-404, differential proof) per finding, disimpan immutable dengan SHA-256.
3. **Reviewer kedua independen** untuk 44 findings (atau minimal populasi yang ditargetkan), lalu adjudikasi bila beda.
4. **Reviewer B tidak boleh** direkrut dari akun yang sama; jangan membuat label sintetis.
5. Untuk `COR-C6200D`: perlu bukti SQLi diferensial nyata atau nyatakan `REJECTED`/`INCONCLUSIVE` berdasarkan bukti; signature Loxs saja tidak cukup.

## 6. Kesimpulan

Dataset ground truth HTTP **belum siap**. Implementasi engine memungkinkan koleksi, completeness, review, dan adjudikasi dilakukan dengan benar saat bukti dan reviewer tersedia, tetapi tidak menciptakan bukti atau reviewer yang tidak ada.
