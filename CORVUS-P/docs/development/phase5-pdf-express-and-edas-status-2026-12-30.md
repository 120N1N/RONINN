# Phase 5 - Preflight PDF Lokal, IEEE PDF eXpress, dan EDAS (30 Desember 2026)

**Status PDF eXpress (`73781X`):** `NOT_EXECUTED - NOT_VERIFIED` (tidak ada upload/klaim PASS resmi)
**Status EDAS (`N35125`):** `NOT_EXECUTED - NOT_VERIFIED` (belum ada submission ID, receipt, pembayaran, atau copyright)

## 1. Preflight Lokal Revisi 30 Desember 2026

Skrip: `scripts/preflight_pdf_phase5_2026-12-30.py`
Output JSON: `output/work_files/_phase5_pdf_preflight_2026-12-30.json`
Catatan: preflight lokal **bukan** hasil resmi IEEE PDF eXpress.

| Dokumen | Halaman | A4 | Font tertanam | Blok di luar halaman | Halaman kosong | Komentar/tracked changes | Metadata | Status lokal |
|---|---|---|---|---|---|---|---|---|
| Paper EN (`draft_conference_english`) | 6 (maks. 6) | Ya | Ya | 0 | 0 | Tidak ada | Title benar; subject "Conference manuscript (camera-ready candidate)"; author 3 penulis; 3 tabel; 3 gambar; referensi [1]-[30] | `PASS` (lokal) |
| Paper ID (`draft_conference_indo`) | 6 | Ya | Ya | 0 | 0 | Tidak ada | Title benar; subject "Terjemahan referensi paper konferensi (versi Indonesia)"; 3 tabel; 3 gambar; referensi [1]-[30] | `PASS` (lokal) |
| TA (`TA DARREL .docx/.pdf`) | 107 | Ya (portrait + halaman tabel landscape) | Ya | 0 | 0 | Tidak ada | Title terkoreksi; 676 paragraf; 34 tabel; 16 inline shape | `PASS` (lokal) |
| Audit Report | 6 | Ya | Ya | 0 | 0 | Tidak ada | Title/subject sesuai | `PASS` (lokal) |
| Validation Report | 5 | Ya | Ya | 0 | 0 | Tidak ada | Title/subject sesuai | `PASS` (lokal) |

Pemeriksaan tambahan paper:
- Nama target/venue terlarang (`suarapipa`, `icsintexa`, `uniba-bpn`) tidak ditemukan di teks paper EN/ID maupun metadata PDF/DOCX.
- Metadata subject paper sebelumnya memuat nama venue; sudah dihapus pada revisi terkontrol.
- Referensi: 30 referensi bernomor [1]-[30] hadir di DOCX/PDF.
- Gambar dan tabel: 3 gambar dan 3 tabel di paper; terbaca pada ekstraksi PDF (3 gambar tertanam per paper).

## 2. IEEE PDF eXpress (`73781X`)

| Item | Expected | Actual | Status |
|---|---|---|---|
| Upload ke PDF eXpress | Dilakukan penulis | Belum | `NOT_EXECUTED` |
| Laporan PASS resmi PDF eXpress | Ada | Tidak ada | `NOT_VERIFIED` |
| PDF eXpress submission ID | Ada | Tidak ada | `NOT_AVAILABLE` |

Tindakan: penulis mengunggah paper EN final ke IEEE PDF eXpress (Conference ID `73781X`), mengunduh laporan PASS dan PDF bersertifikat, lalu menyimpan bukti. Jangan mengklaim PASS sebelum ada laporan resmi.

## 3. EDAS (`N35125`)

| Item | Expected | Actual | Status |
|---|---|---|---|
| Akses EDAS | Login penulis | `https://edas.info/N35125` redirect ke login; tidak ada sesi login | `NOT_VERIFIED` |
| Submission ID | Ada | Belum ada | `NOT_AVAILABLE` |
| Upload paper | Dilakukan | Belum | `NOT_EXECUTED` |
| Receipt/pembayaran | Ada | Belum ada | `NOT_AVAILABLE` |
| Copyright form | Ada | Belum ada | `NOT_AVAILABLE` |

Tindakan: setelah Q14/izin/identitas/declarations selesai dan paper final disetujui, penulis login ke EDAS, memeriksa metadata dan mengunggah paper. Jangan mendaftar/bayar/submit tanpa persetujuan eksplisit penulis.

## 4. Keputusan

Preflight lokal: `PASS` untuk kelima dokumen. Kesiapan submisi eksternal: **belum** - PDF eXpress dan EDAS tetap `NOT_EXECUTED/NOT_VERIFIED`; status keseluruhan tetap `NOT READY FOR SUBMISSION - AUTHOR ACTION REQUIRED`.
