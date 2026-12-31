# Verifikasi Administratif Penulis dan Kepatuhan Submisi — 30 Desember 2026

**Status keseluruhan:** `AUTHOR ACTION REQUIRED — AUTHOR ADMINISTRATIVE EVIDENCE INCOMPLETE`
Dokumen ini mencatat status bukti administratif yang tersedia di repositori/berkas kerja. Asisten **tidak** memverifikasi identitas, persetujuan, atau dokumen hukum di luar berkas yang dapat diakses.

## 1. Status Metadata Penulis

Sumber: `D:\jurnal\conference\output\work_files\build_papers.py` (baris 136–147) dan `content_en.py`/`content_id.py`; halaman paper EN/ID.

| Item | Nilai yang tercantum | Status bukti | Tindakan penulis |
|---|---|---|---|
| Penulis 1 / korespondensi | Darrel Khayru Adityansah | TERCANTUM di builder/paper; identitas/afiliasi belum dicocokkan dengan dokumen resmi | AUTHOR ACTION REQUIRED — verifikasi ulang |
| Penulis 2 | Rakhmad Maulidi | TERCANTUM di builder/paper | AUTHOR ACTION REQUIRED — konfirmasi persetujuan |
| Penulis 3 | Dedi Agung Prabowo | TERCANTUM di builder/paper | AUTHOR ACTION REQUIRED — konfirmasi persetujuan |
| Urutan penulis | Darrel; Rakhmad; Dedi | TERTULIS di builder | AUTHOR ACTION REQUIRED — pastikan disepakati semua penulis |
| Afiliasi | Program Studi Teknik Informatika / Informatics Engineering, Universitas Telkom, Kampus Purwokerto, Purwokerto, Indonesia | TERTULIS di builder | AUTHOR ACTION REQUIRED — verifikasi alamat resmi |
| Email korespondensi | `darrelkhayru@student.telkomuniversity.ac.id` | TERTULIS di builder | AUTHOR ACTION REQUIRED — konfirmasi aktif |
| ORCID | Tidak ada di paper/builder | **PENDING / NOT_AVAILABLE** | AUTHOR ACTION REQUIRED — jangan mencantumkan tanpa ORCID resmi |
| Corresponding author | Darrel (teks “Corresponding author”/“Penulis korespondensi”) | TERTULIS di builder | Konfirmasi kesediaan dan persetujuan semua penulis |
| Persetujuan seluruh penulis | Tidak ditemukan email/surat persetujuan di berkas | **NOT_FOUND** | AUTHOR ACTION REQUIRED — kumpulkan persetujuan tertulis |
| Persetujuan pembimbing/TA | Tidak ditemukan berkas persetujuan di berkas | **NOT_FOUND** | AUTHOR ACTION REQUIRED |

## 2. Surat Izin Tertulis Pengujian Target

Pencarian di `docs/authorizations/` dan repositori hanya menemukan:

- `docs/authorizations/USER_ATTESTATION_2026-12-26.md` — atestasi pengguna yang menyatakan izin **lisan** dari staff dan manager PT Bakrie Pipe Industries, dan pada tanggal itu “Surat izin tertulis dinyatakan masih dalam proses”.
- `docs/TARGET_AUTHORIZATION.md` — gate otorisasi yang mencatat izin lisan dan nama/jabatan pemberi izin belum dicantumkan.

**Status:** `AUTHOR ACTION REQUIRED — WRITTEN AUTHORIZATION EVIDENCE NOT FOUND`.
Asisten tidak menemukan surat izin tertulis di berkas yang dapat diakses. Bila penulis telah memiliki surat tertulis, berkas tersebut belum diberikan/diverifikasi di repositori ini dan wajib dilampirkan (minimal di `docs/authorizations/`, dengan redaksi data pribadi bila dipublikasikan) sebelum submisi dan sebelum klaim “izin tertulis” dalam dokumen publik. Nama/jabatan pemberi izin, cakupan uji, dan jendela waktu juga belum terdokumentasi lengkap.

## 3. Checklist Kepatuhan Submisi

| Item | Status | Bukti / Catatan |
|---|---|---|
| Konversi IEEE PDF eXpress (ID `73781X`) | `NOT_EXECUTED` | Belum dijalankan; tidak ada hasil konversi/laporan PDF eXpress |
| Submisi EDAS (`N35125`) | `NOT_EXECUTED` | Belum disubmit; tidak ada receipt EDAS |
| Batas 6 halaman | `VERIFIED` (paper 6 halaman) | Paper EN/ID 6 halaman; format template IEEE A4 |
| Similarity ≤30% (Q12/Turnitin) | `NOT_AVAILABLE` | Laporan belum ada; sengaja ditunda (INTENTIONALLY DEFERRED) |
| Kebijakan prior publication TA (Q14) | `PARTIALLY VERIFIED — ORGANIZER CONFIRMATION PENDING` | Situs resmi mensyaratkan original/unpublished; tidak ada klausa TA; email belum dikirim |
| Copyright/IEEE copyright form | `NOT_EXECUTED` | Biasanya setelah acceptance; belum ada |
| Conflict of interest (COI) | `PENDING` | Paper tidak memuat pernyataan COI eksplisit; penulis harus mengonfirmasi tidak ada konflik |
| Ethical approval / human subjects | `PENDING` | Tidak ada data manusia/subjek; penulis harus mengonfirmasi pernyataan yang diperlukan venue |
| Funding disclosure | `PENDING` | Paper tidak memuat pernyataan pendanaan; penulis konfirmasi |
| AI-use disclosure | `PENDING` | Paper menjelaskan AI-BRAIN sebagai komponen metodologi; penulis konfirmasi apakah venue meminta pernyataan penggunaan alat AI tambahan |
| Data availability | `NOT_APPLICABLE`/`PENDING` | Tidak ada repositori data publik; dataset pihak ketiga DiverseVul; penulis konfirmasi |
| Lisensi/kode | `PENDING` | Tidak ada pernyataan lisensi repositori yang diverifikasi |

## 4. Ketentuan yang Tidak Boleh Diklaim

- Jangan menyatakan “semua penulis setuju”, “ORCID terverifikasi”, “surat izin tertulis sudah diverifikasi”, “lolos PDF eXpress”, “sudah disubmit EDAS”, atau “lolos Turnitin” tanpa bukti yang sesuai.
- Jangan menambahkan ORCID, email, atau afiliasi karangan.
- Jangan mengunggah `.env` atau kredensial ke paket submisi.

## 5. Status Akhir

`AUTHOR ACTION REQUIRED` — butir metadata penulis, persetujuan tertulis, ORCID (bila dipakai), dan surat izin tertulis belum tersedia untuk verifikasi. Q12 tetap `NOT AVAILABLE`; Q14 tetap `PARTIALLY VERIFIED — ORGANIZER CONFIRMATION PENDING`; PDF eXpress/EDAS `NOT_EXECUTED`.
