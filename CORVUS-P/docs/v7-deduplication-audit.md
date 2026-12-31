# Audit Deduplikasi v7

Tanggal: 2026-12-30
Objek: `findings.json` v7 (`A11AFD35...972F`, 44 temuan), `ffuf.json` v7 (`D8069B9E...1C22`, 33 hasil), dan scan sebelumnya `scan_57a83320-32a6-4375-9338-8aad5a2a303c` (`D40D699E...822A`, 44 temuan).

## 1. Fakta kunci

| Fakta | Nilai |
|---|---|
| Temuan final v7 | 44 |
| `is_duplicate=True` (legacy) | 43 |
| `is_duplicate=False` (legacy) | 1 (`COR-84FC60`) |
| Hash legacy unik di dalam 44 final | 44 (tidak ada duplikat internal) |
| Cocok hash dengan scan sebelumnya | 43 |
| Hash baru (tidak ada di scan sebelumnya) | 1 (`COR-84FC60`) |
| Raw findings yang dievaluasi RF (log) | 47 |
| Hasil FFuf mentah | 33 path |
| Temuan final source `ffuf` | 31 |

**Kesimpulan:** 43 bukan "43 duplikat dalam satu scan". Itu penanda cross-scan bahwa fingerprint sudah pernah terlihat pada scan sebelumnya. Di dalam output final v7 tidak ada dua temuan dengan hash yang sama.

## 2. Semantik legacy `is_duplicate`

`backend/utils/normalizer.py`:

- Hash fingerprint legacy: `sha256(endpoint.rstrip("/").lower() + "|" + vuln_type + "|" + parameter.lower())`, dengan normalisasi tipe (mis. `security_header`/`missing_header` → `missing_security_headers`, `directory_discovery`, `cookie_security`, dll.).
- Dalam `deduplicate`:
  - Jika hash sudah ada di `unique_findings` (duplikat dalam run yang sama): temuan digabung ke kanonik; **tidak** menandai `is_duplicate=True` pada kanonik, dan tidak menyimpan daftar ID yang diserap.
  - Jika hash ada di DB `VulnerabilityFingerprint` dan `fingerprint.last_seen_scan_id != scan_id`: set `is_duplicate=True`, `original_scan_id=fingerprint.first_seen_scan_id`.
- Jadi nama field menyesatkan: `is_duplicate` berarti "pernah terlihat di scan lain", bukan "duplikat dalam hasil ini".

Bukti scan sebelumnya:

- `scan_57a83320-.../findings.json` berisi 44 temuan; semuanya `is_duplicate=False` dan tidak memiliki `original_scan_id`.
- 43 hash legacy v7 cocok dengan 43 hash di scan sebelumnya. `COR-84FC60` (`reflected_xss_potential` di `fonts.googleapis.com`) tidak ada di scan sebelumnya.
- Kode `original_scan_id` pada 43 temuan v7 menunjuk `57a83320-32a6-4375-9338-8aad5a2a303c`.
- Database lokal saat audit tidak berisi scan/fingerprint (artefak diarsipkan eksternal), sehingga verifikasi dilakukan lewat `findings.json` arsip dan perhitungan ulang hash, bukan query DB kosong.

## 3. Rekonsiliasi 47 raw → 44 final

Log v7 (`logs.txt` baris 78): `[cs-engine] Random Forest evaluated 47 findings successfully.` Final `findings.json` berisi 44. Komposisi yang dapat direkonstruksi:

| Kelompok | Raw | Setelah dedup | Penjelasan |
|---|---:|---:|---|
| FFuf | 33 | 31 | 2 varian redirect melebur (lihat §4) |
| Heuristic security audit (`source=None` / core) | 5 | 5 | `COR-B6B5FE`, `COR-33CF72`, `COR-EE9CEC`, `COR-C8BA65`, `COR-577351` |
| VulnCore Modular (`VulnCore-Module-A02..A08`) | 8 | 7 | 1 temuan A05 `missing_security_headers` melebur ke `COR-B6B5FE` |
| Loxs | 1 | 1 | `COR-C6200D` |
| **Total** | **47** | **44** | 3 temuan diserap sebagai duplikat |

Bukti penggabungan VulnCore A05:

- `findings.json` hanya memuat 7 temuan dengan source `VulnCore-Module-*` (A02×2, A03, A04, A06, A07, A08), padahal manifest/tool output menyatakan "8 Modul OWASP Terdeteksi".
- `COR-B6B5FE` (`missing_security_headers`, endpoint `https://suarapipa.com`) ber-source `None` (temuan heuristic-core), tetapi `tools_detected=['vulncore-module-a05:2021']`, `consensus_count=1`. Ini menunjukkan temuan VulnCore A05 digabung ke kanonik core dengan hash yang sama; tidak ada temuan A05 terpisah dengan source VulnCore.
- Log AI-BRAIN menunjukkan 25 percobaan validasi berurutan pada raw findings; di antaranya `/cgi-bin/` dan `/cgi-bin` keduanya muncul (baris 98–101), konsisten dengan raw 47 sebelum dedup.

Catatan: raw 47 tidak tersimpan sebagai file JSON; rekonstruksi ini bersandar pada log, `tools_detected`, dan distribusi source final. Tidak ada klaim bahwa urutan/ID raw tertentu dapat dipulihkan sepenuhnya.

## 4. FFuf 33 path → 31 temuan

`ffuf.json` memuat 33 `results`. Rekonsiliasi per path ada di `output/work_files/v7-ffuf-path-reconciliation.csv`; ringkas:

| Raw FFuf path | Status | Disposisi | Kanonik |
|---|---:|---|---|
| `/cgi-bin/` | 403 | MAPPED | `COR-486FB8` (`https://suarapipa.com/cgi-bin/`) |
| `/cgi-bin` | 301 → `/cgi-bin/` | COLLAPSED_DUPLICATE | `COR-486FB8` |
| `/phpMyAdmin` | 301 → `/phpMyAdmin/` | MAPPED | `COR-284BB3` (`https://suarapipa.com/phpMyAdmin`) |
| `/phpmyadmin` | 301 → `/phpmyadmin/` | COLLAPSED_DUPLICATE | `COR-284BB3` |

Penyebab: hash legacy menormalisasi endpoint dengan `rstrip("/").lower()`, sehingga `/cgi-bin` dan `/cgi-bin/` menjadi kunci sama, dan `/phpmyadmin` vs `/phpMyAdmin` menjadi kunci sama. 31 path lainnya dipetakan 1:1 ke 31 temuan FFuf.

Implikasi: dua "jalur hilang" bukan temuan independen yang dibuang tanpa alasan; keduanya varian trailing-slash/kapitalisasi dari path yang sudah terwakili. Namun normalisasi ini juga berpotensi menggabungkan temuan yang secara HTTP berbeda (301 vs 403, atau case-sensitive path di server lain). `COR-284BB3` tercatat sebagai HTTP 301, bukan 200.

## 5. Koreksi semantik yang diterapkan di kode

`Normalizer.deduplicate` sekarang memisahkan field:

| Field | Arti |
|---|---|
| `is_duplicate` | `True` hanya untuk kanonik yang menyerap ≥1 duplikat **dalam run yang sama**; default `False`. |
| `duplicate_candidate` | `True` bila fingerprint cocok dengan scan sebelumnya (cross-scan), belum tentu bukti yang sama. |
| `duplicate_group_id` | ID grup untuk duplikat dalam run, mis. `DUP-<hash12>`; `None` bila tidak ada. |
| `canonical_finding_id` | ID temuan kanonik dalam run untuk temuan yang diserap; untuk kanonik berisi `id` sendiri. Untuk cross-scan candidate, `None` (tidak ada bukti identitas temuan sebelumnya). |
| `canonical_scan_id` | Scan asal fingerprint untuk cross-scan candidate (dipisah dari `canonical_finding_id`). |
| `deduplication_status` | `UNIQUE`, `CROSS_SCAN_CANDIDATE`, atau `CANONICAL_WITH_DUPLICATES`. |
| `duplicate_group_size` | Jumlah anggota grup termasuk kanonik. |
| `duplicate_source_ids` | ID temuan yang diserap ke kanonik. |

Aturan: `is_duplicate`, `duplicate_candidate`, dan `canonical_finding_id` tidak saling menggantikan. Temuan cross-scan tidak otomatis dianggap duplikat identik tanpa perbandingan bukti/identitas.

## 6. Tampilan di rekonsiliasi v7

- `analysis_is_duplicate_legacy`: nilai asli `is_duplicate` dari `findings.json` (`true` 43, `false` 1).
- `analysis_duplicate_candidate`: hasil pembandingan hash dengan scan sebelumnya (`true` 43, `false` 1).
- `analysis_canonical_scan_id`: `57a83320-...` untuk 43 kandidat.
- `analysis_canonical_finding_id`: ID temuan padanan di scan sebelumnya (bila ada).
- `analysis_deduplication_status`: `CROSS_SCAN_FINGERPRINT_CANDIDATE` (43) / `UNIQUE` (1).
- `analysis_raw_dedup_absorbed`: menjelaskan 3 temuan yang diserap dari raw 47 (`COR-486FB8`, `COR-284BB3`, `COR-B6B5FE`).
- `analysis_duplicate_group_id` kosong karena tidak ada duplikat di dalam 44 final.

Semua field asli (`is_duplicate`, `original_scan_id`) tetap dipertahankan di CSV rekonsiliasi dan arsip tidak diubah.
