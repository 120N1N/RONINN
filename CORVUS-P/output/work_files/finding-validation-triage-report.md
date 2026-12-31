# Laporan Triage Validasi Temuan Live v7

Tanggal dibuat: 2026-12-29 19:17 UTC. Sumber: `docs\verifikasi_manual_temuan_live_v7_2026-12-26.csv` (SHA-256 `590DA86C3B4EEACB9EB7F938E1D5AAA8A6356BFB3EEC023B686E2FBE6B8C3A3D`), dibaca **read-only**.

> **Bukan ground truth manual.** Laporan ini adalah triage otomatis berbasis bukti yang tersedia di CSV arsip. Kolom `manual_label`, `manual_notes`, `reviewer`, dan `reviewed_at` pada CSV sumber tidak diisi dan tidak diubah. Tidak ada request jaringan yang dilakukan. Status `INCONCLUSIVE` berarti bukti belum cukup, bukan label FP.

## 1. Ringkasan status validasi

Total temuan: **44** (baris sumber: 44). Target acuan peringatan cakupan: `https://suarapipa.com`.

| Status | Jumlah | Arti |
|---|---:|---|
| `CONFIRMED` | 0 | Bukti mentah/reproduksi langsung memenuhi klaim |
| `LIKELY` | 0 | Bukti kuat sebagian, satu komponen belum lengkap |
| `INCONCLUSIVE` | 44 | Bukti tidak cukup; perlu verifikasi manual |
| `REJECTED` | 0 | Bukti yang ada menentang klaim |

## 2. Distribusi per kategori validasi

| Kategori | CONFIRMED | LIKELY | INCONCLUSIVE | REJECTED | Total |
|---|---:|---:|---:|---:|---:|
| `cookie` | 0 | 0 | 3 | 0 | 3 |
| `directory_discovery` | 0 | 0 | 31 | 0 | 31 |
| `idor` | 0 | 0 | 1 | 0 | 1 |
| `rate_limit` | 0 | 0 | 1 | 0 | 1 |
| `security_headers` | 0 | 0 | 3 | 0 | 3 |
| `sql_injection` | 0 | 0 | 1 | 0 | 1 |
| `sri` | 0 | 0 | 1 | 0 | 1 |
| `tech_disclosure` | 0 | 0 | 1 | 0 | 1 |
| `xss` | 0 | 0 | 1 | 0 | 1 |
| `xxe` | 0 | 0 | 1 | 0 | 1 |

## 3. Distribusi per severity

| Severity | CONFIRMED | LIKELY | INCONCLUSIVE | REJECTED | Total |
|---|---:|---:|---:|---:|---:|
| HIGH | 0 | 0 | 1 | 0 | 1 |
| INFORMATIONAL | 0 | 0 | 27 | 0 | 27 |
| LOW | 0 | 0 | 9 | 0 | 9 |
| MEDIUM | 0 | 0 | 7 | 0 | 7 |

Status validasi tidak sama dengan severity: temuan High tetap High meskipun statusnya `INCONCLUSIVE`, dan temuan Low dapat berstatus `CONFIRMED` bila buktinya lengkap.

## 4. Daftar prioritas verifikasi manual

Urutan ini saran triage, bukan label. Semua baris berstatus `INCONCLUSIVE` menurut bukti arsip.

| # | Finding ID | Nama | Source | Severity | Status | Alasan | Bukti hilang | Cakupan |
|---:|---|---|---|---|---|---|---|---|
| 1 | `COR-C6200D` | Sql Injection | loxs | High | `INCONCLUSIVE` | Klaim SQL Injection hanya berupa satu baris output tool tanpa request/response, status, atau bukti diferensial. | raw_request; raw_response_body; raw_response_headers; soft_404_baseline; differential_proof | - |
| 2 | `COR-0274C1` | Sensitive Cookie Missing 'Secure' Flag | VulnCore-Module-A02:2021 | Medium | `INCONCLUSIVE` | Klaim atribut cookie tidak disertai nilai header Set-Cookie mentah. | raw_set_cookie_header | - |
| 3 | `COR-03A1B6` | Session Cookie Missing 'HttpOnly' Flag | VulnCore-Module-A07:2021 | Medium | `INCONCLUSIVE` | Klaim atribut cookie tidak disertai nilai header Set-Cookie mentah. | raw_set_cookie_header | - |
| 4 | `COR-08B561` | Exposed Directory or File | ffuf | Medium | `INCONCLUSIVE` | HTTP 401: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 5 | `COR-33CF72` | Clickjacking Vulnerability | (none/heuristic) | Medium | `INCONCLUSIVE` | Klaim header keamanan/hilangnya header tidak disertai dump header respons mentah; deskripsi scanner saja tidak cukup. | raw_response_headers | - |
| 6 | `COR-84FC60` | Reflected Input Parameter (Potential XSS) | VulnCore-Module-A03:2021 | Medium | `INCONCLUSIVE` | Klaim XSS tidak menyertakan payload uji dan konteks refleksi. | raw_response_body; payload; reflection_context | DI LUAR TARGET |
| 7 | `COR-D75479` | Missing Strict-Transport-Security (HSTS) | VulnCore-Module-A02:2021 | Medium | `INCONCLUSIVE` | Klaim header keamanan/hilangnya header tidak disertai dump header respons mentah; deskripsi scanner saja tidak cukup. | raw_response_headers | - |
| 8 | `COR-E03F49` | Exposed Directory or File | ffuf | Medium | `INCONCLUSIVE` | HTTP 401: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 9 | `COR-0384AD` | Exposed Directory or File | ffuf | Low | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 10 | `COR-20ECFC` | Exposed Directory or File | ffuf | Low | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 11 | `COR-598504` | Detailed Technology Version Disclosure in Server | VulnCore-Module-A06:2021 | Low | `INCONCLUSIVE` | Klaim kebocoran versi/banner tidak disertai header respons mentah. | raw_response_headers | - |
| 12 | `COR-6B1448` | Predictable Sequential Resource Identifier | VulnCore-Module-A04:2021 | Low | `INCONCLUSIVE` | Klaim IDOR/BOLA/enumerasi hanya berdasarkan pola URL/identifier; tidak ada bukti akses tanpa otorisasi (dua identitas, akses objek pengguna lain, atau data terekspos). | unauthorized_access_proof; baseline_authorized_response | DI LUAR TARGET |
| 13 | `COR-7DAF1B` | Exposed Directory or File | ffuf | Low | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 14 | `COR-AA4795` | Exposed Directory or File | ffuf | Low | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 15 | `COR-C8BA65` | Insecure Cookie Attributes | (none/heuristic) | Low | `INCONCLUSIVE` | Klaim atribut cookie tidak disertai nilai header Set-Cookie mentah. | raw_set_cookie_header | - |
| 16 | `COR-DB4E4B` | Exposed Directory or File | ffuf | Low | `INCONCLUSIVE` | HTTP 200 tanpa body mentah; tidak dapat dibedakan dari soft-404 atau halaman generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 17 | `COR-E3FF05` | Missing Subresource Integrity (SRI) on External Scripts | VulnCore-Module-A08:2021 | Low | `INCONCLUSIVE` | Klaim SRI tidak disertai HTML mentah yang memuat tag script eksternal. | raw_response_body | - |
| 18 | `COR-10651C` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 19 | `COR-216D6D` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 20 | `COR-247CF7` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 21 | `COR-27A3C1` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 22 | `COR-27AE1B` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 403: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 23 | `COR-284BB3` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 24 | `COR-3258F8` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 403: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 25 | `COR-3310F2` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 26 | `COR-34B966` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 403: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 27 | `COR-3D69B9` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 28 | `COR-486FB8` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 403: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 29 | `COR-4B8E4D` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 200 tanpa body mentah; tidak dapat dibedakan dari soft-404 atau halaman generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 30 | `COR-4D7A10` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 31 | `COR-577351` | Potential XXE Vulnerability | (none/heuristic) | Informational | `INCONCLUSIVE` | Klaim XXE hanya berupa potensi karena target memiliki form/upload; tidak ada endpoint XML, payload, atau bukti pemrosesan entity. | xml_endpoint_proof; xxe_payload; oob_or_error_evidence | - |
| 32 | `COR-62E60E` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 403: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 33 | `COR-62F3FF` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 34 | `COR-85921E` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 35 | `COR-933E82` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 36 | `COR-AC8764` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 403: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 37 | `COR-B58C43` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 38 | `COR-B6B5FE` | Missing Security Headers | (none/heuristic) | Informational | `INCONCLUSIVE` | Klaim header keamanan/hilangnya header tidak disertai dump header respons mentah; deskripsi scanner saja tidak cukup. | raw_response_headers | - |
| 39 | `COR-BF184E` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 200 tanpa body mentah; tidak dapat dibedakan dari soft-404 atau halaman generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 40 | `COR-C8FE30` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 403: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 41 | `COR-EE18FB` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 42 | `COR-EE9CEC` | Unrestricted Request Baseline (No Aggressive Throttling) | (none/heuristic) | Informational | `INCONCLUSIVE` | Klaim rate limiting tidak disertai bukti respons mentah/uji beban pada endpoint sensitif. | raw_rate_limit_responses; sensitive_endpoint_baseline | - |
| 43 | `COR-FA9BA7` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | Redirect kanonikalisasi trailing-slash (path + '/'); bukan bukti direktori/file terekspos. | raw_response_body; raw_response_headers; soft_404_baseline | - |
| 44 | `COR-FEA304` | Exposed Directory or File | ffuf | Informational | `INCONCLUSIVE` | HTTP 403: akses ditolak/belum terautentikasi. Ini bukan bukti eksposur; baseline soft-404 tidak tersedia untuk membedakan proteksi generik. | raw_response_body; raw_response_headers; soft_404_baseline | - |

## 5. Temuan dengan peringatan cakupan

- `COR-84FC60` (Reflected Input Parameter (Potential XSS)): Endpoint host 'fonts.googleapis.com' berada di luar host target 'suarapipa.com'; periksa relevansi cakupan sebelum verifikasi/pelaporan. Endpoint: `https://fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7`
- `COR-6B1448` (Predictable Sequential Resource Identifier): Endpoint host 'smpbptahfidzattaubah.sch.id' berada di luar host target 'suarapipa.com'; periksa relevansi cakupan sebelum verifikasi/pelaporan. Endpoint: `http://smpbptahfidzattaubah.sch.id/read/333/day-21-tolak-ukur-keberhasilan-ramadhan`

## 6. Korelasi temuan terkait

- `cookie_flags:missing` (2 temuan): `COR-0274C1`, `COR-03A1B6`
- `security_headers:suarapipa.com` (3 temuan): `COR-B6B5FE`, `COR-33CF72`, `COR-D75479`

## 7. Bukti yang perlu dikumpulkan reviewer manusia

1. **SQL Injection `COR-C6200D`**: reproduksi non-destruktif pada parameter `email` (form/endpoint yang benar), simpan request/response normal vs kutip tunggal, bandingkan status/body/waktu; konfirmasi dengan SQLMap bila sesuai cakupan.
2. **Security headers/HSTS/clickjacking**: simpan dump header respons mentah (`curl -sSI`/Burp) untuk `https://suarapipa.com`; catat header yang benar-benar absen.
3. **Cookie `PHPSESSID`**: simpan header `Set-Cookie` mentah dari respons yang menetapkan cookie; periksa flag `Secure`, `HttpOnly`, `SameSite` dari atribut setelah titik-koma.
4. **FFuf 31 jalur**: bandingkan tiap kandidat dengan baseline path acak (status, length, hash body, redirect) dan simpan body/header untuk kandidat 200; jangan menganggap 401/403/301 sebagai eksposur.
5. **Reflected XSS `COR-84FC60`**: endpoint berada di `fonts.googleapis.com` (di luar target); verifikasi cakupan izin sebelum menguji, dan simpan konteks refleksi/DOM untuk payload XSS yang sebenarnya, bukan sekadar canary alfanumerik.
6. **IDOR `COR-6B1448`**: endpoint berada di host lain `smpbptahfidzattaubah.sch.id`; pola ID sekuensial bukan bukti IDOR. Diperlukan uji dua identitas/akses tanpa otorisasi bila host tersebut memang dalam cakupan.
7. **XXE `COR-577351`, rate limit `COR-EE9CEC`, SRI `COR-E3FF05`, version disclosure `COR-598504`**: bersifat heuristik dan membutuhkan bukti tambahan (endpoint XML, uji endpoint sensitif, HTML mentah, header mentah).

## 8. Batasan

- CSV arsip hanya memuat ringkasan bukti; tidak ada body, header, `Set-Cookie`, baseline, atau request/response mentah. Karena itu tidak ada temuan yang dapat di-`CONFIRMED` atau di-`REJECTED` hanya dari CSV ini.
- Status `INCONCLUSIVE` bukan berarti false positive dan tidak boleh dihitung sebagai FP dalam metrik presisi/recall.
- Hitungan status pada laporan ini dihasilkan engine deterministik `backend/core/finding_validation.py`; tidak ada LLM atau model RF yang dipakai untuk menentukan status.
- Untuk menjadi ground truth, reviewer manusia harus mengisi salinan baru CSV dengan bukti yang dilihat, langkah reproduksi, reviewer, dan tanggal.
