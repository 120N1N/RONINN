# Validasi OWASP Top 10 2021 atas 44 Temuan Live v7 CORVUS

**Tanggal:** 30 Desember 2026  
**Status:** **AI-assisted desk review oleh subagent - BUKAN ground truth manual.**  
**Sifat dokumen:** usulan triage/pemetaan kategori OWASP Top 10 2021 berbasis artefak lokal; **bukan verifikasi manual manusia, bukan konfirmasi exploit, dan bukan bukti kerentanan terkonfirmasi.**  
**Metode:** desk review murni membaca berkas (tanpa scan, tanpa request jaringan apa pun, tanpa mengubah artefak scan).

## 1. Identitas artefak yang direview

| Item | Nilai |
|---|---|
| Target scan | `https://suarapipa.com` (mode `core`) |
| Scan ID | `f4c63427-0bd9-492e-a0d2-102a1aab4d5b` |
| Waktu scan (artefak) | 2026-12-26T12:04:10Z s.d. 12:15:55Z (704,957 detik) |
| Sumber utama | `_corvus_evidence_live_suarapipa_v7_2026-12-26/scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b/findings.json` (44 objek temuan) |
| Konteks pendukung | `logs.txt` (135 baris), `manifest.json`, `tools_output/ffuf.json`, `tools_output/loxs.txt` pada folder arsip yang sama |
| Berkas keluaran | `docs/validasi_owasp_top10_v7_2026-12-30.md` (dokumen ini) dan `_owasp_mapping_v7_2026-12-30.csv` (44 baris) |
| Lembar kerja manual | `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` **hanya dibaca, tidak diubah**; kolom `manual_label`, `manual_notes`, `reviewer`, `reviewed_at` tetap kosong |

> **Peringatan.** Dokumen ini dihasilkan oleh subagent AI (analisis AI-assisted) dan **tidak boleh** disebut sebagai verifikasi manual manusia, ground truth, atau bukti kerentanan terkonfirmasi. Tidak ada label TP/FP yang diberikan di sini. Semua pemetaan adalah **usulan triage** yang harus diperiksa reviewer manusia.

## 2. Ringkasan

- **Jumlah temuan:** 44 (unik, sesuai `findings.json`; 43 bertanda `is_duplicate: true` dan 1 `false` pada artefak).
- **Distribusi severity (verbatim dari artefak, belum dikoreksi manual):** Informational 27, Low 9, Medium 7, High 1.
- **Distribusi jenis temuan:** directory_discovery 31, sql_injection 1, missing_security_headers 1, clickjacking 1, rate_limiting 1, cookie_security 1, xxe_potential 1, missing_hsts_header 1, cookie_missing_secure 1, reflected_xss_potential 1, predictable_resource_id 1, technology_version_disclosure 1, cookie_missing_httponly 1, missing_subresource_integrity 1.
- **Distribusi tool/sumber:** ffuf 31, (none/heuristic) 4, VulnCore-Module-A02:2021 2, loxs 1, vulncore-module-a05:2021 1, VulnCore-Module-A03:2021 1, VulnCore-Module-A04:2021 1, VulnCore-Module-A06:2021 1, VulnCore-Module-A07:2021 1, VulnCore-Module-A08:2021 1.
- **Distribusi pemetaan OWASP Top 10 2021 (usulan):** lihat tabel di bawah; **5 temuan tidak dapat dipetakan (`Unknown`)**.
- **Tingkat keyakinan pemetaan:** High 0, Medium 8, Low 31, Unknown 5. Tidak ada pemetaan berkeyakinan High karena artefak tidak menyimpan response body/header mentah untuk satu pun temuan.
- **Temuan High:** hanya `COR-C6200D` (`Sql Injection`, tool `loxs`, parameter `email`, payload `'`). Status: **belum terverifikasi / perlu verifikasi manual**.
- **Temuan di luar host target:** `COR-84FC60` (`https://fonts.googleapis.com/...`) dan `COR-6B1448` (`http://smpbptahfidzattaubah.sch.id/...`) - relevansi cakupan perlu diperiksa manusia sebelum diverifikasi atau dilaporkan.

### 2.1 Distribusi severity

| Severity | Jumlah |
|---|---:|
| High | 1 |
| Medium | 7 |
| Low | 9 |
| Informational | 27 |
| **Total** | **44** |

### 2.2 Distribusi kategori OWASP Top 10 2021 (usulan pemetaan)

| Kategori | Jumlah |
|---|---:|
| A01:2021 Broken Access Control | 1 |
| A02:2021 Cryptographic Failures | 2 |
| A03:2021 Injection | 3 |
| A04:2021 Insecure Design | 1 |
| A05:2021 Security Misconfiguration | 29 |
| A06:2021 Vulnerable and Outdated Components | 1 |
| A07:2021 Identification and Authentication Failures | 1 |
| A08:2021 Software and Data Integrity Failures | 1 |
| A09:2021 Security Logging and Monitoring Failures | 0 |
| A10:2021 Server-Side Request Forgery (SSRF) | 0 |
| Unknown (tidak dapat dipetakan) | 5 |
| **Total** | **44** |

### 2.3 Distribusi tingkat keyakinan pemetaan

| Keyakinan | Jumlah |
|---|---:|
| High | 0 |
| Medium | 8 |
| Low | 31 |
| Unknown | 5 |
| **Total** | **44** |

Temuan `Unknown` (5): `COR-20ECFC`, `COR-B58C43`, `COR-BF184E`, `COR-4B8E4D`, `COR-DB4E4B`.

### 2.4 Rubrik tingkat keyakinan pemetaan

- **High:** bukti artefak (mis. response body/header mentah atau output tool lengkap) langsung memperlihatkan kondisi yang secara taksonomi jelas masuk kategori. **Tidak ada temuan yang memenuhi kriteria ini** karena artefak tidak menyimpan response body/header mentah.
- **Medium:** jenis temuan dan deskripsi/field artefak secara langsung cocok dengan satu kategori OWASP; validitas teknis tetap belum terkonfirmasi karena bukti mentah tidak tersimpan.
- **Low:** kategori hanya kandidat; bukti di artefak tipis/ambigu (hanya status + panjang respons ffuf, redirect, atau deskripsi heuristik tanpa payload/respons), atau ada kategori alternatif yang sama masuk akal.
- **Unknown:** bukti tidak cukup untuk memetakan ke kategori mana pun (perilaku terlihat normal/standar atau data tidak memadai).

## 3. Tabel pemetaan semua 44 temuan

Kolom **endpoint/parameter** diambil verbatim dari artefak; kolom **tool** = `source` temuan, atau `tools_detected[0]` bila `source` kosong, atau `(none/heuristic)` bila keduanya kosong. Kolom **OWASP** adalah usulan triage, bukan konfirmasi.

| finding_id | Nama / jenis temuan | Severity | Endpoint / parameter | Tool / sumber | OWASP 2021 | Keyakinan | Alasan singkat berbasis bukti |
|---|---|---|---|---|---|---|---|
| `COR-34B966` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/.htpasswd` | ffuf | A05 | Low | ffuf: HTTP 403, length 239 (15 words/8 lines, text/html) untuk /.htpasswd; tidak ada body/header tersimpan dan tidak ada baris user:hash di artefak. 403 = akses ditolak, bukan bukti file terpapar. Kandidat A05 (proteksi file sensitif) bila proteksi dapat di-bypass/salah konfigurasi; perlu baseline 404/negative control. |
| `COR-C8FE30` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/.env` | ffuf | A05 | Low | ffuf: HTTP 403, length 239 (15 words/8 lines, text/html) untuk /.env; tidak ada body tersimpan dan tidak ada indikasi pasangan KEY=VALUE. 403 = akses ditolak, bukan paparan rahasia. Kandidat A05 bila proteksi dotfile dapat di-bypass; perlu verifikasi manual. |
| `COR-AC8764` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/.hta` | ffuf | A05 | Low | ffuf: HTTP 403, length 239 (15 words/8 lines, text/html) untuk /.hta; tidak ada body tersimpan dan tidak ada bukti konten HTA/eksekusi. 403 = akses ditolak. Kandidat A05 (proteksi dotfile/konfigurasi); perlu verifikasi manual. |
| `COR-20ECFC` | Exposed Directory or File (directory_discovery) | Low | `https://suarapipa.com/.well-known/acme-challenge` | ffuf | Unknown | Unknown | ffuf: HTTP 301, length 297, redirect ke https://suarapipa.com/.well-known/acme-challenge/; path standar validasi domain ACME/Let's Encrypt. Tidak ada bukti miskonfigurasi, directory listing, atau isi token di artefak; ai_brain gagal parse (Heuristic fallback). Tidak dapat dipetakan ke kategori OWASP dari bukti yang ada; perlu verifikasi manual. |
| `COR-FEA304` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/.htaccess` | ffuf | A05 | Low | ffuf: HTTP 403, length 239 (15 words/8 lines, text/html) untuk /.htaccess; tidak ada body tersimpan dan tidak ada direktif Apache yang terlihat. 403 = akses ditolak. Kandidat A05 (proteksi file konfigurasi); perlu verifikasi manual. |
| `COR-B58C43` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/.well-known/pki-validation` | ffuf | Unknown | Unknown | ffuf: HTTP 301, length 297, redirect ke https://suarapipa.com/.well-known/pki-validation/; path standar domain control validation (DCV) sertifikat CA. Tidak ada bukti isi token/berkas sensitif di artefak; ai_brain (Manual Review, 0.55) menilai path ini wajar. Tidak dapat dipetakan; perlu verifikasi manual. |
| `COR-3258F8` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/AT-admin.cgi` | ffuf | A05 | Low | ffuf: HTTP 403, length 239 (15 words/8 lines, text/html) untuk /AT-admin.cgi; tidak ada body tersimpan dan tidak ada bukti panel/form login. 403 = akses ditolak. Kandidat A05 (proteksi path admin CGI); bila kelak terbuka tanpa autentikasi dapat menyentuh A01/A07; perlu verifikasi manual. |
| `COR-62E60E` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/admin.cgi` | ffuf | A05 | Low | ffuf: HTTP 403, length 239 (15 words/8 lines, text/html) untuk /admin.cgi; tidak ada body tersimpan dan tidak ada bukti panel admin aktif. 403 = akses ditolak. Kandidat A05 (proteksi path admin CGI); perlu verifikasi manual. |
| `COR-27AE1B` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/cachemgr.cgi` | ffuf | A05 | Low | ffuf: HTTP 403, length 239 (15 words/8 lines, text/html) untuk /cachemgr.cgi; tidak ada body tersimpan dan tidak ada bukti antarmuka aktif. 403 = akses ditolak. Kandidat A05 (proteksi path CGI/konfigurasi); perlu verifikasi manual. |
| `COR-486FB8` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/cgi-bin/` | ffuf | A05 | Low | ffuf: HTTP 403, length 239 (15 words/8 lines, text/html) untuk /cgi-bin/; tidak ada body tersimpan dan tidak ada directory listing di artefak. 403 = akses ditolak. Kandidat A05 (konfigurasi/proteksi direktori CGI); perlu verifikasi manual. |
| `COR-EE18FB` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/config` | ffuf | A05 | Low | ffuf: HTTP 302, length 0, redirectlocation http://suarapipa.com:2222 (HTTP polos, port non-standar) untuk /config; tidak ada body tersimpan. Kandidat A05 (path konfigurasi/admin diarahkan ke layanan lain); tujuan redirect juga berpotensi menyentuh A02 (transport tidak terenkripsi). Perlu verifikasi manual. |
| `COR-4D7A10` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/css` | ffuf | A05 | Low | ffuf: HTTP 301, length 274, redirect ke https://suarapipa.com/css/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (aset statis CSS). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-BF184E` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/comment-page-1` | ffuf | Unknown | Unknown | ffuf: HTTP 200, length 121015 (62786 words/1502 lines) untuk /comment-page-1; panjang identik dengan /radmind-1 (COR-DB4E4B), mengarah ke halaman generik/fallback dan bukan bukti paparan. Tidak ada body tersimpan. Tidak dapat dipetakan (kandidat perilaku normal/FP); perlu bandingkan body dengan baseline. |
| `COR-10651C` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/display` | ffuf | A05 | Low | ffuf: HTTP 301, length 278, redirect ke https://suarapipa.com/display/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (nama generik). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-3310F2` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/document` | ffuf | A05 | Low | ffuf: HTTP 301, length 279, redirect ke https://suarapipa.com/document/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (nama generik). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-FA9BA7` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/fonts` | ffuf | A05 | Low | ffuf: HTTP 301, length 276, redirect ke https://suarapipa.com/fonts/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (aset statis font). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-27A3C1` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/function` | ffuf | A05 | Low | ffuf: HTTP 301, length 279, redirect ke https://suarapipa.com/function/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (nama generik). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-216D6D` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/images` | ffuf | A05 | Low | ffuf: HTTP 301, length 277, redirect ke https://suarapipa.com/images/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (aset statis gambar). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-4B8E4D` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/index.php` | ffuf | Unknown | Unknown | ffuf: HTTP 200, length 146743 (64460 words/2023 lines) untuk /index.php, yaitu front controller/halaman utama situs; tidak ada bukti file/direktori sensitif terpapar. Tidak dapat dipetakan ke kategori OWASP dari bukti yang ada (kandidat kuat perilaku normal/FP); perlu verifikasi manual. |
| `COR-62F3FF` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/js` | ffuf | A05 | Low | ffuf: HTTP 301, length 273, redirect ke https://suarapipa.com/js/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (aset statis JavaScript). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-85921E` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/mc` | ffuf | A05 | Low | ffuf: HTTP 301, length 273, redirect ke https://suarapipa.com/mc/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (nama generik). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-3D69B9` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/misc` | ffuf | A05 | Low | ffuf: HTTP 301, length 275, redirect ke https://suarapipa.com/misc/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (nama generik). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-247CF7` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/old` | ffuf | A05 | Low | ffuf: HTTP 301, length 274, redirect ke https://suarapipa.com/old/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (nama generik (kemungkinan arsip/versi lama)). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-933E82` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/pdf` | ffuf | A05 | Low | ffuf: HTTP 301, length 274, redirect ke https://suarapipa.com/pdf/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (nama generik). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-284BB3` | Exposed Directory or File (directory_discovery) | Informational | `https://suarapipa.com/phpMyAdmin` | ffuf | A05 | Low | ffuf: HTTP 301, length 281, redirect ke https://suarapipa.com/phpMyAdmin/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (kandidat antarmuka admin database). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-AA4795` | Exposed Directory or File (directory_discovery) | Low | `https://suarapipa.com/pma` | ffuf | A05 | Low | ffuf: HTTP 301, length 274, redirect ke https://suarapipa.com/pma/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (kandidat antarmuka admin database (alias umum phpMyAdmin)). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-DB4E4B` | Exposed Directory or File (directory_discovery) | Low | `https://suarapipa.com/radmind-1` | ffuf | Unknown | Unknown | ffuf: HTTP 200, length 121015 (62786 words/1502 lines) untuk /radmind-1; panjang identik dengan /comment-page-1 (COR-BF184E), mengarah ke halaman generik/fallback dan bukan bukti tool/panel Radmind terekspos. Tidak dapat dipetakan; perlu bandingkan body dengan baseline. |
| `COR-08B561` | Exposed Directory or File (directory_discovery) | Medium | `https://suarapipa.com/server-info` | ffuf | A05 | Low | ffuf: HTTP 401, length 421 (37 words/13 lines) untuk /server-info; server meminta autentikasi dan tidak ada body/header tersimpan. Kandidat A05 (eksposur /server-info Apache); 401 belum membuktikan kredensial lemah/default atau kebocoran informasi. Perlu verifikasi manual. |
| `COR-E03F49` | Exposed Directory or File (directory_discovery) | Medium | `https://suarapipa.com/server-status` | ffuf | A05 | Low | ffuf: HTTP 401, length 421 (37 words/13 lines) untuk /server-status; server meminta autentikasi dan tidak ada body/header tersimpan. Kandidat A05 (eksposur /server-status Apache); 401 belum membuktikan kredensial lemah/default. Perlu verifikasi manual. |
| `COR-0384AD` | Exposed Directory or File (directory_discovery) | Low | `https://suarapipa.com/sms` | ffuf | A05 | Low | ffuf: HTTP 301, length 274, redirect ke https://suarapipa.com/sms/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (nama generik). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-7DAF1B` | Exposed Directory or File (directory_discovery) | Low | `https://suarapipa.com/webmail` | ffuf | A05 | Low | ffuf: HTTP 301, length 278, redirect ke https://suarapipa.com/webmail/; pola normal trailing-slash direktori web server, bukan bukti directory listing. Tidak ada isi respons di artefak (kandidat antarmuka webmail). Kandidat A05 (potensi eksposur direktori/antarmuka) keyakinan rendah; perlu verifikasi manual. |
| `COR-C6200D` | Sql Injection (sql_injection) | High | `https://suarapipa.com - param: email` | loxs | A03 | Medium | loxs: '[VULN] SQL Injection https://suarapipa.com (param=email; payload="'")' tanpa request/response, status, atau bukti diferensial; confidence_score 16.5. loxs.txt menyebut adapter checks (bukan binary upstream). Log sqlmap hanya menguji 3 endpoint index.php lain dan tidak menemukan SQLi. A03 sesuai taksonomi SQLi, tetapi teknis belum terverifikasi (perlu verifikasi manual). |
| `COR-B6B5FE` | Missing Security Headers (missing_security_headers) | Informational | `https://suarapipa.com` | vulncore-module-a05:2021 | A05 | Medium | Deskripsi: 6 header tidak ditemukan (Strict-Transport-Security, Content-Security-Policy, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy). Tidak ada dump header mentah tersimpan. A05 (miskonfigurasi header keamanan) cocok; tumpang tindih dengan COR-D75479 dan COR-33CF72; validitas perlu verifikasi manual. |
| `COR-33CF72` | Clickjacking Vulnerability (clickjacking) | Medium | `https://suarapipa.com` | (none/heuristic) | A05 | Medium | Deskripsi: halaman tidak memakai X-Frame-Options atau CSP frame-ancestors; konsisten dengan COR-B6B5FE; tanpa raw header/body tersimpan. A05 (miskonfigurasi header keamanan) cocok untuk clickjacking; validitas teknis perlu verifikasi manual. |
| `COR-EE9CEC` | Unrestricted Request Baseline (No Aggressive Throttling) (rate_limiting) | Informational | `https://suarapipa.com` | (none/heuristic) | A04 | Low | Deskripsi: 5 request berturut-turut tanpa HTTP 429; modul sendiri menyatakan ini wajar untuk browsing halaman publik. Tidak ada kategori 2021 yang spesifik untuk ketiadaan throttling ringan; A04 (Insecure Design) hanya usulan longgar dan belum tentu merupakan kelemahan. Perlu verifikasi manual. |
| `COR-C8BA65` | Insecure Cookie Attributes (cookie_security) | Low | `https://suarapipa.com - param: cookie: PHPSESSID` | (none/heuristic) | A05 | Medium | Deskripsi: cookie PHPSESSID tanpa flag Secure dan HttpOnly; tanpa dump Set-Cookie mentah. A05 (atribut cookie salah konfigurasi) cocok; tumpang tindih dengan COR-0274C1 (A02) dan COR-03A1B6 (A07); validitas perlu verifikasi manual. |
| `COR-577351` | Potential XXE Vulnerability (xxe_potential) | Informational | `https://suarapipa.com` | (none/heuristic) | A03 | Low | Deskripsi heuristik: target punya form/upload dan 'could be vulnerable to XXE if XML parsing is enabled'; tidak ada endpoint XML, payload, atau respons di artefak. Bila terbukti, XXE termasuk A03; keyakinan rendah dan perlu verifikasi manual. |
| `COR-D75479` | Missing Strict-Transport-Security (HSTS) (missing_hsts_header) | Medium | `https://suarapipa.com` | VulnCore-Module-A02:2021 | A02 | Medium | Deskripsi: header Strict-Transport-Security tidak ditemukan pada respons HTTPS dan memungkinkan SSL-stripping; tanpa dump header mentah tersimpan. A02 (perlindungan transport) sesuai usulan scanner; alternatif A05. Perlu verifikasi manual. |
| `COR-0274C1` | Sensitive Cookie Missing 'Secure' Flag (cookie_missing_secure) | Medium | `https://suarapipa.com - param: cookie: PHPSESSID` | VulnCore-Module-A02:2021 | A02 | Medium | Deskripsi: cookie PHPSESSID tanpa flag Secure sehingga dapat terkirim via HTTP tidak terenkripsi; tanpa dump Set-Cookie mentah. A02 (transmisi cookie tanpa enkripsi) sesuai; alternatif A05/A07. Perlu verifikasi manual. |
| `COR-84FC60` | Reflected Input Parameter (Potential XSS) (reflected_xss_potential) | Medium | `https://fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7 - param: family` | VulnCore-Module-A03:2021 | A03 | Low | Deskripsi: parameter 'family' direfleksikan tanpa sanitasi. Endpoint fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7 adalah host pihak ketiga (di luar target suarapipa.com); dom_validation score 0.0 state none; confidence_score 6.5. A03 sesuai jenis temuan, tetapi bukti lemah dan relevansi cakupan perlu dicek (perlu verifikasi manual). |
| `COR-6B1448` | Predictable Sequential Resource Identifier (predictable_resource_id) | Low | `http://smpbptahfidzattaubah.sch.id/read/333/day-21-tolak-ukur-keberhasilan-ramadhan` | VulnCore-Module-A04:2021 | A01 | Low | Deskripsi: identifier sekuensial /read/333 (disebut BOLA/IDOR by design) pada smpbptahfidzattaubah.sch.id, bukan host target suarapipa.com. Scanner memberi A04, tetapi pola IDOR/BOLA secara taksonomi lebih dekat A01; tidak ada uji kontrol akses. Cakupan perlu dicek (perlu verifikasi manual). |
| `COR-598504` | Detailed Technology Version Disclosure in Server (technology_version_disclosure) | Low | `https://suarapipa.com` | VulnCore-Module-A06:2021 | A06 | Low | Deskripsi: header Server membocorkan versi 'Apache/2'; tanpa dump header mentah dan tanpa bukti komponen usang/CVE. A06 (usulan scanner) hanya cocok jika komponen terbukti usang; jika sekadar banner/version disclosure lebih dekat A05. Keyakinan rendah; perlu verifikasi manual. |
| `COR-03A1B6` | Session Cookie Missing 'HttpOnly' Flag (cookie_missing_httponly) | Medium | `https://suarapipa.com - param: cookie: PHPSESSID` | VulnCore-Module-A07:2021 | A07 | Medium | Deskripsi: cookie sesi PHPSESSID tanpa flag HttpOnly sehingga dapat dibaca JavaScript (mis. via XSS); tanpa dump Set-Cookie mentah. A07 (perlindungan cookie sesi) sesuai; alternatif A05. Perlu verifikasi manual. |
| `COR-E3FF05` | Missing Subresource Integrity (SRI) on External Scripts (missing_subresource_integrity) | Low | `https://suarapipa.com` | VulnCore-Module-A08:2021 | A08 | Medium | Deskripsi: 1 script JavaScript pihak ketiga dimuat tanpa atribut integrity; URL/script spesifik tidak tersimpan di artefak. A08 (integritas software/data) cocok; perlu verifikasi manual. |

## 4. Catatan penting

1. **Pemetaan adalah usulan triage, bukan konfirmasi exploit.** Kategori OWASP di dokumen ini menjawab pertanyaan "jika temuan ini valid, kelemahan OWASP 2021 mana yang paling dekat?", bukan "apakah temuan ini benar-benar kerentanan?". Sebagian pemetaan sengaja berbeda dari `owasp_code` scanner (mis. `COR-6B1448` dipetakan ke A01 alih-alih A04; `COR-20ECFC`, `COR-B58C43`, `COR-BF184E`, `COR-4B8E4D`, `COR-DB4E4B` dipetakan `Unknown`) dengan alasan pada tabel.
2. **High SQL Injection (`COR-C6200D`) tetap belum terverifikasi.** Artefak hanya memuat satu baris output `loxs`: `[VULN] SQL Injection https://suarapipa.com (param=email; payload="'")`, tanpa request/response, tanpa status HTTP, tanpa bukti diferensial; `confidence_score` 16.5 dengan `confidence_level` LOW. `tools_output/loxs.txt` mencatat `[loxs-adapter] checks completed: endpoints=5 requests=31 findings=1 (adapter checks, not upstream coffinxp/loxs binary)`. `logs.txt` menunjukkan sqlmap menguji tiga endpoint `index.php?fuseaction=...` yang berbeda dan tidak menemukan SQLi, sehingga temuan ini **tidak terkonfirmasi dan tidak ter-refute** oleh artefak; wajib verifikasi manual sebelum dilaporkan.
3. **Dua temuan mencatat host di luar target scan.** `COR-84FC60` memakai `https://fonts.googleapis.com/css?family=Titillium+Webcrvcanary6033f7` (dengan `dom_validation` `score 0.0`, `state none`) dan `COR-6B1448` memakai `http://smpbptahfidzattaubah.sch.id/read/333/...`. Keduanya dipertahankan verbatim; reviewer manusia perlu memeriksa relevansi cakupan sebelum melakukan verifikasi apa pun. Jangan memindai host pihak ketiga tanpa izin.
4. **Ketidakkonsistenan metadata pada 31 temuan ffuf.** Setiap temuan ffuf memiliki field `caido_*` yang seragam (`caido_response_size_mean` 1000.0, `std` 100.0, `caido_status_codes_seen` `[200]`, `caido_param_count` 0) padahal `status_code`/`raw.status` ffuf adalah 403/301/302/200/401. Nilai `caido_*` tersebut tampak seperti profil heuristik, bukan hasil pengukuran respons, sehingga **tidak dijadikan dasar bukti** dalam pemetaan ini. Beberapa narasi `ai_brain_reasoning` juga merujuk angka 200/+/-1000 byte yang bertentangan dengan status ffuf; narasi AI-BRAIN tidak disalin sebagai bukti.
5. **Jumlah path ffuf vs temuan.** `tools_output/ffuf.json` dan `ffuf.txt` memuat 33 hasil, sedangkan `findings.json` memuat 31 temuan `directory_discovery`; `https://suarapipa.com/cgi-bin` (301 ke `/cgi-bin/`) dan `https://suarapipa.com/phpmyadmin` (301 ke `/phpmyadmin/`) tidak muncul sebagai temuan di `findings.json`. Keduanya **tidak ditambahkan** ke 44 temuan dan tidak diberi ID; dicatat sebagai keterbatasan artefak.
6. **Status AI-BRAIN di artefak (bukan validasi manusia).** 24 temuan berstatus `Manual Review` (punya `ai_brain_validation`), 1 temuan (`.well-known/acme-challenge`) berstatus `Heuristic fallback` karena gagal parse JSON, dan 19 temuan tanpa `ai_brain_validation`. Ringkasan AI-BRAIN di artefak: total 44, TP 0, FP 0, Manual Review 24, unvalidated 20, avg confidence 0,3962. Angka 0 TP/0 FP **bukan** hasil verifikasi manual dan tidak boleh ditafsirkan sebagai akurasi.
7. **Tidak ada response body/header mentah di `findings.json`.** Bukti yang tersedia untuk temuan ffuf hanya status HTTP, panjang respons, jumlah words/lines, content-type, dan redirectlocation; untuk temuan non-ffuf hanya `description`, `points`, `remediation`, dan metadata. Karena itu tidak ada pemetaan yang diberi keyakinan High dan tidak ada klaim isi respons yang melampaui artefak.
8. **Lembar kerja manual tidak disentuh.** `docs/verifikasi_manual_temuan_live_v7_2026-12-26.csv` tidak diisi/diubah; seluruh kolom manual (`manual_label`, `manual_notes`, `reviewer`, `reviewed_at`) tetap kosong.

## 5. Keterbatasan

- **Desk review, bukan pengujian live.** Tidak ada request jaringan, verifikasi ulang endpoint, pembandingan baseline/negative control, atau pengambilan bukti baru; seluruh kesimpulan dibatasi pada isi artefak lokal.
- **Berbasis artefak yang tidak menyimpan bukti mentah.** Tidak ada body respons, header respons, salinan Set-Cookie, atau screenshot di dalam `findings.json`; klaim seperti "header X tidak ada" atau "cookie PHPSESSID tanpa Secure" hanya diketahui dari teks `description` modul pemindai, bukan dari respons yang dapat diaudit ulang.
- **Sebagian temuan bersifat heuristik/lemah.** `COR-577351` (XXE potential) adalah dugaan bersyarat; `COR-EE9CEC` (rate limiting) oleh modulnya sendiri disebut wajar untuk halaman publik; `COR-C6200D` (SQLi) berasal dari adapter dengan confidence 16.5; `COR-84FC60` (reflected XSS) memiliki `dom_validation` `state=none`, `score=0.0`.
- **Anomali cakupan dan duplikasi.** Dua endpoint di luar host target; tiga temuan cookie (Secure, HttpOnly, dan gabungan) kemungkinan merujuk cookie yang sama; satu temuan header keamanan tumpang tindih dengan HSTS dan clickjacking.
- **Bukan ground truth.** Dokumen ini tidak boleh dipakai untuk menghitung presisi/recall/F1 atau klaim akurasi apa pun; label manual tetap harus diisi reviewer manusia pada lembar kerja terpisah.
- **Ruang lingkup OWASP.** Pemetaan mengikuti nama kategori OWASP Top 10 2021; temuan yang secara konseptual bukan kelemahan (mis. path ACME standar, halaman utama `/index.php`) ditandai `Unknown`, bukan dipaksakan ke kategori.

## 6. Langkah verifikasi manual yang disarankan (tanpa mengisi label)

Urutan berikut adalah saran untuk reviewer manusia; semuanya memerlukan izin dan dilakukan di luar dokumen ini. **Tidak ada label yang diisikan di sini maupun di lembar kerja manual.**

1. **Prioritas 1 - `COR-C6200D` (SQL Injection, High, A03, keyakinan Medium).** Periksa ulang secara manual dan non-destruktif apakah parameter `email` benar-benar diproses di `https://suarapipa.com` (form/endpoint mana, metode, respons normal vs kutip tunggal), simpan request/response lengkap dan bandingkan; cek apakah loxs hanya menguji halaman utama tanpa parameter yang valid. Jangan menyimpulkan SQLi dari satu baris output adapter.
2. **Prioritas 2 - 7 temuan Medium non-ffuf** (`COR-B6B5FE`, `COR-33CF72`, `COR-D75479`, `COR-0274C1`, `COR-03A1B6`, `COR-84FC60`, `COR-C6200D`): ambil header respons HTTPS mentah dan `Set-Cookie` untuk memastikan klaim header/cookie; untuk `COR-84FC60` periksa dulu apakah endpoint `fonts.googleapis.com` berada dalam cakupan (kemungkinan bukan) dan apakah refleksi parameter `family` benar-benar terjadi pada halaman target; untuk `COR-6B1448`, `COR-577351`, `COR-598504`, `COR-E3FF05`, `COR-EE9CEC` putuskan relevansi dan validitas sebelum dipetakan lebih lanjut.
3. **Prioritas 3 - 8 temuan ffuf berstatus 403** (`.htpasswd`, `.env`, `.hta`, `.htaccess`, `AT-admin.cgi`, `admin.cgi`, `cachemgr.cgi`, `cgi-bin/`): bandingkan dengan path acak yang dipastikan tidak ada (baseline 404) dan periksa apakah 403 konsisten (proteksi berfungsi) atau dapat di-bypass; simpan body/header; jangan menganggap 403 sebagai paparan.
4. **Prioritas 4 - 2 temuan ffuf berstatus 401** (`/server-info`, `/server-status`): verifikasi apakah autentikasi benar-benar kuat (bukan kredensial default) dan apakah informasi server terbuka bagi pengguna tanpa hak; catat header `WWW-Authenticate`.
5. **Prioritas 5 - `/config` (302 ke `http://suarapipa.com:2222`):** telusuri secara manual dan hati-hati ke mana path diarahkan, apakah layanan di port 2222 memang berada dalam cakupan, dan apakah terdapat pengiriman data melalui HTTP polos (potensi A02). Jangan memindai port di luar izin.
6. **Prioritas 6 - 15 temuan ffuf 301 direktori** (`css`, `display`, `document`, `fonts`, `function`, `images`, `js`, `mc`, `misc`, `old`, `pdf`, `phpMyAdmin`, `pma`, `sms`, `webmail`): periksa isi direktori dan apakah directory listing aktif; untuk `phpMyAdmin`, `pma`, `webmail`, `old`, `misc` nilai prioritas lebih tinggi karena potensi antarmuka admin/arsip; jangan menganggap redirect trailing-slash sebagai temuan.
7. **Prioritas 7 - 5 temuan `Unknown`** (`.well-known/acme-challenge`, `.well-known/pki-validation`, `/index.php`, `/comment-page-1`, `/radmind-1`): bandingkan isi dengan halaman normal/baseline; untuk `.well-known/*` periksa apakah directory listing atau token sensitif terbuka; untuk `/comment-page-1` dan `/radmind-1` bandingkan body karena panjang keduanya identik (121015 byte).
8. **Pencatatan terpisah.** Setelah verifikasi manual dilakukan, reviewer manusia mengisi `manual_label`, `manual_notes`, `reviewer`, `reviewed_at` pada **salinan baru** lembar kerja (bukan mengubah berkas asli), lalu menghitung ulang metrik secara terpisah dari dokumen AI-assisted ini.

## 7. Referensi artefak lokal

- `D:\jurnal\conference\output\work_files\_corvus_evidence_live_suarapipa_v7_2026-12-26\scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b\findings.json`
- `D:\jurnal\conference\output\work_files\_corvus_evidence_live_suarapipa_v7_2026-12-26\scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b\logs.txt`
- `D:\jurnal\conference\output\work_files\_corvus_evidence_live_suarapipa_v7_2026-12-26\scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b\manifest.json`
- `D:\jurnal\conference\output\work_files\_corvus_evidence_live_suarapipa_v7_2026-12-26\scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b\tools_output\ffuf.json` dan `loxs.txt`
- `D:\jurnal\conference\output\work_files\_owasp_mapping_v7_2026-12-30.csv` (keluaran B)
- `D:\folsrc\RONINN\CORVUS-P\docs\verifikasi_manual_temuan_live_v7_2026-12-26.csv` (lembar kerja manual; hanya dibaca, tidak diubah)

---

*Dokumen ini adalah analisis AI-assisted oleh subagent untuk keperluan triage. Bukan verifikasi manual manusia dan bukan bukti kerentanan terkonfirmasi.*
