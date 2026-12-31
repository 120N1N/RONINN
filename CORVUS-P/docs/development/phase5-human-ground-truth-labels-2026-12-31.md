# Phase 5 - Label Ground Truth 17 Temuan Live v7 (31 Desember 2026)

**Status:** `PARTIAL SINGLE-REVIEWER LABELS - REVIEWER B / ADJUDIKASI PENDING`
**Sumber label:** pesan pemilik proyek, 31 Desember 2026 (`AUTHOR-PROVIDED`; nama/kredensial tidak dicantumkan dan tidak dikarang).
**Dilingkupi:** 17 temuan non-Informational dari 44 temuan live v7. 27 temuan Informational tidak dilabeli (tidak masuk TP/FP karena tidak memengaruhi evaluasi TP/FP).

## 1. Ringkasan

| Item | Nilai |
|---|---|
| Total temuan live v7 | 44 |
| Temuan dilabeli | 17 |
| `TRUE_POSITIVE` | 10 |
| `FALSE_POSITIVE` | 7 |
| Tidak dilabeli (Informational) | 27 |
| Reviewer | `AUTHOR-PROVIDED` (satu peninjau; identitas belum dicantumkan) |
| Tanggal review | 2026-12-31 |
| Reviewer B | `PENDING_NOT_ASSIGNED` |
| Adjudikasi | `PENDING` |
| Bukti mentah (raw request/response/diferensial) | Tidak tersedia; tidak ditambahkan oleh asisten |

## 2. Daftar Label

| Finding ID | Severity | Scanner | Jenis | Endpoint / Parameter | Label | Catatan reviewer |
|---|---|---|---|---|---|---|
| `COR-20ECFC` | Low | ffuf | directory_discovery | `/.well-known/acme-challenge` / `https://suarapipa.com/.well-known/acme-challenge` | `FALSE_POSITIVE` | IC |
| `COR-AA4795` | Low | ffuf | directory_discovery | `/pma` / `https://suarapipa.com/pma` | `TRUE_POSITIVE` | TP |
| `COR-DB4E4B` | Low | ffuf | directory_discovery | `/radmind-1` / `https://suarapipa.com/radmind-1` | `FALSE_POSITIVE` | IC |
| `COR-08B561` | Medium | ffuf | directory_discovery | `/server-info` / `https://suarapipa.com/server-info` | `TRUE_POSITIVE` | TP |
| `COR-E03F49` | Medium | ffuf | directory_discovery | `/server-status` / `https://suarapipa.com/server-status` | `TRUE_POSITIVE` | TP |
| `COR-0384AD` | Low | ffuf | directory_discovery | `/sms` / `https://suarapipa.com/sms` | `FALSE_POSITIVE` | IC |
| `COR-7DAF1B` | Low | ffuf | directory_discovery | `/webmail` / `https://suarapipa.com/webmail` | `TRUE_POSITIVE` | TP |
| `COR-C6200D` | High | loxs | sql_injection | `` / `https://suarapipa.com` | `FALSE_POSITIVE` | BLOCKED |
| `COR-33CF72` | Medium | heuristic-core | clickjacking | `` / `https://suarapipa.com` | `TRUE_POSITIVE` | TP |
| `COR-C8BA65` | Low | heuristic-core | cookie_security | `` / `https://suarapipa.com` | `TRUE_POSITIVE` | TP |
| `COR-D75479` | Medium | VulnCore | missing_hsts_header | `` / `https://suarapipa.com` | `TRUE_POSITIVE` | TP |
| `COR-0274C1` | Medium | VulnCore | cookie_missing_secure | `` / `https://suarapipa.com` | `TRUE_POSITIVE` | TP |
| `COR-84FC60` | Medium | VulnCore | reflected_xss_potential | `https://fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7` / `https://fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7` | `FALSE_POSITIVE` | OOS |
| `COR-6B1448` | Low | VulnCore | predictable_resource_id | `http://smpbptahfidzattaubah.sch.id/read/333/day-21-tolak-ukur-keberhasilan-ramadhan` / `http://smpbptahfidzattaubah.sch.id/read/333/day-21-tolak-ukur-keberhasilan-ramadhan` | `FALSE_POSITIVE` | OOS |
| `COR-598504` | Low | VulnCore | technology_version_disclosure | `` / `https://suarapipa.com` | `TRUE_POSITIVE` | TP (Informational) |
| `COR-03A1B6` | Medium | VulnCore | cookie_missing_httponly | `` / `https://suarapipa.com` | `TRUE_POSITIVE` | TP |
| `COR-E3FF05` | Low | VulnCore | missing_subresource_integrity | `` / `https://suarapipa.com` | `FALSE_POSITIVE` | IC |

Catatan: `COR-598504` ber-severity **Low** di audit (VulnCore, technology version disclosure), diberi label `TRUE_POSITIVE` dengan catatan `TP (Informational)` sesuai pesan pemilik. Kode `BLOCKED`, `OOS`, `IC` direkam apa adanya di `reviewer_notes`; sesuai keputusan pemilik ketujuhnya dicatat sebagai `FALSE_POSITIVE`.

## 3. Distribusi

| Kelompok | TP | FP | Total |
|---|---:|---:|---:|
| High | 0 | 1 | 1 |
| Medium | 6 | 1 | 7 |
| Low | 4 | 5 | 9 |
| **Total** | **10** | **7** | **17** |

| Scanner | TP | FP | Total |
|---|---:|---:|---:|
| ffuf | 4 | 3 | 7 |
| VulnCore | 4 | 3 | 7 |
| heuristic-core | 2 | 0 | 2 |
| loxs | 0 | 1 | 1 |

## 4. File dan Hash

| File | SHA-256 | Ukuran (B) | Status |
|---|---|---:|---|
| `docs/verifikasi_manual_temuan_live_v7_LABELED_2026-12-31.csv` (baru, 44 baris; 17 berlabel) | `90D0BE9E7B68ABE5F963F49FE6537587015E83A9CEC1BF9C9D5B7E21968FEA5B` | 9815 | Dibuat |
| `docs/development/phase5-human-ground-truth-labels-2026-12-31.json` | `F9D9BD93B1372BD93E5893D7431029F382F30DDCE35C88055E9572E6728A2744` | 6451 | Dibuat |
| `docs/verifikasi_manual_temuan_live_v7_TEMPLATE_2026-12-30.csv` | `45346D646EA3DD3768B36D4B001C7275331FB4B6ED2C53D289C710CF7EE07387` | 8427 | Tidak diubah |
| `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` (worksheet historis immutable) | `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D` | 16322 | Tidak diubah |

## 5. Batas dan Non-Klaim

- Ini **label satu peninjau** (`AUTHOR-PROVIDED`); belum ada Reviewer B independen, belum ada adjudikasi, dan kesepakatan antar-peninjau (persentase/Cohen's kappa) tidak dihitung.
- Kolom `reproduction_result`, `request_evidence`, `response_evidence` tidak diisi karena tidak ada bukti mentah baru yang disertakan; asisten tidak mengarang bukti.
- Label ini **tidak mengubah** status validasi engine CORVUS untuk 44 temuan (tetap `INCONCLUSIVE` berdasarkan bukti yang tersimpan) dan tidak mengubah snapshot Phase 5 30 Desember 2026 (`canonical-metrics-2026-12-30.json`, laporan penutupan, paket, QA, manifest).
- Belum ada metrik HTTP yang dihitung dari label ini; dataset Phase 10 (`human_labeled_http_findings.csv`) tetap tidak ada (`NOT_AVAILABLE`, `metrics: null`).
- Label `FALSE_POSITIVE` dengan kode `BLOCKED`/`OOS`/`IC` adalah keputusan pemilik proyek; kode tersebut tidak boleh ditafsirkan ulang sebagai bukti tambahan di luar pernyataan pemilik.

