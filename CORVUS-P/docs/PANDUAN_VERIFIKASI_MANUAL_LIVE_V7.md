# Panduan Verifikasi Manual Temuan Live v7 (26 Desember 2026)

> **Status: lembar kerja kosong, bukan ground truth.** Berkas
> `verifikasi_manual_temuan_live_v7_2026-12-26.csv` disediakan sebagai lembar
> kerja untuk verifikasi manual independen atas 44 temuan E2E live v7. Tidak
> ada satu pun label manual yang diisi, disimpulkan, atau disarankan di dalam
> CSV. Kolom `manual_label`, `manual_notes`, `reviewer`, dan `reviewed_at`
> sengaja dibiarkan kosong. Dokumen ini tidak boleh disebut sebagai data
> terverifikasi sampai reviewer manusia benar-benar mengisi dan menandatanganinya.

## 1. Sumber data

- Scan: `f4c63427-0bd9-492e-a0d2-102a1aab4d5b`
- Target: `https://suarapipa.com` (mode `core`, transport `CELERY`)
- Waktu: 2026-12-26T12:04:10Z–12:15:55Z (704,957 detik)
- Sumber baris: `findings.json` pada arsip bukti
  `_corvus_evidence_live_suarapipa_v7_2026-12-26/scan_f4c63427-0bd9-492e-a0d2-102a1aab4d5b/`
  (44 temuan, 135 log). CSV dihasilkan langsung dari berkas tersebut tanpa
  menambah, mengurangi, atau mengubah temuan.
- Dasar izin: izin tertulis dipegang penulis (tidak ditunjukkan ke asisten;
  akan dilampirkan pada lampiran TA); catatan attestation lama saat run:
  `docs/authorizations/USER_ATTESTATION_2026-12-26.md`; pengujian non-destruktif.

## 2. Ringkasan isi (fakta dari `findings.json`, bukan hasil verifikasi manual)

| Dimensi | Distribusi |
|---|---|
| Severity | Informational 27, Low 9, Medium 7, High 1 |
| Sumber temuan | ffuf 31, adapter kompatibel-Loxs 1, VulnCore 7 temuan (8 modul dijalankan), tanpa source eksplisit 5 |
| Status LLM/AI-BRAIN | 24 `Manual Review` (memiliki `ai_brain_validation`), 1 `Heuristic fallback` karena JSON parse error (`.well-known/acme-challenge`), 19 tanpa `ai_brain_validation` |
| Ringkasan AI-BRAIN | total 44, validated 24, TP 0, FP 0, Manual Review 24, unvalidated 20, avg confidence 0,3962 |

Angka LLM 0 TP/0 FP/24 Manual Review **bukan** hasil verifikasi manual dan
bukan bukti akurasi. Satu-satunya temuan High adalah `Sql Injection`
(`COR-C6200D`, endpoint `https://suarapipa.com`, parameter `email`, payload
`'`) dari adapter kompatibel-Loxs; statusnya **belum diverifikasi manual**.

## 3. Kolom CSV

| Kolom | Arti |
|---|---|
| `finding_id` | ID temuan CORVUS (mis. `COR-34B966`). |
| `finding_name` | Nama jenis temuan dari findings. |
| `endpoint_url` | Endpoint/URL yang tercatat di findings (verbatim). |
| `source` | Sumber temuan di findings; `(none/heuristic)` bila `source` kosong. |
| `severity` | Severity dari findings (belum dikoreksi manual). |
| `category`, `owasp_code` | Kategori dan kode OWASP dari findings. |
| `evidence` | Deskripsi/poin/ringkasan respons mentah dari findings (bukan bukti yang sudah divalidasi manual). |
| `llm_status`, `llm_verdict`, `llm_confidence` | Status keluaran LLM/AI-BRAIN saat scan; `Unvalidated` berarti tidak ada `ai_brain_validation`. |
| `manual_label` | **KOSONG — diisi reviewer.** |
| `manual_notes` | **KOSONG — diisi reviewer** (bukti yang dilihat, langkah reproduksi, alasan). |
| `reviewer` | **KOSONG — nama/identitas reviewer manusia.** |
| `reviewed_at` | **KOSONG — tanggal/waktu verifikasi.** |

## 4. Cara mengisi

1. Untuk setiap baris, periksa endpoint secara manual dan non-destruktif
   (browser, `curl`, atau HTTP client) dengan bukti yang dapat direproduksi.
   Mulai dari temuan High `COR-C6200D` dan 24 temuan berstatus `Manual Review`.
2. Isi `manual_label` dengan salah satu label netral berikut (atau skema yang
   disetujui pembimbing): `TP` (terkonfirmasi sebagai kerentanan),
   `FP` (false positive / perilaku normal), `TIDAK_DAPAT_DITENTUKAN` (bukti
   tidak cukup). Jangan menyalin `llm_verdict` ke `manual_label` tanpa
   pemeriksaan langsung.
3. Tulis bukti dan alasan pada `manual_notes`, lalu isi `reviewer` dan
   `reviewed_at`.
4. Jangan mengubah kolom hasil scan (`finding_id` sampai `llm_confidence`);
   tambahkan koreksi hanya di kolom manual atau catatan terpisah.
5. Setelah semua atau sebagian baris diisi, simpan sebagai berkas baru
   (mis. `..._terisi_<tanggal>.csv`) dan catat hash/ukurannya. CSV kosong ini
   tetap menjadi lembar kerja asli.

## 5. Batasan dan catatan penting

- **Bukan ground truth.** Selama kolom manual kosong, tidak boleh ada klaim
  TP/FP, presisi, recall, F1, atau penurunan false positive berdasarkan temuan
  live v7.
- **Cakupan.** 31 dari 44 temuan adalah hasil FFuf (status HTTP, panjang
  respons, redirect) yang sebagian besar berstatus 403/301; jangan
  menganggapnya kerentanan tanpa pemeriksaan isi respons.
- **Endpoint verbatim.** Dua temuan VulnCore mencatat endpoint di luar host
  `suarapipa.com`: `COR-84FC60` (`https://fonts.googleapis.com/css?family=...`)
  dan `COR-6B1448` (`http://smpbptahfidzattaubah.sch.id/read/333/...`). Keduanya
  dipertahankan verbatim dari `findings.json`; reviewer perlu memeriksa
  relevansi cakupan sebelum memverifikasi atau melaporkan. Jangan memindai
  host pihak ketiga tanpa izin.
- **Izin tertulis.** Penulis menyatakan surat izin tertulis dari pengelola
  target sudah dipegang dan akan dilampirkan pada lampiran TA; surat tidak
  ditunjukkan ke asisten sehingga tidak dapat diverifikasi langsung. Paper
  tidak menyebut nama/domain target.
- **LLM.** Satu validasi gagal parse JSON dan tidak memiliki
  `ai_brain_validation`; 19 temuan lain di luar cakupan validasi LLM.
- **Konsistensi naskah.** Naskah TA telah diselaraskan ke v7 pada 26 Desember
  2026 (105 halaman PDF; 65 test dan E2E live v7); kedua paper conference juga
  telah diselaraskan ke v7 pada 29–30 Desember 2026 dan dibangun ulang dari
  template IEEE A4 resmi untuk ICSINTEXA 2027 (masing-masing 6 halaman; 65
  test, E2E live v7 44 temuan, arsip, lembar manual kosong, pengungkapan
  tunnel). Lembar ini adalah artefak pendukung repositori, bukan bagian naskah
  yang sudah diaudit ulang.
- **Pemetaan OWASP Top 10 2021 (AI-assisted).** Dokumen
  `docs/validasi_owasp_top10_v7_2026-12-30.md` dan
  `output/work_files/_owasp_mapping_v7_2026-12-30.csv` memuat usulan pemetaan
  44 temuan oleh subagent (A05 29, Unknown 5, keyakinan Medium 8/Low 31/Unknown 5;
  0 label TP/FP/manual). Ini hanya triage AI-assisted, bukan ground truth manual;
  lembar kerja manual tetap kosong.
- **Keputusan keseluruhan** tetap **NOT READY FOR SUBMISSION**; Q9 hanya
  **VERIFIED untuk integrasi teknis**, bukan validasi lapangan. Q11 VERIFIED dari
  situs resmi (Full Paper 15 Januari 2027; PDF eXpress ID 73781X), Q12 NOT
  AVAILABLE, Q14 PARTIALLY VERIFIED (penulis memutuskan lanjut berdasarkan merit
  riset; kebijakan prior publication belum eksplisit).
